"""Classification, detection, indirect, citation and ops metrics. Callers pass only the gold rows
to score; nothing here filters by split. Results hold plain Python values so they dump to JSON."""

from sklearn.metrics import f1_score

from vireg.schemas import Change, DocTree, GoldPair, Label, LLMCallLog

NAN = float("nan")
LABELS = [str(lab) for lab in Label]
CONFUSION_LABELS = LABELS + ["NO_MATCH", "ERROR"]
NOT_DETECTED = {"UNCHANGED", "NO_MATCH", "ERROR"}

Aligned = list[tuple[GoldPair, Change | None, str]]


def align_changes(changes: list[Change], gold: list[GoldPair]) -> Aligned:
    by_pair: dict[str, Change] = {}
    for c in changes:
        by_pair.setdefault(c.pair_id, c)
    mentioned = {i for c in changes for i in c.old_ids + c.new_ids}
    failed_run = {c.doc_pair for c in changes if not (c.old_ids or c.new_ids) and c.error}
    out: Aligned = []
    for g in gold:
        c = by_pair.get(g.pair_id)
        if c is not None:
            pred = str(c.labels[0]) if c.labels else "ERROR"
        elif g.doc_pair in failed_run:
            pred = "ERROR"
        elif mentioned.isdisjoint(g.old_ids + g.new_ids):
            pred = "UNCHANGED"
        else:
            pred = "NO_MATCH"
        out.append((g, c, pred))
    return out


def _coarse(label: str) -> str:
    return "MODIFIED" if label.startswith("MODIFIED_") else label


def classification_metrics(aligned: Aligned) -> dict:
    y_true = [str(g.labels[0]) for g, _, _ in aligned]
    y_pred = [p for _, _, p in aligned]
    present = [lab for lab in LABELS if lab in y_true]
    per_class: dict[str, float] = {}
    if present:
        f1s = f1_score(y_true, y_pred, labels=present, average=None, zero_division=0)
        per_class = dict(zip(present, (float(f) for f in f1s), strict=True))
    matrix = [[0] * len(CONFUSION_LABELS) for _ in CONFUSION_LABELS]
    for t, p in zip(y_true, y_pred, strict=True):
        matrix[CONFUSION_LABELS.index(t)][CONFUSION_LABELS.index(p)] += 1
    coarse_hits = sum(_coarse(t) == _coarse(p) for t, p in zip(y_true, y_pred, strict=True))
    return {
        "macro_f1": sum(per_class.values()) / len(per_class) if per_class else NAN,
        "per_class": per_class,
        "confusion": {"labels": list(CONFUSION_LABELS), "matrix": matrix},
        "coarse_accuracy": coarse_hits / len(y_true) if y_true else NAN,
    }


def _precision_recall(gold_pos: list[bool], pred_pos: list[bool]) -> dict[str, float]:
    n_gold, n_pred = sum(gold_pos), sum(pred_pos)
    tp = sum(g and p for g, p in zip(gold_pos, pred_pos, strict=True))
    return {
        "precision": tp / n_pred if n_pred else (0.0 if n_gold else NAN),
        "recall": tp / n_gold if n_gold else NAN,
    }


def detection_metrics(aligned: Aligned) -> dict[str, float]:
    return _precision_recall(
        [str(g.labels[0]) != "UNCHANGED" for g, _, _ in aligned],
        [p not in NOT_DETECTED for _, _, p in aligned],
    )


def indirect_metrics(aligned: Aligned) -> dict:
    rows = [(g, c) for g, c, _ in aligned if g.has_crossref]
    m = _precision_recall(
        [g.indirect for g, _ in rows], [c is not None and c.indirect for _, c in rows]
    )
    return {**m, "n": len(rows)}


def citation_accuracy(changes: list[Change], trees: dict[tuple[str, str], DocTree]) -> dict:
    n = valid = 0
    for c in changes:
        for ct in c.citations:
            text = trees[(c.doc_pair, ct.side)].text
            n += 1
            valid += (
                ct.char_start >= 0
                and bool(ct.quote)
                and text[ct.char_start : ct.char_end] == ct.quote
            )
    return {"n": n, "valid_rate": valid / n if n else NAN}


def ops_metrics(logs: list[LLMCallLog]) -> dict:
    total = sum(entry.latency_ms for entry in logs)
    return {
        "n_calls": len(logs),
        "n_cached": sum(entry.cached for entry in logs),
        "n_errors": sum(entry.error is not None for entry in logs),
        "prompt_tokens": sum(entry.prompt_tokens for entry in logs),
        "completion_tokens": sum(entry.completion_tokens for entry in logs),
        "latency_ms_total": total,
        "latency_ms_mean": total / len(logs) if logs else NAN,
    }
