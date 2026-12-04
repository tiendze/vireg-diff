"""A2 dense retrieval and a disk cache for normalized embeddings."""

from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Protocol
from uuid import uuid4

import numpy as np

from vireg.matching import Ranked
from vireg.schemas import Node


class Embedder(Protocol):
    name: str

    def encode(self, texts: list[str]) -> np.ndarray:
        """Return one L2-normalized vector per input text, in input order."""
        ...


class BGEM3Embedder:
    def __init__(self, model: str = "BAAI/bge-m3", use_fp16: bool = False) -> None:
        self.name = f"{model}-fp16" if use_fp16 else model
        self._model_name = model
        self._use_fp16 = use_fp16
        self._model = None

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        if self._model is None:
            from FlagEmbedding import BGEM3FlagModel

            self._model = BGEM3FlagModel(
                self._model_name, use_fp16=self._use_fp16, normalize_embeddings=True
            )
        return np.asarray(self._model.encode(texts)["dense_vecs"], dtype=np.float32)


class CachedEmbedder:
    def __init__(self, inner: Embedder, cache_dir: Path) -> None:
        self.name = inner.name
        self._inner = inner
        self._directory = cache_dir / self.name

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        vectors: dict[str, np.ndarray] = {}
        missing: dict[str, Path] = {}
        for text in dict.fromkeys(texts):
            digest = sha256(text.encode("utf-8")).hexdigest()
            path = self._directory / f"{digest}.npy"
            try:
                with path.open("rb") as source:
                    vectors[text] = np.load(source, allow_pickle=False)
            except FileNotFoundError:
                missing[text] = path

        if missing:
            encoded = self._inner.encode(list(missing))
            self._directory.mkdir(parents=True, exist_ok=True)
            for (text, path), vector in zip(missing.items(), encoded, strict=True):
                # Files created directly in the cache inherit its Windows ACL.
                temporary = path.with_suffix(f".{uuid4().hex}.tmp")
                try:
                    with temporary.open("xb") as output:
                        np.save(output, vector, allow_pickle=False)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
                vectors[text] = vector
        return np.stack([vectors[text] for text in texts])


def dense_rank(
    old: list[Node],
    new: list[Node],
    embedder: Embedder,
    top_k: int,
    same_chapter: Callable[[Node, Node], bool] | None = None,
) -> Ranked:
    """Return the highest cosine similarities per old unit."""
    if not old or not new or top_k <= 0:
        return {node.id: [] for node in old}

    vectors = embedder.encode([f"{node.title}\n{node.text}" for node in [*old, *new]])
    similarities = vectors[:len(old)] @ vectors[len(old):].T
    ranked: Ranked = {}
    for old_node, scores in zip(old, similarities, strict=True):
        candidates = [
            (new_node.id, float(score))
            for new_node, score in zip(new, scores, strict=True)
            if same_chapter is None or same_chapter(old_node, new_node)
        ]
        candidates.sort(key=lambda candidate: candidate[1], reverse=True)
        ranked[old_node.id] = candidates[:top_k]
    return ranked
