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


def _rec_parse(cfg, paths, opts):
    CALLS.append("parse")


def _rec_match(cfg, paths, opts):
    CALLS.append("match")


def _rec_classify(cfg, paths, opts):
    CALLS.append("classify")


def _rec_verify(cfg, paths, opts):
    CALLS.append("verify")


def _rec_evaluate(cfg, paths, opts):
    CALLS.append("evaluate")


def test_all_skips_none_stages(tmp_path, monkeypatch):
    CALLS.clear()
    for name in pipeline.STAGES:
        monkeypatch.setitem(pipeline.STAGES, name, f"tests.test_cli:_rec_{name}")
    cfg = RunConfig.model_validate(
        {"name": "x", "doc_pairs": ["toy"], "match": {}, "classify": {"method": "none"}, "verify": {}}
    )
    run_stage("all", cfg, Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    assert CALLS == ["match", "evaluate"]
