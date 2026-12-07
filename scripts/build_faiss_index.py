#!/usr/bin/env python3
"""Build a small FAISS index from samples/terms.json.

Requires: sentence-transformers, faiss-cpu, numpy
First run downloads BAAI/bge-m3 (large). Set HF_ENDPOINT if needed.

Usage (from repo root):
  python scripts/build_faiss_index.py
  python scripts/build_faiss_index.py --terms samples/terms.json \\
      --index backend/indexes/concept.faiss \\
      --meta backend/indexes/concept_meta.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FAISS index from demo terms JSON")
    parser.add_argument("--terms", default=str(ROOT / "samples" / "terms.json"))
    parser.add_argument("--index", default=str(BACKEND / "indexes" / "concept.faiss"))
    parser.add_argument("--meta", default=str(BACKEND / "indexes" / "concept_meta.json"))
    parser.add_argument("--model", default="BAAI/bge-m3")
    args = parser.parse_args()

    # Prefer project .env if present
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=True)
    except ImportError:
        pass

    terms_path = Path(args.terms)
    rows = json.loads(terms_path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise SystemExit(f"no terms in {terms_path}")

    labels: list[str] = []
    texts: list[str] = []
    for row in rows:
        label = str(row["concept_label"]).strip()
        translations = row.get("translations") or {}
        parts = [label]
        for lang in ("zh", "en", "ar", "ja", "ko", "fr"):
            meaning = translations.get(lang)
            if meaning and str(meaning).strip() and str(meaning).strip() != label:
                parts.append(str(meaning).strip())
        labels.append(label)
        texts.append(" / ".join(parts))

    from embedding_service import EmbeddingService
    from faiss_index import FaissConceptIndex

    print(f"encoding {len(texts)} terms with {args.model} ...")
    emb = EmbeddingService(model_name=args.model)
    vectors = emb.encode(texts)
    dim = int(vectors.shape[1])

    index_path = Path(args.index)
    meta_path = Path(args.meta)
    index_path.parent.mkdir(parents=True, exist_ok=True)

    idx = FaissConceptIndex(dim=dim, index_path=str(index_path), meta_path=str(meta_path))
    idx.build(vectors, labels)
    idx.save()
    print(f"wrote {index_path}")
    print(f"wrote {meta_path}")
    print(f"vectors={vectors.shape[0]} dim={dim}")


if __name__ == "__main__":
    main()
