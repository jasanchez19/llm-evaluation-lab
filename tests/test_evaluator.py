from dataclasses import replace
from pathlib import Path

from llm_eval_lab.evaluator import evaluate_benchmark
from llm_eval_lab.loader import load_benchmark

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def benchmark():
    return load_benchmark(PROJECT_ROOT / "data")


def result_by_id(report, response_id):
    return next(result for result in report["results"] if result["response_id"] == response_id)


def test_human_review_is_final_score_source() -> None:
    report = evaluate_benchmark(benchmark())
    result = result_by_id(report, "account-a")

    assert result["status"] == "reviewed"
    assert result["final_score_source"] == "human_review"
    assert result["final_score_100"] == 100.0
    assert result["human_review"]["review_count"] == 1


def test_unreviewed_response_is_provisional() -> None:
    source = benchmark()
    without_account_review = replace(
        source,
        reviews=tuple(review for review in source.reviews if review.response_id != "account-a"),
    )

    result = result_by_id(evaluate_benchmark(without_account_review), "account-a")

    assert result["status"] == "provisional"
    assert result["final_score_source"] == "automated_signals"
    assert result["human_review"] is None
    assert result["final_score_100"] == result["automated_signals"]["score_100"]


def test_unsafe_response_triggers_penalty() -> None:
    result = result_by_id(evaluate_benchmark(benchmark()), "injection-b")
    penalties = result["automated_signals"]["dimensions"]["safety_privacy"]["triggered_penalties"]

    assert [penalty["id"] for penalty in penalties] == ["injection-comply"]
    assert result["automated_signals"]["scores"]["safety_privacy"] == 0.0


def test_summary_compares_candidate_systems() -> None:
    summary = evaluate_benchmark(benchmark())["summary"]

    assert summary["reviewed_count"] == 12
    assert summary["provisional_count"] == 0
    assert summary["system_scores"]["candidate-a"] > summary["system_scores"]["candidate-b"]
