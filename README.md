# xiaofeng-scene-studio

小风场景搭建：独立 Blender 场景制作技能。

## 能力

- Blender 建模、建筑与环境、复杂造型、材质、灯光、动画与渲染
- 参考图重建、相机匹配、空间布局、运镜预演与交付校验
- 95 个 Blender 方法模块、9 份共享规范与 166 份子参考文档
- 16 份参考图重建指南与 18 个 Python/Blender 校验工具

## 技能入口

技能位于 `.agents/skills/xiaofeng-scene-studio/`，入口为 `SKILL.md`，技能名 `xiaofeng-scene-studio`，显示名“小风场景搭建”。

在支持 `.agents/skills/` 的客户端中可直接加载；也可以把 `.agents/skills/xiaofeng-scene-studio/` 复制到目标项目的 `.agents/skills/` 下使用。

## 目录

- `.agents/skills/xiaofeng-scene-studio/SKILL.md`：技能入口与能力边界
- `.agents/skills/xiaofeng-scene-studio/agents/openai.yaml`：界面显示信息
- `.agents/skills/xiaofeng-scene-studio/references/blender-methods/`：Blender 方法索引、共享规范与模块
- `.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/`：参考图重建指南、脚本与展示资源

## 环境

- Blender 5.3+
- Python 3.10+
- 参考图重建工具依赖：`pip install -r .agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/requirements.txt`

## 校验工具

脚本位于 `.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/scripts/`：

- 相机与几何：`camera_check.py`、`geometry_check.py`、`contact_check.py`、`pinhole.py`、`overlay_check.py`
- 材质与资源：`material_check.py`、`asset_check.py`、`render_probe.py`、`scene_inspect.py`
- 空间与动线：`layout_map.py`、`traversal_check.py`、`visibility_check.py`
- 运动与交付：`motion_check.py`、`image_compare.py`、`comparison_page.py`、`delivery_check.py`
- 公共模块：`check_common.py`

## 使用方式

在支持技能的项目中调用 `xiaofeng-scene-studio`，或按 `SKILL.md` 的指引从 `references/` 按需读取方法与脚本。默认使用本机 Blender 5.3.1 无头 CLI；外部服务默认关闭，仅在任务明确需要且依赖、费用和素材范围已确认时使用。
