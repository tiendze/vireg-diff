import json

import pytest

from vireg.config import LLMCfg
from vireg.llm.backends.fake import FakeBackend
from vireg.llm.cache import DiskCache
from vireg.llm.client import LLMClient

C1_D3 = {
    "labels": ["MODIFIED_NUMBER"],
    "explanation": "14 tín chỉ thành 12 tín chỉ",
    "citations": [{"side": "old", "node_id": "d3/k1", "quote": "14 tín chỉ"}],
}
C1_D6 = {
    "labels": ["REWORDED"],
    "explanation": "diễn đạt lại",
    "citations": [{"side": "new", "node_id": "d6", "quote": "được phép tạm nghỉ học"}],
}


def answer_by_pair(req) -> str:
    last = req.messages[-1]["content"]
    if "[d3]" in last:
        return json.dumps(C1_D3, ensure_ascii=False)
    if "[d6]" in last:
        return json.dumps(C1_D6, ensure_ascii=False)
    return json.dumps({"labels": ["UNCHANGED"], "explanation": "", "citations": []})


def make_fake_client(tmp_path, respond=answer_by_pair, cache_only=False):
    cfg = LLMCfg(backend="fake", model="m", model_version="v1")
    fb = FakeBackend(respond)
    client = LLMClient(cfg, DiskCache(tmp_path / "cache"), tmp_path / "log.jsonl", cache_only, backend=fb)
    return client, fb


@pytest.fixture
def fake_client(tmp_path):
    return make_fake_client(tmp_path)
