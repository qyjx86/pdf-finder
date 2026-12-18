# PDF Finder

PDF Finder 是用于查找公开原文的 Codex Skill，支持书籍、论文、课程讲义、手册、标准、报告、图录和藏传佛教法本。可按主题、题名、引句、编号或书单检索，并核对版本、正文页码与获取方式。

查藏汉对照时，会核对两种正文是否覆盖所求篇章，并标明可分开对读的版本和待核书目。详细判定见下方的法本检索规则。

## 安装和使用

从 [最新发布](https://github.com/qyjx86/pdf-finder/releases/latest) 下载并解压 `pdf-finder.zip`，把解压得到的 `pdf-finder` 目录放进 Codex 可发现的技能目录。本项目在 Windows 上使用用户级目录 `%USERPROFILE%\.agents\skills`。在新对话里显式调用。

> 用 $pdf-finder 找三份游戏音效设计的入门资料，中英文都可以。优先公开的完整 PDF，给原站链接，并注明每份资料适合从哪里读起。

通用检索需要对话具备联网能力。法本分篇、书影和本地索引脚本使用 Python 3。生成或查阅本地 OCR 文字层需要 PyMuPDF，详见 [BDRC 单篇定位](pdf-finder/references/bdrc.md) 和 [个人法本索引](pdf-finder/references/library.md)。

Exa 是可选插件。已连接时，Skill 会用它补搜主题、引句、冷门资料和跨语言版本，也接受“用 Exa 深搜”的明确指令。普通题名检索可在找到合适原件后结束。没有 Exa 的会话仍可使用内置搜索和专业库。见 [Exa 补搜规则](pdf-finder/references/exa.md)。

## 文件

- [Skill 入口](pdf-finder/SKILL.md)
- [通用检索规则](pdf-finder/references/general-pdf.md)
- [法本检索规则](pdf-finder/references/dharma.md)
- [交互设计方案](docs/通用PDF检索设计方案.html) 可下载后在浏览器打开。

现有本地旧版曾以 `$dharma-finder` 调用。本仓库的发布版使用 `$pdf-finder`，个人法本索引仍沿用原文件位置。
