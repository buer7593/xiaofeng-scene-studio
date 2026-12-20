# 交付复核与交接

用[离线对照与交付检测](delivery-tools.md)生成可单独打开的试拍页，核对声明文件、资源、尺寸、摘要与视频解码。

根据委托范围选择下列检查。项目已有专用验收脚本时，先核对它读取的版本、帧、集合和输出位置，避免旧脚本覆盖历史报告。遵守仓库对临时目录、版本递增、注册表和校验命令的要求。

## 工程能否独立使用

1. 保留可编辑对象、相机与必要的生成参数。将新版本写入空闲目标，输出不同轮次和不同用途的图像时分目录或用明确标识隔离。原图、正式交付和临时数据分开存放。
2. 在启用后台前，把系统临时目录、Blender 配置和缓存、着色器缓存及渲染输出指向项目允许的工作目录。用独立进程执行 `blender --background --factory-startup --disable-autoexec --python-exit-code 1 <工程路径> --python <校验脚本>`，检查退出码、报告路径和实际产物。核对打开时的场景、活动相机、帧、显示设置与预期一致。
3. 按[几何复查](geometry.md)记录基础、视口和渲染状态的同向共面与接地结果。按[运镜复查](motion.md)记录相机净距、视线、切换与解码范围。对未测项区分“不适用”“缺条件”“执行失败”，注明影响。
4. 对承诺内嵌的工程，将副本放进无法通过相对路径找到源素材的隔离目录，检查外链、绝对路径和音序条。禁用外部回退或核验读取来源，实际解码贴图、混音，按需比较尺寸、声道、采样和摘要。无需移走或改名原素材。若交付依赖旁置资源，改测完整目录副本，保留相对路径与素材清单。

## 画面和离线对照

- 主镜保留原图、基准版与候选版，标注来源、机位、帧、分辨率和输出类型。只有同构图、同裁切的图才做滑动或同步放大。新机位单列，增加最能暴露本轮问题的近景、反打或高位。
- 按[美术评审](art-direction.md)检查全图、局部目标、保护区与其他视角。原图一致性、上一版以来的变化、技术验收分别给出证据。试拍或旧视频不能代表新版本成片。
- 需要离线页时，优先沿用项目模板。用相对路径和本地资源，确保离线打开不依赖远端字体、脚本或服务。逐项核对资源文件、前后图配对、局部定位和视频来源。检查实际切换、缩放和定位行为，若只查了文件存在性，标明交互尚未实测。

## 收尾

对照项目注册表更新本轮实际变化的入口、说明和来源版本。沿用的预演保留原版本与类型，未生成的产物不登记为已完成。执行项目规定的结构、脚本、资产与链接检查，复核登记后入口能打开。只清理本次创建且不再被使用的临时文件。

交接按“可打开的结果 → 制作起点与保留项 → 主镜和问题机位的变化 → 复查范围及已知缺口”组织。标明推定空间和未完成的烘焙、碰撞或引擎性能验证等相关边界。若中断，按[恢复流程](workflow.md)留下最后可重开的版本和待完成步骤。

## 锁镜与冷重开

在本资料包根目录执行。白模验收后把 `{"mode":"capture"}` 写入 `$out/capture.json`，以新进程打开已保存的白模。锁定工程默认主镜与时刻。需要后续镜头时另做试拍，不把运镜的其他帧与主镜冻结帧混比。

```powershell
$flags = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @flags $blockout --python scripts/cold_check.py -- "$out/capture.json" "$out/lock.json"
```

检查退出码、`source`、`lock` 与 `issues`。确认基准无误后，另存工程到 `$final`。用独立交付副本和原始锁镜报告复查，禁止用终版重建基准。

```powershell
$baseline = Get-Content -Raw -Encoding utf8 "$out/lock.json" | ConvertFrom-Json
$hash = (Get-FileHash -LiteralPath $final -Algorithm SHA256).Hash.ToLowerInvariant()
@{mode='verify'; lock=$baseline.lock; blend_sha256=$hash} | ConvertTo-Json -Depth 12 | Out-File -Encoding utf8 -NoClobber "$out/verify.json"
& $blender @flags $final --python scripts/cold_check.py -- "$out/verify.json" "$out/final-report.json"
```

`verify` 要求完整镜头基准。工程摘要优先用交付记录中的期望值，示例只锁定本次读取。需要全打包时在配置中加 `require_packed` 为 `true`。资源、可见网格与默认帧检查仅说明技术状态，另核对真实渲染、序列、外链和目标媒介。
