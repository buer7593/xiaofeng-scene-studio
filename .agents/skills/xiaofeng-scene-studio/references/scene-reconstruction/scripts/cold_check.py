"""Capture or verify the saved shot and inspect resources in a fresh Blender process."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from asset_check import inspect as inspect_assets
from check_common import blender_main, fields
from render_probe import camera_signature


def inspect(bpy, cfg, output):
    fields(cfg, ("mode", "lock", "require_packed"), ("mode",))
    mode = cfg["mode"]
    if mode not in ("capture", "verify") or ("lock" in cfg) != (mode == "verify"):
        raise ValueError("capture takes no lock; verify requires the previous lock")
    args = sys.argv[:sys.argv.index("--")]
    blend_index = next((i for i, arg in enumerate(args) if arg.lower().endswith(".blend")), 0)
    flags = {"--factory-startup", "--disable-autoexec"}
    if not flags.issubset(args[:blend_index]) or bpy.context.preferences.filepaths.use_scripts_auto_execute:
        raise ValueError("start with --factory-startup --disable-autoexec before the .blend")

    scene = bpy.context.scene
    camera = scene.camera
    if not camera or camera.name not in bpy.context.view_layer.objects:
        raise ValueError("expected an active camera in the current view layer")
    if camera.data.type not in ("PERSP", "ORTHO"):
        raise ValueError("camera lock supports perspective and orthographic projections")
    render = scene.render
    lock = dict(scene=scene.name, layer=bpy.context.view_layer.name, camera=camera.name,
                frame=scene.frame_current, subframe=scene.frame_subframe,
                resolution=[render.resolution_x, render.resolution_y, render.resolution_percentage],
                aspect=[render.pixel_aspect_x, render.pixel_aspect_y],
                lens_mm=camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.lens,
                **camera_signature(bpy, camera))
    assets = inspect_assets(bpy, {"require_packed": cfg.get("require_packed", False)}, output)
    issues = assets["issues"]
    if mode == "verify":
        expected = cfg["lock"]
        fields(expected, lock.keys(), lock.keys())
        for key, value in lock.items():
            if expected[key] != value:
                issues.append(["camera_lock", key, expected[key], value])
    meshes = [obj for obj in bpy.context.view_layer.objects
              if obj.type == "MESH" and not obj.hide_render and obj.visible_get()]
    if not meshes:
        issues.append(["review", "no visible direct mesh in the active layer"])
    return dict(mode=mode, lock=lock, visible_meshes=len(meshes), autoexec=False, **assets)


if __name__ == "__main__":
    blender_main("cold_check", inspect)
