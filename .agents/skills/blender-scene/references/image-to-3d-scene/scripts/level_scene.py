"""Read-only Blender mesh queries and common CLI for level analysis."""
from bisect import bisect_right
from fnmatch import fnmatchcase
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import NamedTuple


class Hit(NamedTuple):
    point: tuple
    normal: tuple
    name: str
    distance: float


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(value, count):
    return isinstance(value, (list, tuple)) and len(value) == count and all(map(finite, value))


def sample_route(points, spacing):
    """Uniform per leg. Vertices use the arrival direction, except at departure."""
    if not finite(spacing) or spacing <= 0:
        raise ValueError("spacing must be positive")
    if not isinstance(points, list) or len(points) < 2 or not all(vector(p, 2) for p in points):
        raise ValueError("expected a polyline of at least two XY points")
    samples = []
    s = 0.0
    for (x, y), (ex, ey) in zip(points, points[1:]):
        dx, dy = ex - x, ey - y
        length = math.hypot(dx, dy)
        if not length:
            raise ValueError("repeated consecutive route point")
        if not finite(length / spacing):
            raise ValueError("route length or spacing out of range")
        count = math.ceil(length / spacing)
        if count + len(samples) > 1000000:
            raise ValueError("too many samples, check scale or spacing")
        fx, fy = dx / length, dy / length
        if not samples:
            samples.append((x, y, fx, fy, s))
        for i in range(1, count + 1):
            u = i / count
            samples.append((x + dx*u, y + dy*u, fx, fy, s + length*u))
        s += length
    return samples


def expand_groups(spec, names):
    """Expand case-sensitive object patterns and @group references without silent omissions."""
    if not isinstance(spec, dict) or not spec:
        raise ValueError("nonempty groups required")
    resolved = {}

    def expand(key, stack):
        if key in stack or key not in spec:
            raise ValueError(f"cyclic or missing mesh group {key!r}")
        if key in resolved:
            return resolved[key]
        patterns = spec[key]
        if not key.strip() or not isinstance(patterns, list) or not patterns:
            raise ValueError(f"invalid mesh group {key!r}")
        selected = set()
        for pattern in patterns:
            if not isinstance(pattern, str) or not pattern:
                raise ValueError(f"invalid name in {key}")
            if pattern.startswith("@"):
                selected.update(expand(pattern[1:], stack + (key,)))
            else:
                matches = [n for n in names if fnmatchcase(n, pattern)]
                if not matches:
                    raise ValueError(f"{key}: no visible mesh matches {pattern!r}")
                selected.update(matches)
        resolved[key] = sorted(selected)
        return resolved[key]

    for key in spec:
        expand(key, ())
    return resolved


def mesh_tree(objects):
    """Use Blender's evaluated tessellation, preserving triangle to object mapping."""
    from mathutils.bvhtree import BVHTree
    import numpy as np

    vertices, triangles, ends, names = [], [], [], []
    offset = faces = 0
    for ob in objects:
        mesh = ob.data
        mesh.calc_loop_triangles()
        xyz = np.empty((len(mesh.vertices), 3), dtype='f')
        tri = np.empty((len(mesh.loop_triangles), 3), dtype='i')
        if not len(tri):
            raise ValueError(f"no triangles in {ob.name}")
        mesh.vertices.foreach_get('co', xyz.ravel())
        mesh.loop_triangles.foreach_get('vertices', tri.ravel())
        m = np.asarray(ob.matrix_world)
        world = xyz @ m[:3, :3].T + m[:3, 3]
        if not np.isfinite(world).all():
            raise ValueError(f"invalid coordinates in {ob.name}")
        vertices.append(world)
        triangles.append(tri + offset)
        offset += len(xyz)
        faces += len(tri)
        names.append(ob.name)
        ends.append(faces)
    tree = BVHTree.FromPolygons(np.concatenate(vertices).tolist(),
                                np.concatenate(triangles).tolist(), all_triangles=True)
    return tree, names, ends


class LevelScene:
    def __init__(self, config, required):
        import bpy
        ctx = bpy.context
        frame = config.get('frame', ctx.scene.frame_current)
        if type(frame) is not int:
            raise ValueError("frame must be an integer")
        ctx.scene.frame_set(frame)
        if ctx.scene.frame_current != frame:
            raise ValueError("frame out of range")
        graph = ctx.evaluated_depsgraph_get()
        available = {o.name: o for o in ctx.view_layer.objects
                     if o.type == 'MESH' and o.visible_get()}
        self.groups = expand_groups(config.get('groups'), available)
        for key in required:
            if key not in self.groups:
                raise ValueError(f"missing required mesh group {key}")
        # A mesh shared between queries is evaluated once. Batch by group membership.
        self.trees = {k: [] for k in required}
        batches = {}
        for name in sorted(set().union(*(self.groups[k] for k in required))):
            keys = tuple(k for k in required if name in self.groups[k])
            batches.setdefault(keys, []).append(available[name].evaluated_get(graph))
        for keys, objects in batches.items():
            tree = mesh_tree(objects)
            for key in keys:
                self.trees[key].append(tree)
        self.source = dict(blend=Path(bpy.data.filepath).name, blender=bpy.app.version_string,
                           frame=frame, scene=ctx.scene.name, view_layer=ctx.view_layer.name,
                           graph=graph.mode, scale_length=ctx.scene.unit_settings.scale_length,
                           groups={k: self.groups[k] for k in sorted(required)})

    def cast(self, group, origin, direction, max_distance):
        from mathutils import Vector
        ray = Vector(direction)
        if not ray.length or max_distance <= 0:
            raise ValueError("zero direction or non-positive ray length")
        ray.normalize()
        best = None
        for tree, names, ends in self.trees[group]:
            p, normal, i, distance = tree.ray_cast(origin, ray, max_distance)
            if p is not None and (best is None or distance < best.distance):
                best = Hit(tuple(p), tuple(normal), names[bisect_right(ends, i)], distance)
                max_distance = distance
        return best


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate key {name!r}")
        result[name] = value
    return result


def validate(config, section):
    if not isinstance(config, dict) or not isinstance(config.get(section), dict):
        raise ValueError(f"missing {section} configuration")
    z = config.get('z_range')
    if not vector(z, 2) or z[0] >= z[1] or not finite(z[1] - z[0]):
        raise ValueError("invalid z_range, expected [min, max]")
    routes = config.get('routes', {})
    if not isinstance(routes, dict) or (not routes and section != 'layout'):
        raise ValueError("named routes required")
    for name, points in routes.items():
        if not name.strip():
            raise ValueError("unnamed route")
        sample_route(points, 1e30)
    required = ['ground', {'layout': 'buildings', 'traversal': 'obstacles',
                           'visibility': 'sight'}[section]]
    if section == 'visibility':
        targets = config[section].get('targets')
        if not isinstance(targets, dict) or not targets:
            raise ValueError("visibility.targets required")
        for target in targets.values():
            if not isinstance(target, dict) or not isinstance(target.get('group'), str):
                raise ValueError("each target needs a group")
            required.append(target['group'])
    return sorted(set(required))


def run(section, check, suffix):
    import bpy
    try:
        args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
        if len(args) != 2 or not bpy.data.filepath:
            raise ValueError("open a saved .blend and supply -- CONFIG.json NEW_OUTPUT" + suffix)
        config_path, output = map(Path, args)
        if output.suffix.lower() != suffix or output.exists():
            raise ValueError(f"expected a new {suffix} output file")
        raw = config_path.read_bytes()
        cfg = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)
        required = validate(cfg, section)
        if 'blend' in cfg and cfg['blend'] != Path(bpy.data.filepath).name:
            raise ValueError("wrong source .blend for this configuration")
        digest = sha256()
        with Path(bpy.data.filepath).open('rb') as blend:
            for block in iter(lambda: blend.read(1024 * 1024), b''):
                digest.update(block)
        if 'blend_sha256' in cfg and cfg['blend_sha256'] != digest.hexdigest():
            raise ValueError("source contents do not match blend_sha256")
        scene = LevelScene(cfg, required)
        scene.source['blend_sha256'] = digest.hexdigest()
        scene.source['config_sha256'] = sha256(raw).hexdigest()
        result = check(scene, cfg)
        failed = False
        if suffix == '.json':
            failed = bool(result['issues'])
            result = json.dumps(dict(source=scene.source, **result), ensure_ascii=False,
                                indent=2, allow_nan=False) + '\n'
        with output.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(result)
        print(section, output, 'REVIEW' if failed else 'OK', flush=True)
    except (OSError, ValueError, OverflowError, TypeError, KeyError) as exc:
        print(f"{section}: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
    if failed:
        raise SystemExit(1)
