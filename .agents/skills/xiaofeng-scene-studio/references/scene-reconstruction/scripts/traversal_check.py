"""Probe specified routes against explicit walkable and blocking meshes. Z up."""
from collections import Counter
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from level_scene import sample_route


def _parameters(values):
    keys = {"radius", "height", "step", "slope_deg", "spacing"}
    if not isinstance(values, dict) or set(values)-{"section_reach"} != keys:
        raise ValueError("traversal needs radius, height, step, slope_deg and spacing")
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values.values()):
        raise ValueError("traversal limits must be finite numbers")
    if not (values["radius"] > 0 and values["spacing"] > 0 and
            0 <= values["step"] < values["height"] and 0 <= values["slope_deg"] <= 90):
        raise ValueError("require radius, spacing > 0, 0 <= step < height and slope_deg in [0, 90]")
    if values.get("section_reach",values["radius"]) < values["radius"]:
        raise ValueError("section_reach must cover at least the player radius")
    return values


def _step_bounds(a, b):
    """Signed minimum and maximum absolute residuals for the endpoint slopes."""
    dx, dy, dz = (v - u for u, v in zip(a.point, b.point))
    slopes = []
    for nx, ny, nz in (a.normal, b.normal):
        slopes.append(-(nx * dx + ny * dy) / nz if abs(nz) > 1e-7 else 0.0)
    closest = dz - min(max(slopes), max(min(slopes), dz))
    return closest, max((dz - slope for slope in slopes), key=abs)


def _check_route(scene, name, samples, z_range, p):
    lo, hi = z_range
    radius, height = p["radius"], p["height"]
    # A long downward ray loses single-precision bits even on a level floor.
    # Allow two float32 relative epsilons at the query scale. Report raw peaks.
    extent = max(max(abs(x), abs(y)) for x, y, *_ in samples)
    eps = max(1e-6 * height, 2**-22 * max(extent, abs(lo), abs(hi)))
    if 2 * eps >= min(radius, height):
        raise ValueError("insufficient precision: recenter coordinates or narrow z_range")
    counts = Counter()
    issues, active = [], {}
    grounded = supported = 0
    reach = p.get("section_reach",3*radius)
    narrowest, paired = None, 0
    max_step = max_slope = None
    prev = None

    for x, y, fx, fy, s in samples:
        current = {}

        def note(kind, point, obj, **detail):
            # Preserve the first witness and the full affected station interval.
            key = (kind, obj)
            if key in current:
                return
            if key in active:
                row = active[key]
                row["s_end"] = s
                row["stations"] += 1
            else:
                row = dict(route=name, kind=kind, s=s, s_end=s, stations=1,
                           point=list(point), object=obj, **detail)
                issues.append(row)
            current[key] = row

        def check_step(a, b, lane, depth=0):
            # A ramp on just one side of a ledge can hide the ledge if we
            # extrapolate that ramp over the entire interval. Refine only
            # where the two estimates straddle the review threshold.
            nonlocal max_step
            rise, extreme = _step_bounds(a, b)
            limit = p["step"] + eps
            if abs(rise) <= limit < abs(extreme):
                if depth == 6 or math.dist(a.point[:2], b.point[:2]) <= 4 * eps:
                    note("step_uncertain", b.point, b.name, lane=lane, start=list(a.point),
                         rise=rise, extreme=extreme)
                    return
                u, v = ((a.point[i] + b.point[i]) / 2 for i in (0, 1))
                mid = scene.cast("ground", (u, v, hi), (0, 0, -1), hi - lo)
                if mid is None:
                    note("no_ground", (u, v, None), None, lane=lane, probe="midpoint")
                    return
                check_step(a, mid, lane, depth + 1)
                check_step(mid, b, lane, depth + 1)
                return
            if lane == "previous":
                max_step = max(max_step or 0, abs(rise))
            if abs(rise) > limit:
                note("step" if lane == "previous" else "cross_step", b.point, b.name,
                     lane=lane, rise=rise, start=list(a.point))

        feet = {}
        for lane, offset in (("center", 0), ("left", radius), ("right", -radius)):
            u, v = x - fy * offset, y + fx * offset
            floor = scene.cast("ground", (u, v, hi), (0, 0, -1), hi - lo)
            if floor is None:
                note("no_ground", (u, v, None), None, lane=lane)
                continue
            feet[lane] = floor
            nx, ny, nz = floor.normal
            slope = math.degrees(math.atan2(math.hypot(nx, ny), abs(nz)))
            max_slope = max(max_slope or 0, slope)
            if slope > p["slope_deg"] + 1e-5:
                note("slope", floor.point, floor.name, lane=lane, degrees=slope)
            z = floor.point[2]
            hit = scene.cast("obstacles", (u, v, z + eps), (0, 0, 1), height - 2 * eps)
            if hit:
                clearance = hit.point[2] - z
                kind = "low_contact" if clearance <= p["step"] + eps else "headroom"
                note(kind, hit.point, hit.name, lane=lane, clearance=clearance)

        center = feet.get("center")
        supported += len(feet) == 3
        if center:
            grounded += 1
            for lane, other in (("previous", prev), ("left", feet.get("left")),
                                ("right", feet.get("right"))):
                if other is None:
                    continue
                a, b = (other, center) if lane == "previous" else (center, other)
                check_step(a, b, lane)

            # Side walls, end caps and thin walls between consecutive stations.
            for h in (height * 0.05, height * 0.5, height - eps):
                origin = (x, y, center.point[2] + h)
                sides = {}
                for lane,dx,dy in (("front",fx,fy),("back",-fx,-fy),("left",-fy,fx),("right",fy,-fx)):
                    lateral = lane in ("left","right")
                    hit = scene.cast("obstacles", origin, (dx, dy, 0), reach if lateral else radius)
                    if lateral and hit:
                        sides[lane] = dict(object=hit.name, point=list(hit.point), distance=hit.distance)
                    if hit and hit.distance < radius - eps:
                        note("obstacle", hit.point, hit.name, probe="radial",
                             probe_height=h, distance=hit.distance)
                if len(sides)==2:
                    paired+=1
                    dl,dr = (sides[k]["distance"] for k in ("left","right"))
                    width = dl+dr
                    if narrowest is None or width<narrowest["width"]:
                        kind = ("narrow" if width < 2*radius-2*eps else
                                "off_center" if min(dl,dr) < radius-eps else "fits_section")
                        narrowest = dict(s=s,center=list(origin),height=h,width=width,
                                         width_margin=width-2*radius,classification=kind,**sides)
                if prev:
                    delta = tuple(a - b for a, b in zip(prev.point, center.point))
                    hit = scene.cast("obstacles", origin, delta, math.hypot(*delta))
                    if hit:
                        note("obstacle", hit.point, hit.name, probe="segment",
                             probe_height=h, distance=hit.distance)
        prev = center  # A missing station breaks the chain of step measurements.
        active = current
        counts.update({kind for kind, obj in current})

    # A gap elsewhere must not suppress a detected obstruction.
    uncertain={"no_ground","step_uncertain"}
    hazards={k:v for k,v in counts.items() if v and k not in uncertain}
    unresolved={k:v for k,v in counts.items() if v and k in uncertain}
    status="flagged" if hazards else "unknown" if unresolved else "clear"
    return dict(length=samples[-1][-1], linear_epsilon=eps, samples=len(samples), grounded=grounded,
                supported=supported, status=status, narrowest=narrowest,
                coverage_incomplete=bool(counts["no_ground"]), hazards=hazards, unresolved=unresolved,
                section_reach=reach,two_sided_samples=paired,issue_counts=dict(sorted(counts.items())),
                max_step=max_step, max_slope_deg=max_slope), issues


def check(scene, config):
    """Station counts by issue kind. Unobserved ground never counts as a pass."""
    params = _parameters(config.get("traversal"))
    routes, issues = {}, []
    if not config.get("routes"):
        raise ValueError("traversal needs at least one route")
    for name, points in config["routes"].items():
        samples = sample_route(points, params["spacing"])
        routes[name], rows = _check_route(scene, name, samples, config["z_range"], params)
        issues.extend(rows)
    return dict(parameters=params, routes=routes, issues=issues,
                scope="Highest specified ground at center and sides. Counts refer to stations. "
                      "Ambiguous step estimates are bisected up to six times. Static ray samples only. "
                      "Step is residual rise after local slope correction. Verify joints and "
                      "low contacts against foot size. Missing support may indicate a gap, "
                      "wrong selection or Z range. Widths require both side hits at the same height. No continuous sweep.")


if __name__ == "__main__":
    from level_scene import run
    run("traversal", check, ".json")
