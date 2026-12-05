import json
import shutil

import pytest
import yaml

from tests.helpers import FIX, ROOT
from vireg.cli import main
from vireg.io import read_jsonl
from vireg.llm.backends.fake import FakeBackend
from vireg.schemas import Change

LLM = {"backend": "vllm", "model": "m", "model_version": "v1"}
D4 = "toy@old/d4|toy@new/d4"


def _cfg(tmp_path, name, verify, **extra):
    cfg = {
        "name": name,
        "doc_pairs": ["toy"],
        "match": {"method": "none"},
        "classify": {"method": "none"},
        "verify": verify,
    }
    cfg.update(extra)
    path = tmp_path / f"{name}.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return str(path)


def _seed(toy_paths, name):
    dst = toy_paths.changes(name, "toy")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "changes_sample.jsonl", dst)


def _respond(req):
    if "quote" in req.json_schema["properties"]:  # QuoteRepair: d6 new-side citation is unlocatable
        return json.dumps({"quote": "không có trong văn bản"}, ensure_ascii=False)
    step = {"thought": "t", "action": "get_change", "arg": "d3/k1"}
    if len(req.messages) > 2:
        step = {
            "thought": "t",
            "action": "finish",
            "indirect": True,
            "via_refs": ["d3/k1"],
            "explanation": "khoản 1 Điều 3 đổi 14 thành 12",
        }
    return json.dumps(step, ensure_ascii=False)


@pytest.fixture
def fake_backend(monkeypatch):
    fb = FakeBackend(_respond)
    monkeypatch.setattr("vireg.classify.stage.make_backend", lambda cfg: fb)
    return fb


def _run(toy_paths, cfg, *more):
    return main(["run", "--config", cfg, "--stage", "verify", "--root", str(toy_paths.root), *more])


def test_b2_copies_changes(toy_paths, tmp_path):
    _seed(toy_paths, "b2t")
    cfg = _cfg(tmp_path, "b2t", {"verifier": False, "resolver": False})
    assert _run(toy_paths, cfg) == 0
    src = read_jsonl(toy_paths.changes("b2t", "toy"), Change)
    assert read_jsonl(toy_paths.verified("b2t", "toy"), Change) == src
    assert toy_paths.verified("b2t", "toy").read_text(encoding="utf-8") == toy_paths.changes("b2t", "toy").read_text(
        encoding="utf-8"
    )


def test_full_marks_d4_indirect(toy_paths, tmp_path, fake_backend):
    _seed(toy_paths, "fullt")
    cfg = _cfg(tmp_path, "fullt", {"verifier": True, "resolver": True}, llm=LLM)
    assert _run(toy_paths, cfg) == 0
    out = {c.pair_id: c for c in read_jsonl(toy_paths.verified("fullt", "toy"), Change)}
    assert out[D4].indirect and out[D4].via_refs == ["toy@old/d3/k1"]
    assert out["toy@old/d6|toy@new/d6"].verify_notes  # the verifier repaired or dropped the bad citation
    assert len(out) == 7


def test_cache_only_empty_cache_fails_and_writes_nothing(toy_paths, tmp_path, fake_backend):
    _seed(toy_paths, "fullt")
    cfg = _cfg(tmp_path, "fullt", {"verifier": True, "resolver": True}, llm=LLM)
    assert _run(toy_paths, cfg, "--cache-only") != 0
    assert not toy_paths.verified("fullt", "toy").exists()
    assert fake_backend.calls == 0


def test_repo_configs_b2_full():
    from vireg.config import load_config

    b2, full = (load_config(ROOT / "configs" / f"{n}.yaml") for n in ("b2", "full"))
    assert (b2.verify.verifier, b2.verify.resolver) == (False, False)
    assert (full.verify.verifier, full.verify.resolver) == (True, True)
    assert b2.llm == full.llm and b2.match == full.match and b2.classify == full.classify
    assert b2.classify.method == "c2" and not b2.classify.oracle and b2.match.method == "a4"
