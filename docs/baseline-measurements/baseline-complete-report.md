# FullSend Baseline Analytics — Complete Pipeline Report

**Date:** 2026-07-08
**Pipeline:** FullSend native (Vertex AI direct, no costwise proxy)
**Model:** claude-opus-4-6
**Commit:** `f96750b`
**Issues:** #174–#203 on `guyoron1/fullsend` (30 mirrored from upstream)
**PRs:** #204–#228 (25 created by code agent)

This document captures the **unoptimized baseline** cost and performance of the FullSend
agent pipeline running Claude Opus 4.6 on Vertex AI with zero cost optimization.
It establishes the reference point against which costwise routing, RTK context pruning,
Ponytail prompt compression, and other optimization strategies will be measured.

---

## Pipeline Summary

```
Issue Created → Triage → Code → Review → Fix
     30           30      30      25       9
```

| Phase | Runs | Success | Failed | Total Cost | Avg Cost | Median Cost | Total Tokens | Avg Duration |
|-------|------|---------|--------|------------|----------|-------------|-------------|-------------|
| Triage | 30 | 30 (100%) | 0 | $12.81 | $0.43 | $0.42 | 7,456,045 | 3.5m |
| Code | 30 | 27 (90%) | 3 | $83.58 | $2.79 | $2.29 | 55,625,286 | 11.9m |
| Review | 25 | 24 (96%) | 1 | $73.09 | $2.92 | $3.01 | 14,363,726 | 11.3m |
| Fix | 9 | 9 (100%) | 0 | $18.86 | $2.10 | $1.74 | 11,261,530 | 11.7m |
| **TOTAL** | **94** | **90** | **4** | **$188.34** | **$2.00** | — | **88,706,587** | — |

---

## Cost Breakdown

### Total Pipeline Cost: $188.34

| Phase | Cost | % of Total | Visual |
|-------|------|------------|--------|
| Triage | $12.81 | 6.8% | ███ |
| Code | $83.58 | 44.4% | ██████████████████████ |
| Review | $73.09 | 38.8% | ███████████████████ |
| Fix | $18.86 | 10.0% | █████ |

### Cost per Issue (Full Pipeline)

- **Average cost to process one issue through the full pipeline:** $6.28
- **Triage only:** $0.43
- **Code only:** $2.79
- **Review only:** $2.92
- **Fix only:** $2.10

### Cost Distribution per Phase

| Phase | Min | P25 | Median | P75 | P90 | P95 | Max | Stdev |
|-------|-----|-----|--------|-----|-----|-----|-----|-------|
| Triage | $0.28 | $0.37 | $0.42 | $0.51 | $0.53 | $0.55 | $0.55 | $0.08 |
| Code | $0.70 | $1.60 | $2.29 | $3.76 | $4.66 | $5.86 | $8.08 | $1.59 |
| Review | $0.75 | $2.16 | $3.01 | $3.70 | $4.57 | $5.01 | $5.54 | $1.26 |
| Fix | $1.29 | $1.61 | $1.74 | $2.42 | $2.84 | $3.43 | $4.01 | $0.83 |

### Cost Efficiency

| Phase | Cache Hit Ratio | Effective $/1K tokens |
|-------|----------------|----------------------|
| Triage | 90.1% | $0.002 |
| Code | 96.7% | $0.002 |
| Review | 90.4% | $0.005 |
| Fix | 94.5% | $0.002 |

---

## Token Usage Breakdown

| Phase | Input | Output | Cache Read | Cache Create | Total |
|-------|-------|--------|------------|--------------|-------|
| Triage | 461 | 199,679 | 6,537,261 | 718,644 | 7,456,045 |
| Code | 8,962 | 336,706 | 53,482,606 | 1,797,012 | 55,625,286 |
| Review | 21,640 | 327,859 | 12,978,827 | 1,035,400 | 14,363,726 |
| Fix | 307 | 124,519 | 10,642,471 | 494,233 | 11,261,530 |
| **TOTAL** | **31,370** | **988,763** | **83,641,165** | **4,045,289** | **88,706,587** |

**Overall cache hit ratio:** 94.3%
**Output tokens (billable at full rate):** 988,763 (1.1% of total)

---

## Duration Breakdown

| Phase | Total Wall Time | Mean per Run | Median | P90 | P95 |
|-------|-----------------|-------------|--------|-----|-----|
| Triage | 1.8h | 3.5m | 3.5m | 4.2m | 4.3m |
| Code | 5.9h | 11.9m | 11.1m | 17.6m | 19.1m |
| Review | 4.7h | 11.3m | 11.5m | 15.8m | 16.5m |
| Fix | 1.8h | 11.7m | 10.7m | 14.8m | 16.4m |
| **TOTAL** | **14.2h** | — | — | — | — |

### Time Split (where time goes)

| Phase | Sandbox Create | Agent Execution | Overhead |
|-------|---------------|-----------------|----------|
| Triage | 43s (20%) | 2.2m (62%) | 37s (17%) |
| Code | 55s (8%) | 9.0m (75%) | 2.0m (17%) |
| Review | 55s (8%) | 9.6m (85%) | 49s (7%) |
| Fix | 55s (8%) | 8.9m (76%) | 1.9m (16%) |

---

## Conversation Metrics

| Phase | Total Turns | Avg Turns | Total Tool Calls | Avg Tools | Avg Transcripts |
|-------|-------------|-----------|-----------------|-----------|----------------|
| Triage | 606 | 20.2 | 576 | 19.2 | 1.0 |
| Code | 963 | 32.1 | 2,428 | 80.9 | 6.9 |
| Review | 568 | 22.7 | 2,182 | 87.3 | 6.0 |
| Fix | 234 | 26.0 | 491 | 54.6 | 5.9 |

---

## Review Outcomes

| Action | Count | % |
|--------|-------|---|
| approve | 12 | 48% |
| comment | 10 | 40% |
| request-changes | 3 | 12% |

**Total review findings:** 68

| Severity | Count |
|----------|-------|
| high | 3 |
| medium | 19 |
| low | 46 |

---

## Fix Outcomes

**9 PRs had actionable findings → 9 fix runs triggered**

- Findings fixed: 41 (78%)
- Findings disagreed: 11 (21%)
- Tests passed: 9/9

---

## Failure Analysis

| Phase | Failed | Cost Lost | % of Phase Cost |
|-------|--------|-----------|----------------|
| Triage | 0 | $0.00 | 0% |
| Code | 3 | $14.98 | 17.9% |
| Review | 1 | $5.54 | 7.6% |
| Fix | 0 | $0.00 | 0% |
| **TOTAL** | **4** | **$20.52** | **10.9%** |

### Failed Runs Detail

| Phase | Issue/PR | Cost | Turns | Tools | Duration |
|-------|---------|------|-------|-------|----------|
| Code | #178 | $2.67 | 11 | 89 | 12.0m |
| Code | #186 | $8.08 | 90 | 172 | 22.7m |
| Code | #202 | $4.23 | 60 | 98 | 17.6m |
| Review | PR #220 | $5.54 | 43 | 204 | 14.8m |

---

## Key Observations

### Cost Structure

1. **Code and Review dominate cost** — together they account for $156.67 (83% of total). Triage and fix are comparatively cheap.
2. **High cost variance in Code phase** — stdev $1.59, range $0.70–$8.08. Some issues are 10x more expensive than others.
3. **Cache hit ratios are excellent** — 94% overall, meaning prompt caching is working effectively. The majority of input tokens come from cache reads at reduced pricing.

### Performance

4. **Triage is fast and reliable** — 100% success, 3.5m average, narrow cost distribution ($0.08 stdev).
5. **Code agent is the bottleneck** — 11.9m average, up to 22.7m for complex issues. 3/30 failure rate.
6. **Review matches code in cost** — $2.92 average vs code's $2.79, but with higher reliability (96% vs 90%).

### Token Economics

7. **Output tokens are the primary cost driver** — only 1.1% of total tokens but billed at full rate (no caching). 988,763 output tokens across the pipeline.
8. **Cache creation tokens are one-time overhead** — 4,045,289 tokens (4.6% of total), amortized across cache reads.

### Optimization Opportunities

9. **Costwise routing target**: Route simple triage/review calls to Sonnet where quality is equivalent. Potential savings on the $85.90 triage+review spend.
10. **RTK context pruning target**: Reduce cache_creation and cache_read tokens by pruning irrelevant context. The code agent reads 1,782,753 cache tokens per run on average.
11. **Ponytail compression target**: Compress system prompts and context to reduce input volume. Could meaningfully reduce the 94% cache hit tokens at their reduced (but non-zero) pricing.
12. **Fix efficiency is high** — 9/9 success, 79% of findings actually fixed (21% disagreed). At $2.10 avg cost, fix is cheap relative to the value delivered.

---

## Data Sources

| Phase | Analytics JSON | Metrics Doc |
|-------|---------------|-------------|
| Triage | `triage_full_analytics.json` | `baseline-triage-phase-metrics.md` |
| Code | `code_full_analytics.json` | `baseline-code-phase-metrics.md` |
| Review | `review_full_analytics.json` | `baseline-review-phase-metrics.md` |
| Fix | `fix_full_analytics.json` | `baseline-fix-phase-metrics.md` |

**Artifact structure per run:**
```
agent-{type}-{id}/
  metrics.json              — tokens, cost, model, turns, tool_calls, iterations
  run-summary.json          — trace_id, agent, exit_code, duration_ms, steps[]
  run-telemetry.jsonl       — OpenTelemetry spans (gen_ai.* attributes)
  logs/openshell-gateway.log
  logs/openshell-sandbox.log
  iteration-1/
    output.jsonl
    output/{agent}-result.json  — agent-specific decision output
    transcripts/*.jsonl         — conversation transcripts
```

All raw data stored at `/tmp/baseline-30-v2/`.
