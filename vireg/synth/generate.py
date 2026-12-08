"""Synthetic document pairs: controlled edits on one parsed tree, with gold known by construction."""

from __future__ import annotations

from random import Random

from vireg.annotate.sheet import has_crossref, units
from vireg.parsing.structure import ParseError, build_tree
from vireg.schemas import DocTree, GoldPair, Label, Node, Side, make_pair_id, short_id
from vireg.synth.transforms import TRANSFORMS, change_number

Case = tuple[DocTree, DocTree, list[GoldPair]]


def _contains(outer_id: str, inner_id: str) -> bool:
    return inner_id == outer_id or inner_id.startswith(outer_id + "/")


def _shorts(tree: DocTree) -> list[str]:
    return [short_id(n.id) for n in tree.nodes]


def apply_edits(tree: DocTree, edits: dict[str, str], doc_pair: str, side: Side) -> DocTree:
    """Replace the body of each edited Khoản (id in `tree` -> new body), then parse again.

    Spans are replaced from the last to the first so earlier offsets stay valid.
    """
    text = tree.text
    nodes = {i: tree.node(i) for i in edits}
    for node_id, node in sorted(nodes.items(), key=lambda kv: kv[1].span.char_start, reverse=True):
        if node.level != "khoan":
            raise ValueError(f"{node_id} is not a Khoản")
        text = text[: node.span.char_start] + edits[node_id] + text[node.span.char_end :]
    return build_tree(text, doc_pair, side, tree.source)


def _old_side(src: DocTree, doc_pair: str) -> DocTree:
    """The source text parsed under a new doc_pair (never by renaming ids)."""
    old = build_tree(src.text, doc_pair, "old", src.source)
    if _shorts(old) != _shorts(src):
        raise ValueError(f"{src.doc_pair}: re-parsing its text gives different ids")
    return old


def _edited_new_side(old: DocTree, edits: dict[str, str]) -> DocTree | None:
    """The new side after `edits`, or None when an edit changed the structure or nothing."""
    try:
        new = apply_edits(old, edits, old.doc_pair, "new")
    except ParseError:
        return None
    if set(_shorts(new)) != set(_shorts(old)):
        return None
    prefix = f"{old.doc_pair}@new/"
    if any(new.node(prefix + short_id(i)).text == old.node(i).text for i in edits):
        return None
    return new


def _gold(
    old: DocTree,
    new: DocTree,
    level: str,
    edits: dict[str, tuple[Label, str]],
    referrers: dict[str, list[str]] | None = None,
) -> list[GoldPair]:
    """One row per unit of `old` at `level`, paired with the node of the same short id in `new`.

    `edits`: edited Khoản id -> (label, evidence). `referrers`: id of a node that cites the edited
    Khoản (or an ancestor) -> the old ids it cites; a row containing one is an indirect change.
    """
    referrers = referrers or {}
    rows = []
    for node in units(old, level):
        hit = [i for i in edits if _contains(node.id, i)]
        label, evidence = edits[hit[0]] if hit else (Label.UNCHANGED, "")
        via = sorted({t for a, targets in referrers.items() if _contains(node.id, a) for t in targets})
        indirect = bool(via) and not hit
        new_id = f"{new.doc_pair}@new/{short_id(node.id)}"
        rows.append(GoldPair(
            pair_id=make_pair_id([node.id], [new_id]), doc_pair=old.doc_pair,
            old_ids=[node.id], new_ids=[new_id], labels=[label],
            indirect=indirect, via_refs=via if indirect else [],
            difficulty="easy", has_crossref=has_crossref(old, node) or indirect,
            annotator="synth", evidence=evidence, split="test",
        ))
    return rows


def make_basic(
    src: DocTree, rng: Random, n_per_kind: int, level: str, prefix: str = "synth"
) -> Case:
    """Edit up to `n_per_kind` Khoản per kind of TRANSFORMS, at most one Khoản per Điều.

    The doc_pair is `<prefix>-basic`."""
    old = _old_side(src, f"{prefix}-basic")
    khoans = [n for n in old.nodes if n.level == "khoan"]
    edits: dict[str, str] = {}
    meta: dict[str, tuple[Label, str]] = {}
    used_dieu: set[str | None] = set()
    new = apply_edits(old, {}, old.doc_pair, "new")
    for kind, (transform, label) in TRANSFORMS.items():
        order = list(khoans)
        rng.shuffle(order)
        done = 0
        for k in order:
            if done >= n_per_kind:
                break
            if k.parent_id in used_dieu:
                continue
            body = transform(k.text, rng)
            if body is None:
                continue
            checked = _edited_new_side(old, {**edits, k.id: body})
            if checked is None:
                continue
            new = checked
            edits[k.id] = body
            meta[k.id] = (label, f"synth:{kind}")
            used_dieu.add(k.parent_id)
            done += 1
    return old, new, _gold(old, new, level, meta)


def _referrers(tree: DocTree, target: Node) -> dict[str, list[str]]:
    """Nodes outside the Điều of `target` that cite it or one of its ancestors -> what they cite."""
    chain = {target.id}
    node = target
    while node.parent_id is not None:
        node = tree.node(node.parent_id)
        chain.add(node.id)
    dieu_id = target.parent_id or target.id
    found = {}
    for n in tree.nodes:
        cited = sorted(set(n.refs) & chain)
        if cited and not _contains(dieu_id, n.id):
            found[n.id] = cited
    return found


def make_xref_cases(
    src: DocTree, rng: Random, max_cases: int, level: str, prefix: str = "synth"
) -> list[Case]:
    """Cases `<prefix>-xref-<i>`: change a number in a Khoản T that another Điều cites.

    The row containing T is MODIFIED_NUMBER; rows containing a citing node are UNCHANGED with
    indirect=True and via_refs = what they cite (T or its Điều); every other row is UNCHANGED.
    """
    order = [n for n in src.nodes if n.level == "khoan"]
    rng.shuffle(order)
    cases: list[Case] = []
    for t in order:
        if len(cases) >= max_cases:
            break
        if not _referrers(src, t):
            continue
        body = change_number(t.text, rng)
        if body is None:
            continue
        doc_pair = f"{prefix}-xref-{len(cases)}"
        old = _old_side(src, doc_pair)
        target = old.node(f"{doc_pair}@old/{short_id(t.id)}")
        new = _edited_new_side(old, {target.id: body})
        if new is None:
            continue
        referrers = _referrers(old, target)
        if not all(
            {short_id(c) for c in cited}
            <= {short_id(r) for r in new.node(f"{doc_pair}@new/{short_id(a)}").refs}
            for a, cited in referrers.items()
        ):
            continue
        gold = _gold(old, new, level, {target.id: (Label.MODIFIED_NUMBER, "synth:number")}, referrers)
        cases.append((old, new, gold))
    return cases
