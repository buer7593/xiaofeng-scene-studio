# 离线对照与交付检测

在小风的 `references/scene-reconstruction/` 目录用带 Pillow 的 Python 执行，`$out` 指向项目外的作业目录，只存临时输入和计算中间文件。`$package` 是普通文件夹，默认不生成压缩包，指向[本次被验版本的实体产出目录](delivery.md#产出目录与命名)。示例时间、名称和机位按实际生成记录替换，清单同步更新。所有输出都用新文件名。输入清单为 UTF-8 JSON，资源路径用正斜杠，不得越出清单指定的根目录。

## 先对齐机位

按[试拍指南](lookdev-tools.md)取得一组或两组 `shots.json` 及相邻的 PNG。

```powershell
python -B scripts/comparison_page.py "$out/probe/shots.json" "$package/20250102_1050_灯塔广场_曝光对比.html"
python -B scripts/comparison_page.py "$out/probe/shots.json" "$package/20250102_1100_灯塔广场_机位对比.html" --candidate "$out/next/shots.json" --regions "$out/regions.json"
```

[离线页工具](../scripts/comparison_page.py)默认使用一次试拍中的两档曝光。带 `--candidate` 时配对两组各自的 `before`，要求相机名、帧号、机位矩阵、投影与尺寸一致。还会核验 PNG 摘要及实际分辨率。手工检查显示变换、引擎、裁切和被摄物是否适合逐像素比较。不同机位单独评审。

`regions.json` 按相机名列出全部机位，每个值沿用[区域取样](art-direction.md)的配置。原点在左上，坐标归一化。同一相机各帧共用框，目标移出时应分组试拍。

```json
{
  "A": {
    "主体": {"box": [0.3, 0.4, 0.5, 0.7], "goal": "brighten", "tolerance": 2},
    "天空": {"box": [0.1, 0.1, 0.7, 0.2], "goal": "protect", "tolerance": 5}
  },
  "B": {"近景": {"box": [0, 0.5, 1, 1], "goal": "observe"}}
}
```

缺省只观察全图。`brighten` 和 `darken` 要求指定方向的均值变化严格超过容差，`protect` 要求逐像素绝对差的均值不超过容差，亮度标度为 0–255。未达标仍生成页面，退出 1。页面内嵌图像，可以单独离线打开。切换机位、拖动分隔、按 B 切换全图，点击区域按钮定位，双击放大或还原。对大图先估算内存和文件体积。

## 按交付清单验收

`files.json` 里每个 `file` 相对 `$package`。下面示例只演示字段。按实际版本核对工程、视频和静帧，重要文件添加来自独立记录的 `sha256`，未提供时只记录当次摘要。

```json
{
  "files": [
    {"file": "20250102_1030_灯塔广场_v03_夜景.blend", "version": "v03"},
    {"file": "20250102_1100_灯塔广场_机位对比.html", "kind": "comparison"},
    {"file": "预览/20250102_1040_灯塔广场_主镜.png", "size": [1920, 1080]},
    {"file": "预览/20250102_1045_灯塔广场_预演.mp4", "version": "v02", "kind": "previs", "frames": 60, "audio_streams": 0}
  ]
}
```

```powershell
python -B scripts/delivery_check.py $package "$out/files.json" "$package/20250103_0915_灯塔广场_验收.json"
```

目录和命名按[目录验收](delivery.md#产出目录与命名)单独核对。[交付检测](../scripts/delivery_check.py)检查空文件、缺失、目录边界、摘要、声明图片的解码和尺寸。对声明视频使用 FFmpeg 全片解码首条视频轨和音轨，检查解码帧数与音轨数量。优先用 `--ffmpeg` 指定程序，也可从 PATH 或 imageio-ffmpeg 查找。缺少解码器会记录待查。版本和用途来自清单，不从文件名猜测。声音内容、同步和时间戳仍按[音画流程](motion.md)核实。

HTML 检查直接资源属性、内联 CSS 及内联脚本中常见的路径字面量。只在脚本中出现且无法直接解析的路径会同时列入 `errors` 和 `script_candidates`，按同一条疑点计。先查脚本是否会补上目录，再核对拼接后的实际文件。工具不执行脚本，也不追踪外部样式表、历史页或 Markdown 中的下级链接。

对照页在清单中指定 `kind` 为 `comparison`，无法识别或零图时报告问题。每个机位帧应有两张内嵌 PNG。兼容旧版卡片页的数据校验，旧版查看器的操作以实际控件为准。对新生成的页面另查必要控件、数据块、来源标识和初始化脚本，解码每对 PNG，核对摘要与尺寸，并按页面记录的区域、目标和容差重新计算亮度及判定。区域选择和来源摘要仍要对照独立记录。`embedded` 只统计这种对照页的内嵌 PNG，普通画册显示 0 时仍可能带有内嵌缩略图。另验缩略图、实际交互和说明文档中的链接。工程内容由 [Blender 资源复核](lookdev-tools.md)负责。

从实际要移交的目录副本运行检测。把画册看图所需的图片、页面中的导航入口和历史页面的下级依赖分开列明。补齐跳转目标后，若承诺能浏览历史内容，应将历史页也写入清单逐页复测。若只需单页独立审阅，可另交内嵌图片的对照页。核对视频时区分容器标称时长、编码填充与解码后有效节目段，不能仅凭轨道时长差判定音画漂移。

输出 `issues` 为空时退出 0，有待查项时退出 1，参数或清单错误通常退出 2。交接时标明覆盖范围、已知缺口、候选去留和视频真实源版本。
