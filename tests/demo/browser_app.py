"""Run the demo API and frontend against isolated regression artifacts."""

import argparse
import shutil
import tempfile
from pathlib import Path

import uvicorn

from demo.api import create_app
from tests.demo.conftest import CFG_C1
from tests.helpers import FIX, ROOT
from vireg.io import read_jsonl, write_jsonl, write_tree
from vireg.parsing.normalize import normalize_text
from vireg.parsing.structure import build_tree
from vireg.paths import Paths
from vireg.schemas import Change, Citation, make_pair_id


def setup(paths: Paths) -> Path:
    trees = {}
    for side in ("old", "new"):
        text = normalize_text("😀 Biểu tượng kiểm thử\n" + (FIX / f"{side}.txt").read_text(encoding="utf-8"))
        tree = build_tree(text, "toy", side, f"{side}.txt")
        trees[side] = tree
        write_tree(paths.tree("toy", side), tree)
    original = read_jsonl(FIX / "changes_sample.jsonl", Change)
    number_change = next(change for change in original if change.pair_id == "toy@old/d3|toy@new/d3")
    citations = []
    for side, quote in (("old", "14 tín chỉ"), ("new", "12 tín chỉ")):
        start = trees[side].text.index(quote)
        citations.append(Citation(
            side=side, node_id=f"toy@{side}/d3/k1", quote=quote,
            char_start=start, char_end=start + len(quote),
        ))
    bad = citations[0].model_copy(update={"quote": "99 tín chỉ"})
    missing = citations[1].model_copy(update={"char_start": -1, "char_end": -1})
    duplicate = number_change.model_copy(update={
        "explanation": "Dòng trùng thứ hai, có tiếng Việt.",
        "citations": [*citations, bad, missing],
    })
    first = number_change.model_copy(update={"citations": citations})
    old = ["toy@old/d3"]
    new = ["toy@new/d3/k1", "toy@new/d3/k2"]
    split = first.model_copy(update={"pair_id": make_pair_id(old, new), "old_ids": old, "new_ids": new})
    old = ["toy@old/d3/k1", "toy@old/d3/k2"]
    new = ["toy@new/d3"]
    merge = first.model_copy(update={"pair_id": make_pair_id(old, new), "old_ids": old, "new_ids": new})
    rows = [first, duplicate, split, merge, *[row for row in original if row.pair_id != first.pair_id]]
    write_jsonl(paths.verified("t", "toy"), rows)
    path = paths.verified("broken", "toy")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{broken", encoding="utf-8")
    shutil.copyfile(FIX / "pairs_a0.jsonl", paths.pairs("t", "toy"))
    cfg = paths.root / "demo.yaml"
    cfg.write_text(CFG_C1, encoding="utf-8")
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="vireg-browser-") as directory:
        paths = Paths(Path(directory))
        config = setup(paths)
        uvicorn.run(
            create_app(paths, config, ROOT / "demo/web/dist"),
            host="127.0.0.1",
            port=args.port,
            log_level="warning",
        )


if __name__ == "__main__":
    main()
