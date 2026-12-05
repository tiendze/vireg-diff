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


def test_all_repo_configs_load():
    for p in (ROOT / "configs").glob("*.yaml"):
        load_config(p)  # các phase sau thêm config thì tự được kiểm
