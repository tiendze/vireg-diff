"""JSONL/JSON file I/O. Pipeline stages talk to each other only through these files."""

import os
from collections.abc import Iterable
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from vireg.schemas import DocTree

M = TypeVar("M", bound=BaseModel)


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    os.replace(tmp, path)


def read_jsonl(path: Path, model: type[M]) -> list[M]:
    with open(path, encoding="utf-8") as f:
        return [model.model_validate_json(line) for line in f if line.strip()]


def write_jsonl(path: Path, items: Iterable[BaseModel]) -> None:
    _atomic_write(path, "".join(item.model_dump_json() + "\n" for item in items))


def read_tree(path: Path) -> DocTree:
    return DocTree.model_validate_json(path.read_text(encoding="utf-8"))


def write_tree(path: Path, tree: DocTree) -> None:
    _atomic_write(path, tree.model_dump_json(indent=2))
