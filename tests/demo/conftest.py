import shutil

import pytest

from tests.helpers import FIX
from vireg.paths import Paths

CFG_C0 = """\
name: t
doc_pairs: [toy]
match: {method: none, level: khoan}
classify: {method: c0}
verify: {}
"""

CFG_C1 = """\
name: t
doc_pairs: [toy]
match: {method: none, level: khoan}
classify: {method: c1}
verify: {}
llm:
  backend: vllm
  model: dummy
  model_version: v0
"""


@pytest.fixture
def repo(tmp_path):
    """A fake repo root with the toy doc pair already parsed, matched and with gold."""
    root = tmp_path / "repo"
    paths = Paths(root)
    for side in ("old", "new"):
        dst = paths.tree("toy", side)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIX / f"{side}.tree.json", dst)
    pairs = paths.pairs("t", "toy")
    pairs.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "pairs_a0.jsonl", pairs)
    gold = paths.gold_pairs("toy")
    gold.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "gold_pairs.jsonl", gold)
    return paths


@pytest.fixture
def cfg_path(tmp_path):
    path = tmp_path / "t.yaml"
    path.write_text(CFG_C0, encoding="utf-8")
    return path


@pytest.fixture
def cfg_c1_path(tmp_path):
    path = tmp_path / "t_c1.yaml"
    path.write_text(CFG_C1, encoding="utf-8")
    return path
