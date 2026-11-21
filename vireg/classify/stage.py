from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    raise NotImplementedError("stage classify: Phase 4")
