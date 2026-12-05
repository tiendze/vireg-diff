"""JSON schemas the LLM must return. Positions are not asked for: locate_quote fills them (S4)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from vireg.schemas import Side

# A pair that reaches the LLM always has both sides, so ADDED/DELETED are not offered.
PairLabel = Literal[
    "MODIFIED_OBLIGATION",
    "MODIFIED_SCOPE",
    "MODIFIED_CONDITION",
    "MODIFIED_DEADLINE",
    "MODIFIED_NUMBER",
    "REWORDED",
    "MOVED",
    "UNCHANGED",
]
AnyLabel = Literal[PairLabel, "ADDED", "DELETED"]


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuoteRef(_Out):
    side: Side
    node_id: str
    quote: str


class C1Output(_Out):
    labels: list[PairLabel] = Field(min_length=1)
    explanation: str
    citations: list[QuoteRef]


class C2Output(_Out):
    # chain of thought comes first, so the model reasons before it commits to labels
    reasoning: str
    labels: list[PairLabel] = Field(min_length=1)
    explanation: str
    citations: list[QuoteRef]


class B1Item(_Out):
    old_ids: list[str]
    new_ids: list[str]
    labels: list[AnyLabel] = Field(min_length=1)
    explanation: str
    citations: list[QuoteRef]


class B1Output(_Out):
    changes: list[B1Item]
