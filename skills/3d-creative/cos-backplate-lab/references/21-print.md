# 300 PPI 印刷交付

成片、净底和 UE5 同机位交付图使用原生画幅的 PNG，默认每通道 16 位。接景 PSD、独立透明 PNG、灰度选区和十六格 PNG 也采用横纵 300 像素/英寸。分辨率设置只决定物理输出尺寸，不增加画面细节。

## 出图顺序

1. 确认相机、宽高、纵横比和采样。按原计划计算像素。Blender 正式画幅保持 100%。不要把 300 填进分辨率百分比、宽高、采样数或相机参数。
2. 先完成渲染和显影。[Blender 输出层](../scripts/blender_print.py) 只渲染一次。后台模式下，直接修改 Render Result 的分辨率可能不生效。脚本将本次线性结果以临时全浮点 ZIP EXR 传入可写图像缓冲区，先设置 300 像素/英寸，再由 Blender 按场景显色配置编码 PNG。RGB、透明度和目标位深沿用本次任务设置，完成后释放临时缓冲。缓存盘需能容纳一张无损全浮点图。[逐区实渲](../scripts/detail_capture.py)、[选区](../scripts/pass_masks.py)、[放大裁片](../scripts/final_zoom.py)和 [PSD](../scripts/plate_psd.py) 的出图脚本也会设置并读回密度。
3. UE5 选择复拍时，[队列脚本](../scripts/render_mrq_job.py) 把本次引擎输出隔离在新建的临时工作目录，随队列生成的 PNG 在进入交付目录之前统一写入并核对密度。只出 EXR 时，先按项目约定显影到原尺寸 PNG，再用下方的 `export` 另存交付图。保留原始 EXR 的通道、动态范围和拍摄记录。完成显色检查后，用交付 PNG 写双引擎清单。
4. 所有另外导出的透明前景、外部显影 PNG 或已有 PSD，先检查，缺少正确密度时另存。交付路径、校验码、评分表和全图 16 格都要指向最后一版。旧版对照原件、网页缩略图和测量用线性 EXR 不需要改写。
5. [审片页](../scripts/review_page.py) 从实际成片、净底和交付 PSD 读取数值。[双引擎检查](../scripts/verify_dual.py) 分别验证两张交付 PNG。未达到规格时保留待复核状态。把审片页顶部的像素、位深、300 PPI 和打印尺寸与实际文件对照。

所有正式 PNG 和 PSD 在首次写入交付路径前都要通过密度检查。出现错误时停止该文件的交付。不要把不合格的源文件留到成图位置。

## 检查及无损另存

在技能根目录执行。工具只依赖 Python 标准库。输入和输出格式须相同，输出使用新的文件名。

~~~sh
python -B -X utf8 scripts/print_density.py check ../shot/final.png ../shot/clean.png ../shot/composite.psd
python -B -X utf8 scripts/print_density.py export ../shot/display.png ../shot/final_300ppi.png
python -B -X utf8 scripts/print_density.py export ../shot/composite.psd ../shot/composite_300ppi.psd
~~~

`check` 只读。报告显示 `ppi`、`size`、`bits` 和 `print_cm`。检查失败时退出码非零。`export` 不会覆盖原文件或已有目标，也不做重采样、调色或图层合并。工具面向普通单帧 PNG 和标准 PSD，不接受将 JPEG、WebP 或 EXR 改名后使用。

PNG 的 `pHYs` 使用每米整数像素。横纵 11811 像素/米换算为 299.9994 PPI，按 300 PPI 验收。已有 EXIF 主图分辨率时同时核对并更新，避免一处 72、一处 300。PSD 使用原生分辨率资源写入横纵 300 PPI，保留 ICC、蒙版、图层与通道。换算厘米时用像素数乘以 2.54 再除以 300。例如 7680 × 4320 对应约 65.02 × 36.58 厘米。

已完成审片的项目需要补一份印刷文件时，另存到独立目录并保留原审片页和原始校验记录。若改为正式新版本，重新采集与新文件对应的记录，不能把旧文件的校验码当作新文件的校验码。
