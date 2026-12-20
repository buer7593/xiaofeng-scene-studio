"""Produce matched exposure brackets from one render per camera in a new folder."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_common import blender_main, digest, fields
from level_scene import finite


def validate(cfg):
    fields(cfg, ("shots", "percent", "engine", "samples", "ev_delta", "device", "use_compositing"),
           ("shots", "percent", "samples", "ev_delta"))
    for key, upper in (("percent", 100), ("samples", 4096)):
        if type(cfg[key]) is not int or not 1 <= cfg[key] <= upper:
            raise ValueError(f"{key} must be 1..{upper}")
    if cfg.get("engine") not in (None, "CYCLES", "BLENDER_EEVEE"):
        raise ValueError("expected CYCLES or BLENDER_EEVEE")
    if cfg.get("device") not in (None, "CPU", "GPU"):
        raise ValueError("expected CPU or GPU for device")
    if "use_compositing" in cfg and type(cfg["use_compositing"]) is not bool:
        raise ValueError("use_compositing must be boolean")
    if not finite(cfg["ev_delta"]) or not 0 < abs(cfg["ev_delta"]) <= 5:
        raise ValueError("use a nonzero exposure offset up to 5 stops")
    if not isinstance(cfg["shots"], list) or not cfg["shots"]:
        raise ValueError("provide shots")
    pairs = set()
    for shot in cfg["shots"]:
        fields(shot, ("camera", "frame"), ("camera", "frame"))
        camera, frame = shot["camera"], shot["frame"]
        if not isinstance(camera, str) or not camera.strip() or type(frame) is not int or (camera, frame) in pairs:
            raise ValueError("each shot needs a distinct camera and integer frame pair")
        pairs.add((camera, frame))


def camera_signature(bpy, camera):
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = camera.evaluated_get(graph)
    render = bpy.context.scene.render
    projection = evaluated.calc_matrix_camera(
        graph, x=render.resolution_x, y=render.resolution_y,
        scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y)
    return dict(matrix=[list(row) for row in evaluated.matrix_world],
                type=evaluated.data.type, projection=[list(row) for row in projection])


def probe(bpy, cfg, folder):
    validate(cfg)
    scene = bpy.context.scene
    render = scene.render
    original_engine = render.engine
    engine = cfg.get("engine") or original_engine
    device = cfg.get("device") or "CPU"
    use_compositing = bool(cfg.get("use_compositing", False))
    if engine not in ("CYCLES", "BLENDER_EEVEE"):
        raise ValueError("specify a supported engine")
    for shot in cfg["shots"]:
        ob = bpy.context.view_layer.objects.get(shot["camera"])
        if not ob or ob.type != "CAMERA" or ob.data.type not in ("PERSP", "ORTHO"):
            raise ValueError(f"expected a perspective or orthographic camera in the active layer: {shot}")
    folder.mkdir()
    # Disposable process only. Disable side effects of video tracks, stamp overlays,
    # render borders and camera marker cuts; compositor is off unless explicitly enabled.
    for marker in scene.timeline_markers:
        if marker.camera:
            marker.camera = None
    render.engine = engine
    render.use_compositing = use_compositing
    render.use_sequencer = render.use_stamp = False
    render.use_multiview = render.use_border = render.film_transparent = False
    render.use_persistent_data = False
    render.filepath = str(folder.resolve() / "unused")
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "8"
    rows = []
    for i, shot in enumerate(cfg["shots"], 1):
        scene.frame_set(shot["frame"])
        if scene.frame_current != shot["frame"] or min(render.resolution_x, render.resolution_y)*cfg["percent"] < 100:
            raise ValueError("frame out of range or output smaller than one pixel")
        camera = bpy.context.view_layer.objects[shot["camera"]]
        scene.camera = camera
        render.resolution_percentage = cfg["percent"]
        if engine == "CYCLES":
            scene.cycles.device = device
            scene.cycles.samples = cfg["samples"]
            scene.cycles.use_adaptive_sampling = False
            scene.cycles.time_limit = 0
            for layer in scene.view_layers:
                layer.samples = 0
        else:
            scene.eevee.taa_render_samples = cfg["samples"]
        bpy.context.view_layer.update()
        base = scene.view_settings.exposure
        if bpy.ops.render.render(write_still=False) != {"FINISHED"}:
            raise RuntimeError("render cancelled")
        if (scene.camera != camera or scene.frame_current != shot["frame"] or render.engine != engine
                or render.resolution_percentage != cfg["percent"]):
            raise ValueError("unexpected frame, camera or engine override")
        signature = camera_signature(bpy, camera)
        pair = {}
        try:
            for kind, ev in (("before", base), ("after", base + cfg["ev_delta"])):
                scene.view_settings.exposure = ev
                actual = scene.view_settings.exposure
                if abs(actual - ev) > 1e-5:
                    raise ValueError("exposure was clamped")
                path = folder / f"{i:02d}_{kind}.png"
                bpy.data.images["Render Result"].save_render(str(path.resolve()), scene=scene)
                pair[kind] = dict(file=path.name, exposure=actual, sha256=digest(path))
        finally:
            scene.view_settings.exposure = base
        rows.append(dict(**shot, **pair, signature=signature, transform=scene.view_settings.view_transform,
                         look=scene.view_settings.look, resolution=[int(n * cfg["percent"] / 100)
                         for n in (render.resolution_x, render.resolution_y)]))
    comp_note = "Compositor enabled." if use_compositing else "No compositor,"
    return dict(original_engine=original_engine, engine=engine, device=device, use_compositing=use_compositing,
                samples=cfg["samples"], shots=rows,
                scope=f"Single render per view, two display exposures. {comp_note} no sequencer, stamp, border or alpha.")


if __name__ == "__main__":
    blender_main("render_probe", probe, directory=True)
