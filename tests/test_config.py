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
