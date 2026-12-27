# 按本机设备选择光追路径

**默认开启硬件光追。** 不传模式就使用 `auto`。每台电脑以本次实测为准。某张卡不支持硬件光追或未通过试渲时，先检查其余可用显卡。没有合格的光追设备就关闭该加速，依次尝试普通 GPU 和 CPU。无需填写显卡型号。没有 Blender 的电脑仍可使用离线计算和已有交付物，不能据此报告完成三维渲染。

## 如何选择

[自动入口](../scripts/gpu_render.py) 用独立 Python 3.11+ 调用本机 Blender。它从正在运行的 Cycles 枚举后端和设备。每次候选只启用一张卡，在独立后台进程中用带反射、折射和软阴影的校准场景试渲，再对真实工程重新检查。探针使用单独的空场景。直接执行 `render` 已含试渲，无需每次额外跑 `probe`。

| `--mode` | 行为 | 不可用时 |
|---|---|---|
| `auto`，默认 | 先尝试支持光追加速的 GPU，再试普通 GPU，最后使用 CPU | 保留各次尝试结果，报告实际选中的路径 |
| `rt` | 仅接受本次渲染日志明确记录硬件光追开启的任务 | 失败并给出原因，不改用别的渲染方式 |
| `gpu` | 使用普通 GPU 路径，按后端关闭硬件光追加速 | 不使用 CPU，不接受报告硬件光追开启的结果 |
| `cpu` | 跳过 GPU 枚举，使用 CPU 路径追踪 | 失败时检查场景和 CPU 日志 |

Cycles 路径追踪在普通 GPU 或 CPU 上也可以计算折射、倒影、软阴影和间接光。硬件加速主要改变计算路径和耗时。最终写实感仍取决于几何、灯光、材质、反弹次数、采样和显影。拍摄前检查玻璃厚度、透射反弹、粗糙度、软光面积和体积步长。不同设备的浮点运算与降噪可能产生细微差异，须用相同机位和渲染设置比较。

| 后端 | 自动尝试的加速方式 | 普通 GPU 候选 |
|---|---|---|
| NVIDIA | OptiX | CUDA |
| AMD | 带 HIP RT 的 HIP | HIP |
| Intel | 支持 GPU 光追的 oneAPI | 关闭相关加速的 oneAPI |
| Apple | 支持 MetalRT 的 Metal | Metal |

表格列出尝试策略。可用后端取决于操作系统、驱动、Blender 构建与实际设备。检测不到能力时不能用型号猜测。多卡时优先考虑硬件光追、驱动兼容性、设备优化标记及可读的空闲显存。相同卡可能出现在多个后端下，不能把它们的显存相加。此排序不保证所有场景中速度最快。

## 用自己的工程出图

以下命令从技能目录运行，输出目录必须是全新的。用 `--blender` 指定实际可执行文件，或在当前终端设置 `BLENDER_BIN`。Blender 已在 PATH 中时可省略。macOS 手动指定时应指向应用包里的可执行文件。

~~~sh
python -B -X utf8 scripts/gpu_render.py probe ../check-gpu
python -B -X utf8 scripts/gpu_render.py render ../shot/regions --scene ../shot/scene.blend --frame 1 --task tiles
~~~

先[完成 16 格与逐件评分](19-regions.md)。只有 `check` 通过才可执行后续全图命令。

~~~sh
python -B -X utf8 scripts/detail_gate.py check ../shot/regions --scene ../shot/scene.blend --frame 1
python -B -X utf8 scripts/gpu_render.py render ../shot/preview --scene ../shot/scene.blend --frame 1 --detail ../shot/regions --samples 16 --percent 25
python -B -X utf8 scripts/gpu_render.py render ../shot/beauty --scene ../shot/scene.blend --frame 1 --detail ../shot/regions --format png
python -B -X utf8 scripts/gpu_render.py render ../shot/master --scene ../shot/scene.blend --frame 1 --detail ../shot/regions --format multilayer
~~~

- `--task still` 若未指定 `--detail` 会先采集分区。在后台副本上使用 Cycles，按原有相机和光照拍摄，不保存 .blend 或偏好。原工程若为其他引擎，先核对材质、世界和合成器在 Cycles 中的表现。只接收全幅单视图。关闭工程里的视频序列输出。为避免向旧路径写文件，工作进程会在内存中静音合成器的文件输出节点。交付附加图层需要按[分层流程](05-render.md)另出。
- `--frame`、`--samples`、`--percent` 分别指定帧、采样上限和 1–100 的分辨率百分比。正式出片不传后两项时沿用工程值。正式工程须核实 100% 输出、正确的曝光、色彩变换和所需通道。`--format` 可选 `png`（16 位）、`exr` 或 `multilayer`（32 位浮点）。按验收顺序做区域和小样本测试，试片不能证明高分辨率必然装得下。
- `--backend` 可限制为 `OPTIX`、`CUDA`、`HIP`、`ONEAPI` 或 `METAL`。`--device` 接受完整设备名称或本次枚举的槽位，例如 `OPTIX:0`。手动指定后端或设备后不再跨到 CPU。同名多卡用槽位，换机或驱动改变后重查。不要把某台机器的编号写成公开默认值。
- `--min-free-mib` 为可选空闲显存下限，默认 0。仅在系统能通过 `nvidia-smi` 与设备总线标识匹配时读取显存。正数会排除显存未知的卡，包括无法量化的共享内存设备。不要给所有使用者预设统一门槛。显存读数会随其他任务变化。
- `--probe-timeout` 限制每个检测进程的秒数，默认 180。首次编译内核较慢时可调大。`--render-timeout` 是单次正式任务超时，默认 0 不设限。正式超时、缺相机、无效输入和输出损坏应先排查，不会靠重复换卡获得合格结论。
- `--cache` 或当前进程的 `COS_BLENDER_CACHE` 可指定专用缓存根目录，需位于技能包之外。遵守项目的磁盘要求，不动全局设置。显存不足时保留失败记录，自动模式跳过已报告内存不足的同一设备，尝试其他候选。不能擅自降低分辨率、样本或材质等级冒充定稿。

## 测光与选区

`--task` 支持 `ball`、`light`、`coverage`。双短线之前是设备选项，之后是原工具的参数，省略原工具的位置输出参数。下面的灯名、脚点与尺寸要换成本项目的值。测光架、三张曝光和表面选区均要求原工程已经使用 Cycles。

~~~sh
python -B -X utf8 scripts/gpu_render.py render ../shot/ball --scene ../shot/scene.blend --task ball -- --foot 0 0 0 --target metal --height 1.5 --radius 0.18
python -B -X utf8 scripts/gpu_render.py render ../shot/key --scene ../shot/scene.blend --task light -- --lamp "Window Key" --foot 0 0 0 --height 1.5 --radius 0.18
python -B -X utf8 scripts/gpu_render.py render ../shot/matte --scene ../shot/scene.blend --task coverage -- --samples 64
~~~

读取 `gpu.json` 中的 `selected.output`，以报告所在目录为基准。输出可能位于第二次或更晚的尝试目录。`ball` 生成 PNG 和同名 JSON，`light` 指向 `series.json`，要把它的父目录交给 [light_delta.py](../scripts/light_delta.py)。`coverage` 指向表面 EXR，按[工具手册](08-tools.md)检查 Cryptomatte。不同照明条件应使用一致的采样和同一后端。回退后重拍比较用的整组数据。

## 如何判读证据

退出码 0 且出现 `CYCLES_OK` 才有可接受的输出。退出码 2 表示没有满足要求的任务，1 表示运行异常，参数错误也可能返回 2。先看 `gpu.json` 中的 `status`、`devices`、`discovery`、`attempts`、`selected` 与 `fallback`。`rt_hint` 仅供排序。以 Cycles 调试报告的实际路径追踪设备和 `Hardware Ray-Tracing` 为准，不能用降噪设备、显卡列表或渲染用时推断。

`hardware_rt` 为 true 说明本次后端报告硬件光追加速开启。false 说明已关闭，null 表示该版本未能确认。缺少实际设备记录、设备不匹配、三帧记录不齐或强制开启却得不到确认时，工具不接受该硬件光追结果。引擎日志格式可能随版本改变。若无法读取日志，请按实际版本复核，保留原始日志。

[后台工作脚本](../scripts/cycles_worker.py) 由入口自动调用。每次尝试使用独立目录，失败残片不能用于交付。`diagnostics` 可能包含本机路径与设备标识。公开分享前检查并移除私有诊断文件，保留正式图和对应的 `gpu.json`。审片页校验报告与当前文件的 SHA-256。只测过探针、曾经用过的设备和其他项目的记录，均不能作为这张成片的证明。

## UE5 独立判断

只在用户选用 UE5 复拍时走此步骤。准备[队列模板](../templates/paired-job.json)与[复拍工程](11-field-validation.md)。`render` 默认为 `Auto`，省略也会自动判断。`job` 为已有的标准单通道 Path Tracer 或 Deferred 任务。不需要为两种设备各建一份队列。`deferred_job` 默认留空。若需要专用备用预设，填写同一队列内另一份 Deferred 任务名。二者应使用同一地图、相机切换、序列、分辨率与 EXR 输出。

使用独立编辑器、真实图形接口和本次独有的绝对 `-abslog` 日志。Windows 推荐 DirectX 12、SM6、硬件光追支持、皮肤缓存着色器和路径追踪设置齐备。程序检查当前选中的渲染接口、SM6、引擎实际光追状态、着色器与控制变量。条件齐备时启用 Path Tracer，证据不足时关闭路径追踪并使用 Deferred。优先复用相应的预设。缺少第二份预设时，只在本次任务副本切换通道，记录 `PAIR SWITCH`。原预设、地图和工程配置保留不动。主通道混用、自定义通道、任务名错误或输出不满足要求时先修正配置。`-NullRHI` 只适用于检查数据，不能出片。手动指定 `PathTracer` 时不允许降级。手动 `Deferred` 只使用常规任务。Deferred 是否另有实时光追由项目决定。

`PAIR DEVICE`、`PAIR START` 和 `PAIR PASS` 表明实际选择。`ue_device.json` 中的 `original` 和 `selected` 分别对应所用预设原通道与本次实际通道，`switched` 表示是否在副本中转换。等待 `PAIR QUEUE END True`，再核对输出目录中的 EXR、`ue_device.json` 及成片。运行中失败时保留日志，查显存或材质问题后再用新 take 重试。`Auto` 的选择发生在队列开始前。不要在未授权的工程中修改全局设置、重编着色器或替换队列来强行开启光追。
