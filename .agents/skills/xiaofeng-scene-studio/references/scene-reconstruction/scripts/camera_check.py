"""Sample evaluated perspective cameras and visible mesh surfaces in Blender."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from level_scene import expand_groups, finite, mesh_tree, unique, vector


def validate(cfg):
    allowed = {"blend", "blend_sha256", "camera", "frames", "cuts", "groups",
               "min_clearance", "targets", "probes"}
    if not isinstance(cfg, dict) or set(cfg) - allowed:
        raise ValueError("invalid or unknown camera configuration keys")
    frames = cfg.get("frames")
    if (not isinstance(frames, list) or not frames or not all(map(finite, frames))
            or any(a >= b for a, b in zip(frames, frames[1:]))):
        raise ValueError("frames must be a nonempty ascending list of sample times")
    if "camera" in cfg and (not isinstance(cfg["camera"], str) or not cfg["camera"].strip()):
        raise ValueError("expected a camera object name")
    if not finite(cfg.get("min_clearance")) or cfg["min_clearance"] < 0:
        raise ValueError("expected non-negative min_clearance")
    groups = cfg.get("groups")
    if not isinstance(groups, dict) or "obstacles" not in groups:
        raise ValueError("groups.obstacles must include all tested surfaces")

    def subset(items, valid):
        return (isinstance(items, list) and all(map(finite, items))
                and len(set(items)) == len(items) and set(items) <= set(valid))

    if not subset(cfg.get("cuts", []), frames[1:]):
        raise ValueError("cuts must identify the first sample after each intentional cut")
    targets, probes = cfg.get("targets", {}), cfg.get("probes", {})
    if not isinstance(targets, dict) or not isinstance(probes, dict):
        raise ValueError("expected named targets and screen probes")
    for name, target in targets.items():
        if (not name.strip() or not isinstance(target, dict) or set(target) - {"point", "group", "frames", "tolerance"}
                or not vector(target.get("point"), 3)
                or not finite(target.get("tolerance", 0)) or target.get("tolerance", 0) < 0
                or ("group" in target and (not isinstance(target["group"], str)
                                            or target["group"] not in groups))
                or ("frames" in target and (not target["frames"] or not subset(target["frames"], frames)))):
            raise ValueError(f"invalid target {name!r}")
    for name, uv in probes.items():
        if not name.strip() or not vector(uv, 2) or not all(0 <= n <= 1 for n in uv):
            raise ValueError(f"expected screen coordinates in [0,1] for {name!r}")


class Surfaces:
    """Cull by conservative world bounds, then query evaluated triangles at this time only."""

    def __init__(self, objects, graph):
        import numpy as np
        from mathutils import Vector

        self.skipped = {"hidden": [], "empty": [], "collapsed": []}
        self.objects, self.trees, bounds = [], {}, []
        for obj in objects:
            if not obj.visible_get():
                self.skipped["hidden"].append(obj.name)
                continue
            ob = obj.evaluated_get(graph)
            if not ob.data.polygons:
                self.skipped["empty"].append(ob.name)
                continue
            if not any(ob.matrix_world.to_scale()):
                self.skipped["collapsed"].append(ob.name)
                continue
            self.objects.append(ob)
            bounds.append([tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box])
        boxes = np.asarray(bounds)
        if not bounds or not np.isfinite(boxes).all():
            raise ValueError("no usable surfaces or invalid evaluated bounds")
        # Expand by several single-precision ulps before rejecting any candidate.
        pad = 2e-6 * np.maximum(1, np.abs(boxes).max(axis=1))
        self.lo, self.hi = boxes.min(axis=1) - pad, boxes.max(axis=1) + pad

    def tree(self, i):
        if i not in self.trees:
            self.trees[i] = mesh_tree([self.objects[i]])[0]
        return self.trees[i]

    def nearest(self, point):
        import numpy as np

        p = np.asarray(point)
        distance = np.linalg.norm(np.maximum(np.maximum(self.lo - p, p - self.hi), 0), axis=1)
        best = None
        for i in np.argsort(distance):
            if best and distance[i] > best["distance"]:
                break
            hit, _, _, d = self.tree(i).find_nearest(point)
            if hit is not None and (not best or d < best["distance"]):
                best = dict(object=self.objects[i].name, distance=d, point=list(hit))
        if not best:
            raise ValueError("could not measure nearest surface")
        return best

    def cast(self, start, end, accepted=None):
        """Intersect a finite segment. Reject parallel rays outside a slab."""
        import numpy as np

        ray = end - start
        limit = ray.length
        if not limit:
            return None
        ray.normalize()
        p, direction = np.asarray(start), np.asarray(ray)
        parallel = direction == 0
        valid = ~np.any(parallel & ((p < self.lo) | (p > self.hi)), axis=1)
        div = np.where(parallel, 1, direction)
        a, b = (self.lo - p) / div, (self.hi - p) / div
        entry = np.maximum(0, np.where(parallel, -np.inf, np.minimum(a, b)).max(axis=1))
        exit_at = np.minimum(limit, np.where(parallel, np.inf, np.maximum(a, b)).min(axis=1))
        candidates = np.flatnonzero(valid & (entry <= exit_at))
        best = None
        for i in candidates[np.argsort(entry[candidates])]:
            if entry[i] > limit:
                break
            name = self.objects[i].name
            if accepted is not None and name not in accepted:
                continue
            hit, _, _, d = self.tree(i).ray_cast(start, ray, limit)
            if hit is not None:
                limit = d
                best = dict(object=name, distance=d, point=list(hit))
        return best


def target_view(world, groups, target, matrix, corners, near, far):
    from mathutils import Vector

    goal = Vector(target["point"])
    local = matrix.inverted() @ goal
    depth = -local.z
    if depth <= near or depth > far:
        return dict(state="clipped", depth=depth)
    tr, _, bl, _ = corners
    projected = local * (near / depth)
    uv = [(projected[i] - bl[i]) / (tr[i] - bl[i]) for i in range(2)]
    if not all(0 <= value <= 1 for value in uv):
        return dict(state="outside", uv=uv)
    start = matrix @ projected
    group = target.get("group")
    tolerance = target.get("tolerance", 0)
    ray = goal - start
    if group:
        goal += ray.normalized() * min(tolerance, ray.length * (far - depth) / (depth - near))
    else:
        if tolerance >= ray.length:
            raise ValueError("tolerance removes the entire target ray")
        goal -= ray.normalized() * tolerance
    hit = world.cast(start, goal)
    if group:
        if hit and hit["object"] in groups[group]:
            state = "visible"
        else:
            state = "blocked" if hit and world.cast(start, goal, groups[group]) else "miss"
    else:
        state = "blocked" if hit else "clear"
    return dict(state=state, uv=uv, first=hit)


def sample(scene, camera, world, groups, cfg, frame, previous, issues):
    def flag(kind, **data):
        issues.append(dict(frame=frame, camera=camera.name, kind=kind, **data))

    cam, matrix = camera.data, camera.matrix_world.normalized()
    basis = matrix.to_3x3()
    if (cam.type != "PERSP" or not basis.is_orthogonal or basis.determinant() <= 0
            or not 0 < cam.clip_start < cam.clip_end):
        raise ValueError(f"expected a perspective camera with a regular basis: {camera.name}")
    eye, near, far = matrix.translation, cam.clip_start, cam.clip_end
    local = [v * (near / -v.z) for v in cam.view_frame(scene=scene)]
    corners = [matrix @ v for v in local]
    points = dict(zip(("center", "tr", "br", "bl", "tl"), [eye] + corners))
    clearance = {key: world.nearest(p) for key, p in points.items()}
    for key, hit in clearance.items():
        if hit["distance"] < cfg["min_clearance"]:
            flag("clearance", probe=key, **hit)
    margin = clearance["center"]["distance"] - max(p.length for p in local)
    if margin <= 0:
        # A small triangle can fall between rays. Retain the conservative warning.
        near_hits = {}
        for key, p in dict(points, center=(corners[0] + corners[2]) * .5).items():
            hit = world.cast(eye, p)
            if hit:
                near_hits[key] = hit
        flag("near_clip" if near_hits else "near_risk", hits=near_hits)
    if previous and frame not in cfg.get("cuts", []):
        for key, p in points.items():
            hit = world.cast(previous[key], p)
            if hit:
                flag("crossing", probe=key, **hit)

    probes, targets = {}, {}
    tr, br, bl, tl = local
    for name, (u, v) in cfg.get("probes", {}).items():
        p = bl.lerp(br, u).lerp(tl.lerp(tr, u), v)
        probes[name] = world.cast(matrix @ p, matrix @ (p * (far / near)))
        if not probes[name]:
            flag("screen_miss", probe=name)
    for name, target in cfg.get("targets", {}).items():
        if "frames" in target and frame not in target["frames"]:
            continue
        result = target_view(world, groups, target, matrix, local, near, far)
        targets[name] = result
        if result["state"] not in ("visible", "clear"):
            flag("target_" + result["state"], target=name)
    row = dict(frame=frame, camera=camera.name, p=list(eye), q=list(matrix.to_quaternion()),
               cut=frame in cfg.get("cuts", []), mm=cam.lens, clip=[near, far],
               shift=[cam.shift_x, cam.shift_y], clearance=clearance, near_margin=margin,
               probes=probes, targets=targets, tested_meshes=len(world.objects), skipped=world.skipped)
    return row, points


def check(cfg, source):
    import bpy

    ctx = bpy.context
    scene = ctx.scene
    render = scene.render
    layer = ctx.view_layer.objects
    groups = expand_groups(cfg["groups"], [o.name for o in layer if o.type == "MESH"])
    selected = set(groups["obstacles"]) - set(groups.get("exclude", []))
    if not selected:
        raise ValueError("empty obstacle selection")
    for t in cfg.get("targets", {}).values():
        if "group" in t and not selected.issuperset(groups[t["group"]]):
            raise ValueError("target meshes must be included in obstacles and not excluded")
    objects = [layer[name] for name in sorted(selected)]
    source.update(scene=scene.name, view_layer=ctx.view_layer.name, groups=groups,
                  unit_system=scene.unit_settings.system, scale_length=scene.unit_settings.scale_length,
                  fps=render.fps / render.fps_base)
    samples, issues, previous = [], [], None
    for frame in cfg["frames"]:
        base = math.floor(frame)
        scene.frame_set(base, subframe=frame - base)
        if render.use_border or render.use_multiview:
            raise ValueError("expected a full, single-view render frame")
        if scene.frame_current != base or abs(scene.frame_subframe - (frame - base)) > 1e-6:
            raise ValueError(f"cannot evaluate frame {frame}")
        graph = ctx.evaluated_depsgraph_get()
        source["graph"] = graph.mode
        camera = layer.get(cfg["camera"]) if "camera" in cfg else scene.camera
        if camera is None or camera.type != "CAMERA" or camera.name not in layer:
            raise ValueError(f"missing camera on current view layer at frame {frame}")
        row, previous = sample(scene, camera.evaluated_get(graph), Surfaces(objects, graph),
                               groups, cfg, frame, previous, issues)
        row.update(t=(frame - cfg["frames"][0]) / source["fps"],
                   resolution=[render.resolution_x, render.resolution_y, render.resolution_percentage],
                   pixel_aspect=[render.pixel_aspect_x, render.pixel_aspect_y])
        samples.append(row)

    def minimum(keys):
        return min((dict(frame=row["frame"], probe=k, **row["clearance"][k])
                    for row in samples for k in keys), key=lambda entry: entry["distance"])

    summary = dict(samples=len(samples), min_center=minimum(["center"]),
                   min_corner=minimum(["tr", "br", "bl", "tl"]),
                   min_near_margin=min(s["near_margin"] for s in samples))
    return dict(source=source, parameters=cfg, summary=summary, samples=samples, issues=issues,
                scope="World units. Visible direct evaluated mesh surfaces only. Opaque triangles, "
                      "no instances, render displacement, inside test or continuous motion. "
                      "Segments use the ending frame's geometry; near_margin is a lower bound.")


def main():
    import bpy

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 2 or not bpy.data.filepath:
        raise ValueError("open a saved .blend and supply -- CONFIG.json NEW_OUTPUT.json")
    config_path, output = map(Path, args)
    if output.suffix.lower() != ".json" or output.exists():
        raise ValueError("expected a new .json output file")
    raw = config_path.read_bytes()
    cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    validate(cfg)
    path = Path(bpy.data.filepath)
    digest = sha256()
    with path.open("rb") as blend:
        for block in iter(lambda: blend.read(1024 * 1024), b""):
            digest.update(block)
    source = dict(blend=path.name, blend_sha256=digest.hexdigest(), blender=bpy.app.version_string,
                  config_sha256=sha256(raw).hexdigest())
    for key in ("blend", "blend_sha256"):
        if key in cfg and cfg[key] != source[key]:
            raise ValueError(f"wrong source {key}")
    report = check(cfg, source)
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(data + "\n")
    print("camera", output, "REVIEW" if report["issues"] else "OK", flush=True)
    return int(bool(report["issues"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f"camera: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
