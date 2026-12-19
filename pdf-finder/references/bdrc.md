# BDRC 单篇和书影

[English](en/bdrc.md)

1. 同时查藏文、Wylie、作者和合集。BUDA 的作品、印本版本、分篇和图像资源各有编号。先核对作品与具体印本，再找卷次和单篇目录。保留来源记录里显示的作者及卷页信息。
2. 在网页目录不能读取但公开元数据可用时，从 `https://purl.bdrc.io/resource/<record>.ttl` 查版本记录。如果版本的 `hasOutline` 指向某个 O 号，可用 `https://purl.bdrc.io/graph/<O-number>.ttl` 查看分篇目录。用藏题、跋文或原书卷页选定分篇。分篇的 `contentLocationStatement` 可能列印刷页，`contentLocation` 记录关联的扫描集、卷和扫描图号。多卷文本的起止卷须分别核对。
3. 优先使用 BUDA 阅览器提供的 IIIF 入口。如果已掌握单篇号与卷图像组号，可用下面的脚本取分篇的画布与图像入口。也可用版本号和卷号从对应的官方 IIIF 文集清单选择卷，脚本会按卷标签核对。“第 N 卷”与“数组第 N 项”可能不同。多个扫描集时传入具体扫描集号。已知记录中的扫描起止图号时用 `--expect` 确认分篇范围。
4. 打开首末页验证题名、跋文、页边数字。返回分篇、印刷页和书影入口。图像许可、登录要求、缺页与不连续号码以原站为准。默认调用只解析清单，图片能否公开打开需要另行验证。

发现图号冲突、画布重复或图像地址重复时，打开阅览器核对原图和相邻页。记录发生问题的图号，避免用不确定坐标保存 PDF。

## 已知文集和篇名

手头有 BDRC 印本版本号和馆藏题名时，可以先在这一版的官方目录中检索，省去手查分篇号。输入尽量用完整藏文题名或 Wylie。遇到目录只登记 Wylie 的情况，脚本用随 Skill 提供的 pyewts 在本机转换藏文题名，再保留原始目录题名供核对。中文异译需要先从可信来源核实对应的藏文题名。 [pyewts 转写库与许可证](https://pypi.org/project/pyewts/1.0.0/)

```powershell
py -3 scripts/bdrc_outline.py MW3PD1288 "nges don phyag rgya chen po'i smon lam"
```

结果优先展示标准化后同名的记录，并保留同名候选、分篇类型、跋文和页码说明。用跋文、作者和篇章位置选定具体版本及篇目，标题相同的条目仍须核对。单卷且坐标齐全时，可将选中候选的 `bdrc_pages_args` 传入 `bdrc_pages.py`，再打开书影核验。缺失、冲突或跨卷坐标保留供复查，按官方目录逐卷定位。 [BDRC 关联数据接口](https://github.com/buda-base/lds-pdi/blob/master/API.md)

## 已知分篇和卷号

```powershell
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --version MW3PD1288 --scan W3PD1288 --volume 20 --expect 642-647
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --image-group I4PD38 --expect 642-647
```

示例是第三世噶玛巴《了义大手印祈愿文》。上述六张书影对应 2013 年版文集第 20 卷印刷页 627–632。印刷页来自原书和书目，扫描图号来自分篇记录及 IIIF 清单。检索别的法本须重新获取对应值。

如果分篇清单不可用，但已从元数据取得某卷的扫描图范围，可以使用官方的 `/v:bdr:<图像组号>::si:<开始>-<结束>/manifest` 入口获取候选页。遇到跨卷、缺页或标签冲突时按源数据逐卷处理，避免推算偏移。 [BUDA 官方 IIIF API](https://github.com/buda-base/buda-iiif-presentation/blob/master/API.md)

## 按请求保存单篇 PDF

用户要求保存为 PDF、已核对对应单篇的图号且原站允许获取这些公开书影时，可在已有命令加 `--pdf <保存路径>`。需要 PyMuPDF 和已经存在的目标文件夹。

```powershell
py -3 scripts/bdrc_pages.py MW3PD1288_8FBDC4 --image-group I4PD38 --expect 642-647 --pdf ./dayin-yuanwen.pdf
```

PDF 按核验图号顺序保存，每张原始书影一页。临时文件会重开检查总页数和页标签，核对后再保存。页面标签显示 BDRC 图号，元数据保留清单网址。保存后给用户图号、印刷页码、来源和文件。扫描图缺失或下载失败时，保留检索结果并说明哪张图未取得。若返回 `identical_image_scan_groups`，按图号复查阅览器。同一图片可能是合法重复页，也可能是源站返回错图。确认前将正文范围标为待核。

用户要求可搜索的藏文 PDF 时，在保存命令末尾加 `--ocr`。随 Skill 提供 Tesseract 藏文模型，识别由 PyMuPDF 在本机运行。返回重开后仍可提取藏文字母的图号，并列出只有书影的页。引文仍以原页为准。没有识别到藏文字母时，可以去掉 `--ocr` 保存图像 PDF。 [Tesseract 藏文数据](https://github.com/tesseract-ocr/tessdata_best/blob/main/bod.traineddata) · [PyMuPDF OCR 文档](https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html)
