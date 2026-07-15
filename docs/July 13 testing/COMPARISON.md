# LSP Experiment Results — July 13, 2026

## Experiment Design
- **Control:** RTK+Ponytail, no LSP on review (July 12 data, 29 runs)
- **Treatment:** RTK+Ponytail + gopls-lsp on review (July 13 data, 29 runs)
- **What changed:** Added `plugins/gopls-lsp` to `review.yaml` harness config
- **Same issues:** Set B (#351-#380, excluding #378 which has no PR)

## Key Finding
**LSP on the review agent is cost-neutral (+3.0%).** Adding gopls does not save money.

The hypothesis was that LSP would reduce input tokens by replacing broad file scans with
targeted lookups (go-to-definition, find-references). Instead, LSP reads *more* context
via the cache (+35% cache reads), offsetting the input token reduction (-13.7%).

## Aggregate Comparison (Review Phase Only)

| Metric | No-LSP (Jul 12) | With-LSP (Jul 13) | Delta | % Change |
|--------|----------------:|------------------:|------:|---------:|
| Total Cost | $79.53 | $81.93 | $+2.40 | +3.0% |
| Turns | 833 | 971 | +138 | +16.6% |
| Tool Calls | 2,989 | 2,916 | -73 | -2.4% |
| Input Tokens | 32,747 | 28,245 | -4,502 | -13.7% |
| Output Tokens | 428,320 | 437,819 | +9,499 | +2.2% |
| Cache Creation | 1,494,233 | 1,603,569 | +109,336 | +7.3% |
| Cache Read | 17,385,766 | 23,472,270 | +6,086,504 | +35.0% |

## Per-Issue Cost Comparison

| Issue | No-LSP | With-LSP | Delta | % | Verdict |
|-------|-------:|---------:|------:|--:|---------|
| #351 | $1.67 | $0.82 | $-0.85 | -50.9% | cheaper |
| #352 | $3.64 | $4.24 | $+0.59 | +16.3% | costlier |
| #353 | $3.01 | $2.58 | $-0.44 | -14.5% | cheaper |
| #354 | $3.77 | $3.67 | $-0.10 | -2.7% | cheaper |
| #355 | $2.79 | $2.52 | $-0.27 | -9.6% | cheaper |
| #356 | $2.29 | $3.56 | $+1.27 | +55.6% | costlier |
| #357 | $4.16 | $4.27 | $+0.11 | +2.7% | costlier |
| #358 | $3.08 | $4.22 | $+1.15 | +37.3% | costlier |
| #359 | $2.83 | $3.96 | $+1.13 | +39.9% | costlier |
| #360 | $1.97 | $2.29 | $+0.32 | +16.0% | costlier |
| #361 | $2.31 | $2.10 | $-0.21 | -8.9% | cheaper |
| #362 | $3.56 | $3.51 | $-0.05 | -1.4% | cheaper |
| #363 | $4.64 | $0.98 | $-3.67 | -79.0% | cheaper |
| #364 | $3.97 | $6.88 | $+2.91 | +73.4% | costlier |
| #365 | $2.89 | $4.30 | $+1.41 | +48.7% | costlier |
| #366 | $1.38 | $1.48 | $+0.10 | +7.3% | costlier |
| #367 | $2.31 | $2.30 | $-0.01 | -0.3% | cheaper |
| #368 | $0.79 | $2.74 | $+1.95 | +248.1% | costlier |
| #369 | $3.12 | $2.25 | $-0.87 | -27.9% | cheaper |
| #370 | $2.62 | $2.04 | $-0.58 | -22.1% | cheaper |
| #371 | $0.83 | $2.46 | $+1.63 | +197.8% | costlier |
| #372 | $2.48 | $2.35 | $-0.12 | -5.0% | cheaper |
| #373 | $1.92 | $1.32 | $-0.60 | -31.3% | cheaper |
| #374 | $3.61 | $3.78 | $+0.17 | +4.8% | costlier |
| #375 | $2.38 | $2.37 | $-0.01 | -0.5% | cheaper |
| #376 | $1.28 | $1.97 | $+0.69 | +53.9% | costlier |
| #377 | $2.61 | $0.58 | $-2.03 | -77.9% | cheaper |
| #379 | $5.49 | $4.59 | $-0.90 | -16.4% | cheaper |
| #380 | $2.14 | $1.80 | $-0.34 | -15.9% | cheaper |

**Issues cheaper with LSP:** 16/29 (55%)
**Average cost per review:** No-LSP=$2.74, With-LSP=$2.83

## Variance Analysis

| Stat | No-LSP | With-LSP |
|------|-------:|---------:|
| Mean | $2.74 | $2.83 |
| Median | $2.62 | $2.46 |
| Std Dev | $1.09 | $1.37 |
| Min | $0.79 | $0.58 |
| Max | $5.49 | $6.88 |

## Review Verdicts

| Verdict | No-LSP (Jul 12) | With-LSP (Jul 13) |
|---------|----------------:|------------------:|
| Approved | 18 | 23 |
| Comment | 7 | 6 |
| Changes Requested | 0 | 0 |
| Other | 4 | 0 |

Neither set triggered fix agent (no changes_requested).

## Interpretation

1. **LSP is cost-neutral on review.** The +3% delta is within noise. Half the issues
   cost less with LSP, half cost more. No systematic direction.

2. **LSP shifts the token profile, not the total.** With LSP:
   - Input tokens decrease (-13.7%) — fewer broad file reads
   - Cache reads increase (+35.0%) — LSP queries pull more context
   - These offset each other in cost terms

3. **High variance per-issue.** Some outliers (e.g., #363 saved 79%, #368 cost 248% more)
   suggest the agent's behavior varies more by PR complexity than by LSP availability.

4. **Review quality is comparable.** Both sets had similar verdict distributions
   (mostly approve/comment, no changes_requested).

## Conclusion

**Adding gopls-lsp to the review agent does not reduce costs.** The investment
in plugin setup, gopls binary in the container, and startup time (~54s for sandbox)
is not recouped through token savings. The review agent performs equally well
with file reads + grep as with LSP-powered code navigation.

**Recommendation:** Keep LSP disabled for review. Focus optimization efforts on
other levers (Ponytail compression tuning, model routing, review scope reduction).
