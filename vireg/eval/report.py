"""Gather runs/<cfg>/metrics.json of several configs into markdown tables."""

import json
from pathlib import Path

from vireg.paths import Paths

SUBSETS = ("all", "easy", "hard")
DASH = "—"

# (title, [(header, section, key)]); key may be dotted: "per_class.REWORDED"
TABLES = [
    ("Ghép cặp", [
        ("R@1", "matching", "R@1"), ("R@3", "matching", "R@3"), ("R@5", "matching", "R@5"),
        ("MRR", "matching", "mrr"), ("P", "matching", "precision"),
        ("R", "matching", "recall"), ("F1", "matching", "f1"),
    ]),
    ("Phân loại", [
        ("macro-F1", "classification", "macro_f1"),
        ("coarse_acc", "classification", "coarse_accuracy"),
        ("F1_REWORDED", "classification", "per_class.REWORDED"),
    ]),
    ("Phát hiện, trích dẫn, chi phí", [
        ("det_R", "detection", "recall"), ("det_P", "detection", "precision"),
        ("node_P", "node_detection", "precision"), ("node_R", "node_detection", "recall"),
        ("node_F1", "node_detection", "f1"),
        ("cit_valid", "citation", "valid_rate"), ("cit_n", "citation", "n"),
        ("n_calls", "ops", "n_calls"), ("prompt_tok", "ops", "prompt_tokens"),
        ("completion_tok", "ops", "completion_tokens"),
        ("latency_ms", "ops", "latency_ms_total"),
    ]),
    ("Gián tiếp", [
        ("n", "indirect", "n"), ("R", "indirect", "recall"), ("P", "indirect", "precision"),
    ]),
]  # fmt: skip


def _cell(value) -> str:
    if value is None:
        return DASH
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def _get(node, key: str):
    for part in key.split("."):
        node = (node or {}).get(part)
    return node


def _table(title: str, columns: list[tuple[str, str, str]], metrics: dict[str, dict]) -> str:
    header = ["config", "subset", "split", "n_gold", *(c[0] for c in columns)]
    lines = [f"## {title}", "", "| " + " | ".join(header) + " |"]
    lines.append("|" + " --- |" * (len(columns) + 4))
    for name, m in metrics.items():
        for subset in SUBSETS:
            head = [name, subset, _cell(m.get("split")), _cell(m.get("n_gold"))]
            cells = [_cell(_get((m.get(section) or {}).get(subset), key)) for _, section, key in columns]
            lines.append("| " + " | ".join([*head, *cells]) + " |")
    return "\n".join(lines)


def write_report(paths: Paths, configs: list[str], out: Path) -> None:
    metrics = {}
    for name in configs:
        path = paths.metrics(name)
        metrics[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    text = "\n\n".join(_table(title, cols, metrics) for title, cols in TABLES) + "\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
