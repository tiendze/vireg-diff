"""Candidates and lookup tools for the Reference Resolver (S6). Each tool returns an observation string."""

import unicodedata

from vireg.parsing.refs import term_usage
from vireg.schemas import Change, DocTree, Node, Side, short_id

_INDIRECT_LABELS = {"UNCHANGED", "MOVED", "REWORDED"}


def subtree(tree: DocTree, node_id: str) -> list[Node]:
    return [n for n in tree.nodes if n.id == node_id or n.id.startswith(node_id + "/")]


def resolver_candidates(changes: list[Change], trees: dict[Side, DocTree]) -> list[Change]:
    """Changes whose labels[0] says "no direct change" but whose text points elsewhere (refs or glossary terms)."""
    out = []
    for c in changes:
        if not c.labels or str(c.labels[0]) not in _INDIRECT_LABELS:
            continue
        side: Side = "old" if c.old_ids else "new"
        tree = trees[side]
        ids = c.old_ids or c.new_ids
        if any(n.refs or term_usage(n, tree) for i in ids for n in subtree(tree, i)):
            out.append(c)
    return out


class ResolverTools:
    def __init__(self, trees: dict[Side, DocTree], changes: list[Change]):
        self.trees = trees
        self.changes = changes

    def parse_id(self, node_id: str) -> tuple[Side, str] | None:
        """(side, full id) of an existing node; a short id means the old side."""
        nid = node_id.strip().strip("[]")
        side: Side = "old"
        if nid.startswith(("old:", "new:")):
            side, nid = ("new" if nid.startswith("new:") else "old"), nid[4:]
        if "@" in nid:
            side = "new" if nid.split("/", 1)[0].endswith("@new") else "old"
        tree = self.trees[side]
        if "@" not in nid:
            nid = f"{tree.doc_pair}@{side}/{nid}"
        try:
            tree.node(nid)
        except KeyError:
            return None
        return side, nid

    def _ids(self, c: Change, side: Side) -> list[str]:
        return c.old_ids if side == "old" else c.new_ids

    def _find_changes(self, side: Side, nid: str) -> list[Change]:
        """Change containing nid; else the nearest ancestor's; else those of its descendants."""
        direct = [c for c in self.changes if nid in self._ids(c, side)]
        if direct:
            return direct
        parts = nid.split("/")
        for k in range(len(parts) - 1, 1, -1):
            anc = "/".join(parts[:k])
            found = [c for c in self.changes if anc in self._ids(c, side)]
            if found:
                return found
        return [c for c in self.changes if any(i.startswith(nid + "/") for i in self._ids(c, side))]

    @staticmethod
    def _tid(side: Side, nid: str) -> str:
        """Id in tool syntax: d3/k1 for the old side, new:d3/k1 for the new side (what parse_id reads back)."""
        return short_id(nid) if side == "old" else f"new:{short_id(nid)}"

    def _show(self, side: Side, nid: str) -> str:
        n = self.trees[side].node(nid)
        head = f"[{self._tid(side, nid)}] {n.title}".rstrip()
        return f"{head}\n{n.text}"

    def _describe(self, c: Change) -> str:
        old = ", ".join(self._tid("old", i) for i in c.old_ids) or "-"
        new = ", ".join(self._tid("new", i) for i in c.new_ids) or "-"
        return f"Thay đổi (cũ: {old}; mới: {new})\nnhãn: {', '.join(str(l) for l in c.labels)}\ngiải thích: {c.explanation}"

    def get_node(self, node_id: str) -> str:
        parsed = self.parse_id(node_id)
        if parsed is None:
            return f"không tìm thấy: {node_id}"
        side, nid = parsed
        parts = [self._show(side, nid)]
        other: Side = "new" if side == "old" else "old"
        shown: list[str] = []
        for c in self.changes:
            if nid in self._ids(c, side):
                shown += [i for i in self._ids(c, other) if i not in shown]
        parts += [self._show(other, i) for i in shown]
        return "\n\n".join(parts)

    def get_change(self, node_id: str) -> str:
        parsed = self.parse_id(node_id)
        if parsed is None:
            return f"không tìm thấy: {node_id}"
        found = self._find_changes(*parsed)
        if not found:
            return f"không có thay đổi nào chứa: {node_id}"
        return "\n\n".join(self._describe(c) for c in found)

    def get_term(self, term: str) -> str:
        key = unicodedata.normalize("NFC", term).strip().lower()
        parts: list[str] = []
        label_side: tuple[Side, str] | None = None
        for side in ("old", "new"):
            nid = self.trees[side].terms.get(key)
            if nid is None:
                parts.append(f"{side}: không có định nghĩa")
                continue
            parts.append(self._show(side, nid))
            if label_side is None:
                label_side = (side, nid)
        if label_side is None:
            return f"không tìm thấy: {term}"
        found = self._find_changes(*label_side)
        parts.append("\n\n".join(self._describe(c) for c in found) if found else "không có thay đổi nào chứa khoản định nghĩa")
        return "\n\n".join(parts)
