"""Read-only world-mesh checks in BASE, VIEWPORT and a render dependency graph."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_common import digest, fields, write_new
from level_scene import expand_groups, unique


from fit_geometry import (DEFAULTS, options, bounds_pairs, overlaps, overlap_point,
                          same_boundary, data, check_winding, scan)


def evaluate(bpy, names, opts):
    ctx = bpy.context
    scene = ctx.scene
    layer = ctx.view_layer.name
    frame = scene.frame_current
    states = {"BASE": scan([ctx.view_layer.objects[n] for n in names], "BASE", opts)}

    def inspect(graph, mode):
        if (graph.mode != mode or graph.scene.name != scene.name or graph.view_layer.name != layer
                or graph.scene_eval.frame_current != frame):
            raise ValueError(f"{mode} graph, scene, layer or frame mismatch")
        objects = [graph.objects[n] for n in names]
        if not all(o.is_evaluated and o.type == "MESH" for o in objects):
            raise ValueError("missing evaluated mesh")
        states[mode] = scan(objects, graph.mode, opts)

    try:
        inspect(ctx.evaluated_depsgraph_get(), "VIEWPORT")
    except (KeyError, RuntimeError, ValueError) as exc:
        states["VIEWPORT"] = dict(graph=None, issues=["unavailable"], reason=str(exc))
    errors = []

    class GeometryProbe(bpy.types.RenderEngine):
        bl_idname = "GEOMETRY_CHECK_PROBE"
        bl_label = "Read render mesh data"
        bl_use_postprocess = False

        def render(self, graph):
            try:
                inspect(graph, "RENDER")
            except Exception as exc:
                errors.append(str(exc))
            self.end_result(self.begin_result(0, 0, 1, 1))

    render = scene.render
    prior = render.engine, render.use_compositing, render.use_sequencer
    bpy.utils.register_class(GeometryProbe)
    try:
        render.engine = GeometryProbe.bl_idname
        render.use_compositing = render.use_sequencer = False
        if "FINISHED" not in bpy.ops.render.render(layer=layer, write_still=False):
            errors.append("render cancelled")
    except RuntimeError as exc:
        errors.append(str(exc))
    finally:
        render.engine, render.use_compositing, render.use_sequencer = prior
        bpy.utils.unregister_class(GeometryProbe)
    if errors or "RENDER" not in states:
        states["RENDER"] = dict(graph=None, issues=["unavailable"],
                                reason=" / ".join(errors) or "no render callback")
    return states


def main():
    import bpy
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 2 or not bpy.app.background or not bpy.data.filepath:
        raise ValueError("open a saved .blend in background and supply -- CONFIG.json NEW_REPORT.json")
    path, output = map(Path, args)
    if output.suffix.lower() != ".json" or output.exists():
        raise ValueError("expected a new .json file")
    raw = path.read_bytes()
    cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    fields(cfg, ("blend", "blend_sha256", "frame", "groups", "geometry"), ("groups",))
    opts = options(cfg)
    blend = Path(bpy.data.filepath)
    checksum = digest(blend)
    if cfg.get("blend", blend.name) != blend.name or cfg.get("blend_sha256", checksum) != checksum:
        raise ValueError("unexpected source .blend or sha256")
    ctx = bpy.context
    scene = ctx.scene
    frame = cfg.get("frame", scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    scene.frame_set(frame)
    if scene.frame_current != frame:
        raise ValueError("frame out of range")
    meshes = [ob.name for ob in ctx.view_layer.objects if ob.type == "MESH"
              and ob.visible_get() and not ob.hide_render]
    groups = expand_groups(cfg.get("groups"), meshes)
    if "meshes" not in groups:
        raise ValueError("groups.meshes required")
    source = dict(blend=blend.name, blend_sha256=checksum, config_sha256=sha256(raw).hexdigest(),
                  blender=bpy.app.version_string, scene=scene.name, view_layer=ctx.view_layer.name,
                  frame=frame, scale_length=scene.unit_settings.scale_length,
                  camera=scene.camera.name if scene.camera else None, groups={"meshes": groups["meshes"]})
    states = evaluate(bpy, groups["meshes"], opts)
    issues = [f"{mode}.{problem}" for mode, row in states.items() for problem in row["issues"]]
    report = dict(source=source, geometry=opts, states=states, issues=issues,
                  scope="Direct mesh objects in BU. No generated instances, shader displacement, "
                        "noncoplanar intersections or final-image visibility test.")
    write_new(output, report)
    for mode, row in states.items():
        print(mode, row.get("counts", row.get("reason")), flush=True)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RuntimeError) as exc:
        print(f"geometry_check: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(2)
