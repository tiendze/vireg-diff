from vireg.io import read_jsonl
from vireg.paths import Paths
from vireg.schemas import GoldPair


def load_gold(paths: Paths, doc_pairs: list[str], split: str | None) -> list[GoldPair]:
    """Gold rows of the given doc pairs; split=None returns every row."""
    rows = [row for dp in doc_pairs for row in read_jsonl(paths.gold_pairs(dp), GoldPair)]
    return rows if split is None else [row for row in rows if row.split == split]
