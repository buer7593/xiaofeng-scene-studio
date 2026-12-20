"""Generate visual alignment overlays and anchor pixel error reports using Pillow."""
import argparse
import json
from math import hypot, isfinite
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import digest, fields, read, write_new


def _edge_overlay(ref_rgb, render_rgb):
    from PIL import Image, ImageChops, ImageFilter

    ref_edge = ref_rgb.convert("L").filter(ImageFilter.FIND_EDGES)
    ren_edge = render_rgb.convert("L").filter(ImageFilter.FIND_EDGES)
    # Reference edges in cyan (G+B), render edges in red/magenta (R) so overlap turns bright white.
    zero = Image.new("L", ref_rgb.size, 0)
    ref_tint = Image.merge("RGB", (zero, ref_edge, ref_edge))
    ren_tint = Image.merge("RGB", (ren_edge, zero, ren_edge))
    return ImageChops.add(ref_tint, ren_tint)


def _draw_anchors(image, anchors):
    from PIL import ImageDraw

    out = image.copy()
    draw = ImageDraw.Draw(out)
    for item in anchors:
        ru, rv = item["ref"]
        mu, mv = item["render"]
        draw.line((ru, rv, mu, mv), fill=(255, 220, 0), width=2)
        draw.ellipse((ru - 5, rv - 5, ru + 5, rv + 5), outline=(0, 255, 255), width=2)
        draw.ellipse((mu - 5, mv - 5, mu + 5, mv + 5), outline=(255, 80, 120), width=2)
    return out


def _validate_anchors(anchors, size):
    w, h = size
    rows = []
    if anchors is None:
        return rows
    if not isinstance(anchors, list):
        raise ValueError("anchors must be a list")
    for item in anchors:
        fields(item, ("name", "ref", "render"), ("name", "ref", "render"))
        name = item["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("each anchor needs a non-empty name")
        coords = {}
        for key in ("ref", "render"):
            pt = item[key]
            if (not isinstance(pt, list) or len(pt) != 2
                    or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v) for v in pt)):
                raise ValueError(f"invalid {key} coordinate for anchor {name}")
            if not (0 <= pt[0] <= w and 0 <= pt[1] <= h):
                raise ValueError(f"{key} coordinate out of image bounds ({w}x{h}) for anchor {name}")
            coords[key] = [float(pt[0]), float(pt[1])]
        dx = coords["render"][0] - coords["ref"][0]
        dy = coords["render"][1] - coords["ref"][1]
        rows.append(dict(name=name, ref=coords["ref"], render=coords["render"],
                         dx=round(dx, 3), dy=round(dy, 3), dist_px=round(hypot(dx, dy), 3)))
    return rows


def compare_overlay(ref_path, render_path, out_dir, *, alpha=0.5, anchors=None, max_error_px=None):
    from PIL import Image, ImageChops, ImageStat

    if not isfinite(alpha) or not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be between 0 and 1")
    if max_error_px is not None and (not isfinite(max_error_px) or max_error_px <= 0):
        raise ValueError("max_error_px must be positive")
    ref_path = Path(ref_path)
    render_path = Path(render_path)
    out_dir = Path(out_dir)
    if out_dir.exists() or not out_dir.parent.is_dir():
        raise ValueError("supply an unused output folder in an existing parent directory")

    with Image.open(ref_path) as a, Image.open(render_path) as b:
        a.load()
        b.load()
        if a.size != b.size:
            raise ValueError(f"image size mismatch: {a.size} vs {b.size}")
        ref_rgb = a.convert("RGB")
        ren_rgb = b.convert("RGB")

    anchor_rows = _validate_anchors(anchors, ref_rgb.size)
    out_dir.mkdir()

    blended = Image.blend(ref_rgb, ren_rgb, alpha)
    edges = _edge_overlay(ref_rgb, ren_rgb)
    if anchor_rows:
        blended = _draw_anchors(blended, anchor_rows)
        edges = _draw_anchors(edges, anchor_rows)

    blend_out = out_dir / "overlay_blend.png"
    edges_out = out_dir / "overlay_edges.png"
    blended.save(blend_out)
    edges.save(edges_out)

    diff = ImageChops.difference(ref_rgb, ren_rgb)
    mean_abs_rgb = [round(v, 3) for v in ImageStat.Stat(diff).mean]
    mean_abs_luma = round(ImageStat.Stat(diff.convert("L")).mean[0], 3)

    issues = []
    summary = dict(count=len(anchor_rows), mean_px=None, max_px=None, worst=None)
    if anchor_rows:
        dists = [r["dist_px"] for r in anchor_rows]
        worst = max(anchor_rows, key=lambda r: r["dist_px"])
        summary = dict(count=len(anchor_rows), mean_px=round(sum(dists) / len(dists), 3),
                       max_px=worst["dist_px"], worst=worst["name"])
        if max_error_px is not None:
            for row in anchor_rows:
                if row["dist_px"] > max_error_px:
                    issues.append(dict(anchor=row["name"], dist_px=row["dist_px"], limit_px=max_error_px))

    report = dict(
        reference=dict(file=ref_path.name, size=list(ref_rgb.size), sha256=digest(ref_path)),
        render=dict(file=render_path.name, size=list(ren_rgb.size), sha256=digest(render_path)),
        outputs=dict(blend=blend_out.name, edges=edges_out.name),
        alpha=alpha,
        mean_abs_rgb=mean_abs_rgb,
        mean_abs_luma=mean_abs_luma,
        anchors=anchor_rows,
        anchor_summary=summary,
        issues=issues,
    )
    write_new(out_dir / "overlay_report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="Reference image path")
    parser.add_argument("render", help="Rendered image path (same dimensions)")
    parser.add_argument("output_dir", help="Unused output directory for overlays and report")
    parser.add_argument("--alpha", type=float, default=0.5, help="Blend factor for render image (default: 0.5)")
    parser.add_argument("--anchors", help="Optional JSON file with list of {name, ref:[u,v], render:[u,v]}")
    parser.add_argument("--max-error-px", type=float, default=None, help="Optional pixel error threshold")
    args = parser.parse_args()
    try:
        anchors = None
        if args.anchors:
            raw = read(Path(args.anchors))
            anchors = raw["anchors"] if isinstance(raw, dict) and "anchors" in raw else raw
        report = compare_overlay(args.reference, args.render, args.output_dir,
                                 alpha=args.alpha, anchors=anchors, max_error_px=args.max_error_px)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"overlay_check: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
    print("overlay_check", args.output_dir, "REVIEW" if report["issues"] else "OK", flush=True)
    if report["issues"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
