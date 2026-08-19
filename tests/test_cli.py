import json
from pathlib import Path

from llm_eval_lab.cli import main

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_cli_generates_machine_readable_report(tmp_path: Path, capsys) -> None:
    exit_code = main(
        [
            "evaluate",
            "--data-dir",
            str(PROJECT_ROOT / "data"),
            "--output-dir",
            str(tmp_path),
        ]
    )

    assert exit_code == 0
    report = json.loads((tmp_path / "evaluation-report.json").read_text(encoding="utf-8"))
    assert report["summary"]["response_count"] == 12
    assert "Evaluated 12 responses" in capsys.readouterr().out


def test_cli_returns_validation_exit_code_for_missing_data(tmp_path: Path, capsys) -> None:
    exit_code = main(["validate", "--data-dir", str(tmp_path / "missing")])

    assert exit_code == 2
    assert "Validation error" in capsys.readouterr().err
