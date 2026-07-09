# Baseline Review Phase — Full Analytics (No Costwise Proxy)

**Date:** 2026-07-08
**Pipeline:** FullSend native (Vertex AI direct)
**Commit:** `f96750b` (costwise removed)
**PRs:** #204–#228 on `guyoron1/fullsend`
**Generated:** 2026-07-08

---

## Executive Summary

| Metric | Value |
|--------|-------|
| Runs | 25 |
| Successful | 24 (96%) |
| Failed | 1 |
| Total Cost | $73.09 |
| Avg Cost | $2.92 |
| Median Cost | $3.01 |
| Model(s) | claude-opus-4-6 |
| Total Tokens | 14,363,726 |
| Cache Hit Ratio | 90.4% |
| Avg Duration | 11.3m |

---

## Cost Analysis

| Stat | USD |
|------|-----|
| TOTAL | $73.09 |
| MEAN | $2.92 |
| MEDIAN | $3.01 |
| MIN | $0.75 |
| MAX | $5.54 |
| STDEV | $1.26 |
| P25 | $2.16 |
| P75 | $3.70 |
| P90 | $4.57 |
| P95 | $5.01 |

### Cost Distribution

```
$0.00-$1.00  ███                  (3)
$1.00-$2.00  █                    (1)
$2.00-$3.00  ████████             (8)
$3.00-$4.00  ████████             (8)
$4.00-$5.00  ███                  (3)
$5.00-$6.00  ██                   (2)
```

---

## Token Usage — Detailed Statistics

| Stat | Input | Output | Cache Read | Cache Create | Total |
|------|-------|--------|------------|--------------|-------|
| TOTAL | 21,640 | 327,859 | 12,978,827 | 1,035,400 | 14,363,726 |
| MEAN | 865 | 13,114 | 519,153 | 41,416 | 574,549 |
| MEDIAN | 16 | 12,813 | 511,399 | 40,995 | 573,202 |
| MIN | 6 | 7,034 | 322,439 | 9,155 | 352,718 |
| MAX | 8,480 | 22,128 | 871,277 | 113,208 | 966,217 |
| STDEV | 1,852 | 4,401 | 132,317 | 26,976 | 153,393 |
| P25 | 9 | 10,131 | 421,628 | 17,614 | 470,624 |
| P75 | 1,111 | 15,660 | 555,302 | 59,976 | 611,194 |
| P90 | 2,399 | 19,000 | 672,305 | 68,362 | 749,124 |
| P95 | 3,190 | 21,277 | 752,056 | 81,182 | 880,214 |

**Cache hit ratio:** 90.4%

---

## Duration Analysis

### Overall Duration

| Stat | ms | Human |
|------|-----|-------|
| TOTAL | 16,939,863 | 4.7h |
| MEAN | 677,594 | 11.3m |
| MEDIAN | 688,726 | 11.5m |
| MIN | 288,148 | 4.8m |
| MAX | 1,170,299 | 19.5m |
| STDEV | 236,313 | 3.9m |
| P25 | 535,060 | 8.9m |
| P75 | 886,211 | 14.8m |
| P90 | 950,221 | 15.8m |
| P95 | 989,461 | 16.5m |

### Duration Breakdown by Phase

| Phase | Total | Mean | Median | Min | Max |
|-------|-------|------|--------|-----|-----|
| Sandbox Create | 23.0m | 55s | 54s | 52s | 1.0m |
| Agent Execution | 4.0h | 9.6m | 9.7m | 3.1m | 17.8m |
| Overhead | 20.3m | 49s | 49s | 46s | 53s |

---

## Conversation Metrics

| Stat | Turns | Tool Calls |
|------|-------|------------|
| TOTAL | 568.0 | 2182.0 |
| MEAN | 22.7 | 87.3 |
| MEDIAN | 31.0 | 60.0 |
| MIN | 4.0 | 30.0 |
| MAX | 43.0 | 250.0 |
| STDEV | 14.3 | 56.2 |
| P25 | 7.0 | 45.0 |
| P75 | 34.0 | 115.0 |
| P90 | 37.6 | 148.4 |
| P95 | 39.6 | 195.6 |

---

## Review Outcomes

### Action Distribution

| Action | Count | % |
|--------|-------|---|
| approve | 12 | 48% |
| comment | 10 | 40% |
| request-changes | 3 | 12% |

### Findings Analysis

**Total findings across all reviews:** 68

| Severity | Count |
|----------|-------|
| high | 3 |
| medium | 19 |
| low | 46 |

**Findings per run:** mean 2.7, median 2, min 0, max 10

---

## Agent Structure

- **Transcript files per run:** mean 6.0, median 6, min 1, max 7
- **Iterations:** all runs completed in 25 × 1 iteration (no retries)
- **Model:** claude-opus-4-6

---

## Failure Analysis

1 run(s) failed:

| PR | Cost | Turns | Tools | Tokens Total | Duration | Transcripts | Review Action |
|-----|------|-------|-------|-------------|----------|-------------|---------------|
| #220 | $5.54 | 43 | 204 | 966,217 | 14.8m | 7 | comment |

Failed runs consumed $5.54 (7.6% of phase cost).

---

## Per-Run Detail

| PR | Exit | Cost | Turns | Tools | Input | Output | Cache Read | Cache Create | Total Tokens | Duration | Sandbox | Agent | Overhead | Transcripts | Review Action | Findings | Trace ID |
|-----|------|------|-------|-------|-------|--------|------------|--------------|-------------|----------|---------|-------|----------|-------------|---------------|----------|----------|
| #204 | OK | $2.36 | 34 | 128 | 18 | 15,660 | 511,399 | 84,117 | 611,194 | 10.7m | 55s | 9.0m | 46s | 6 | comment | 0 | `08db1d67cf37…` |
| #205 | OK | $2.40 | 40 | 109 | 1,285 | 13,015 | 492,166 | 66,736 | 573,202 | 9.3m | 56s | 7.6m | 48s | 6 | approve | 2 | `3e2fbd89b26f…` |
| #206 | OK | $4.54 | 10 | 60 | 633 | 13,724 | 507,215 | 23,383 | 544,955 | 16.2m | 1.0m | 14.3m | 53s | 7 | comment | 10 | `180e8f711f5a…` |
| #207 | OK | $1.46 | 31 | 72 | 16 | 12,872 | 421,628 | 46,854 | 481,370 | 8.9m | 57s | 7.1m | 49s | 6 | approve | 2 | `eb503bcb515c…` |
| #208 | OK | $4.59 | 4 | 54 | 6 | 12,659 | 322,439 | 17,614 | 352,718 | 14.8m | 56s | 13.0m | 51s | 7 | comment | 7 | `c3e83cebceba…` |
| #209 | OK | $3.33 | 6 | 45 | 8 | 7,034 | 450,553 | 10,217 | 467,812 | 11.6m | 1.0m | 9.7m | 51s | 7 | approve | 1 | `aede0062f6e3…` |
| #210 | OK | $3.06 | 8 | 52 | 8 | 9,442 | 409,635 | 15,635 | 434,720 | 15.3m | 54s | 13.6m | 47s | 6 | request-changes | 6 | `e23c22dcb9fa…` |
| #211 | OK | $2.50 | 34 | 115 | 1,111 | 21,796 | 522,706 | 61,189 | 606,802 | 11.5m | 56s | 9.7m | 49s | 6 | comment | 4 | `edb2b4b25efd…` |
| #212 | OK | $2.97 | 7 | 44 | 9 | 8,617 | 555,302 | 11,286 | 575,214 | 16.6m | 54s | 14.8m | 48s | 7 | comment | 0 | `8e82f7385298…` |
| #213 | OK | $2.10 | 36 | 112 | 19 | 17,857 | 673,243 | 61,374 | 752,493 | 8.9m | 52s | 7.3m | 46s | 6 | approve | 1 | `4fe141ddcce4…` |
| #214 | OK | $4.03 | 10 | 65 | 9 | 17,505 | 543,153 | 24,668 | 585,335 | 19.5m | 54s | 17.8m | 50s | 7 | request-changes | 10 | `7bb582d0a8e5…` |
| #215 | OK | $0.75 | 31 | 30 | 18 | 9,006 | 539,141 | 40,995 | 589,160 | 4.8m | 53s | 3.1m | 46s | 1 | approve | 0 | `b44b67ed720b…` |
| #216 | OK | $3.82 | 5 | 40 | 7 | 7,136 | 411,379 | 9,825 | 428,347 | 11.7m | 53s | 10.0m | 49s | 7 | approve | 0 | `2bb0eda665f9…` |
| #217 | OK | $0.87 | 33 | 32 | 18 | 10,131 | 527,084 | 56,557 | 593,790 | 5.1m | 56s | 3.4m | 47s | 1 | approve | 0 | `d6105de6d091…` |
| #218 | OK | $3.70 | 10 | 57 | 11 | 19,203 | 568,323 | 30,914 | 618,451 | 13.1m | 54s | 11.3m | 50s | 6 | comment | 4 | `946228170f66…` |
| #219 | OK | $3.01 | 35 | 162 | 2,257 | 14,274 | 667,564 | 59,976 | 744,071 | 9.8m | 55s | 8.1m | 49s | 6 | approve | 3 | `970e2d06a2c8…` |
| #220 | FAIL | $5.54 | 43 | 204 | 3,365 | 22,128 | 871,277 | 69,447 | 966,217 | 14.8m | 54s | 13.1m | 46s | 7 | comment | 4 | `22ada6f16210…` |
| #221 | OK | $5.12 | 37 | 250 | 8,480 | 18,697 | 771,760 | 113,208 | 912,145 | 15.2m | 59s | 13.3m | 50s | 7 | request-changes | 5 | `b0842bdab35a…` |
| #222 | OK | $2.16 | 31 | 124 | 16 | 10,719 | 400,394 | 59,495 | 470,624 | 10.2m | 54s | 8.5m | 49s | 6 | approve | 1 | `9dcd27cb247d…` |
| #223 | OK | $3.18 | 7 | 47 | 9 | 13,429 | 527,699 | 17,820 | 558,957 | 14.2m | 54s | 12.5m | 48s | 7 | comment | 3 | `db52e73b90e9…` |
| #224 | OK | $3.12 | 7 | 57 | 9 | 7,195 | 481,022 | 9,155 | 497,381 | 9.9m | 53s | 8.2m | 48s | 6 | comment | 2 | `de4e28c44e4e…` |
| #225 | OK | $0.88 | 32 | 42 | 15 | 10,209 | 376,860 | 30,343 | 417,427 | 5.4m | 55s | 3.7m | 49s | 6 | approve | 1 | `b632bb4faeb9…` |
| #226 | OK | $3.05 | 6 | 45 | 7 | 12,423 | 324,918 | 16,168 | 353,516 | 12.3m | 53s | 10.6m | 46s | 6 | comment | 0 | `487df6f74c80…` |
| #227 | OK | $2.49 | 33 | 125 | 2,495 | 10,315 | 431,068 | 53,435 | 497,313 | 6.3m | 54s | 4.5m | 49s | 6 | approve | 0 | `2ee924594c4e…` |
| #228 | OK | $2.06 | 38 | 111 | 1,811 | 12,813 | 670,899 | 44,989 | 730,512 | 6.5m | 1.0m | 4.6m | 53s | 6 | approve | 2 | `177f88a7d036…` |
| **TOTAL** | **24/25** | **$73.09** | **568** | **2182** | **21,640** | **327,859** | **12,978,827** | **1,035,400** | **14,363,726** | **4.7h** | — | — | — | — | — | — | — |

---

## Data Source

- **Artifacts:** `fullsend-review` from each dispatch run
- **Telemetry files:** `metrics.json`, `run-summary.json`, `run-telemetry.jsonl` (FullSend L1 local tier)
- **Full analytics JSON:** `/tmp/baseline-30-v2/review_full_analytics.json`
- **Fields per run:** exit_code, cost, 4 token types, turns, tool_calls, iterations, duration breakdown (sandbox/agent/overhead), timestamps, trace_id, transcript count, review action, findings count + severity breakdown
