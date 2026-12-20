"""Compare display luma in aligned, normalized regions of two 8-bit PNGs."""
import argparse
from bisect import bisect_left
from itertools import accumulate
import json
import math
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:
    raise SystemExit("image_compare requires Pillow in the selected Python environment.")

LUMA = (0.2126, 0.7152, 0.0722, 0.0)


def read_luma(path):
    with path.open("rb") as stream:
        header = stream.read(26)
        # Pillow can silently reduce 16-bit RGB PNGs to 8 bits on open.
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[24:26] not in (b"\x08\x02", b"\x08\x06"):
            raise ValueError(f"{path}: expected 8-bit RGB or RGBA PNG")
        stream.seek(0)
        with Image.open(stream) as im:
            if getattr(im, "is_animated", False):
                raise ValueError(f"{path}: use a single still frame")
            if im.mode == "RGBA" or "transparency" in im.info:
                if im.convert("RGBA").getchannel("A").getextrema() != (255, 255):
                    raise ValueError(f"{path}: composite transparency before comparing")
            return im.convert("RGB").convert("L", LUMA)


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def region_spec(name, spec, size):
    if not name.strip() or not isinstance(spec, dict) or set(spec) - {"goal", "box", "tolerance"}:
        raise ValueError(f"invalid region or unknown field: {name!r}")
    box = spec.get("box")
    goal = spec.get("goal")
    tol = spec.get("tolerance", 0)
    if goal not in ("observe", "protect", "brighten", "darken") or not number(tol) or tol < 0:
        raise ValueError(f"{name}: invalid goal or tolerance")
    if not isinstance(box, list) or len(box) != 4 or not all(number(x) and 0 <= x <= 1 for x in box):
        raise ValueError(f"{name}: expected four coordinates in [0, 1]")
    pixels = tuple(round(x * dim) for x, dim in zip(box, size * 2))
    if pixels[0] >= pixels[2] or pixels[1] >= pixels[3]:
        raise ValueError(f"{name}: empty or reversed pixel box")
    return pixels, goal, tol


def stats(plane):
    hist = plane.histogram()
    cdf = list(accumulate(hist))
    count = cdf[-1]
    total = sum(i * n for i, n in enumerate(hist))
    return {
        "mean": total / count,
        "p10": bisect_left(cdf, count * 0.10),
        "p95": bisect_left(cdf, count * 0.95),
    }, total


def compare(before, after, regions):
    if before.size != after.size:
        raise ValueError("image sizes differ; use aligned frames at the same resolution")
    if not isinstance(regions, dict) or not regions:
        raise ValueError("expected a nonempty JSON object of named regions")
    rows = {}
    for name, spec in regions.items():
        box, goal, tol = region_spec(name, spec, before.size)
        a, b = before.crop(box), after.crop(box)
        old, old_total = stats(a)
        new, new_total = stats(b)
        # Subtract integer totals before division to preserve strict threshold equality.
        delta = (new_total - old_total) / (a.width * a.height)
        errors, _ = stats(ImageChops.difference(a, b))
        mae = errors["mean"]
        passed = {"brighten": delta > tol, "darken": -delta > tol,
                  "protect": mae <= tol, "observe": None}[goal]
        rows[name] = {"box_px": box, "goal": goal, "tolerance": tol, "before": old,
                      "after": new, "delta": delta, "mae": mae, "pass": passed}
    return {"size": before.size, "regions": rows,
            "pass": all(r["pass"] is not False for r in rows.values())}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("regions", type=Path, help="JSON mapping names to box, goal and optional tolerance")
    args = parser.parse_args()
    try:
        regions = json.loads(args.regions.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
        report = compare(read_luma(args.before), read_luma(args.after), regions)
    except (OSError, ValueError, OverflowError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
