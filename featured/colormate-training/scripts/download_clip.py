# -*- coding: utf-8 -*-
"""用 requests 直连 hf-mirror 下载 CLIP ViT-B/32 权重（绕过 huggingface_hub 库）"""
import os
import sys
import requests

MIRROR = "https://hf-mirror.com"
REPO = "openai/clip-vit-base-patch32"
FILES = [
    "config.json", "pytorch_model.bin", "merges.txt",
    "preprocessor_config.json", "special_tokens_map.json",
    "tokenizer.json", "tokenizer_config.json", "vocab.json",
]

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MODEL_DIR = os.path.join(ROOT, "models", "clip-vit-b-32")


def main():
    os.makedirs(MODEL_DIR, exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0"}
    total_mb = 0.0
    for fname in FILES:
        url = f"{MIRROR}/{REPO}/resolve/main/{fname}"
        dest = os.path.join(MODEL_DIR, fname)
        print(f"[下载] {fname} ...", end=" ", flush=True)
        try:
            with requests.get(url, headers=headers, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        if chunk:
                            f.write(chunk)
            size = os.path.getsize(dest) / 1024 / 1024
            total_mb += size
            print(f"{size:.1f} MB")
        except Exception as e:
            print(f"失败: {e}")
            return 1
    print(f"[done] 全部下载完成，共 {total_mb:.1f} MB -> {MODEL_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
