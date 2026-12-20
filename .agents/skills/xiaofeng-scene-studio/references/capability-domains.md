# 十一能力域契约

本文件把旧工作流中的 S01-S11 沉淀为统一 Skill 的能力域索引。它们描述职责、输入输出和质量契约，不构成固定执行顺序。调用方从用户自然语言、参考资料、目标媒介和质量画像生成能力图，按需激活、并行、跳过、回退或重复能力。

## 共同约定

- 唯一用户入口是 `xiaofeng-scene-studio`。`blender-skills`、`image-to-3d-scene`、`creative-scene` 和 `blender-cinematic-scene` 只保留为已迁移或已归档的来源记录，不作为独立 Skill 调用。
- `workflow_core` 负责规格编译、能力路由、隔离 Job、Blender 5.3.1 执行、日志、产物清单和验证层级。题材模块只负责几何、材质或特效实现，不复制公共契约。
- 每个输出都要区分 `implemented`、`inferred`、`unimplemented_or_degraded` 和 `not_verified`。方法文件或脚本通过不能代替真实渲染、冷重开或目标宿主回读。
- 返工沿能力图的 `revisit` 边回到最早失败域。视觉问题不能用材质、后期或占位物掩盖比例、支承、遮挡和相机问题。

## 能力域总表

| 域 | 职责 | 典型输入 | 主要输出 | 硬依赖 | 主要工具与方法 | 必查结果 |
|---|---|---|---|---|---|---|
| S01 需求与分支 | 解释自然语言、锁定创意目标、质量画像、媒介和限制 | 原话、参考图、已有工程、输出要求 | `project_spec`、限制、能力图 | 无 | `spec_compiler`、`director`、`capability_router` | 缺失的主体或出口不被占位值掩盖，输入哈希可追溯 |
| S02 参考与美术 | 拆解可见事实、推断、色板、叙事重心和未知区域 | 图像、文字、研究资料 | 美术简报、色板、锚点、推断清单 | S01 的目标 | Pillow、`director`、`reconstruction`、`research`、`art-direction` | 事实与推断分栏，未见区域不伪造 |
| S03 比例与镜头 | 处理米制、标志点、相机反求、画幅和叠图 | 参考图、尺度锚点、相机约束 | 相机表、投影误差、画幅 | S02 或已有可靠相机 | `pinhole.py`、`camera_check.py`、`overlay_check.py`、camera-cinematography | 先修相机再修模型，锁定镜头不得被细节阶段改写 |
| S04 白模与空间 | 建立地形、建筑、水面、入口、动线、负空间和可见性 | 尺度、相机表、空间意图 | 白模、布局图、空间审计 | S03 的尺度和主镜 | `generic_environment`、`scene_layout`、`level-design`、`layout_map.py`、`traversal_check.py`、`visibility_check.py`、`contact_check.py` | 无悬空、无阻断入口、主要遮挡和支承可解释 |
| S05 结构与造型 | 实现建筑、道具、机械、植被、角色舞台和复杂形体 | 白模、对象清单、近景要求、预算 | 可编辑几何母版、对象层级、几何报告 | S04 的空间关系 | `topics/geometry.py`、`topics/sculpt.py`、`topics/art.py`、Blender methods、bmesh/Geometry Nodes | 尺寸、法线、流形、接触、厚度、倒角、自交和反拍连续空间分别检查 |
| S06 材质、UV 与资源 | 选择程序材质或外部资源，处理 UV、PBR、烘焙和打包 | 表面用途、风格、资源政策、对象 | 材质节点、纹理、ORM/Normal、资源清单 | S05 的稳定几何 | `topics/surface.py`、materials、texture-workflow、uv-workflow、Cycles | 色彩空间、纹理用途、湿润/金属/透明响应、UV 密度、外链和打包状态可回读 |
| S07 灯光、渲染与合成 | 建立时段和天气一致的灯光、曝光、景深、雾和渲染设置 | 相机表、材质、情绪、质量画像 | 试光、渲染图、渲染报告 | S03 和 S06 | `lighting.py`、lighting/lookdev/rendering/compositing、Cycles/Eevee、AgX | 实际 PNG 非全黑/过曝，曝光、景深、保护区、设备回落和噪点有证据 |
| S08 动态与交互 | 仅在用户需要时实现动画、运镜、Geometry Nodes、物理、雨雾、状态切换 | 运动意图、时间范围、交互目标 | 关键帧/节点/交互配置、帧证据 | S05，必要时 S06/S07 | animation、geometry-nodes、physics、vfx、`motion_check.py`、Three.js/目标引擎 | 追踪真实子件，验证因果、端点、重播、复位和静态/模拟边界 |
| S09 视觉审查与返工 | 读取真实图像，把结构缺陷与审美判断分栏，选择高影响返工 | 试帧、正式帧、参考图、前版 | `review.json`、差异图、返工参数和版本对照 | 至少一个真实渲染结果 | `render_probe.py`、`image_compare.py`、`comparison_page.py`、`art-direction` | 先看图再看报告，只处理 Top 问题，返工后同机复看，不能把自动结果当审美确认 |
| S10 媒介输出 | 按目标媒介生成必要的静帧、视频、GLB、网页或引擎包 | 已审查母版、出口和预算 | PNG/MP4/GLB/Web/引擎副本、损耗说明 | S09 或用户明确跳过审图 | `exporter_glb`、`web_runtime`、`ffmpeg`、web-3d-asset-pipeline、引擎适配器 | 只生成用户要求的出口，GLB/网页额外检查解码、相机、动画、材质和交互 |
| S11 重开与交付 | 冷重开、资源与哈希、交接说明和状态收口 | 全部产物、日志、验证结果 | `result.json`、manifest、review、打开说明、哈希 | S10 对应出口 | `verifier`、`delivery_check.py`、Blender `--factory-startup`、目标宿主回读 | 空输入、缺图、哈希不符、宿主未测和残留限制都阻止“通过” |

## 组合和回退规则

- **静帧**通常组合 S01、S02、S03、S04、S05、S06、S07、S09、S11，S08 只有用户明确要求动作才激活，S10 只输出 PNG/Blend。
- **参考图严格匹配**强化 S02、S03、S04、S09，必须保存锚点和叠图证据。复杂造型仍由 S05 实现，参考图域只提供约束和审计。
- **电影级**强化 S03、S07、S09，并要求低分辨率试拍、Beauty/Clay 分离和实际帧审阅。
- **3A/实时**强化 S05、S06、S07、S10、S11，增加三角形、贴图、LOD、压缩、目标宿主回读。未实测的角色、布料、复杂物理或外部生成不会因画像自动通过。
- **网页/交互**激活 S08、S10、S11，Blender 负责可导出的静态资产和基础动画，体积雾、Geometry Nodes 和面光等 GLB 损耗项必须在 `scene_manifest.json` 中声明并由网页端重建。
- **任意视觉不通过**优先回退到相机/白模/结构，再回到材质/灯光。若已经锁定用户镜头，只移动遮挡物并记录镜头不变证据。

## 旧十一阶段的整合关系

旧工作流的阶段编号仍由 `workflow_core/production/catalog.py` 保留，用于审计索引和验证契约。它们的职责、依赖、工具和质量标准以本文件为 Skill 内唯一说明，运行时只读取能力图中激活的域，不再把十一行当成每次任务的固定脚本顺序。
