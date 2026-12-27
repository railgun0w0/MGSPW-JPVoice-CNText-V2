# 218 构建工具

从仓库根目录运行 [Build-Release218.py](Build-Release218.py)。首次导入、按版本构建和打包的完整命令见[重建指南](../docs/LATEST_PATCH_BUILD.md)。

| 模块 | 负责内容 |
|---|---|
| [sources.py](release218/sources.py) | 读取私有存档，准备三版独立输入 |
| [text.py](release218/text.py) | 调用文本构建器并合并主资源，按版本处理小字注释 |
| [fonts.py](release218/fonts.py) | 提取字符需求，排布小字库字形 |
| [raster.py](release218/raster.py) | 绘制字形、处理字距并写入字库 |
| [package.py](release218/package.py) | 将 20 份资源和附带说明组装为完整 ZIP |

[工程目录](../docs/PROJECT_LAYOUT.md) · [项目首页](../README.md)
