# Costwise x Fullsend Integration Plan

**Date**: 2026-08-11
**Author**: Guy Oron
**Status**: Proposed

---

## Problem

Fullsend runs every agent (triage, code, review) on Opus via Vertex AI. No model routing, no cost optimization. Every file read, every chat reply, every simple triage — all billed at Opus rates ($5/MTok in, $25/MTok out).

Costwise already solves this for Claude Code sessions: per-prompt complexity classification routes to Haiku/Sonnet/Opus dynamically, with feedback loops and budget tracking. Savings: 50-90%.

The gap: Costwise runs as Claude Code hooks. Fullsend runs Claude Code in sandboxes. The integration surface is `settings.json` — Fullsend already generates it.

---

## Approach: Two Phases

### Phase 1 — Install Costwise in the Sandbox Image (Option A)

**What**: Add Costwise to the sandbox container image. Merge its hooks into the `settings.json` that Fullsend already generates for security hooks.

**How it works**: Every Claude prompt inside an agent run fires Costwise's `UserPromptSubmit` hook. The hook classifies the prompt's complexity (10+ weighted signals: intent, error severity, code presence, retry context, multi-file scope, etc.), scores it 0.0–1.0, maps to a tier (SIMPLE/MEDIUM/COMPLEX), and switches the model accordingly.

**Changes required**:

| File | Change |
|------|--------|
| `images/sandbox/Containerfile` | Add `pip install costwise` |
| `internal/security/hooks.go` | Add Costwise hook entries to generated `settings.json` |
| Costwise `user_prompt.py` | Change model names to short form (`haiku`/`sonnet`/`opus`) for Vertex AI compatibility |
| Harness YAMLs (optional) | Add `costwise.toml` as a `host_file` for per-org config |

**What you get**:
- Per-prompt model routing inside every agent run
- Retry detection: if a downgraded prompt fails and the user retries, Costwise bumps the tier back up
- Budget enforcement: per-session and hourly spend limits with auto-downgrade
- Auto-tuning: thresholds self-adjust to keep false-downgrade rate under 3%
- SQLite tracking of every routing decision for post-run analytics

**Vertex AI compatibility**: Claude Code handles model name translation when `CLAUDE_CODE_USE_VERTEX=1`. Costwise writes short names (`haiku`, `sonnet`, `opus`) to `settings.json` — Claude Code resolves them to Vertex AI model IDs. Already proven by Fullsend's existing `--model opus` flag.

**Limitation**: The SQLite tracking DB lives inside the ephemeral sandbox. Cross-run learning requires extracting the DB post-run (addressed in Phase 2).

**Effort**: Hours. No Go code.

---

### Phase 2 — Native Go Port (Option C)

**What**: Port Costwise's classifier, signals, pricing, budget, retry detection, and tracking store to Go inside Fullsend's `internal/` packages.

**Why after Phase 1**: Phase 1 validates the routing logic in production. Phase 2 makes it native, persistent, and gives Fullsend agent-level routing on top of per-prompt routing.

**Architecture**:

```
internal/
  routing/
    classifier.go    — weighted signal scoring → tier (SIMPLE/MEDIUM/COMPLEX)
    signals.go       — extract signals from task description, agent type, error context
    pricing.go       — model registry + cost estimation
    models.go        — Tier, RoutingDecision, SignalBundle types
    budget.go        — per-session/hourly spend enforcement
    feedback/
      detector.go    — retry detection via content fingerprinting
      fingerprint.go — SHA-256 + Jaccard similarity
      tuner.go       — auto-tune thresholds on false downgrades
    tracking/
      store.go       — SQLite store (persists on host, not in sandbox)
```

**Two integration points**:

1. **Agent-level routing** (`internal/cli/run.go`): Before `buildClaudeCommand()`, classify the task and select the initial model. A triage task on a simple issue gets Haiku. A complex multi-file code task gets Opus.

2. **Per-prompt hook binary** (optional): Compile `fullsend route` as a subcommand. Copy the binary into the sandbox. Register it in `settings.json` as a `UserPromptSubmit` hook. Full per-prompt routing in Go — no Python needed.

**What you get beyond Phase 1**:
- Persistent tracking DB on the host (cross-run learning and analytics)
- Agent-level routing (pick the right model before the agent even starts)
- No Python dependency in the sandbox
- Native Go performance
- Org-level configuration via `.fullsend/config.yaml`

**Effort**: 1-2 weeks for agent-level routing. 2-3 weeks with the per-prompt hook binary.

---

## Costwise Routing Algorithm (reference)

**Signal extraction** — 10+ signals from prompt text:
- Intent detection (explain, review, test, fix, debug, generate, refactor, chat)
- Error severity (none → warning → runtime → critical)
- Code presence and block count
- Multi-file scope (2+ file paths referenced)
- Retry context detection
- Token count, conversation depth, tool count

**Scoring** — weighted sum → 0.0 to 1.0:
- Intent: 0.30 weight
- Retry context: 0.15
- Error severity: 0.14
- Code presence: 0.11
- Complexity keywords: 0.10
- Multi-file scope: 0.09
- Length: 0.06
- Error keywords: 0.05

**Tier mapping**:
- Score < 0.20 → SIMPLE (Haiku: $1/MTok in, $5/MTok out)
- Score 0.20–0.55 → MEDIUM (Sonnet: $3/MTok in, $15/MTok out)
- Score > 0.55 → COMPLEX (Opus: $5/MTok in, $25/MTok out)

**Feedback loop**:
- Detects retries via SHA-256 fingerprint + Jaccard word similarity (threshold: 0.7)
- If a downgraded prompt is retried → bump tier, flag as false-downgrade
- Auto-tuner nudges thresholds by 0.01 per false-downgrade event
- Target false-downgrade rate: < 3%

---

## Risk & Mitigations

| Risk | Mitigation |
|------|------------|
| Costwise misclassifies a complex task as simple | Retry detection bumps tier automatically. Auto-tuner adjusts thresholds. Fail-open: if hook crashes, Opus is used. |
| Vertex AI model availability differs from Anthropic | Short model names (`haiku`/`sonnet`/`opus`) are resolved by Claude Code, not Costwise. If a model is unavailable, Claude Code falls back. |
| Sandbox DB is ephemeral (Phase 1) | Phase 2 persists tracking on the host. Interim: extract DB in post-script. |
| Python dependency in sandbox image | Already present (pre-commit, security hooks). Phase 2 eliminates it. |
| Hook latency adds overhead per prompt | Costwise hook runs in <50ms (regex + arithmetic, no network calls). |

---

## Timeline

| Phase | What | Effort | Savings |
|-------|------|--------|---------|
| **Now** | Change harness defaults (triage→haiku, review→sonnet) | Minutes | ~30-40% on triage/review runs |
| **Phase 1** | Costwise in sandbox image | Hours | 50-90% per-prompt optimization |
| **Phase 2** | Go native port | 2-3 weeks | Persistent tracking, agent-level routing, no Python dep |
