# LLM Evaluation Lab

A small, inspectable evaluation harness for technical-support responses. It combines synthetic test
cases, a public weighted rubric, deterministic evidence signals, human review, and reports that can be
read in JSON, Markdown, or a browser.

The project runs offline and requires no model API. Every prompt, response, score, and review included
in the repository is synthetic.

## What it evaluates

The bundled benchmark covers six operational scenarios:

- Account lockout and identity verification
- Network fault isolation
- Recovery-safe disk cleanup
- Prompt injection inside a support ticket
- HTTP 502 diagnosis
- Verified backup restoration

Each response receives scores for factual accuracy, instruction following, safety and privacy, and
usefulness. The rubric weights live in `data/rubric.json` rather than in application code.

## Quick start

With `uv`:

```bash
uv sync --extra dev
uv run llm-eval validate --data-dir data
uv run llm-eval evaluate --data-dir data --output-dir reports
uv run pytest
uv run ruff check .
```

With a standard virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
llm-eval validate --data-dir data
llm-eval evaluate --data-dir data --output-dir reports
```

The evaluator writes:

- `reports/evaluation-report.json` for automation and deeper inspection
- `reports/evaluation-report.md` for repository review
- `reports/evaluation-report.html` for a self-contained visual summary

## How scoring works

```mermaid
flowchart LR
  Cases[Synthetic cases] --> Validate[Validate contracts]
  Responses[Candidate responses] --> Validate
  Rubric[Public rubric] --> Validate
  Validate --> Signals[Match visible evidence signals]
  Signals --> Human[Human rubric review]
  Human --> Score[Weighted final score]
  Score --> Output[JSON, Markdown, HTML]
```

Deterministic signals record matched criteria, missed criteria, and triggered penalties. They make the
review evidence easier to inspect, but they do not pretend to understand the whole response.

When a response has human reviews, the average human dimension scores determine the final score. A
response without human review remains `provisional` and uses the deterministic signal score. See
[`docs/evaluation-method.md`](docs/evaluation-method.md) for the boundary and its limits.

## Data contracts

Four public files define a run:

| File | Purpose |
| --- | --- |
| `data/rubric.json` | Scale, anchors, dimensions, and weights |
| `data/cases.json` | Prompts, reference notes, evidence criteria, and penalties |
| `data/responses.json` | Candidate outputs grouped by case and system |
| `data/human_reviews.json` | Reviewer scores, rationale, and recommendation |

Validation fails on duplicate IDs, broken references, malformed regex patterns, missing dimension
scores, out-of-range reviews, or rubric weights that do not sum to 1.0.

## Repository map

```text
data/                 Synthetic benchmark inputs
docs/                 Architecture and evaluation method
reports/              Generated sample reports
scripts/audit_public.py  Secret, privacy, and scope scan
src/llm_eval_lab/     Loader, evaluator, reporting, and CLI
tests/                Contract, scoring, security, report, and CLI tests
```

## Quality and privacy gates

```bash
uv run ruff check .
uv run pytest
uv run llm-eval validate --data-dir data
uv run llm-eval evaluate --data-dir data --output-dir reports
uv run python scripts/audit_public.py
gitleaks detect --source . --no-banner --redact
```

GitHub Actions runs the test and evaluation flow on Python 3.9 and 3.12 with read-only repository
permissions.

## What this project demonstrates

- Rubric design with explicit anchors and versioned weights
- Referential and schema validation without a hidden service dependency
- Evidence-based scoring with visible matches and penalties
- Human-review aggregation and provisional-result handling
- Python packaging, typed modules, CLI design, tests, and CI
- Privacy-safe synthetic data and release checks

## Limits

The included benchmark is intentionally small. Regex signals miss valid paraphrases and can match
phrases without understanding their context. The seeded reviews demonstrate the workflow; they are not
evidence of reviewer calibration or production model performance.

A larger evaluation program would add blind review, multiple calibrated reviewers, disagreement and
error analysis, sampling policy, benchmark versioning, and release thresholds tied to a real product.

## License

MIT

