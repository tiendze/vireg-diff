from tests.helpers import ROOT
from vireg import pipeline
from vireg.cli import main
from vireg.config import RunConfig
from vireg.paths import Paths
from vireg.pipeline import StageOpts, run_stage


def _not_impl(cfg, paths, opts):
    raise NotImplementedError("stage match: Phase 3")


def test_cli_unimplemented_stage_reports_phase(tmp_path, capsys, monkeypatch):
    # trỏ stage tới một hàm stub trong test, để test không vỡ khi Phase 3 làm xong match
    monkeypatch.setitem(pipeline.STAGES, "match", "tests.test_cli:_not_impl")
    rc = main(["run", "--config", str(ROOT / "configs/example.yaml"), "--stage", "match", "--root", str(tmp_path)])
    assert rc == 2
    assert "Phase 3" in capsys.readouterr().err


CALLS: list[str] = []
STAGE_SEEN: list[str] = []


def _rec_parse(cfg, paths, opts):
    CALLS.append("parse")
    STAGE_SEEN.append(opts.stage)


def _rec_match(cfg, paths, opts):
    CALLS.append("match")
    STAGE_SEEN.append(opts.stage)


def _rec_classify(cfg, paths, opts):
    CALLS.append("classify")
    STAGE_SEEN.append(opts.stage)


def _rec_verify(cfg, paths, opts):
    CALLS.append("verify")
    STAGE_SEEN.append(opts.stage)


def _rec_evaluate(cfg, paths, opts):
    CALLS.append("evaluate")
    STAGE_SEEN.append(opts.stage)


def _patch_recorders(monkeypatch):
    CALLS.clear()
    STAGE_SEEN.clear()
    for name in pipeline.STAGES:
        monkeypatch.setitem(pipeline.STAGES, name, f"tests.test_cli:_rec_{name}")


def test_all_skips_none_stages(tmp_path, monkeypatch):
    _patch_recorders(monkeypatch)
    cfg = RunConfig.model_validate(
        {"name": "x", "doc_pairs": ["toy"], "match": {}, "classify": {"method": "none"}, "verify": {}}
    )
    run_stage("all", cfg, Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    assert CALLS == ["match", "evaluate"]


def test_all_runs_verify_whenever_classify_ran(tmp_path, monkeypatch):
    _patch_recorders(monkeypatch)
    cfg = RunConfig.model_validate(
        {"name": "x", "doc_pairs": ["toy"], "match": {}, "classify": {"method": "c0"},
         "verify": {"verifier": False, "resolver": False}}
    )
    run_stage("all", cfg, Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    assert CALLS == ["match", "classify", "verify", "evaluate"]
    assert STAGE_SEEN == CALLS


def test_stage_name_passed_in_opts(tmp_path, monkeypatch):
    _patch_recorders(monkeypatch)
    cfg = RunConfig.model_validate({"name": "x", "doc_pairs": ["toy"], "match": {}, "classify": {}, "verify": {}})
    opts = StageOpts(doc_pairs=["toy"])
    run_stage("match", cfg, Paths(tmp_path), opts)
    assert STAGE_SEEN == ["match"]
    assert opts.stage == ""  # caller's opts not mutated
