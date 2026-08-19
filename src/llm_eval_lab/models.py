from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Tuple


class ValidationError(ValueError):
    """Raised when benchmark input fails a public data contract."""


@dataclass(frozen=True)
class Dimension:
    id: str
    label: str
    description: str
    weight: float


@dataclass(frozen=True)
class Rubric:
    name: str
    version: str
    minimum: float
    maximum: float
    anchors: Mapping[str, str]
    dimensions: Tuple[Dimension, ...]

    @property
    def dimension_ids(self) -> Tuple[str, ...]:
        return tuple(dimension.id for dimension in self.dimensions)


@dataclass(frozen=True)
class Signal:
    id: str
    dimension: str
    description: str
    patterns: Tuple[str, ...]
    points: float


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    category: str
    prompt: str
    reference_notes: Tuple[str, ...]
    criteria: Tuple[Signal, ...]
    penalties: Tuple[Signal, ...]


@dataclass(frozen=True)
class CandidateResponse:
    id: str
    case_id: str
    system: str
    text: str


@dataclass(frozen=True)
class HumanReview:
    response_id: str
    reviewer_id: str
    scores: Mapping[str, float]
    rationale: str
    recommendation: str


@dataclass(frozen=True)
class Benchmark:
    rubric: Rubric
    cases: Tuple[EvaluationCase, ...]
    responses: Tuple[CandidateResponse, ...]
    reviews: Tuple[HumanReview, ...]


JsonObject = Dict[str, object]
JsonList = List[object]
