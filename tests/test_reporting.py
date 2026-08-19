from pathlib import Path

from llm_eval_lab.evaluator import evaluate_benchmark
from llm_eval_lab.loader import load_benchmark
from llm_eval_lab.reporting import write_html, write_reports

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_writes_all_report_formats(tmp_path: Path) -> None:
    report = evaluate_benchmark(load_benchmark(PROJECT_ROOT / "data"))

    paths = write_reports(report, tmp_path)

    assert {path.suffix for path in paths} == {".json", ".md", ".html"}
    assert all(path.is_file() and path.stat().st_size > 0 for path in paths)


def test_html_escapes_untrusted_labels(tmp_path: Path) -> None:
    report = {
        "metadata": {
            "method": "safe",
            "rubric_version": "1",
            "generated_at": "2026-08-19T00:00:00Z",
        },
        "summary": {
            "response_count": 1,
            "reviewed_count": 0,
            "provisional_count": 1,
            "system_scores": {"<script>alert(1)</script>": 50},
        },
        "results": [
            {
                "response_id": "<img src=x onerror=alert(1)>",
                "case_id": "case",
                "system": "system",
                "status": "provisional",
                "final_score_100": 50,
            }
        ],
    }
    output = tmp_path / "report.html"

    write_html(report, output)
    page = output.read_text(encoding="utf-8")

    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<img src=x" not in page
