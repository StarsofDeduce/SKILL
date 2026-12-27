# 一盏灯到底照到了哪里

有时窗框的高光已经足够亮，站在窗边的人却只能得到很弱的侧光。要分清是灯打偏了、格栅挡住了光，还是大面积天光稀释了反差，可以在候选脚点做一次受控实验。实验没有人像输入。

## 一次实验只选一个灯对象

在工程副本里放好正式机位。让场景保留主光、环境、真实遮挡和地面反射。选择一盏正在参与渲染的正能量灯。让灯名、位置、方向和控制器在所测帧保持稳定。若整组灯共用一个数据块，仍按对象名只切换其中一件。查集合实例、灯光链接和驱动，确认没有额外机制把灯重新启用。用单一活动视图层、方形像素和全幅透视相机。

[采集程序](../scripts/probe_series.py)在单独的后台 Blender 中建立一个测量球和四块中性表面。为隔离合成与镜头后的处理，临时关闭合成、序列编辑、运动模糊、自动采样停止和降噪。程序接管本次进程的渲染设置，不回存工程。准备固定的种子和足够的采样数。

| 画面 | 灯 | 随机序列 | 对照用途 |
|---|---|---|---|
| base.exr | 开 | s | 完整照明 |
| omit.exr | 关 | s | 同序列下拿掉指定灯 |
| repeat.exr | 开 | s + 1 | 检查原状态重现程度 |

三幅均为 32 位浮点线性 EXR。两次开启状态用不同的种子，有助于暴露不稳定的高光与体积路径。转动相机、移动道具、改变色域或调整曝光会破坏这组对照。

## 在自己的镜头中运行

下面采用水平方向朝 +Y 的示例机位。`--foot` 是以米表示的世界脚点，`--height` 是球心离该脚点的垂直高度，`--radius` 是球的实际半径。按场地改动。球的位置可以对应胸针、脸部或头饰高度。脚点和中性片必须落在画幅内。将图表各片的投影短边留足 14 个像素以上。若探针为适应距离而放得很大，需检查它是否跨过明暗边界。

~~~powershell
$blender = (Get-Command blender).Source
$scene = (Resolve-Path '..\project\set.blend').Path
$shot = '..\project\key-01'
python -B -X utf8 scripts/gpu_render.py render $shot --blender $blender --scene $scene --task light -- --lamp 'Window Key' --foot 0 0 0 --height 1.5 --radius 0.16 --width 1280 --samples 96 --seed 471
if ($LASTEXITCODE -ne 0) { throw '请检查采集记录' }
$rec = Get-Content -LiteralPath (Join-Path $shot 'gpu.json') -Raw -Encoding utf8 -ErrorAction Stop | ConvertFrom-Json
if ($rec.status -ne 'ok') { throw '本次采集未完成' }
$series = Split-Path -LiteralPath (Join-Path $shot $rec.selected.output)
python -B scripts/light_delta.py "$series" ../project/key-01-result.json
~~~

每组使用全新的采集目录。检查 `CYCLES_OK`、[设备报告](17-gpu.md)和最后生成的 `series.json`。三次拍摄必须使用同一台设备和同一个后端。`station.json` 记录相机、脚点、球上取样点和各片投影。读数命令在装有图像依赖的独立 Python 环境中执行。它会检查相机和帧号记录、遮灯顺序、种子、画幅及各文件的 SHA-256，再从 EXR 取样。报告另存，不会覆盖已有报告。不要把一次实验的一张图手工放进另一组去凑齐文件。

## 把读数变成布光决定

[读数程序](../scripts/light_delta.py)要求线性 Rec.709 原色。先在原始线性 RGB 上分别取局部中位数，再以 0.2126、0.7152、0.0722 加权。自定义工作色域须先校准，显示用 PNG 不参加计算。设同一小块前后两次开启时的亮度为 A、C，关闭时为 B，三个数都须为有限正数。

- `change_ev` 为 log₂((A+C)/(2B))。正值表示开灯条件更亮。用线性读数平均后再换算成档数。
- `removed_fraction` 为 1−2B/(A+C)。例如 0.6 说明这处在关闭该灯后比开启时的均值低了六成。它包含镜面、透射和间接反弹，不可当作绝对照度。
- `repeat_spread_ev` 为 |log₂(A/C)|。`change_interval_ev` 记录两次相对 B 的小值和大值。两次观测无法建立统计置信区间。
- `samples` 里 face、left、right、sky、floor、upper_right 代表球正面、左右、上下和右上方的观察点。上下点有倾斜法线，读数同时受环境和互反射影响。`cards` 单列每块表面，便于检查阴影是否跨过图表。

| 状态 | 取值条件 | 下一项检查 |
|---|---|---|
| repeat_unstable | 开启状态的差异超过复拍限值 | 先查动画、随机散布、运动和噪声，必要时提高采样 |
| brighter_with_light | 两次开灯相对关灯都高于正余量 | 查看哪一侧最受影响，并在完整图上确认光源动机 |
| darker_with_light | 两次差值都低于负余量 | 先查可见性驱动、合成、取样污染与曝光控制 |
| inconclusive | 其余情况 | 现有读数不足以分辨。查遮挡、灯距和亮度，别用结果证明此灯无效 |

优先判定复拍稳定性。默认 `--margin-ev 0.05` 和 `--repeat-limit-ev 0.12` 是可调检查值，要求 0 < 余量 ≤ 复拍限值 ≤ 4。一次拍摄只覆盖一个灯、一个位置和一个高度。同机位在肩部与发顶各做一组，能把檐口挡光与整个人物区偏暗分开。多个灯分别执行，不能把每个百分数直接相加。

## 验证读数器

运行 `python -B tests/light_response.py`，用可手算的倍数和反例测试判断逻辑。追加 `--series "$series"` 会对已有的一组实测读数进行检查，并在临时目录构造错误记录，验证目录缺项、顺序错误、损坏的 EXR 和过期测点均被拒绝。该测试不改变实验目录。

仍可使用[单帧工具](08-tools.md#单帧光学测量)读取已有参考片。要判定两个渲染器之间的曝光响应，按[线性校准](13-linear.md)另做检查。
