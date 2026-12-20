"""Build one self-contained offline A/B viewer from one or two render_probe manifests."""
import argparse
from base64 import b64encode
import json
from pathlib import Path

from check_common import digest, local_file, read
from image_compare import compare, read_luma

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "comparison.html"


def index(data):
    rows = {}
    for row in data["shots"]:
        key = row["camera"], row["frame"]
        if key in rows or not row.get("signature"):
            raise ValueError(f"duplicate or uncalibrated shot: {key}")
        rows[key] = row
    if not rows:
        raise ValueError("empty shot list")
    return rows


def frame(root, item, label):
    path = local_file(root, item["file"])
    if digest(path) != item["sha256"]:
        raise ValueError(f"changed image: {path.name}")
    plane = read_luma(path)
    src = "data:image/png;base64," + b64encode(path.read_bytes()).decode("ascii")
    return plane, dict(src=src, sha256=item["sha256"], label=label + f' {item["exposure"]:+.2f} EV')


def build(manifest, candidate=None, regions=None):
    first = read(manifest)
    second = read(candidate) if candidate else first
    left, right = index(first), index(second)
    if left.keys() != right.keys():
        raise ValueError("camera/frame sets differ")
    names = [x["source"]["blend"] for x in (first, second)]
    title = " / ".join(names) if candidate else names[0]
    engine = " / ".join(dict.fromkeys(f'{d["engine"]} · {d["samples"]} spp' for d in (first, second)))
    shots = []
    if regions is not None and (not isinstance(regions, dict) or set(regions) != {k[0] for k in left}):
        raise ValueError("supply regions for every camera")
    for key, a in left.items():
        b = right[key]
        if a["signature"] != b["signature"] or a["resolution"] != b["resolution"]:
            raise ValueError(f"unmatched camera or framing: {key}")
        old, before = frame(manifest.parent, a["before"], names[0] if candidate else "基准")
        new, after = frame((candidate or manifest).parent, b["before" if candidate else "after"],
                           names[1] if candidate else "候选")
        if list(old.size) != a["resolution"]:
            raise ValueError("manifest resolution differs from PNG")
        boxes = regions[key[0]] if regions is not None else {"全图": dict(goal="observe", box=[0, 0, 1, 1])}
        result = compare(old, new, boxes)
        # Keep the in-memory payload identical to its JSON round trip.
        result["size"] = list(result["size"])
        for region in result["regions"].values():
            region["box_px"] = list(region["box_px"])
        shots.append(dict(camera=key[0], frame=key[1], before=before, after=after, **result))
    return dict(title=title, engine=engine, shots=shots, sources=[first["source"], second["source"]])


def render(book):
    payload = json.dumps(book, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__COMPARISON__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", type=Path, help="compare base exposures of two projects")
    parser.add_argument("--regions", type=Path, help="camera name to image_compare region definitions")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".html" or args.output.exists():
            raise ValueError("use a new .html path")
        book = build(args.manifest, args.candidate, read(args.regions) if args.regions else None)
        page = render(book)
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            f.write(page)
        for shot in book["shots"]:
            print(shot["camera"], shot["frame"], json.dumps(shot["regions"], ensure_ascii=False))
        return int(not all(s["pass"] for s in book["shots"]))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
