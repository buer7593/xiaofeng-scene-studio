# Blender 创意场景工作流

按需要组合场景设计、几何制作、材质、灯光、镜头和交付检查。环境参数见 `workflow_core/config/env.example.json`。实际路径由使用者在本地设置。

## 材质审查

`workflow_core/production/material_export_audit.py` 用于核对导出内容。`workflow_core/blender_runtime/material_source_audit.py` 用于核对源材质。纹理引用、通道语义和宿主显示效果分别验证。对照同一机位下的源资产与导出结果。缺失的证据应单独说明。

## 验证

在仓库根执行 `python -m unittest discover -s creative_scene_workflow/tests`。保留素材来源与许可文件。示例仅说明检查方法，不能替代目标宿主回读。

场景制作方法见同一版本的 `.agents/skills/blender-scene/SKILL.md`。
