"""Runs the real parse -> classify -> verify stages, cache-only, on two uploaded files in a work dir."""

import shutil
from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path

from demo.artifacts import ArtifactError, load_rows, load_tree
from demo.bundle import build_bundle
from vireg.config import load_config
from vireg.io import read_jsonl, read_tree
from vireg.parsing.extract import SUPPORTED, extract_text
from vireg.parsing.normalize import normalize_text
from vireg.paths import Paths
from vireg.pipeline import StageOpts, run_stage
from vireg.schemas import Change, LLMCallLog, Pair


class UnknownPairError(ValueError):
    """The uploaded texts match no doc pair the demo has cached runs for."""


@dataclass(frozen=True)
class DemoPaths(Paths):
    """Paths whose input and output for one doc pair live in `work`; everything else is the real repo.

    Other doc pairs still resolve to the repo (few-shot C2 reads the trees of p2 and p3), and the
    LLM cache and gold stay the repo's, so the demo only ever reads them.
    """

    work: Path
    dp: str

    def _w(self) -> Paths:
        return Paths(self.work)

    def raw_dir(self, dp: str) -> Path:
        return self._w().raw_dir(dp) if dp == self.dp else super().raw_dir(dp)

    def tree(self, dp: str, side: str) -> Path:
        return self._w().tree(dp, side) if dp == self.dp else super().tree(dp, side)

    def stats(self, dp: str) -> Path:
        return self._w().stats(dp) if dp == self.dp else super().stats(dp)

    def run_dir(self, cfg: str, dp: str) -> Path:
        return self._w().run_dir(cfg, dp) if dp == self.dp else super().run_dir(cfg, dp)


def identify_pair(paths: Paths, doc_pairs: list[str], old_text: str, new_text: str) -> str | None:
    """First doc pair whose parsed old and new trees carry exactly these texts; None if there is none."""
    for dp in doc_pairs:
        old_path, new_path = paths.tree(dp, "old"), paths.tree(dp, "new")
        if not (old_path.exists() and new_path.exists()):
            continue
        if load_tree(old_path).text == old_text and load_tree(new_path).text == new_text:
            return dp
    return None


def _llm_step(paths: Paths, cfg_name: str, dp: str, stage: str) -> dict:
    log = paths.llm_log(cfg_name, dp, stage)
    calls = read_jsonl(log, LLMCallLog) if log.exists() else []
    return {"name": stage, "detail": f"{len(calls)} lượt gọi LLM"}


def analyze_upload(paths: Paths, cfg_path: Path, old_file: Path, new_file: Path, work: Path) -> dict:
    """Parse, classify and verify the two files from the LLM cache only; every output goes under `work`."""
    suffixes = {}
    for side, f in (("old", old_file), ("new", new_file)):
        suffixes[side] = f.suffix.lower()
        if suffixes[side] not in SUPPORTED:
            raise ValueError(f"unsupported file type {f.suffix!r}: {f.name} (supported: {SUPPORTED})")
    cfg = load_config(cfg_path)
    old_text = normalize_text(extract_text(old_file))
    new_text = normalize_text(extract_text(new_file))
    dp = identify_pair(paths, cfg.doc_pairs, old_text, new_text)
    if dp is None:
        raise UnknownPairError(
            "Không nhận ra cặp văn bản này: demo chỉ hỗ trợ các cặp p1–p5 đã chạy sẵn. "
            "Hãy kiểm tra lại thứ tự bản cũ và bản mới."
        )
    match_name = cfg.classify.match_from or cfg.name
    pairs_src = paths.pairs(match_name, dp)
    if not pairs_src.exists():
        raise FileNotFoundError(f"missing pairs file: {pairs_src}")
    pair_count = len(load_rows(pairs_src, Pair))

    demo = DemoPaths(root=paths.root, work=work, dp=dp)
    raw_dir = demo.raw_dir(dp)
    raw_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(old_file, raw_dir / f"old{suffixes['old']}")
    shutil.copyfile(new_file, raw_dir / f"new{suffixes['new']}")
    pairs_dst = demo.pairs(match_name, dp)
    pairs_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pairs_src, pairs_dst)

    opts = StageOpts([dp], cache_only=True)
    run_stage("parse", cfg, demo, opts)
    for stage in ("classify", "verify"):
        try:
            run_stage(stage, cfg, demo, opts)
        except (JSONDecodeError, UnicodeDecodeError) as error:
            raise ArtifactError(paths.llm_cache_dir()) from error

    old, new = read_tree(demo.tree(dp, "old")), read_tree(demo.tree(dp, "new"))
    changes = read_jsonl(demo.verified(cfg.name, dp), Change)
    bundle = build_bundle(cfg.name, dp, old, new, changes, source="upload")
    bundle["steps"] = [
        {"name": "parse", "detail": f"bản cũ {len(old.nodes)} node, bản mới {len(new.nodes)} node"},
        {"name": "match", "detail": f"{pair_count} cặp điều khoản"},
        _llm_step(demo, cfg.name, dp, "classify"),
        _llm_step(demo, cfg.name, dp, "verify"),
    ]
    return bundle
