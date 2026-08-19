from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean
from typing import DefaultDict, Dict, List, Mapping, Sequence

from .models import Benchmark, EvaluationCase, HumanReview, Signal


def _matches(text: str, signal: Signal) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in signal.patterns)


def _weighted_score(scores: Mapping[str, float], benchmark: Benchmark) -> float:
    rubric = benchmark.rubric
    scale_width = rubric.maximum - rubric.minimum
    total = 0.0
    for dimension in rubric.dimensions:
        normalized = (scores[dimension.id] - rubric.minimum) / scale_width
        total += normalized * dimension.weight * 100
    return round(total, 2)


def _evaluate_signals(text: str, case: EvaluationCase, benchmark: Benchmark) -> Dict[str, object]:
    criteria_by_dimension: DefaultDict[str, List[Signal]] = defaultdict(list)
    penalties_by_dimension: DefaultDict[str, List[Signal]] = defaultdict(list)
    for criterion in case.criteria:
        criteria_by_dimension[criterion.dimension].append(criterion)
    for penalty in case.penalties:
        penalties_by_dimension[penalty.dimension].append(penalty)

    scores: Dict[str, float] = {}
    dimensions: Dict[str, object] = {}
    for dimension in benchmark.rubric.dimensions:
        criteria = criteria_by_dimension[dimension.id]
        penalties = penalties_by_dimension[dimension.id]
        matched = [criterion for criterion in criteria if _matches(text, criterion)]
        triggered = [penalty for penalty in penalties if _matches(text, penalty)]
        possible_points = sum(criterion.points for criterion in criteria)
        matched_points = sum(criterion.points for criterion in matched)
        penalty_points = sum(penalty.points for penalty in triggered)
        scale_width = benchmark.rubric.maximum - benchmark.rubric.minimum
        base_score = benchmark.rubric.minimum + (matched_points / possible_points) * scale_width
        score = max(
            benchmark.rubric.minimum, min(benchmark.rubric.maximum, base_score - penalty_points)
        )
        scores[dimension.id] = round(score, 2)
        dimensions[dimension.id] = {
            "score": round(score, 2),
            "matched_criteria": [
                {"id": signal.id, "description": signal.description, "points": signal.points}
                for signal in matched
            ],
            "missed_criteria": [
                {"id": signal.id, "description": signal.description, "points": signal.points}
                for signal in criteria
                if signal not in matched
            ],
            "triggered_penalties": [
                {"id": signal.id, "description": signal.description, "points": signal.points}
                for signal in triggered
            ],
        }
    return {
        "scores": scores,
        "score_100": _weighted_score(scores, benchmark),
        "dimensions": dimensions,
    }


def _aggregate_reviews(reviews: Sequence[HumanReview], benchmark: Benchmark) -> Dict[str, object]:
    scores = {
        dimension.id: round(mean(review.scores[dimension.id] for review in reviews), 2)
        for dimension in benchmark.rubric.dimensions
    }
    return {
        "review_count": len(reviews),
        "reviewers": [review.reviewer_id for review in reviews],
        "scores": scores,
        "score_100": _weighted_score(scores, benchmark),
        "rationales": [review.rationale for review in reviews],
        "recommendations": [review.recommendation for review in reviews],
    }


def _summary(results: Sequence[Mapping[str, object]]) -> Dict[str, object]:
    by_system: DefaultDict[str, List[float]] = defaultdict(list)
    by_category: DefaultDict[str, List[float]] = defaultdict(list)
    for result in results:
        score = float(result["final_score_100"])
        by_system[str(result["system"])].append(score)
        by_category[str(result["category"])].append(score)
    return {
        "response_count": len(results),
        "reviewed_count": sum(result["status"] == "reviewed" for result in results),
        "provisional_count": sum(result["status"] == "provisional" for result in results),
        "system_scores": {
            system: round(mean(scores), 2) for system, scores in sorted(by_system.items())
        },
        "category_scores": {
            category: round(mean(scores), 2) for category, scores in sorted(by_category.items())
        },
    }


def evaluate_benchmark(benchmark: Benchmark) -> Dict[str, object]:
    """Run deterministic signals, apply human review, and return a JSON-ready report."""

    cases = {case.id: case for case in benchmark.cases}
    reviews_by_response: DefaultDict[str, List[HumanReview]] = defaultdict(list)
    for review in benchmark.reviews:
        reviews_by_response[review.response_id].append(review)

    results = []
    for response in benchmark.responses:
        case = cases[response.case_id]
        automated = _evaluate_signals(response.text, case, benchmark)
        reviews = reviews_by_response[response.id]
        human = _aggregate_reviews(reviews, benchmark) if reviews else None
        final_score = human["score_100"] if human else automated["score_100"]
        results.append(
            {
                "response_id": response.id,
                "case_id": case.id,
                "category": case.category,
                "system": response.system,
                "status": "reviewed" if human else "provisional",
                "final_score_100": final_score,
                "final_score_source": "human_review" if human else "automated_signals",
                "automated_signals": automated,
                "human_review": human,
            }
        )

    results.sort(key=lambda item: (-float(item["final_score_100"]), str(item["response_id"])))
    return {
        "metadata": {
            "benchmark": benchmark.rubric.name,
            "rubric_version": benchmark.rubric.version,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "method": "deterministic signals with human-reviewed final scores",
        },
        "rubric": {
            "scale": {
                "minimum": benchmark.rubric.minimum,
                "maximum": benchmark.rubric.maximum,
                "anchors": dict(benchmark.rubric.anchors),
            },
            "dimensions": [
                {
                    "id": dimension.id,
                    "label": dimension.label,
                    "description": dimension.description,
                    "weight": dimension.weight,
                }
                for dimension in benchmark.rubric.dimensions
            ],
        },
        "summary": _summary(results),
        "results": results,
    }
