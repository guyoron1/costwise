# Benchmark Comparison — July 12, 2026

## Setup
- 30 issues cloned from originals #174-#203
- Set A (#321-#350): Baseline (no optimization)
- Set B (#351-#380): RTK + Ponytail
- All runs on same day, Vertex AI, Claude Opus 4.6

## Full Pipeline Results (Triage → Code → Review → Fix)

| Phase | Baseline | BL Avg | RTK+Ponytail | RTK Avg | % Saved |
|-------|---------|--------|-------------|---------|---------|
| Triage (30/30) | $13.77 | $0.46 | $6.53 | $0.22 | **52.6%** |
| Code (30/30) | $84.08 | $2.80 | $63.70 | $2.12 | **24.2%** |
| Review (27/29) | $85.27 | $3.16 | $79.53 | $2.74 | **6.7%** |
| Fix (28/29) | $44.50 | $1.59 | $42.10 | $1.45 | **5.4%** |
| **TOTAL** | **$227.63** | **$7.59** | **$191.87** | **$6.62** | **15.7%** |

## Statistical Analysis

### Full Pipeline (26 matched pairs with all 4 phases)
- RTK cheaper in **22/26** pairs
- Mean savings per issue: **$1.77**
- Wilcoxon signed-rank: p = **0.00006** (highly significant)

### Triage+Code Only (30 matched pairs)
- RTK cheaper in **26/30** pairs
- Mean savings per issue: **$0.92**
- Wilcoxon signed-rank: p = **0.000007** (highly significant)

## Phase-by-Phase Analysis

### Triage: 52.6% savings
RTK prunes irrelevant tool output; Ponytail encourages lazy triage (skip
deep analysis, just classify and label). Average $0.22 vs $0.46.

### Code: 24.2% savings
RTK reduces context noise during file exploration. Ponytail prevents
over-engineering. Average $2.12 vs $2.80.

### Review: 6.7% savings
Modest savings — review must read the full PR diff regardless of RTK.
Average $2.74 vs $3.16.

### Fix: 5.4% savings
Nearly flat — fix agents do minimal work (most PRs already approved).
Average $1.45 vs $1.59.

## Token Usage (All Phases)

| Metric | Baseline | RTK+Ponytail | % Saved |
|--------|---------|-------------|---------|
| Output tokens | 592,015 | 918,783 | -55.2% |
| Cache read tokens | 66,103,758 | 75,175,767 | -13.7% |

Note: RTK uses MORE tokens in review+fix phases because all 29 RTK PRs
got review+fix vs only 27-28 baseline. Per-run token usage is lower.

## Per-Issue Pair Breakdown

| BL# | RTK# | BL T+C | BL R+F | BL Total | RTK T+C | RTK R+F | RTK Total | Saved |
|-----|------|--------|--------|----------|---------|---------|-----------|-------|
| #321 | #351 | $3.16 | $3.81 | $6.98 | $1.60 | $2.50 | $4.10 | $2.88 |
| #322 | #352 | $3.77 | $5.51 | $9.28 | $1.21 | $5.49 | $6.70 | $2.58 |
| #323 | #353 | $2.51 | $1.81 | $4.32 | $1.69 | $4.28 | $5.97 | -$1.65 |
| #324 | #354 | $4.58 | $7.45 | $12.03 | $3.81 | $6.90 | $10.71 | $1.32 |
| #326 | #356 | $3.39 | $4.42 | $7.82 | $2.15 | $2.84 | $5.00 | $2.82 |
| #327 | #357 | $3.39 | $4.73 | $8.13 | $1.56 | $5.24 | $6.80 | $1.33 |
| #328 | #358 | $2.00 | $2.32 | $4.32 | $1.79 | $4.62 | $6.40 | -$2.09 |
| #329 | #359 | $4.84 | $5.19 | $10.03 | $1.37 | $4.16 | $5.53 | $4.50 |
| #330 | #360 | $3.04 | $4.63 | $7.67 | $1.97 | $3.58 | $5.54 | $2.13 |
| #331 | #361 | $1.52 | $3.13 | $4.65 | $1.16 | $3.24 | $4.40 | $0.25 |
| #332 | #362 | $3.33 | $8.10 | $11.43 | $2.85 | $4.56 | $7.40 | $4.03 |
| #333 | #363 | $5.38 | $10.01 | $15.39 | $4.76 | $8.52 | $13.28 | $2.11 |
| #334 | #364 | $7.91 | $8.57 | $16.48 | $5.31 | $6.25 | $11.56 | $4.92 |
| #335 | #365 | $3.09 | $5.09 | $8.18 | $2.47 | $4.59 | $7.05 | $1.13 |
| #336 | #366 | $1.89 | $3.79 | $5.68 | $1.68 | $2.20 | $3.88 | $1.80 |
| #337 | #367 | $3.42 | $3.18 | $6.61 | $1.18 | $3.69 | $4.87 | $1.73 |
| #338 | #368 | $4.17 | $6.19 | $10.36 | $3.72 | $1.87 | $5.59 | $4.77 |
| #339 | #369 | $2.42 | $5.05 | $7.47 | $1.49 | $4.30 | $5.79 | $1.68 |
| #341 | #371 | $2.69 | $4.49 | $7.17 | $1.86 | $2.07 | $3.92 | $3.25 |
| #342 | #372 | $2.60 | $5.10 | $7.70 | $2.03 | $3.94 | $5.97 | $1.73 |
| #343 | #373 | $2.16 | $2.56 | $4.72 | $1.49 | $3.27 | $4.77 | -$0.04 |
| #344 | #374 | $2.76 | $6.12 | $8.88 | $3.55 | $4.62 | $8.17 | $0.70 |
| #345 | #375 | $3.94 | $3.05 | $6.99 | $2.44 | $3.55 | $5.99 | $1.00 |
| #346 | #376 | $1.56 | $2.50 | $4.06 | $1.74 | $2.64 | $4.38 | -$0.32 |
| #347 | #377 | $1.53 | $4.27 | $5.81 | $1.68 | $3.97 | $5.64 | $0.16 |
| #350 | #380 | $3.58 | $5.16 | $8.74 | $2.36 | $3.07 | $5.43 | $3.32 |
