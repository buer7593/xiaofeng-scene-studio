"""Inspect used slots, image nodes and per-triangle UV density on evaluated meshes."""
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import blender_main, fields
from level_scene import expand_groups, finite


def image_nodes(tree, path=()):
    """Include dormant branches, preserving instance paths through shared groups."""
    if tree:
        for node in tree.nodes:
            if node.type == "GROUP":
                yield from image_nodes(node.node_tree, (*path, node.name))
            if node.type == "TEX_IMAGE":
                yield path, node


def mapping(node):
    import numpy as np
    if node.projection != "FLAT":
        return None, node.projection
    # Translation does not affect area or derivatives. Compose linear parts backwards.
    matrix = np.eye(2)
    socket = node.inputs[0]
    if not socket.is_linked:
        return ("", matrix), None
    seen = set()
    while socket.is_linked:
        link = socket.links[0]
        src = link.from_node
        if src.mute or src in seen:
            return None, "muted_or_cyclic"
        seen.add(src)
        if src.type == "UVMAP" and not src.from_instancer:
            return (src.uv_map, matrix), None
        if src.type == "TEX_COORD" and link.from_socket.identifier == "UV" and not src.from_instancer:
            return ("", matrix), None
        if src.type == "MAPPING" and src.vector_type in ("POINT", "VECTOR"):
            if any(i.is_linked for i in src.inputs[1:]):
                return None, "driven_mapping"
            x, y, z = src.inputs["Rotation"].default_value
            if x or y:
                return None, "3d_mapping"
            c, s = math.cos(z), math.sin(z)
            matrix = matrix @ np.array([[c, -s], [s, c]]) @ np.diag(src.inputs["Scale"].default_value[:2])
        elif src.type != "REROUTE":
            return None, src.type
        socket = src.inputs[0]
    return None, "unlinked_vector"


def inspect_material(mat, issues):
    textures, uv_maps = [], []
    for parent, node in image_nodes(mat.node_tree):
        key = "/".join((*parent, node.name))
        image = node.image
        row = dict(node=key, connected=any(o.is_linked for o in node.outputs),
                   projection=node.projection, image=image.name if image else None)
        textures.append(row)
        if not image:
            issues.append([mat.name, key, "unassigned_image"])
            continue
        row.update(size=list(image.size), colorspace=image.colorspace_settings.name)
        if not min(image.size):
            issues.append([mat.name, key, "image_unreadable"])
            continue
        for link in node.outputs[0].links:
            target = link.to_node.type, link.to_socket.identifier
            if target in {("NORMAL_MAP", "Color"), ("BUMP", "Height"), ("BSDF_PRINCIPLED", "Metallic"),
                          ("BSDF_PRINCIPLED", "Roughness")} and not image.colorspace_settings.is_data:
                issues.append([mat.name, key, "check_data_colorspace", target])
        coords, reason = mapping(node)
        if image.source not in ("FILE", "GENERATED") or not row["connected"] or node.mute:
            reason = "multi_image_or_inactive"
        if reason:
            row["density_skipped"] = reason
        else:
            name, matrix = coords
            row.update(uv=name or "(render)", transform=matrix.tolist())
            uv_maps.append((key, name, matrix, list(image.size)))
    return dict(nodes=bool(mat.node_tree), textures=textures), uv_maps


def measure(xyz, pixels, minimum, polygons):
    """Use the pixel Jacobian in an orthonormal tangent frame, independent of triangulation axes."""
    import numpy as np
    a, b = xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]
    u, v = pixels[:, 1] - pixels[:, 0], pixels[:, 2] - pixels[:, 0]
    cross = np.linalg.norm(np.cross(a, b), axis=1)
    determinant = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    geometry_ok = np.isfinite(cross) & (cross > 0)
    valid = geometry_ok & np.isfinite(determinant) & (determinant != 0)
    result = dict(triangles=len(a), invalid=int((~valid).sum()),
                  invalid_world=int((~geometry_ok).sum()), invalid_uv=int((geometry_ok & ~valid).sum()),
                  invalid_faces=np.unique(polygons[~valid])[:8].tolist(),
                  mirrored=int((valid & (determinant < 0)).sum()), below_minimum=0)
    low = np.zeros(len(a), dtype=bool)
    if valid.any():
        area = cross[valid]
        density = np.sqrt(np.abs(determinant[valid]) / area)
        low[valid] = density < minimum
        edge = np.linalg.norm(a[valid], axis=1)
        col1 = u[valid] / edge[:, None]
        along = (a[valid] * b[valid]).sum(axis=1) / edge
        col2 = (v[valid] - col1 * along[:, None]) * (edge / area)[:, None]
        # Largest singular value squared divided by absolute determinant = max / min.
        trace = (col1**2 + col2**2).sum(axis=1)
        ratio = trace / (2 * density**2)
        stretch = ratio + np.sqrt(np.maximum(0, ratio**2 - 1))
        result.update(density_px_m=np.percentile(density, [0, 50, 100]).tolist(),
                      stretch_p95=float(np.percentile(stretch, 95)),
                      below_minimum=int((density < minimum).sum()))
    return result, {"invalid_world": ~geometry_ok, "invalid_uv": geometry_ok & ~valid,
                    "below_minimum": low}


def inspect(bpy, cfg, output):
    import numpy as np
    fields(cfg, ("objects", "frame", "minimum_px_m", "meters_per_unit"), ("objects",))
    ctx = bpy.context
    scale = cfg.get("meters_per_unit", ctx.scene.unit_settings.scale_length)
    threshold = cfg.get("minimum_px_m", 0)
    frame = cfg.get("frame", ctx.scene.frame_current)
    if not finite(scale) or scale <= 0 or not finite(threshold) or threshold < 0 or type(frame) is not int:
        raise ValueError("check scale, minimum density and frame")
    ctx.scene.frame_set(frame)
    if ctx.scene.frame_current != frame:
        raise ValueError("frame out of range")
    graph = ctx.evaluated_depsgraph_get()
    objects = {o.name: o for o in ctx.view_layer.objects if o.type == "MESH" and o.visible_get()}
    selected = expand_groups({"objects": cfg["objects"]}, objects)["objects"]
    materials, maps, meshes, issues, review = {}, {}, [], [], {}
    for name in selected:
        obj = objects[name].evaluated_get(graph)
        mesh = obj.data
        poly_slots = np.empty(len(mesh.polygons), dtype="i")
        mesh.polygons.foreach_get("material_index", poly_slots)
        row = dict(object=name, slots=[], uv_layers=list(mesh.uv_layers.keys()), density=[])
        meshes.append(row)
        if not len(poly_slots):
            issues.append([name, "empty_mesh"])
        tri_slots = None
        flagged = {}
        for index in np.unique(poly_slots):
            mat = obj.material_slots[int(index)].material if index < len(obj.material_slots) else None
            if not mat:
                issues.append([name, int(index), "missing_material"])
                continue
            key = mat.name_full
            row["slots"].append(dict(index=int(index), material=key))
            if key not in materials:
                materials[key], maps[key] = inspect_material(mat, issues)
            for node, uv_name, matrix, size in maps[key]:
                layer = mesh.uv_layers.get(uv_name) if uv_name else next(
                    (l for l in mesh.uv_layers if l.active_render), None)
                if not layer:
                    issues.append([name, key, node, "missing_uv", uv_name or "(render)"])
                    continue
                if tri_slots is None:
                    mesh.calc_loop_triangles()
                    triangles = mesh.loop_triangles
                    tri_slots = np.empty(len(triangles), dtype="i")
                    triangles.foreach_get("material_index", tri_slots)
                    polygons = np.empty(len(triangles), dtype="i")
                    triangles.foreach_get("polygon_index", polygons)
                    loops = np.empty((len(triangles), 3), dtype="i")
                    triangles.foreach_get("loops", loops.ravel())
                    vi = np.empty(len(mesh.loops), dtype="i")
                    mesh.loops.foreach_get("vertex_index", vi)
                    vertices = np.empty((len(mesh.vertices), 3), dtype="f")
                    mesh.vertices.foreach_get("co", vertices.ravel())
                    world = (vertices @ np.asarray(obj.matrix_world)[:3, :3].T) * scale
                uv = np.empty((len(mesh.loops), 2), dtype="f")
                layer.uv.foreach_get("vector", uv.ravel())
                indices = np.flatnonzero(tri_slots == index)
                subset = loops[indices]
                stats, masks = measure(world[vi[subset]], (uv @ matrix.T * size)[subset], threshold, polygons[indices])
                row["density"].append(dict(slot=int(index), node=node, layer=layer.name, **stats))
                if stats["invalid"] or stats["below_minimum"] or not stats["triangles"]:
                    issues.append([name, key, node, "check_density"])
                    for category, mask in masks.items():
                        if category not in flagged:
                            flagged[category] = np.zeros(len(tri_slots), dtype=bool)
                        flagged[category][indices] |= mask
        if flagged:
            review[name] = {k: int(v.sum()) for k, v in flagged.items()}
    return dict(frame=frame, graph=graph.mode, meters_per_unit=scale, minimum_px_m=threshold,
                materials=materials, meshes=meshes, density_review=review, issues=issues,
                scope="Visible direct evaluated meshes. All image nodes in used materials, including dormant branches. "
                      "Flat UV only, density [min, median, max] per triangle, no screen-space estimate.")


if __name__ == "__main__":
    blender_main("material_audit", inspect)
