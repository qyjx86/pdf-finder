# 个人文献索引

[English](en/library.md)

用于用户明确要求收藏或查找的文献。法本继续使用 `Documents/Codex/dharma-library.sqlite3`。普通书籍、论文、手册等在子命令前加 `--collection pdf`，使用同目录的 `pdf-library.sqlite3`。用户指定索引则在子命令前传 `--catalog <SQLite文件路径>`。默认路径在首次收藏时创建。普通网页检索和只读查找不写入。索引保存书目与本地路径。

## 收藏版本

使用已核实的稳定公开发布页。不要将临时签名、登录凭据、私人分享链接传给命令行，或复制到题名、别名等字段。只有临时链接时，先查公开来源，也可只登记已保存的本地文件。

脚本会拒绝含常见令牌和签名参数的来源。旧记录命中规则时，查询输出隐藏网址并标记 `source_hidden`，不会自动清理数据库或备份。更新这样的记录时，用 `add --id <记录ID> --source "<已核公开发布页>"` 替换旧入口。

为用户选中的每个译本、编订本或印本各记一条。至少要有标题及已核来源链接或已经存在的本地文件。有证据时一并记录卷页、文集分篇号、译本信息和常用异名。索引工作不移动原 PDF，也不自动扫描目录。

```powershell
py -3 scripts/library.py add --title "了义大手印祈愿文" --author "第三世噶玛巴让炯多杰" --tradition "噶玛噶举" --edition "历代噶玛巴文集 2013 年版" --language "藏文" --location "第20卷 627–632页，MW3PD1288_8FBDC4" --source "https://iiifpres.bdrc.io/wv:bdr:MW3PD1288_8FBDC4::bdr:I4PD38/manifest" --alias "大手印愿文" --alias "nges don phyag rgya chen po'i smon lam"
```

关联本地 PDF 时加 `--file "<已存在的本地文件>"`。有 PyMuPDF 时，新增或替换 PDF 关联前会检查实际格式、密码锁定、解析状态及抽样页。检查失败时保留旧记录。没有解析器时，只检查 PDF 文件头并返回 `pdf_check: parser_unavailable`，正文仍待核验。仅登记来源网址或其他电子书格式可继续使用。

PDF 是合集时，每篇加核过的 `--pages FIRST LAST`，用从 1 开始的 PDF 阅读器页码。登记页码需要 PyMuPDF 核对范围。印刷卷页、分篇号写进 `--location`。普通文献可记录 `--kind` 和 `--identifier`，有署名译者时加 `--translator`。经来源核实的异名用多个 `--alias` 登记。

同一来源或文件、相同题名及定位且版本字段兼容时，可合并一致的记录。从同一发布页为旧书目补文件时，提供已核的版次或标识符，以及已有记录注明的作者、译者、传承和语言等版本信息。证据不足或有多条可能匹配时，先核对题页，再用 `add --id <记录ID> --file "<已核文件>"` 关联同一版本。作者、传承或版次不同的资料各自登记。`add --id 3 --source "<已核来源>"` 可只补链接。旧记录可直接读取。`pdf_check` 记录最近一次关联文件时的检查结果。

## 找回收藏

```powershell
py -3 scripts/library.py search "噶举 大手印"
py -3 scripts/library.py search "nges don"
```

可搜题名、异名、作者、传承、卷页或版本说明。用空格输入多个关键词时，每个词都要出现。查无结果时可换简繁、藏题、Wylie 或登记过的别称。无需关键词时列出最近更新的记录。索引查的是已登记的书目信息。命中后报告索引里记载的版本，文件已移动或缺失时仍可给原来源入口。

优先使用 `exact_title` 或 `title_words` 命中。`normalized_metadata` 是忽略空白和标点的宽松候选。含 Wylie 撇号或音节差异时核对显示的原题。查普通文献示例为 `py -3 scripts/library.py --collection pdf search "Python"`。

## 在已收藏的 PDF 里找原句

用 `passage` 查索引条目关联的本地 PDF。需要 PyMuPDF。`--within` 按题名、异名、作者或传承筛选候选。已知要查哪一版时，先用 `search` 确认记录，再用 `passage "<引句>" --id <记录ID>` 精确限定。逐页匹配时保留拉丁词边界以及纯数字查询的小数点和数字边界。中文和藏文引句可跨行查找。结果返回片段、PDF 阅读器页码、可用页标签及实际查过的范围。

```powershell
py -3 scripts/library.py passage "ངེས་དོན་ཕྱག་རྒྱ་ཆེན་པོའི་སྨོན་ལམ" --within "大手印"
```

页码从 PDF 第一页算起。另有 PDF 页标签时一起给出。同一文件的同一页只返回一次。`recorded_page_range` 表示文件内容与登记时一致，页码落在 `entries` 中各条目的登记范围内。文件发生变化时报告 `pdf_changed`，旧库缺少内容摘要时报告 `legacy_page_range_unverified`。这两种情况下只按文件提示命中位置，核对原页后可用 `add --id <记录ID> --pages FIRST LAST` 重新登记。更换文件时也可以同时提供新页码。

`file_only` 命中返回文件、页码和 `unscoped_entry_ids`。打开原页核对篇名和印刷页码后再引用。纯书影、文件失效或只登记链接的条目保留说明。没有匹配时说明实际查过的文件和页数。跨页句可分前后两段查找。结果默认最多 20 页，可用 `--limit` 调整。

### 藏文旧扫描件

已收藏的本地 PDF 缺少藏文文字层时，可在用户要求搜扫描件的场景给 `passage` 加 `--ocr`。程序先查现有文字，再用随 Skill 安装的本机模型识别缺少藏文字母的页。用 `--within` 限定版本可减少等待。查询不写回 PDF 或索引。报告实际读过的页和尝试识别的页数。OCR 命中的片段仍须核对原页。

怀疑旧 OCR 或页眉掩盖了正文扫描图时，改用 `--force-ocr` 搜索现有文字层未命中的页。先用 `--within` 缩小范围。识别可能有漏字，引用以原页为准。

```powershell
py -3 scripts/library.py passage "ངེས་དོན་" --within "大手印" --ocr
```
