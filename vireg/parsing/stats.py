"""Per-document counts for data/parsed/<doc_pair>/stats.json (PRD FR-05)."""

from collections import Counter

from vireg.schemas import DocTree


def tree_stats(tree: DocTree) -> dict[str, int]:
    levels = Counter(node.level for node in tree.nodes)
    return {
        "chars": len(tree.text),
        "chuong": levels["chuong"],
        "dieu": levels["dieu"],
        "khoan": levels["khoan"],
        "diem": levels["diem"],
        "nodes_with_refs": sum(1 for node in tree.nodes if node.refs),
        "terms": len(tree.terms),
    }
