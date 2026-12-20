"""Probe landmark sightlines on the approach and the return, at a given eye height."""
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from level_scene import finite, sample_route, vector


def _intervals(scene, samples, z_range, eye_height, fov, target):
    """At route vertices, use the incoming heading, before the visitor turns."""
    lo, hi = z_range
    group, point = target['group'], target['point']
    counts = dict(visible=0, blocked=0, outside=0, no_ground=0, miss=0)
    spans = []
    for x, y, fx, fy, s in samples:
        ground = scene.cast('ground', (x, y, hi), (0, 0, -1), hi - lo)
        blocker = None
        if not ground:
            state = 'no_ground'
        else:
            eye = (x, y, ground.point[2] + eye_height)
            ray = tuple(a - b for a, b in zip(point, eye))
            dx, dy, _ = ray
            # A vertical ray has no azimuth. atan2 on signed zeros can turn
            # the same landmark from visible to outside on the return leg.
            angle = (abs(math.degrees(math.atan2(fx * dy - fy * dx, fx * dx + fy * dy)))
                     if dx or dy else 0.0)
            distance = math.hypot(*ray)
            if angle > fov / 2 + 1e-7:
                state = 'outside'
            elif not distance or not scene.cast(group, eye, ray, distance + 1e-4):
                state = 'miss'
            else:
                hit = scene.cast('sight', eye, ray, distance + 1e-4)
                if not hit:
                    state = 'miss'
                elif hit.name in scene.groups[group]:
                    state = 'visible'
                else:
                    state, blocker = 'blocked', hit.name
        counts[state] += 1
        if spans and (spans[-1]['state'], spans[-1]['blocker']) == (state, blocker):
            spans[-1]['to_s'] = s
            spans[-1]['samples'] += 1
        else:
            spans.append(dict(state=state, blocker=blocker, from_s=s, to_s=s,
                              first_xy=[x, y], samples=1))
    return dict(counts=counts, spans=spans)


def check(scene, config):
    opts = config['visibility']
    if set(opts) != {'eye_height', 'spacing', 'fov_deg', 'targets'}:
        raise ValueError("expected eye_height, spacing, fov_deg and targets")
    height, fov = opts['eye_height'], opts['fov_deg']
    if not finite(height) or height <= 0 or not finite(fov) or not 0 < fov <= 360:
        raise ValueError("eye_height must be positive and horizontal fov_deg in (0, 360]")
    sight = set(scene.groups['sight'])
    if not sight.issuperset(scene.groups['ground']):
        raise ValueError("sight must include terrain (@ground)")
    for label, target in opts['targets'].items():
        if not label.strip() or not vector(target.get('point'), 3):
            raise ValueError(f"invalid target point {label!r}")
        if not sight.issuperset(scene.groups[target['group']]):
            raise ValueError(f"sight must include the entire target group for {label}")
    routes, issues = {}, []
    for route, points in config['routes'].items():
        directions = {}
        for direction, path in [('outbound', points), ('return', points[::-1])]:
            samples = sample_route(path, opts['spacing'])
            results = {}
            for name, target in opts['targets'].items():
                report = _intervals(scene, samples, config['z_range'], height, fov, target)
                results[name] = report
                for kind in ('no_ground', 'miss'):
                    count = report['counts'][kind]
                    if count:
                        issues.append(dict(route=route, direction=direction, target=name,
                                           kind=kind, samples=count))
            directions[direction] = results
        routes[route] = dict(length=samples[-1][-1], samples=len(samples), **directions)
    return dict(parameters=opts, routes=routes, issues=issues,
                scope="One ray per target, horizontal field only. Distances start at each "
                      "departure. Blocked or outside may be intentional. No fog, opacity, "
                      "screen size, recognition, gameplay or passability test.")


if __name__ == '__main__':
    from level_scene import run
    run('visibility', check, '.json')
