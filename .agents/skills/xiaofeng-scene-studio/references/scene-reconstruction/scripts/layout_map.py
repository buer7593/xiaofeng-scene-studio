"""Orthographic survey of evaluated geometry with proposed route overlays."""
from html import escape
import json
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

PAPER = "#f8f6ee"
INK = "#162e35"
VOID = "#132735"
BUILDING = "#ffe5ae"
ROUTES = ("#ff8646", "#63e5f7", "#eea9ff", "#caff71", "#ffd55f", "#ffc8bf")
RAMP = ("#224560", "#286077", "#357d84", "#55958c", "#80a68f", "#a2b593", "#c7c29e", "#ded1ad")


def _name(value):
    if not isinstance(value, str) or not value.strip() or not value.replace("　", " ").isprintable():
        raise ValueError("expected printable, nonempty map label")
    return escape(value)


def _vector(value, size):
    if (not isinstance(value, list) or len(value) != size
            or not all(type(n) in (int, float) and math.isfinite(n) for n in value)):
        raise ValueError(f"expected {size} finite world coordinates")
    return value


def _survey(scene, x0, y1, dx, dy, nx, ny, z0, z1):
    """Store ground separately so a building does not change the elevation scale."""
    rows = []
    low, high = math.inf, -math.inf
    roofs = 0
    for row in range(ny):
        line = []
        y = y1 - (row + .5) * dy
        for col in range(nx):
            origin = (x0 + (col + .5) * dx, y, z1)
            g = scene.cast("ground", origin, (0, 0, -1), z1 - z0)
            b = scene.cast("buildings", origin, (0, 0, -1), z1 - z0)
            z = g.point[2] if g is not None else None
            if z is not None:
                low, high = min(low, z), max(high, z)
            roof = b is not None and (z is None or b.point[2] >= z)
            roofs += int(roof)
            line.append(BUILDING if roof else z)
        rows.append(line)
    if not math.isfinite(low) or not math.isfinite(high) or not roofs:
        raise ValueError("no ground or visible building samples; check groups, bounds, z_range and resolution")
    # BVH intersections use floats. Fitting the full ramp to their rounding
    # noise makes a perfectly level floor look like rough terrain.
    if high - low <= max(abs(z1), z1 - low) * 8 * 2**-23:
        low = high = (low + high) / 2
    return rows, low, high


def _bands(rows, low, high):
    # One path per color. Merge horizontally adjacent cells to keep SVGs compact.
    paths = {}
    for j, row in enumerate(rows):
        start = 0
        last = None
        for i, z in enumerate(row + [None]):
            if z == BUILDING or z is None:
                color = z
            elif high == low:
                color = RAMP[0]
            else:
                color = RAMP[min(len(RAMP) - 1, int((z - low) / (high - low) * len(RAMP)))]
            if color != last:
                if last is not None:
                    paths.setdefault(last, []).append(f"M{start} {j}H{i}v1H{start}Z")
                last, start = color, i
    roofs = paths.pop(BUILDING)
    return ("".join(f'<path fill="{color}" d="{"".join(cmds)}"/>' for color, cmds in paths.items())
            + f'<path fill="{BUILDING}" d="{"".join(roofs)}" stroke="{INK}" stroke-width="2" '
              'paint-order="stroke fill" vector-effect="non-scaling-stroke"/>')


def _offset(point, used, w, h):
    """Separate close label numbers without changing their surveyed anchor."""
    x, y = point
    for r in (0, 30, 60, 90):
        for i in range(8 if r else 1):
            u = x + r * math.cos(i * math.pi / 4)
            v = y + r * math.sin(i * math.pi / 4)
            if (0 <= u <= w and 0 <= v <= h
                    and all(math.hypot(u - a, v - b) > 27 for a, b in used)):
                return u, v
    raise ValueError("labels too close; reduce density or use a smaller survey area")


def layout_map(scene, config):
    """Return a self-contained SVG. Positions and lengths use scene world units."""
    x0, y0, x1, y1 = _vector(config.get("bounds"), 4)
    z0, z1 = _vector(config.get("z_range"), 2)
    sx, sy = x1 - x0, y1 - y0
    if min(sx, sy, z1 - z0) <= 0 or not math.isfinite(sx + sy + (z1 - z0)):
        raise ValueError("bounds and z_range must have finite positive spans")
    options = config.get("layout", {})
    if not isinstance(options, dict) or set(options) - {"title", "unit", "labels", "resolution"}:
        raise ValueError("layout expects title, unit, labels and resolution")
    unit = options.get("unit", "BU")
    title = options.get("title", "关卡布局")
    res = options.get("resolution", 320)
    labels = options.get("labels", {})
    routes = config.get("routes", {})
    if type(res) is not int or not 32 <= res <= 768:
        raise ValueError("layout.resolution must be an integer between 32 and 768")
    if not isinstance(routes, dict) or not isinstance(labels, dict):
        raise ValueError("routes and layout.labels must be name-to-coordinate mappings")
    for name in [title, unit, *labels, *routes]:
        _name(name)
    if len(unit) > 10:
        raise ValueError("layout.unit must be a short unit symbol")
    scale = min(880 / sx, 920 / sy)
    w, h = sx * scale, sy * scale
    nx, ny = (max(1, round(n / max(sx, sy) * res)) for n in (sx, sy))

    def place(point):
        x, y = _vector(point, 2)
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            raise ValueError(f"map point outside bounds: {point}")
        return (x - x0) * scale, (y1 - y) * scale

    points = {name: place(xy) for name, xy in labels.items()}
    lines = {}
    for name, route in routes.items():
        if not isinstance(route, list) or len(route) < 2:
            raise ValueError("each route needs at least two [x, y] points")
        lines[name] = [place(p) for p in route]

    dx, dy = sx / nx, sy / ny
    rows, low, high = _survey(scene, x0, y1, dx, dy, nx, ny, z0, z1)
    side = max(w, 185) + 34
    width, height = math.ceil(side + 338), math.ceil(max(h + 181, 410 + 33 * (len(points) + len(lines))))
    source = json.dumps(getattr(scene, "source", {}), ensure_ascii=True, allow_nan=False)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Microsoft YaHei, sans-serif" fill="{INK}">',
           f'<title>{_name(title)}</title><metadata>{escape(source, quote=False)}</metadata>',
           f'<rect width="100%" height="100%" fill="{PAPER}"/>']
    add = out.append

    def text(x, y, s, size=15, bold=False, anchor="start", room=275):
        size = min(size, room / max(1, len(s)))
        weight = 700 if bold else 400
        add(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size:g}" '
            f'font-weight="{weight}">{_name(s)}</text>')

    def pin(x, y, i):
        add(f'<circle cx="{x:g}" cy="{y:g}" r="12" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')
        text(x, y + 5, str(i), 13, True, "middle", 21)

    text(26, 43, title, 24, True, room=width - 255)
    text(width - 26, 41, "正射投影     ↑ +Y     → +X", 15, True, "end")
    add(f'<g transform="translate(26 74)"><rect width="{w:g}" height="{h:g}" fill="{VOID}"/>')
    add(f'<g transform="scale({w / nx:.9g} {h / ny:.9g})" shape-rendering="crispEdges">')
    add(_bands(rows, low, high))
    add('</g>')
    text(side, 26, f"地面高程 · {unit}", 17, True)
    for i, color in enumerate(RAMP if low < high else [RAMP[0]]):
        length = 34 if low < high else 272
        add(f'<rect x="{side + i * length:g}" y="42" width="{length}" height="14" fill="{color}"/>')
    text(side, 77, f"{low:.5g}")
    if low < high:
        text(side + 272, 77, f"{high:.5g}", anchor="end")
    for y, color, hint in [(96, BUILDING, "建筑顶投影（含屋檐）"), (124, VOID, "未命中地面或建筑")]:
        add(f'<rect x="{side:g}" y="{y}" width="24" height="16" fill="{color}" stroke="{INK}"/>')
        text(side + 34, y + 14, hint)
    y = 181
    if lines:
        text(side, y, "拟查路线 · 不代表通行结论", 16, True)
        for i, (name, path) in enumerate(lines.items()):
            y += 33
            color = ROUTES[i % len(ROUTES)]
            dash = ' stroke-dasharray="9 5"' if i // len(ROUTES) % 2 else ""
            coords = " ".join(f"{u:.2f},{v:.2f}" for u, v in path)
            for stroke, thickness in [(INK, 8), (color, 4)]:
                add(f'<g stroke="{stroke}" stroke-width="{thickness}" stroke-linejoin="round" fill="none">')
                add(f'<polyline points="{coords}"{dash}/><path d="M{side:g} {y-5}h31"{dash}/></g>')
            text(side + 42, y, name, room=232)
        y += 43
    if points:
        text(side, y, "位置索引", 16, True)
        used = []
        for name, anchor in points.items():
            u, v = _offset(anchor, used, w, h)
            if (u, v) != anchor:
                x, yy = anchor
                add(f'<path d="M{x:g} {yy:g}L{u:g} {v:g}" stroke="{INK}" stroke-width="2"/>')
                add(f'<circle cx="{x:g}" cy="{yy:g}" r="3" fill="{INK}" stroke="{PAPER}"/>')
            used.append((u, v))
        for i, (name, (u, v)) in enumerate(zip(points, used), 1):
            y += 33
            pin(u, v, i)
            pin(side + 13, y - 5, i)
            text(side + 42, y, name, room=232)

    # Scale the bar in world units, even on a non-square raster.
    target = sx * .28
    decade = 10 ** math.floor(math.log10(target))
    bar = max(k * decade for k in (1, 2, 5) if k * decade <= target)
    add(f'<path d="M0 {h+26:g}v8h{bar * scale:g}v-8" fill="none" stroke="{INK}" stroke-width="2"/>')
    text(bar * scale + 12, h + 39, f"{bar:g} {unit}", 14, True)
    text(0, h + 70, f"X [{x0:g}, {x1:g}]    Y [{y0:g}, {y1:g}]", 14, room=max(w, 185))
    y = height - 144
    text(side, y, f"网格  {nx} × {ny}    Z [{z0:g}, {z1:g}]")
    text(side, y + 26, f"每格  {dx:.3g} × {dy:.3g} {unit}")
    text(side, y + 52, "格心垂直取样，细部或下层可能缺失。", 13)
    add("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    from level_scene import run
    run("layout", layout_map, ".svg")
