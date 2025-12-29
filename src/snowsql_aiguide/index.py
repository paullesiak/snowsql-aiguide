from __future__ import annotations

import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from .config import IndexConfig
from .embeddings import get_embedding_provider
from .utils import tokenize


def _tokenize_text(text: str) -> list[str]:
    """Wrapper for tokenize to work with ProcessPoolExecutor."""
    return tokenize(text)


@dataclass
class DocIndex:
    docs: list[dict[str, Any]]
    bm25: BM25Okapi | None
    embeddings: np.ndarray | None
    embedding_ids: list[str]
    embedding_provider: str | None = None
    embedding_model: str | None = None
    _provider_cache: Any | None = None

    def search(self, query: str, k: int = 5, mode: str = "hybrid") -> list[dict[str, Any]]:
        scores = None
        if self.bm25 and mode in {"lexical", "hybrid"}:
            tokens = tokenize(query)
            scores = np.array(self.bm25.get_scores(tokens), dtype="float32")
        semantic_scores = None
        if self.embeddings is not None and mode in {"semantic", "hybrid"}:
            try:
                query_vec = self._embed_query(query)
                semantic_scores = np.dot(self.embeddings, query_vec)
            except Exception as e:
                print(f"[warning] semantic search failed: {e}", file=sys.stderr)
                semantic_scores = None

        if scores is None and semantic_scores is None:
            return []

        final_scores = None
        if scores is None:
            final_scores = semantic_scores
        elif semantic_scores is None:
            final_scores = scores
        else:
            bm25_norm = _normalize(scores)
            sem_norm = _normalize(semantic_scores)
            final_scores = 0.6 * bm25_norm + 0.4 * sem_norm

        if final_scores is None:
            return []

        top_indices = np.argsort(final_scores)[::-1][:k]
        results = []
        for idx in top_indices:
            doc = self.docs[int(idx)]
            results.append(
                {
                    "id": doc.get("id"),
                    "url": doc.get("url"),
                    "title": doc.get("title"),
                    "section": doc.get("section"),
                    "breadcrumbs": doc.get("breadcrumbs"),
                    "snippet": _snippet(doc.get("text", "")),
                    "edition_tags": doc.get("edition_tags", []),
                    "updated_at": doc.get("updated_at"),
                    "score": float(final_scores[int(idx)]),
                }
            )
        return results

    def _embed_query(self, query: str) -> np.ndarray:
        if not self.embedding_provider or not self.embedding_model:
            raise RuntimeError("Embedding metadata missing; rebuild index with embeddings enabled")
        if self._provider_cache is None:
            self._provider_cache = get_embedding_provider(self.embedding_provider, self.embedding_model)
        provider = self._provider_cache
        if provider is None:
            raise RuntimeError("Embedding provider not available")
        return provider.embed_query(query)


def _normalize(scores: np.ndarray) -> np.ndarray:
    max_score = float(np.max(scores)) if scores.size else 1.0
    if max_score <= 0:
        return scores
    return scores / max_score


def _snippet(text: str, max_chars: int = 400) -> str:
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def load_docs(path: Path) -> list[dict[str, Any]]:
    docs = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            docs.append(json.loads(line))
    return docs


def build_index(config: IndexConfig, max_workers: int | None = None) -> None:
    docs = load_docs(config.docs_path)
    if not docs:
        raise ValueError("No documents found to index")

    config.index_dir.mkdir(parents=True, exist_ok=True)
    docs_out = config.index_dir / "docs.jsonl"
    docs_out.write_text("".join(json.dumps(doc, ensure_ascii=True) + "\n" for doc in docs), encoding="utf-8")

    if max_workers is None:
        max_workers = min(os.cpu_count() or 4, 8)

    texts = [doc.get("text", "") for doc in docs]
    print(f"[index] tokenizing {len(texts)} documents with {max_workers} workers...")

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        tokenized = list(executor.map(_tokenize_text, texts, chunksize=100))

    print("[index] building BM25 index...")
    bm25 = BM25Okapi(tokenized)
    with (config.index_dir / "bm25.pkl").open("wb") as handle:
        pickle.dump(bm25, handle)

    meta: dict[str, str | None] = {
        "embedding_provider": None,
        "embedding_model": None,
    }

    provider = get_embedding_provider(config.embedding_provider, config.embedding_model)
    if provider:
        print(f"[index] computing embeddings for {len(texts)} documents...")
        embeddings = provider.embed_documents(texts)
        np.save(config.index_dir / "embeddings.npy", embeddings)
        (config.index_dir / "embedding_ids.json").write_text(
            json.dumps([doc.get("id") for doc in docs], ensure_ascii=True),
            encoding="utf-8",
        )
        meta["embedding_provider"] = config.embedding_provider
        meta["embedding_model"] = config.embedding_model

    (config.index_dir / "index_meta.json").write_text(json.dumps(meta, ensure_ascii=True), encoding="utf-8")


def load_index(index_dir: Path) -> DocIndex:
    docs_path = index_dir / "docs.jsonl"
    docs = load_docs(docs_path)

    bm25 = None
    bm25_path = index_dir / "bm25.pkl"
    if bm25_path.exists():
        with bm25_path.open("rb") as handle:
            bm25 = pickle.load(handle)

    embeddings = None
    ids = []
    embedding_provider = None
    embedding_model = None
    embeddings_path = index_dir / "embeddings.npy"
    if embeddings_path.exists():
        embeddings = np.load(embeddings_path)
        ids_path = index_dir / "embedding_ids.json"
        if ids_path.exists():
            ids = json.loads(ids_path.read_text(encoding="utf-8"))
    meta_path = index_dir / "index_meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        embedding_provider = meta.get("embedding_provider")
        embedding_model = meta.get("embedding_model")
    return DocIndex(
        docs=docs,
        bm25=bm25,
        embeddings=embeddings,
        embedding_ids=ids,
        embedding_provider=embedding_provider,
        embedding_model=embedding_model,
    )
