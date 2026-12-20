---
name: xiaofeng-scene-studio
description: 小风场景搭建能力 Skill。以自然语言创作意图为入口，按需提供 Blender 建模、建筑与环境、复杂造型、材质、灯光、动画、视觉审查、GLB/网页交付，以及单图重建、相机匹配、空间逻辑和交付核验方法。它使用能力图协作，不强迫固定制作顺序。
metadata:
  version: "1.4.0"
  role: xiaofeng-scene-studio
---

# 小风场景搭建

这是一个面向 Blender 创意场景制作的独立能力 Skill，按需提供建模、参考图重建、材质、灯光、动画、视觉审查和交付核验能力。

## 适用范围

- 从自然语言或参考图制作可编辑 Blender 场景、建筑、环境、植被、道具、机械、角色舞台和抽象装置
- 做白模、空间布局、相机匹配、复杂造型、材质、灯光、动画、VFX、视觉迭代和交付校验
- 把 Blender 工程输出为 PNG、MP4、GLB、Three.js 网页或 Unity、Godot、Unreal 版本
- 校验已有工程的比例、遮挡、支承、几何、材质、相机、渲染、动画和交付问题

## 自然语言能力编排

自然语言是本 Skill 的主要控制面。调用方先识别用户的创作意图、质量目标、交付媒介和限制，再从本 Skill 选择所需能力。能力可以并行试作、跳过、回退或重复，S01-S11 只作为能力域和质量契约索引，不是每个任务必须依次完成的清单。

- 普通创意场景默认使用 `standard` 质量画像。
- “先探索、快速试拍、先看构图”触发 `explore` 画像，优先白模、灯光试拍和视觉审查。
- “参考图、原画复刻、严格还原”触发 `reference_match` 画像，加入参考分析、相机匹配和叠图复核。
- “电影级、大片、影视级”触发 `cinematic` 画像，加入镜头、灯光、景深和实际帧审阅。
- “3A 游戏级、主机级、次世代”触发 `aaa_game` 画像，加入 PBR、近景结构、实时预算、资产优化和目标宿主回读。现有能力不足的部分必须列为待实现或未验证，不能只凭画像名称宣称达到 3A 标准。
- “网页、浏览器、可交互”触发 `web_interactive` 画像，加入 GLB、Three.js、交互和浏览器验证。

固定的内容只有规格合法性、隔离目录、Blender 版本、日志、资源边界、产物哈希和必要回读。创作顺序和能力组合由自然语言与能力图决定。完整的路由契约见 [references/capability-routing.md](references/capability-routing.md)，十一能力域的职责、依赖和验收见 [references/capability-domains.md](references/capability-domains.md)。

## 执行后端

1. 先区分讨论、审查、制作和修改。只问方法时不创建任务或启动渲染。
2. 默认使用本机 Blender 5.3.1 无头 CLI，并使用 `--background --factory-startup`。执行前检查 Blender 版本和输入路径。
3. BlenderMCP 仅在已经连接且任务需要时使用。不要自动安装、注册或运行未锁定的 MCP。
4. Meshy 或其他云端生成默认关闭，仅在任务明确要求并确认调用费用后使用。
5. 渲染后必须回读实际 PNG。技术报告不能替代视觉验收。
6. 所有脚本输出写入独立的结果目录，保留母版、交付副本与复跑记录。

## 能力域

本 Skill 按能力域提供方法，不规定调用顺序。调用方可以只取其中一个能力域，也可以组合多个能力域。

- 需求理解与参考分析：从参考图区分可见事实、推断、色板、轮廓、主次和叙事线索。
- 空间、比例与相机：米制/Z-up、标志点、机位匹配、叠图比较、空间路线、遮挡和可见性校验。
- 建模与复杂造型：白模、建筑/环境、硬表面、角色/生物、道具/车辆、植被、雕刻、重拓扑和程序化造型。
- 材质、UV 与资源：PBR、Lookdev、UV、纹素密度、烘焙、色彩空间、资源打包和材质校验。
- 灯光、渲染与合成：自然光、局部光、AgX、曝光、景深、Cycles/Eevee、合成和渲染诊断。
- 动画、Geometry Nodes、物理与 VFX：动作、曲线、粒子、布料、毛发、物理、雨雾和程序化效果。
- 视觉审查与返工依据：读取真实渲染图，分离结构问题和审美判断，生成对比、检查记录和返工依据。
- 导出与交付校验：Blender 工程、PNG、MP4、GLB、网页及目标宿主回读检查。

## 内部方法库

### Blender 专业方法

完整索引位于 `references/blender-methods/module-index.md`，涵盖 95 个 Blender 方法模块、9 份共享规范与 166 份子参考文档。按需读取对应 `module.md`，不要一次性加载全部文件。方法库按规划、建模、材质、技术、管线、风格和世界观分域组织；规划资料只作为能力参考，不是本 Skill 的活动总控。

- 编排与生产规划
- 通用建模、建筑、环境、植被、角色、生物、道具和车辆
- 硬表面、雕刻、重拓扑、毛发、布料、绑定和材质
- UV、纹理、烘焙、Lookdev、灯光、摄像机、合成和渲染
- Geometry Nodes、程序化建模、物理、VFX 和动画
- 场景装配、布景、资产优化、LOD、碰撞和引擎导出
- 写实、风格化、低模、动漫、漫画、手绘、像素、定格、黑色电影和恐怖等风格
- 游戏类型、世界观、历史时期和主机视觉年代

写实电影环境的可迁移标准见 [references/cinematic-scene-standards.md](references/cinematic-scene-standards.md)。它只在用户要求电影级、真实尺度、多机位或建筑环境时读取，不会覆盖自然语言中的题材和风格选择。

### 参考图重建与校验方法

阶段指南位于 `references/scene-reconstruction/references/`：

- `reconstruction.md` 单图分析和白模
- `level-design.md` 空间逻辑和路线
- `research.md` 参考研究与验证
- `geometry.md` 建模与几何复查
- `lookdev.md` 材质与纹理
- `lighting.md` 灯光与渲染
- `art-direction.md` 美术评审与局部修订
- `motion.md` 运镜与音画
- `workflow.md` 版本、恢复和并行范围
- `delivery.md` 交付复核
- `camera-tools.md`、`contact-tools.md`、`delivery-tools.md`、`geometry-tools.md`、`level-tools.md`、`lookdev-tools.md` 为对应工具说明

按需补充的专门方法位于 `references/scene-reconstruction/local/`：

- `geometry-nodes.md` 和 `geometry-nodes-delivery.md` 用于用户明确需要 Geometry Nodes、沿线排布、散布或节点交付时
- `rain-water.md` 和 `rain-water-adapters.md` 用于用户明确需要降雨、滴水、水路、贴地水汽或涟漪时
- `scene-reconstruction/assets/geometry-nodes.blend` 是 Blender 5.3.1 可追加的节点样例，不是默认场景模板

校验脚本位于 `references/scene-reconstruction/scripts/`：

- `pinhole.py`、`overlay_check.py`、`image_compare.py`
- `motion_check.py`、`scene_inspect.py`、`layout_map.py`
- `traversal_check.py`、`visibility_check.py`
- `geometry_check.py`、`contact_check.py`、`camera_check.py`
- `material_check.py`、`asset_check.py`、`render_probe.py`
- `comparison_page.py`、`delivery_check.py`

### 验证层级

文档方法、脚本运行、Blender 5.3.1 宿主检查和目标引擎回读属于不同验证层级。没有对应层级证据时只能写“未实测”。

## 方法选择与裁决

1. 优先级固定为用户当前要求，其次是本 Skill 的能力边界与质量要求，再其次是各目录中的局部建议。调用方根据自然语言能力图决定任务阶段和执行顺序。
2. Blender 方法负责结构、造型、材质、灯光、动画和导出。参考图方法负责参考图拆解、相机匹配、空间校验、视觉比较和交付校验。
3. 同一对象或同一能力结果只保留一个实现。Blender 方法负责实现时，参考图方法只做参考约束或校验；发现问题时由调用方决定返修入口。
4. 参考匹配要求与 Blender 造型建议冲突时，先保留用户锁定的机位、主体和风格，再记录未见面、尺度或材质推断，不用拉伸参考图或占位模型掩盖冲突。
5. 媒介出口由工作流决定。静帧或视频不强制 GLB，网页才执行烘焙、导出和浏览器回读。GLB 无法承载的体积、Geometry Nodes 和面光效果必须单独记录并在目标端重建。
6. 默认执行后端是 Blender 5.3.1 无头 CLI。BlenderMCP、Meshy 和其他外部服务默认关闭，只有任务明确需要且依赖、费用和素材范围已确认时才可使用。
7. 无法裁决的差异写入任务的 `limitations` 或校验记录，不能把两个相反结果合并成“已通过”。
8. 本 Skill 不把阶段编号、负责人、状态机或路由 JSON 当作固定创作步骤。调用方可以读取 `workflow_core` 生成的能力图和 S01-S11 质量契约，但只执行本次自然语言需求命中的能力。

### 重叠处理

| 重叠区域 | Blender 方法倾向 | 参考图方法倾向 | 统一处理 |
|---|---|---|---|
| 执行后端 | 可选 BlenderMCP 或 CLI | 按当前项目规则和脚本运行 | 默认 Blender 5.3.1 无头 CLI，MCP 按需启用 |
| 生产侧重点 | 先处理分层建模、材质和渲染 | 先处理布局、白模、镜头和空间逻辑 | 由调用方根据目标组合意图、镜头、白模、造型、材质和交付能力 |
| 参考图 | 可作为匹配输入 | 区分可见事实和未见区域推断 | 未见区域必须标推断，禁止伪造测量 |
| 几何检查 | 结构、拓扑和资产规范 | 支承、遮挡、路线和可见性 | 实现检查与空间校验分开记录，不能互相替代 |
| 材质和灯光 | PBR、Lookdev、Cycles/Eevee | 参考图色彩、曝光和视觉比较 | 技术参数与审美判断分栏记录 |
| 交付 | 多格式导出和引擎管线 | 离线回读、截图、视频和交接记录 | 按目标媒介选择出口，未测宿主标记未验证 |

## 统一质量门禁

- 没有真实参考图或测量依据时，必须把背面、尺度和材质判断标为推断
- 没有白模和相机稳定结果时，不堆叠高频细节
- 没有实际渲染图时，不宣称视觉通过
- 没有宿主回读时，不宣称跨引擎导入通过
- 不把 GLB 规范通过误写成材质或灯光效果完全一致
- 不把自动返工结果当成用户审美确认
- 保留母版、交付副本、校验记录、复跑记录和失败日志

## 与工作流层的边界

调用方应将全部方法统一定位到本 Skill 的 `references/`。本 Skill 提供能力、质量画像、十一能力域和能力图语义，工作流运行时负责把自然语言编译成能力图并调用 Blender、网页和审计后端。能力图不替代宿主执行器，宿主仍必须保留隔离、日志、回读和证据等级。`creative-scene`、`blender-cinematic-scene`、`blender-scene`、`blender-skills` 和 `image-to-3d-scene` 不再作为并行调用入口，相关可复用内容已迁入或归档。执行入口为 `xiaofeng-scene-studio`。
