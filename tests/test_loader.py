import json
import shutil
from pathlib import Path

import pytest

from llm_eval_lab.loader import load_benchmark
from llm_eval_lab.models import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def copy_data(tmp_path: Path) -> Path:
    data_dir = tmp_path / "data"
    shutil.copytree(PROJECT_ROOT / "data", data_dir)
    return data_dir


def test_loads_public_benchmark() -> None:
    benchmark = load_benchmark(PROJECT_ROOT / "data")

    assert len(benchmark.cases) == 6
    assert len(benchmark.responses) == 12
    assert len(benchmark.reviews) == 12
    assert sum(item.weight for item in benchmark.rubric.dimensions) == pytest.approx(1.0)


def test_rejects_unknown_response_case(tmp_path: Path) -> None:
    data_dir = copy_data(tmp_path)
    path = data_dir / "responses.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["responses"][0]["case_id"] = "missing-case"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValidationError, match="unknown case missing-case"):
        load_benchmark(data_dir)


def test_rejects_incomplete_review_scores(tmp_path: Path) -> None:
    data_dir = copy_data(tmp_path)
    path = data_dir / "human_reviews.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    del payload["reviews"][0]["scores"]["usefulness"]
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValidationError, match="every rubric dimension exactly once"):
        load_benchmark(data_dir)


def test_rejects_rubric_weights_that_do_not_sum_to_one(tmp_path: Path) -> None:
    data_dir = copy_data(tmp_path)
    path = data_dir / "rubric.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["dimensions"][0]["weight"] = 0.5
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValidationError, match="weights must sum to 1.0"):
        load_benchmark(data_dir)
