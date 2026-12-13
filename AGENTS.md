# PDF Finder 项目约定

本仓库维护 Codex Skill `pdf-finder`。使用与安装说明见 [README](README.md)。

- Skill 源码位于 `pdf-finder/`。通用检索与法本检索规则分别放在该目录的 `references/`。
- 修改调用名或发布入口时，一并核对 Skill 入口、`agents/openai.yaml`、README 和 `docs/` 里的交互设计页。
- 打包时保留顶层 `pdf-finder/` 目录和随附资源的许可文件。发布前检查相对链接和 ZIP 内容，并用 Skill Creator 提供的 `quick_validate.py` 校验该目录。
- 测试下载文件、个人索引数据库和会话日志在发布包之外维护。
