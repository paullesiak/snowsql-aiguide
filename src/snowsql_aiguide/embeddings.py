from __future__ import annotations

from dataclasses import dataclass

import numpy as np


class EmbeddingProvider:
    def embed_documents(self, texts: list[str]) -> np.ndarray:  # pragma: no cover - interface
        raise NotImplementedError

    def embed_query(self, text: str) -> np.ndarray:  # pragma: no cover - interface
        raise NotImplementedError


@dataclass
class SentenceTransformerProvider(EmbeddingProvider):
    model_name: str

    def __post_init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(self.model_name)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        vectors = self._model.encode(texts, show_progress_bar=True, normalize_embeddings=True)
        return np.asarray(vectors, dtype="float32")

    def embed_query(self, text: str) -> np.ndarray:
        vector = self._model.encode([text], normalize_embeddings=True)[0]
        return np.asarray(vector, dtype="float32")


def get_embedding_provider(name: str, model_name: str) -> EmbeddingProvider | None:
    if name in {"none", "", None}:
        return None
    if name == "sentence-transformers":
        return SentenceTransformerProvider(model_name=model_name)
    raise ValueError(f"Unknown embedding provider: {name}")
