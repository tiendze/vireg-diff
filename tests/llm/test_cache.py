from vireg.llm.cache import DiskCache, cache_key

MSG = [{"role": "user", "content": "Bản cũ: dưới 1.0. Bản mới: dưới 1.2."}]
PARAMS = {"temperature": 0.0, "max_tokens": 1024, "json_schema": {"type": "object"}, "extra": {}}


def _key(**over):
    args = {"backend": "vllm", "model": "qwen", "model_version": "rev1", "messages": MSG, "params": PARAMS}
    args.update(over)
    return cache_key(**args)


def test_key_stable_and_sensitive():
    base = _key()
    assert base == _key()
    assert len(base) == 64
    assert _key(model_version="rev2") != base
    assert _key(backend="openai_compat") != base
    assert _key(model="qwen-7b") != base
    assert _key(params={**PARAMS, "temperature": 0.5}) != base
    assert _key(messages=[{"role": "user", "content": MSG[0]["content"] + "."}]) != base


def test_key_ignores_dict_order():
    reordered = dict(reversed(list(PARAMS.items())))
    assert _key(params=reordered) == _key()


def test_disk_cache_roundtrip(tmp_path):
    cache = DiskCache(tmp_path / "c")
    key = _key()
    assert cache.get(key) is None
    record = {"request": {"messages": MSG}, "text": '{"label": "A"}',
              "prompt_tokens": 10, "completion_tokens": 3, "latency_ms": 50}
    cache.put(key, record)
    assert cache.get(key) == record
    assert (tmp_path / "c" / key[:2] / f"{key}.json").exists()
    assert list((tmp_path / "c").rglob("*.tmp")) == []


def test_disk_cache_keeps_vietnamese(tmp_path):
    cache = DiskCache(tmp_path)
    key = _key()
    cache.put(key, {"text": "dưới 1.2"})
    raw = (tmp_path / key[:2] / f"{key}.json").read_text(encoding="utf-8")
    assert "dưới 1.2" in raw
