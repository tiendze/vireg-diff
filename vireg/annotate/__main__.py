"""python -m vireg.annotate export|candidates|import|finalize (Tasks 1.6–1.8).

  python -m vireg.annotate finalize --doc-pair p1 --sheet gold/p1/work/sheet_duyet_thuan.csv
      --annotator thuan --trial gold/p1/work/sheet_chot.csv --trial-annotator thuan
      -> gold/p1/pairs.jsonl + gold/trial_node_ids.txt

  python -m vireg.annotate export --doc-pair p1 --level khoan
      -> gold/p1/work/sheet.csv + gold/p1/work/new_nodes.csv
  python -m vireg.annotate candidates --doc-pair p1
      -> gold/p1/work/candidates.csv (Khoản mới ứng viên, không gợi ý nhãn)
  python -m vireg.annotate import --doc-pair p1 --sheet gold/p1/work/sheet_thuan.csv --annotator thuan
      -> gold/p1/annotators/thuan.jsonl
"""

import argparse
import sys
from pathlib import Path

from vireg.annotate.candidates import export_candidates
from vireg.annotate.finalize import finalize
from vireg.annotate.sheet import (
    ANNOTATOR_NAME,
    LEVELS,
    SheetError,
    count_unannotated,
    export_sheet,
    import_sheet,
)
from vireg.io import read_tree, write_jsonl
from vireg.paths import Paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m vireg.annotate",
                                     description="xuất/nhập bảng gán nhãn")
    sub = parser.add_subparsers(dest="command", required=True)
    exp = sub.add_parser("export", help="xuất sheet.csv và new_nodes.csv để gán nhãn")
    exp.add_argument("--doc-pair", required=True)
    exp.add_argument("--level", required=True, choices=LEVELS, help="mức ghép (quyết định D1)")
    exp.add_argument("--out", help="thư mục ghi (mặc định: gold/<doc_pair>/work)")
    exp.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    cand = sub.add_parser("candidates",
                          help="xuất candidates.csv: Khoản mới ứng viên cho mỗi Khoản cũ (không gợi ý nhãn)")
    cand.add_argument("--doc-pair", required=True)
    cand.add_argument("--level", default="khoan", choices=LEVELS)
    cand.add_argument("--top", type=int, default=3, help="số ứng viên mỗi hàng (mặc định 3)")
    cand.add_argument("--out", help="thư mục ghi (mặc định: gold/<doc_pair>/work)")
    cand.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    imp = sub.add_parser("import", help="đọc sheet đã điền, ghi gold/<dp>/annotators/<tên>.jsonl")
    imp.add_argument("--doc-pair", required=True)
    imp.add_argument("--sheet", required=True)
    imp.add_argument("--annotator", required=True, help="tên người gán, ví dụ thuan")
    imp.add_argument("--level", choices=LEVELS, help="mặc định: tự nhận ra từ id trong sheet")
    imp.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    fin = sub.add_parser("finalize", help="gộp sheet gán thử đã chốt + sheet đã duyệt thành gold")
    fin.add_argument("--doc-pair", required=True)
    fin.add_argument("--sheet", required=True, help="sheet đã duyệt (hàng gán thử để trống)")
    fin.add_argument("--annotator", required=True, help="tên ghi vào cặp của sheet đã duyệt")
    fin.add_argument("--trial", help="sheet chỉ chứa các hàng gán thử đã chốt (split dev)")
    fin.add_argument("--trial-annotator", default="gold",
                     help="tên ghi vào cặp gán thử (mặc định: gold)")
    fin.add_argument("--level", default="khoan", choices=LEVELS)
    fin.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    return parser


def _write_trial_nodes(path: Path, dp: str, nodes: set[str]) -> None:
    """Replace this doc pair's lines in gold/trial_node_ids.txt, keep the other doc pairs'."""
    keep = []
    if path.exists():
        keep = [x for x in path.read_text(encoding="utf-8").split() if not x.startswith(dp + "@")]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{x}\n" for x in sorted(set(keep) | nodes)), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = Paths(Path(args.root) if args.root else Path.cwd())
    dp = args.doc_pair
    old, new = read_tree(paths.tree(dp, "old")), read_tree(paths.tree(dp, "new"))

    if args.command == "export":
        out = Path(args.out) if args.out else paths.root / "gold" / dp / "work"
        sheet, new_sheet = export_sheet(old, new, args.level, out)
        print(f"đã ghi {sheet} và {new_sheet}")
        print(f"chép {sheet.name} thành sheet_<tên>.csv rồi điền; không sửa new_nodes.csv")
        return 0

    if args.command == "candidates":
        out = Path(args.out) if args.out else paths.root / "gold" / dp / "work"
        path = export_candidates(old, new, args.level, out, args.top)
        print(f"đã ghi {path}: hàng N ứng với hàng N của sheet.csv; chỉ là gợi ý, tự đọc rồi quyết")
        return 0

    if args.command == "finalize":
        for name in (args.annotator, args.trial_annotator):
            if not ANNOTATOR_NAME.match(name):
                print(f"error: tên người gán {name!r} chỉ gồm chữ, số, '_' hoặc '-'",
                      file=sys.stderr)
                return 2
        try:
            pairs, trial_nodes = finalize(old, new, Path(args.sheet), args.annotator,
                                          Path(args.trial) if args.trial else None, args.level,
                                          args.trial_annotator)
        except SheetError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        write_jsonl(paths.gold_pairs(dp), pairs)
        _write_trial_nodes(paths.root / "gold" / "trial_node_ids.txt", dp, trial_nodes)
        n_dev = sum(p.split == "dev" for p in pairs)
        n_add = sum(p.labels == ["ADDED"] for p in pairs)
        print(f"đã ghi {len(pairs)} cặp vào {paths.gold_pairs(dp)} "
              f"({n_dev} cặp gán thử split=dev, {n_add} cặp ADDED)")
        return 0

    if not ANNOTATOR_NAME.match(args.annotator):
        print(f"error: tên người gán {args.annotator!r} chỉ gồm chữ, số, '_' hoặc '-'",
              file=sys.stderr)
        return 2
    sheet = Path(args.sheet)
    try:
        pairs = import_sheet(sheet, old, new, args.annotator, args.level)
    except SheetError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    out = paths.annotator_file(dp, args.annotator)
    write_jsonl(out, pairs)
    print(f"đã ghi {len(pairs)} cặp vào {out}")
    left = count_unannotated(sheet)
    if left:
        print(f"còn {left} hàng chưa gán; chưa sinh cặp ADDED tự động (gán hết rồi import lại)")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
