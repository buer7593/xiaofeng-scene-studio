# xiaofeng-scene-studio

小风场景搭建是给大模型直接使用的一体化 Blender 场景创作标准。用户通过自然语言描述作品、修改目标或审查问题，模型自行判断方法、工具、验证和交付方式。

当前技能版本为 `1.18.3`。

单独写方案、复盘、周报或验收答复时，按[报告归属和日期命名](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/delivery.md#独立文档与项目复盘)先确定落盘位置。

单件报告随被验版本，项目级文档按已有分类存放。文件和批次各自标注日期与时间。

支持[自主原画](.agents/skills/xiaofeng-scene-studio/references/场景原画.md)、[多视图和圈注返修](.agents/skills/xiaofeng-scene-studio/references/原画制作.md)与[原画版本与返修记录](.agents/skills/xiaofeng-scene-studio/references/原画记录.md)。在 Codex 里直接给出原图、标注或修改意见即可。已有参考图提示词技能时按需读取，单独安装也能使用。无需固定图数、项目表单或建模。原画工具使用 Python 3.11+ 和 Pillow。工具只负责准备指令与本地文件，由具备图像能力的宿主按用户要求执行生成。

前期由大模型按画面与用途自主取舍。可从最影响结果的一处切入，必要时用小样比较。用[建模取舍](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/geometry.md)区分构图、可编辑部件和交付范围，按[观察条件](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/level-design.md)决定改拍或漫游需要补的内容。无需强制清单、分级或指定制作顺序。

[道具协作](.agents/skills/xiaofeng-scene-studio/references/道具协作.md)支持局部返修、占位替换与同机位复验。可独立进行本地创作。Tripo 仅经道具技能使用 Studio MCP，建模、上传与扣费前先确认。

技能唯一入口是 `.agents/skills/xiaofeng-scene-studio/SKILL.md`。目录中的 `references/` 只是同一 Skill 的配套参考资料，包含可按需检索的 Blender 技术、参考图重建、空间校验、写实经验、动态效果、材质、灯光、导出和交付资料，不构成额外技能或固定流程。

本 Skill 保留真实制作所需的建模、参考理解、镜头、空间、材质、灯光、动画、Geometry Nodes、VFX、视觉审查、媒介输出和交付回读知识。首页按问题直接定位脚本。局部精修只复核影响范围，写实重建按需锁镜、验白模、按画面风险选取试拍视角并在独立进程重开。

默认执行环境为 Blender 5.3+ 与 Python 3.10+。真实制作使用本机 Blender 5.3.1 无头 CLI，外部服务默认关闭。未做真实渲染或目标宿主回读时，交付说明必须保留相应限制。

本仓库采用 MIT License，完整文本见根目录 LICENSE。单图工具与交互模板、写实制作经验的来源声明随技能保存在 .agents/skills/xiaofeng-scene-studio/licenses/。在技能目录运行 python -B -m unittest discover -s tests 可检查离线交付回归。

## 1.11.0 更新

场景可按需核对跨镜头锚点，支持 RGB 保护区检查和排除局部多边形。原画修订继承上版引用，分别说明修改范围、意图和确认依据。使用原画草案脚本时，取消、进度、失败与恢复也要传最近一次返回的 --stamp，旧草案先用 status --task 读取。日常创作可直接从对话开始。

## 1.16.0 更新

支持[非邻面穿越、组内装配与子帧复核](.agents/skills/xiaofeng-scene-studio/references/联动复核.md)。沿用 asset_review，可选方向探针、接合声明和镜头可见性，支持按实际覆盖对照返修前后。由大模型按用途自由选用，历史案例只辅助判断。

两类返修回归见 [离线样例](.agents/skills/xiaofeng-scene-studio/tests/test_motion29.py) 和 [实物对照](.agents/skills/xiaofeng-scene-studio/tests/blender_regression.py)。真实项目文件与本地反馈不随技能分发。

## 1.15.0 更新

可按需从 [联动复核](.agents/skills/xiaofeng-scene-studio/references/联动复核.md) 取用只读装配检查。它能区分同向重叠、反向贴合、不同材质的外露采样和网格内部的分离部件。可按镜头、活动状态和预算复查局部形体。省略 `fit_check` 时沿用原有行为。保留自由创作，不设固定工作流。

## 1.12.0 更新

支持区分重复锚点和可见轮廓，定位路径截面收窄与路线偏移。独立道具沿用建模前逐件定额，并核对同屏成本。母版、实例和镜头按实际引用跟踪版本。保留旧项目，按需补绑。见[联动复核](.agents/skills/xiaofeng-scene-studio/references/联动复核.md)。工具只读复核已保存工程，不强制建库。

## 1.17.0 更新

沿用 [asset_review](.agents/skills/xiaofeng-scene-studio/references/联动复核.md)，可独立测量伸缩件的有效轴向套接、脱开间距，以及相对随动支架的多级传动相位。保留子帧证据与缺测原因。模型按实际需求自由选择，不加固定流程，历史案例只作辅助。

## 1.18.0 更新

按需追溯母件修改后影响的相邻模块与机位，查看接缝外露、曲面转折和源四边面。保留按玩家视距与实际画面取舍的空间。见[局部复核](.agents/skills/xiaofeng-scene-studio/references/联动复核.md#局部修改的连带影响)。大模型自主选择检查范围，历史案例只作参考。

## 1.18.1 更新

默认按[产出目录与命名](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/delivery.md#产出目录与命名)归档。每个场景沿用原主题和编号，版本按实际时间排序。报告、预验收和正式验收随被验版本保存。只创建实体目录和文件，交付前核对命名、快捷方式及资源引用。

## 1.18.2 更新

[制作资料随版本归位](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/delivery.md#制作资料随版本归位)。不再单设「制作记录」目录。配方、脚本输入、核验数据和补交的报告跟随对应产出，整理存量时先验证引用和保留位置，再清理重复文件。

## 1.18.3 更新

工具环境和缓存必须放在项目目录外。默认不生成压缩包，直接交付对应版本的实体文件。 只有用户明确要求或交付规范要求单一压缩包时才打包。具体路径、依赖检查和验收规则见[工具环境与打包](.agents/skills/xiaofeng-scene-studio/references/scene-reconstruction/references/delivery.md#工具环境与打包)。
