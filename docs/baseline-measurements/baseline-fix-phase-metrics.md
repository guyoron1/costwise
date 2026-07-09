# Baseline Fix Phase — Full Analytics (No Costwise Proxy)

**Date:** 2026-07-08
**Pipeline:** FullSend native (Vertex AI direct)
**Commit:** `f96750b` (costwise removed)
**PRs with actionable findings:** 9 of 25 reviewed PRs
**Source PRs:** #206, #208, #210, #211, #214, #218, #221, #223, #224

---

## Executive Summary

| Metric | Value |
|--------|-------|
| Runs | 9 |
| Successful | 9 (100%) |
| Failed | 0 |
| Total Cost | $18.86 |
| Avg Cost | $2.10 |
| Median Cost | $1.74 |
| Model(s) | claude-opus-4-6 |
| Total Tokens | 11,261,530 |
| Cache Hit Ratio | 94.5% |
| Avg Duration | 11.7m |

---

## Cost Analysis

| Stat | USD |
|------|-----|
| TOTAL | $18.86 |
| MEAN | $2.10 |
| MEDIAN | $1.74 |
| MIN | $1.29 |
| MAX | $4.01 |
| STDEV | $0.83 |
| P25 | $1.61 |
| P75 | $2.42 |
| P90 | $2.84 |
| P95 | $3.43 |

### Cost Distribution

```
$1.00-$2.00  ██████               (6)
$2.00-$3.00  ██                   (2)
$4.00-$5.00  █                    (1)
```

---

## Token Usage — Detailed Statistics

| Stat | Input | Output | Cache Read | Cache Create | Total |
|------|-------|--------|------------|--------------|-------|
| TOTAL | 307 | 124,519 | 10,642,471 | 494,233 | 11,261,530 |
| MEAN | 34 | 13,835 | 1,182,496 | 54,914 | 1,251,281 |
| MEDIAN | 34 | 11,707 | 1,284,138 | 45,475 | 1,327,573 |
| MIN | 8 | 3,590 | 123,391 | 28,787 | 162,246 |
| MAX | 92 | 29,585 | 2,663,898 | 127,073 | 2,820,648 |
| STDEV | 23 | 8,115 | 728,805 | 31,710 | 760,649 |
| P25 | 22 | 8,293 | 793,488 | 31,694 | 884,383 |
| P75 | 36 | 18,643 | 1,515,781 | 69,466 | 1,600,539 |
| P90 | 48 | 22,571 | 1,780,579 | 83,198 | 1,864,992 |
| P95 | 69 | 26,078 | 2,222,238 | 105,135 | 2,342,820 |

**Cache hit ratio:** 94.5%

---

## Duration Analysis

### Overall Duration

| Stat | ms | Human |
|------|-----|-------|
| TOTAL | 6,320,679 | 1.8h |
| MEAN | 702,297 | 11.7m |
| MEDIAN | 641,870 | 10.7m |
| MIN | 469,515 | 7.8m |
| MAX | 1,073,996 | 17.9m |
| STDEV | 186,095 | 3.1m |
| P25 | 602,206 | 10.0m |
| P75 | 780,207 | 13.0m |
| P90 | 888,232 | 14.8m |
| P95 | 981,114 | 16.4m |

### Duration Breakdown by Phase

| Phase | Total | Mean | Median | Min | Max |
|-------|-------|------|--------|-----|-----|
| Sandbox Create | 8.2m | 55s | 54s | 52s | 1.0m |
| Agent Execution | 1.3h | 8.9m | 7.9m | 5.1m | 15.1m |
| Overhead | 17.3m | 1.9m | 1.9m | 1.9m | 2.0m |

---

## Conversation Metrics

| Stat | Turns | Tool Calls |
|------|-------|------------|
| TOTAL | 234.0 | 491.0 |
| MEAN | 26.0 | 54.6 |
| MEDIAN | 30.0 | 55.0 |
| MIN | 6.0 | 37.0 |
| MAX | 40.0 | 75.0 |
| STDEV | 11.1 | 12.1 |
| P25 | 21.0 | 44.0 |
| P75 | 31.0 | 62.0 |
| P90 | 39.2 | 67.8 |
| P95 | 39.6 | 71.4 |

---

## Fix Outcomes

### Fix Action Distribution

| Action | Count | % |
|--------|-------|---|
| disagree | 11 | 21% |
| fix | 41 | 79% |

**Total actions across all runs:** 52
**Findings fixed:** 41 of 52 (78%)
**Findings disagreed:** 11 of 52 (21%)

### Files Changed

**Files changed per run:** mean 1.7, median 1, min 1, max 4
**Total files changed:** 15

**Tests passed:** 9/9 runs

---

## Agent Structure

- **Transcript files per run:** mean 5.9, median 6, min 3, max 8
- **Iterations:** all runs completed in 9 × 1 iteration (no retries)
- **Model:** claude-opus-4-6

---

## Per-Run Detail

| PR | Exit | Cost | Turns | Tools | Input | Output | Cache Read | Cache Create | Total Tokens | Duration | Sandbox | Agent | Overhead | Transcripts | Fix Actions | Files Changed | Tests | Trace ID |
|-----|------|------|-------|-------|-------|--------|------------|--------------|-------------|----------|---------|-------|----------|-------------|-------------|---------------|-------|----------|
| #206 | OK | $4.01 | 40 | 53 | 92 | 29,585 | 2,663,898 | 127,073 | 2,820,648 | 17.9m | 54s | 15.1m | 1.9m | 7 | 10 (fix:9, disagree:1) | 4 | pass | `9142dc926d04…` |
| #208 | OK | $2.42 | 22 | 55 | 22 | 18,643 | 793,488 | 72,230 | 884,383 | 14.0m | 55s | 11.2m | 1.9m | 5 | 7 (fix:6, disagree:1) | 2 | pass | `ac78f4d8b5f6…` |
| #210 | OK | $1.29 | 6 | 43 | 8 | 3,590 | 123,391 | 35,257 | 162,246 | 7.8m | 53s | 5.1m | 1.9m | 3 | 8 (fix:7, disagree:1) | 1 | pass | `cbc96c54d39d…` |
| #211 | OK | $1.97 | 30 | 66 | 34 | 8,293 | 1,292,619 | 54,406 | 1,355,352 | 10.3m | 53s | 7.5m | 2.0m | 5 | 4 (fix:4) | 1 | pass | `55b05cdd93e9…` |
| #214 | OK | $1.74 | 31 | 62 | 37 | 15,255 | 1,515,781 | 69,466 | 1,600,539 | 12.9m | 52s | 10.1m | 1.9m | 8 | 8 (fix:4, disagree:4) | 1 | pass | `d1807e4b9d00…` |
| #218 | OK | $1.61 | 30 | 56 | 34 | 11,707 | 1,284,138 | 31,694 | 1,327,573 | 10.0m | 1.0m | 7.0m | 2.0m | 6 | 5 (fix:4, disagree:1) | 2 | pass | `53a4e8be4c82…` |
| #221 | OK | $2.55 | 39 | 75 | 36 | 20,818 | 1,559,750 | 45,475 | 1,626,079 | 13.0m | 54s | 10.2m | 1.9m | 5 | 5 (fix:4, disagree:1) | 2 | pass | `1abc7e9b7d2b…` |
| #223 | OK | $1.73 | 21 | 37 | 25 | 6,936 | 861,614 | 28,787 | 897,362 | 8.6m | 57s | 5.7m | 2.0m | 7 | 3 (fix:2, disagree:1) | 1 | pass | `c836d8aefd9b…` |
| #224 | OK | $1.55 | 15 | 44 | 19 | 9,692 | 547,792 | 29,845 | 587,348 | 10.7m | 54s | 7.9m | 1.9m | 7 | 2 (fix:1, disagree:1) | 1 | pass | `71e73e9c072b…` |
| **TOTAL** | **9/9** | **$18.86** | **234** | **491** | **307** | **124,519** | **10,642,471** | **494,233** | **11,261,530** | **1.8h** | — | — | — | — | — | — | — | — |

---

## Per-Run Fix Details

### PR #206

- **Actions:** fix: 9, disagree: 1
- **Files changed:** internal/scaffold/fullsend-repo/scripts/post-review.sh, internal/scaffold/fullsend-repo/skills/pr-review/SKILL.md, docs/agents/review.md, internal/scaffold/fullsend-repo/agents/review.md
- **Summary:** Addressed 9 of 10 review findings. The key fix adds defense-in-depth governance-document enforcement in post-review.sh, mirroring the protected-path downgrade pattern. SKILL.md was updated for consist…

### PR #208

- **Actions:** fix: 6, disagree: 1
- **Files changed:** internal/scaffold/fullsend-repo/agents/fix.md, internal/scaffold/fullsend-repo/skills/fix-review/SKILL.md
- **Summary:** Addressed 6 of 7 review findings. Fixed: missing scan-secrets before merge commit, updated agent description for expanded responsibility, added conditional branching for clean merges, added progress m…

### PR #210

- **Actions:** fix: 7, disagree: 1
- **Files changed:** internal/scaffold/fullsend-repo/scripts/pre-retro.sh
- **Summary:** Addressed all 8 review findings on PR #210. Fixed the high-severity API contract violation by replacing gh auth status (which fails for GitHub App installation tokens) with gh api /rate_limit. Made GH…

### PR #211

- **Actions:** fix: 4
- **Files changed:** internal/scaffold/fullsend-repo/skills/retro-analysis/SKILL.md
- **Summary:** Addressed all 4 review findings (2 medium, 2 low). All fixes are minimal text changes to the retro-analysis skill document: (1) appended colon to search phrase to prevent substring false positives, (2…

### PR #214

- **Actions:** fix: 4, disagree: 4
- **Files changed:** internal/scaffold/fullsend-repo/skills/pr-review/SKILL.md
- **Summary:** Addressed 4 of 8 review findings with code changes to SKILL.md: fixed the logic-error in outcome determination (6f carve-out + constraints), specified concrete exemption examples, aligned formatting w…

### PR #218

- **Actions:** fix: 4, disagree: 1
- **Files changed:** AGENTS.md, internal/scaffold/fullsend-repo/harness/README.md
- **Summary:** Addressed 4 of 5 review findings. The root cause was that the PR treated harness/ as equally deprecated as agents/ and skills/, but harness configs are actively embedded into the Go binary via //go:em…

### PR #221

- **Actions:** fix: 4, disagree: 1
- **Files changed:** internal/scaffold/fullsend-repo/scripts/pre-retro.sh, internal/scaffold/fullsend-repo/scripts/pre-retro-test.sh
- **Summary:** Addressed 4 of 5 review findings. Fixed paginated API producing invalid JSON (HIGH), uncaught jq assembly failure (MEDIUM), stderr contaminating JSON variables (LOW), and unsanitized warning messages …

### PR #223

- **Actions:** fix: 2, disagree: 1
- **Files changed:** AGENTS.md
- **Summary:** Addressed 2 of 3 review findings. Added reference to internal/fetch/fetch.go as the canonical SSRF-hardened HTTP client and aligned the io.LimitReader default from 1 MB to 10 MB to match DefaultPolicy…

### PR #224

- **Actions:** fix: 1, disagree: 1
- **Files changed:** AGENTS.md
- **Summary:** Addressed 1 of 2 review findings. Rewrote the build-metadata-stamping paragraph in AGENTS.md to use aspirational language describing the intended deploy-time source stamping pattern, rather than asser…

---

## Data Source

- **Artifacts:** `fullsend-fix` from each dispatch run
- **Telemetry files:** `metrics.json`, `run-summary.json`, `run-telemetry.jsonl` (FullSend L1 local tier)
- **Full analytics JSON:** `/tmp/baseline-30-v2/fix_full_analytics.json`
- **Fields per run:** exit_code, cost, 4 token types, turns, tool_calls, iterations, duration breakdown (sandbox/agent/overhead), timestamps, trace_id, transcript count, fix actions (fix/disagree), files changed, tests passed, fix summary
