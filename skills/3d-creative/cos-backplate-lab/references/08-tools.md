# 工具手册

[装配、硬表面、节点排布与软装](22-assembly.md)　先在副本登记要测量的结构。程序读取当帧的实际几何，检查失败先返修。

开工先读[独立盲审与签发](blind-review.md)。每个阶段先匿名送审、验签入表，再运行下列出片与验证命令。

[印刷出图与检查](21-print.md)　用 [print_density.py](../scripts/print_density.py) 的 `check` 回读正式 PNG、PSD 的横纵 300 PPI 与打印尺寸。用 `export` 将外部显影图另存为 300 PPI 交付文件。

本目录里的工具可以按零件使用。开始前确认三个位置。包根目录存脚本，另一个目录存用户工程和结果，临时目录存可重建数据。示例的 `../job` 表示工程工作目录。运行前替换示例中的素材位置、对象名称、场景、坐标、帧号与输出名。已有文件保留，新一轮用新的子目录。数值默认用米、毫米或像素，按各参数的单位填写。

## 先选运行环境

| 运行位置 | 适用工具 | 环境检查 |
|---|---|---|
| 独立 Python，建议 3.12 | 规划、表格、文件核对和测量 | 先运行 tests 下的标准库自检。使用图像工具前另装[图像依赖](../requirements.txt) |
| Blender 后台 | 读取 .blend、地面、灯光探针、通道 | 以 Blender 5.3 为本版测试环境。使用新的进程，先打开副本，再执行脚本 |
| UE5 编辑器的 Python 环境 | 读取关卡摄影机、命中测试和队列出片 | 确认编辑器版本、项目插件与机器支持的渲染方式。运行前保存正在编辑的工程 |

示例使用 PowerShell，起点是 Skill 根目录。若 python、blender、UnrealEditor-Cmd 不在 PATH 中，用本机的实际可执行文件路径。避免 Python 的 `-O` 模式，部分合并与通道检查需要断言。每个程序后查看退出码、报告与文件内容。工具会读取指定路径，请先审核来自外部的配方。不要把私有路径、底片、相机记录或登录信息加入公共代码目录。

~~~powershell
python -B tests/smoke.py
python -B tests/light_response.py
python -B tests/devices.py
~~~

需要图像测量时，在项目专用的 Python 3.12 环境运行下列命令。不要在编辑器自带的 Python 内运行这些安装命令。

~~~powershell
python -m pip install -r requirements.txt
python -m pip check
~~~

需要 Blender 时先确定项目路径。例子用项目外的包路径，项目副本和输出放在项目目录中。

~~~powershell
$job = (Resolve-Path -LiteralPath '..\job').Path
$bl = (Get-Command blender -ErrorAction Stop).Source
$scene = (Resolve-Path -LiteralPath "$job\set.blend").Path
$run = Join-Path $job 'measure-01'
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
~~~

## 本机显卡与正式拍摄

默认从独立 Python 调用 [gpu_render.py](../scripts/gpu_render.py)。它会在隔离的 Blender 后台中运行 [cycles_worker.py](../scripts/cycles_worker.py)。只读分析和几何测量可照常直接运行。所有实际拍摄都走[光追与回退流程](17-gpu.md)。`--blender` 在 Python 命令上指定 Blender 可执行文件，`--cache` 指向技能包外的专用缓存。多卡时可用 `--device` 指定本次枚举的槽位。普通用户沿用默认 `auto` 即可。

以下示例共用前面的变量和取回成图路径的函数。在同一 PowerShell 窗口中定义一次即可。保留每次运行的 `gpu.json` 和 `selected.output` 指向的原文件。

~~~powershell
function Get-CosRenderFile([string]$Folder) {
    $rec = Get-Content -LiteralPath (Join-Path $Folder 'gpu.json') -Raw -Encoding utf8 -ErrorAction Stop | ConvertFrom-Json
    if ($rec.status -ne 'ok' -or -not $rec.selected.ok) { throw '请检查本次设备报告' }
    $file = Join-Path $Folder $rec.selected.output
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw '找不到本次成图' }
    return $file
}
python -B -X utf8 scripts/gpu_render.py render "$run\regions" --blender $bl --scene $scene --task tiles --frame 1
if ($LASTEXITCODE -ne 0) { throw '请检查局部实渲日志' }
~~~

按[验收步骤](19-regions.md)逐项完成分区和物件检查。填写真实 `review.json` 后再运行下一段。

~~~powershell
python -B -X utf8 scripts/detail_gate.py check "$run\regions" --scene $scene --frame 1
if ($LASTEXITCODE -ne 0) { throw '分区尚未通过，先修复后复核' }
python -B -X utf8 scripts/gpu_render.py render "$run\beauty" --blender $bl --scene $scene --mode auto --frame 1 --format png --detail "$run\regions"
if ($LASTEXITCODE -ne 0) { throw '请检查成片日志' }
$beauty = Get-CosRenderFile "$run\beauty"
~~~

把示例中的 `--frame 1` 改为正式帧。需要线性母版时另起新目录，按通道选 `--format exr` 或 `--format multilayer`。不把校准球试片当成交付图。下文 `--task` 的原工具参数均接在 `--` 后。

## 先规划后测量

~~~powershell
python -B scripts/shot_plan.py templates/one-photo.json
python -B scripts/shot_plan.py templates/brief.json
python -B scripts/asset_index.py --db "$run\library.sqlite" --roots "..\library" "..\incoming" --settle 120
python -B scripts/asset_index.py --db "$run\library.sqlite" --find "paper wood" --limit 16
~~~

- [shot_plan.py](../scripts/shot_plan.py) 的输入用[单图线段](../templates/one-photo.json)或[焦距候选](../templates/brief.json)。添加 `--out` 保存 JSON。先按[透视约束](01-camera.md)核对哪条边是真正平行的。只用一对近乎平行的图像直线会使读数失稳。
- [asset_index.py](../scripts/asset_index.py) 每次建表显式给出 --roots。查询时只传数据库路径、--find 和可选的 --limit。遇到来源不可用要保留旧数据库并核对挂载。ZIP 仅检查目录。素材验收见[项目资产](02-assets.md)。
- [audit_scene.py](../scripts/audit_scene.py) 输出场景构成、引用、灯光和材质结构。[shot_read.py](../scripts/shot_read.py) 读取当前透视镜头、光轴焦面与物件在画幅中的包围范围。包围盒可能落在其他网格后面，节点被统计也不能证明进入最终着色。两者均接收一个尚未使用的 JSON 输出路径。

~~~powershell
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\audit_scene.py -- "$run\inventory.json"
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\shot_read.py -- "$run\view.json"
~~~

## 相机和地表

[Blender 摄影机](../scripts/camera_blender.py)和[表面探测](../scripts/recast_mesh.py)都接受“输入 JSON、输出 JSON”。把[标记模板](../templates/paired-blender.json)和[实体点模板](../templates/surface-src.json)填好后放进项目。前者的帧数组与对象名决定读取顺序，也可用 landmarks_m 直接指定换轴后的米制空间点，每帧至少三个。后者需要当前画幅上 2 至 2048 个像素位置和指定的实体名。先核对[统一轴向](11-field-validation.md)。

~~~powershell
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\camera_blender.py -- "$job\paired-blender.json" "$run\camera-a.json"
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\recast_mesh.py -- "$job\surface-src.json" "$run\hits-a.json"
~~~

[一排站位](../scripts/pose_grid.py)使用 `--anchor` 指定脚底定位物，或 `--at X Y Z` 指定世界米坐标，二选一。--surface 指向单个地面网格，--radius-cm 为横向半宽，--height-cm 指身高区间。--step-cm 和 --reach-m 控制间距与垂直搜索范围。对相机的左右方向取样，每一位置都应查 ground、heights_cm 和缺失项。

[遮光网格](../scripts/cast_check.py)的 --at 同样用世界米。--span-cm 给宽和深，--grid 给两个方向的点数。--floor 指承托网格，--collection 可以重复给出阻挡集合。只有一盏有效太阳时可省略 --sun。用 --frames 指定一个或多个整数帧。先看漏采和有效物体，再看某个构件的命中数。多个物件可挡住同一条射线。过近的自遮挡查 --epsilon-mm，搜索范围查 --reach-m 与 --range-m。

~~~powershell
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\pose_grid.py -- "$run\foot-line.json" --surface Stone --at 0 0 0 --radius-cm 26 --height-cm 152 179 --step-cm 2
& $bl -b --factory-startup --disable-autoexec $scene --python-exit-code 7 -P .\scripts\cast_check.py -- "$run\cast.json" --floor Stone --at 0 0 0 --span-cm 70 25 --grid 20 10 --collection Screen --sun Sun --frames 1
~~~

[整片站位](../scripts/footprint_check.py) 用输出中的单帧相机对象、全幅 EXR、地面灰度 PNG 与新 CSV 路径。相机数组要先选一帧。例如取第一条记录，执行前保证输出路径可用。

~~~powershell
python -B -c "import json,sys; a=json.load(open(sys.argv[1],encoding='utf-8-sig')); json.dump(a[0]['camera'], open(sys.argv[2],'x',encoding='utf8'))" "$run\camera-a.json" "$run\camera-static.json"
python -B scripts/footprint_check.py "$run\camera-static.json" "$job\axis.exr" "$job\ground.png" "$run\points.csv" --channel ViewLayer.Depth.Z --step 8 --radius 0.215 --rise 0.026 --height 1.70 --threshold 0.86 --require-head
~~~

这里要求单一的轴向深度通道，单位为米。--top 是从哪一行开始扫描，--far 为最远轴向距离。取样间隔用像素，半径、高差和高度用米，覆盖阈值用 0 到 1 的比例。检查同名 JSON 和 CSV。[筛选方法与局限](12-ground-check.md)说明怎样回到真实网格复查。

## 棚灯定位

[灯位换算](../scripts/lamp_marks.py)用同一次 Blender 场景读回的整份 camera-a.json 和 cast.json。两者要有相同的摄影机、帧与单位。相机文件应为 camera_blender.py 的输出数组，遮光文件应为 cast_check.py 的原始对象。不要手工换轴。--frame 选择唯一一帧，--height-m 指脚点上方的目标高度，--reach-m 是灯心到目标的直线长度。这里的距离与遮光工具沿地面法线的搜索范围用途不同。可选的 --disk-deg 是发光圆盘的完整角直径，单位是度。

~~~powershell
python -B scripts/lamp_marks.py "$run\camera-a.json" "$run\cast.json" "$run\light-marks.json" --frame 1 --height-m 1.45 --reach-m 3.6 --disk-deg 2.0
python -B tests/studio.py
~~~

[坐标和影长示例](10-photography.md#在棚内标出虚拟日光的方向)解释 lamp_center_m 与 shadow_gap_mm。水平面是脚点高度的理想平面。检查 max_error_px 和站位有无遮挡。任一参照点投影误差超过 0.5 像素，或镜头正对脚点垂直俯拍而无法定出地面基线，工具会停止。两点一致仍需自行确认版本、帧内容与站位。检查相机是否使用了非方形像素、二次裁切或不同世界原点。选择新的输出文件名，已有文件保持原样。

## 单帧光学测量

[光斑估算](../scripts/focus_scale.py)需要有效画幅、镜头参数和正的轴向物距。在对焦面测试几何直径是否接近零。不同焦段重新取实际对焦距离，避免把显示缩放后的模糊直接换算成焦距。

~~~powershell
python -B scripts/focus_scale.py "$run\focus.json" --width-px 3840 --gate-mm 36 --focal-mm 50 --f-number 8 --focus-m 5 --depths-m 2 4 5 7 30
~~~

[单帧测光架](../scripts/photo_rig.py) 只在后台临时建立物件。需要完整的 Cycles 透视画面。--foot 是脚点，--height 是球心高度，--radius 是半径，均用米。--target 选 diffuse 或 metal 分次拍，pair 适于观察并排的相互遮挡。记录帧号、画幅和采样。报告会写到每张图旁的同名 JSON。

~~~powershell
python -B -X utf8 scripts/gpu_render.py render "$run\diffuse" --blender $bl --scene $scene --task ball -- --foot 0 0 0 --target diffuse --height 1.5 --radius 0.16 --width 1280 --samples 96 --frame 1
if ($LASTEXITCODE -ne 0) { throw '请核对设备和 diffuse 任务' }
python -B -X utf8 scripts/gpu_render.py render "$run\mirror" --blender $bl --scene $scene --task ball -- --foot 0 0 0 --target metal --height 1.5 --radius 0.16 --width 1280 --samples 96 --frame 1
if ($LASTEXITCODE -ne 0) { throw '请核对设备和 mirror 任务' }
~~~

单帧入口只出 PNG 和位置 JSON。要直接取得可测量的线性 EXR，用下列[受控采集](../scripts/probe_series.py)。默认三次曝光会占用额外时间，按[测光设计](09-light-response.md)核对灯对象和背景条件。设定 --width 时高度随原画幅缩放。

~~~powershell
python -B -X utf8 scripts/gpu_render.py render "$run\key" --blender $bl --scene $scene --task light -- --lamp "Window Key" --foot 0 0 0 --height 1.5 --radius 0.16 --width 1280 --samples 96 --frame 1 --seed 471
if ($LASTEXITCODE -ne 0) { throw '请核对设备和 key 任务' }
$series = Split-Path -LiteralPath (Get-CosRenderFile "$run\key")
python -B scripts/light_delta.py "$series" "$run\effect.json" --margin-ev 0.05 --repeat-limit-ev 0.12
python -B tests/light_response.py --series "$series"
~~~

[读数器](../scripts/light_delta.py)对比三张曝光。若只看单张，或需要与其他引擎的同位试片比较，用 [meter_report.py](../scripts/meter_report.py) 读取 station.json 与同一套图表的线性 RGB。附加 `--part` 选择多部件 EXR，`--display` 可传匹配的显示图。图表位置必须吻合，卡片需沿反射率递增。彩色灯、光线变化或遮挡不应混入同照明的曝光测量。

~~~powershell
python -B scripts/meter_report.py "$series\station.json" "$series\base.exr" --out "$run\response-a.json"
python -B scripts/meter_report.py "$series\station.json" "$series\repeat.exr" --out "$run\response-b.json"
python -B scripts/lens_meter.py "$run\response-a.json" "$run\response-b.json" --reference-ev 0 --width 1280 --gate-mm 36 --f-number 8 --tolerance-ev 0.12 --out "$run\match.json"
~~~

这条 [中灰核算](../scripts/lens_meter.py) 示例检查复拍一致性。跨引擎核算时 B 换成对应摄影机的独立记录。--reference-ev 是参考输入进入共同显影前仍需施加的总档数。两份记录都应含 18% 中性卡，且位置和反射率可比。返回 2 时查看每块的残差和环境。详见[线性校准](13-linear.md)。

## 底片和选区

[表面权重](../scripts/render_coverage.py)只支持其能明确处理的网格与材质。输入应为没有链接库和不支持实例的自包含副本，Cycles 100% 全幅、关闭运动模糊，启用对象与材质 Cryptomatte。--volume-object 可重复给出纯体积网格，场景没有时去掉。--bounces 影响透明层穿透。设备参数传给自动入口。手动指定后端时把 --backend 放在双短线之前。只用 CPU 可传 --mode cpu。请使用单独进程并避免写回主工程。

~~~powershell
python -B -X utf8 scripts/gpu_render.py render "$run\solid" --blender $bl --scene $scene --task coverage -- --samples 256 --bounces 32 --volume-object ValleyFog --frame 1
if ($LASTEXITCODE -ne 0) { throw '请核对设备和 solid 任务' }
$solid = Get-CosRenderFile "$run\solid"
python -B scripts/pass_masks.py "$solid" --list "$run\ids.json" --check "$run\weights.json"
~~~

查看 [pass_masks.py](../scripts/pass_masks.py) 生成的 groups 及各自 ids。按真实名称在项目中建立 `pick.json`。键是输出文件名主体，group 是实测组名，pattern 是用于匹配对象或材质名的正则。保留大小写和必要的转义。

~~~json
{
  "beam": {"group": "ViewLayer.CryptoObject", "pattern": "^Beam$"}
}
~~~

~~~powershell
python -B scripts/pass_masks.py "$solid" --recipe "$job\pick.json" --dest "$run\masks"
python -B scripts/join_masks.py "$job\beauty.exr" "$solid" "$run\working.exr" "$run\merge.json"
~~~

先检查导出的 16 位 PNG 有效面积和边缘，再决定是否需要合并。[通道合并](../scripts/join_masks.py) 检查 Frame、Camera、窗口、部件、通道、ID 与权重等信息。镜头参数和可见几何要另行确认。主底片要包含 `Composite.Combined`。仅有 `ViewLayer.Combined` 时会被拒绝。若项目只需直通颜色，可以在正式输出副本中把渲染层的 Image 接到合成器的图像输出，启用渲染合成，用一个小图确认部件后再出正式主底片。若有既定合成树，保留原图像链。不要改名伪造部件。

两份 EXR 需要 32 位浮点通道及兼容的层结构和清单，主底片采用 ZIP。当前工具排除 CryptoAsset，对合格的几何权重还检查非零面积，画面中只有极小独立对象时可能拒绝合并。此时保留原底片，单独交付可用选区及检查结果。合并后读回新文件，确认颜色、法线和深度等通道未被替换。

## 轮廓与小范围复核

每条命令都可以独立执行。用 [mask_marks.py](../scripts/mask_marks.py) 测构图时，先复制[选区配方](../templates/mask-marks.json)，替换全部像素位置、用途、区域与文件名。蒙版相对配方定位。观察极值、质心和阈值变化的差异，详见[轮廓取点](14-shot-details.md)。

~~~powershell
python -B scripts/mask_marks.py "$job\marks.json" "$run\landmarks.json"
python -B scripts/local_match.py "$job\crop-a.png" "$job\crop-b.png" --out "$run\features.json"
python -B scripts/repeat_read.py "$job\first.png" "$job\second.png" --box 48 48 256 192 --out "$run\variation.json"
~~~

[特征配对](../scripts/local_match.py) 读取等大彩色裁片，支持 8/16 位。单片面积上限三千万像素。工具进行双向局部特征匹配，检查 reliable、有效对数和离散程度。重复花纹和低对比表面可能误配。保留匹配点并回看原图。它不会事先扭正图像。

[同框差值](../scripts/repeat_read.py) 需要两张同尺寸、同位深的三通道图，--box 顺序为左、上、右、下，右下不计入。省略时读取整幅。比较的每个像素先取三通道绝对差的均值，再以 0 到 255 标度表示。图像的曝光、采样与变形是否一致需要结合记录判断。

[平移核查](../scripts/rail_depth.py) 用两张同尺寸的平行机位图，以及处于二者中点的深度 EXR。两边沿相机右轴对称移动，保持片门与朝向，关闭会令视角变化的后期。下面 0.24 米表示从左到右的总距离。正深度 z 处的理想水平差约为像素焦距乘基线再除以 z。

~~~powershell
python -B scripts/rail_depth.py "$job\left.png" "$job\right.png" "$job\center.exr" --channel ViewLayer.Depth.Z --distance axial --focal-mm 35 --gate-mm 36 --baseline-m 0.24 --depth-scale 1 --min-z 0.4 --max-z 500 --radius 6 --tracks "$run\pairs.csv" --out "$run\parallax.json"
~~~

--distance 依实测选择 axial 或 range。后者为相机沿射线到物体的距离。--depth-scale 将源数值换算为米。中心深度为 32 位浮点全幅，允许分辨率变化，视角与宽高比需一致。相机居中，无额外镜头偏移。比较 stable 与 all_with_depth，在特征少、上下视差大、跨越深度突变或预期水平位移不到一个像素的区域保留不确定性。稳定匹配少于 12 对时返回 2。

## 颜色、量程与 PSD

[辐射量阶梯](../scripts/radiance_check.py) 用已知发光输入检验输出链路。选用整幅单部件线性 EXR。多组 RGB 时用 --layer 传通道前缀。先按[量程章节](13-linear.md)准备色块位置与真实输入。--bias-ev 是本次记录时实际施加的有符号偏移。

~~~powershell
python -B scripts/radiance_check.py "$job\chart.json" "$job\chart.exr" "$run\linearity.json" --bias-ev 0 --radius 12 --relative 0.015 --dark-floor 0.03 --dark-absolute 0.00025
python -B scripts/display_verify.py "$job\beauty.exr" "$job\plain.png" "$run\display.json" --config "$job\ocio\config.ocio" --source Composite.Combined --view AgX --display sRGB --exposure 0 --tolerance16 2
~~~

[显示变换核验](../scripts/display_verify.py) 的 --source 是实际 EXR 部件名。使用和原显影一致的 OCIO 目录，包含需要的所有查找表。--view、--display、可选的 --look 使用配置里的准确名称。--exposure 按此阶段尚需施加的档数填写。--tolerance16 以 16 位通道整数值为单位。输入应为全幅、无透明或已正确合成的 32 位 RGB 和匹配的 16 位 RGB PNG。若因不匹配返回 2，先查输入通道和显影顺序。

[组装 PSD](../scripts/plate_psd.py) 前，复制[图层模板](../templates/layers.json)。路径相对于配方，按图层从底到顶排列。底层必须可见、全画幅、16 位 RGB PNG。其余图像使用同一画幅的 16 位 RGB 或直通 RGBA。空占位用 null，层名唯一。visible 控制可见性。black_mask 为 true 时，指定底层之上的全幅 RGB 并初始化全黑用户蒙版。reference_layer 若给出，须指向隐藏的整幅 RGB 参照图。

~~~powershell
python -B scripts/plate_psd.py "$job\layers.json" "$run\background.psd"
~~~

Windows 有系统 sRGB 配置时可直接用。其他环境或指定配置时附加 `--icc <实际的sRGB配置文件>`。PSD 单边不可超过 30000 像素。给通道和合并预览留足内存。回读报告记录剪裁范围、用户蒙版和解码结果。实际应用中仍要开关透明层、检查隐藏状态、ICC 和颜色。配方中的普通叠加采用显示图像素，不能代替真实场景线性合成。

## UE 独立进程

准备好项目副本，确认 Python 编辑器脚本、Movie Render Queue 与所用功能需要的插件已启用。几何探测还需要 Geometry Script。地图、相机和序列先从磁盘打开核实。分开运行本节的三个入口，每次先确认前一个进程结束。不要在有未保存工作或队列正在执行的编辑器里运行。使用当前环境实际的 UnrealEditor-Cmd，使用绝对文件名和新的输出名。

以下变量建立在开头的 PowerShell 准备步骤上。路径包含空格时核对编辑器最终解析到的值。在日志中核对真实地图、相机与任务。命令行上的地图包名不要加扩展名。按当前工程修改给出的示例。

~~~powershell
$ed = (Get-Command UnrealEditor-Cmd -ErrorAction Stop).Source
$project = (Resolve-Path -LiteralPath "$job\Unreal\Set.uproject").Path
$map = '/Game/Set/LV_Day'
$worker = (Resolve-Path -LiteralPath '.\scripts\camera_ue.py').Path
$spec = (Resolve-Path -LiteralPath "$job\paired-ue.json").Path
& $ed $project $map -unattended -NoP4 -NoSound -NoSplash -NoLiveCoding -NullRHI "-ExecutePythonScript=$worker" "-PairSpec=$spec" "-PairOutput=$run\camera-b.json"
~~~

[camera_ue.py](../scripts/camera_ue.py) 要求[输入配方](../templates/paired-ue.json)的关卡路径和唯一的 CineCameraActor 标签与实际装入的地图一致。只有执行到 PAIR CAMERA OK 且输出可解码时，才算完成此项。读取的是静态摄影机，仍要检查序列帧。

[recast_mesh.py](../scripts/recast_mesh.py) 使用上节输出的 hits-a.json 和[目标几何配方](../templates/surface-target.json)。目标模板演示了另一张地图的写法，须先替换为本次的地图、标签及误差限制。确认网格读取通路能访问实际渲染数据。源端与目标端的检查逻辑见[双引擎几何](11-field-validation.md)。

~~~powershell
$worker = (Resolve-Path -LiteralPath '.\scripts\recast_mesh.py').Path
$spec = (Resolve-Path -LiteralPath "$job\surface-target.json").Path
& $ed $project $map -unattended -NoP4 -NoSound -NoSplash -NoLiveCoding -NullRHI "-ExecutePythonScript=$worker" "-MeshJob=$spec" "-MeshSource=$run\hits-a.json" "-MeshOutput=$run\hits-b.json"
~~~

[渲染任务](../scripts/render_mrq_job.py) 操作已保存的经典队列。按[任务模板](../templates/paired-job.json)填写 queue、job、level、sequence、render、take、size 和 min_samples。资源引用使用 /Game/ 下的已有包名，job 为队列里唯一的任务名，render 默认用 Auto。job 选已保存的标准单通道任务。自动模式在本次副本里切换 Path Tracer 或 Deferred。若有同一队列中的专用 Deferred 备用任务，可填入 deferred_job，否则留空。任务要符合本次地图、序列、尺寸和采样要求。手动指定 PathTracer 或 Deferred 时 job 须指向相应任务。take 用字母或数字开头，后续允许字母、数字和下划线，合计至多 47 个字符。必须保存 EXR 输出、明确的抗锯齿设置以及符合下限的空间与时间采样。不同渲染方式按真实能力选择并注明。

~~~powershell
$worker = (Resolve-Path -LiteralPath '.\scripts\render_mrq_job.py').Path
$spec = (Resolve-Path -LiteralPath "$job\paired-job.json").Path
& $ed $project $map -unattended -NoP4 -NoSound -NoSplash -NoLiveCoding -RenderOffscreen "-ExecutePythonScript=$worker" "-PairJob=$spec" "-abslog=$run\ue.log"
~~~

此任务要求实例中的队列为空闲。正式出片需图形设备。为本次运行指定唯一的绝对 -abslog 路径。检查 PAIR DEVICE、PAIR START、PAIR PASS、PAIR SAMPLES、PAIR OUTPUT、Finished processing Camera Cut 和 PAIR QUEUE END True。核对退出码、ue_device.json 和落盘 EXR。判定异常时从错误日志、着色器编译和相机绑定开始，保留之前的好版本。只检查到目录存在不足以证明出片。

## 从已完成的图到验收

对每个交付画面复制[审片表](../templates/review.json)和[资产表](../templates/assets.csv)。项目中用真实路径填好[联合核验配方](../templates/paired-check.json)。模板内的坐标和日志行只是示例。相机数据使用实际回读对应的 camera，三维点使用 landmarks_m。不同引擎的评分表按 Blender、UE 的顺序给出。

~~~powershell
python -B scripts/review.py "$job\blender\review.json" --sheet-only
python -B scripts/review.py "$job\unreal\review.json" --sheet-only
python -B scripts/verify_dual.py "$job\paired-check.json" --out "$run\pair-report.json" --reviews "$job\blender\review.json" "$job\unreal\review.json"
~~~

[review.py](../scripts/review.py) 对不合格记录返回 2。检查 issues 并重新审片。[verify_dual.py](../scripts/verify_dual.py) 读取八类文件、UE 日志标记与投影误差，附加 --reviews 后还检查两份审片结果与对应渲染文件的 SHA-256。如果只需诊断两个工程是否就绪，可以单独运行联合核验而不传 --reviews，结论只涉及实际检查的内容。文件与角色配对请人工复核，尤其注意左右机位、空景和含前景两个版本。

## 每个项目的最终验收

上面的单表核算用于准备图证。每次项目交付都须按[审片页规范](16-delivery.md)运行 [review_page.py](../scripts/review_page.py) 的 `init`、[zoom](20-final-zoom.md)、`build` 与 `check`。用[清单模板](../templates/delivery.json)记录本次项目，最后实际打开网页，先给出审片链接。明确只用 Blender 时也要出页。常规 `review.py` 自动寻找或补建清单，`--delivery` 可指定已填写的清单，`--sheet-only` 仅用于不改文件的单表预检。

`init` 接收目录和 `--name`、`--edition`、`--shot`。`build` 与 `check` 接收清单，默认使用清单所在目录。如需手动指定交付根和输出页，可同时使用 `--root`、`--out`。
