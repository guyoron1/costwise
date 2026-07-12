# Benchmark Comparison — July 12, 2026

## Setup
- 30 issues cloned from originals #174–#203
- Set A (#321–#350): Baseline (no optimization)
- Set B (#351–#380): RTK + Ponytail
- All runs on same day, Vertex AI, Claude Opus 4.6

## Results

| Phase | Baseline Avg | RTK+Ponytail Avg | Savings |
|-------|-------------|-----------------|---------|
| Triage | $0.48 | $0.22 | 54% |
| Code | $2.85 | $1.49 | 48% |
| Review | $5.54/issue | $9.45/issue | -71%* |
| Fix | $1.59/run | $1.57/run | ~0% |

*\*Review: only 7/30 RTK issues created PRs vs 27/30 baseline. Per-run cost flat ($3.40 vs $3.68).*

## Totals

| | Baseline | RTK+Ponytail | Savings |
|---|----------|-------------|---------|
| Full pipeline (30 issues) | $293.77 | $128.44 | 56.3% |
| Triage+Code only | $99.78 | $51.28 | 48.6% |

## Statistical Analysis (Triage+Code, 30 paired issues)

- 27/30 issues cheaper with RTK+Ponytail
- Mean savings: 43.8%, Median: 63.2%
- Wilcoxon signed-rank p = 0.00000083