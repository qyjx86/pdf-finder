# PDF Finder

PDF Finder 帮你查找 PDF、电子书和藏传佛教法本。可用主题、题名、引句、编号或书单查教材、讲义、手册、标准、报告、图录及论文原文。结果会标明版本、正文核实范围和获取入口。

查藏汉对照时，会核对两种正文是否覆盖所求篇章，并标明可分开对读的版本和待核书目。详细判定见下方的法本检索规则。

## 安装和使用

1. 从 [当前发布](https://github.com/qyjx86/pdf-finder/releases/latest) 下载并解压 `pdf-finder.zip`。
2. 把解出的 `pdf-finder` 目录放进 Windows 的 `%USERPROFILE%\.agents\skills` 或 macOS、Linux 的 `~/.agents/skills`。确认 `SKILL.md` 在 `pdf-finder` 目录的第一层。
3. 在新的 Codex 对话里试用。

> 用 $pdf-finder 找 Allen B. Downey 发布的《Think DSP》第一版英文 PDF，给原站入口和核实范围。

结果示例为《Think DSP》第一版 1.1.6，153 页。给出原件入口，并注明核到题页、第一章开头和第十一章末尾。只有试读时，结果会写明可读页段及仍缺内容。 [作者发布的 PDF](https://greenteapress.com/thinkdsp/thinkdsp.pdf)

可以用题名或 DOI 查论文的指定版本。只问研究现状、论文推荐或综述时，直接在普通对话里提问。

“第三版，优先 PDF”允许提供同版在线正文。“只要第三版完整 PDF”会继续查同版文件，并说明仍未核实的缺口。

在线检索需要当前对话可联网。书目索引和 BDRC 定位脚本支持 Python 3.9 以上。检查 PDF、导出书影、藏文 OCR 和本地正文搜索使用另行安装的 PyMuPDF。可在虚拟环境中运行 `python -m pip install pymupdf`。当前 Windows 验收使用 Python 3.14 和 PyMuPDF 2.1，后者要求 Python 3.11 以上。Windows 示例中的 `py -3` 在 macOS 和 Linux 上可换成同一环境的 `python3`。 [BDRC 单篇定位](pdf-finder/references/bdrc.md) · [PyMuPDF 2.1](https://pypi.org/project/PyMuPDF/2.1/) · [PyMuPDF 许可说明](https://pymupdf.readthedocs.io/en/latest/about.html)

Exa 可用于补查缺项、找跨语言版本和扩大覆盖范围。用户可以指定使用 Exa。找到符合要求的原件后即可交付。没有 Exa 的会话仍可使用内置搜索和专业库。见 [Exa 补搜规则](pdf-finder/references/exa.md)。

## 文件

- [Skill 入口](pdf-finder/SKILL.md)
- [通用检索规则](pdf-finder/references/general-pdf.md)
- [法本检索规则](pdf-finder/references/dharma.md)
- [交互设计方案](docs/通用PDF检索设计方案.html) 可下载后在浏览器打开。

## 收藏和隐私

明确说“收藏这份资料”才写入索引。索引保存题名、来源、文件路径和核过的页码，下载的 PDF 独立存放。默认索引在用户主目录的 `Documents/Codex`，法本用 `dharma-library.sqlite3`，普通文献用 `pdf-library.sqlite3`。早期安装的 `$dharma-finder` 可用兼容包升级，两个入口共用这些索引。备份并移除相应的 SQLite 文件可清空收藏记录，PDF 文件可另行管理。

只查收藏时由本地脚本读取索引和 PDF。允许在线补搜时仅提交必要的公开线索，例如题名、作者或型号。 [个人文献索引](pdf-finder/references/library.md)

## 验证

在仓库根目录运行 `python -m unittest discover -s tests -v`。安装 PyMuPDF 可运行合成 PDF 回归。联网用例见[检索验收](tests/search-cases.md)。发布打包可运行 `python tools/package.py <输出目录>`。新增随包文件时同步更新脚本的 `RELEASE_FILES` 清单。第三方资源的许可范围见[资源清单](pdf-finder/assets/THIRD_PARTY.md)。

## Quick start

Unzip the release into your Codex skills directory and call `$pdf-finder` in a new chat. Ask for a document, edition, quote, or subject and specify the language, format, and access requirements. The skill checks the edition, document coverage, and access link. Exa is optional.

## 许可证 / License

PDF Finder 的原创代码、技能说明和文档采用 [Apache License 2.0](LICENSE)。著作权声明见 [NOTICE](NOTICE)。随包第三方资源沿用各自的许可和署名，见[第三方资源清单](pdf-finder/assets/THIRD_PARTY.md)。

The project's original code, skill instructions, and documentation are licensed under [Apache License 2.0](LICENSE). Bundled third-party assets retain their respective licenses and notices.
