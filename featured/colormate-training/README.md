# ColorMate 语义配色训练

根据文本语义召回配色，归档包含 CLIP 适配和训练脚本。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [scripts/train_lora.py](scripts/train_lora.py) | 样本、投影头、LoRA 构建与评估 |
| [scripts/download_clip.py](scripts/download_clip.py) | 基础权重准备 |
| [TRAINING.md](TRAINING.md) | 训练数据与迁移说明 |

## 一条业务链路

PaletteTextDataset 读取文本与配色样本，CLIP 文本侧结合 LoRA 和 PaletteHead 学习配色表示，evaluate 负责评估。讲解时先看训练输入和向量维度，再看验证切分和保存内容。

## 运行与验证

按训练手册准备基础权重、色板嵌入与训练对，再运行 python scripts/train_lora.py --help 查看参数。数据和权重需另行准备，归档后未重新训练。

## 面试可能会问

**为什么选择 LoRA？**

通过低秩适配限制可训练参数，减轻微调的训练成本。用同一数据切分比较基线和适配模型，才能说明效果。

**如何判断推荐变好？**

在独立验证集看召回排名，并加入同义改写和未见色板。切分时按色板或语义组排查泄漏。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
