# Blender Skills 整合模块总索引

本文件完整索引由 `arjun988/blender-skills`（v1.3.0，commit `7b6c2b12b00c9774d4e504f785db32ce9761f250`）整合而来的 95 个子模块、9 份共享规范与 166 份子参考文档。
按需读取对应模块，勿一次性加载全部文件。

## 共享规范（`references/shared/`）

| 文件 | 用途 |
|---|---|
| `references/shared/asset-pipeline.md` | asset-pipeline |
| `references/shared/mcp-integration.md` | mcp-integration |
| `references/shared/mcp-tools.md` | mcp-tools |
| `references/shared/naming-conventions.md` | naming-conventions |
| `references/shared/polycount-budgets.md` | polycount-budgets |
| `references/shared/reference-analysis-template.md` | reference-analysis-template |
| `references/shared/reference-image-match.md` | reference-image-match |
| `references/shared/validation-checklist.md` | validation-checklist |
| `references/shared/visual-match-checklist.md` | visual-match-checklist |

## 编排总控（1）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `blender-director` | 358 | 1 | Use when starting any Blender asset task, planning a production pipeline, coordinating multiple disciplines, or matching a reference photo/concept art. Invoke for game-ready assets, hard surface, environment, character, creature, export, or any multi-skill Blender workflow. | `references/modules/orchestration/blender-director/module.md` |

## 建模专项（9）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `blender-modeler` | 166 | 2 | Core Blender modeling specialist for Edit Mode, modifiers, collections, precision modeling, and scene organization. Use for general 3D modeling, blockouts, cleanup, non-destructive workflows, and scene structure in Blender via MCP. | `references/modules/modeling/blender-modeler/module.md` |
| `character-archetypes` | 19 | 4 | Character archetype art direction for Blender covering fantasy races, horror creatures, roles (knight, assassin, detective), and body types (mecha, android, chibi, etc.). | `references/modules/modeling/character-archetypes/module.md` |
| `character-artist` | 128 | 2 | AAA character modeling for human anatomy, stylization, facial topology, clothing, hair, and animation-ready meshes. Use for game characters, facial expressions, and production character assets in Blender via MCP. | `references/modules/modeling/character-artist/module.md` |
| `creature-artist` | 122 | 2 | AAA creature modeling for fantasy, aliens, monsters, and organic creature design with believable anatomy and movement. Use for creature blockouts, muscle flow, bone structure, and animation-ready creature assets in Blender via MCP. | `references/modules/modeling/creature-artist/module.md` |
| `environment-artist` | 160 | 2 | AAA environment art for modular kits, buildings, terrain, vegetation, architecture, and scene composition. Use for game-optimized environments, storytelling through space, and modular asset pipelines in Blender via MCP. | `references/modules/modeling/environment-artist/module.md` |
| `hard-surface` | 170 | 2 | AAA hard surface modeling for sci-fi, industrial, military, vehicles, weapons, robotics, and mechanical props. Use for boolean/bevel workflows, panel lines, greebles, chamfers, and manufacturing-accurate surfaces in Blender via MCP. | `references/modules/modeling/hard-surface/module.md` |
| `prop-artist` | 86 | 3 | Everyday and hero prop modeling for furniture, tools, household objects, kitbash parts, and readable game props. Use when hard-surface is too sci-fi/mechanical and the asset is a grounded prop. | `references/modules/modeling/prop-artist/module.md` |
| `vegetation-artist` | 77 | 3 | Vegetation and foliage authoring for Blender including trees, plants, grass cards, canopy LODs, and game-friendly leaf atlases via MCP. | `references/modules/modeling/vegetation-artist/module.md` |
| `vehicle-artist` | 94 | 3 | Dedicated vehicle modeling for cars, trucks, aircraft, ships, boats, mechs, and transit assets with proportion, panel flow, and game LOD awareness in Blender via MCP. | `references/modules/modeling/vehicle-artist/module.md` |

## 制作与材质流程（8）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `cloth-sim` | 85 | 3 | Garment blockout, cloth simulation, pin groups, and bake to shape keys or caches for characters and props in Blender via MCP. | `references/modules/production/cloth-sim/module.md` |
| `hair-groom` | 91 | 3 | Hair and fur grooming in Blender using curves, particle hair, geometry nodes, and game hair-card workflows. Use for characters, creatures, and real-time hair cards via MCP. | `references/modules/production/hair-groom/module.md` |
| `lookdev` | 72 | 2 | Look development loop for Blender assets combining materials, lighting, camera, and screenshot comparison until shading reads correctly via MCP. | `references/modules/production/lookdev/module.md` |
| `materials` | 123 | 2 | Blender PBR and stylized material creation for metal, wood, concrete, fabric, glass, dirt, rust, and procedural shaders. Use for look development, material reuse, and production shading in Blender via MCP. | `references/modules/production/materials/module.md` |
| `retopology` | 121 | 2 | Production retopology for animation-ready, low-poly, quad-dominant meshes with proper edge loops and efficient polygon flow. Use after sculpting or high-poly modeling before rigging and UV work in Blender via MCP. | `references/modules/production/retopology/module.md` |
| `sculpting` | 134 | 1 | Blender sculpting for organic and hard surface detail using Dyntopo, multiresolution, brushes, alpha workflow, wrinkles, and damage. Use when high-frequency surface detail is needed before retopology in Blender via MCP. | `references/modules/production/sculpting/module.md` |
| `texture-workflow` | 140 | 2 | Production texture workflow for atlases, baking AO/curvature/normal/roughness maps, decals, and texture memory optimization. Use for game-ready texture pipelines in Blender via MCP. | `references/modules/production/texture-workflow/module.md` |
| `uv-workflow` | 148 | 2 | Production UV unwrapping for seam placement, UV packing, texel density, UDIM, lightmap UVs, and modular UV layouts. Use when preparing meshes for texturing and engine export in Blender via MCP. | `references/modules/production/uv-workflow/module.md` |

## 技术与灯光渲染（9）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `animation` | 124 | 2 | Game-ready animation in Blender including walk/run/idle cycles, combat, mechanical animation, camera animation, constraints, Graph Editor, and NLA workflows via MCP. | `references/modules/technical/animation/module.md` |
| `camera-cinematography` | 93 | 3 | Cinematic camera work in Blender including framing, lenses, composition, camera animation, and shot language beyond basic rendering setup via MCP. | `references/modules/technical/camera-cinematography/module.md` |
| `compositing` | 86 | 3 | Blender compositor workflows for beauty stacks, render passes, color grade, glare, and delivery outputs via MCP. | `references/modules/technical/compositing/module.md` |
| `geometry-nodes` | 133 | 2 | Blender Geometry Nodes for procedural modeling, scatter systems, vegetation, buildings, pipes, cables, and reusable node groups. Use for procedural asset generation and instancing pipelines via MCP. | `references/modules/technical/geometry-nodes/module.md` |
| `lighting` | 130 | 2 | Cinematic and game lighting in Blender including three-point lighting, HDRI, horror lighting, volumetrics, rim lighting, and mood-driven illumination. Use for look development and scene atmosphere via MCP. | `references/modules/technical/lighting/module.md` |
| `physics-sim` | 91 | 3 | Rigid body, soft body, and destruction setups in Blender including constraints, cell fracture debris, and baked caches via MCP. | `references/modules/technical/physics-sim/module.md` |
| `rendering` | 154 | 2 | Blender rendering with Cycles and Eevee including sampling, denoising, camera setup, render passes, color management, and render optimization. Use for final output and look validation via MCP. | `references/modules/technical/rendering/module.md` |
| `rigging` | 143 | 2 | Production rigging in Blender with armatures, IK/FK, constraints, weight painting, mechanical rigs, facial rigs, and drivers. Use before animation on deforming assets via MCP. | `references/modules/technical/rigging/module.md` |
| `vfx-fx` | 87 | 3 | Cinematic and game VFX in Blender including smoke, fire, particles, trails, and Geometry Nodes FX setups via MCP. | `references/modules/technical/vfx-fx/module.md` |

## 管线、建筑可视化与引擎导出（12）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `archviz` | 71 | 2 | Architectural visualization in Blender for interiors/exteriors with real-world scale, camera composition, PBR materials, and still/animation delivery via MCP. | `references/modules/pipeline/archviz/module.md` |
| `asset-optimization` | 139 | 1 | Validates and optimizes Blender assets for polycount, topology, UV efficiency, material count, naming, collections, and game-ready performance. Use before export on all production assets via MCP. | `references/modules/pipeline/asset-optimization/module.md` |
| `collision-proxy` | 89 | 2 | Collision proxy authoring for games including UCX/UHX naming, convex hulls, capsules, and simple collider meshes in Blender via MCP. | `references/modules/pipeline/collision-proxy/module.md` |
| `export-pipeline` | 172 | 1 | Production export from Blender to FBX, GLTF, OBJ, USD, and Alembic with scale, pivot, rotation, normals, materials, animation, and collision verification via MCP. | `references/modules/pipeline/export-pipeline/module.md` |
| `godot-export` | 85 | 1 | Godot-specific Blender export favoring GLTF/GLB with correct scale, materials, animation clips, and collision shapes via MCP. | `references/modules/pipeline/godot-export/module.md` |
| `lod-pipeline` | 93 | 2 | Dedicated LOD generation, naming, screen-size targets, and validation for game meshes in Blender via MCP. | `references/modules/pipeline/lod-pipeline/module.md` |
| `procedural-modeling` | 131 | 0 | Procedural asset creation for rocks, buildings, vegetation, roads, terrain, pipes, cables, and sci-fi panels using Geometry Nodes and modifier-based workflows in Blender via MCP. | `references/modules/pipeline/procedural-modeling/module.md` |
| `qa-review` | 88 | 2 | Production QA gate for Blender assets using viewport screenshots, validation checklists, naming audits, and ship/no-ship verdicts via MCP. | `references/modules/pipeline/qa-review/module.md` |
| `scene-assembly` | 92 | 2 | Large scene layout in Blender with collections, linking, overrides, streaming-friendly organization, and set assembly via MCP. | `references/modules/pipeline/scene-assembly/module.md` |
| `set-dressing` | 76 | 2 | Set dressing and environmental storytelling placement for interiors and exteriors using prop density, narrative clusters, and readability rules via MCP. | `references/modules/pipeline/set-dressing/module.md` |
| `unity-export` | 92 | 2 | Unity-specific Blender export for scale, axis, materials, humanoid/generic rigs, LODs, and collision import via MCP. | `references/modules/pipeline/unity-export/module.md` |
| `unreal-export` | 98 | 2 | Unreal Engine-specific Blender export for FBX scale, LODs, UCX collision, sockets, materials, and skeletal mesh workflows via MCP. | `references/modules/pipeline/unreal-export/module.md` |

## 核心美术风格（8）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `anime-style` | 74 | 2 | Anime and cel-shaded art direction for Blender with hard color breaks, toon shaders, clean silhouettes, and anime proportion language. | `references/modules/styles-core/anime-style/module.md` |
| `horror-style` | 145 | 2 | Psychological horror art direction for Blender assets inspired by Silent Hill, Resident Evil, Chilla's Art, Fear to Fathom, and Iron Lung. Use for sparse industrial environments, analog aesthetics, and tension-driven lighting. | `references/modules/styles-core/horror-style/module.md` |
| `isometric-style` | 71 | 2 | Isometric and strategy-game art direction for Blender including diorama framing, true-iso camera setup, readable silhouettes, and tile asset rules. | `references/modules/styles-core/isometric-style/module.md` |
| `lowpoly-style` | 132 | 1 | Low-poly art direction for Blender inspired by PS1/PS2, Lethal Company, Mouthwashing, and Fear to Fathom. Use for readable silhouettes, minimal polygons, simple materials, and strong atmosphere. | `references/modules/styles-core/lowpoly-style/module.md` |
| `psx-horror-style` | 82 | 2 | PS1/PSX-era horror art direction combining low-poly affine textures, limited color depth, fog, and psychological horror staging for Blender assets. | `references/modules/styles-core/psx-horror-style/module.md` |
| `realistic-style` | 140 | 2 | Photorealistic AAA art direction for Blender including photogrammetry cleanup, real-world scale, high-poly workflows, PBR accuracy, and scan optimization. Use for cinematic and AAA game realism. | `references/modules/styles-core/realistic-style/module.md` |
| `stylized-style` | 140 | 2 | Stylized art direction for Blender with shape language, exaggeration, color harmony, NPR rendering, and hand-painted asset workflows. Use for non-photorealistic game and animation projects. | `references/modules/styles-core/stylized-style/module.md` |
| `voxel-style` | 73 | 2 | Voxel and Minecraft-adjacent art direction for Blender with block grid modeling, limited palettes, and chunk-friendly assets. | `references/modules/styles-core/voxel-style/module.md` |

## 扩展美术风格（15）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `cartoon-style` | 36 | 1 | Cartoon art direction for Blender with squash-stretch readable shapes, bold colors, and graphic silhouettes for games and animation. | `references/modules/styles-extended/cartoon-style/module.md` |
| `chibi-style` | 19 | 1 | Chibi and SD proportion art direction for Blender characters with oversized heads, simplified anatomy, and cute silhouette rules. | `references/modules/styles-extended/chibi-style/module.md` |
| `comic-book-style` | 28 | 1 | Comic book and graphic-novel art direction for Blender with ink-line emphasis, halftone cues, and high-contrast framing. | `references/modules/styles-extended/comic-book-style/module.md` |
| `frutiger-aero-style` | 16 | 1 | Frutiger Aero art direction for Blender with glossy skeuomorphism, aqua UI cues, nature-tech optimism, and mid-2000s futurism. | `references/modules/styles-extended/frutiger-aero-style/module.md` |
| `hand-painted-style` | 23 | 1 | Hand-painted texture art direction for Blender with brushwork albedo, soft value transitions, and stylized PBR restraint. | `references/modules/styles-extended/hand-painted-style/module.md` |
| `hd-2d-style` | 23 | 1 | HD-2D art direction combining pixel characters/sprites with 3D environments, depth of field, and theatrical lighting. | `references/modules/styles-extended/hd-2d-style/module.md` |
| `manga-style` | 26 | 1 | Manga-inspired art direction for Blender emphasizing monochrome value design, speed lines, screentone feel, and manga panel staging. | `references/modules/styles-extended/manga-style/module.md` |
| `minimalist-style` | 23 | 1 | Minimalist and abstract-leaning art direction for Blender with reduced forms, limited palettes, and negative space. | `references/modules/styles-extended/minimalist-style/module.md` |
| `noir-style` | 23 | 1 | Noir art direction for Blender with high-contrast lighting, wet streets, silhouettes, and monochrome or limited-color grading. | `references/modules/styles-extended/noir-style/module.md` |
| `painterly-style` | 26 | 2 | Painterly art direction spanning watercolor and oil-painting looks for Blender using soft edges, pigment texture, and illustrative lighting. | `references/modules/styles-extended/painterly-style/module.md` |
| `pixel-art-style` | 28 | 1 | Pixel-art and texel-constrained art direction for Blender assets destined for pixel rendering, low-res textures, or HD-2D-adjacent pixel reads. | `references/modules/styles-extended/pixel-art-style/module.md` |
| `retro-16bit-style` | 16 | 1 | Retro 16-bit art direction for Blender-assisted SNES/Genesis-era color richness, dither cues, and sprite-like clarity. | `references/modules/styles-extended/retro-16bit-style/module.md` |
| `retro-8bit-style` | 19 | 1 | Retro 8-bit art direction for Blender-assisted pixel/low-res aesthetics inspired by NES-era constraints. | `references/modules/styles-extended/retro-8bit-style/module.md` |
| `stop-motion-craft-style` | 26 | 2 | Stop-motion and craft aesthetics for Blender including claymation, paper craft, and handmade physical-material cues. | `references/modules/styles-extended/stop-motion-craft-style/module.md` |
| `vector-style` | 16 | 1 | Vector-clean art direction for Blender with flat fills, sharp silhouettes, and UI-like graphic clarity. | `references/modules/styles-extended/vector-style/module.md` |

## 恐怖风格包（8）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `analog-found-footage-horror` | 23 | 2 | Analog, VHS, CRT, and found-footage horror aesthetics for Blender shots including camera imperfections and documentary framing. | `references/modules/horror/analog-found-footage-horror/module.md` |
| `body-horror-style` | 23 | 1 | Body horror art direction for Blender focusing on flesh wrongness, mutation, fusion, and visceral material storytelling. | `references/modules/horror/body-horror-style/module.md` |
| `cosmic-eldritch-horror` | 23 | 1 | Cosmic, eldritch, and Lovecraftian horror art direction for Blender with non-Euclidean cues, impossible scale, and incomprehensible forms. | `references/modules/horror/cosmic-eldritch-horror/module.md` |
| `dream-weirdcore-style` | 23 | 1 | Dreamcore, weirdcore, and traumacore-inspired art direction for Blender with nostalgic wrongness, liminal nostalgia, and surreal childhood spaces. | `references/modules/horror/dream-weirdcore-style/module.md` |
| `folk-horror-style` | 23 | 1 | Folk horror art direction for Blender with rural ritual uncanny, pastoral daylight dread, and community-wrongness storytelling. | `references/modules/horror/folk-horror-style/module.md` |
| `indie-horror-aesthetics` | 19 | 5 | Indie horror aesthetic pack for Blender covering Silent Hill, Fear to Fathom, Puppet Combo, corporate horror, cabin/forest/hospital horror, and related looks. | `references/modules/horror/indie-horror-aesthetics/module.md` |
| `liminal-space-style` | 26 | 2 | Liminal space and Backrooms art direction for Blender with empty transitional architecture, wrong familiarity, and endless repetition. | `references/modules/horror/liminal-space-style/module.md` |
| `mascot-puppet-horror` | 23 | 1 | Mascot and puppet horror art direction for Blender with cheerful brand characters made wrong, felt/foam materials, and uncanny performance. | `references/modules/horror/mascot-puppet-horror/module.md` |

## 世界观与氛围（10）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `apocalypse-worlds` | 19 | 2 | Apocalyptic and dystopian world art direction for Blender including post-apocalyptic, zombie, alien invasion, post-human, dystopian, and utopian contrast sets. | `references/modules/worlds-moods/apocalypse-worlds/module.md` |
| `biome-worlds` | 16 | 1 | Biome and setting art direction for Blender covering underwater, desert, arctic, jungle, underground, and floating-island environments. | `references/modules/worlds-moods/biome-worlds/module.md` |
| `brutalist-mood` | 16 | 1 | Brutalist and concrete-monument mood direction for Blender architecture and scenes with raw concrete, monumental scale, and austere composition. | `references/modules/worlds-moods/brutalist-mood/module.md` |
| `cozy-wholesome-mood` | 23 | 1 | Cozy, cute, wholesome, relaxing, and peaceful mood direction for Blender assets and scenes. | `references/modules/worlds-moods/cozy-wholesome-mood/module.md` |
| `dark-gritty-mood` | 16 | 1 | Dark, grim, gritty, rusty, abandoned, decayed, industrial, lonely, and melancholic mood direction for Blender. | `references/modules/worlds-moods/dark-gritty-mood/module.md` |
| `dream-surreal-mood` | 16 | 1 | Dreamlike, surreal, mysterious, mystical, hopeful, and chaotic mood direction for Blender scenes. | `references/modules/worlds-moods/dream-surreal-mood/module.md` |
| `fantasy-worlds` | 25 | 4 | Fantasy world-building art direction for Blender covering medieval, high fantasy, dark fantasy, and urban fantasy asset language. | `references/modules/worlds-moods/fantasy-worlds/module.md` |
| `historical-worlds` | 19 | 2 | Historical and period world art direction for Blender including Western, pirate, samurai/ninja, Viking, ancient Egypt/Greece/Rome, Victorian, modern, and military eras. | `references/modules/worlds-moods/historical-worlds/module.md` |
| `neon-retrofuturism` | 16 | 2 | Neon, vaporwave, synthwave, and retrofuturistic mood/art direction for Blender with grid horizons, chrome, and dusk palettes. | `references/modules/worlds-moods/neon-retrofuturism/module.md` |
| `sci-fi-punk-worlds` | 19 | 5 | Sci-fi and punk world art direction for Blender including hard sci-fi, space, cyberpunk, steampunk, dieselpunk, atompunk, solarpunk, biopunk, and clockpunk. | `references/modules/worlds-moods/sci-fi-punk-worlds/module.md` |

## 游戏类型导演（13）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `genre-action-combat` | 16 | 1 | Art direction for action, hack-and-slash, beat 'em up, and fighting-game readable combat spaces and prop language in Blender. | `references/modules/genres/genre-action-combat/module.md` |
| `genre-card-party-idle` | 16 | 1 | Art direction for card games, deck builders, party games, idle/incremental, educational, and rhythm game presentational spaces in Blender. | `references/modules/genres/genre-card-party-idle/module.md` |
| `genre-metroidvania-roguelike` | 16 | 1 | Art direction for metroidvania, roguelike, and roguelite games in Blender with biome gates, room modules, and run-readable props. | `references/modules/genres/genre-metroidvania-roguelike/module.md` |
| `genre-narrative-vn` | 16 | 1 | Art direction for visual novel, interactive movie, walking simulator, and story-driven presentation spaces in Blender. | `references/modules/genres/genre-narrative-vn/module.md` |
| `genre-open-world-sandbox` | 16 | 1 | Art direction for open world and sandbox games in Blender with biome landmarks, traversable scale, and discovery props. | `references/modules/genres/genre-open-world-sandbox/module.md` |
| `genre-puzzle-platformer` | 16 | 1 | Art direction for puzzle and platformer games in Blender with readable interactables, jump volumes, and clear hazard language. | `references/modules/genres/genre-puzzle-platformer/module.md` |
| `genre-racing-sports` | 16 | 1 | Art direction for racing and sports games in Blender with track landmarks, stadium kits, and high-speed readability. | `references/modules/genres/genre-racing-sports/module.md` |
| `genre-rpg` | 16 | 1 | Art direction for RPG, JRPG, CRPG, ARPG, and MMORPG worlds in Blender including loot rarity reads and region identity. | `references/modules/genres/genre-rpg/module.md` |
| `genre-shooter` | 16 | 2 | Art direction for FPS, TPS, shooter, battle royale, and extraction-shooter maps and props in Blender with sightline and cover language. | `references/modules/genres/genre-shooter/module.md` |
| `genre-soulslike` | 16 | 1 | Art direction for soulslike games in Blender with monumental melancholy spaces, fog gates, bonfire landmarks, and lethal readability. | `references/modules/genres/genre-soulslike/module.md` |
| `genre-stealth` | 16 | 1 | Art direction for stealth-game spaces in Blender with shadow volumes, patrol-friendly layouts, and concealment materials. | `references/modules/genres/genre-stealth/module.md` |
| `genre-strategy-sim` | 16 | 2 | Art direction for strategy, RTS, turn-based strategy, tower defense, MOBA, city builder, colony sim, and simulation games in Blender. | `references/modules/genres/genre-strategy-sim/module.md` |
| `genre-survival` | 16 | 1 | Art direction for survival and survival-horror gameplay spaces in Blender emphasizing resource props, crafting readability, and tension routes. | `references/modules/genres/genre-survival/module.md` |

## 主机与视觉年代（1）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `visual-console-eras` | 16 | 3 | Visual era art direction for Blender covering PS1–PS5 stylistic cues, retro arcade, DOS, CRT, VHS, and film-grain presentation. | `references/modules/eras/visual-console-eras/module.md` |

## 可选外部云端生成（1，需授权）

| 模块 | 原行数 | 子参考数 | 摘要 | 路径 |
|---|---:|---:|---|---|
| `meshy-3d` | 173 | 0 | Use when generating a Blender asset from a prompt or images with Meshy, or retexturing an existing model. Invoke for Meshy, text-to-3D, image-to-3D, multi-image-to-3D, and Meshy retexture. | `references/modules/optional-cloud/meshy-3d/module.md` |
