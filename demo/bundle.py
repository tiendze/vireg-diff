"""Builds the JSON bundle the web demo displays. Pure Python, no web framework."""

from vireg.io import read_jsonl, read_tree
from vireg.paths import Paths
from vireg.schemas import Change, DocTree, Side


def spans_for(change: Change, side: Side, tree: DocTree) -> list[tuple[int, int]]:
    """Character spans to highlight on one side: its nodes plus its located citations."""
    spans: set[tuple[int, int]] = set()
    known = {n.id: n for n in tree.nodes}
    for node_id in change.old_ids if side == "old" else change.new_ids:
        node = known.get(node_id)
        if node is not None:
            spans.add((node.span.char_start, node.span.char_end))
    for c in change.citations:
        if c.side == side and 0 <= c.char_start < c.char_end <= len(tree.text):
            spans.add((c.char_start, c.char_end))
    return sorted(spans)


def _tree_view(tree: DocTree) -> dict:
    return {
        "text": tree.text,
        "nodes": [
            {
                "id": n.id,
                "level": n.level,
                "number": n.number,
                "title": n.title,
                "span": [n.span.char_start, n.span.char_end],
            }
            for n in tree.nodes
        ],
    }


def _change_view(change: Change, old: DocTree, new: DocTree) -> dict:
    data = change.model_dump(mode="json")
    return {
        "pair_id": data["pair_id"],
        "old_ids": data["old_ids"],
        "new_ids": data["new_ids"],
        "labels": data["labels"],
        "indirect": data["indirect"],
        "via_refs": data["via_refs"],
        "explanation": data["explanation"],
        "citations": data["citations"],
        "verify_notes": data["verify_notes"],
        "error": data["error"],
        "method": data["method"],
        "spans": {
            "old": [list(s) for s in spans_for(change, "old", old)],
            "new": [list(s) for s in spans_for(change, "new", new)],
        },
    }


def build_bundle(
    config: str,
    doc_pair: str,
    old: DocTree,
    new: DocTree,
    changes: list[Change],
    source: str,
) -> dict:
    """source is "verified", "changes" or "upload". Every change is kept, errors included."""
    return {
        "config": config,
        "doc_pair": doc_pair,
        "source": source,
        "old": _tree_view(old),
        "new": _tree_view(new),
        "changes": [_change_view(c, old, new) for c in changes],
    }


def load_bundle(paths: Paths, config: str, doc_pair: str) -> dict:
    """Read verified.jsonl if present, else changes.jsonl. Raises FileNotFoundError."""
    tree_paths = [paths.tree(doc_pair, side) for side in ("old", "new")]
    for p in tree_paths:
        if not p.exists():
            raise FileNotFoundError(f"missing tree file: {p}")
    verified, plain = paths.verified(config, doc_pair), paths.changes(config, doc_pair)
    if verified.exists():
        source, path = "verified", verified
    elif plain.exists():
        source, path = "changes", plain
    else:
        raise FileNotFoundError(f"missing run file: {verified} or {plain}")
    old, new = (read_tree(p) for p in tree_paths)
    return build_bundle(config, doc_pair, old, new, read_jsonl(path, Change), source)


def list_runs(paths: Paths) -> list[dict]:
    """Configs under runs/ that have at least one doc_pair with run output and both trees."""
    runs_dir = paths.root / "runs"
    if not runs_dir.is_dir():
        return []
    result = []
    for cfg_dir in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        doc_pairs = sorted(
            dp.name
            for dp in cfg_dir.iterdir()
            if dp.is_dir()
            and (
                paths.changes(cfg_dir.name, dp.name).exists()
                or paths.verified(cfg_dir.name, dp.name).exists()
            )
            and paths.tree(dp.name, "old").exists()
            and paths.tree(dp.name, "new").exists()
        )
        if doc_pairs:
            result.append({"config": cfg_dir.name, "doc_pairs": doc_pairs})
    return result
