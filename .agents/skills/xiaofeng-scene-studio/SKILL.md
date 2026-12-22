---
name: xiaofeng-scene-studio
description: 小风场景搭建。支持场景原画、空间反拍、光照变体、资产提取、圈注和版本恢复。给大模型使用的一体化 Blender 场景创作标准，用于原创环境、单图或多图写实重建、关卡动线与穿帮审查、圈注精修、造型、材质、灯光、运镜动画、同机位比较和离线交付验证。用户用自然语言描述目标，模型自主选择方法和工具。
metadata:
  version: "1.10.0"
  role: xiaofeng-scene-studio
---

# 小风场景搭建

用户用自然语言描述目标。由大模型自主分析、决定创作起点和方法，随观察到的结果换路。这里的经验可组合、跳过或回用，无需先写分析报告、盘点全部资产、打分或提交多套方案。

## 原画与参考图协作

场景可以先试构图、氛围、地形或玩家视角。反拍时保持空间方位与锚点关系，允许新的遮挡。按当前难题自由选择，见[场景原画](references/场景原画.md)。不强制出图、先画正面、补齐视图、建库、填写清单或进入三维。只要想法就直接回答。单张原创可直接创作。

需要参考图改绘、换视角、多视图一致性、风格迁移、分件、入景或圈注返修时，主动发现并调用 `xx-reference-image-prompt-director`。找到就读取其 SKILL.md 与相应专项，把约束用于实际提示词，不要求用户点名。缺少时沿用[原画制作](references/原画制作.md)的内置方法。只要提示词就停在文字。要求出图时由本技能按授权使用内置 ImageGen 或指定工具，核看实际图。Tripo 仍按本技能原有确认规则执行。

直接接收用户在 Codex 提供的原图、圈注或文字。多轮候选、局改、跨窗口继续或项目交接可用[原画记录](references/原画记录.md)保存采用版和标注，按关联复查，不改未指定原件。原画变更不会自动更新模型。未实际核看时不宣称图像一致。

## 自主取舍

从希望观众记住的画面、玩家能做的事或用户点名的问题切入。原创可以让一束光、一处留白或一个异形构件带出整个空间。还原要守住指定画面，局改尽量沿用已有成果。只问想法就给想法，不把制作和验收展开成待办。

优先处理一旦判断错误就会牵动大范围返工的假设。若两种做法会导致不同结果，选能区分它们的最小观察或试样。已有证据足够就直接选，方向清楚即停。例如何处该分件、哪里值得增加几何，取决于[实际用途和可见收益](references/scene-reconstruction/references/geometry.md)。镜头或玩法变化时，重判[受影响的空间](references/scene-reconstruction/references/level-design.md)，保留仍成立的部分。

处理信息时区分用户明确说出的事实、模型的合理假设和仍然未知的部分。缺失内容只有在会改变结果时才提问。参考图只证明能看见的内容，背面、内部、真实尺寸和画外空间不能伪装成已知。用户锁定的题材、镜头、构图和审美优先于一般建议。

咨询或只读方案不创建工程、不启动宿主。制作、修改或实际审查只在用户授权范围内执行。工具提供证据，不能替模型决定作品应有的样子。

## 按需与道具协作

场景里能直接完成的物件可就地制作。独立资产有复用、单独交付或深度返修价值时，按[道具协作](references/道具协作.md)取用小风游戏道具制作的方法。构图分组、可编辑部件与交付网格可以不同。只在工作副本对齐候选，复查被影响的空间关系。

用户点名 Tripo 时只通过道具技能使用 Tripo Studio MCP 个人网页积分，禁止 Tripo CLI、开发者 OpenAPI 和自动切换。实际建模前确认范围，外发前确认素材和用途，扣分前确认预计费用与上限。只做验证时不建模、不上传、不扣分。断线只查原任务，场景侧不重复提交。

## 按任务选择检查深度

- 局部修改沿用已选版本、机位、帧和画幅，划定修改区与保护区，同机位前后对照，只复查受影响的联系。
- 大场景、参考图重建或多机位写实交付按[写实检查与返修](references/cinematic-scene-standards.md)核对构图、尺度及白模的支承、通路、净空与反拍，有参考才做叠图。可穿插材质、灯光和造型试验。白模关键问题未解决时停在静帧，暂缓受影响的正式细化、贴图、成片和视频。
- 写实终图先低清拍主镜、近景、环境反拍三张，独立盲审只看图。修影响最大的 3–5 项，最多 3 轮，达标即停。正式工程另起进程 `--disable-autoexec` 冷重开，核对锁镜与资源。试作只按实际成果报告。

## 问题与工具速查

按问题取用，命令以 [scene-reconstruction](references/scene-reconstruction/README.md) 所在目录为工作目录，使用绝对输入路径与未占用输出。按目标选择[制作模块](references/blender-methods/module-index.md)，无需加载全库。

| 当前问题 | 方法与本地工具 | 复核结果 |
| --- | --- | --- |
| [拆件、精度与建模方法](references/scene-reconstruction/references/geometry.md) | 结合[道具协作](references/道具协作.md)和现有母件 | 轮廓、视差、投影、开合、复用与返修代价 |
| [单图透视与尺度](references/scene-reconstruction/references/reconstruction.md) | [pinhole.py](references/scene-reconstruction/scripts/pinhole.py) · [overlay_check.py](references/scene-reconstruction/scripts/overlay_check.py) | 已知平面回投、轮廓叠图和锚点误差 |
| [接手、选版、回退](references/scene-reconstruction/references/workflow.md) | [scene_inspect.py](references/scene-reconstruction/scripts/scene_inspect.py) | 真实起点、对象清单与配置草稿 |
| [布局与关卡动线](references/scene-reconstruction/references/level-tools.md) | [layout_map.py](references/scene-reconstruction/scripts/layout_map.py) · [traversal_check.py](references/scene-reconstruction/scripts/traversal_check.py) · [visibility_check.py](references/scene-reconstruction/scripts/visibility_check.py) | 结合[关卡设计](references/scene-reconstruction/references/level-design.md)查去程、岔路和返程 |
| [闪面、悬空](references/scene-reconstruction/references/geometry-tools.md) | [geometry_check.py](references/scene-reconstruction/scripts/geometry_check.py) · [contact_check.py](references/scene-reconstruction/scripts/contact_check.py) | 三态重叠与[连续支承](references/scene-reconstruction/references/contact-tools.md) |
| [穿帮与运镜](references/scene-reconstruction/references/camera-tools.md) | [camera_check.py](references/scene-reconstruction/scripts/camera_check.py) · [motion_check.py](references/scene-reconstruction/scripts/motion_check.py) | 近裁面净空、遮挡和[采样轨迹](references/scene-reconstruction/references/motion.md) |
| [材质、资源、试拍](references/scene-reconstruction/references/lookdev-tools.md) | [material_check.py](references/scene-reconstruction/scripts/material_check.py) · [asset_check.py](references/scene-reconstruction/scripts/asset_check.py) · [render_probe.py](references/scene-reconstruction/scripts/render_probe.py) | UV、打包、[光照](references/scene-reconstruction/references/lighting.md)与同机位曝光 |
| [圈注与局部精修](references/scene-reconstruction/references/art-direction.md) | [image_compare.py](references/scene-reconstruction/scripts/image_compare.py) | 比较指定区域，另看最易露馅的角度 |
| [锁主镜与独立重开](references/scene-reconstruction/references/delivery.md) | [cold_check.py](references/scene-reconstruction/scripts/cold_check.py) | 保存白模镜头基准，复核工程、默认帧和资源 |
| [离线页与成片](references/scene-reconstruction/references/delivery-tools.md) | [comparison_page.py](references/scene-reconstruction/scripts/comparison_page.py) · [delivery_check.py](references/scene-reconstruction/scripts/delivery_check.py) | 内嵌图数量、区域复算与视频解码 |

工具首次用于当前类型的输入时，先用正常样本与已知问题样本验证能区分两者。检查配置中的对象、单位、时刻、例外和阈值，回读报告来源、覆盖量与疑点。空覆盖、输入错误或缺少真实画面均须说明。遇到资料冲突先用[小样验证](references/scene-reconstruction/references/research.md)。

## 统一创作标准

在同一个创作判断中同时考虑画面意图、空间关系、真实尺度、相机投影、结构接触、材质响应、光线和输出媒介。没有稳定的构图、体块和支承关系时，不用高频细节掩盖基础问题。需要造型时保持可编辑层级、真实接触、合理厚度、正确法线、可解释的倒角和可复查的变换。重复构件优先使用共享网格或实例，程序化系统保留可调参数和可重开的母版。

按画面取舍。参考图中最有辨识度的轮廓、明暗、遮挡、负空间或叙事线索可作为构图依据。相机和锚点稳定后再细化模型。空间关注入口、路线、视线、坡地、水面和反拍。材质按目标媒介检查 UV、纹素密度、色彩空间、PBR 通道、透明、发光和外部资源许可。灯光可用试拍区分直射、反射、环境与体积效果。

只有用户确实需要时间变化、运镜、天气、粒子、布料、毛发、物理、Geometry Nodes、雨水、雾或网页交互时，才加入相应制作方法。要说明运动对象、因果关系、起止状态、循环、复位和导出边界。母版中的体积、动态节点、面光和程序效果与 GLB、视频、网页或引擎中的表现可能不同，必须分别说明并在目标媒介实际回读。

视觉判断必须基于真实静帧、视频帧或网页画面。先处理影响最大的构图、比例、遮挡、支承、结构、材质、灯光或动态问题，再决定是否返工。自动指标、脚本结果和技术日志可以提供证据，不能替代审美判断，也不能把自动返工写成用户确认。

## 真实执行边界

- 优先遵循项目后台执行入口。独立使用 Blender 5.3+ 无头 CLI，打开工程前加 `--background --factory-startup --disable-autoexec --python-exit-code 1`。执行前检查版本、输入路径和目标目录。
- BlenderMCP 只在已经连接、任务需要且权限明确时使用。不要自动安装、注册或运行未锁定的 MCP。
- Meshy 或其他云端生成默认关闭。外部服务、费用、素材上传和模型权重使用需要单独确认。
- 输入资产保持只读。输出写入独立目录，保留可编辑母版、交付副本、脚本、资源清单、失败日志和复核记录。
- 只生成用户需要的出口。静帧或视频不强制 GLB，网页或引擎交付需要目标端回读。

## 技术底线

当工程没有自己的约定时，真实尺度任务使用 Metric、Z-up 和 `1 Blender Unit = 1 meter`，对象、集合、材质、灯光和相机保持可追溯命名。重复构件优先共享网格或实例，程序化系统保留参数、种子和可重开的母版。原工程不被覆盖，破坏性操作先保留可恢复副本。

Blender 4.x 或 5.3 脚本不能直接假定旧 API。创建 Principled BSDF、EEVEE、色彩管理、自动平滑、天空纹理或合成节点前，先用当前运行时的 RNA 枚举和插口名称做最小探测。常见输入包括 `Specular IOR Level`、`Transmission Weight`、`Coat Weight` 和 `Sheen Weight`。需要时使用 `bmesh` 和共享 Mesh Data，避免用大量 `bpy.ops` 循环制造不可控的重复对象。

材质按用途选择程序节点、PBR 贴图或烘焙结果。颜色、粗糙度、金属度、法线、高度、透明和发光数据分开处理，检查 UV、纹素密度和色彩空间。灯光和渲染先做低成本试拍，再依据用户目标选择 Cycles、EEVEE、AgX、曝光、景深、降噪和采样。没有实际输出时，只能报告设置已配置，不能报告画面已通过。

参考图、现有工程和真实渲染都要保留可回读证据。相机匹配使用锚点、投影误差和叠图，空间判断检查入口、路线、负空间、遮挡、接触和支承。动画、雨水、Geometry Nodes、物理或网页效果必须说明它在 Blender、GLB、视频和网页之间的差异。目标引擎交付必须在目标宿主中回读，格式解析成功不能代替视觉一致性。

## 质量和交付诚实性

- 没有真实参考图或测量依据时，把尺度、背面、材质和连续空间写成推断。
- 没有真实渲染图时，不宣称视觉通过。
- 没有目标宿主回读时，不宣称跨引擎导入通过。
- 不把格式规范通过写成材质、灯光、体积和动态效果完全一致。
- 区分文档检查、脚本运行、Blender 宿主运行、真实渲染、网页回读和引擎回读。
- 交付时记录实际路径、资源状态、哈希、验证层级、降级项和未验证项。失败时保留失败原因和已生成产物。

## 配套参考资料

本目录下的 `references/` 是同一个 Skill 的配套参考资料库，不是多个入口或需要分别调用的技能。模型只读取当前问题需要的文件，不把资料目录名当成创作流程。具体算法、参数和校验脚本可从资料库中检索，必要时使用 Blender 制作方法、参考图校验、写实场景经验、Geometry Nodes、雨水和跨媒介交付的相关文件。所有资料都服从本文件的自然语言驱动、自由编排和验证诚实性原则。

本 Skill 不要求生成项目规格文件、能力图、阶段编号、固定路线或管理报告。它只要求模型把用户目标、关键假设、实际选择、验证证据和剩余限制说清楚，并用最适合当前作品的方式完成任务。
