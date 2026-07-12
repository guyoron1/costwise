# Benchmark Comparison — July 12, 2026

## Setup
- 30 issues cloned from originals #174-#203
- Set A (#321-#350): Baseline (no optimization)
- Set B (#351-#380): RTK + Ponytail
- All runs on same day, Vertex AI, Claude Opus 4.6

## Benchmark Design Note
Original RTK+Ponytail triage labeled 23/30 Set B issues as "duplicate" because
Set A clones already had PRs in the same repo. These 23 were fixed (duplicate
label removed, ready-to-code added, /fs-code re-triggered). The corrected code
runs are in `rtk+ponytail/code-corrected/`.

## Results (Corrected — All 30 Pairs)

### Per-Phase Costs

| Phase | Baseline Total | RTK+Ponytail Total | Savings | % Saved |
|-------|---------------|-------------------|---------|---------|
| Triage | $13.77 | $6.53 | $7.24 | 52.6% |
| Code | $84.08 | $63.70 | $20.38 | 24.2% |
| **TOTAL** | **$97.86** | **$70.24** | **$27.62** | **28.2%** |

### Per-Issue Averages

| Phase | Baseline Avg | RTK+Ponytail Avg |
|-------|-------------|-----------------|
| Triage | $0.46 | $0.22 |
| Code | $2.80 | $2.12 |

### Duration

| Phase | Baseline (min) | RTK+Ponytail (min) | Saved |
|-------|---------------|-------------------|-------|
| Triage | 111.1 | 65.4 | 45.8 min |
| Code | 361.1 | 293.5 | 67.6 min |
| **TOTAL** | **472.2** | **358.8** | **113.4 min** |

### Token Usage

| Metric | Baseline | RTK+Ponytail | % Saved |
|--------|---------|-------------|---------|
| Output tokens | 610,165 | 302,144 | 50.5% |
| Cache read tokens | 66,693,697 | 38,852,529 | 41.7% |
| Cache write tokens | 2,680,420 | 2,025,158 | 24.4% |
| **Total tokens** | **69,991,943** | **41,194,810** | **41.1%** |

## Statistical Analysis (Triage+Code, 30 paired issues)

- RTK cheaper in **26/30** pairs
- Mean savings per issue: $0.92
- Median savings: $0.77
- Wilcoxon signed-rank test statistic: 34.00
- **p-value: 0.000007** (highly significant)

## Per-Issue Pair Breakdown

| BL# | RTK# | BL Total | RTK Total | Saved |
|-----|------|---------|----------|-------|
| #321 | #351 | $3.16 | $1.60 | $1.56 |
| #322 | #352 | $3.77 | $1.21 | $2.55 |
| #323 | #353 | $2.51 | $1.69 | $0.82 |
| #324 | #354 | $4.58 | $3.81 | $0.77 |
| #325 | #355 | $2.84 | $0.93 | $1.91 |
| #326 | #356 | $3.39 | $2.15 | $1.24 |
| #327 | #357 | $3.39 | $1.56 | $1.83 |
| #328 | #358 | $2.00 | $1.79 | $0.21 |
| #329 | #359 | $4.84 | $1.37 | $3.47 |
| #330 | #360 | $3.04 | $1.97 | $1.08 |
| #331 | #361 | $1.52 | $1.16 | $0.36 |
| #332 | #362 | $3.33 | $2.85 | $0.48 |
| #333 | #363 | $5.38 | $4.76 | $0.62 |
| #334 | #364 | $7.91 | $5.31 | $2.59 |
| #335 | #365 | $3.09 | $2.47 | $0.63 |
| #336 | #366 | $1.89 | $1.68 | $0.21 |
| #337 | #367 | $3.42 | $1.18 | $2.24 |
| #338 | #368 | $4.17 | $3.72 | $0.45 |
| #339 | #369 | $2.42 | $1.49 | $0.93 |
| #340 | #370 | $1.02 | $1.83 | -$0.81 |
| #341 | #371 | $2.69 | $1.86 | $0.83 |
| #342 | #372 | $2.60 | $2.03 | $0.57 |
| #343 | #373 | $2.16 | $1.49 | $0.67 |
| #344 | #374 | $2.76 | $3.55 | -$0.80 |
| #345 | #375 | $3.94 | $2.44 | $1.50 |
| #346 | #376 | $1.56 | $1.74 | -$0.18 |
| #347 | #377 | $1.53 | $1.68 | -$0.14 |
| #348 | #378 | $1.65 | $1.39 | $0.26 |
| #349 | #379 | $7.72 | $7.17 | $0.55 |
| #350 | #380 | $3.58 | $2.36 | $1.22 |
