# Blender MCP Integration Rules

When Blender MCP is available, **execute operations through MCP** instead of describing manual UI steps.

**Setup:** See repo `docs/BLENDER_MCP_SETUP.md`. Project config: `.cursor/mcp.json` (Cursor) or `.mcp.json` (Claude Code).

**Tool catalog:** See `mcp-tools.md` for BlenderMCP capabilities and bpy fallbacks.

## Use when MCP is available

Before using MCP, check its current descriptors and read the schemas for the operations you need. Use MCP when it is connected and materially useful for the requested result. Validate the changed scene through queries or screenshots. If MCP lacks the needed capability, use the approved CLI or project path and record the fallback.

## MCP-First Operations

| Task | MCP Approach |
|------|--------------|
| Create objects | Use MCP object creation tools |
| Modify geometry | Use MCP mesh/edit tools |
| Apply modifiers | Use MCP modifier tools |
| UV operations | Use MCP UV tools if supported |
| Materials | Create/assign materials via MCP |
| Collections | Organize scene hierarchy via MCP |
| Export | Use MCP export tools |
| Validation | Query scene stats via MCP |

## Execution guidance

Use a non-destructive approach when it protects the user's work. Read a reference analysis before editing when the task depends on a reference image. Query the scene and capture a screenshot whenever the current change needs visual or structural evidence. The model chooses the order and granularity of operations from the task rather than following a universal sequence.

## Reference Image MCP Loop

When matching a photo:

| Step | MCP Tool |
|------|----------|
| Baseline | `get_viewport_screenshot` |
| Check scene | `execute_blender_code` (bounds, materials, collections) |
| Camera / geometry / materials / lights | `execute_blender_code` |
| Compare pass | `get_viewport_screenshot` or render still via bpy |
| Save | `execute_blender_code` → `bpy.ops.wm.save_mainfile` |

See `reference-image-match.md` for full workflow and anti-patterns.

## Scene Organization via MCP

When creating assets, immediately establish:

```
Scene Root
├── COL_Reference
├── COL_Blockout
├── COL_HighPoly
├── COL_LowPoly
├── COL_Collision
├── COL_Lights
└── COL_Export
```

Naming prefixes: see `naming-conventions.md`

## Non-Destructive Defaults

- Create duplicates before destructive operations
- Keep backup collections hidden, not deleted
- Apply modifiers only at export phase unless required for downstream work
- Document the modifier stack when it affects reproducibility or delivery

## Validation Queries

After meaningful changes, query through MCP when the result needs these checks:

- Object count and names
- Polygon/triangle counts per object
- Material count
- Collection membership
- Origin/pivot locations
- Transform application status

## Error Handling

If MCP call fails:
1. Read error message completely
2. Check if Blender is running and MCP connected
3. Verify object/mesh names match scene state
4. Retry with corrected parameters
5. Never silently skip failed operations

## Anti-Patterns

- ❌ "Press Tab to enter Edit Mode, then..."
- ❌ Long UI walkthroughs when MCP can execute
- ❌ Assuming scene state without querying
- ❌ Destructive apply without backup
- ❌ Export without validation pass

## Fallback Mode

When Blender MCP is unavailable:
- Provide concise planning and specifications
- Output Python `bpy` scripts the user can run
- Include validation checklist for manual verification
- Note which steps require MCP for full automation
