# xiaofeng-scene-studio

小风场景搭建是给大模型直接使用的一体化 Blender 场景创作标准。用户通过自然语言描述作品、修改目标或审查问题，模型自行判断方法、工具、验证和交付方式。

当前技能版本为 `1.7.0`。

技能唯一入口是 `.agents/skills/xiaofeng-scene-studio/SKILL.md`。目录中的 `references/` 只是同一 Skill 的配套参考资料，包含可按需检索的 Blender 技术、参考图重建、空间校验、写实经验、动态效果、材质、灯光、导出和交付资料，不构成额外技能或固定流程。

本 Skill 保留真实制作所需的建模、参考理解、镜头、空间、材质、灯光、动画、Geometry Nodes、VFX、视觉审查、媒介输出和交付回读知识。首页按问题直接定位脚本。局部精修只复核影响范围，写实重建按需锁镜、验白模、三机位低清盲审并在独立进程重开。

默认执行环境为 Blender 5.3+ 与 Python 3.10+。真实制作使用本机 Blender 5.3.1 无头 CLI，外部服务默认关闭。未做真实渲染或目标宿主回读时，交付说明必须保留相应限制。

本仓库采用 MIT License，完整文本见根目录 LICENSE。单图工具与交互模板、写实制作经验的来源声明随技能保存在 .agents/skills/xiaofeng-scene-studio/licenses/。在技能目录运行 python -B -m unittest discover -s tests 可检查离线交付回归。

