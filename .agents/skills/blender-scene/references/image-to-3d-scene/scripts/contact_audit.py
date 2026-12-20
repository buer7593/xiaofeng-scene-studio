"""Read-only contact probes against a designated ground and optional solid infill."""
from collections import Counter
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_common import blender_main, fields
from level_scene import LevelScene, finite, mesh_tree, vector


def validate(cfg):
    fields(cfg, ("groups", "checks", "z_range", "frame"), ("groups", "checks", "z_range"))
    z = cfg["z_range"]
    if not vector(z, 2) or z[0] >= z[1] or not finite(z[1] - z[0]):
        raise ValueError("expected increasing z_range")
    if not isinstance(cfg["checks"], dict) or not cfg["checks"]:
        raise ValueError("named checks required")
    grounds = set()
    for label, p in cfg["checks"].items():
        keys = {"ground", "target", "max_gap", "max_embed"}
        modes = {"band", "indices", "grid"}
        fields(p, keys | modes | {"fill"}, keys)
        if not label.strip() or len(modes & p.keys()) != 1:
            raise ValueError("each named check needs exactly one of band, indices, grid")
        for key in {"ground", "target", "fill"} & p.keys():
            if not isinstance(p[key], str) or p[key] not in cfg["groups"]:
                raise ValueError(f"invalid group for {key}")
        grounds.add(p["ground"])
        for key in {"max_gap", "max_embed", "band"} & p.keys():
            if key == "max_embed" and p[key] is None:
                continue
            if not finite(p[key]) or p[key] < 0 or (key == "max_gap" and not p[key]):
                raise ValueError("max_gap must be positive, max_embed and band non-negative")
        if "indices" in p:
            ids = p["indices"]
            if (not isinstance(ids, list) or len(ids) < 2 or
                    any(type(i) is not int or i < 0 for i in ids) or len(ids) != len(set(ids))):
                raise ValueError("indices needs at least two distinct non-negative integers")
        if "grid" in p:
            grid = p["grid"]
            fields(grid, ("bounds", "count"), ("bounds", "count"))
            b, n = grid["bounds"], grid["count"]
            if (not vector(b, 4) or b[0] >= b[2] or b[1] >= b[3] or not vector(n, 2) or
                    any(type(i) is not int or i < 2 for i in n) or n[0] * n[1] > 1000000):
                raise ValueError("invalid local XY grid bounds or count")
    return sorted(grounds)


def separate(groups, p):
    names = set()
    for key in ("target", "ground", "fill"):
        if key in p:
            members = groups[p[key]]
            if names.intersection(members):
                raise ValueError("target, ground and fill must have disjoint objects")
            names.update(members)


def parts(triangles):
    """Connected triangle islands ordered by first evaluated vertex index."""
    parent = {}

    def root(i):
        parent.setdefault(i, i)
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in triangles:
        for v in (b, c):
            left, right = root(a), root(v)
            parent[max(left, right)] = min(left, right)
    ids, faces = {}, {}
    for i in sorted(parent):
        ids.setdefault(root(i), []).append(i)
    for tri in triangles:
        faces.setdefault(root(tri[0]), []).append(tri)
    for k in ids:
        yield ids[k], faces[k]


def mesh_data(ob):
    mesh = ob.data
    mesh.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    points = [tuple(ob.matrix_world @ v.co) for v in mesh.vertices]
    if not triangles or not all(vector(p, 3) for p in points):
        raise ValueError(f"{ob.name} needs finite mesh surfaces")
    return points, triangles


def probes(ob, p, z):
    if "grid" in p:
        from mathutils import Vector
        m = ob.matrix_world
        if abs(m[0][2]) + abs(m[1][2]) > 1e-6 or abs(m[2][2]) < 1e-8:
            raise ValueError("grid needs a vertical local Z axis")
        if any((m @ v.co).z <= z[0] for v in ob.data.vertices):
            raise ValueError("grid z_range must begin below the entire target")
        tree, _, _ = mesh_tree([ob])
        x0, y0, x1, y1 = p["grid"]["bounds"]
        nx, ny = p["grid"]["count"]

        def grid_points():
            for i in range(nx):
                for j in range(ny):
                    pt = m @ Vector((x0 + (x1-x0)*i/(nx-1), y0 + (y1-y0)*j/(ny-1), 0))
                    hit = tree.ray_cast((pt.x, pt.y, z[0]), (0, 0, 1), z[1]-z[0])[0]
                    yield (pt.x, pt.y, None if hit is None else hit.z)

        yield None, grid_points()
        return
    points, triangles = mesh_data(ob)
    if "band" in p:
        ids = sorted({v for t in triangles for v in t})
        top = min(points[i][2] for i in ids) + p["band"]
        yield None, (points[i] for i in ids if points[i][2] <= top)
    else:
        for ids, _ in parts(triangles):
            if max(p["indices"]) >= len(ids):
                raise ValueError(f"invalid component index in {ob.name}, first vertex {ids[0]}")
            yield ids[0], [points[ids[i]] for i in p["indices"]]


def solids(objects, z):
    """Build a separate BVH for every closed fill island, including overlapping blocks."""
    from mathutils.bvhtree import BVHTree
    for ob in objects:
        points, triangles = mesh_data(ob)
        for ids, faces in parts(triangles):
            edges = Counter((v, w) for a, b, c in faces for v, w in ((a, b), (b, c), (c, a)))
            if any(n != 1 or edges[w, v] != 1 for (v, w), n in edges.items()):
                raise ValueError(f"{ob.name} fill must be closed and consistently wound")
            xyz = [points[i] for i in ids]
            xs, ys, zs = zip(*xyz)
            if min(zs) <= z[0] or max(zs) >= z[1]:
                raise ValueError("extend z_range beyond fill bounds")
            index = {v: i for i, v in enumerate(ids)}
            tree = BVHTree.FromPolygons(xyz, [[index[v] for v in t] for t in faces], all_triangles=True)
            yield ob.name, (min(xs), min(ys), max(xs), max(ys)), tree


def intervals(blocks, x, y, z, eps):
    spans = []
    for name, (x0, y0, x1, y1), tree in blocks:
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        start = z[0]
        hits = []
        while start < z[1]:
            pt, normal, _, _ = tree.ray_cast((x, y, start), (0, 0, 1), z[1]-start)
            if pt is None:
                break
            if abs(normal.z) < 1e-7 or (hits and normal.z * hits[-1][1] >= 0) or pt.z + eps <= start:
                return None
            hits.append((pt.z, normal.z))
            start = pt.z + eps
        if len(hits) % 2:
            return None
        spans.extend((a[0], b[0], name) for a, b in zip(hits[::2], hits[1::2]))
    return spans


def support(ground, blocks, limit):
    """Only count intervals reached continuously from the designated ground."""
    top, name = ground.point[2], ground.name
    for lo, hi, obj in sorted(blocks):
        if lo > top + limit:
            break
        if hi > top:
            top, name = hi, obj
    return top, name


def measure(scene, p, z, points, blocks):
    counts = Counter(samples=0, gap=0, penetration=0, unknown=0, filled=0, interrupted=0)
    low = high = missing = first_break = None
    positions = set()
    for x, y, bottom in points:
        counts["samples"] += 1
        positions.add((x, y))
        eps = 2**-22 * max(abs(z[0]), abs(z[1]), abs(x), abs(y))
        if any(0 < limit < eps for limit in (p["max_gap"], p["max_embed"] or 0)):
            raise ValueError("recenter coordinates or narrow z_range for the specified tolerances")
        if bottom is not None and not z[0] < bottom < z[1]:
            raise ValueError("extend z_range beyond target samples")
        ground = scene.cast(p["ground"], (x, y, z[1]), (0, 0, -1), z[1]-z[0])
        spans = intervals(blocks, x, y, z, eps) if blocks else []
        if bottom is None or ground is None or spans is None:
            counts["unknown"] += 1
            reason = "no_target" if bottom is None else "no_ground" if ground is None else "ambiguous_fill"
            missing = missing or dict(point=[x, y, bottom], reason=reason)
            continue
        top, obj = support(ground, spans, p["max_gap"] + eps)
        delta = bottom - top
        counts["gap"] += delta > p["max_gap"] + eps
        counts["penetration"] += p["max_embed"] is not None and -delta > p["max_embed"] + eps
        counts["filled"] += delta <= p["max_gap"] + eps < bottom - ground.point[2]
        sample = dict(point=[x, y, bottom], support=obj, top=top, ground=ground.name,
                      ground_z=ground.point[2], delta=delta, epsilon=eps)
        if spans and delta > p["max_gap"] + eps:
            loose = [(a, name) for a, b, name in spans if top < a <= bottom]
            if loose:
                base, block = min(loose)
                counts["interrupted"] += 1
                first_break = first_break or dict(point=sample["point"], gap=base-top, block=block)
        if low is None or delta < low["delta"]:
            low = sample
        if high is None or delta > high["delta"]:
            high = sample
    if len(positions) < 2:
        missing = missing or dict(reason="fewer_than_two_xy")
    if missing:
        status = "unknown"
    elif counts["interrupted"]:
        status = "interrupted_fill"
    elif counts["gap"]:
        status = "floating" if counts["gap"] == counts["samples"] else "partial_gap"
    elif counts["penetration"]:
        status = "penetration"
    else:
        status = "clear"
    return dict(status=status, counts=counts, minimum=low, maximum=high, missing=missing, first_break=first_break)


def audit(bpy, cfg, output):
    scene = LevelScene(cfg, validate(cfg))
    graph = bpy.context.evaluated_depsgraph_get()
    z = cfg["z_range"]

    def objects(key):
        for name in scene.groups[key]:
            yield bpy.context.view_layer.objects[name].evaluated_get(graph)

    checks, issues = {}, []
    for label, p in cfg["checks"].items():
        separate(scene.groups, p)
        blocks = list(solids(objects(p["fill"]), z)) if "fill" in p else []
        counts, statuses, results = Counter(), Counter(), {}
        for obj in objects(p["target"]):
            samples = Counter()
            states = Counter()
            lo = hi = None
            for first, points in probes(obj, p, z):
                row = measure(scene, p, z, points, blocks)
                samples.update(row["counts"])
                states[row["status"]] += 1
                if row["status"] != "clear":
                    issues.append(dict(check=label, object=obj.name, first_vertex=first, **row))
                if row["minimum"] and (lo is None or row["minimum"]["delta"] < lo["delta"]):
                    lo = dict(first_vertex=first, **row["minimum"])
                if row["maximum"] and (hi is None or row["maximum"]["delta"] > hi["delta"]):
                    hi = dict(first_vertex=first, **row["maximum"])
            results[obj.name] = dict(counts=samples, statuses=states, minimum=lo, maximum=hi)
            counts.update(samples)
            statuses.update(states)
        checks[label] = dict(parameters=p, counts=counts, statuses=statuses, objects=results)
    return dict(evaluation=dict(frame=scene.source["frame"], graph=graph.mode, groups=scene.groups,
                                scale_length=scene.source["scale_length"], z_range=z),
                checks=checks, issues=issues,
                scope="Vertical samples in BU on visible evaluated meshes only. Floating means all "
                      "specified samples show gaps. No instances, shader displacement or strength test.")


if __name__ == "__main__":
    blender_main("contact_audit", audit)
