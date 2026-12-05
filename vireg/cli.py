import argparse
import sys
from pathlib import Path

from vireg.config import load_config
from vireg.eval.report import write_report
from vireg.llm.client import CacheMissError
from vireg.paths import Paths
from vireg.pipeline import STAGES, StageOpts, run_stage


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vireg", description="ViReg-Diff pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="chạy một stage của pipeline")
    run.add_argument("--config", required=True, help="đường dẫn file YAML cấu hình")
    run.add_argument("--stage", required=True, choices=[*STAGES, "all"])
    run.add_argument("--doc-pair", nargs="+", help="mặc định: cfg.doc_pairs")
    run.add_argument("--cache-only", action="store_true", help="chỉ dùng cache, không gọi LLM thật")
    run.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    report = sub.add_parser("report", help="gom metrics.json của nhiều config thành bảng markdown")
    report.add_argument("--configs", nargs="+", required=True, help="tên config, theo thứ tự hiện")
    report.add_argument("--out", required=True, help="file markdown đầu ra")
    report.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = Paths(Path(args.root) if args.root else Path.cwd())
    if args.command == "report":
        write_report(paths, args.configs, Path(args.out))
        return 0
    cfg = load_config(args.config)
    opts = StageOpts(doc_pairs=args.doc_pair or cfg.doc_pairs, cache_only=args.cache_only)
    try:
        run_stage(args.stage, cfg, paths, opts)
    except NotImplementedError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except CacheMissError as e:
        print(f"error: cache-only: thiếu {len(e.keys)} khóa trong cache, không gọi LLM.", file=sys.stderr)
        for k in e.keys[:10]:
            print(f"  {k}", file=sys.stderr)
        return 3
    return 0
