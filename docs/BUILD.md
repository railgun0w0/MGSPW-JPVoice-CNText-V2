# 构建指南

[项目首页](../README.md) · [工程结构](ARCHITECTURE.md) · [译文维护](TRANSLATION.md)

## 准备环境

218 的重建环境为 Windows、Python 3.9.7、Pillow 9.0.1、fontTools 4.25.0，以及支持 `--zlib --i15 -c` 的 Zopfli 命令行程序。将 Zopfli 加入 PATH，或给构建命令加上 `--zopfli "路径/zopfli.exe"`。在工程根目录执行以下命令。

```powershell
python -m pip install -r requirements.txt
python tools/build.py --help
```

## 准备私有输入

新格式的私有工程存档可解压到空目录直接使用。已有代码时，只需从该存档恢复同级的 `inputs/` 和 `translations/`。不要覆盖后续编辑过的译稿。

仅当手上只有旧工程准备好的 `inputs_218/` 时，才需要在尚无这两个目录的工程中运行一次迁移。

```powershell
python -B -X utf8 tools/import_inputs.py ../inputs_218
```

该命令读取三版 CSV、原版资源、简报主表和字体。术语记录可另行放入 `translations/glossary/`。旧版 `REBUILD_218.zip` 的内部结构不同，只有该旧存档时，可在单独目录按[原工程说明](https://github.com/railgun0w0/MGSPW-JPVoice-CNText-V2/blob/422b9943b7086475cfa604fcdbb8521333a0e24a/docs/LATEST_PATCH_BUILD.md)先提取 `inputs_218/`。日常构建只读取新工程内的文件。

## 生成完整包

以下命令分别构建全部版本、共用 Sol 正文的两个版本、PSP 单版。

```powershell
python tools/build.py
python tools/build.py --edition sol --edition sol-jp
python tools/build.py --edition psp
```

默认按版本顺序构建。`--parallel 3` 同时处理三个版本，`--workers` 控制单版文本任务的并行数，默认值为 2。

每版生成一份独立 ZIP，包含 18 份日文区资源、两份字库、安装说明、文件清单和字体许可。`dist/218/SHA256SUMS.txt` 记录成品校验值。安装操作独立于构建。

## 调试单个阶段

| 参数 | 用途 |
|---|---|
| `--step tables` | 生成 `build/<版本>/tables/`，便于查看展开后的注释和换行 |
| `--step text` | 重新编译表格并构建文本资源 |
| `--step fonts` | 读取当前译文并重绘字库 |
| `--step package` | 直接打包已有文本资源和字库 |
| `--step all` | 默认流程，依次构建文本、字库及成品 |

改动译文后请使用默认流程，让正文与字库保持同步。`build/` 可随时重新生成，`dist/` 存放交付物。
