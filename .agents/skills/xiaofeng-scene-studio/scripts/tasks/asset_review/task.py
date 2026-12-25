"""Read-only asset audit for the Blender background runner."""
from pathlib import Path
import runpy
from blender_backend.job import TaskDefinition


def register():
    return TaskDefinition("asset_review","装配与镜头复核","按需检查源网格、邻件与镜头变化、曲面与四边面、装配、子帧运动、有效套接长度与传动相位",run)


def run(context,params):
    tool=Path(__file__).resolve().parents[2]/"asset_review.py"
    params=dict(params)
    config=params.pop("passage",None)
    result=runpy.run_path(str(tool))["run"](context,params)
    if config is None:
        return result
    import json,sys,bpy
    folder=tool.parents[1]/"references/scene-reconstruction/scripts"
    sys.path.insert(0,str(folder))
    try:
        from level_scene import validate, LevelScene
        from traversal_check import check
        if "frame" in config and config["frame"]!=bpy.context.scene.frame_current:
            raise ValueError("通行复核应与资产检查使用同一帧")
        if config.get("blend_sha256",result["source_sha256"])!=result["source_sha256"]:
            raise ValueError("通行输入的版本不符")
        if config.get("blend",Path(params["blend"]).name)!=Path(params["blend"]).name:
            raise ValueError("通行输入的文件不符")
        level=LevelScene(config,validate(config,"traversal"))
        report=check(level,config)
        dest=Path(context.output_dir)/"passages.json"
        with dest.open("x",encoding="utf8") as stream:
            json.dump(dict(source=result["source_sha256"],groups=level.groups,**report),stream,
                      indent=2,ensure_ascii=False,allow_nan=False)
        result.update(passages=dest.name,routes={k:r["status"] for k,r in report["routes"].items()})
        return result
    finally:
        sys.path.pop(0)
