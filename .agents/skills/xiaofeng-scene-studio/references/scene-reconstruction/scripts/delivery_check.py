"""Verify a portable file manifest, static offline links, images and decoded movie streams."""
import argparse
import base64
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import unquote, urlsplit

from PIL import Image

from check_common import digest, fields, local_file, read, write_new
from image_compare import compare, LUMA
from level_scene import unique


def has_text(row, key):
    return isinstance(row, dict) and isinstance(row.get(key), str) and bool(row[key].strip())


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = set()
        self.script_refs = set()
        self.viewer = False
        self.legacy_title = False
        self.legacy_cards = False
        self.ids = set()
        self.payloads = []
        self.script_type = None
        self.initialized = False
        self.closed = False

    def css(self, text):
        self.refs.update(re.findall(r"""url\(\s*['"]?([^'")]+?)['"]?\s*\)""", text, re.I))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "html" and values.get("data-viewer") == "xiaofeng-scene-studio":
            self.viewer = True
        if tag == "script":
            self.script_type = (values.get("type") or "").lower().strip()
            if self.script_type == "application/json" and values.get("id") == "data":
                self.script_type = "book"
        for key, value in attrs:
            if key in {"src", "href", "poster"} or (tag, key) == ("object", "data"):
                self.refs.add(value or "")
            if key == "srcset" and value:
                # The comma between a data URL's media type and payload is part of the URL.
                self.refs.update(re.findall(r"(?:^|,)\s*(data:\S*[^\s,]|[^,\s]+)", value, re.I))
            if key == "style" and value:
                self.css(value)

    def handle_endtag(self, tag):
        if tag == "script":
            self.script_type = None
        if tag == "html":
            self.closed = True

    def handle_data(self, text):
        if self.lasttag == "title" and text.strip() == "同机位试拍对照":
            self.legacy_title = True
        elif self.lasttag == "title" and text.strip() == "Blender A/B 试拍对照":
            self.legacy_cards = True
        elif self.lasttag == "style":
            self.css(text)
        elif self.script_type == "book":
            self.payloads.append(text)
        elif self.script_type in ("", "module", "text/javascript", "application/javascript"):
            # The 1.6 page stored plain JSON in a JavaScript assignment. Never evaluate it.
            if self.legacy_cards and "shots" in self.ids:
                match = re.match(r"\s*const book\s*=\s*", text)
                if match:
                    start = match.end()
                    _, end = json.JSONDecoder().raw_decode(text, start)
                    self.payloads.append(text[start:end])
                    self.initialized = "book.shots" in text[end:]
                    return
            # Ordinary galleries store paths in inline JavaScript arrays. Do not
            # re-scan HTML attributes, captions or embedded book metadata as paths.
            # The first argument here is a namespace identifier, not a fetch.
            text = re.sub(r"""\bcreateElementNS\s*\(\s*['"][^'"]*['"]\s*,""", "(", text)
            self.script_refs.update(re.findall(
                r"""['"]([^'"<>\n]+\.(?:png|webp|jpg|jpeg|gif|svg|mp4|webm|wav|woff2?|css|js|html?|json|md)(?:[?#][^'"]*)?)['"]""",
                text, re.I))
            self.script_refs.update(re.findall(r"""['"]((?:https?:)?//[^'"\s]+)['"]""", text, re.I))
            if "book.shots" in text and "select(0)" in text:
                self.initialized = True

    def book(self):
        # Older exports have no marker. A matching title alone is not a book.
        cards = self.legacy_cards and "shots" in self.ids
        if not (self.viewer or cards or (self.legacy_title and ("choices" in self.ids or self.payloads))):
            return None
        controls = {"stage", "choices", "ratio", "left", "right", "metrics", "title", "meta",
                    "error", "aLabel", "bLabel", "a", "b", "reset", "crop", "mark"}
        if cards:
            controls = {"shots", "title", "meta"}
        if (not self.closed or not self.initialized or len(self.payloads) != 1
                or not controls <= self.ids):
            raise ValueError("incomplete comparison viewer")
        book = json.loads(self.payloads[0], object_pairs_hook=unique)
        if (not has_text(book, "title") or not has_text(book, "engine") or not isinstance(book.get("shots"), list)
                or not book["shots"] or not isinstance(book.get("sources"), list)
                or len(book["sources"]) != 2 or not all(has_text(s, "blend") for s in book["sources"])):
            raise ValueError("missing comparison shots or sources")
        seen = set()
        for shot in book["shots"]:
            if (not has_text(shot, "camera") or type(shot.get("frame")) is not int
                    or not isinstance(shot.get("regions"), dict) or not shot["regions"]
                    or not all(has_text(shot.get(side), "label") for side in ("before", "after"))):
                raise ValueError("incomplete comparison shot")
            key = (shot["camera"], shot["frame"])
            if key in seen:
                raise ValueError("duplicate comparison shot")
            seen.add(key)
        return book


def embedded_book(text):
    parser = Resources()
    parser.feed(text)
    parser.close()
    return parser.book()


def check_pair(row):
    planes = []
    for side in ("before", "after"):
        item = row[side]
        if not isinstance(item["src"], str):
            raise ValueError("invalid embedded PNG source")
        prefix, encoded = item["src"].split(",", 1)
        binary = base64.b64decode(encoded, validate=True)
        if prefix != "data:image/png;base64" or sha256(binary).hexdigest() != item["sha256"]:
            raise ValueError("embedded PNG digest mismatch")
        with Image.open(BytesIO(binary)) as im:
            if im.format != "PNG" or list(im.size) != row["size"]:
                raise ValueError("embedded PNG dimensions mismatch")
            planes.append(im.convert("RGB"))

    # Reuse the same pixel rounding and strict threshold comparisons as the
    # generator. A valid PNG hash alone says nothing about a displayed verdict.
    specs = {}
    for name, area in row["regions"].items():
        box = area["box_px"]
        if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box):
            raise ValueError("invalid pixel box")
        specs[name] = dict(box=[v / dim for v, dim in zip(box, planes[0].size * 2)],
                           goal=area["goal"], tolerance=area["tolerance"])
        if "exclude_polygon" in area:
            specs[name]["exclude_polygon"]=area["exclude_polygon"]
    if all("rgb_peak" not in x for x in row["regions"].values()):
        # Keep older brightness-only observations readable. Never certify RGB protection from luma.
        planes = [plane.convert("L", LUMA) for plane in planes]
    measured = compare(*planes, specs)
    for name, region in measured["regions"].items():
        region["box_px"] = list(region["box_px"])
        if region != row["regions"][name] or region["pass"] is not row["regions"][name]["pass"]:
            raise ValueError(f"comparison region mismatch: {row['camera']} / {name}")
    if measured["pass"] is not row["pass"]:
        raise ValueError("comparison verdict mismatch")


def offline(page, root):
    text = page.read_text(encoding="utf-8-sig")
    parser = Resources()
    parser.feed(text)
    parser.close()
    errors, candidates, count = [], [], 0
    for ref in sorted(parser.refs | parser.script_refs):
        if ref.startswith("#") or ref[:5].lower() == "data:":
            continue
        try:
            url = urlsplit(ref)
            if not ref or url.scheme or url.netloc or not url.path or url.path.startswith(("/", "\\")):
                raise ValueError("external or invalid reference")
            rel = (page.parent.relative_to(root) / unquote(url.path)).as_posix()
            local_file(root, rel)
            count += 1
        except (ValueError, OSError) as exc:
            message = str(exc)
            if ref not in parser.refs:
                # A gallery may prepend a directory at runtime. Keep the review
                # signal without claiming that a bare filename is a broken URL.
                candidates.append(ref[:200])
                message = "check inline script path construction: " + message
            errors.append([ref[:200], message])
    embedded = 0
    book = parser.book()
    if book is not None:
        for row in book["shots"]:
            check_pair(row)
            embedded += 2
    result = dict(local_refs=count, embedded=embedded, errors=errors)
    if candidates:
        result["script_candidates"] = candidates
    return result


def decoder():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        raise ValueError("decoder unavailable, specify --ffmpeg")


def decode(path, exe):
    cmd = [exe or decoder(), "-nostdin", "-hide_banner", "-nostats", "-xerror", "-progress", "pipe:1",
           "-i", str(path), "-map", "0:v:0", "-map", "0:a?", "-vsync", "0", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True)
    frames = re.findall(rb"(?m)^frame=\s*(\d+)", proc.stdout)
    streams = proc.stderr.split(b"Stream mapping:")[0]
    if proc.returncode or not frames or int(frames[-1]) < 1 or b"progress=end" not in proc.stdout:
        raise ValueError("decode failed: " + proc.stderr[-350:].decode("utf-8", "replace"))
    return dict(frames=int(frames[-1]), audio_streams=len(re.findall(rb"Stream #.+?: Audio:", streams)))


def check(root, config, ffmpeg=None):
    root = root.resolve()
    fields(config, ("files",), ("files",))
    if not isinstance(config["files"], list) or not config["files"]:
        raise ValueError("provide nonempty files list")
    files, issues = {}, []
    for spec in config["files"]:
        fields(spec, ("file", "sha256", "size", "frames", "audio_streams", "version", "kind"), ("file",))
        rel = spec["file"]
        if not isinstance(rel, str) or rel in files:
            raise ValueError("expected distinct file names")
        row = files[rel] = {k: spec[k] for k in ("version", "kind") if k in spec}
        try:
            path = local_file(root, rel)
            suffix = path.suffix.lower()
            row["sha256"] = digest(path)
            if spec.get("kind") == "comparison" and suffix not in (".html", ".htm"):
                raise ValueError("comparison requires an HTML file")
            if suffix in (".html", ".htm"):
                row.update(offline(path, root))
                if spec.get("kind") == "comparison" and not row["embedded"]:
                    raise ValueError("expected comparison with embedded PNG pairs")
                if row["errors"]:
                    issues.append([rel, "offline_references", len(row["errors"])])
            elif suffix in (".png", ".jpg", ".jpeg", ".webp"):
                with Image.open(path) as image:
                    image.load()
                    row["size"] = list(image.size)
            elif suffix in (".mp4", ".webm", ".mov", ".mkv", ".avi"):
                row.update(decode(path, ffmpeg))
            for field in ("sha256", "size", "frames", "audio_streams"):
                if field in spec and (field not in row or row[field] != spec[field]):
                    issues.append([rel, field, spec[field], row.get(field)])
        except (ValueError, OSError, KeyError, TypeError, OverflowError, Image.DecompressionBombError) as exc:
            issues.append([rel, str(exc)])
    return dict(files=files, issues=issues, scope="Declared files, direct static page references, "
                "comparison PNGs and region measurements, full video decode. Check dynamic JS, linked pages, "
                "Markdown links and external Blender assets separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()
    try:
        if not args.root.is_dir() or args.output.suffix.lower() != ".json" or args.output.exists():
            raise ValueError("expected delivery directory and new .json report")
        report = check(args.root, read(args.manifest), args.ffmpeg)
        write_new(args.output, dict(manifest_sha256=digest(args.manifest), **report))
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(len(report["files"]), "files", len(report["issues"]), "issues")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
