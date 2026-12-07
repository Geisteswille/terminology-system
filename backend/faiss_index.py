"""Multilingual term retrieval framework.

Copyright (c) 2026 Yifan Feng
SPDX-License-Identifier: MIT
"""

import faiss
import json
import os
import numpy as np

class FaissConceptIndex:
    # ===============================
    # 初始化 FAISS 索引封装对象
    # ===============================
    def __init__(self, dim: int, index_path: str, meta_path: str):
        self.dim = dim
        self.index_path = index_path
        self.meta_path = meta_path
        self.index = None  # faiss.Index
        self.id2label: dict[int, str] = {}

    # ===============================
    # 根据向量和标签构建内积索引
    # ===============================
    def build(self, vectors: np.ndarray, labels: list[str]) -> None:
        assert vectors.dtype == np.float32
        assert vectors.ndim == 2 and vectors.shape[1] == self.dim
        assert len(labels) == vectors.shape[0]

        idx = faiss.IndexFlatIP(self.dim)
        idx.add(vectors)

        self.index = idx
        self.id2label = {i: labels[i] for i in range(len(labels))}

    # ===============================
    # 保存 FAISS 索引和标签元数据
    # ===============================
    def save(self) -> None:
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(self.id2label, f, ensure_ascii=False)

    # ===============================
    # 加载 FAISS 索引和标签元数据
    # ===============================
    def load(self) -> None:
        self.index = faiss.read_index(self.index_path)
        with open(self.meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.id2label = {int(k): v for k, v in data.items()}

    # ===============================
    # 检索最相近的概念候选
    # ===============================
    def search(self, q_vec: np.ndarray, top_k: int = 5) -> list[tuple[str, float]]:
        scores, ids = self.index.search(q_vec, top_k)
        ids = ids[0].tolist()
        scores = scores[0].tolist()

        out = []
        for i, s in zip(ids, scores):
            if i == -1:
                continue
            out.append((self.id2label[i], float(s)))
        return out
