"""Directory layout. Methods only build paths: no mkdir, no existence checks."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    root: Path

    def raw_dir(self, dp: str) -> Path:
        return self.root / "data" / "raw" / dp

    def tree(self, dp: str, side: str) -> Path:
        return self.root / "data" / "parsed" / dp / f"{side}.tree.json"

    def stats(self, dp: str) -> Path:
        return self.root / "data" / "parsed" / dp / "stats.json"

    def run_dir(self, cfg: str, dp: str) -> Path:
        return self.root / "runs" / cfg / dp

    def pairs(self, cfg: str, dp: str) -> Path:
        return self.run_dir(cfg, dp) / "pairs.jsonl"

    def scores(self, cfg: str, dp: str) -> Path:
        return self.run_dir(cfg, dp) / "scores.json"

    def changes(self, cfg: str, dp: str) -> Path:
        return self.run_dir(cfg, dp) / "changes.jsonl"

    def verified(self, cfg: str, dp: str) -> Path:
        return self.run_dir(cfg, dp) / "verified.jsonl"

    def llm_log(self, cfg: str, dp: str, stage: str) -> Path:
        # one log per stage; each stage rewrites its own log atomically on every run
        return self.run_dir(cfg, dp) / f"llm_calls.{stage}.jsonl"

    def metrics(self, cfg: str) -> Path:
        return self.root / "runs" / cfg / "metrics.json"

    def gold_pairs(self, dp: str) -> Path:
        return self.root / "gold" / dp / "pairs.jsonl"

    def annotator_file(self, dp: str, name: str) -> Path:
        return self.root / "gold" / dp / "annotators" / f"{name}.jsonl"

    def llm_cache_dir(self) -> Path:
        return self.root / "cache" / "llm"

    def emb_cache_dir(self) -> Path:
        return self.root / "cache" / "emb"
