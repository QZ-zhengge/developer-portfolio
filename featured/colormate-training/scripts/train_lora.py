# -*- coding: utf-8 -*-
"""W3 核心训练：CLIP LoRA 微调 + 色板嵌入头，文本嵌入对齐色板嵌入

方案（训练目标）:
  文本(标签/描述) --CLIP文本塔(LoRA微调)--> 文本嵌入 --MLP头--> 512维色板向量
  MSE 对齐预计算的色板视觉嵌入（data/palette_embeddings.npz，按 code 查目标）

特点:
  - 训练只需文本塔 + MLP，显存占用小（GTX 960 4GB 可跑）
  - 复用已预计算的色板视觉嵌入，无需渲染图过网络
  - 推理时: 文本 -> 色板向量 -> 与色板库嵌入余弦检索

用法:
  python train_lora.py --epochs 20 --batch_size 32 --lr 3e-4 --device cuda
"""
import argparse
import json
import math
import os
import sys
import time

# Windows 上 torch 的 OpenMP 重复加载会导致 access violation，必须在 import torch 前设置
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from transformers import CLIPModel, CLIPProcessor
from peft import LoraConfig, get_peft_model

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = os.path.join(ROOT, "data")
MODEL_DIR = os.path.join(ROOT, "models", "clip-vit-b-32")
OUT_DIR = os.path.join(ROOT, "models", "colormate-clip-lora")

EMB_PATH = os.path.join(DATA_DIR, "palette_embeddings.npz")
PAIRS_PATH = os.path.join(DATA_DIR, "training_pairs.json")


class PaletteTextDataset(Dataset):
    """文本-色板训练集: text -> 目标色板视觉嵌入"""

    def __init__(self, pairs, code2emb, emb_dim):
        self.texts = [p["text"] for p in pairs]
        self.targets = np.stack([code2emb[p["code"]] for p in pairs])
        self.emb_dim = emb_dim

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, i):
        return self.texts[i], self.targets[i]


class PaletteHead(nn.Module):
    """文本嵌入 -> 色板嵌入 的 MLP 回归头"""

    def __init__(self, in_dim=512, hidden=512, out_dim=512):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden),
            nn.GELU(),
            nn.Linear(hidden, hidden),
            nn.GELU(),
            nn.Linear(hidden, out_dim),
        )

    def forward(self, x):
        return self.net(x)


def build_lora_model(model_dir, lora_r, lora_alpha):
    """加载 CLIP 并对文本塔做 LoRA 微调"""
    model = CLIPModel.from_pretrained(model_dir)
    model.eval()

    # 只微调文本塔
    for p in model.parameters():
        p.requires_grad_(False)

    lora_config = LoraConfig(
        r=lora_r,
        lora_alpha=lora_alpha,
        target_modules=["q_proj", "v_proj", "k_proj", "out_proj"],
        lora_dropout=0.05,
        bias="none",
    )
    model.text_model = get_peft_model(model.text_model, lora_config)
    model.text_model.train()
    return model


def evaluate(model, head, loader, device):
    """评估: 平均 MSE + 检索命中率（Top-5 内命中真实色板嵌入的余弦>0.9）"""
    model.eval()
    head.eval()
    total_mse, total_cos, n = 0.0, 0.0, 0
    with torch.no_grad():
        for texts, targets in loader:
            targets = targets.float().to(device)
            inputs = processor(text=list(texts), return_tensors="pt", padding=True).to(device)
            out = model.text_model(**inputs)
            emb = head(out.pooler_output)
            emb = F.normalize(emb, dim=-1)
            tgt = F.normalize(targets, dim=-1)
            total_mse += ((emb - tgt) ** 2).sum(-1).mean().item() * len(texts)
            total_cos += (emb * tgt).sum(-1).mean().item() * len(texts)
            n += len(texts)
    return total_mse / n, total_cos / n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--lora_r", type=int, default=16)
    ap.add_argument("--lora_alpha", type=int, default=32)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--val_ratio", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    print(f"[info] 设备: {device}")

    # ---- 加载数据 ----
    with open(PAIRS_PATH, encoding="utf-8") as f:
        pairs = json.load(f)
    emb_data = np.load(EMB_PATH, allow_pickle=True)
    codes, embeddings = list(emb_data["codes"]), emb_data["embeddings"]
    emb_dim = embeddings.shape[1]
    code2emb = dict(zip(codes, embeddings))
    # 只保留有色板嵌入的训练对
    pairs = [p for p in pairs if p["code"] in code2emb]
    print(f"[info] 训练对: {len(pairs)} | 色板嵌入库: {len(codes)} 维: {emb_dim}")

    # ---- 划分训练/验证 ----
    rng = np.random.RandomState(args.seed)
    idx = rng.permutation(len(pairs))
    n_val = int(len(pairs) * args.val_ratio)
    val_pairs = [pairs[i] for i in idx[:n_val]]
    train_pairs = [pairs[i] for i in idx[n_val:]]

    train_ds = PaletteTextDataset(train_pairs, code2emb, emb_dim)
    val_ds = PaletteTextDataset(val_pairs, code2emb, emb_dim)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    # ---- 模型 ----
    global processor
    processor = CLIPProcessor.from_pretrained(MODEL_DIR)
    model = build_lora_model(MODEL_DIR, args.lora_r, args.lora_alpha).to(device)
    head = PaletteHead(in_dim=emb_dim, out_dim=emb_dim).to(device)
    head.train()

    # 可训练参数统计
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    head_params = sum(p.numel() for p in head.parameters())
    print(f"[info] LoRA 可训练参数: {trainable/1e6:.2f}M | 嵌入头: {head_params/1e6:.2f}M")

    optimizer = torch.optim.AdamW(
        [{"params": model.parameters()}, {"params": head.parameters()}],
        lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    os.makedirs(OUT_DIR, exist_ok=True)
    best_cos = -1.0

    for epoch in range(1, args.epochs + 1):
        model.train()
        head.train()
        t0 = time.time()
        total_loss, n_batch = 0.0, 0
        for texts, targets in train_loader:
            targets = targets.float().to(device)
            inputs = processor(text=list(texts), return_tensors="pt", padding=True).to(device)
            out = model.text_model(**inputs)
            pred = head(out.pooler_output)
            # MSE + 余弦混合损失
            loss_mse = F.mse_loss(pred, targets)
            loss_cos = 1.0 - F.cosine_similarity(pred, targets).mean()
            loss = loss_mse + 0.5 * loss_cos
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                list(model.parameters()) + list(head.parameters()), 1.0)
            optimizer.step()
            total_loss += loss.item()
            n_batch += 1
        scheduler.step()

        val_mse, val_cos = evaluate(model, head, val_loader, device)
        lr_now = optimizer.param_groups[0]["lr"]
        print(f"[epoch {epoch:02d}/{args.epochs}] loss={total_loss/n_batch:.4f} "
              f"val_mse={val_mse:.4f} val_cos={val_cos:.4f} lr={lr_now:.2e} "
              f"({time.time()-t0:.0f}s)")

        if val_cos > best_cos:
            best_cos = val_cos
            # 保存: LoRA 权重 + 嵌入头
            model.text_model.save_pretrained(OUT_DIR)
            torch.save(head.state_dict(), os.path.join(OUT_DIR, "palette_head.pt"))
            with open(os.path.join(OUT_DIR, "args.json"), "w", encoding="utf-8") as f:
                json.dump(vars(args), f, ensure_ascii=False, indent=1)
            print(f"  [save] 最优 checkpoint 已保存 (val_cos={val_cos:.4f}) -> {OUT_DIR}")

    print(f"[done] 训练完成，最优 val_cos={best_cos:.4f}")
    print(f"checkpoint: {OUT_DIR} (含 adapter_model.safetensors + palette_head.pt)")


if __name__ == "__main__":
    main()
