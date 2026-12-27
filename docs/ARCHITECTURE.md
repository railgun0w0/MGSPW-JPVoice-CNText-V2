# 工程结构

[项目首页](../README.md) · [构建指南](BUILD.md) · [译文维护](TRANSLATION.md)

## 数据如何进入补丁

1. [译文编译器](../tools/translation/tables.py)按 `object_id` 读取正文与注释，生成每版最终文本。原版布局决定同一对象写到哪些位置。
2. [资源构建器](../tools/resources/text.py)把编译表分别写入 14 份 OLANG、主资源 DAT 与 KEY、关卡 PDT 和简报 DAT。
3. [字库构建器](../tools/fonts/atlas.py)从同一批最终文本收集字符，按界面对象编号补齐小字库场景所需的字符和数字。
4. [打包器](../tools/package/archive.py)组合 20 份资源、说明、字体许可和清单，按版本日期固定 ZIP 条目的时间。

## 公开目录

| 位置 | 用途 |
|---|---|
| [release.json](../release.json) | 版本号、日期和成品命名规则 |
| [config/editions.json](../config/editions.json) | 版本、正文来源和注释策略 |
| [config/fonts.json](../config/fonts.json) | 字体、画布尺寸及字格参数 |
| [config/ui_labels.json](../config/ui_labels.json) | 加载、菜单、HUD、结算及装备界面的小字库对象编号 |
| [config/packaging](../config/packaging/) | 安装说明模板 |
| [core](../core/) | 资源格式及文本对象处理 |
| [tools](../tools/README.md) | 统一入口、迁移和各构建阶段 |
| [docs](./) | 维护说明、进度和版本记录 |

## 仅保存在本地的目录

| 目录 | 内容 | 是否需要备份 |
|---|---|---|
| `translations/` | 原文对照、两套正文、注释差异与术语表 | 需要，尤其是正在编辑的译稿 |
| `inputs/original/` | 原版 `mgspw/` 与 `jpn_briefing_master.csv` | 需要 |
| `inputs/layout/` | 507 张资源位置表，记录各对象的写入位置 | 需要 |
| `inputs/fonts/` | `font.otf` 和 `OFL.txt` | 需要 |
| `build/<版本>/` | 编译表、组件、字库、报告和 `package.json` | 可重新生成 |
| `dist/<版本号>/` | 三版完整 ZIP 与校验清单 | 发布时归档 |

工程通过 [settings.py](../tools/settings.py) 相对自身位置解析目录。构建不读取其他工程、旧的构建结果或 Steam 安装目录。
