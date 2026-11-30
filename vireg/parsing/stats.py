"""Per-document counts for data/parsed/<doc_pair>/stats.json (PRD FR-05)."""

from collections import Counter

from vireg.parsing.refs import unresolved_refs
from vireg.schemas import DocTree


def tree_stats(tree: DocTree) -> dict[str, int]:
    levels = Counter(node.level for node in tree.nodes)
    ids = {node.id for node in tree.nodes}
    # a reference sits in the text of a Điều, its Khoản and its Điểm: count each place in
    # tree.text once
    unresolved = {
        node.span.char_start + offset
        for node in tree.nodes
        for offset, _ in unresolved_refs(node, ids)
    }
    return {
        "chars": len(tree.text),
        "chuong": levels["chuong"],
        "dieu": levels["dieu"],
        "khoan": levels["khoan"],
        "diem": levels["diem"],
        "nodes_with_refs": sum(1 for node in tree.nodes if node.refs),
        "unresolved_refs": len(unresolved),
        "terms": len(tree.terms),
    }
