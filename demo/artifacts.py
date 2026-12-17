"""Read research files at the demo boundary without exposing parser diagnostics to clients."""

from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from vireg.io import read_jsonl, read_tree
from vireg.schemas import DocTree

Model = TypeVar("Model", bound=BaseModel)


class ArtifactError(Exception):
    def __init__(self, path: Path):
        self.path = path
        super().__init__(f"Invalid or unreadable demo artifact: {path}")


def load_tree(path: Path) -> DocTree:
    try:
        tree = read_tree(path)
    except FileNotFoundError:
        raise
    except (OSError, ValueError) as error:
        raise ArtifactError(path) from error
    ids: set[str] = set()
    for node in tree.nodes:
        start, end = node.span.char_start, node.span.char_end
        if end > len(tree.text) or tree.text[start:end] != node.text or node.id in ids:
            raise ArtifactError(path)
        ids.add(node.id)
    return tree


def load_rows(path: Path, model: type[Model]) -> list[Model]:
    try:
        return read_jsonl(path, model)
    except FileNotFoundError:
        raise
    except (OSError, ValueError) as error:
        raise ArtifactError(path) from error
