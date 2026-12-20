# 小风场景搭建配套参考资料

这里保存与参考图理解、三维重建、空间关系、镜头校验、材质和灯光判断、动画预演以及交付回读有关的配套参考资料。它们都属于 `xiaofeng-scene-studio`，只在当前自然语言任务需要时读取，不是单独技能、固定流程或任务管理器。

这些资料支持从单张截图、照片、原画或已有工程开始工作。模型可以根据当前问题选择需要的分析、建模、比较和校验方法，也可以只使用其中一项。未知的背面、真实尺寸和画外空间必须写成推断，真实画面和目标宿主回读才是对应验收的证据。

环境要求为 Blender 5.3+ 与 Python 3.10+。默认执行后端是 Blender 5.3.1 无头 CLI，脚本输出写入独立结果目录。这里的脚本包括 `pinhole.py`、`overlay_check.py`、`image_compare.py`、`motion_check.py`、`scene_inspect.py`、`layout_map.py`、`traversal_check.py`、`visibility_check.py`、`geometry_check.py`、`contact_check.py`、`camera_check.py`、`material_check.py`、`asset_check.py`、`render_probe.py`、`comparison_page.py`、`delivery_check.py` 和公共模块 `check_common.py`。具体脚本是否适用，由模型根据输入和目标判断。

`references/` 保存详细方法，`local/` 保存 Geometry Nodes、雨水和水体适配资料，`assets/geometry-nodes.blend` 是 Blender 5.3.1 可追加的节点样例，不是默认场景模板。
