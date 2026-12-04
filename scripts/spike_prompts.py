"""Spike (Phase 2, Task 2.5): send small JSON prompts through LLMClient and report what the model does.

On Kaggle (GPU), from the repo root:
  python scripts/spike_prompts.py --config configs/spike_14b.yaml --n 20
  python scripts/spike_prompts.py --config configs/spike_b1.yaml --long-doc-pair p1
Cache-key fingerprint (must be identical on Kaggle and on the local machine):
  python scripts/spike_prompts.py --fingerprint

Every run appends one JSON line to --out, so the whole spike can be copied back in one block.
"""

import argparse
import importlib.metadata
import json
import sys
import time
from pathlib import Path

from pydantic import BaseModel

from vireg.config import load_config
from vireg.io import read_tree
from vireg.llm.cache import DiskCache, cache_key
from vireg.llm.client import LLMClient
from vireg.paths import Paths
from vireg.schemas import Label


class SpikeOut(BaseModel):
    reasoning: str
    label: Label


class LongOut(BaseModel):
    so_dieu_cu: int
    so_dieu_moi: int


SYSTEM = (
    "Bạn so sánh hai phiên bản của một điều khoản quy chế đào tạo. Chọn đúng 1 nhãn trong: "
    + ", ".join(lb.value for lb in Label)
    + '. Chỉ trả lời bằng một đối tượng JSON dạng {"reasoning": "...", "label": "..."}.'
)

# Synthetic pairs written for this spike (not taken from any gold/dev/test file).
# The expected label is only a rough sanity check, not an evaluation.
PAIRS = [
    ("Sinh viên bị cảnh báo học vụ nếu điểm trung bình học kỳ dưới 1,0.",
     "Sinh viên bị cảnh báo học vụ nếu điểm trung bình học kỳ dưới 1,2.", "MODIFIED_NUMBER"),
    ("Sinh viên phải đăng ký tối thiểu 14 tín chỉ mỗi học kỳ.",
     "Sinh viên phải đăng ký tối thiểu 12 tín chỉ mỗi học kỳ.", "MODIFIED_NUMBER"),
    ("Sinh viên phải nộp học phí trước ngày 15 của tháng đầu học kỳ.",
     "Sinh viên có thể nộp học phí trước ngày 15 của tháng đầu học kỳ.", "MODIFIED_OBLIGATION"),
    ("Giảng viên được phép tổ chức thi trực tuyến.",
     "Giảng viên không được tổ chức thi trực tuyến.", "MODIFIED_OBLIGATION"),
    ("Đơn phúc khảo nộp trong vòng 10 ngày kể từ ngày công bố điểm.",
     "Đơn phúc khảo nộp trong vòng 15 ngày kể từ ngày công bố điểm.", "MODIFIED_DEADLINE"),
    ("Kết quả xét tốt nghiệp được công bố trong 30 ngày.",
     "Kết quả xét tốt nghiệp được công bố trong 20 ngày làm việc.", "MODIFIED_DEADLINE"),
    ("Quy chế này áp dụng đối với sinh viên hệ chính quy.",
     "Quy chế này áp dụng đối với sinh viên hệ chính quy và hệ vừa làm vừa học.", "MODIFIED_SCOPE"),
    ("Học bổng khuyến khích xét cho sinh viên năm thứ hai trở đi.",
     "Học bổng khuyến khích xét cho tất cả sinh viên.", "MODIFIED_SCOPE"),
    ("Sinh viên được xét tốt nghiệp khi tích lũy đủ số tín chỉ.",
     "Sinh viên được xét tốt nghiệp khi tích lũy đủ số tín chỉ và có chứng chỉ ngoại ngữ.", "MODIFIED_CONDITION"),
    ("Sinh viên được miễn học phần nếu có chứng chỉ tương đương.",
     "Sinh viên được miễn học phần nếu có chứng chỉ tương đương còn hiệu lực trong 2 năm.", "MODIFIED_CONDITION"),
    ("Hiệu trưởng ra quyết định công nhận tốt nghiệp.",
     "Quyết định công nhận tốt nghiệp do Hiệu trưởng ban hành.", "REWORDED"),
    ("Sinh viên vắng quá 20% số tiết thì không được dự thi.",
     "Sinh viên không được dự thi nếu vắng mặt quá 20% số tiết.", "REWORDED"),
    ("Mỗi học kỳ có 15 tuần thực học.",
     "Mỗi học kỳ có 15 tuần thực học.", "UNCHANGED"),
    ("Điểm học phần được làm tròn đến một chữ số thập phân.",
     "Điểm học phần được làm tròn đến một chữ số thập phân.", "UNCHANGED"),
    ("", "Sinh viên được bảo lưu kết quả học tập tối đa 2 năm.", "ADDED"),
    ("", "Trường tổ chức học kỳ hè cho sinh viên học lại.", "ADDED"),
    ("Sinh viên phải tham gia sinh hoạt công dân đầu khóa.", "", "DELETED"),
    ("Kết quả rèn luyện được dùng để xét học bổng.", "", "DELETED"),
    ("Thời gian tối đa hoàn thành khóa học là 6 năm.",
     "Thời gian tối đa hoàn thành khóa học là 8 năm.", "MODIFIED_NUMBER"),
    ("Sinh viên được đăng ký học vượt.",
     "Sinh viên được đăng ký học vượt nếu điểm trung bình tích lũy từ 3,2 trở lên.", "MODIFIED_CONDITION"),
]


def _messages(old: str, new: str) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"BẢN CŨ:\n{old or '(không có)'}\n\nBẢN MỚI:\n{new or '(không có)'}"},
    ]


def _versions() -> dict:
    out = {"python": sys.version.split()[0]}
    for pkg in ("pydantic", "vllm", "torch", "transformers"):
        try:
            out[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            out[pkg] = None
    return out


def _resolve_revision(model: str, revision: str) -> str | None:
    """Exact commit sha behind `revision` on Hugging Face, to pin model_version after the spike."""
    try:
        from huggingface_hub import HfApi

        return HfApi().model_info(model, revision=revision).sha
    except (ImportError, OSError) as err:  # informational only: offline, no package, unknown repo
        return f"unresolved: {type(err).__name__}"


def fingerprint() -> str:
    """Cache key of a fixed request. Differs between machines if pydantic changes its JSON schema output."""
    params = {"temperature": 0.0, "max_tokens": 16, "json_schema": SpikeOut.model_json_schema(), "extra": {}}
    return cache_key("vllm", "fingerprint", "rev", [{"role": "user", "content": "Điều 1"}], params)


def _write(out: Path, record: dict) -> None:
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(record, ensure_ascii=False, indent=1))


def run_prompts(client: LLMClient, n: int) -> dict:
    pairs = (PAIRS * (n // len(PAIRS) + 1))[:n]
    start = time.perf_counter()
    results = client.complete_batch([(_messages(o, nw), SpikeOut) for o, nw, _ in pairs])
    wall = time.perf_counter() - start
    valid = [(o, exp) for (o, _), (_, _, exp) in zip(results, pairs) if o is not None]
    fresh = [lg for _, lg in results if not lg.cached]
    gen_tokens = sum(lg.completion_tokens for lg in fresh)
    # backends time only generation (vLLM loads the model before its timer starts), so the sum of
    # latencies is generation time; wall_s also includes downloading and loading the model
    gen_s = sum(lg.latency_ms for lg in fresh) / 1000
    return {
        "n": n,
        "schema_valid": len(valid),
        "schema_valid_rate": round(len(valid) / n, 3),
        "khop_nhan_du_kien": sum(o.label.value == exp for o, exp in valid),
        "cached": n - len(fresh),
        "wall_s_gom_tai_model": round(wall, 2),
        "gen_s": round(gen_s, 2),
        "gen_tokens_per_s": round(gen_tokens / gen_s, 1) if gen_s > 0 else None,
        "avg_prompt_tokens": round(sum(lg.prompt_tokens for _, lg in results) / n, 1),
        "avg_completion_tokens": round(sum(lg.completion_tokens for _, lg in results) / n, 1),
        "loi_vi_du": [lg.error for _, lg in results if lg.error][:3],
    }


def run_long(client: LLMClient, paths: Paths, dp: str) -> dict:
    old, new = read_tree(paths.tree(dp, "old")), read_tree(paths.tree(dp, "new"))
    messages = [
        {"role": "system", "content": 'Đếm số Điều của mỗi văn bản. Chỉ trả lời JSON {"so_dieu_cu": ..., "so_dieu_moi": ...}.'},
        {"role": "user", "content": f"VĂN BẢN CŨ:\n{old.text}\n\nVĂN BẢN MỚI:\n{new.text}"},
    ]
    record = {"doc_pair": dp, "chars": len(old.text) + len(new.text),
              "dieu_that": [len(old.nodes_at("dieu")), len(new.nodes_at("dieu"))]}
    try:
        out, log = client.complete(messages, LongOut)
    except (ValueError, RuntimeError) as err:  # e.g. prompt longer than max_model_len, CUDA OOM
        record.update(ok=False, error=f"{type(err).__name__}: {str(err)[:300]}")
        return record
    record.update(ok=out is not None, prompt_tokens=log.prompt_tokens, gen_s=round(log.latency_ms / 1000, 1),
                  tra_loi=out.model_dump() if out else None, error=log.error)
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--long-doc-pair", help="send one prompt with both whole documents (B1 size test)")
    ap.add_argument("--fingerprint", action="store_true")
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="spike_results.jsonl")
    args = ap.parse_args(argv)

    if args.fingerprint:
        print(fingerprint())
        return 0
    if not args.config:
        ap.error("--config is required")

    cfg = load_config(args.config)
    paths = Paths(Path(args.root))
    test = f"long-{args.long_doc_pair}" if args.long_doc_pair else "prompts"
    client = LLMClient(cfg.llm, DiskCache(paths.llm_cache_dir()), paths.llm_log(cfg.name, "spike", test))
    # only vLLM models are Hugging Face repos; an Ollama tag like "qwen2.5:7b" is not a valid repo id
    sha = _resolve_revision(cfg.llm.model, cfg.llm.model_version) if cfg.llm.backend == "vllm" else None
    record = {"config": cfg.name, "test": test, "model": cfg.llm.model, "model_version": cfg.llm.model_version,
              "resolved_sha": sha, "extra": cfg.llm.extra, "versions": _versions(), "fingerprint": fingerprint()}
    if not args.long_doc_pair:
        record["n"] = args.n
    if args.long_doc_pair:
        record.update(run_long(client, paths, args.long_doc_pair))
    else:
        record.update(run_prompts(client, args.n))
    client.write_log()
    _write(Path(args.out), record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
