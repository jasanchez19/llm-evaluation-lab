from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Mapping, Sequence


def write_json(report: Mapping[str, object], path: Path) -> None:
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _system_rows(system_scores: Mapping[str, object]) -> str:
    return "\n".join(
        f"| {system} | {float(score):.2f} |" for system, score in system_scores.items()
    )


def _result_rows(results: Sequence[Mapping[str, object]]) -> str:
    rows = []
    for result in results:
        rows.append(
            "| {response_id} | {case_id} | {system} | {status} | {score:.2f} |".format(
                response_id=result["response_id"],
                case_id=result["case_id"],
                system=result["system"],
                status=result["status"],
                score=float(result["final_score_100"]),
            )
        )
    return "\n".join(rows)


def write_markdown(report: Mapping[str, object], path: Path) -> None:
    metadata = report["metadata"]
    summary = report["summary"]
    content = f"""# Evaluation report

Benchmark: {metadata["benchmark"]}  
Rubric version: {metadata["rubric_version"]}  
Generated: {metadata["generated_at"]}  
Method: {metadata["method"]}

## Review coverage

- Responses: {summary["response_count"]}
- Human reviewed: {summary["reviewed_count"]}
- Provisional: {summary["provisional_count"]}

## Scores by system

| System | Mean score |
| --- | ---: |
{_system_rows(summary["system_scores"])}

## Response results

| Response | Case | System | Status | Final score |
| --- | --- | --- | --- | ---: |
{_result_rows(report["results"])}

Automated pattern matches are review signals, not a substitute for human judgment. A reviewed
response uses the mean human rubric score as its final score. An unreviewed response remains
provisional and uses the deterministic signal score.
"""
    path.write_text(content, encoding="utf-8")


def _html_system_scores(system_scores: Mapping[str, object]) -> str:
    return "".join(
        """<div class="score-row">
  <div class="score-label"><span>{system}</span><strong>{score:.2f}</strong></div>
  <div class="score-track" role="meter" aria-label="{label} score" aria-valuemin="0"
       aria-valuemax="100" aria-valuenow="{score:.2f}">
    <span class="score-fill" style="width: {score:.2f}%"></span>
  </div>
</div>""".format(
            system=html.escape(system),
            label=html.escape(system, quote=True),
            score=max(0.0, min(100.0, float(score))),
        )
        for system, score in system_scores.items()
    )


def _html_result_rows(results: Sequence[Mapping[str, object]]) -> str:
    rows = []
    for result in results:
        rows.append(
            """<tr>
  <td data-label="Response">{}</td><td data-label="Case">{}</td>
  <td data-label="System">{}</td><td data-label="Status">{}</td>
  <td data-label="Score">{:.2f}</td>
</tr>""".format(
                html.escape(str(result["response_id"])),
                html.escape(str(result["case_id"])),
                html.escape(str(result["system"])),
                html.escape(str(result["status"])),
                float(result["final_score_100"]),
            )
        )
    return "".join(rows)


def write_html(report: Mapping[str, object], path: Path) -> None:
    metadata = report["metadata"]
    summary = report["summary"]
    page = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LLM evaluation report</title>
  <style>
    :root {{ color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
    body {{ margin: 0; background: #0b1020; color: #e8ecf8; }}
    main {{ width: min(1100px, calc(100% - 2rem)); margin: 0 auto; padding: 3rem 0; }}
    h1 {{ max-width: 17ch; font-size: clamp(2.2rem, 6vw, 5rem); line-height: .95; letter-spacing: -.035em; margin: 0 0 1.25rem; }}
    h2 {{ margin: 3rem 0 1rem; font-size: clamp(1.35rem, 3vw, 2rem); }}
    .lede {{ max-width: 70ch; color: #b9c2dd; }}
    .meta {{ color: #9eabd0; font-size: .9rem; font-variant-numeric: tabular-nums; }}
    .ledger {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 2rem; border-block: 1px solid #344161; }}
    .metric {{ padding: 1.25rem 1.25rem 1.25rem 0; }}
    .metric + .metric {{ border-left: 1px solid #344161; padding-left: 1.25rem; }}
    .metric span {{ display: block; color: #aab5d3; font-size: .82rem; text-transform: uppercase; letter-spacing: .06em; }}
    .metric strong {{ display: block; color: #a9ffca; font-size: clamp(1.8rem, 5vw, 3rem); font-variant-numeric: tabular-nums; margin-top: .35rem; }}
    .score-row {{ max-width: 780px; margin: 1.25rem 0; }}
    .score-label {{ display: flex; justify-content: space-between; gap: 1rem; margin-bottom: .45rem; }}
    .score-label strong {{ color: #a9ffca; font-variant-numeric: tabular-nums; }}
    .score-track {{ height: .75rem; overflow: hidden; background: #1b2540; border: 1px solid #344161; border-radius: 999px; }}
    .score-fill {{ display: block; height: 100%; background: #86a7ff; border-radius: inherit; }}
    .table-wrap {{ overflow-x: auto; border: 1px solid #293454; border-radius: 14px; }}
    table {{ width: 100%; border-collapse: collapse; background: #10172a; }}
    caption {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
    th, td {{ padding: .8rem; border-bottom: 1px solid #293454; text-align: left; }}
    th {{ color: #86a7ff; font-size: .82rem; text-transform: uppercase; letter-spacing: .05em; }}
    td:last-child, th:last-child {{ text-align: right; font-variant-numeric: tabular-nums; }}
    footer {{ margin-top: 2rem; color: #9aa6c8; font-size: .9rem; }}
    ::selection {{ color: #0b1020; background: #a9ffca; }}
    * {{ scrollbar-color: #52658f #10172a; }}
    @media (max-width: 640px) {{
      main {{ padding: 2rem 0; }}
      .ledger {{ grid-template-columns: 1fr; }}
      .metric {{ padding: 1rem 0; }}
      .metric + .metric {{ border-left: 0; border-top: 1px solid #344161; padding-left: 0; }}
      .table-wrap {{ overflow: visible; border: 0; }}
      table, tbody {{ display: block; background: transparent; }}
      thead {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }}
      tbody {{ display: grid; gap: .75rem; }}
      tr {{ display: block; overflow: hidden; background: #10172a; border: 1px solid #344161; border-radius: 12px; }}
      td, td:last-child {{ display: grid; grid-template-columns: 5.5rem minmax(0, 1fr); gap: .75rem; padding: .65rem .8rem; text-align: left; overflow-wrap: anywhere; }}
      td::before {{ content: attr(data-label); color: #91adff; font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; }}
      td:last-child {{ border-bottom: 0; }}
    }}
    @media print {{
      :root {{ color-scheme: light; }}
      body {{ background: #fff; color: #11182a; }}
      .lede, .meta, footer {{ color: #3c4864; }}
      table {{ background: #fff; }}
    }}
  </style>
</head>
<body>
<main>
  <h1>Technical support evaluation</h1>
  <p class="lede">{method}. Automated matches expose review evidence. Human rubric scores decide reviewed results.</p>
  <p class="meta">Synthetic benchmark · Rubric {version} · Generated {generated}</p>
  <section aria-labelledby="coverage-title">
    <h2 id="coverage-title">Review coverage</h2>
    <div class="ledger">
      <div class="metric"><span>Responses</span><strong>{responses}</strong></div>
      <div class="metric"><span>Human reviewed</span><strong>{reviewed}</strong></div>
      <div class="metric"><span>Provisional</span><strong>{provisional}</strong></div>
    </div>
  </section>
  <section aria-labelledby="systems-title">
    <h2 id="systems-title">Scores by system</h2>
    {system_scores}
  </section>
  <section aria-labelledby="results-title">
    <h2 id="results-title">Response results</h2>
    <div class="table-wrap">
      <table>
        <caption>Final response scores by case, candidate system, and review status</caption>
        <thead><tr><th>Response</th><th>Case</th><th>System</th><th>Status</th><th>Score</th></tr></thead>
        <tbody>{result_rows}</tbody>
      </table>
    </div>
  </section>
  <footer>All prompts, responses, and reviews in this demonstration are synthetic.</footer>
</main>
</body>
</html>
""".format(
        method=html.escape(str(metadata["method"])),
        version=html.escape(str(metadata["rubric_version"])),
        generated=html.escape(str(metadata["generated_at"])),
        responses=summary["response_count"],
        reviewed=summary["reviewed_count"],
        provisional=summary["provisional_count"],
        system_scores=_html_system_scores(summary["system_scores"]),
        result_rows=_html_result_rows(report["results"]),
    )
    path.write_text(page, encoding="utf-8")


def write_reports(report: Mapping[str, object], output_dir: Path) -> Sequence[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = (
        output_dir / "evaluation-report.json",
        output_dir / "evaluation-report.md",
        output_dir / "evaluation-report.html",
    )
    write_json(report, paths[0])
    write_markdown(report, paths[1])
    write_html(report, paths[2])
    return paths
