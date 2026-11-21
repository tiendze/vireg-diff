"""Shared data contract for every pipeline stage. Do not change without asking the team."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Side = Literal["old", "new"]
Level = Literal["chuong", "dieu", "khoan", "diem"]


class Label(str, Enum):
    ADDED = "ADDED"
    DELETED = "DELETED"
    MOVED = "MOVED"
    REWORDED = "REWORDED"
    MODIFIED_NUMBER = "MODIFIED_NUMBER"
    MODIFIED_CONDITION = "MODIFIED_CONDITION"
    MODIFIED_SCOPE = "MODIFIED_SCOPE"
    MODIFIED_OBLIGATION = "MODIFIED_OBLIGATION"
    MODIFIED_DEADLINE = "MODIFIED_DEADLINE"
    UNCHANGED = "UNCHANGED"

    def __str__(self) -> str:
        return self.value


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(_Model):
    char_start: int = Field(ge=0)
    char_end: int = Field(ge=0)

    @model_validator(mode="after")
    def _ordered(self) -> "Span":
        if self.char_start > self.char_end:
            raise ValueError("char_start must be <= char_end")
        return self


class Node(_Model):
    id: str
    doc_pair: str
    side: Side
    level: Level
    number: str
    title: str = ""
    text: str
    parent_id: str | None
    span: Span
    refs: list[str] = Field(default_factory=list)


class DocTree(_Model):
    doc_pair: str
    side: Side
    source: str
    text: str
    nodes: list[Node]
    # lowercase term -> id of the node that defines it
    terms: dict[str, str] = Field(default_factory=dict)

    def node(self, id: str) -> Node:
        for n in self.nodes:
            if n.id == id:
                return n
        raise KeyError(id)

    def nodes_at(self, level: Level) -> list[Node]:
        return [n for n in self.nodes if n.level == level]


class Candidate(_Model):
    old_id: str
    new_id: str
    score: float
    rank: int


class Pair(_Model):
    pair_id: str
    doc_pair: str
    old_ids: list[str]
    new_ids: list[str]
    score: float | None = None
    method: str
    candidates: list[Candidate] = Field(default_factory=list)


class Citation(_Model):
    side: Side
    node_id: str
    quote: str
    # -1/-1 means the quote could not be located
    char_start: int
    char_end: int

    @model_validator(mode="after")
    def _valid_offsets(self) -> "Citation":
        if (self.char_start, self.char_end) != (-1, -1) and not 0 <= self.char_start <= self.char_end:
            raise ValueError("offsets must be (-1, -1) or 0 <= char_start <= char_end")
        return self


class Change(_Model):
    pair_id: str
    doc_pair: str
    old_ids: list[str]
    new_ids: list[str]
    labels: list[Label]
    explanation: str = ""
    citations: list[Citation] = Field(default_factory=list)
    indirect: bool = False
    via_refs: list[str] = Field(default_factory=list)
    llm_calls: list[str] = Field(default_factory=list)
    method: str
    error: str | None = None
    verify_notes: list[str] = Field(default_factory=list)


class GoldPair(_Model):
    pair_id: str
    doc_pair: str
    old_ids: list[str]
    new_ids: list[str]
    labels: list[Label] = Field(min_length=1)
    indirect: bool = False
    via_refs: list[str] = Field(default_factory=list)
    difficulty: Literal["easy", "hard"]
    has_crossref: bool
    annotator: str
    evidence: str = ""
    explanation: str = ""
    citations: list[Citation] = Field(default_factory=list)
    split: Literal["dev", "test"] | None = None

    def to_pair(self) -> Pair:
        return Pair(
            pair_id=self.pair_id,
            doc_pair=self.doc_pair,
            old_ids=self.old_ids,
            new_ids=self.new_ids,
            method="gold",
        )


class LLMCallLog(_Model):
    cache_key: str
    backend: str
    model: str
    model_version: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    cached: bool
    error: str | None = None


def make_pair_id(old_ids: list[str], new_ids: list[str]) -> str:
    return ("+".join(sorted(old_ids)) or "-") + "|" + ("+".join(sorted(new_ids)) or "-")


def short_id(node_id: str) -> str:
    """Drop the leading '<doc_pair>@<side>/'. Idempotent: ids without '@' are returned unchanged."""
    if "@" not in node_id:
        return node_id
    return node_id.split("/", 1)[-1]
