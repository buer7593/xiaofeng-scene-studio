# 参考图重建与场景校验

基于 **Blender 5.3** 的单图三维场景重建与精修方法（**V1.1**）。

指导 AI Agent 从单张游戏截图、照片或概念图出发，在 Blender 中完成摄影机反求、主镜叠图对齐、空间布局与关卡动线核查、可编辑三维建模、PBR 材质与光雾布景、运镜预演及离线交付验收。

## 核心能力模块

统一入口为 [小风场景搭建 Skill](../../SKILL.md)。本目录保存参考图方法、脚本与展示资源，按能力需要由调用方读取：

| 阶段 | 核心能力 | 规范与工具 |
| --- | --- | --- |
| **空间反求与关卡布局** | 全外参针孔相机反求（含偏航/滚转/移轴）、主镜叠图对齐、可探索动线与往返地标视线检查 | [单图分析](references/reconstruction.md) · [关卡设计](references/level-design.md) · [关卡工具](references/level-tools.md) |
| **几何建模与结构校验** | 可编辑建筑/地形建模、三态网格共面检测、倒角与接地支承复核 | [几何复查](references/geometry.md) · [几何工具](references/geometry-tools.md) · [支承工具](references/contact-tools.md) |
| **材质、光影与美术评审** | PBR 贴图与纹素密度、氛围光雾、单变量多机位试拍与区域明暗对比 | [材质纹理](references/lookdev.md) · [灯光渲染](references/lighting.md) · [美术评审](references/art-direction.md) · [试拍工具](references/lookdev-tools.md) |
| **运镜预演与离线交付** | 摄影机机心与近裁面净距检查、音画核验、零依赖离线对比页生成 | [运镜音画](references/motion.md) · [摄影机工具](references/camera-tools.md) · [交付规范](references/delivery.md) · [交付工具](references/delivery-tools.md) |

## 环境要求

- **Blender 5.3+**：运行三维场景构建与 `bpy` 校验脚本
- **Python 3.10+**：执行 `pip install -r requirements.txt` 安装 `Pillow` 与 `numpy`

## 使用方式

调用方从 `references/` 下按需读取规范，从 `scripts/` 下选择工具。执行后端为 Blender 5.3.1 无头 CLI，脚本输出写入新的结果目录。阶段顺序和任务路由由调用方决定。

## 校验脚本

| 类别 | 脚本 |
| --- | --- |
| 相机与几何 | [camera_check.py](scripts/camera_check.py)、[geometry_check.py](scripts/geometry_check.py)、[contact_check.py](scripts/contact_check.py)、[pinhole.py](scripts/pinhole.py)、[overlay_check.py](scripts/overlay_check.py) |
| 材质与资源 | [material_check.py](scripts/material_check.py)、[asset_check.py](scripts/asset_check.py)、[render_probe.py](scripts/render_probe.py)、[scene_inspect.py](scripts/scene_inspect.py) |
| 空间与动线 | [layout_map.py](scripts/layout_map.py)、[traversal_check.py](scripts/traversal_check.py)、[visibility_check.py](scripts/visibility_check.py) |
| 运动与交付 | [motion_check.py](scripts/motion_check.py)、[image_compare.py](scripts/image_compare.py)、[comparison_page.py](scripts/comparison_page.py)、[delivery_check.py](scripts/delivery_check.py) |
| 公共模块 | [check_common.py](scripts/check_common.py) |
