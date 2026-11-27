import json
import shutil

import pytest

from tests.helpers import FIX
from vireg.cli import main
from vireg.config import RunConfig
from vireg.eval import stage
from vireg.eval.gold import load_gold
from vireg.eval.match_metrics import pair_prf
from vireg.io import read_jsonl, write_jsonl
from vireg.pipeline import StageOpts
from vireg.schemas import Change, Label, LLMCallLog, Pair


def make_cfg(name="t", split="dev", match="none", classify="c0", oracle=False):
    return RunConfig.model_validate({
        "name": name, "doc_pairs": ["toy"], "split": split, "locked": split == "test",
        "match": {"method": match}, "classify": {"method": classify, "oracle": oracle},
        "verify": {},
    })  # fmt: skip


def put_changes(paths, name="t", fname="changes.jsonl"):
    dst = paths.run_dir(name, "toy") / fname
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "changes_sample.jsonl", dst)
    return dst


def evaluate(paths, cfg):
    stage.run(cfg, paths, StageOpts(doc_pairs=cfg.doc_pairs))
    return json.loads(paths.metrics(cfg.name).read_text(encoding="utf-8"))


def log(**kw):
    return LLMCallLog(**{
        "cache_key": "k", "backend": "b", "model": "m", "model_version": "1",
        "prompt_tokens": 10, "completion_tokens": 5, "latency_ms": 100, "cached": False, **kw,
    })  # fmt: skip


def test_dev_scores_only_dev_rows(toy_paths):
    put_changes(toy_paths)
    m = evaluate(toy_paths, make_cfg())
    assert set(m) == {"config", "split", "n_gold", "doc_pairs", "matching", "classification",
                      "detection", "indirect", "citation", "ops"}  # fmt: skip
    assert (m["config"], m["split"], m["n_gold"], m["doc_pairs"]) == ("t", "dev", 3, ["toy"])
    assert m["matching"] is None
    cls = m["classification"]
    assert set(cls) == {"all", "easy", "hard"}
    assert set(cls["all"]["per_class"]) == {"UNCHANGED", "MODIFIED_NUMBER", "DELETED"}
    assert cls["all"]["macro_f1"] == 1.0
    assert cls["hard"]["per_class"] == {"DELETED": 1.0}
    assert m["detection"]["all"] == {"precision": 1.0, "recall": 1.0}
    assert m["citation"]["all"] == {"n": 4, "valid_rate": 1.0}
    assert m["citation"]["easy"]["n"] == 3
    assert m["citation"]["hard"]["n"] == 1
    assert m["indirect"]["all"] == {"precision": None, "recall": None, "n": 1}
    assert m["indirect"]["hard"]["n"] == 0


def test_test_split_uses_test_rows(toy_paths):
    put_changes(toy_paths)
    m = evaluate(toy_paths, make_cfg(split="test"))
    assert m["split"] == "test" and m["n_gold"] == 4
    assert m["indirect"]["all"]["n"] == 1  # d4 only
    assert m["indirect"]["all"]["recall"] == 0.0  # the sample predicts d4 as direct


def test_matching_present_with_match_config(toy_paths):
    put_changes(toy_paths)
    put_changes(toy_paths)  # creates the run dir
    shutil.copy(FIX / "pairs_a0.jsonl", toy_paths.pairs("t", "toy"))
    m = evaluate(toy_paths, make_cfg(match="a0"))
    dev = load_gold(toy_paths, ["toy"], "dev")
    pred = read_jsonl(FIX / "pairs_a0.jsonl", Pair)
    expected = pair_prf(pred, dev)
    assert m["matching"]["all"]["precision"] == pytest.approx(expected["precision"])
    assert m["matching"]["all"]["recall"] == pytest.approx(expected["recall"])
    assert m["matching"]["all"]["f1"] == pytest.approx(expected["f1"])
    assert set(m["matching"]["all"]) >= {"R@1", "R@3", "R@5", "mrr", "precision", "recall", "f1"}
    assert m["matching"]["hard"]["R@1"] is None  # one-sided gold row has no rank


def test_matching_null_for_none_and_oracle(toy_paths):
    put_changes(toy_paths)
    assert evaluate(toy_paths, make_cfg(match="none"))["matching"] is None
    assert evaluate(toy_paths, make_cfg(match="a0", oracle=True))["matching"] is None


def test_matching_missing_pairs_file_is_loud(toy_paths):
    put_changes(toy_paths)
    with pytest.raises(FileNotFoundError):
        evaluate(toy_paths, make_cfg(match="a0"))


def test_classify_none_nulls_classification_groups(toy_paths):
    pairs = toy_paths.pairs("t", "toy")
    pairs.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "pairs_a0.jsonl", pairs)
    m = evaluate(toy_paths, make_cfg(match="a0", classify="none"))
    assert m["matching"] is not None
    for key in ("classification", "detection", "indirect", "citation"):
        assert m[key] is None


def test_verified_preferred_over_changes(toy_paths):
    put_changes(toy_paths)
    changes = read_jsonl(toy_paths.changes("t", "toy"), Change)
    for c in changes:
        if c.pair_id.endswith("d3"):
            c.labels = [Label.ADDED]
    write_jsonl(toy_paths.verified("t", "toy"), changes)
    m = evaluate(toy_paths, make_cfg())
    assert m["classification"]["all"]["per_class"]["MODIFIED_NUMBER"] == 0.0
    assert m["classification"]["all"]["macro_f1"] < 1.0


def test_verified_alone_is_enough(toy_paths):
    put_changes(toy_paths, fname="verified.jsonl")
    assert evaluate(toy_paths, make_cfg())["classification"]["all"]["macro_f1"] == 1.0


def test_no_changes_nor_verified_raises_and_writes_nothing(toy_paths):
    with pytest.raises(FileNotFoundError, match="changes.jsonl") as exc:
        evaluate(toy_paths, make_cfg())
    assert "verified.jsonl" in str(exc.value)
    assert not toy_paths.metrics("t").exists()


def test_ops_sums_every_stage_log(toy_paths):
    put_changes(toy_paths)
    write_jsonl(toy_paths.llm_log("t", "toy", "classify"), [log(), log(cached=True)])
    write_jsonl(toy_paths.llm_log("t", "toy", "verify"), [log(prompt_tokens=30, latency_ms=300)])
    ops = evaluate(toy_paths, make_cfg())["ops"]
    assert set(ops) == {"all"}
    assert ops["all"]["n_calls"] == 3
    assert ops["all"]["n_cached"] == 1
    assert ops["all"]["prompt_tokens"] == 50  # cache hits count at original cost
    assert ops["all"]["latency_ms_total"] == 500


def test_no_logs_gives_zero_calls(toy_paths):
    put_changes(toy_paths)
    ops = evaluate(toy_paths, make_cfg())["ops"]["all"]
    assert ops["n_calls"] == 0 and ops["latency_ms_mean"] is None


def test_metrics_json_has_null_never_nan(toy_paths):
    put_changes(toy_paths)
    evaluate(toy_paths, make_cfg())
    raw = toy_paths.metrics("t").read_text(encoding="utf-8")
    assert "NaN" not in raw and "null" in raw
    json.loads(raw, parse_constant=lambda c: pytest.fail(f"bad constant {c}"))


def test_report_missing_config_renders_dash(toy_paths, tmp_path):
    out = tmp_path / "docs" / "tables.md"
    rc = main(["report", "--configs", "nope", "--out", str(out), "--root", str(toy_paths.root)])
    text = out.read_text(encoding="utf-8")
    assert rc == 0
    for title in ("Ghép cặp", "Phân loại", "Phát hiện, trích dẫn, chi phí", "Gián tiếp"):
        assert f"## {title}" in text
    assert "| nope | all | — | — | — | — | — | — | — |" in text
    assert "| nope | hard | — | — |" in text


def test_report_present_config_cells(toy_paths, tmp_path):
    put_changes(toy_paths)
    write_jsonl(toy_paths.llm_log("t", "toy", "classify"), [log(), log(cached=True)])
    evaluate(toy_paths, make_cfg())
    out = tmp_path / "tables.md"
    rc = main(["report", "--configs", "nope", "t", "--out", str(out), "--root",
               str(toy_paths.root)])  # fmt: skip
    lines = out.read_text(encoding="utf-8").splitlines()
    assert rc == 0
    assert "| config | subset | macro-F1 | coarse_acc |" in lines
    assert "| t | all | 1.000 | 1.000 |" in lines
    assert "| t | hard | 1.000 | 1.000 |" in lines
    assert "| config | subset | R@1 | R@3 | R@5 | MRR | P | R | F1 |" in lines
    assert "| t | all | — | — | — | — | — | — | — |" in lines  # matching is null
    cost = "| t | all | 1.000 | 1.000 | 1.000 | 4 | 2 | 20 | 10 | 200 |"
    assert cost in lines
    assert "| t | hard | 1.000 | 1.000 | 1.000 | 1 | — | — | — | — |" in lines
    assert "| t | all | 1 | — | — |" in lines  # indirect: n, R, P (R and P undefined)
    assert lines.index("| nope | all | — | — | — | — | — | — | — |") < lines.index(
        "| t | all | — | — | — | — | — | — | — |"
    )
