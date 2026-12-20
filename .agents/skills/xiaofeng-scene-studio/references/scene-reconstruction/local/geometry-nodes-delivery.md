# 几何节点组复用与交付验证

选择方案见[制作方法](geometry-nodes.md)。这里提供三个可编辑的 Blender 原生节点组。样例为 [geometry-nodes.blend](../assets/geometry-nodes.blend)，使用 Blender 5.3.1 制作。它不依赖脚本自动运行、外部贴图或插件。其他版本先在副本验证能否打开。

## 只取需要的节点组

打开样例可直接查看修改器。若用户已有工程，保留原文件，在新版本中用 File → Append → 选择样例 → NodeTree → 选择所需组。给目标曲线或网格添加 Geometry Nodes 修改器，选择刚追加的组。按下表指定原型或材质。节点组内没有绑定庭院物件。避免把样例的引导线、灯光和构图一起带入。

| 节点组与样例宿主 | 适用输入和可调项 | 边界 |
| --- | --- | --- |
| `GN_PathModules` · `CRV_01_Walkway` | 曲线。指定独立 `Prototype`，每条样条 `Count` 取 2–256，`Size` 控制统一缩放，`Follow` 决定是否沿水平切向转动 | 原型 X 轴沿路、Z 轴向上。适合俯视弯道和直立路灯。陡坡贴合与沿线连续扭转需另设旋转基准。默认输出实例，不带原曲线 |
| `GN_SurfaceScatter` · `SM_02_BankScatter` | 有面的网格。指定 `Prototype`，`Density` 控制泊松候选密度，`Separation` 控制最小中心距，`Seed` 控制分布，`Size` 控制整体尺度 | 只输出散布物。存在浮点属性 `scatter_weight` 时按 0–1 权重调密度，否则全域可用。样例用面域。需要保留地表时用独立载体或加合并分支 |
| `GN_CurveGrowth` · `CRV_03_LightTrail` | 开放曲线。设置材质 `Surface`、半径 `Radius`、截面边数 `Resolution`。关闭 `Animate` 时 `Progress` 取 0–1，开启后按 `Duration` 秒长满 | 从场景第 0 秒起算，长满后保持，零进度为空。修改起点或做接力生长时先减去各段延迟。不会自动产生移动水珠、碰撞或流体 |

前两组的 `Realize` 默认关闭。原型原点决定实例落点，检查原型是否在画面中额外显示。样例中的桥板和花簇原型单独放在第二个集合中。引导路径、灯带曲线和支撑轨分别建模，修改其中一条不会自动改其他路径。需求是同步变形时，改为共用一条引导曲线并沿法线做偏移，再拆出各自分支。

## 在目标工程中使用

- 先核对目标工程自己的输入约定和现有形体模块，确认是否已有形体可以解决问题。通用 `repeat` 不等于 Repeat Zone。不要编造未被工程支持的节点配置，也不要把另存的节点成果伪写回旧任务的清单。
- 需要节点图时，从用户指定版本或当前工程副本开始，在独立目录保存可编辑母版、检查图及必要的导出副本。记录父版本、宿主、原型、组名、关键参数、材质和种子。后续调整打开这份节点母版。用户只改一个物件时优先改它的修改器输入。改内部连接前确认组是否被共用，必要时先复制组。
- 创建新组时用 `GeometryNodeTree`，按用途设置 Geometry 输入输出、接口类型、默认值、范围和说明。让节点从输入向输出排列，标清遮罩、分布、取向和交付分支。设置节点模式后再根据启用的插口连线，同名隐藏插口可能属于另一数据类型。
- 可将雨丝实例、沿曲线移动的水珠、出水面和冲击波纹分成不同节点组。以场景的实际出水点、流速和水面法线为输入，按同一时钟核对接触时刻。见[专项复核](rain-water-adapters.md)。

## Blender 5.3.1 脚本要点

下列片段运行于 Blender 的 Python 环境。用当前技能文件夹下的 `assets/geometry-nodes.blend` 解析出 `asset` 路径。调用前检查目标物件是否已经有目标组，避免重复追加。代码示例返回实际导入的本地组，避免同名时取到旧组。

```python
import bpy

def append_group(asset, name):
    with bpy.data.libraries.load(str(asset), link=False) as (src, dst):
        if name not in src.node_groups:
            raise KeyError(name)
        dst.node_groups = [name]
    group = dst.node_groups[0]
    if group is None or group.library or group.bl_idname != "GeometryNodeTree":
        raise RuntimeError("未得到本地几何节点组")
    return group

def set_input(obj, mod, label, value):
    sockets = [s for s in mod.node_group.interface.items_tree
               if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.name == label]
    if len(sockets) != 1:
        raise ValueError("找不到唯一输入 " + label)
    key = sockets[0].identifier
    mod.properties.inputs[key]["value"] = value
    obj.update_tag()
    bpy.context.view_layer.update()
```

例如在新曲线宿主 `obj` 上使用 `mod = obj.modifiers.new("Walkway", "NODES")`，将 `mod.node_group` 设为 `append_group(asset, "GN_PathModules")` 的返回值。用 `set_input(obj, mod, "Prototype", prototype)` 传物件，随后设置 `Count`。旧代码里写死的 `Socket_2` 在新组中可能指向别的输入。批量追加时给 `dst.node_groups` 赋名称列表的副本，离开上下文后列表元素会变成数据块。其他 Blender 版本先检查真实 API。

## 验收按交付物区分

1. **母版。** 保存并用独立进程重开。检查原型、引导线、材质、输入和修改器仍在。未展开时看 Spreadsheet 实例域，或在依赖图 `object_instances` 中按宿主和原型过滤。原始网格的顶点数不能证明最终实例数量。需要网格时查 `evaluated_get(depsgraph)` 的结果，临时 `to_mesh()` 用完调用 `to_mesh_clear()`。
2. **调整。** 数量、间距、种子、权重、进度每次只改一个。例中 23 块板的弯道内侧曾互相压住。保持数量，缩短板的沿路长度和横向宽度后，再用俯视足迹及实际镜头确认间隙。输入范围代表合法参数，不能保证每种组合美观。
3. **静态 GLB。** 先查当前导出器的对象筛选和 Geometry Nodes 支持范围。曲线宿主不能靠可见性推断会被导出。保留母版，在交付副本的目标帧按需打开 `Realize`，在引用的原型和引导线都还存在时，从求值结果建立独立网格并保留世界变换。随后选中导出物。核对 UV、材质和烘焙纹理，空场景重导入，按对象比较三角面、材质槽和世界包围盒。目标链路明确支持实例时，可先用小样验证保留实例。
4. **动画与网页。** 一个静态网格只代表选定时刻。要保留可编辑逻辑就交付母版。视频核对开始、变化和收尾。网页需要互动时传递路径、参数、种子与时间基准，按 Three.js 的坐标系重建所需运动，或验证目标格式支持的变换动画。种子相同但随机算法不同，布局也可能不同。需严格还原时直接传采样后的实例变换。在浏览器切机位、暂停、恢复并对照同一时刻，未验证就注明范围。

**迁移自检例**　在空工程仅追加这三组，换成 4 米开放直线、立方体和新平面。排布 5 件，沿线中心距应为 1 米。无权重时平面应能散布，密度调零后应清空。生长关掉自动计时，进度调为 0.375，管线应长 1.5 米。数量改变后检查另两组未受影响。

导出选项和限制可对照 Blender 的 [glTF 说明](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html)。实例处理见[实例与展开](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/instances.html)。本项目以实际版本和读回结果为准。
