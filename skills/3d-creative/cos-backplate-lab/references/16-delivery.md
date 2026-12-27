# 每次项目交付都生成离线审片页

[印刷规格](21-print.md)从实际文件读取。成片、净底和 UE5 成片使用 300 PPI 的 PNG。PSD 和独立选区也需通过密度检查。审片清单的 `preview` 可继续使用小图。检查报告中的 `print` 记录各项的密度和厘米尺寸。

一项目一套审片入口。项目下有多个独立机位、版本或分开交付的场景时，每套交付目录各有自己的页面。命名和参数全部来自本次项目。每个版本保留清单、HTML、核验记录和页面引用的相对目录。不要把项目文件写回技能目录。

## 开工与收尾

从本技能根目录运行。下例把一套交付物放在 `../project`。先用 `init` 建页，再按本次拍摄结果更新它生成的 `审片清单.json`。先给出实际的项目名、版本、机位，避免后面混用。已有本版本清单时从填写和复核开始。新版本用新目录。旧页如果需要保留，不在原路径覆盖。

~~~sh
python -B -X utf8 scripts/review_page.py init ../project --name "我的场景" --edition V01 --shot "主机位"
~~~

开工后先记录交付范围、是否选用 UE5、要求的分数和构图。拍早期试片，保留固定机位。布景过程中采集灰模、侧视结构和接景站位，正式出片后制作干净底图、选区和原寸裁片。填好[单图记录](../templates/review.json)与[资产表](../templates/assets.csv)。按[全图 16 处放大精修](20-final-zoom.md)运行 zoom，逐格打开原寸图、记录复核结论。修改后再运行 build 与 check。

~~~sh
python -B -X utf8 scripts/review_page.py zoom ../project/审片清单.json
# 按 ZOOM_READY 路径填写精修复核.json 后继续
python -B -X utf8 scripts/review_page.py build ../project/审片清单.json
python -B -X utf8 scripts/review_page.py check ../project/审片清单.json
~~~

- `init` 先产生可打开的待补页面。初始化成功的退出码 0 只表示建页成功。
- `zoom` 读取正式原图，按完整像素分成十六区。准备裁片后按[盲审流程](blind-review.md)独立逐格复核并验签。换源图后旧记录不再适用。
- `build` 读取磁盘上的证据，生成 `<项目名>_审片.html` 和 `<项目名>_审片_核验.json`。只刷新本工具生成、未手改且同项目同版本同机位的文件。改了图、表格或模板就重建。
- `check` 只读重算文件哈希、机位、图证、分值与页面内容。两步均返回 0 且最后显示 `PAGE_OK` 后才可按页面标明的范围报告验收。2 代表阶段页、资料不合格、缺页或内容过期。1 代表调用或输入异常。收到错误时先查具体项目并修复，不能靠删掉要求或虚填数据过关。
- `scope` 正式场景填 `scene`。进度、单项结果和中途试片用 `stage`，同样生成 HTML，页面标出未完成项。禁止把阶段结果报作完整成片。只读咨询不擅自创建工程。暂停后不继续提交新渲染。
- 当清单和项目不在一处时，`build` 和 `check` 均可显式指定 `--root` 读取交付根目录、`--out` 指定 HTML 位置。两次用同样的参数。正式交付请把页面放在项目内部。网页直接使用相对路径，支持双击离线查看，无需网络服务。

## 清单如何填写

用[清单模板](../templates/delivery.json)里的字段。文件字段填真实相对路径，建议使用正斜杠。除单图评分表和联合核验表自己的内部引用以各表所在目录为基准，其余路径从交付根目录开始。所有证据均在本套交付目录内。不要填外部网址、私有绝对路径、隐藏的个人资料或虚构的读数。

| 页面内容 | 数据来源与操作 |
|---|---|
| 片名、镜头和范围 | `name`、`edition`、`shot`、`engine`、`subtitle`。`target` 最低为 9，若用户要求更高则写实际门槛。`caption` 写一行画面内容，`composition` 写参考取舍，`composite` 写放人顺序、脚影和遮挡，`limits` 如实写局限。 |
| 工程、成片、净底 | `files.project` 指向 .blend。`project_note` 可写已核实的贴图打包情况。`final` 和 `clean` 分别指向成片与同机位净底原图。`preview` 与 `clean_preview` 可选，用等比例小图加快打开。图片可用 PNG、JPEG 或 WebP，交付原图优先无损 PNG。 |
| 全图 16 处放大精修 | 首页总览可直接定位成片、净底及已选 UE5 成片。清单 zoom.before 指向同尺寸旧图，zoom.caption 说明对比重点。缺少同尺寸旧图时保留当前原图的分区检查。核验记录的 zoom 字段给出数量、最低分和表格路径。 |
| 逐区与逐件 | 新建模交付必须填 `files.detail` 指向[十六区验收](19-regions.md)的 `check.json`，连同检查目录内原图、物件、附检、评分及页面一并保留。核对工程、帧号、成片及净底的正式报告。旧版缺证据时在限制中写明。 |
| 设备与光追 | [自动拍摄](17-gpu.md)后，`files.gpu` 指向生成成片或 EXR 母版的 `gpu.json`，`files.clean_gpu` 指向生成净底的报告。按报告中 `selected.output` 找原文件。对比尺寸、SHA-256、正式帧状态和后端。若只与 EXR 匹配，页面标明依据是母版。保留 `still-序号/文件` 原目录结构时也会尝试自动查找上一级报告。旧图无报告可留空，说明未核实。不要把试拍报告套到另一张图。 |
| 同机位修订、灰模、视差 | `files.before` 是固定相机的早期全幅图，`clay` 为无材质或简化着色实拍，`left`、`right` 为真实平移相机拍摄的等尺寸图。`views` 对应下拉内容分别写净底差异、修改原因、灰模隐藏项及视差观察。`left_cm`、`right_cm` 均填正的平移距离。不要用同一张图做平移假象。 |
| 分层与交付 | `files.psd` 和 `psd_info` 分别指向成品和 [plate_psd.py](../scripts/plate_psd.py) 的读回 JSON。`exr` 指向合成母版。`guide` 是本项目的交付说明，写清人像占位层、透明层顺序、色彩处理及限制。 |
| 主图和净底评分 | `files.review` 与 `files.clean_review` 分别指向[两份真实审片表](06-review.md)，各自的 `views.whole` 与 `render_sha256` 必须匹配该成图。各自使用 pack frame 仔细核对角色后导入独立回件。审片页展示三张摄影对照、批次、问题和扣分明细。净底不能借主图分数。 |
| 选区、原寸与结构 | `masks` 按实际清单逐个列出，`file` 为与主图同尺寸的灰度 PNG，`preview` 可留空。`details` 按主体、地面、头肩背景、重要材质等列出原寸裁片，`rect` 填主图左上原点下的 `[左,上,右,下]`，右、下不包含在内。按原始位深逐像素核对，禁止插值放大。`structure` 列出俯视和关键支承近照。每项均填 `name`、`file`。数量随实际资产和镜头变化。 |
| 同一局部前后 | `revision.before` 和 `revision.after` 填两个版本的图注，`revision.note` 解释改动。图片取自主图评分表 `views.before` 与 `views.after`。使用相同尺寸、相同位置的实际局部。 |
| UE5 复拍 | 用户只要 Blender 时保持 `ue.requested=false`，不要求 UE 文件。要求 UE5 时设为 `true`，`manifest` 指向填妥的[双引擎核验表](../templates/paired-check.json)，`review` 指向独立的 UE 评分表，`observation` 写同机位差异。会重新检查队列日志、实际工程及成片。保留该次 `ue_device.json` 和带 `PAIR DEVICE`、`PAIR START`、`PAIR PASS` 与 `PAIR QUEUE END True` 的独立日志，按实际使用的通道填写核验表。 |

### 站位、衣摆与投影

- `station.camera` 指向 [camera_blender.py](../scripts/camera_blender.py) 的完整数组，`frame` 选择帧。使用原始透视、方形像素、全幅图。同一拍摄的相机和脚点必须处在一致的单位与坐标系。`height_cm` 包括鞋底和头饰，`range_cm` 是可调的总高区间。
- 用 [pose_grid.py](../scripts/pose_grid.py) 在实际网格上测每排落点。`rows` 列出 `depth_cm`、`source` 和可选 `name`。从相机面向目标，负值靠近相机，正值远离，必须包含中心 0。场地允许时分别实测近、中、远，不能把同一排改名复用。`side_cm` 是实测可用范围内的左右限幅。程序仅允许选中有实测点的位置，投影与相机误差超过 0.75 像素会拒绝。
- 也可读多排平面测量报告。`stations` 数组中每点含 `x_cm`、`y_cm`、`z_m`、`ok`、`foot` 以及按高度厘米索引的 `heads`。此格式仅用于基准点横纵坐标为零、画右朝 Blender +X、纵深朝 +Y 的布景。其他朝向使用逐排 pose_grid 文件。
- `radius_cm` 是落脚参考圈半径，`span_m`、`span_at_m` 是参考展幅和离地高度。`note` 写清站位支撑、边缘风险、道具空间及遮挡处理。出现衣摆和前景交叠时，在 `risks` 中填写实测区间，每项含 `depth_cm`、`min_cm`、`max_cm`、`mask`（与选区名称一致）、`width_m`、`band_m`（下、上限）和 `note`。无交叠时用空数组。标尺不替代实拍验证。

### 灯光与棚拍复现

`lights.note` 说明主光、辅光与轮廓方向。`target_m` 是离地测光高度，`studio_m` 是缩距试摆时灯心到该点的距离。`proof` 可链接本次单灯对照记录。`items` 按实际灯具填写，勿捏造第二盏灯。

- `title` 填用途，`role` 用 `key`、`rim`、`fill` 或 `other`。`xyz_m` 为相对脚点的米坐标，从相机面向站位，向右、向后远离相机、向上为正。`shape` 选 `disk`、`rectangle`、`sphere`、`square` 或 `point`。`size_m` 为尺寸数组，矩形填宽高，圆形填直径，正方形填边长，点光填空数组。平行日光用 `sun`，提供指向太阳的单位向量 `toward` 与角直径 `angle_deg`。
- `probe` 指向当前灯具的 [light_delta.py](../scripts/light_delta.py) 报告。`tap` 根据实际观察点选择 `left`、`right`、`face`、`sky`、`floor` 或 `upper_right`。程序对照机位、测量高度、脚点和三次亮度重新计算 EV。试摆缩距只近似保留方向和发光面张角，现场仍需复测。

## 收尾验证与例外

1. 有图像时在安装了本包 [requirements.txt](../requirements.txt) 的独立 Python 中生成和复核。只建待补页面无需第三方包。原寸复核用 OpenCV 与 NumPy，JPEG 和 WebP 读取用 Pillow。
2. 仅当用户明确不需要某类交付物或项目客观不适用时，才在 `excluded` 中用键和值说明原因。场景仍须提供可核验的工程与独立局部记录。可列 `clean`、`psd`、`exr`、`clay`、`stereo`、`masks`、`station`、`rig`、`revision`、`structure`。`rig` 仅豁免单灯测量，有实际灯位仍可填写。页面始终保留入口和范围说明。缺资料、时间不足或分数不够不能作为豁免理由。HTML 本身不可排除。
3. 常规 [review.py](../scripts/review.py) 会寻找当前目录或近层父目录的 `审片清单.json` 并刷新页面。旧项目缺少清单时在评分表目录自动补建，表在 `04_审片`、`审片`、`review` 或 `reviews` 时用上一级。已有清单要显式绑定当前评分表。可用 `--delivery` 指定清单。`--sheet-only` 只用于准备过程中的只读算分，不能替代项目验收。
4. 用实际浏览器打开交付目录的页面，确认七个入口、拖动对照、标尺可见、横移与前后切换、遮挡提示、视差、选区原图、灯距切换、局部原尺寸、评分与文件链接。至少核对桌面与窄屏。归档移动后再运行 `check`，保留目录层级。
5. 最终回复第一项给出每个项目的审片 HTML 路径，再列主图、净底、工程、分层、接景要点、改动、各实拍版本的独立审片分数、验收记录及局限。明确标出阶段页或暂缺项。仅报告核验后的独立分数，数据核验不能替代美术判断。
