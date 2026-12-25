# 关卡布局、通行与视线检查

先按[关卡设计](level-design.md)选出要验证的活动、岔口和地标。工具只检查指定的网格与折线。怀疑入口可被绕过时，把穿门和绕行分别画成路线，比较两条路线的支承、障碍和来向视野。

## 先查对象，再选组

在小风的 `references/scene-reconstruction/` 目录用 PowerShell 运行。将 `$blender` 设为 Blender 可执行文件，`$blend` 设为已保存工程的绝对路径，`$out` 设为已核实的项目外作业根下尚未占用的绝对路径。按[工具环境与打包](delivery.md#工具环境与打包)隔离本次进程的临时文件、Blender 用户目录和缓存。需交付的测量与报告另存到对应场景版本。命令各自启动独立进程，只读工程，输出文件必须尚不存在。

```powershell
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$base = @('--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', $blend, '--python')
& $blender @base scripts/scene_inspect.py -- "$out/scene.json"
```

[工程清单](../scripts/scene_inspect.py)按保存时的场景、视图层和帧列出相机、灯光、单位、渲染设置和可见网格。用 `meshes` 的对象名、世界包围盒 `bounds` 和求值面数 `viewport_faces` 选组。跳过无面或包围盒为空的对象。仅关闭渲染的网格仍可能参与检查。隐藏或排除的网格、非网格、派生实例和渲染求值不在检测范围内。

## 一份配置供三个工具共用

将下例按工程调整后保存为 `$out/case.json`，使用 UTF-8 和唯一键名。示例地面 Ground 在 Z=0，覆盖 X、Y 各 ±6。Tower 是以 (0, 4, 2) 为中心、尺寸为 2 × 2 × 4 的实体。来路沿 +Y 到塔前，去程应能看到塔，返程时塔在身后。

```json
{
  "frame": 1,
  "bounds": [-6, -6, 6, 6],
  "z_range": [-1, 6],
  "groups": {
    "ground": ["Ground"],
    "buildings": ["Tower"],
    "obstacles": ["@buildings"],
    "sight": ["@ground", "@buildings"]
  },
  "routes": {"到塔前": [[0, -4], [0, 2]]},
  "layout": {"labels": {"塔": [0, 4]}},
  "traversal": {"radius": 0.3, "height": 1.8, "step": 0.25, "slope_deg": 35, "spacing": 0.25},
  "visibility": {
    "eye_height": 1.6, "spacing": 0.5, "fov_deg": 90,
    "targets": {"塔身": {"group": "buildings", "point": [0, 4, 2]}}
  }
}
```

- **坐标与版本。** 世界坐标以 Z 向上，长度均为 Blender 单位（BU）。依据工程的 `scale_length` 与尺度参照换算角色尺寸。`layout.unit` 只改图例。可用 `blend`（含扩展名的文件名）、`blend_sha256`（小写摘要）锁定版本。`frame` 取整数，省略时沿用当前帧。换帧后留意几何和可见性变化。
- **分组。** [共用读取逻辑](../scripts/level_scene.py)按对象名区分大小写，支持 `*`、`?` 等通配符和 `@组名` 引用。所有组都要能展开，每条模式都需命中。地面组只放预期承接面，按 `z_range` 从上向下取第一处命中。桥上桥下应分开选组或分层限定高度。障碍组包含墙、栏杆和顶棚。视线组必须包含全部地面与目标网格，另加可能挡视线的物体。多座建筑应为每个地标单列目标组，避免把前方另一栋楼误算成目标。
- **路线。** 每条至少两个 XY 点，相邻点不能重合。两种检查分别用正数 `spacing` 作为最大水平间距，逐段均分并保留折点。里程按水平折线累计。单独运行时可删去无关配置段及未引用的组，布局图可省略路线。

```powershell
$case = "$out/case.json"
& $blender @base scripts/layout_map.py -- $case "$out/layout.svg"
& $blender @base scripts/traversal_check.py -- $case "$out/traversal.json"
& $blender @base scripts/visibility_check.py -- $case "$out/visibility.json"
```

逐条查看 `$LASTEXITCODE` 和本次产物。0 表示成功生成且无待查项。通行和视线脚本在写出含 `issues` 的报告后返回 1。输入、配置或写入错误通常返回 2。Blender 脚本异常也可能返回 1，缺少完整新报告时先看报错。复测时核对 JSON 的 `source` 或 SVG 的 `metadata` 中的工程和配置摘要、帧、视图层、实际选组。

## 从结果复查现场

先核对分组能否覆盖实拍中遮住目标的构件。柱、斜撑、栏杆和门扇可能分散在与建筑不同的集合。追加可疑遮挡物后重放同一路线，比较首命中物与遮挡区间。把地标上的定位点和其余遮挡部分分开，避免把视线碰到建筑任何位置都算作看到了入口。

若首命中在两个构件之间跳变，先排查[同向叠面](geometry-tools.md)。要判断门楼能否辨认，可将相关构件作为一个目标组。要判断门牌或门洞是否可见，单列局部目标，保留其他构件作为遮挡物，调整搭接后复测同一视线。

- **[正射图](../scripts/layout_map.py)** 需要 `bounds` 为 [最小 X, 最小 Y, 最大 X, 最大 Y]，路线和标签须在框内。`layout` 可用空对象，或指定标题 `title`、单位、标签及长边格数 `resolution`（32–768，默认 320）。地面按高程着色，建筑显示含挑檐的顶投影。格心射线会漏掉窄缝和下层，图上线条相交处需再看剖面。
- **[通行报告](../scripts/traversal_check.py)** 用正半径与身高，要求 0 ≤ 台阶限高 < 身高，坡度限值为 0–90°。`grounded` 只数中心有地面的站点，`supported` 要求中心及左右各偏移一个半径都命中。存在阻挡、接触或超限等实测疑点时为 `flagged`，只有缺测或高差不明确时为 `unknown`，无疑点为 `clear`。hazards 与 unresolved 分别保留各类站点数。coverage_incomplete 标明是否存在地面缺测。`issue_counts` 按类型统计站点，`issues` 合并同类同物体的连续区间，保留首个证据。沿 `s` 到 `s_end` 加密并横移采样。纵向与横向台阶取扣除局部坡面趋势后的高差，突降先排查射线穿缝落入下层。向上命中不高于限高的 `low_contact` 仍需查门槛和落脚面。侧向与段间探针只查部分高度，不能证明角色连续碰撞体能通过。
- **[视线报告](../scripts/visibility_check.py)** 眼高为正，水平视角为 (0, 360] 度。`point` 选在目标实体内或表面。去程 `outbound` 和返程 `return` 各自从零计程，折点按转向前来向检查。看 `spans` 的首点、里程与遮挡物。`visible` 表示先命中目标组，`blocked` 表示被挡，`outside` 表示在水平视野外。后两者可以符合设计。`miss` 或 `no_ground` 才会生成待查项。单条射线不计垂直视角、透明度、雾和画面占比，关键路口还需从实际视高检查能否认出入口。

**坡道与直坎相接。** 两端坡度给出的高差余量分处限高两侧时，工具在纵向或横向区间中点补测，最多二分六层。仍无法区分时以 `step_uncertain` 标记位置和估计范围。补测落空也会记入缺测，即使原站点都有支承。其他明确疑点仍会显示。站点总数不含补测点，`max_step` 只统计有确定估计的纵向残差。坡度来自命中面的法线，窄倒角和踏步边缘需要用剖面区分。

**正上方或正下方的目标。** 水平投影为零时直接测遮挡，眼点与目标重合则记 `miss`。即便射线畅通也可能需要抬头才能看见。先从行进方向平视，再转向目标检查实际辨识度。

## 路线交接处的横截面

按需要挑选门洞、楼梯接平台、栏杆、转角、返回路线和多层交界。半径与身高沿用目标游戏的角色定义。未知时先试假设尺寸并说明影响。个别踏步中心上方无障碍，仍需区分两侧净宽、步高、低矮柱脚与路线偏移。优先用目标碰撞代理，另列视觉网格上的风险。美术倒角的局部陡坡不能直接判为玩法受阻。

traversal 可选 section_reach，单侧探测范围默认取半径三倍，不能小于半径。沿各段的垂线同时向左右发射射线。只有同一高度两侧均命中才计入 two_sided_samples。narrowest 保留最窄实测截面的中心、里程、高度、两侧物件、命中点和距离。width_margin 为宽度减角色直径。

- narrow 表示此处静态间距不足。off_center 表示宽度可容纳直径，但路线偏向一侧。fits_section 只描述该截面。没有双侧命中时 narrowest 为空，仍需看 obstacle、headroom、cross_step 和地面覆盖率。
- 可横移或改变尺寸后比较。测点之间、动态障碍、跨层落差、球形脚底和可跨低障碍要用实际角色另验。
- 使用场景技能的后台 asset_review 任务时，参数可增加 passage 对象，沿用本文 routes、groups、z_range 和 traversal。只读同一保存帧，结果另存为 passages.json。按各路线状态与实际证据判断，任务成功不表示通路已通过。

需要判断动态净空时，按实际角色尺寸与选定门扇状态分段抽样。把门内和接缝分开看，必要时缩小间距或改测碰撞代理。直线路径被装饰阻挡时，可比较不同绕行路线。报告指出假设、命中物和未知区域。静帧构图可略过，实际可玩性仍看引擎。
