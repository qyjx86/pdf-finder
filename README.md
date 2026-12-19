<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.svg">
  <img alt="PDF Finder" src="docs/cover.svg" width="1600">
</picture>

[**下载 · Download 1.1.0**](https://github.com/qyjx86/pdf-finder/releases/tag/v1.1.0)　·　[中文指南](README.zh-CN.md)　·　[English guide](README.en.md)　·　[反馈 · Feedback](https://github.com/qyjx86/pdf-finder/issues/new/choose)

# PDF Finder

在 Codex 里找 PDF、电子书和藏传佛教法本。给个书名、主题、引句或截图，PDF Finder 会追查原件、核对版本，告诉你实际查到了哪一页。

Find PDFs, ebooks and Tibetan Buddhist texts in Codex. Start with a title, topic, quote or screenshot. Get a link to the source, evidence for the edition and the sections checked.

## 快速开始 · Quick start

1. 从[发布页](https://github.com/qyjx86/pdf-finder/releases/tag/v1.1.0)下载并解压 **`pdf-finder.zip`**。中英文共用同一个包。<br>
   Download **`pdf-finder.zip`** from the [release](https://github.com/qyjx86/pdf-finder/releases/tag/v1.1.0) and unzip it. One package supports both languages.
2. 将含有 `SKILL.md` 的整个 `pdf-finder` 文件夹放进下面的技能目录。<br>
   Move the entire `pdf-finder` folder containing `SKILL.md` into your skills directory.
   - Windows　`%USERPROFILE%\.agents\skills\`
   - macOS / Linux　`~/.agents/skills/`
3. 新开一个能联网的 Codex 对话，试试下面任意一句。<br>
   Start a new Codex chat with web access and try either prompt.

> 用 $pdf-finder 找《Think DSP》第一版英文 PDF。用中文回答，给作者发布的链接和核实范围。

> Use $pdf-finder to find the first English edition of Think DSP in PDF. Reply in English with the author's link and the sections you checked.

回答默认跟随对话语言。你可以单独指定文件语言和回答语言。<br>
Replies follow the conversation by default. You can choose the document and reply languages independently.

## 实际检索 · Example results

**[Think DSP](https://greenteapress.com/thinkdsp/thinkdsp.pdf)**<br>
作者发布的英文 PDF 共 153 页。题页标明 1.1.6，抽查了第一章开头和第十一章末尾。<br>
The author's 153-page English PDF identifies version 1.1.6. Checks covered the title page, the start of chapter 1 and the end of chapter 11.

**[索尼 ILCE-7M4 · Sony ILCE-7M4](https://helpguide.sony.net/ilc/2110/v1/zh-cn/print.pdf)**<br>
厂商的简体中文指南共 553 页。核对了型号、附件清单和末页故障说明。<br>
Sony's 553-page Simplified Chinese guide matches the model. Checks included the accessories list and troubleshooting on the last page.

**佛子行三十七颂 · The Thirty-Seven Practices of Bodhisattvas**<br>
Lotsawa House 的[索达吉堪布汉译](https://www.lotsawahouse.org/zh/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas)与[藏文原文](https://www.lotsawahouse.org/bo/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas)可分开对读。本次核对了两种网页正文，未核到合刊 PDF。<br>
Lotsawa House offers separate [Chinese](https://www.lotsawahouse.org/zh/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas) and [Tibetan](https://www.lotsawahouse.org/bo/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas) reading pages. Both web texts were checked. A combined bilingual PDF remains unverified.

## 使用文档 · Documentation

| 简体中文 | English |
| --- | --- |
| [安装与使用](README.zh-CN.md) | [Installation and usage](README.en.md) |
| [通用 PDF 检索](pdf-finder/references/general-pdf.md) | [Finding and checking PDFs](pdf-finder/references/en/general-pdf.md) |
| [藏传佛教法本](pdf-finder/references/dharma.md) | [Tibetan Buddhist texts](pdf-finder/references/en/dharma.md) |
| [法本检索来源](pdf-finder/references/sources.md) | [Buddhist text sources](pdf-finder/references/en/sources.md) |
| [BDRC 书影与藏文识别](pdf-finder/references/bdrc.md) | [BDRC scans and Tibetan OCR](pdf-finder/references/en/bdrc.md) |
| [Exa 补搜](pdf-finder/references/exa.md) | [Optional Exa searches](pdf-finder/references/en/exa.md) |
| [个人收藏与正文检索](pdf-finder/references/library.md) | [Local collections and text search](pdf-finder/references/en/library.md) |
| [离线指令生成器](docs/通用PDF检索设计方案.html) | [Offline prompt builder](docs/demo.en.html) |
| [检索验收用例](tests/search-cases.md) | [Search test cases](tests/search-cases.en.md) |

下载 HTML 文件后用浏览器打开。生成指令时不联网。<br>
Download the HTML file and open it in a browser. The prompt builder runs offline.

## 范围与隐私 · Scope and privacy

可按题名或 DOI 找论文原文。文献综述与论文推荐留给普通对话。Exa 可选，检索范围受来源权限限制。限制传播的法本只提供公开书目与官方申请渠道。<br>
Use a title or DOI to find a paper. Use regular chat for reviews and recommendations. Exa is optional. Access depends on the source. For texts with distribution restrictions, expect public catalog records and official access instructions only.

仅在你要求时收藏。要求“只查收藏”时，脚本只读本地索引与文件。请勿在公开反馈中附上私人资料或带令牌的链接。<br>
Items are cataloged on request. “Search only my collection” limits the scripts to local files and indexes. Keep private materials and tokenized links out of public reports.

## 许可 · License

原创代码、技能说明和文档采用 [Apache 2.0](LICENSE)。随包资源保留各自许可。<br>
Original code, instructions and documentation use [Apache 2.0](LICENSE). Bundled assets retain their own licenses.

[NOTICE](NOTICE) · [第三方资源](pdf-finder/assets/THIRD_PARTY.zh-CN.md) · [Third-party assets](pdf-finder/assets/THIRD_PARTY.md)
