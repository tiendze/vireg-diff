import shutil

import pytest

from tests.helpers import FIX
from vireg.io import read_tree
from vireg.paths import Paths


@pytest.fixture
def toy_trees():
    return read_tree(FIX / "old.tree.json"), read_tree(FIX / "new.tree.json")


@pytest.fixture
def toy_paths(tmp_path):
    paths = Paths(tmp_path)
    for side in ("old", "new"):
        dst = paths.tree("toy", side)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIX / f"{side}.tree.json", dst)
    gold = paths.gold_pairs("toy")
    gold.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "gold_pairs.jsonl", gold)
    return paths
