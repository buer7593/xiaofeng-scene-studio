"""Small shared helpers for offline checks and disposable Blender processes."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

from level_scene import unique


def digest(path):
    with path.open("rb") as stream:
        out = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            out.update(block)
    return out.hexdigest()


def local_file(root, rel):
    """Only accept existing descendants. Offline manifests use slash-separated paths."""
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or PureWindowsPath(rel).anchor:
        raise ValueError(f"expected a relative path: {rel}")
    path = (root / rel).resolve()
    if root.resolve() not in path.parents or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"missing, empty or outside package: {rel}")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def fields(data, allowed, required=()):
    if not isinstance(data, dict) or set(data) - set(allowed) or set(required) - set(data):
        raise ValueError(f"expected fields {allowed}, required {required}")


def write_new(path, data):
    raw = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(raw + "\n")


def blender_main(tool, check, *, directory=False):
    import bpy

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    try:
        if not bpy.app.background or len(args) != 2 or not bpy.data.filepath:
            raise ValueError("run in background on a saved .blend with -- CONFIG.json NEW_OUTPUT")
        config, output = map(Path, args)
        if output.exists() or not output.parent.is_dir() or (not directory and output.suffix.lower() != ".json"):
            raise ValueError("supply an unused output in an existing folder")
        cfg = read(config)
        blend = Path(bpy.data.filepath)
        scene = bpy.context.scene
        source = dict(blend=blend.name, blend_sha256=digest(blend), config_sha256=digest(config),
                      blender=bpy.app.version_string, scene=scene.name, view_layer=bpy.context.view_layer.name)
        for key in ("blend", "blend_sha256"):
            if key in cfg and cfg.pop(key) != source[key]:
                raise ValueError(f"wrong {key}")
        result = check(bpy, cfg, output)
        write_new(output / "shots.json" if directory else output, dict(source=source, **result))
    except (OSError, ValueError, OverflowError, TypeError, KeyError, RuntimeError) as exc:
        print(f"{tool}: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
    print(tool, output, "REVIEW" if result.get("issues") else "OK", flush=True)
    if result.get("issues"):
        raise SystemExit(1)
