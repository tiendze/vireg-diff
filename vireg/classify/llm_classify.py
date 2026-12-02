"""C1/C2: classify pairs with the LLM. Rule cases (one side empty, identical text) never call it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vireg.classify.citations import pair_scope, to_citations
from vireg.classify.outputs import C1Output, C2Output
from vireg.classify.prompts import build_messages
from vireg.eval.b0 import _obligations, same_position, side_nodes, side_text
from vireg.schemas import Change, Citation, DocTree, GoldPair, Label, Node, Pair, short_id

if TYPE_CHECKING:
    from vireg.llm.client import LLMClient

# order of the first label (annotation guide, section 5); MOVED always goes last
PRIORITY = [
    Label.MODIFIED_OBLIGATION,
    Label.MODIFIED_SCOPE,
    Label.MODIFIED_CONDITION,
    Label.MODIFIED_DEADLINE,
    Label.MODIFIED_NUMBER,
    Label.REWORDED,
    Label.MOVED,
]
ALONE = {Label.UNCHANGED, Label.ADDED, Label.DELETED}


def renumbered(pair: Pair) -> bool:
    """Some old node lost its number (guide L3, G5): a split whose main target keeps the number is
    not MOVED, a merge where any row changes number is."""
    new_short = {short_id(i) for i in pair.new_ids}
    return any(short_id(i) not in new_short for i in pair.old_ids)


def normalize_labels(raw: list[str], moved: bool) -> list[Label]:
    """Apply the guide's label rules to an LLM answer: dedupe, priority order, no REWORDED next to
    MODIFIED_*, UNCHANGED alone. MOVED is decided by the numbering, not by the LLM."""
    labels = [x for x in dict.fromkeys(Label(x) for x in raw) if x is not Label.MOVED]
    rest = [x for x in labels if x not in ALONE]
    if any(x.value.startswith("MODIFIED_") for x in rest):
        rest = [x for x in rest if x is not Label.REWORDED]
    rest = sorted(rest, key=PRIORITY.index)
    if moved:
        return rest + [Label.MOVED]
    return rest or [Label.UNCHANGED]


def obligation_guard(labels: list[Label], pair: Pair, old: DocTree, new: DocTree) -> list[Label]:
    """Guide G4: OBLIGATION needs a change in the modal words ("phải", "được", "có thể", "không
    được"). Same counts on both sides -> drop it; if nothing else is left the text still differs,
    so the pair is REWORDED (MOVED stays last)."""
    if Label.MODIFIED_OBLIGATION not in labels:
        return labels
    if _obligations(side_text(side_nodes(old, pair.old_ids))) != _obligations(
        side_text(side_nodes(new, pair.new_ids))
    ):
        return labels
    rest = [x for x in labels if x is not Label.MODIFIED_OBLIGATION]
    if not [x for x in rest if x is not Label.MOVED]:
        rest = [Label.REWORDED] + rest
    return rest


def _full_citations(trees: list[tuple[DocTree, list[Node]]]) -> list[Citation]:
    return [
        Citation(side=t.side, node_id=n.id, quote=n.text, char_start=n.span.char_start, char_end=n.span.char_end)
        for t, nodes in trees
        for n in nodes
        if n.text
    ]


def rule_change(pair: Pair, old: DocTree, new: DocTree, method: str) -> Change | None:
    """ADDED/DELETED, or identical text (G1 = B: same position UNCHANGED, otherwise MOVED)."""
    old_nodes, new_nodes = side_nodes(old, pair.old_ids), side_nodes(new, pair.new_ids)
    if not pair.old_ids:
        label = Label.ADDED
    elif not pair.new_ids:
        label = Label.DELETED
    elif side_text(old_nodes) == side_text(new_nodes):  # difflib ratio == 1
        label = Label.UNCHANGED if same_position(old, old_nodes, new, new_nodes) else Label.MOVED
    else:
        return None
    return Change(
        pair_id=pair.pair_id,
        doc_pair=pair.doc_pair,
        old_ids=pair.old_ids,
        new_ids=pair.new_ids,
        labels=[label],
        citations=_full_citations([(old, old_nodes), (new, new_nodes)]),
        method=f"{method}+rule",
    )


def classify_pairs(
    pairs: list[Pair],
    old: DocTree,
    new: DocTree,
    method: str,
    client: LLMClient,
    fewshot: list[tuple[GoldPair, str, str]] = [],  # noqa: B006 (never mutated)
) -> list[Change]:
    """One Change per pair, same order. All LLM pairs go to the backend in a single batch."""
    schema = C2Output if method == "c2" else C1Output
    out: list[Change | None] = [rule_change(p, old, new, method) for p in pairs]
    todo = [i for i, c in enumerate(out) if c is None]
    items = [(build_messages(pairs[i], old, new, method, fewshot), schema) for i in todo]
    results = client.complete_batch(items) if items else []
    trees = {"old": old, "new": new}
    for i, (parsed, log) in zip(todo, results):
        p = pairs[i]
        change = Change(
            pair_id=p.pair_id,
            doc_pair=p.doc_pair,
            old_ids=p.old_ids,
            new_ids=p.new_ids,
            labels=[],
            llm_calls=[log.cache_key],
            method=method,
            error=log.error,
        )
        if parsed is not None:
            allowed = pair_scope(old, p.old_ids) | pair_scope(new, p.new_ids)
            labels = normalize_labels(parsed.labels, renumbered(p))
            change.labels = obligation_guard(labels, p, old, new)
            change.explanation = parsed.explanation
            change.citations = to_citations(parsed.citations, trees, allowed)
        out[i] = change
    return out  # type: ignore[return-value]
