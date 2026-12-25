# 三态重叠面与异常几何检测

按[几何复查](geometry.md)选出同一帧、同一视图层下可能相互遮盖的构件。先用[工程清单](../scripts/scene_inspect.py)核对名称。检查接缝时把两侧一起纳入，单独检查每一侧会漏掉跨物体重叠。

## 配置与运行

在项目外作业区保存本次试算的 UTF-8 配置。下例检查 `Facade` 和所有 `Trim_` 开头的构件，改用工程里的实际物件名。可在顶层加 `blend` 文件名及 `blend_sha256` 小写摘要锁定工程。省略 `frame` 时取当前整数帧。

```json
{
  "frame": 1,
  "groups": {"meshes": ["Facade", "Trim_*"]},
  "geometry": {
    "plane_distance": 0.00001, "angle_deg": 0.00256,
    "edge_margin": 0.000002, "min_area": 1e-12, "sample_limit": 12
  }
}
```

配置中只需提供 `groups.meshes`。其余组可用 `@组名` 引入。按当前视图层中视口可见、物体自身未禁用渲染的直接网格选组，区分大小写，每条模式都要命中。三态共用同一组，报告的 `source.groups.meshes` 可核对实际清单。若视口与渲染的可见范围有差异，另查隐藏物、集合和相机可见性。

在小风的 `references/scene-reconstruction/` 目录中使用 PowerShell。按[运行准备](level-tools.md)准备项目外的临时目录和缓存，设好 Blender 路径 `$blender`、已保存的工程路径 `$blend`、临时目录 `$out`，将配置保存为 `$out/geometry.json`。

```powershell
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 $blend --python scripts/geometry_check.py -- "$out/geometry.json" "$out/faces.json"
```

[检测脚本](../scripts/geometry_check.py)只读工程，拒绝覆盖报告。核对新报告的工程与配置摘要、帧、视图层和三种状态。退出码 0 表示在指定范围及阈值内无待查项，1 配合完整报告表示有 `issues`，输入或写入错误通常返回 2。没有新报告时先查 Blender 日志。

## 从报告定位

- `states.BASE` 读取原始网格和物体变换。`VIEWPORT` 使用视口依赖图。`RENDER` 用临时渲染引擎读取渲染依赖图，关闭合成和序列处理，不输出画面。脚本校验实际图类型、场景、视图层、帧和求值对象。若 `graph` 为空且有 `unavailable`，根据 `reason` 补查该状态。
- `counts` 按原多边形对及朝向计叠面。`duplicate_same` 为同向整面重复，`partial_same` 为同向局部叠面。`duplicate_contact`、`partial_contact` 为反向贴合，另列供检查装配意图，不自动报错。看 `samples` 中 `a`、`b` 的物件名、该状态下从零开始的面索引和重叠区世界坐标 `point`。每类最多保留 `sample_limit` 条，计数不截断。求值面索引不能直接用于编辑原网格。
- `nonfinite_vertex` 为非有限世界坐标的顶点。受影响的三角形跳过叠面计算。`degenerate_triangle` 为面积不超过 `min_area` 的三角形，`degenerate_face` 为没有有效三角形的有限面，两项可同时出现。`empty_mesh` 表示该状态无面。`winding_conflict` 标记恰有两个相邻面却同向遍历的共享边，需检查局部翻面。它无法判断整个闭壳朝内、分离顶点的相邻面或非流形边。

## 阈值与边界

示例给出默认阈值。长度为世界 Blender 单位，面积用其平方。依据 `source.scale_length`、实际尺度和最窄有效缝隙调整。脚本取 `loop_triangles` 的世界坐标，用包围盒筛选候选，判断法线平行或反平行偏角是否在 `angle_deg` 内、两组三角顶点到对方平面距离是否都在 `plane_distance` 内。再投影到共同平面，沿两组三角形的边做分离轴检查，排除只接触边或点及落在 `edge_margin` 内的薄片。通过后按边界顶点循环是否在距离容差内逐点匹配区分整面与局部重叠。不同分段的相同轮廓可记为局部重叠。

三态检查不覆盖未展开的派生实例、着色器置换、非共面穿插或最终像素可见性。非平面多边形对角线不同、几何小于阈值或动画只在其他帧出错都可能漏检。大型场景按相邻区域分批并保留交界两侧。若只有求值态出现叠面，先按世界位置检查阵列、镜像、细分和倒角，再从原机位和斜侧复拍。
