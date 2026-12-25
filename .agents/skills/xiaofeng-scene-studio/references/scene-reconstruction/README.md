# 小风场景搭建配套参考资料

这里保存与参考图理解、三维重建、空间关系、镜头校验、材质和灯光判断、动画预演以及交付回读有关的配套参考资料。它们都属于 `xiaofeng-scene-studio`，只在当前自然语言任务需要时读取，不是单独技能、固定流程或任务管理器。

这些资料支持从单张截图、照片、原画或已有工程开始工作。模型可以根据当前问题选择需要的分析、建模、比较和校验方法，也可以只使用其中一项。未知的背面、真实尺寸和画外空间必须写成推断，真实画面和目标宿主回读才是对应验收的证据。

环境要求为 Blender 5.3+ 与 Python 3.10+。默认执行后端是 Blender 5.3.1 无头 CLI，按[产出目录与命名](references/delivery.md#产出目录与命名)选择输出路径。按[工具环境与打包](references/delivery.md#工具环境与打包)把中间计算和运行缓存放在项目外，需保留的报告和验收资料归入对应场景版本。这里的脚本包括 `pinhole.py`、`overlay_check.py`、`image_compare.py`、`motion_check.py`、`scene_inspect.py`、`layout_map.py`、`traversal_check.py`、`visibility_check.py`、`geometry_check.py`、`contact_check.py`、`camera_check.py`、`material_check.py`、`asset_check.py`、`render_probe.py`、`comparison_page.py`、`delivery_check.py` 、`cold_check.py` 和公共模块 `check_common.py`、`level_scene.py`。具体脚本是否适用，由模型根据输入和目标判断。

`references/` 保存详细方法，`local/` 保存 Geometry Nodes、雨水和水体适配资料，`assets/geometry-nodes.blend` 是 Blender 5.3.1 可追加的节点样例，不是默认场景模板。

以下命令和内部说明均从本目录执行。示例短文件名用于说明参数，正式输出按上述命名规则写入，工具固定的依赖名保留。普通 Python 依赖见 [requirements.txt](requirements.txt)，视频解码另用 FFmpeg。`pinhole.py` 是导入使用的投影库。`scene_inspect.py` 读工程，`--draft` 读清单。输出目录先建父级，每次使用新文件名。

```powershell
# $blender、$blend、$out 分别指向本机程序、已保存工程和项目外的本次作业目录
$base = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1',$blend,'--python')
& $blender @base scripts/scene_inspect.py -- "$out/scene.json"
python -B scripts/scene_inspect.py --draft "$out/scene.json" "$out/drafts"
```

每条命令先核对退出码和新报告再继续。异常、`REVIEW`、疑点或覆盖量为零时定位原因。锁镜与重开见[交付复核](references/delivery.md)，离线比较按[交付检测](references/delivery-tools.md)执行。
