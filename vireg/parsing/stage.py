"""Stage ① parse: data/raw/<doc_pair>/{old,new}.<ext> -> data/parsed/<doc_pair>/{old,new}.tree.json.

Also writes data/parsed/<doc_pair>/stats.json. Supported extensions: see extract.SUPPORTED.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from vireg.io import write_tree
from vireg.parsing.extract import SUPPORTED, extract_text
from vireg.parsing.normalize import normalize_text
from vireg.parsing.stats import tree_stats
from vireg.parsing.structure import ParseError, build_tree, numbering_warnings
from vireg.schemas import Side

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts

SIDES: tuple[Side, ...] = ("old", "new")


def _side_of(path: Path) -> str:
    # "old.docx" -> "old"; "old.Văn-bản-hợp-nhất-17.docx" -> "old" (anything may follow the side)
    return path.name.split(".", 1)[0].lower()


def find_raw_file(raw_dir: Path, side: str) -> Path:
    """The single file named <side>.<ext> or <side>.<anything>.<ext> in raw_dir.

    Examples: old.docx, new.html, old.43_2007_QD-BGDDT.docx.
    """
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"missing raw directory: {raw_dir}")
    matches = [
        p for p in raw_dir.iterdir()
        if p.is_file() and _side_of(p) == side and p.suffix.lower() in SUPPORTED
    ]
    if not matches:
        wanted = ", ".join(f"{side}[.<name>]{ext}" for ext in SUPPORTED)
        raise FileNotFoundError(
            f"no raw file for side {side!r} in {raw_dir} (expected one of: {wanted})"
        )
    if len(matches) > 1:
        names = ", ".join(sorted(p.name for p in matches))
        raise ValueError(f"more than one raw file for side {side!r} in {raw_dir}: {names}")
    return matches[0]


def _source_label(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    for doc_pair in opts.doc_pairs:
        stats: dict[str, object] = {"doc_pair": doc_pair}
        warnings: dict[str, list[str]] = {}
        for side in SIDES:
            src = find_raw_file(paths.raw_dir(doc_pair), side)
            text = normalize_text(extract_text(src))
            tree = build_tree(text, doc_pair, side, _source_label(src, paths.root))
            if not tree.nodes_at("dieu"):
                raise ParseError(f"{src.name}: no 'Điều N.' line found; is this a regulation text?")
            write_tree(paths.tree(doc_pair, side), tree)
            stats[side] = tree_stats(tree)
            print(f"parse {doc_pair}/{side}: {stats[side]}")
            warnings[side] = numbering_warnings(tree)
            for message in warnings[side]:
                print(f"warning {doc_pair}/{side}: {message}")
        stats["warnings"] = warnings
        stats_path = paths.stats(doc_pair)
        stats_path.parent.mkdir(parents=True, exist_ok=True)
        stats_path.write_text(
            json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
