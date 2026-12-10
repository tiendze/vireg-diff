import pytest
from pydantic import ValidationError

from tests.helpers import ROOT
from vireg.config import load_config


def test_test_split_requires_locked(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("name: x\ndoc_pairs: [toy]\nsplit: test\nmatch: {}\nclassify: {}\nverify: {}\n")
    with pytest.raises(ValidationError, match="locked"):
        load_config(p)


def test_llm_required_for_c1(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("name: x\ndoc_pairs: [toy]\nmatch: {}\nclassify: {method: c1}\nverify: {}\n")
    with pytest.raises(ValidationError, match="llm"):
        load_config(p)


def test_verify_max_steps_must_be_positive(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("name: x\ndoc_pairs: [toy]\nmatch: {}\nclassify: {}\nverify: {max_steps: 0}\n")
    with pytest.raises(ValidationError, match="max_steps"):
        load_config(p)


def _verify_cfg(tmp_path, body):
    p = tmp_path / "c.yaml"
    p.write_text("name: x\ndoc_pairs: [toy]\nmatch: {}\nclassify: {}\n" + body)
    return p


VLLM_M = "llm: {backend: vllm, model: m, model_version: v1}"


def test_verify_llm_alone_is_enough(tmp_path):
    cfg = load_config(_verify_cfg(tmp_path, "verify: {verifier: true, llm: {backend: vllm, model: m14, model_version: v2}}\n"))
    assert cfg.llm is None
    assert cfg.verify_llm is cfg.verify.llm and cfg.verify_llm.model == "m14"


def test_verify_llm_falls_back_to_shared_llm(tmp_path):
    cfg = load_config(_verify_cfg(tmp_path, "verify: {resolver: true}\n" + VLLM_M + "\n"))
    assert cfg.verify_llm is cfg.llm


def test_verify_llm_prefers_own_block(tmp_path):
    body = "verify: {verifier: true, llm: {backend: vllm, model: m14, model_version: v2}}\n" + VLLM_M + "\n"
    cfg = load_config(_verify_cfg(tmp_path, body))
    assert cfg.verify_llm.model == "m14" and cfg.llm.model == "m"


def test_verify_enabled_without_any_llm_fails(tmp_path):
    with pytest.raises(ValidationError, match="llm"):
        load_config(_verify_cfg(tmp_path, "verify: {verifier: true}\n"))


def test_classify_c1_not_satisfied_by_verify_llm(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(
        "name: x\ndoc_pairs: [toy]\nmatch: {}\nclassify: {method: c1}\n"
        "verify: {verifier: true, llm: {backend: vllm, model: m14, model_version: v2}}\n"
    )
    with pytest.raises(ValidationError, match="llm"):
        load_config(p)


def test_all_repo_configs_load():
    for p in (ROOT / "configs").glob("*.yaml"):
        load_config(p)  # các phase sau thêm config thì tự được kiểm


def test_a4_defaults_to_ranked_decision():
    cfg = load_config(ROOT / "configs" / "a4.yaml")
    assert cfg.match.decision == "ranked"
    assert cfg.match.scores_from is None


@pytest.mark.parametrize(
    ("name", "match_fields", "error"),
    [
        ("coverage", "{method: a3, decision: coverage, scores_from: a4}", "method"),
        ("coverage", "{method: a4, decision: coverage}", "requires scores_from"),
        ("coverage", "{method: a4, decision: coverage, scores_from: a4, top_k: 4}", "top_k"),
        ("coverage", "{method: a4, decision: coverage, scores_from: ../a4}", "scores_from"),
        (
            "coverage",
            "{method: a4, decision: coverage, scores_from: a4, filter_chapter: true}",
            "filter_chapter",
        ),
        ("coverage", "{method: a4, scores_from: a4}", "requires coverage"),
        ("A4", "{method: a4, decision: coverage, scores_from: a4}", "output name"),
        ("./a4", "{method: a4, decision: coverage, scores_from: a4}", "output name"),
    ],
)
def test_rejects_invalid_coverage_config(tmp_path, name, match_fields, error):
    path = tmp_path / "coverage.yaml"
    path.write_text(
        f"name: {name}\ndoc_pairs: [toy]\nmatch: {match_fields}\nclassify: {{}}\nverify: {{}}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValidationError, match=error):
        load_config(path)


@pytest.mark.parametrize(
    ("name", "weighting", "source"),
    [
        ("a4", "uniform", None),
        ("a4_coverage", "uniform", "a4"),
        ("a4_coverage_idf", "sqrt_idf", "a4"),
    ],
)
def test_coverage_weighting_from_repo_configs(name, weighting, source):
    cfg = load_config(ROOT / "configs" / f"{name}.yaml")
    assert cfg.match.coverage_weighting == weighting
    assert cfg.match.scores_from == source


def test_ranked_decision_rejects_idf_weighting(tmp_path):
    path = tmp_path / "ranked.yaml"
    path.write_text(
        "name: ranked\ndoc_pairs: [toy]\nmatch: {method: a4, coverage_weighting: sqrt_idf}\n"
        "classify: {}\nverify: {}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValidationError, match="coverage_weighting requires"):
        load_config(path)
