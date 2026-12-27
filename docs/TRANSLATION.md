# 译文维护

[项目首页](../README.md) · [构建指南](BUILD.md)

先在私有目录 `translations/source/` 搜索日文，或在 `sol/`、`psp/` 搜索现有译文。复制对应的 `object_id` 即可在同名表格中定位另一版。相同原句在不同场景可能有不同译法，请按编号定位。

| 本地路径 | 编辑内容 | 影响范围 |
|---|---|---|
| `translations/source/*.csv` | 日文原文与原注释，保留作对照 | 全部版本 |
| `translations/sol/*.csv` | `cn_text` 中的精修正文 | 两版 Sol |
| `translations/ruby/localized.csv` | 只记录不同于日文原注释的 `reading` | 仅 Sol 转换注释版 |
| `translations/psp/*.csv` | 保留风格和行内注释，只改明显错词、错字 | 仅 PSP |
| `translations/glossary/` | 已确认术语和用词记录，供人工查阅 | 不自动替换正文 |

每套正文按资源分为 `briefing_nbe`、`loose_olang`、`ohd`、`slot_olang`、`stagedat_olang` 和 `ypk_gtt` 六张表。保留 CSV 的 UTF-8 编码、编号、控制符、变量和换行。`notes` 供编辑备注，不写入游戏。

## 小字注释

Sol 正文用 `<R=词语>` 标出注释位置。按原文顺序保留这些标记。转换版通过 `object_id` 和从 1 开始的 `index` 选取第几处注释；没有差异记录时，自动沿用原文。日文原注释版始终从原文读取注释。PSP 沿用自身的 `<R=词语,注释>` 格式。

## 改稿与出包

一次修改一个对象，编译时会同步到它在资源中的所有位置。218 每版有 35,380 个对象，对应 96,576 个写入位置。请勿直接编辑 `build/` 下生成的 CSV。

修改共用正文后运行 `python tools/build.py --edition sol --edition sol-jp`。只调整转换注释时运行 `python tools/build.py --edition sol`。PSP 使用 `python tools/build.py --edition psp`。每次完整构建都会同步生成对应字库。

已确认的短标签如 VERSUS OPS 菜单项及 NEW 保留英文，说明文字使用中文。相关实机记录见[实机关注点](KNOWN_ISSUES.md)。
