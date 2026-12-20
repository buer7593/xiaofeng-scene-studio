# image-to-3d-scene 参考图重建来源域

基于 **Blender 5.3** 的单图三维场景重建与精修 Agent 技能（**V1.1.0**）。

指导 AI Agent 从单张游戏截图、照片或概念图出发，在 Blender 中完成摄影机反求、主镜叠图对齐、空间布局与关卡动线核查、可编辑三维建模、PBR 材质与光雾布景、运镜预演及离线交付验收。

## 展示素材边界

上游仓库的展示图片没有复制到统一 Skill。示例图片不作为本地输入、交付资产或许可证依据。

## 核心能力模块

统一入口为 [小风场景搭建 Skill](../../SKILL.md)。本目录只保存参考图方法、脚本和许可证，按能力需要由调用方读取：

| 阶段 | 核心能力 | 规范与工具 |
| --- | --- | --- |
| **空间反求与关卡布局** | 全外参针孔相机反求（含偏航/滚转/移轴）、主镜叠图对齐、可探索动线与往返地标视线检查 | [单图分析](references/reconstruction.md) · [关卡设计](references/level-design.md) · [关卡工具](references/level-tools.md) |
| **几何建模与结构校验** | 可编辑建筑/地形建模、三态网格共面检测、倒角与接地支承复核 | [几何复查](references/geometry.md) · [几何工具](references/geometry-tools.md) · [支承工具](references/contact-tools.md) |
| **材质、光影与美术评审** | PBR 贴图与纹素密度、氛围光雾、单变量多机位试拍与区域明暗对比 | [材质纹理](references/lookdev.md) · [灯光渲染](references/lighting.md) · [美术评审](references/art-direction.md) · [试拍工具](references/lookdev-tools.md) |
| **运镜预演与离线交付** | 摄影机机心与近裁面净距检查、音画核验、零依赖离线对比页生成 | [运镜音画](references/motion.md) · [摄影机工具](references/camera-tools.md) · [交付规范](references/delivery.md) · [交付工具](references/delivery-tools.md) |

## 统一入口与使用

### 1. 环境要求

- **Blender 5.3+**（运行三维场景构建与 `bpy` 审计脚本）
- **Python 3.10+**（执行 `pip install -r requirements.txt` 安装 `Pillow` 与 `numpy`）

本合并包不再单独安装或调用 `$image-to-3d-scene`。调用方从 `references/` 下按需读取规范和 `scripts/` 下的工具，根目录同名指南只作为上游来源镜像保留。执行后端固定为 Blender 5.3.1 无头 CLI，脚本输出必须写入新证据目录。阶段顺序和任务路由不在本目录定义。

## 许可协议

本来源域中的技能文档、规范与工具脚本基于 MIT。统一包的许可文本位于 `../../LICENSE.image-to-3d-scene`。展示图片不随本合并包分发。
