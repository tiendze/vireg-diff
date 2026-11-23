import os
import subprocess
import sys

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


def test_output_is_utf8_when_console_encoding_is_not(tmp_path):
    # Windows: stdout đi qua pipe hoặc ghi ra file thì mặc định là cp1252, không in được tiếng Việt
    raw = tmp_path / "data/raw/toy"
    raw.mkdir(parents=True)
    for side in ("old", "new"):
        lines = ["Điều 1. A", "1. Một", "30. Học phần"]
        (raw / f"{side}.txt").write_text("\n".join(lines), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "vireg", "run", "--config", str(ROOT / "configs/example.yaml"),
         "--stage", "parse", "--root", str(tmp_path)],
        check=False, capture_output=True, cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert "line not a node: '30. Học phần'" in proc.stdout.decode("utf-8")
