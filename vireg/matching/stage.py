from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from vireg.annotate.sheet import units
from vireg.io import read_tree, write_json, write_jsonl
from vireg.matching import Ranked
from vireg.matching.a0 import match_a0
from vireg.matching.assemble import assemble_pairs
from vireg.matching.bm25 import bm25_rank
from vireg.matching.dense import BGEM3Embedder, CachedEmbedder, Embedder, dense_rank
from vireg.matching.fusion import rrf_fuse
from vireg.matching.rerank import BGEReranker, Reranker, rerank
from vireg.matching.tokenize import tokenize_vi

if TYPE_CHECKING:
    from vireg.config import MatchCfg, RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts
    from vireg.schemas import DocTree, Node


def make_embedder(paths: Paths) -> Embedder:
    return CachedEmbedder(BGEM3Embedder(), paths.emb_cache_dir())


def make_reranker() -> Reranker:
    return BGEReranker()


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    settings = cfg.match
    method = settings.method
    if method == "none":
        return

    embedder = make_embedder(paths) if method in {"a2", "a3", "a4"} else None
    reranker = make_reranker() if method == "a4" else None
    for doc_pair in opts.doc_pairs:
        old = read_tree(paths.tree(doc_pair, "old"))
        new = read_tree(paths.tree(doc_pair, "new"))
        scores_path = paths.scores(cfg.name, doc_pair)
        if method == "a0":
            write_jsonl(paths.pairs(cfg.name, doc_pair), match_a0(old, new, settings.level))
            scores_path.unlink(missing_ok=True)
            continue

        old_units = _retrieval_units(old, settings.level)
        new_units = _retrieval_units(new, settings.level)
        chapter_filter = _same_chapter(old, new) if settings.filter_chapter else None
        ranked = _rank(settings, old_units, new_units, embedder, reranker, chapter_filter)
        pairs = assemble_pairs(
            doc_pair,
            [node.id for node in old_units],
            [node.id for node in new_units],
            ranked,
            settings.threshold,
            method,
            settings.top_k,
        )
        write_json(scores_path, ranked)
        write_jsonl(paths.pairs(cfg.name, doc_pair), pairs)


def _retrieval_units(tree: DocTree, level: str) -> list[Node]:
    parents = {node.id: node for node in tree.nodes if node.level == "dieu"}
    result = []
    for node in units(tree, level):
        parent = parents.get(node.parent_id)
        if node.level == "khoan" and parent is not None:
            title = f"Điều {parent.number}. {parent.title}".rstrip()
            node = node.model_copy(update={"title": title})
        result.append(node)
    return result


def _chapter_numbers(tree: DocTree) -> dict[str, str | None]:
    chapters: dict[str, str | None] = {}
    for node in tree.nodes:
        chapters[node.id] = node.number if node.level == "chuong" else chapters.get(node.parent_id)
    return chapters


def _same_chapter(old: DocTree, new: DocTree) -> Callable[[Node, Node], bool]:
    old_chapters = _chapter_numbers(old)
    new_chapters = _chapter_numbers(new)

    def same_chapter(old_node: Node, new_node: Node) -> bool:
        return old_chapters[old_node.id] == new_chapters[new_node.id]

    return same_chapter


def _rank(
    settings: MatchCfg,
    old: list[Node],
    new: list[Node],
    embedder: Embedder | None,
    reranker: Reranker | None,
    chapter_filter: Callable[[Node, Node], bool] | None,
) -> Ranked:
    top_k = settings.top_k
    method = settings.method
    if method == "a1":
        return bm25_rank(old, new, tokenize_vi, top_k, chapter_filter)

    assert embedder is not None
    dense = dense_rank(old, new, embedder, top_k, chapter_filter)
    if method == "a2":
        return dense

    lexical = bm25_rank(old, new, tokenize_vi, top_k, chapter_filter)
    ranked = rrf_fuse([lexical, dense], k=settings.rrf_k, top_k=top_k)
    if reranker is not None:
        old_text = {node.id: _rerank_text(node) for node in old}
        new_text = {node.id: _rerank_text(node) for node in new}
        ranked = rerank(ranked, old_text, new_text, reranker, top_k)
    return ranked


def _rerank_text(node: Node) -> str:
    # The parent "Điều N." prefix helps retrieval but makes the reranker favor equal numbers.
    return node.text if node.level == "khoan" else f"{node.title}\n{node.text}"
