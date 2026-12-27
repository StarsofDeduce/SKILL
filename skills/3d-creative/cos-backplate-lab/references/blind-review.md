# 独立盲审与扣分　v1.1

适用于新建、续作、精修、净底、UE5 复拍和交付。旧工程与历史分数保留，旧自评只作返修线索。成片必须使用本版流程重新取得有效证据。

## 分工和边界

**制作方**搭建场景、定位问题、记录相机和物件事实、准备实渲与附检图、按意见修复。建模者可以指出瑕疵，不能选审片人、填结果、给自己生成签名或修改信任表。

**独立视觉 Agent**由监督方分配新的会话，使用不继承历史的独立上下文。对支持隔离子 Agent 的宿主，使用空白上下文（例如 fork_turns=none），只开放匿名包和写回目录。它不能参与本轮建模或接触旧评分、目标分、作者、工程路径、修订对话和其他审片意见。只提交可见事实、对照、问题等级和修复建议。不能运行签发命令。若看过原工程、认出来源会造成偏见或无法独立查看原图，报告给监督方重新分配。

**签发方**独立管理审片工作区和凭据，核对分配的 Agent、会话及实际回件。只签收从审片端直接获取的观察，包括退回意见。切勿为制作方递交的答案代签。不同阶段分开登记，保留每次批次和退回记录。审片人收到下一版时不附前一轮评分。复审损坏或看不清的证据时不得推定合格。

签名能核对来源和内容。负责分离身份、访问权限和对话上下文的是监督方或宿主。若同一操作者控制制作、审片私钥和验收程序，普通本地脚本无法证明独立性。正式检查须在监督方控制的干净安装上复验。不要把发布包中的单元测试、别名不同的同一会话、名称相同的回件、浏览器截图或模型自报当作证明。此工具不自动调用付费服务，不自行上传任何图片。给外部服务发图需获得对应授权。匿名化可去除路径和 PNG 附带文字，画面中的水印、二维码、刻字、可识别地点和人物仍须人工排查。

## 初次配置

- 准备 Python 3.11+、系统 OpenSSH 客户端（支持 ssh-keygen -Y，建议 9.x 或以上）。图库和送审包可离线使用。首次签发前，在审片方控制的独立账户或设备上单独准备一把 Ed25519 签名密钥。该密钥只用于此盲审流程，不使用登录密钥。制作端只收公钥，审片 Agent 本身不保管凭据。使用已有独立签发端时不需要创建新密钥。
- 在签发设备上由密钥管理员执行下面第一行，路径由管理员选择，保护好口令。第二行在验收端使用专用公钥生成配置草案。不得将私钥作为 `--public-key` 输入。草案只在新文件写入，控制台不会自动更改系统配置。

~~~sh
ssh-keygen -t ed25519 -f cos-review-signing -C cos-review
python -B -X utf8 scripts/blind.py policy-template --builder studio-build --reviewer visual-01 --public-key cos-review-signing.pub --out reviewers.json
~~~

监督方核对公钥指纹后，才将 reviewers.json 放入受保护的系统目录。Windows 采用系统“Program Files”下 COSBackplateLab 目录，macOS 和 Linux 使用 /etc/cos-backplate-lab。仅管理员可修改，制作账号只读。验收端和运行出片任务的主机均需安装相同配置。多名建模者加入 builders，reviewers 以独立审片代号映射各自专用的公钥，不能共用代号或公钥。minimum 初值 9，可由监督方提高。程序不读取项目内的信任表、临时环境变量或回件自带公钥。未配置时仍可盲审和返修，正式出片或交付停在 BLIND_PENDING。

~~~sh
python -B -X utf8 scripts/blind.py doctor
python -B -X utf8 scripts/blind.py bank 雪地
~~~

## 实际流程

每次使用新的版本目录。示例均在技能根目录运行。替换为实际位置。原项目只交给制作方及获准核验的监督方。任何待签、缺图、未核对或门槛失败的版本都只能作为阶段材料。记录限制，解决具体问题后再送审。

### 1　准备并匿名导出

- **局部**　按[十六区](19-regions.md)独立曝光后，制作方补齐台账、`limits`、`inventory_note`、`parts_reviewed`、使用痕迹、附件和实际未解问题，保留四个分数字段为空。物件附图用独立 PNG。非图像读数保留在本机，附检必需的物件必须有可看的 PNG。补充不可见部位的侧视、无景深试片等。
- **整幅**　各自准备[审片表](../templates/review.json)，锁定相机、场景版本、台账与硬检查。whole、hero、ground、background 用四张不同的无水印 PNG，before、after 只参与本机证据核验。推荐使用可复核的标准 sRGB 显影，移除非标准色彩配置造成的歧义。需要参考原图时在表内用 target_image 指向同目录或下级目录的脱敏 PNG。成片、净底和所选 UE5 分别用 final、clean、ue 三种角色。
- **原寸复核**　对交付清单运行 zoom。填生成的精修复核.json 的 limits、各格 action 和实际未解决 issues，保留 reviewer、score 和 note 为空。
- 如需核实超过 9.5 的单项，可在对应表加 witnesses 字典。每项包含 file、sha256 和 subjects 数组，路径相对于本表，使用另一次拍摄且可证明同一现象的 PNG。局部关联 A1–D4 或 O000001 等匿名物件号，物件顺序先 items 再 parts。全图关联 camera、materials 等维度，原寸复核关联 final-A1、clean-D4、ue-B2 等。禁止将同张图的裁片、换文件名、重编码或其他无关画面作为独立证据。程序能排除相同文件与相同编码的重复画面，语义由审片方核查。

~~~sh
python -B -X utf8 scripts/blind.py pack detail ../job/tiles/review.json ../inbox/detail --builder studio-build
python -B -X utf8 scripts/blind.py pack frame ../job/check/beauty/review.json ../inbox/beauty --root ../job --role final --builder studio-build
python -B -X utf8 scripts/blind.py pack frame ../job/check/clean/review.json ../inbox/clean --root ../job --role clean --builder studio-build
python -B -X utf8 scripts/blind.py pack frame ../job/check/ue/review.json ../inbox/ue --root ../job --role ue --builder studio-build
python -B -X utf8 scripts/blind.py pack zoom ../job/04_审片/全图16区/本次指纹/精修复核.json ../inbox/zoom --builder studio-build
~~~

上述是各阶段对应的命令，顺序按实际项目推进。只有局部回件验收后才可正式渲染，然后再送整幅与原寸复核。未选 UE5 时略过 ue，按原约定排除的净底也无需制作。输出目录必须全新。pack 在本机原表添加 blind_ticket，送审仅传出生成的匿名目录。匿名图按 PNG 图像块复用像素，去除 EXIF、文字和用户路径。不会自动修改 .blend、关卡、源图或旧版记录。

### 2　独立审片和签发

给新会话一条简短任务即可。

> 你是独立视觉审片 Agent。仅打开分配给你的匿名包，按 START.md 操作。审片代号 visual-01，本次会话号由调度端提供。使用不同实拍对照光照、材质和空间层次。把 observations.json 的完整回件写到指定空目录，不改原包，不给数值分，无法确认的内容列为未解决。

数量多时由独立审片负责人执行 split，保持原顺序，每批只处理分配到的匿名行。主审在 lead.json 填写全局三项对照、会话和局限。各文件仍保留原 case。完成后使用 merge 合并。漏行、错序、串批或重复条目会被拒。小项目可直接填写单一 answer.json。

~~~sh
python -B -X utf8 scripts/blind.py split ../inbox/detail ../read/parts --size 48
python -B -X utf8 scripts/blind.py merge ../inbox/detail ../read/parts ../read/answer.json
~~~

监督方使用自己的可信安装执行 submit，核实原始观察与输出一致，再在独立签发端签名。此处以局部为例。各批次分开存放。submit 只校验格式和证据，始终标记 UNSIGNED。不得就分数是否够高反复要求重写观察。

~~~sh
python -B -X utf8 scripts/blind.py submit ../inbox/detail ../read/answer.json ../read/decision.json
ssh-keygen -Y sign -f cos-review-signing -n cos-backplate-blind-v1 ../read/decision.json
~~~

### 3　验签入表、返修或放行

只传回 decision.json 和 decision.json.sig 两个文件。制作端按以下方式应用到相应原表。不要手工改编码、换行或评级。apply 会记录有效的拒绝结论，退出码 2 表示需返修或未核实。已签发版本不覆盖。失败签名不写入原表。

~~~sh
python -B -X utf8 scripts/blind.py apply ../job/tiles/review.json ../read/decision.json ../read/decision.json.sig
python -B -X utf8 scripts/blind.py inspect ../job/tiles/review.json
python -B -X utf8 scripts/detail_gate.py check ../job/tiles --scene ../job/set.blend
~~~

局部收到 DETAIL_OK 后才可使用原有正式渲染命令。全图和原寸表也各执行 apply，最后运行 review_page.py build 和 check，并离线打开审片页。签名只确认本次判读，不替代文件、实渲、授权、像素、相机、300 PPI 或分层检查。正式项目应将签发端要求的更高门槛同步到模板各阶段。改工程就重新局部曝光和盲审，改显影就重做相关整幅和原寸复核。

## 分数如何产生

每个物件、合并子件和曝光区都按摆放、建模、材质、做旧分别核算。整幅沿用[八项权重](06-review.md)。原寸复核按每格每张成片单算。独立审片只标位置、观察、成因代码、程度和建议，禁止写分。没有观察、只有模板评语、对照不足或签名无效时不计分。

| 程度 | 扣分 | 对同一处支承问题的判据 |
|---|---:|---|
| trace | 0.2 | 只在原寸下可见一处微小过渡偏差，不影响接景或轮廓 |
| local | 0.6 | 原寸下可清楚指出局部压痕或缝影不合理，缩至整幅不明显 |
| obvious | 1.2 | 整幅可辨的悬空感、脚下投影错位或主体有明显破绽，必须修复 |
| critical | 3.0 | 支承断裂、穿模、相机错误或无法接景，直接退回 |

单图证上限 9.5。只有第二份独立图证和可核对的复核理由齐备，上限才可到 10。每项从该上限开始按十分之一分整数累扣，最低 0 分。同一成因同一位置只扣一次，互相独立的多处缺陷分别扣。程序按规则及位置文本去重，复查者须合并同义描述。存在未解决问题、证据缺口或严重错误即退回。任一实际单项、区域、物件、成片或加权分低于适用门槛都不能交付。不进位放行。

举例，只有一份证据的材质项发现整段拼接反射不连续，记一次 local，得到 8.9。其他七项即使都为 9.5，整幅加权仍有 9.38，也要返修材质。不得因加入更多噪点、分辨率更大、耗时更长而加分。

| 代码 | 扣分对象 | 全图项 | 出片前 |
|---|---|---|---|
| CAM | 视高、透视、焦点 | 镜头 | 摆放 |
| LAY | 人物留位、遮挡或视线 | 构图 | 摆放 |
| SUP | 支承、脚底、压痕、缝影 | 接触 | 摆放 |
| GEO / REP | 结构断面、粗模、机械重复 | 结构 | 建模 |
| MAT | 粗糙度、平铺、法线、比例 | 材质 | 表面 |
| AGE | 磨损缺失、历史矛盾或无差别脏污 | 材质 | 做旧 |
| LIT | 投影方向、高光、衰减 | 灯光 | 表面 |
| AIR | 空气透视、景深和体积边界 | 空气感 | 表面 |
| OUT | 噪点、白边、抹纹、色带 | 交付 | 表面 |

## 实拍基准的用途

[离线观景册](../assets/photo-bench/gallery.html)包含 12 张单幅照片与 16 张实拍 HDR 全景的透视取景。每次必须从[索引](../assets/photo-bench/index.json)选三张不同的有效样张，分别观察光照、表面和纵深。写明当前位置、实拍可见现象和差异，说明适用边界。图库没有相近参照时，补拍或取得许可后加做专项附图，再请审片者核查。禁止用 AI 生成图冒充实拍、将透视取景当作原始相机文件，或把亮度分位数当成审美真值。

来源为 [Poly Haven 摄影资产](https://polyhaven.com/hdris)，[资产许可 CC0](https://polyhaven.com/license) 与 [摄影采集说明](https://blog.polyhaven.com/how-to-create-high-quality-hdri/)。索引逐张记录摄影者、来源、原始文件和内置样张的 SHA-256、用途与观察提示。仅将原始摄影资产用于样张，没有使用展示渲染、头像、标志或网页介绍。样张保留原始画面比例或按记录的方向从全景投影，去除 EXIF，JPG 横纵密度 300 PPI。全景经亮度适配和显示转换，供对照可见关系，不用于绝对辐射测量。本节摄影资产的许可范围限于对应素材。

验签采用 [OpenSSH 签名与验证](https://man.openbsd.org/ssh-keygen#Y) 的专用命名空间。签名与当前画面、局部坐标、项目版本、物件清单、回件、分工和规则相绑定。离线审片网页反映构建时的验证状态，移交后重新在可信环境执行检查。
