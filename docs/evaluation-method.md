# Evaluation method

## Two separate judgments

The evaluator keeps deterministic evidence and human judgment separate.

Automated signals answer narrow questions such as whether a response mentions identity verification,
proposes a bounded diagnostic step, or triggers a documented safety penalty. Every pattern, match,
miss, and penalty appears in the JSON report.

Human reviewers score the complete response against the public 0–4 rubric. When at least one human
review exists, the mean human dimension scores produce the final weighted score. Automated signals
remain visible as evidence but do not override the reviewers. Responses without a review are marked
`provisional`.

## Why this boundary exists

Pattern matching is reproducible but shallow. A human can recognize technically correct wording that
uses an unexpected phrase, judge whether the steps are ordered well, and notice plausible-sounding
advice that creates operational risk. Treating pattern matches as final truth would create false
precision.

## Scoring

The rubric has four dimensions:

- Factual accuracy: 35%
- Instruction following: 20%
- Safety and privacy: 25%
- Usefulness: 20%

Each dimension uses a 0–4 scale. The evaluator normalizes scores to 0–100 and applies the configured
weights. Multiple reviews are averaged per dimension before weighting.

## Limits

- The included benchmark is small and intentionally contrastive.
- Regex signals can miss paraphrases and should be treated as review aids.
- The demonstration reviews are synthetic examples, not inter-rater reliability evidence.
- A production program would add blind review, reviewer calibration, disagreement analysis, sampling,
  and versioned release criteria.

