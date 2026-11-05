# 训练迁移手册（GTX 960 4GB 电脑 · Windows PowerShell 版）

训练任务在另一台带 GTX 960（4GB 显存）的电脑上完成。本文档全部命令均在 **Windows PowerShell** 中执行（开始菜单搜 PowerShell 打开即可，不要用 cmd）。

> 若运行 `.\venv_train\Scripts\Activate.ps1` 提示"禁止运行脚本"，见【第二节开头】的解决办法。

## 一、需要拷贝的文件

把 `colormate_train_package.zip`（401 MB）拷到目标电脑，解压后得到如下结构（只需保证以下内容存在）：

```
语义驱动配色推荐系统/
├── data/
│   ├── colorhunt_palettes.json      # 色板库（4,085 套）
│   ├── training_pairs.json          # 训练对（69,282 条）
│   └── palette_embeddings.npz       # 色板视觉嵌入（512 维，已预计算）
├── models/
│   └── clip-vit-b-32/               # CLIP 预训练权重（580 MB）
└── scripts/
    ├── train_lora.py                # 训练脚本（核心）
    ├── download_clip.py             # 权重下载（备用）
    └── baseline_retrieval.py        # 基线检索（可选参考）
```

> 注：`data/palette_images/`（4,085 张渲染图）本训练方案用不到，无需拷贝。
> 若用 U 盘/网盘传输，`palette_embeddings.npz`（约 8 MB）和 `clip-vit-b-32`（580 MB）是最大的两个文件。

## 二、环境安装（GTX 960 关键注意）

**重要：GTX 960 是 Maxwell 架构（计算能力 5.2），必须装 torch 2.0~2.4 + CUDA 11.8 版本。**
torch 2.5+ 的 CUDA 12 wheels 已移除 Maxwell 支持，装了会报"no kernel image is available"。

### 0. 先解决"禁止运行脚本"（如未报错可跳过）

PowerShell 默认执行策略 Restricted，会禁止运行 `.ps1` 激活脚本。二选一：

- **方式 A（推荐）：放开执行策略**，在 PowerShell 中执行一次：
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
  ```

- **方式 B（不激活，最省事）**：全程不用 activate，直接用 venv 里的 python 完整路径
  `venv_train\Scripts\python.exe`（下文所有 `python` 换成这个路径即可）。

### 1. 确认显卡驱动版本（建议 470+）

```powershell
nvidia-smi
```

### 2. 创建虚拟环境（Python 3.10 最稳，3.11 也行）

```powershell
cd D:\训练包解压后的目录\语义驱动配色推荐系统
python -m venv venv_train
```

激活环境（方式 A 已放开执行策略后）：

```powershell
.\venv_train\Scripts\Activate.ps1
```

如果不想激活，就用方式 B：直接把下面所有 `python` 换成 `venv_train\Scripts\python.exe`。

### 3. 安装 PyTorch 2.1.2 + CUDA 11.8（含 Maxwell 支持）

```powershell
python -m pip install torch==2.1.2 torchvision==0.16.2 --index-url https://download.pytorch.org/whl/cu118
```

> 官方源慢的话用清华镜像：
> ```powershell
> python -m pip install torch==2.1.2 torchvision==0.16.2 --index-url https://mirrors.tuna.tsinghua.edu.cn/pytorch-wheels/cu118
> ```

### 4. 安装其余依赖（国内用清华镜像加速）

```powershell
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple transformers peft numpy
```

### 5. 验证 GPU 可用

```powershell
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

应输出：`True NVIDIA GeForce GTX 960`（如果显示 False，说明 torch 版本装错或驱动太旧）

## 三、运行训练

在项目根目录（含 scripts/、data/、models/ 的那层）执行。**PowerShell 里设置环境变量的语法**：

```powershell
$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:OMP_NUM_THREADS = "2"
python scripts\train_lora.py --epochs 20 --batch_size 32 --lr 3e-4 --lora_r 16 --device cuda
```

> **必须设置这两个环境变量**：Windows 上 torch 的 OpenMP 运行时重复加载会导致
> access violation（segfault）崩溃。**每次新开 PowerShell 窗口都要重新执行上面两行 `$env:` 设置**。
> 也可以一次性写入当前用户环境（永久生效，只执行一次）：
> ```powershell
> [Environment]::SetEnvironmentVariable("KMP_DUPLICATE_LIB_OK", "TRUE", "User")
> [Environment]::SetEnvironmentVariable("OMP_NUM_THREADS", "2", "User")
> ```
> 设置后**重开一个 PowerShell 窗口**再跑训练。

参数说明：

| 参数 | 默认 | 说明 |
|------|------|------|
| --epochs | 20 | 训练轮数，20 轮预计 10-20 分钟 |
| --batch_size | 32 | 显存不够（OOM）就降到 16 或 8 |
| --lr | 3e-4 | 学习率 |
| --lora_r | 16 | LoRA 秩，8 更省显存 |
| --device | cuda | 自动检测，无 GPU 会回退 cpu |

### 显存占用预期

- 文本塔 LoRA 微调 + MLP 回归头，batch 32 时显存约 1.5-2.5 GB，4GB 完全够
- 若报 OOM（out of memory）：`--batch_size 8` 即可

### 输出

训练完成后模型保存在 `models\colormate-clip-lora\`：
- `adapter_model.safetensors` —— LoRA 适配器权重
- `palette_head.pt` —— 色板嵌入头
- `args.json` —— 训练参数记录

日志里关注 `val_cos`（验证集余弦相似度，越高越好）。冻结 CLIP 基线的 val_cos 大约在 0.1-0.3 区间，微调后应显著提升，这就是消融对比的证据。

## 四、训练完后需要拷回的文件

```
models\colormate-clip-lora\   （整个文件夹，约 30 MB）
```

拷回原电脑放入 `语义驱动配色推荐系统\models\colormate-clip-lora\`，后续 Web 系统推理和消融评估都从这里加载。

## 五、常见问题

| 问题 | 解决 |
|------|------|
| 提示"禁止运行脚本" | 执行 `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force`，或不用激活、直接用 `venv_train\Scripts\python.exe` |
| torch 报 no kernel image / CUDA error | 装的是新 torch，按上文装 torch 2.1.2 cu118 |
| 训练崩（access violation） | 没设置环境变量，重开窗口后先执行两行 `$env:` 设置 |
| out of memory | --batch_size 降到 8 |
| 下载依赖超时 | 清华镜像 `-i https://pypi.tuna.tsinghua.edu.cn/simple` |
| pip 提示不是内部命令 | 用 `python -m pip` 代替 `pip` |
| 想验证模型效果 | 训练完跑 `scripts\evaluate.py --checkpoint models\colormate-clip-lora`（拷回后） |
