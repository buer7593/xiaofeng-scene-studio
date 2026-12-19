# Creative Scene Workflow

这是 Blender 创意场景工作流的公开沉淀仓库。

核心内容位于 `creative_scene_workflow/`，包含自然语言规格、Blender 5.3.1 运行层、题材构建器、网页出口、质量门禁和测试夹具。

## 当前沉淀

- P0 几何、表面材质、参考分析和自然语言入口
- P1 灯光、复杂造型、自动视觉返工
- Blender 静帧、视频、GLB 和 Three.js 网页出口
- 社区方案与网页材质字段门禁
- 只读 GLB 材质审计和 Blender 源材质审计

## 本地配置

公开仓库不包含本机 Blender、FFmpeg、渲染工程和缓存。复制 `creative_scene_workflow/workflow_core/config/env.example.json` 为本地配置，再按机器填写路径。

## 验证

```powershell
python -m unittest discover -s creative_scene_workflow/tests -p "test_material_export_audit.py" -v
python creative_scene_workflow/workflow_core/production/material_export_audit.py <scene.glb> --out material_export_audit.json
```

生成的作业目录、渲染图片、`.blend`、`.glb` 和机器路径不会提交到仓库。
