from zlib import crc32

import numpy as np


class FakeEmbedder:
    """Deterministic, L2-normalized character trigram counts."""

    name = "fake-trigram"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def encode(self, texts: list[str]) -> np.ndarray:
        self.calls.append(list(texts))
        rows = np.zeros((len(texts), 512), dtype=np.float32)
        for text, row in zip(texts, rows, strict=True):
            normalized = " ".join(text.lower().split())
            for offset in range(len(normalized) - 2):
                trigram = normalized[offset:offset + 3].encode("utf-8")
                row[crc32(trigram) % row.size] += 1
            norm = np.linalg.norm(row)
            if norm:
                row /= norm
        return rows
