# ColorMate 语义配色训练 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [scripts/download_clip.py](scripts/download_clip.py) | 基础权重准备。可从 `main` 开始 |
| [scripts/train_lora.py](scripts/train_lora.py) | 样本、投影头、LoRA 构建与评估。可从 `PaletteTextDataset` 、 `__init__` 、 `__len__` 、 `__getitem__` 开始 |

本页列出 2 个可阅读的项目文件，以及 0 个第三方或生成文件。
