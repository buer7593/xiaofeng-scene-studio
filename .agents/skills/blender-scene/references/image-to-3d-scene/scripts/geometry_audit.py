"""Read-only world-mesh checks in BASE, VIEWPORT and a render dependency graph."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import digest, fields, write_new
from level_scene import expand_groups, finite, unique


DEFAULTS = dict(plane_distance=1e-5, angle_deg=0.00256, edge_margin=2e-6,
                min_area=1e-12, sample_limit=12)


def options(config):
    if not isinstance(config, dict) or not isinstance(config.get("geometry", {}), dict):
        raise ValueError("expected object with groups.meshes and optional geometry settings")
    settings = dict(DEFAULTS, **config.get("geometry", {}))
    if settings.keys() != DEFAULTS.keys():
        raise ValueError("unknown geometry setting")
    for key, value in settings.items():
        if not finite(value) or value <= 0:
            raise ValueError(f"{key} must be positive")
    if settings["angle_deg"] >= 90 or type(settings["sample_limit"]) is not int:
        raise ValueError("angle_deg must be below 90 and sample_limit an integer")
    return settings


def bounds_pairs(low, high, gap):
    """Visit overlapping leaf boxes once. Morton order improves locality, never culls."""
    import numpy as np
    if len(low) < 2:
        return
    center = (low + high) * 0.5
    size = np.ptp(center, axis=0)
    grid = ((center - center.min(axis=0)) / np.where(size == 0, 1., size) * 65535).astype("u8")
    code = np.zeros(len(low), dtype="u8")
    for k in range(16):
        for axis in range(3):
            code |= ((grid[:, axis] >> k) & 1) << (3*k + axis)
    order = code.argsort(kind="stable")
    levels = [(low[order], high[order])]
    while len(levels[-1][0]) > 1:
        a, b = levels[-1]
        idx = np.arange(0, len(a), 2)
        levels.append((np.minimum.reduceat(a, idx), np.maximum.reduceat(b, idx)))

    def descend(level, left, right):
        if level == 0:
            yield order[left], order[right]
            return
        a, b = levels[level - 1]
        for k in range(0, len(left), 8192):
            i = (2 * left[k:k+8192, None] + [0, 0, 1, 1]).ravel()
            j = (2 * right[k:k+8192, None] + [0, 1, 0, 1]).ravel()
            # Equal parent nodes may have distinct descendants.
            keep = ((i <= j) if level > 1 else (i < j)) & (j < len(a))
            i, j = i[keep], j[keep]
            keep = ((a[i] <= b[j] + gap) & (a[j] <= b[i] + gap)).all(axis=1)
            if keep.any():
                yield from descend(level - 1, i[keep], j[keep])

    yield from descend(len(levels) - 1, np.array([0]), np.array([0]))


def overlaps(tri, face, normal, opts):
    """Mutual plane tests and separating axes in a common projection."""
    import numpy as np
    cosine = math.cos(math.radians(opts["angle_deg"]))
    gap = opts["plane_distance"]
    for i, j in bounds_pairs(tri.min(axis=1), tri.max(axis=1), gap):
        align = np.einsum("ij,ij->i", normal[i], normal[j])
        mask = (face[i] != face[j]) & (np.abs(align) >= cosine)
        if not mask.any():
            continue
        i, j = i[mask], j[mask]
        reverse = align[mask] < 0
        a, b = tri[i], tri[j]
        mask = (np.abs(np.einsum("ijk,ik->ij", a - b[:, :1], normal[j])).max(axis=1) <= gap)
        mask &= (np.abs(np.einsum("ijk,ik->ij", b - a[:, :1], normal[i])).max(axis=1) <= gap)
        if not mask.any():
            continue
        i, j, reverse = i[mask], j[mask], reverse[mask]
        a, b = a[mask], b[mask]
        b[reverse] = b[reverse, ::-1]
        keep = np.ones(len(a), dtype=bool)
        for p, q in ((a, b), (b, a)):
            axes = np.cross(normal[i, None, :], np.roll(p, -1, axis=1) - p)
            dots = np.einsum("ijk,ijlk->ijl", axes, q[:, None] - p[:, :, None])
            keep &= (dots.max(axis=2) > opts["edge_margin"] * np.linalg.norm(axes, axis=2)).all(axis=1)
        for x, y, rev in zip(i[keep], j[keep], reverse[keep]):
            yield int(x), int(y), bool(rev)


def overlap_point(a, b, normal):
    """Center of the clipped vertices on the first triangle, for inspection."""
    import numpy as np
    polygon = list(b - np.outer((b - a[0]) @ normal, normal))
    for start, end in zip(a, np.roll(a, -1, axis=0)):
        axis = np.cross(normal, end - start)
        clipped = []
        for x, y in zip(polygon[-1:] + polygon[:-1], polygon):
            u, v = (x - start) @ axis, (y - start) @ axis
            if (u >= 0) != (v >= 0):
                clipped.append(x + (u / (u - v)) * (y - x))
            if v >= 0:
                clipped.append(y)
        polygon = clipped
    return np.mean(polygon, axis=0).tolist() if polygon else None


def same_boundary(a, b, distance, reverse):
    import numpy as np
    if len(a) != len(b):
        return False
    if reverse:
        b = b[::-1]
    for offset in np.flatnonzero(np.linalg.norm(b - a[0], axis=1) <= distance):
        if np.all(np.linalg.norm(a - np.roll(b, -offset, axis=0), axis=1) <= distance):
            return True
    return False


def data(items, attr, width=1, dtype="i"):
    import numpy as np
    values = np.empty((len(items), width), dtype=dtype)
    items.foreach_get(attr, values.ravel())
    return values if width > 1 else values.ravel()


def check_winding(mesh, world, name, record):
    """Two incident faces traversing the same mesh edge in the same direction."""
    import numpy as np
    loops = mesh.loops
    edge = data(loops, "edge_index")
    start = data(loops, "vertex_index")
    order = edge.argsort()
    _, idx, count = np.unique(edge[order], return_index=True, return_counts=True)
    pairs = idx[count == 2]
    conflict = pairs[start[order[pairs]] == start[order[pairs+1]]]
    if len(conflict):
        faces = data(mesh.polygons, "loop_start")
        for index in conflict:
            pair = order[index:index+2]
            ids = np.searchsorted(faces, pair, side="right") - 1
            point = world[start[pair[0]]]
            record("winding_conflict", dict(object=name, edge=int(edge[pair[0]]),
                                            faces=ids.tolist(), point=point.tolist()
                                            if np.isfinite(point).all() else None))


def scan(objects, mode, opts):
    import numpy as np
    counts = dict(duplicate_same=0, partial_same=0, duplicate_contact=0, partial_contact=0,
                  nonfinite_vertex=0, degenerate_triangle=0, degenerate_face=0,
                  winding_conflict=0, empty_mesh=0)
    samples = {key: [] for key in counts}

    def record(kind, sample):
        counts[kind] += 1
        if len(samples[kind]) < opts["sample_limit"]:
            samples[kind].append(sample)

    starts, boundaries, parts, ids, normals = [], [], [], [], []
    polygons = triangles = 0
    for ob in objects:
        mesh = ob.data
        starts.append(polygons)
        matrix = np.asarray(ob.matrix_world, dtype="d")
        xyz = data(mesh.vertices, "co", 3, "f")
        world = xyz @ matrix[:3, :3].T + matrix[:3, 3]
        for v in np.flatnonzero(~np.isfinite(world).all(axis=1)):
            record("nonfinite_vertex", dict(object=ob.name, vertex=int(v)))
        if not mesh.polygons:
            record("empty_mesh", dict(object=ob.name))
            boundaries.append(None)
            continue
        mesh.calc_loop_triangles()
        check_winding(mesh, world, ob.name, record)
        boundaries.append((world, data(mesh.loops, "vertex_index"),
                           np.r_[data(mesh.polygons, "loop_start"), len(mesh.loops)]))
        tri = world[data(mesh.loop_triangles, "vertices", 3)]
        face_ids = data(mesh.loop_triangles, "polygon_index")
        triangles += len(tri)
        valid = np.isfinite(tri).all(axis=(1, 2))
        tri, face = tri[valid], face_ids[valid]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        double_area = np.linalg.norm(cross, axis=1)
        good = double_area > 2 * opts["min_area"]
        for k in np.flatnonzero(~good):
            record("degenerate_triangle", dict(object=ob.name, face=int(face[k]),
                                               point=tri[k].mean(axis=0).tolist(), area=float(double_area[k]/2)))
        valid_face = np.bincount(face[good], minlength=len(mesh.polygons)) > 0
        invalid = np.bincount(face_ids[~valid], minlength=len(mesh.polygons)) > 0
        for k in np.flatnonzero(~valid_face & ~invalid):
            record("degenerate_face", dict(object=ob.name, face=int(k)))
        parts.append(tri[good])
        ids.append(face[good] + polygons)
        normals.append(cross[good] / double_area[good, None])
        polygons += len(mesh.polygons)

    def reference(index):
        k = int(np.searchsorted(starts, index, side="right")) - 1
        local = int(index) - starts[k]
        world, loop, start = boundaries[k]
        return [objects[k].name, local], world[loop[start[local]:start[local+1]]]

    if parts:
        tri, face, normal = map(np.concatenate, (parts, ids, normals))
        parts.clear()
        ids.clear()
        normals.clear()
        seen = set()
        for i, j, rev in overlaps(tri, face, normal, opts):
            x, y = sorted((face[i], face[j]))
            if (x, y, rev) in seen:
                continue
            seen.add((x, y, rev))
            a, vertices_a = reference(x)
            b, vertices_b = reference(y)
            full = same_boundary(vertices_a, vertices_b, opts["plane_distance"], rev)
            kind = ("duplicate_" if full else "partial_") + ("contact" if rev else "same")
            sample = dict(a=a, b=b)
            if len(samples[kind]) < opts["sample_limit"]:
                sample["point"] = overlap_point(tri[i], tri[j], normal[i])
            record(kind, sample)
    issues = [kind for kind, n in counts.items() if n and not kind.endswith("_contact")]
    return dict(graph=mode, objects=len(objects), polygons=polygons, triangles=triangles,
                counts=counts, samples=samples, issues=issues)


def evaluate(bpy, names, opts):
    ctx = bpy.context
    scene = ctx.scene
    layer = ctx.view_layer.name
    frame = scene.frame_current
    states = {"BASE": scan([ctx.view_layer.objects[n] for n in names], "BASE", opts)}

    def inspect(graph, mode):
        if (graph.mode != mode or graph.scene.name != scene.name or graph.view_layer.name != layer
                or graph.scene_eval.frame_current != frame):
            raise ValueError(f"{mode} graph, scene, layer or frame mismatch")
        objects = [graph.objects[n] for n in names]
        if not all(o.is_evaluated and o.type == "MESH" for o in objects):
            raise ValueError("missing evaluated mesh")
        states[mode] = scan(objects, graph.mode, opts)

    try:
        inspect(ctx.evaluated_depsgraph_get(), "VIEWPORT")
    except (KeyError, RuntimeError, ValueError) as exc:
        states["VIEWPORT"] = dict(graph=None, issues=["unavailable"], reason=str(exc))
    errors = []

    class GeometryProbe(bpy.types.RenderEngine):
        bl_idname = "GEOMETRY_AUDIT_PROBE"
        bl_label = "Read render mesh data"
        bl_use_postprocess = False

        def render(self, graph):
            try:
                inspect(graph, "RENDER")
            except Exception as exc:
                errors.append(str(exc))
            self.end_result(self.begin_result(0, 0, 1, 1))

    render = scene.render
    prior = render.engine, render.use_compositing, render.use_sequencer
    bpy.utils.register_class(GeometryProbe)
    try:
        render.engine = GeometryProbe.bl_idname
        render.use_compositing = render.use_sequencer = False
        if "FINISHED" not in bpy.ops.render.render(layer=layer, write_still=False):
            errors.append("render cancelled")
    except RuntimeError as exc:
        errors.append(str(exc))
    finally:
        render.engine, render.use_compositing, render.use_sequencer = prior
        bpy.utils.unregister_class(GeometryProbe)
    if errors or "RENDER" not in states:
        states["RENDER"] = dict(graph=None, issues=["unavailable"],
                                reason=" / ".join(errors) or "no render callback")
    return states


def main():
    import bpy
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 2 or not bpy.app.background or not bpy.data.filepath:
        raise ValueError("open a saved .blend in background and supply -- CONFIG.json NEW_REPORT.json")
    path, output = map(Path, args)
    if output.suffix.lower() != ".json" or output.exists():
        raise ValueError("expected a new .json file")
    raw = path.read_bytes()
    cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    fields(cfg, ("blend", "blend_sha256", "frame", "groups", "geometry"), ("groups",))
    opts = options(cfg)
    blend = Path(bpy.data.filepath)
    checksum = digest(blend)
    if cfg.get("blend", blend.name) != blend.name or cfg.get("blend_sha256", checksum) != checksum:
        raise ValueError("unexpected source .blend or sha256")
    ctx = bpy.context
    scene = ctx.scene
    frame = cfg.get("frame", scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    scene.frame_set(frame)
    if scene.frame_current != frame:
        raise ValueError("frame out of range")
    meshes = [ob.name for ob in ctx.view_layer.objects if ob.type == "MESH"
              and ob.visible_get() and not ob.hide_render]
    groups = expand_groups(cfg.get("groups"), meshes)
    if "meshes" not in groups:
        raise ValueError("groups.meshes required")
    source = dict(blend=blend.name, blend_sha256=checksum, config_sha256=sha256(raw).hexdigest(),
                  blender=bpy.app.version_string, scene=scene.name, view_layer=ctx.view_layer.name,
                  frame=frame, scale_length=scene.unit_settings.scale_length,
                  camera=scene.camera.name if scene.camera else None, groups={"meshes": groups["meshes"]})
    states = evaluate(bpy, groups["meshes"], opts)
    issues = [f"{mode}.{problem}" for mode, row in states.items() for problem in row["issues"]]
    report = dict(source=source, geometry=opts, states=states, issues=issues,
                  scope="Direct mesh objects in BU. No generated instances, shader displacement, "
                        "noncoplanar intersections or final-image visibility test.")
    write_new(output, report)
    for mode, row in states.items():
        print(mode, row.get("counts", row.get("reason")), flush=True)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RuntimeError) as exc:
        print(f"geometry_audit: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
