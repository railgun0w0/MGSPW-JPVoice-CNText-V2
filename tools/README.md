# 构建工具

在项目根目录运行 `python tools/build.py`，详细参数见[构建指南](../docs/BUILD.md)。

| 入口或目录 | 职责 |
|---|---|
| [build.py](build.py) | 选择版本并调度各阶段 |
| [settings.py](settings.py) | 定位工程根目录并读取配置 |
| [import_inputs.py](import_inputs.py) | 一次性迁移旧的私有输入目录 |
| [translation](translation/) | 合并原文、正文、注释和布局，生成资源表 |
| [resources](resources/) | 生成日文区的菜单、剧情、简报等资源 |
| [fonts](fonts/) | 选择字符并绘制两套字库 |
| [package](package/) | 写入 ZIP、安装说明、许可和校验清单 |
| [legacy_support](legacy_support/) | 资源构建器仍在调用的原格式辅助模块 |

日常改稿只需维护本地 `translations/`，参见[译文维护](../docs/TRANSLATION.md)。
