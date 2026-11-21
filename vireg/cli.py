import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vireg", description="ViReg-Diff pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="chạy một stage của pipeline")
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0
