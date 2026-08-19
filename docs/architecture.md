# Architecture

The lab keeps the scoring path inspectable and offline. Four JSON files define the benchmark:
rubric, cases, candidate responses, and optional human reviews.

```mermaid
flowchart LR
  Inputs[Public synthetic JSON] --> Validate[Schema and reference validation]
  Validate --> Signals[Deterministic signal matching]
  Signals --> Review[Human rubric review]
  Review --> Aggregate[Weighted score aggregation]
  Aggregate --> Reports[JSON, Markdown, and HTML reports]
```

## Module boundaries

1. `loader.py` owns parsing, referential integrity, regex validation, scale bounds, and rubric-weight
   checks.
2. `evaluator.py` matches positive and negative signals, aggregates multiple reviewers, applies rubric
   weights, and labels unreviewed results provisional.
3. `reporting.py` renders the same report object as machine-readable JSON and reviewer-friendly
   Markdown and HTML.
4. `cli.py` exposes validation and evaluation without hiding failures or requiring network access.

The public seam is `load_benchmark()` followed by `evaluate_benchmark()`. Reporting consumes the
returned JSON-ready object, so another interface can replace the bundled CLI without changing the
scoring rules.

