"""Cache key (sha256 over everything that decides the answer) and a one-file-per-record disk cache."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def cache_key(backend: str, model: str, model_version: str, messages: list[dict], params: dict) -> str:
    """sha256 hex of every input that can change the model's answer.

    `params` must hold temperature, max_tokens, the output JSON schema and backend extras.
    sort_keys makes dict order irrelevant; ensure_ascii=False keeps Vietnamese text as-is.
    """
    payload = json.dumps(
        [backend, model, model_version, messages, params],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class DiskCache:
    """Stores each record at root/<key[:2]>/<key>.json. Records hold the raw response text."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> dict | None:
        path = self._path(key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def has(self, key: str) -> bool:
        return self._path(key).exists()

    def put(self, key: str, record: dict) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        # write to a temp file, then rename: an interrupted run never leaves a half-written record
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
