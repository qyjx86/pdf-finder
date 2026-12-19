<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.svg">
  <img alt="PDF Finder" src="docs/cover.svg" width="1600">
</picture>

[双语首页](README.md) · [English](README.en.md)　｜　[下载 PDF Finder 1.1.0](https://github.com/qyjx86/pdf-finder/releases/tag/v1.1.0) · [检索示例](#三次实际检索) · [许可证](LICENSE)

# PDF Finder 中文使用指南

在 Codex 里找 PDF、电子书和藏传佛教法本。**从搜索结果追到原件，核对你指定的版本，告诉你正文实际读到了哪里。**

可以给书名、主题、截图、引句、型号、DOI 或一整张书单。只找到试读、网页或借阅入口时，结果会标明限制。指定论文可以找原文，论文推荐和文献综述留给普通对话。

检索范围取决于可用的搜索服务和原站权限，无法保证找到每一份资料。遇到明确限制传播的法本，只提供公开书目与官方申请渠道。

## 一分钟上手

1. 从[最新发布](https://github.com/qyjx86/pdf-finder/releases/latest) 下载 **`pdf-finder.zip`** 并解压。已有 `$dharma-finder` 且想保留旧命令时，改选 `dharma-finder.zip`。两个包选一个即可。
2. 把含有 `SKILL.md` 的整个 `pdf-finder` 文件夹放进技能目录。Windows 用 `%USERPROFILE%\.agents\skills\`，macOS 和 Linux 用 `~/.agents/skills/`。最终目录应为 `skills/pdf-finder/SKILL.md`。
3. 打开能联网的新 Codex 对话，试试这句。

```text
用 $pdf-finder 找 Allen B. Downey 发布的《Think DSP》第一版英文 PDF，给我原站链接和核实范围。
```

**想严格限定格式？** 说“只要第三版完整 PDF”，同版网页不会计入结果。说“第三版，优先 PDF”，找不到文件时也可以拿到同版在线正文。

## 回答语言和资料语言

默认跟随对话语言回答。只指定文件语言时，回答语言不变。书名、作者、译者和编号保留原文，必要时补充译名。追问时只修改你明确更改的条件。

> 用中文回答。只要索尼 ILCE-7M4 的英文完整手册 PDF，给我原站入口。

接着说“再找日文版”，仍会核对同一型号、完整手册及 PDF 格式。如果改说“用英文回答”，只切换回答语言。只有书名或 DOI 时会参考上文，避免把标题的语言当成你要求的版本。

## 三次实际检索

以下是检索时的抽查结果，原站文件可能更新。页数按 PDF 阅读器显示。

### 教材 · 作者发布的是哪一版？

> 找《Think DSP》第一版英文 PDF，要作者发布的。

[打开 Green Tea Press 原件](https://greenteapress.com/thinkdsp/thinkdsp.pdf) · 153 页。题页标明 Allen B. Downey 和版本号 1.1.6。抽查了第一章开头和第十一章末尾。

### 设备手册 · 型号和语言都要对

> 找索尼 ILCE-7M4 的简体中文帮助指南，想查随附配件和故障排查。

[打开索尼中文指南](https://helpguide.sony.net/ilc/2110/v1/zh-cn/print.pdf) · 553 页。首页核到 ILCE-7M4（α7 IV），正文核到附件清单及末页故障说明。

### 藏传佛教法本 · 核对汉译与藏文原文

> 帮我找索达吉堪布译的《佛子行三十七颂》，想和藏文原文对读。

Lotsawa House 提供[汉译](https://www.lotsawahouse.org/zh/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas)和[藏文原文](https://www.lotsawahouse.org/bo/tibetan-masters/gyalse-thogme-zangpo/37-practices-all-bodhisattvas)两个独立页面。汉译核到译者署名和第 37 颂，藏文核到文末题记。两页都列有 PDF 选项，本次核对的是网页正文。

## 按需启用

| 想做什么 | 需要什么 |
| --- | --- |
| 查公开原文、核对版次 | Codex 对话可联网即可。需要跨语言或扩大检索时，可选用 [Exa](pdf-finder/references/exa.md)。 |
| 管理收藏、定位藏文文集分篇 | Python 3.9 或以上。见[个人文献索引](pdf-finder/references/library.md)和 [BDRC 定位](pdf-finder/references/bdrc.md)。 |
| 用随包脚本检查 PDF、搜索本地正文、导出书影或做藏文 OCR | 另装 [PyMuPDF](https://pypi.org/project/PyMuPDF/)。在所用虚拟环境运行 `python -m pip install pymupdf`。 |

Windows 本地验收使用 Python 3.14 和 [PyMuPDF 2.1](https://pypi.org/project/PyMuPDF/2.1/)，该版要求 Python 3.11 或以上。macOS 和 Linux 可把脚本示例中的 `py -3` 换成对应环境的 `python3`。藏文 OCR 用于定位，引用时请对照书影。

## 收藏与隐私

说“只查我的收藏”时，脚本只读取本地索引和文件。允许联网补查时，仅向搜索服务提供必要的公开线索，例如书名、作者或型号。

明确要求收藏才写入索引。默认在主目录的 `Documents/Codex` 保存题名、来源、文件路径和核过的页码。普通文献用 `pdf-library.sqlite3`，法本用 `dharma-library.sqlite3`。新旧命令共用这些索引。备份后移除相应数据库即可清空记录，原 PDF 单独存放。

收藏请用稳定的公开发布页。脚本会拒绝含常见令牌或签名参数的网址，并在查询时隐藏命中规则的旧链接。规则无法识别所有私密链接，也不会自动清理旧数据库。提交公开问题时，请隐去私人书目、本机路径和访问凭据。

遇到安装问题、漏查或版本错误，可[提交反馈](https://github.com/qyjx86/pdf-finder/issues/new/choose)。用公开示例说明预期和实际结果即可。

## 文档与验证

[通用检索](pdf-finder/references/general-pdf.md) · [法本检索](pdf-finder/references/dharma.md) · [检索来源](pdf-finder/references/sources.md) · [交互演示](docs/通用PDF检索设计方案.html)（下载后用浏览器打开） · [联网验收用例](tests/search-cases.md)

在仓库根目录运行 `python -m unittest discover -s tests -v`。未安装 PyMuPDF 时，依赖它的测试会跳过。用 `python tools/package.py dist` 构建两个 ZIP。新增随包文件时同步更新脚本的 `RELEASE_FILES` 清单。

## 许可证

原创代码、技能说明和文档采用 [Apache License 2.0](LICENSE)，见 [NOTICE](NOTICE)。[随包第三方资源](pdf-finder/assets/THIRD_PARTY.zh-CN.md)和另行安装的 [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) 各自适用其许可。
