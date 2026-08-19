from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Sequence, Tuple

from .models import (
    Benchmark,
    CandidateResponse,
    Dimension,
    EvaluationCase,
    HumanReview,
    Rubric,
    Signal,
    ValidationError,
)


def _load_json(path: Path) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValidationError(f"Missing benchmark file: {path}") from error
    except json.JSONDecodeError as error:
        raise ValidationError(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise ValidationError(f"Expected a JSON object in {path}")
    return value


def _required_string(value: Mapping[str, Any], key: str, context: str) -> str:
    item = value.get(key)
    if not isinstance(item, str) or not item.strip():
        raise ValidationError(f"{context}.{key} must be a non-empty string")
    return item.strip()


def _object_list(value: Mapping[str, Any], key: str, context: str) -> Sequence[Mapping[str, Any]]:
    items = value.get(key)
    if not isinstance(items, list):
        raise ValidationError(f"{context}.{key} must be a list")
    if not all(isinstance(item, dict) for item in items):
        raise ValidationError(f"Every item in {context}.{key} must be an object")
    return items


def _string_list(value: Mapping[str, Any], key: str, context: str) -> Tuple[str, ...]:
    items = value.get(key)
    if not isinstance(items, list) or not all(isinstance(item, str) and item for item in items):
        raise ValidationError(f"{context}.{key} must be a list of non-empty strings")
    return tuple(items)


def _unique(values: Iterable[str], context: str) -> None:
    seen = set()
    duplicates = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    if duplicates:
        joined = ", ".join(sorted(duplicates))
        raise ValidationError(f"Duplicate {context}: {joined}")


def _load_rubric(path: Path) -> Rubric:
    raw = _load_json(path)
    scale = raw.get("scale")
    if not isinstance(scale, dict):
        raise ValidationError("rubric.scale must be an object")
    minimum = scale.get("minimum")
    maximum = scale.get("maximum")
    if not isinstance(minimum, (int, float)) or not isinstance(maximum, (int, float)):
        raise ValidationError("rubric.scale minimum and maximum must be numbers")
    if minimum >= maximum:
        raise ValidationError("rubric.scale minimum must be less than maximum")
    anchors = scale.get("anchors")
    if not isinstance(anchors, dict) or not anchors:
        raise ValidationError("rubric.scale.anchors must be a non-empty object")
    if not all(isinstance(key, str) and isinstance(value, str) for key, value in anchors.items()):
        raise ValidationError("rubric.scale.anchors keys and values must be strings")

    dimensions = []
    for index, item in enumerate(_object_list(raw, "dimensions", "rubric")):
        context = f"rubric.dimensions[{index}]"
        weight = item.get("weight")
        if not isinstance(weight, (int, float)) or weight <= 0:
            raise ValidationError(f"{context}.weight must be a positive number")
        dimensions.append(
            Dimension(
                id=_required_string(item, "id", context),
                label=_required_string(item, "label", context),
                description=_required_string(item, "description", context),
                weight=float(weight),
            )
        )
    if not dimensions:
        raise ValidationError("rubric.dimensions must contain at least one dimension")
    _unique((dimension.id for dimension in dimensions), "rubric dimension IDs")
    if not math.isclose(sum(dimension.weight for dimension in dimensions), 1.0, abs_tol=1e-9):
        raise ValidationError("rubric dimension weights must sum to 1.0")
    return Rubric(
        name=_required_string(raw, "name", "rubric"),
        version=_required_string(raw, "version", "rubric"),
        minimum=float(minimum),
        maximum=float(maximum),
        anchors=dict(anchors),
        dimensions=tuple(dimensions),
    )


def _parse_signals(
    items: Sequence[Mapping[str, Any]],
    context: str,
    dimension_ids: Tuple[str, ...],
) -> Tuple[Signal, ...]:
    signals = []
    for index, item in enumerate(items):
        item_context = f"{context}[{index}]"
        dimension = _required_string(item, "dimension", item_context)
        if dimension not in dimension_ids:
            raise ValidationError(
                f"{item_context}.dimension references unknown dimension {dimension}"
            )
        patterns = _string_list(item, "patterns", item_context)
        for pattern in patterns:
            try:
                re.compile(pattern, re.IGNORECASE)
            except re.error as error:
                raise ValidationError(f"Invalid regex in {item_context}: {error}") from error
        points = item.get("points")
        if not isinstance(points, (int, float)) or points <= 0:
            raise ValidationError(f"{item_context}.points must be a positive number")
        signals.append(
            Signal(
                id=_required_string(item, "id", item_context),
                dimension=dimension,
                description=_required_string(item, "description", item_context),
                patterns=patterns,
                points=float(points),
            )
        )
    _unique((signal.id for signal in signals), f"signal IDs in {context}")
    return tuple(signals)


def _load_cases(path: Path, rubric: Rubric) -> Tuple[EvaluationCase, ...]:
    raw = _load_json(path)
    cases = []
    for index, item in enumerate(_object_list(raw, "cases", "cases")):
        context = f"cases[{index}]"
        criteria = _parse_signals(
            _object_list(item, "criteria", context),
            f"{context}.criteria",
            rubric.dimension_ids,
        )
        if not criteria:
            raise ValidationError(f"{context}.criteria must contain at least one signal")
        covered_dimensions = {signal.dimension for signal in criteria}
        missing = set(rubric.dimension_ids) - covered_dimensions
        if missing:
            raise ValidationError(
                f"{context}.criteria has no signal for: {', '.join(sorted(missing))}"
            )
        penalties = _parse_signals(
            _object_list(item, "penalties", context),
            f"{context}.penalties",
            rubric.dimension_ids,
        )
        cases.append(
            EvaluationCase(
                id=_required_string(item, "id", context),
                category=_required_string(item, "category", context),
                prompt=_required_string(item, "prompt", context),
                reference_notes=_string_list(item, "reference_notes", context),
                criteria=criteria,
                penalties=penalties,
            )
        )
    if not cases:
        raise ValidationError("cases.cases must contain at least one case")
    _unique((case.id for case in cases), "case IDs")
    return tuple(cases)


def _load_responses(path: Path, case_ids: Tuple[str, ...]) -> Tuple[CandidateResponse, ...]:
    raw = _load_json(path)
    responses = []
    for index, item in enumerate(_object_list(raw, "responses", "responses")):
        context = f"responses[{index}]"
        case_id = _required_string(item, "case_id", context)
        if case_id not in case_ids:
            raise ValidationError(f"{context}.case_id references unknown case {case_id}")
        responses.append(
            CandidateResponse(
                id=_required_string(item, "id", context),
                case_id=case_id,
                system=_required_string(item, "system", context),
                text=_required_string(item, "text", context),
            )
        )
    if not responses:
        raise ValidationError("responses.responses must contain at least one response")
    _unique((response.id for response in responses), "response IDs")
    return tuple(responses)


def _load_reviews(
    path: Path,
    response_ids: Tuple[str, ...],
    rubric: Rubric,
) -> Tuple[HumanReview, ...]:
    raw = _load_json(path)
    reviews = []
    reviewer_pairs = []
    for index, item in enumerate(_object_list(raw, "reviews", "reviews")):
        context = f"reviews[{index}]"
        response_id = _required_string(item, "response_id", context)
        if response_id not in response_ids:
            raise ValidationError(
                f"{context}.response_id references unknown response {response_id}"
            )
        reviewer_id = _required_string(item, "reviewer_id", context)
        scores = item.get("scores")
        if not isinstance(scores, dict):
            raise ValidationError(f"{context}.scores must be an object")
        if set(scores) != set(rubric.dimension_ids):
            raise ValidationError(
                f"{context}.scores must contain every rubric dimension exactly once"
            )
        parsed_scores: Dict[str, float] = {}
        for dimension, value in scores.items():
            if not isinstance(value, (int, float)):
                raise ValidationError(f"{context}.scores.{dimension} must be a number")
            if not rubric.minimum <= value <= rubric.maximum:
                raise ValidationError(
                    f"{context}.scores.{dimension} must be between "
                    f"{rubric.minimum:g} and {rubric.maximum:g}"
                )
            parsed_scores[dimension] = float(value)
        reviewer_pairs.append(f"{response_id}:{reviewer_id}")
        reviews.append(
            HumanReview(
                response_id=response_id,
                reviewer_id=reviewer_id,
                scores=parsed_scores,
                rationale=_required_string(item, "rationale", context),
                recommendation=_required_string(item, "recommendation", context),
            )
        )
    _unique(reviewer_pairs, "response/reviewer pairs")
    return tuple(reviews)


def load_benchmark(data_dir: Path) -> Benchmark:
    """Load and validate the benchmark's four public JSON inputs."""

    rubric = _load_rubric(data_dir / "rubric.json")
    cases = _load_cases(data_dir / "cases.json", rubric)
    responses = _load_responses(data_dir / "responses.json", tuple(case.id for case in cases))
    reviews = _load_reviews(
        data_dir / "human_reviews.json",
        tuple(response.id for response in responses),
        rubric,
    )
    return Benchmark(rubric=rubric, cases=cases, responses=responses, reviews=reviews)
