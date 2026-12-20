"""List direct viewport meshes for group selection, without modifying the .blend."""
import json
from pathlib import Path
import sys


def mesh_bounds(ob):
    """Axis-aligned extents of evaluated world vertices, including object transforms."""
    import numpy as np  # included with Blender

    vertices = ob.data.vertices
    if not vertices:
        return None
    xyz = np.empty((len(vertices), 3), dtype="f")
    vertices.foreach_get("co", xyz.ravel())
    transform = np.asarray(ob.matrix_world)
    world = xyz @ transform[:3, :3].T + transform[:3, 3]
    if not np.isfinite(world).all():
        return None
    return [world.min(axis=0).tolist(), world.max(axis=0).tolist()]


def inspect_scene(bpy):
    ctx = bpy.context
    sc, layer = ctx.scene, ctx.view_layer
    graph = ctx.evaluated_depsgraph_get()
    mesh_objects = [o for o in layer.objects if o.type == "MESH"]
    meshes, cameras, lights = [], [], []
    for ob in sorted(mesh_objects, key=lambda o: o.name):
        if not ob.visible_get():
            continue
        obj = ob.evaluated_get(graph)
        meshes.append(dict(
            name=ob.name, collections=sorted(c.name for c in ob.users_collection),
            bounds=mesh_bounds(obj), base_faces=len(ob.data.polygons),
            viewport_faces=len(obj.data.polygons), hide_render=ob.hide_render,
            materials=[s.material.name if s.material else None for s in obj.material_slots]))

    for ob in sorted(sc.objects, key=lambda o: o.name):
        if ob.type not in {"CAMERA", "LIGHT"}:
            continue
        # A camera or light may be excluded from the active view layer.
        in_layer = ob.name in layer.objects
        obj = ob.evaluated_get(graph) if in_layer else ob
        row = dict(name=ob.name, type=obj.data.type, hide_render=ob.hide_render,
                   visible=in_layer and ob.visible_get(), location=list(obj.matrix_world.translation))
        if ob.type == "CAMERA":
            cameras.append(dict(row, lens_mm=obj.data.lens, clip=[obj.data.clip_start, obj.data.clip_end]))
        else:
            lights.append(dict(row, energy=obj.data.energy, color=list(obj.data.color)))

    units, render = sc.unit_settings, sc.render
    return dict(
        source=dict(blend=Path(bpy.data.filepath).name, blender=bpy.app.version_string,
                    frame=sc.frame_current, subframe=sc.frame_subframe, scene=sc.name,
                    view_layer=layer.name, graph=graph.mode),
        units=dict(system=units.system, scale_length=units.scale_length, length_unit=units.length_unit),
        render=dict(engine=render.engine, camera=sc.camera.name if sc.camera else None,
                    resolution=[render.resolution_x, render.resolution_y], percent=render.resolution_percentage,
                    pixel_aspect=[render.pixel_aspect_x, render.pixel_aspect_y],
                    fps=render.fps / render.fps_base, frames=[sc.frame_start, sc.frame_end]),
        counts=dict(scene_meshes=sum(o.type == 'MESH' for o in sc.objects),
                    layer_meshes=len(mesh_objects), visible_meshes=len(meshes),
                    base_faces=sum(m["base_faces"] for m in meshes),
                    viewport_faces=sum(m["viewport_faces"] for m in meshes),
                    cameras=len(cameras), lights=len(lights)),
        meshes=meshes, cameras=cameras, lights=lights,
        scope=("当前视图层 visible_get() 为真的直接网格，含仅禁用渲染的对象。"
               "隐藏和排除的网格、派生实例、非网格及渲染求值不计入面数。"
               "bounds 为视口求值顶点的世界坐标包围盒，单位 BU。空顶点或非有限坐标返回 null。"
               "选择检测组时排除无面及无效网格。相机和灯光列全场景，视图层外采用原始数据。"))


def write_new(output, report):
    data = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(data + "\n")


def draft_check_configs(report):
    """Build starter check JSON configs from a scene_inspect report."""
    frame = int(report.get("source", {}).get("frame", 1))
    valid_meshes = [m["name"] for m in report.get("meshes", []) if m.get("bounds") and m.get("viewport_faces", 0) > 0]
    cameras = [c["name"] for c in report.get("cameras", []) if c.get("visible") and c.get("type") in ("PERSP", "ORTHO")]
    active_cam = report.get("render", {}).get("camera")
    if active_cam and active_cam in cameras:
        cameras = [active_cam] + [c for c in cameras if c != active_cam]
    engine = report.get("render", {}).get("engine")
    if engine not in ("CYCLES", "BLENDER_EEVEE"):
        engine = "CYCLES"
    drafts = {
        "assets.json": {"require_packed": True},
        "material.json": {"objects": ["*"] if valid_meshes else [], "frame": frame},
        "geometry.json": {"objects": ["*"] if valid_meshes else [], "frame": frame, "tolerance": 1e-4},
    }
    if cameras:
        drafts["probe.json"] = {
            "percent": 25,
            "samples": 8,
            "engine": engine,
            "ev_delta": 0.5,
            "shots": [{"camera": name, "frame": frame} for name in cameras[:4]],
        }
    return drafts


def write_drafts(report_path, out_dir):
    report = json.loads(Path(report_path).read_text(encoding="utf-8-sig"))
    out_dir = Path(out_dir)
    if out_dir.exists() or not out_dir.parent.is_dir():
        raise ValueError("supply an unused draft output directory in an existing parent")
    drafts = draft_check_configs(report)
    out_dir.mkdir()
    for name, payload in drafts.items():
        write_new(out_dir / name, payload)
    return drafts


def main():
    if "--draft" in sys.argv[1:]:
        idx = sys.argv.index("--draft")
        rest = sys.argv[idx + 1:]
        if len(rest) != 2:
            raise ValueError("usage: python -B scene_inspect.py --draft REPORT.json NEW_DRAFT_DIR")
        drafts = write_drafts(rest[0], rest[1])
        print("scene_inspect --draft", rest[1], sorted(drafts), flush=True)
        return

    import bpy

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1 or not bpy.data.filepath:
        raise ValueError("open a saved .blend and supply -- NEW_OUTPUT.json")
    output = Path(args[0])
    if output.suffix.lower() != ".json" or output.exists():
        raise ValueError("expected an unused .json filename")
    report = inspect_scene(bpy)
    write_new(output, report)
    print("scene_inspect", output, report["counts"], flush=True)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        main()
    except (OSError, ValueError, TypeError) as exc:
        print(f"scene_inspect: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
