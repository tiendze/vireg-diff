import re
import shutil

import pytest

pytest.importorskip("fastapi", reason="demo extra not installed")
pytest.importorskip("multipart", reason="demo extra not installed")

from fastapi.testclient import TestClient

import demo.api
from demo.api import create_app
from tests.helpers import FIX
from vireg.parsing.structure import ParseError


@pytest.fixture
def client(repo, cfg_path):
    return TestClient(create_app(repo, cfg_path))


def _put_changes(repo):
    dst = repo.changes("t", "toy")
    shutil.copy(FIX / "changes_sample.jsonl", dst)


def _upload(client, old=FIX / "old.txt", new=FIX / "new.txt", old_name="old.txt", new_name="new.txt"):
    files = {
        "old": (old_name, old.read_bytes(), "text/plain"),
        "new": (new_name, new.read_bytes(), "text/plain"),
    }
    return client.post("/api/analyze", files=files)


def test_runs_list(client, repo):
    assert client.get("/api/runs").json() == []
    _put_changes(repo)
    r = client.get("/api/runs")
    assert r.status_code == 200
    assert r.json() == [{"config": "t", "doc_pairs": ["toy"]}]


def test_run_bundle_ok(client, repo):
    _put_changes(repo)
    r = client.get("/api/runs/t/toy")
    assert r.status_code == 200
    body = r.json()
    assert body["config"] == "t" and body["doc_pair"] == "toy" and body["source"] == "changes"
    assert len(body["changes"]) > 0


def test_run_bundle_404(client):
    r = client.get("/api/runs/t/toy")
    assert r.status_code == 404
    assert "changes.jsonl" in r.json()["detail"]


def test_damaged_verified_file_does_not_fall_back_to_unverified(client, repo):
    _put_changes(repo)
    repo.verified("t", "toy").write_text("{broken", encoding="utf-8")
    response = client.get("/api/runs/t/toy")
    assert response.status_code == 409
    assert "runs/t/toy/verified.jsonl" in response.json()["detail"]
    assert "{broken" not in response.text


def test_damaged_uploaded_pair_artifact_is_a_conflict(client, repo):
    repo.pairs("t", "toy").write_bytes(b"\xff")
    response = _upload(client)
    assert response.status_code == 409
    assert "runs/t/toy/pairs.jsonl" in response.json()["detail"]


@pytest.mark.parametrize("config,doc_pair", [("t", "..%2Fx"), ("t", "a.b"), ("..%2F..", "toy"), ("t", "a%20b")])
def test_run_bundle_bad_name(client, config, doc_pair):
    r = client.get(f"/api/runs/{config}/{doc_pair}")
    assert r.status_code in (400, 404)
    assert "detail" in r.json()


def test_run_bundle_bad_name_is_400_when_it_reaches_the_route(client):
    r = client.get("/api/runs/t/a.b")
    assert r.status_code == 400
    assert "không hợp lệ" in r.json()["detail"]


@pytest.mark.parametrize("url", ["/api/runs/t/toy%0A", "/api/runs/t%0A/toy"])
def test_run_bundle_trailing_newline_is_rejected_without_reading_files(client, repo, monkeypatch, url):
    _put_changes(repo)
    calls = []
    monkeypatch.setattr(demo.api, "load_bundle", lambda *args: calls.append(args))
    r = client.get(url)
    assert r.status_code in (400, 404)
    assert calls == []


def test_analyze_ok(client, repo):
    r = _upload(client)
    assert r.status_code == 200
    body = r.json()
    assert body["doc_pair"] == "toy" and body["source"] == "upload"
    assert [s["name"] for s in body["steps"]] == ["parse", "match", "classify", "verify"]
    assert not repo.changes("t", "toy").exists()


def test_analyze_ignores_client_file_name(client):
    r = _upload(client, old_name="../../evil.txt", new_name="C:\\x\\new.TXT")
    assert r.status_code == 200


def test_analyze_unknown_422(client, tmp_path):
    edited = tmp_path / "new_edited.txt"
    edited.write_text((FIX / "new.txt").read_text(encoding="utf-8").replace("sinh viên", "học viên", 1), encoding="utf-8")
    r = _upload(client, new=edited)
    assert r.status_code == 422
    assert "thứ tự" in r.json()["detail"]


def test_analyze_swapped_422(client):
    r = _upload(client, old=FIX / "new.txt", new=FIX / "old.txt")
    assert r.status_code == 422
    assert "thứ tự" in r.json()["detail"]


def test_analyze_cache_miss_409(repo, cfg_c1_path):
    client = TestClient(create_app(repo, cfg_c1_path))
    r = _upload(client)
    assert r.status_code == 409
    assert re.search(r"\d+ kết quả LLM", r.json()["detail"])


def test_analyze_missing_pairs_file_409(client, repo):
    repo.pairs("t", "toy").unlink()
    r = _upload(client)
    assert r.status_code == 409
    assert "runs/t/toy/pairs.jsonl" in r.json()["detail"]


def test_analyze_bad_suffix_400(client):
    r = _upload(client, old_name="old.exe")
    assert r.status_code == 400
    assert ".exe" in r.json()["detail"]


def test_analyze_missing_suffix_or_file_400(client):
    assert _upload(client, new_name="new").status_code == 400
    r = client.post("/api/analyze", files={"old": ("old.txt", b"x", "text/plain")})
    assert r.status_code == 400
    assert "detail" in r.json()


def test_analyze_parse_error_400(client, monkeypatch):
    # ParseError subclasses ValueError, so this also pins the ordering of the except clauses.
    def boom(*args, **kwargs):
        raise ParseError("Điều 3 bị trùng")

    monkeypatch.setattr(demo.api, "analyze_upload", boom)
    r = _upload(client)
    assert r.status_code == 400
    assert "Điều 3 bị trùng" in r.json()["detail"]


def test_analyze_size_limit_400(client, monkeypatch):
    monkeypatch.setattr(demo.api, "MAX_UPLOAD_BYTES", 10)
    monkeypatch.setattr(demo.api, "_CHUNK", 4)
    r = _upload(client)
    assert r.status_code == 400
    assert "vượt quá" in r.json()["detail"]


def test_static_mount_serves_index_and_keeps_api(repo, cfg_path, tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>demo</h1>", encoding="utf-8")
    _put_changes(repo)
    client = TestClient(create_app(repo, cfg_path, dist))
    assert "<h1>demo</h1>" in client.get("/").text
    r = client.get("/api/runs")
    assert r.status_code == 200 and r.json()[0]["config"] == "t"


def test_no_static_mount_without_dist(repo, cfg_path, tmp_path):
    client = TestClient(create_app(repo, cfg_path, tmp_path / "missing"))
    assert client.get("/").status_code == 404
