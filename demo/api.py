"""FastAPI backend for the web demo: browse finished runs and analyze an upload from the LLM cache."""

import re
import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

from demo.artifacts import ArtifactError
from demo.bundle import list_runs, load_bundle
from demo.runner import UnknownPairError, analyze_upload
from vireg.llm.client import CacheMissError
from vireg.parsing.extract import SUPPORTED
from vireg.parsing.structure import ParseError
from vireg.paths import Paths

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
_CHUNK = 1024 * 1024
_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _save_upload(upload: UploadFile | None, label: str, dest_stem: Path) -> Path:
    """Save one upload as <dest_stem><suffix>, never using the client's file name."""
    suffix = Path(upload.filename or "").suffix.lower() if upload else ""
    if not suffix:
        raise HTTPException(400, f"Thiếu file {label} hoặc file không có đuôi (hỗ trợ: {', '.join(SUPPORTED)}).")
    if suffix not in SUPPORTED:
        raise HTTPException(400, f"Định dạng {suffix} không được hỗ trợ (hỗ trợ: {', '.join(SUPPORTED)}).")
    dest = dest_stem.with_suffix(suffix)
    size = 0
    with dest.open("wb") as out:
        while chunk := upload.file.read(_CHUNK):
            size += len(chunk)
            if size > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    400, f"File {label} vượt quá giới hạn {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
                )
            out.write(chunk)
    return dest


def _relative(paths: Paths, message: str) -> str:
    """The path at the end of a "missing ...: <path>" message, relative to the repo root if possible."""
    text = message.rsplit(": ", 1)[-1]
    try:
        return Path(text).relative_to(paths.root).as_posix()
    except ValueError:
        return text


def create_app(paths: Paths, cfg_path: Path, dist: Path | None = None) -> FastAPI:
    app = FastAPI(title="ViReg-Diff demo")

    @app.get("/api/runs")
    def runs() -> list[dict]:
        return list_runs(paths)

    @app.get("/api/runs/{config}/{doc_pair}")
    def run_bundle(config: str, doc_pair: str) -> dict:
        if not (_NAME.fullmatch(config) and _NAME.fullmatch(doc_pair)):
            raise HTTPException(400, "Tên cấu hình hoặc cặp văn bản không hợp lệ.")
        try:
            return load_bundle(paths, config, doc_pair)
        except FileNotFoundError as e:
            raise HTTPException(404, f"Không tìm thấy kết quả chạy: {_relative(paths, str(e))}") from e
        except ArtifactError as e:
            name = _relative(paths, f"artifact: {e.path}")
            raise HTTPException(409, f"Không đọc được dữ liệu kết quả đã lưu: {name}.") from e

    @app.post("/api/analyze")
    def analyze(
        old: Annotated[UploadFile | None, File()] = None,
        new: Annotated[UploadFile | None, File()] = None,
    ) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            upload = Path(tmp) / "upload"
            upload.mkdir()
            old_file = _save_upload(old, "cũ", upload / "old")
            new_file = _save_upload(new, "mới", upload / "new")
            try:
                return analyze_upload(paths, cfg_path, old_file, new_file, Path(tmp) / "work")
            except UnknownPairError as e:
                raise HTTPException(422, str(e)) from e
            except CacheMissError as e:
                raise HTTPException(
                    409,
                    f"Thiếu {len(e.keys)} kết quả LLM trong cache nên demo không thể phân tích file này.",
                ) from e
            except ParseError as e:
                raise HTTPException(400, f"Không đọc được cấu trúc văn bản: {e}") from e
            except FileNotFoundError as e:
                raise HTTPException(
                    409, f"Máy demo thiếu file kết quả chạy sẵn: {_relative(paths, str(e))}"
                ) from e
            except ArtifactError as e:
                name = _relative(paths, f"artifact: {e.path}")
                raise HTTPException(409, f"Dữ liệu đã chuẩn bị bị lỗi hoặc không đọc được: {name}.") from e
            except ValueError as e:
                raise HTTPException(400, f"File không hợp lệ: {e}") from e

    if dist is not None and dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")
    return app


def create_default_app() -> FastAPI:
    root = Path(__file__).resolve().parents[1]
    return create_app(Paths(root), root / "configs/full_coverage_idf.yaml", root / "demo/web/dist")
