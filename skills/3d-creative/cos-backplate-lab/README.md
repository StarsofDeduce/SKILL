# COS Backplate Lab

[English](README.en.md) · [安装](#安装) · [提示词](#三种用法) · [交付](#交付清单) · [手册](references/08-tools.md) · [更新](CHANGELOG.md)

**一图造境** 是为真人 COS 摄影制作三维空景的 Codex Skill。用参考图、文字描述或已有的 `.blend` 开始，交付能继续编辑的场景和合成素材。

<a href="docs/capabilities-zh.png"><img src="docs/capabilities-zh.png" align="right" width="158" alt="一图造境 · 26 项技能宣传插画，点击查看大图"></a>

要把一位提灯的 COSER 放进雨后的站台，鞋跟该踩在哪块石板上？雨棚会遮住脸侧的暖光吗？哪些雨丝应该挡在裙摆前面？

- **拍摄前**，匹配镜头和站位，推算棚灯位置。
- **出片前**，独立实渲 16 个区域，逐件检查道具、材质与使用痕迹。
- **交付时**，提供 300 PPI 成片、可编辑工程、约定的分层文件和离线审片页。

**v1.2.1 · 挂布实测**　窗帘后面的一根细杆，可能穿过布面却碰不到任何顶点。新版在布面与道具相交处增加测点，复核各片挂布的固定点、垂落和压入深度。保留原有调用方式和检查表。见[装配指南](references/22-assembly.md)与[署名和许可](NOTICE.md)。

**v1.2 · 装配复核**　道具安装、机械连接、硬表面、重复构件和帘布多了可量的检查。它们细化现有的几何精雕与逐件验收，不改变 26 项能力分组。按[装配指南](references/22-assembly.md)和[示例清单](templates/assembly.json)设置需要检验的关系。无需另装建模技能包。

**[v1.1 独立盲审](references/blind-review.md)**　[28 张实拍基准](assets/photo-bench/index.json)

默认留出人物位置，方便后期合成。可全程使用 Blender，也可选用 UE5 同机位复拍。

[放大查看海报](docs/capabilities-zh.png)（AI 宣传插画）

<br clear="right">

<details>
<summary>展开查看 26 项能力和对应指南</summary>

| 环节 | 能力 | 从这里开始 |
|---|---|---|
| 01–07 场景搭建 | 图文建模、旧工程精修、摄影机匹配、本地资产检索、PBRMAX 素材选用、Tripo 或混元 3D 辅助建模、几何精雕 | [相机](references/01-camera.md) · [资产](references/02-assets.md) · [形体](references/03-shape.md) |
| 08–14 写实渲染 | PBR 材质、自然做旧、物理接触、摄影布光与体积雾、镜头与景深、显卡识别、硬件光追与回退 | [材质](references/04-surfaces.md) · [摄影](references/10-photography.md) · [显卡](references/17-gpu.md) |
| 15–20 渲染与精修 | Cycles 渲染、可选 UE5 同机位复拍、16 区独立实渲、逐件检查、四项 9 分验收、成片 16 格放大复查 | [复拍](references/11-field-validation.md) · [实渲](references/19-regions.md) · [放大](references/20-final-zoom.md) |
| 21–26 合成与交付 | 站位与遮挡、棚灯换算、PSD 与 EXR 分层、离线交互审片、版本对比、完整性检查 | [站位](references/12-ground-check.md) · [分层](references/05-render.md) · [交付](references/16-delivery.md) |

</details>

## 安装

从 v1.1 起，正式渲染和交付须取得隔离审片端的签名。请先读[初次配置](references/blind-review.md#初次配置)。试算、建页和局部试渲仍可直接使用。

1. 下载并解压安装包 `cos-backplate-lab-v1.2.1.zip`，或在仓库首页选择 **Code → Download ZIP**。
2. 找到包含 [SKILL.md](SKILL.md)、`scripts`、`assets` 和 `references` 的这一层目录。若目录名带有 `-main` 或版本号，改为 `cos-backplate-lab`。
3. 将整个目录放在以下一个位置。更新时先备份旧目录，避免把两个版本相互覆盖。

| 使用范围 | 安装后的入口文件 |
|---|---|
| 仅当前项目 | `<项目根目录>/.agents/skills/cos-backplate-lab/SKILL.md` |
| 当前用户 | `$CODEX_HOME/skills/cos-backplate-lab/SKILL.md` |

未设置 `CODEX_HOME` 时，Windows 用户可使用 `%USERPROFILE%\.codex\skills\cos-backplate-lab`，macOS 和 Linux 用户可使用 `~/.codex/skills/cos-backplate-lab`。

回到项目，在 Codex 中输入 `$` 并选择 `cos-backplate-lab`。如果没有显示，先检查 `SKILL.md` 外面是否多套了一层同名文件夹，再重新打开 Codex。

## 先试一下

在包含 `SKILL.md` 的目录打开终端。下面两条命令只需 Python 3.11 或更高版本，无需启动 Blender、登录云端或提供照片。

~~~sh
python -B -X utf8 scripts/shot_plan.py templates/one-photo.json
python -B -X utf8 scripts/review_page.py init ../station-v01 --name "雨夜站台" --edition V01 --shot "主机位"
~~~

第一条命令用[示例标注](templates/one-photo.json)计算机位。预期焦距为 **35 mm**，水平视角为 **54.432°**，机距约 **4.86 m**。它读取 JSON 中的消失线和尺度信息，不能直接把照片路径当作标注文件。

第二条命令会在技能目录旁新建 `station-v01`。看到 `PAGE_INIT` 后，双击里面的 `雨夜站台_审片.html`。空项目会列出尚未提供的图片与记录。续作时使用已有清单，新一版请换一个目录名。

### 制作环境

| 需要做什么 | 准备什么 |
|---|---|
| 建模、布光和 Cycles 渲染 | 推荐 Blender 5.3。将 `blender` 加入 PATH，或在命令中用 `--blender` 指定可执行文件。 |
| 原寸裁片、选区、EXR 检查和 PSD 组装 | 推荐独立的 64 位 Python 3.12 环境，安装 [requirements.txt](requirements.txt)。 |
| UE5 同机位复拍 | 可选，推荐 UE 5.8。需准备实际关卡、摄影机、Level Sequence 和保存好的 Movie Render Queue 任务。 |
| 精雕与材质 | 先查当前工程和本地资产库。可用的优质资产越丰富越好，建议按建筑、道具、植被、材质和环境光分类。缺件时可检索 [PBRMAX](https://www.pbrmax.cn/discover?lan=zh-CN)。 |

使用 Tripo 或混元 3D 制作复杂初形时，需要自己的服务或本地环境以及相应授权。技能包不附带建模软件、模型权重、商业贴图或云端额度。使用个人照片和付费服务前，请先确认授权范围和费用。

<details>
<summary><strong>安装图像依赖并运行全部自检</strong></summary>

在技能根目录运行，建议将虚拟环境放到技能目录之外。不要把这些依赖装入 Blender 或 UE 编辑器自带的 Python。

**Windows PowerShell**

~~~powershell
python -m venv ../cos-image-env
$img = "../cos-image-env/Scripts/python.exe"
& $img -m pip install -r requirements.txt
& $img -m pip check
& $img -B -X utf8 tools/check.py --full
~~~

**macOS / Linux**

~~~sh
python3 -m venv ../cos-image-env
../cos-image-env/bin/python -m pip install -r requirements.txt
../cos-image-env/bin/python -m pip check
../cos-image-env/bin/python -B -X utf8 tools/check.py --full
~~~

可用 `python -B -X utf8 tools/check.py` 运行 10 组基础检查。完整自检覆盖 12 组测试。独立签名用例需要系统 OpenSSH，使用临时测试密钥，不读取个人密钥，不会登记正式审片人。显卡回退测试使用模拟记录，本机能否开启硬件光追须用真实试渲确认。

</details>

### 单独验证布料功能

在技能根目录运行下方命令。若 Blender 不在系统路径中，请换成程序的完整路径。使用空白后台进程，测试不会读取或保存你的工程。

~~~sh
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python tests/cloth_blender.py
~~~

看到 `CLOTH_FIT_OK` 表示测试挂布完成。检查实际镜头时须按[装配指南](references/22-assembly.md)填写该工程的测点和容差。历史记录可以继续查看，新测量值需重跑检查才能生成。

## 三种用法

### 1. 按参考图搭景

在 Codex 里附上图片，再粘贴以下内容。

~~~text
$cos-backplate-lab 按附图制作雨夜车站，横构图 7680 × 4320。
保留站台边线、雨棚和立柱的透视。只做无人空景。
人物将站在画面右侧三分之一处，穿鞋身高 172 cm，发饰再高 12 cm。
左边给裙摆留空间。把镜前雨丝和栏杆分别出透明层。
我只用 Blender。先给审片页，再给工程、300 PPI 成片、净底和接景 PSD。
~~~

### 2. 只有文字描述

~~~text
$cos-backplate-lab 做一座雪后山间驿站，清晨逆光，远山有薄雾。
用宽 1.8 米的门洞作比例参照，比较 25、35、50 mm 的取景。
保留全身和长道具的空间。门槛有脚步磨损，屋檐下的积雪薄一些。
先查本地资产库，交付时附站位和棚拍光位建议。
~~~

### 3. 接手旧工程并用 UE5 复拍

~~~text
$cos-backplate-lab 保留原工程，在新版本中锁定当前机位和画幅。
检查石阶承托、潮湿木材和重复纹理，保留修前同机位底片。
先完成 Blender 精修，再用我提供的 UE5 工程复拍。
审片页里列出两端的相机误差、灯光差异和实际渲染文件。
~~~

## 质量怎么检查

**先实渲，再出全图，最后复查真正交付的文件。** 两轮都使用 A1 至 D4 的编号，检查的问题不同。

| 环节 | 实际检查 |
|---|---|
| 构图与布景 | 锁定相机和真实尺度，检查脚底、头饰、动作空间及前后遮挡。 |
| 材质与做旧 | 按年代、天气和接触频率，分别处理把手、门槛、积尘、雨痕和受保护表面。 |
| 出片前的 16 区 | 用同一机位分别拍摄 16 个带邻区余量的局部。逐区、逐件评价摆放、几何、表面和做旧。任一项不足 9.0/10 先返修。 |
| 正式出片 | 核对工程、帧号、图证和评分。得到 `DETAIL_OK` 后才启动正式全幅渲染。 |
| 出片后的 16 格 | 从交付原图无损分区，检查焦外、降噪、光晕、遮挡和接缝。支持原寸、2 倍、4 倍、拖动与同位对照。 |
| 整体验收 | 镜头、构图、结构、材质、接触、灯光、空气感、交付共 8 项。每项和加权总分至少 9.0，另需通过全部硬性检查。 |

### v1.2　相邻零件怎样一起检查

例如把车厢壁灯固定到木板上。先标出灯座背面与木板安装点，记录接触方向、允许的空隙和横向偏移。把数值保存到与工程相邻的 `room.blend.fit.json`。出图时会先查结构，十六格审片页可展开实测结果。正式渲染前会重新核对清单和测量，改过结构需重新取证。旧工程没有清单时仍走原流程。

可选建造工具支持生成避开门洞的整排构件、按实际尺寸加倒角、设置软装悬挂与碰撞。检查模式不修改原工程。静态测点、布料采样和拓扑统计只能说明测量范围内的状态，还需要在同机位实渲核对。

### v1.1　谁来决定能否出片

制作 Agent 负责建模、实渲和返修。独立视觉 Agent 只看匿名图证，给出观察和缺陷等级。**制作方手填 10 分、修改审片人名称或重用另一张图的回件，均不能放行。** 程序验签后计算得分，旧项目保留历史，续作时重新盲审。

- **分三次验收。** 出片前逐区、逐物件、逐部件审查。每张成片、净底和所选 UE5 镜头各做八项审查。出片后再按原像素复查 A1–D4。大量物件可以分批审查，合并时核对完整性。
- **对照真实摄影。** 安装包的 [观景册](assets/photo-bench/gallery.html) 内有 12 张单幅照片和 16 张实拍全景取景。下载后离线打开。按光照、材质和空间各选一张不同的适用样张，指出画面位置、可比条件和差异。[摄影样张索引](assets/photo-bench/index.json)含来源、用途、拍摄者与校验值。
- **每一笔扣分都可追溯。** 微小偏差扣 0.2，局部偏差扣 0.6，明显破绽扣 1.2，关键错误扣 3 分。单一图证上限 9.5，有独立旁证和复核理由才可能达到 10。单项不得低于 9.0 或用户更高要求，未解决问题必须退回。例，材质项 8.9，其余七项均为 9.5，加权 9.38 仍需返修。

**首次使用需分离制作与签发权限。** 正式验收需要独立审片会话、系统 OpenSSH 和监督方控制的签名密钥。只在验收主机登记公钥，私钥由隔离的签发方保管。未配置时可试渲局部、准备图证、盲审和返修，正式出片与交付会等待签发。所有图片默认留在本地，没有附带云端审片服务。

[一次性配置与命令](references/blind-review.md) · [独立审片任务说明](references/reviewer-brief.md) · [规则实现](scripts/blind_rules.py)

~~~sh
python -B -X utf8 scripts/blind.py bank 雨夜
python -B -X utf8 scripts/blind.py doctor
~~~

摄影样张取自 [Poly Haven 摄影资产](https://polyhaven.com/hdris)，遵循其 [CC0 素材许可](https://polyhaven.com/license)。该素材许可仅说明摄影样张的来源和使用条件。

[使用痕迹](references/18-wear.md) · [独立实渲](references/19-regions.md) · [全图放大复核](references/20-final-zoom.md) · [评分细则](references/06-review.md)

### 显卡与光追

默认 `auto` 模式会查询本机 Cycles 设备并试渲。优先使用确认可用的硬件光追，其次为普通 GPU，最后使用 CPU。设备回退时保留原画幅和采样设置。

~~~sh
python -B -X utf8 scripts/gpu_render.py probe ../device-test
~~~

请使用尚未存在的输出目录。查看 `gpu.json` 的 `selected.name`、`selected.backend` 和 `selected.hardware_rt`。`true` 表示确认启用，`false` 表示关闭，`null` 表示无法确认。正式渲染使用的设备应以该帧自己的报告为准。

UE5 根据自身工程和图形环境独立判断 Path Tracer 或 Deferred。双引擎交付需要两次真实渲染。[显卡选择与回退](references/17-gpu.md) · [双引擎复拍](references/11-field-validation.md)

### 原生 300 PPI

Blender 在 PNG 编码前设置可写图像缓冲的密度。PSD 直接写入横纵分辨率资源，正式文件在交付前回读。UE5 保留原始 EXR，显影后的交付 PNG 也需要达到 300 PPI。

**像素决定细节，PPI 决定打印尺寸。** 7680 × 4320 像素按 300 PPI 打印约为 65.02 × 36.58 厘米。PNG 每米记录整数像素，有些读图工具会显示 299.9994 PPI。

已有旧图时，可另存一份印刷文件再检查。下面的操作保留原文件、像素、颜色和分层，目标文件必须使用新名字。

~~~sh
python -B -X utf8 scripts/print_density.py export ../shot/display.png ../shot/final_300ppi.png
python -B -X utf8 scripts/print_density.py export ../shot/composite.psd ../shot/composite_300ppi.psd
python -B -X utf8 scripts/print_density.py check ../shot/final_300ppi.png ../shot/composite_300ppi.psd
~~~

[300 PPI 出图与核验](references/21-print.md)

## 交付清单

每个新建、续作或复拍项目都要附带可离线打开的 **`项目名_审片.html`**。不同版本分别保存。网页引用同目录中的图像和记录，交接时请保留完整目录。

| 文件或视图 | 用途 |
|---|---|
| 成片和净底 | 查看最终光影，以及移除近景后的人像接景空间。 |
| 前后对照、灰模和视差 | 检查结构、透视和修改效果，识别遮挡关系。 |
| 站位和选区 | 按身高查看可站范围，检查前景压住人物的边缘。 |
| 可编辑 `.blend` 工程 | 调整相机、几何、灯光与材质。 |
| 多层 EXR、透明 PNG、灰度选区、分层 PSD | 按交付约定保留线性母版与可继续合成的图层。 |
| 审片清单、分区记录与设备报告 | 回查版本、设备、分数依据、返修记录和待处理项。 |

[完整交付流程](references/16-delivery.md) · [选区与分层](references/05-render.md) · [显色核验](references/13-linear.md)

## 常见问题

**为什么刚生成的审片页提示缺图？**

`init` 只建立项目清单和阶段页。填写实际文件后依次执行 `zoom`、`build`、`check`。未完成的阶段可以查看进度，不能算通过验收。

**为什么没有直接开始整图渲染？**

正式任务需要同机位的 16 区实渲记录和独立签发的逐件评分。先运行 `python -B scripts/blind.py doctor` 核对签发端。改动过工程或原图后，按提示重新检查受影响的证据。

**可以只出 Blender 背景吗？**

可以。提示词中写明只用 Blender 即可。公开包可生成接景 PSD，未附带独立的真人修图工具。

**哪些文件可以放进仓库？**

建议将工程、人物照片、资产索引、浏览器凭据、日志与测试输出放在仓库之外。发布自己的素材前，请核对来源和授权。报告问题时尽量使用可公开的最小示例。

## 署名和许可

通用代码和文档默认采用 [MIT](LICENSE)。标注为 GPL 的 Blender 脚本及示例采用 [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt)。摄影样张保留 CC0 和原作者信息。方法参考、授权范围和随包声明见[署名与许可说明](NOTICE.md)。

## 目录导航

[技能入口](SKILL.md) · [制作脚本](scripts/) · [操作指南](references/) · [工程模板](templates/) · [离线网页模板](assets/) · [测试](tests/)
