# 和平行者 · 日语语音与简体中文补丁

适用于 Steam 版《METAL GEAR SOLID: PEACE WALKER – Master Collection Version》。当前版本为 **218**，在游戏启动器中选择 Japanese（日本語）。

| 构建参数 | 版本 | 正文与小字注释 |
|---|---|---|
| `sol` | Sol 转换注释版 | 精修正文，解释性注释译成中文，外来语尽量还原原词 |
| `sol-jp` | Sol 日文原注释版 | 同一份 Sol 正文，保留日文注释 |
| `psp` | PSP 文本精修版 | 保留 PSP 译文风格，修正明显错误并沿用原有注释 |

218 根据每版最终译文重绘主字库和小字库。汉字、假名、字母、数字和标点统一使用 Noto Sans SC Bold。

## 从哪里开始

- 已有完整补丁包可查看[选版与安装](docs/polishing/RELEASE_218.md)。
- 修改译文请从本地 `translations/sol/` 或 `translations/psp/` 开始，详见[译文维护](docs/TRANSLATION.md)。
- 备齐本地私有输入后，在项目根目录运行 `python tools/build.py`。完整 ZIP 写入 `dist/218/`。详见[构建指南](docs/BUILD.md)。

公开仓库提供源码、配置和文档。游戏资源、原文、正式译稿、字体文件和成品包保存在本地。仅下载 GitHub 源码无法生成补丁。

[工程结构](docs/ARCHITECTURE.md) · [构建与审校进度](docs/polishing/CURRENT_DELIVERY.md) · [实机关注点](docs/KNOWN_ISSUES.md) · [版本沿革](docs/CHANGELOG.md)
