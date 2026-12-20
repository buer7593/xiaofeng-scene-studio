# 整合说明（INTEGRATION_NOTES）

- **上游仓库**：`https://github.com/arjun988/blender-skills`
- **版本 / Commit**：`v1.3.0`（`7b6c2b12b00c9774d4e504f785db32ce9761f250`，提交时间 `2026-12-10 22:17:06 +0530`）
- **许可证**：MIT（保留上游 `LICENSE`）

## 整合变更

1. **95 → 1**：将上游 `.claude/skills/` 下的 95 个独立技能目录整合为单一 `blender-skills/` 技能包。
   - 原 9 份共享参考文档 → `references/shared/`
   - 原 95 个子技能 `SKILL.md` → `references/modules/<category>/<name>/module.md`（剥离冲突的顶层 frontmatter，重写 `../references/` 相对路径）
   - 原 166 份子参考文档 → `references/modules/<category>/<name>/references/*.md`（重写 `../../references/` 相对路径）
   - 自动生成总索引 `references/module-index.md`
2. **去重**：丢弃与 `.claude/skills/` 完全一致（SHA-256 零差异，270/270 文件相同）的 `.cursor/skills/` 镜像。
3. **不导入的仓库组件**：
   - `.mcp.json` / `.cursor/mcp.json`（避免自动引入未锁定版本的 `uvx blender-mcp` 运行时）
   - `site/`（Next.js 14.2.5 文档官网源码与锁文件，技能运行时不需要）
   - `assets/`、`docs/`（非运行时文档，保留在只读审查副本 `repo/` 中）
4. **问题修复与增强**：
   - 修复 `blender-director` 原 frontmatter 中重复的 `role:` 键（`specialist` / `orchestrator` → 统一为 `orchestrator`）。
   - 为 `meshy-3d` 增加显式外部 API 与费用授权闸门说明，未修改原代码示例的安全行为。
   - 补充本地无头 Blender CLI（含 Blender 5.3.1 实测）作为默认执行后端，避免强依赖 BlenderMCP。
   - 新增 Blender 4.x / 5.3 `Principled BSDF` 接口名、Auto Smooth 与色彩管理兼容表。

## 独立 Skill 边界

上游的 `blender-director` 目录仅作为 Blender 规划方法参考保留。它不在统一 Skill 内创建阶段、owner、状态机或任务路由。自然语言到任务的编排由项目的 `creative_scene_workflow` 层负责。
