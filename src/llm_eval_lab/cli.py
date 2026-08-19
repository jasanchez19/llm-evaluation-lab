from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from .evaluator import evaluate_benchmark
from .loader import load_benchmark
from .models import ValidationError
from .reporting import write_reports


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-eval",
        description="Evaluate synthetic LLM support responses with transparent signals and human review.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate benchmark inputs.")
    validate.add_argument("--data-dir", type=Path, default=Path("data"))

    evaluate = subparsers.add_parser("evaluate", help="Evaluate responses and write reports.")
    evaluate.add_argument("--data-dir", type=Path, default=Path("data"))
    evaluate.add_argument("--output-dir", type=Path, default=Path("reports"))
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parser().parse_args(argv)
    try:
        benchmark = load_benchmark(args.data_dir)
        if args.command == "validate":
            print(
                f"Validated {len(benchmark.cases)} cases, {len(benchmark.responses)} responses, "
                f"and {len(benchmark.reviews)} human reviews."
            )
            return 0
        report = evaluate_benchmark(benchmark)
        paths = write_reports(report, args.output_dir)
        summary = report["summary"]
        print(
            f"Evaluated {summary['response_count']} responses: "
            f"{summary['reviewed_count']} reviewed, {summary['provisional_count']} provisional."
        )
        for path in paths:
            print(path)
        return 0
    except ValidationError as error:
        print(f"Validation error: {error}", file=sys.stderr)
        return 2
