"""List embedded, sidecar and unresolved Blender resources without saving the file."""
from hashlib import sha256
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import blender_main, digest, fields


def external_status(raw, path, base):
    if not raw or not path.is_file():
        return "missing"
    if not raw.startswith("//") or base not in path.resolve().parents:
        return "nonportable"
    return "sidecar"


def builtin_brush_paths(bpy):
    """Resolve only the installed brush libraries actually selected by Essentials."""
    assets = bpy.utils.system_resource("DATAFILES", path="assets")
    if not assets:
        return set()
    folder = Path(assets).resolve()
    brushes = folder / "brushes"
    result = set()
    for scene in bpy.data.scenes:
        for mode in ("sculpt", "gpencil_paint", "gpencil_sculpt_paint", "gpencil_vertex_paint",
                     "gpencil_weight_paint", "vertex_paint", "weight_paint", "image_paint",
                     "curves_sculpt"):
            paint = getattr(scene.tool_settings, mode, None)
            ref = getattr(paint, "brush_asset_reference", None)
            if not ref or ref.asset_library_type != "ESSENTIALS":
                continue
            rel, sep, name = ref.relative_asset_identifier.replace("\\", "/").partition("/Brush/")
            if not sep or not name or not rel.startswith("brushes/"):
                continue
            path = (folder / rel).resolve()
            if path.parent == brushes and path.suffix == ".blend" and path.is_file():
                result.add(path)
    return result


def inspect(bpy, cfg, output):
    fields(cfg, ("require_packed",))
    packed_only = cfg.get("require_packed", False)
    if type(packed_only) is not bool:
        raise ValueError("require_packed must be boolean")
    base = Path(bpy.data.filepath).resolve().parent
    rows, issues, handled = [], [], set()
    for kind in ("images", "sounds", "fonts", "libraries", "movieclips", "cache_files", "volumes"):
        for item in getattr(bpy.data, kind):
            raw = item.filepath
            if kind == "images" and item.source in ("GENERATED", "VIEWER"):
                continue
            if kind == "fonts" and raw == "<builtin>":
                continue
            row = dict(kind=kind, name=item.name, path=raw, users=item.users)
            packed = getattr(item, "packed_file", None)
            path = Path(bpy.path.abspath(raw, library=item.library)).resolve()
            status = "packed" if packed else external_status(raw, path, base)
            row["status"] = status
            if status == "packed":
                row["sha256"] = sha256(packed.data).hexdigest()
                if not packed.size:
                    issues.append([kind, item.name, "empty_packed_data"])
            elif status == "sidecar":
                row["sha256"] = digest(path)
                if not path.stat().st_size:
                    issues.append([kind, item.name, "empty_file"])
            if status not in ("packed", "sidecar") or packed_only and not packed:
                issues.append([kind, item.name, status])
            if kind == "images":
                row.update(source=item.source, colorspace=item.colorspace_settings.name)
                if item.source != "FILE" or len(item.packed_files) > 1:
                    issues.append([kind, item.name, "verify_tiles_or_frames"])
                elif status in ("packed", "sidecar"):
                    row["size"] = list(item.size)
                    if min(item.size) < 1 or not item.has_data:
                        issues.append([kind, item.name, "unreadable_image"])
            if kind == "sounds" and status in ("packed", "sidecar"):
                row.update(sample_rate=item.samplerate, channels=item.channels)
                if not item.samplerate:
                    issues.append([kind, item.name, "unknown_sample_rate"])
            if not packed or kind == "sounds":
                handled.add(raw)
            rows.append(row)
    # An image strip reads its own file even if an Image datablock with
    # the same original path is packed. Check every element independently.
    strip_files = {}
    for scene in bpy.data.scenes:
        editor = scene.sequence_editor
        if not editor:
            continue
        for strip in editor.strips_all:
            if strip.type != "IMAGE":
                continue
            for element in strip.elements:
                raw = os.path.join(strip.directory, element.filename)
                path = Path(bpy.path.abspath(raw, library=scene.library)).resolve()
                status = external_status(raw, path, base)
                if status == "sidecar" and not path.stat().st_size:
                    status = "empty_file"
                strip_files.setdefault(raw, []).append(dict(scene=scene.name, strip=strip.name, status=status))
                if status != "sidecar" or packed_only:
                    issues.append(["image_strip", raw, status, scene.name, strip.name])
                handled.add(raw)
    # Blender can also expose strip paths that are backed by a packed Sound datablock.
    paths = sorted(set(bpy.utils.blend_paths(absolute=False, packed=False)))
    unknown = [raw for raw in paths if raw not in handled]
    brushes = builtin_brush_paths(bpy) if unknown else set()
    bundled = []
    for raw in unknown:
        path = Path(raw)
        if not raw.startswith("//") and path.is_absolute() and path in brushes:
            bundled.append(raw)
        else:
            issues.append(["blend_paths", raw, "verify_unclassified_path"])
    return dict(resources=rows, blend_paths=paths, builtin_brushes=bundled, image_strips=strip_files,
                issues=issues, require_packed=packed_only,
                scope="Datablocks, first embedded file hash, image load, strip file presence and audio metadata. "
                      "Check packed playback independently, including strip paths, tile sets and sequences.")


if __name__ == "__main__":
    blender_main("asset_audit", inspect)
