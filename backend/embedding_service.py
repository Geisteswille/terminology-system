"""Multilingual term retrieval framework.

Copyright (c) 2026 Yifan Feng
SPDX-License-Identifier: MIT
"""

import os
from pathlib import Path

_root = Path(__file__).resolve().parent
try:
    from dotenv import load_dotenv

    load_dotenv(_root.parent / ".env", override=True)
except ImportError:
    pass
_hf = (os.getenv("HF_ENDPOINT") or "").strip().rstrip("/")
os.environ["HF_ENDPOINT"] = _hf or "https://hf-mirror.com"

import numpy as np
from huggingface_hub import hf_hub_download, snapshot_download
from sentence_transformers import SentenceTransformer

# aifasthub 对大文件返回 commit-* 伪哈希，导致权重文件落在独立快照目录，
# transformers 从 refs/main 快照加载时会找不到 pytorch_model.bin。
_LARGE_MODEL_FILES = (
    "pytorch_model.bin",
    "tokenizer.json",
    "sentencepiece.bpe.model",
)
_SNAPSHOT_IGNORE_PATTERNS = (
    ".gitattributes",
    "onnx/*",
    "*.onnx",
    "*.onnx_data",
    "imgs/*",
    "*.jpg",
    "*.webp",
    "*.DS_Store",
    "*.md",
    "colbert_linear.pt",
    "sparse_linear.pt",
)


def _resolve_model_path(model_name: str) -> str:
    snapshot_dir = Path(
        snapshot_download(model_name, ignore_patterns=_SNAPSHOT_IGNORE_PATTERNS)
    )
    for filename in _LARGE_MODEL_FILES:
        target = snapshot_dir / filename
        if target.exists():
            continue
        downloaded = Path(hf_hub_download(model_name, filename))
        if downloaded.exists() and not target.exists():
            target.symlink_to(downloaded.resolve())
    return str(snapshot_dir)


class EmbeddingService:
    # ===============================
    # 初始化句向量模型
    # ===============================
    def __init__(self, model_name: str = "BAAI/bge-m3"):
        self.model = SentenceTransformer(_resolve_model_path(model_name))

    # ===============================
    # 将文本列表编码为归一化向量
    # ===============================
    def encode(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype="float32")
