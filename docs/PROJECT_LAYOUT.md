# 工程目录

[项目首页](../README.md) · [重建命令](LATEST_PATCH_BUILD.md)

| 位置 | 用途 |
|---|---|
| [tools/Build-Release218.py](../tools/Build-Release218.py) | 三版共用的命令行入口 |
| [tools/release218](../tools/release218/) | 输入导入、资源构建、字库生成和打包 |
| [core](../core/) | 资源格式处理和文本对象定位 |
| [tools/legacy_support](../tools/legacy_support/) | 构建器仍需调用的辅助模块 |
| [work/luna_translation_templates](../work/luna_translation_templates/) | 早期翻译模板，保留作参考 |
| [docs/polishing](polishing/) | 当前版本说明与译文进度 |

## 本地输入

默认输入目录为 `build/inputs_218/`。其中 `mgspw/` 提供原版资源，`jpn_briefing_master.csv` 提供简报主表，`font.otf` 和 `OFL.txt` 提供字体及许可。

每版的子目录包含 `olang.csv`、`ohd/`、`ypk_gtt/`、`briefing/`、`scopes.json` 和 `install.txt`。场景表提供小字库所需的对象编号，字符集合根据对应版本的实际译文重算。每版 507 份编译用 CSV 来自合并整理后的资源表，与审校统计中的 710 份资源口径不同。

## 本地输出

默认输出目录为 `build/rebuilt_218/`。每版有各自的组件、字库、日志和 `package.json`。最终 ZIP 集中放在 `完整补丁/` 下。
