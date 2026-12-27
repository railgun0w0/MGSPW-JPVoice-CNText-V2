# 重建 218

[项目首页](../README.md) · [工程目录](PROJECT_LAYOUT.md) · [构建进度](polishing/CURRENT_DELIVERY.md)

三个版本共用 [Build-Release218.py](../tools/Build-Release218.py)。构建需要已有的私有 `REBUILD_218.zip` 或由它提取的输入目录。仓库中的 `work/` 只包含早期翻译模板，无法代替这些输入。

## 环境

218 的构建环境为 Windows、Python 3.9.7、Pillow 9.0.1、fontTools 4.25.0，以及支持 `--zlib --i15 -c` 的 Zopfli 命令行程序。将 Zopfli 加入 PATH，或用 `--zopfli` 指定可执行文件。

在仓库根目录查看选项，或在独立 Python 环境中安装对应版本的依赖。

```powershell
python tools/Build-Release218.py --help
python -m pip install Pillow==9.0.1 fonttools==4.25.0
```

## 首次导入并打包

以下示例假设私有存档放在仓库的上一级目录。首次导入请选择一个新的输入目录。默认依次构建三个版本，输出到 `build/rebuilt_218/完整补丁/`。

```powershell
python -B -X utf8 tools/Build-Release218.py --archive ../REBUILD_218.zip --inputs build/inputs_218 --output build/rebuilt_218
```

首次导入完成后，再次构建时省略 `--archive`。这样会使用当前输入目录内的译文。准备好的输入和生成物请留在本地。

## 单独构建一个版本

```powershell
python -B -X utf8 tools/Build-Release218.py --edition SOL_RUBY_LOCALIZED
```

| 参数值 | 版本 |
|---|---|
| `SOL_RUBY_LOCALIZED` | Sol 转换注释版 |
| `SOL_RUBY_ORIGINAL` | Sol 日文原注释版 |
| `PSP_STANDARD` | PSP 文本精修版 |

可以重复使用 `--edition` 选择多个版本。`--parallel 3` 允许三个版本同时构建，每版的文本任务默认使用两个工作线程。

## 分步构建

| 参数 | 作用 |
|---|---|
| `--step prepare` | 配合 `--archive` 提取原版资源、译文、场景表、字体和安装材料 |
| `--step text` | 构建 14 份 OLANG、主资源 DAT 与 KEY、关卡 PDT 和简报 DAT |
| `--step fonts` | 根据当前译文与场景生成两套字库 |
| `--step package` | 读取同一输出目录已生成的资源，写入完整 ZIP、安装说明、文件清单和字体许可 |
| `--step all` | 默认执行文本、字库和打包。提供存档时先导入输入 |

修改译文后用默认流程同步重建文本与字库。构建不会直接写入 Steam 安装目录。
