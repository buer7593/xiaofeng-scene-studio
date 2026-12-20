# 材质、资源与多机位试拍

先用[工程清单](../scripts/scene_inspect.py)核对对象和相机名。按[运行准备](level-tools.md)将缓存和临时文件放进项目允许的目录，设好 `$blender`、`$blend` 和已创建的临时目录 `$out`。以下命令在小风的 `references/scene-reconstruction/` 目录执行，每次独立打开已保存的 Blender 工程。配置用 UTF-8 JSON，可加 `blend` 文件名及 `blend_sha256` 小写摘要固定来源。

```powershell
$base = @('--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', $blend, '--python')
& $blender @base scripts/material_check.py -- "$out/material.json" "$out/material-report.json"
& $blender @base scripts/asset_check.py -- "$out/assets.json" "$out/assets-report.json"
& $blender @base scripts/render_probe.py -- "$out/probe.json" "$out/probe"
```

三个输出均须未占用。退出 0 表示完成且无已识别的疑点，1 且有新的完整报告表示有待查项，输入错误通常返回 2。渲染中断可能留下不完整的目录，缺少 `shots.json` 时不能当作已完成。核对 `source` 中的工程、视图层和两份摘要。

## 材质与 UV

`material.json` 的最小示例为 `{"objects":["*"],"frame":1}`。`objects` 使用当前视图层可见的直接网格名，支持区分大小写的通配符，每条都要命中。可用 `meters_per_unit` 覆盖场景单位比例。工程未定标时要记录尺度假设。可选 `minimum_px_m` 只作为本次检查的最低密度，不设时只报告实测值及异常。

[材质检测](../scripts/material_check.py)按视口求值网格中面实际使用的材质槽检查。遍历嵌套组的图像纹理节点，记录路径、尺寸、色彩空间及投影。未连接到最终输出的分支也可能被列入。直接把颜色通道接到粗糙度、金属度、法线或凹凸高度时提示复核数据色彩空间，复杂混合和通道打包仍按[贴图约定](lookdev.md)人工核实。

- 平面投影支持默认渲染 UV、指定 UV 层、UV 纹理坐标和静态二维 Mapping 的点或向量变换。`density_skipped` 写明盒式投影、组输入或其他无法追踪的路径。跳过不代表贴图缺失。
- 每个有效三角形按 `√(像素面积 / 世界面积平方米)` 求等效纹素密度，计入非均匀物件缩放、图宽高和映射。`density_px_m` 给出最小值、中位数、最大值，按三角形等权。`stretch_p95` 是两个主方向密度比的 95 分位，接近 1 表示局部各向接近。镜像单列。图集边界、UV 岛间重叠、采样器包裹和屏幕投影都需另外核实。
- `density_review` 按对象和求值三角形去重统计各类疑点。`invalid_world` 是世界面积为零或无效，`invalid_uv` 是世界面积有效但 UV 面积无效。`invalid_faces` 最多给出八个求值网格面索引。先按物件、槽和 UV 层定位，再核对节点，同一片面可能被多张贴图重复报告。用棋盘格和近镜检查实际影响。

## 工程资源

`assets.json` 可写 `{"require_packed":true}`。允许同目录旁置资源时改用 `false`。[资源检查](../scripts/asset_check.py)遍历图像、声音、字体、链接库、影片、缓存和体积数据块，列出内嵌、包内相对外链、非便携路径和缺失项。对可读文件或首份内嵌数据计算 SHA-256。检查单幅图像加载尺寸和音频元数据，序列、多瓦片及未分类路径需另查。`blend_paths` 可能仍含已内嵌音序条的原路径。独立交付需按[交付复核](delivery.md)隔离副本验证，核对解码与素材使用记录。

内嵌图像和视频序列编辑器的图片条可能指向同一路径。图片条仍需独立读盘，逐项查看 `image_strips` 中的场景、条名和文件状态。检查文件存在性后还要在隔离副本中解码关键帧。仅当实际选用的 Essentials 笔刷与安装目录下的笔刷库路径一致时，工具才将该未分类路径记入 `builtin_brushes`。同名的用户文件仍需核查。

## 多机位试拍

将示例的相机名换成当前视图层里的透视或正交相机，保存为 `probe.json`。

```json
{
  "percent": 25,
  "samples": 4,
  "engine": "CYCLES",
  "ev_delta": 0.5,
  "shots": [{"camera": "A", "frame": 1}, {"camera": "B", "frame": 12}]
}
```

[试拍](../scripts/render_probe.py)在独立后台进程中按指定相机和整数帧各渲染一次，按当前曝光和偏移后的曝光保存同一结果，输出两张 RGB 8 位 PNG 及机位、帧、投影、色彩变换和摘要。`percent` 取 1–100 的整数，`samples` 取 1–4096 的整数，`ev_delta` 为非零且绝对值不超过 5 的档数。引擎可选 `CYCLES` 或 `BLENDER_EEVEE`，省略时沿用工程支持的引擎；Cycles 默认使用 `CPU`，可用可选字段 `"device": "GPU"` 切换显卡加速。

为防机位被切换或额外写出文件，试拍在内存中解除相机标记绑定并关闭音序器、叠字、透明背景、多视图和局部渲染，默认关闭合成器（如需核验合成光雾或辉光，可显式设置 `"use_compositing": true`），进程结束后丢弃更改。正式效果需在原引擎及原合成下另验。接着按[离线对照与交付检测](delivery-tools.md)比较同次曝光或两版工程。
