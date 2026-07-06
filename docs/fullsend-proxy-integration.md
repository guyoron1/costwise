# Costwise × FullSend Proxy Integration

**Date**: 2026-07-06
**Status**: Shipped to `guyoron1/fullsend` main, pending first test run

---

## What This Is

Costwise runs as a sidecar proxy on the GHA runner during FullSend agent runs. It transparently intercepts all Claude API traffic from the sandbox, classifies request complexity, optionally routes to cheaper models, records everything in SQLite, and forwards to Vertex AI. The agent doesn't know it exists.

**Why**: Hofni asked for a baseline cost measurement — run a representative issue through FullSend, measure what each step costs with Opus-only, then measure with Costwise routing enabled, and verify quality isn't degraded.

---

## Architecture

```
GHA Runner (ubuntu-latest)
├── GCP credentials (from setup-gcp action)
├── Costwise proxy (0.0.0.0:8788, background process)
│   ├── Receives Anthropic-format requests from sandbox
│   ├── Classifies complexity (16 semantic signals)
│   ├── If routing=true: picks cheapest suitable model
│   ├── Translates Anthropic format → Vertex AI format
│   └── Forwards to Vertex AI using runner's GCP creds
│
└── OpenShell Sandbox (Podman container)
    ├── .env.d/ files sourced alphabetically:
    │     code-agent.env    → GH_TOKEN, git identity
    │     gcp-vertex.env    → CLAUDE_CODE_USE_VERTEX=1 (overridden)
    │     z-costwise-proxy.env (loaded LAST):
    │       CLAUDE_CODE_USE_VERTEX=0      ← disables direct Vertex
    │       ANTHROPIC_BASE_URL=http://HOST_IP:8788/v1
    │       ANTHROPIC_API_KEY=sk-ant-api03-costwise-proxy-passthrough
    └── claude --agent code.md → all API calls → proxy → Vertex
```

### The API Redirection Trick

`CLAUDE_CODE_USE_VERTEX=1` makes Claude Code call Vertex AI directly, ignoring `ANTHROPIC_BASE_URL`. By setting it to `0`, Claude Code switches to standard Anthropic API format and respects `ANTHROPIC_BASE_URL`. The proxy receives Anthropic-format requests, translates to Vertex format (via `src/costwise/proxy/vertex.py`), forwards to Google, translates the response back, and returns it. Claude Code thinks it's talking to the Anthropic API. The dummy API key exists only because Claude Code requires some key when `USE_VERTEX=0`.

### Env File Ordering

FullSend sources `.env.d/*.env` alphabetically (`for f in .env.d/*.env; do . "$f"; done`). The `z-` prefix on `z-costwise-proxy.env` ensures it loads after `gcp-vertex.env`, so `CLAUDE_CODE_USE_VERTEX=0` overrides the `=1` set earlier. The `expand: true` in the harness config means `${COSTWISE_PROXY_URL}` gets replaced with the actual runner value before upload to sandbox.

---

## Two Modes

| Mode | `costwise_routing` input | Behavior |
|------|--------------------------|----------|
| **Baseline** (default) | `false` | All requests go to Opus via Vertex. Proxy just records costs. Gives "how much does Opus-only cost?" number. |
| **Routed** | `true` | Proxy actively downgrades simple requests to cheaper models. Measures savings + quality impact (FDR from retries). |

---

## Files Changed

### In FullSend (`guyoron1/fullsend`, commit `818460e1`)

| File | Change |
|------|--------|
| `vendor/costwise-0.1.0-py3-none-any.whl` | New — vendored wheel (not on PyPI) |
| `internal/scaffold/fullsend-repo/env/z-costwise-proxy.env` | New — sandbox env override (`git add -f` required, `*.env` in .gitignore) |
| `internal/scaffold/fullsend-repo/harness/code.yaml` | Added `z-costwise-proxy.env` to `host_files` with `expand: true` |
| `.github/workflows/reusable-code.yml` | Added `costwise_routing` input + 3 steps (install, start, collect) |

### Workflow Steps Added to `reusable-code.yml`

1. **Install Costwise proxy** (after GCP setup) — `pip install vendor/costwise-*.whl[proxy,vertex]`
2. **Start Costwise proxy** — writes `costwise.toml`, starts proxy in background, waits for `/ready`, exports `COSTWISE_PROXY_URL` to `$GITHUB_ENV`
3. **Stop Costwise proxy and collect results** (`if: always()`) — kills proxy, copies DB + logs + eval output to `output/costwise/`

### In Costwise (`the_next_big_thing`)

No changes to the costwise codebase were needed for this integration. The proxy, Vertex adapter, health endpoints, and CLI commands (`eval`, `gain`) already existed.

---

## Artifacts Produced

After each run, `output/costwise/` is included in the existing FullSend artifact upload:

| File | Contents |
|------|----------|
| `costwise.db` | Raw SQLite — routing decisions, signal snapshots, retry events, etc. |
| `eval.json` | Detailed metrics (savings %, FDR, signal stats) |
| `gain.txt` | Cost summary (total spend, per-tier breakdown) |
| `costwise-proxy.log` | Proxy stdout/stderr for debugging |
| `metadata.json` | Run config (routing enabled, run ID, URL) |

---

## Current Scope

All 6 agents have Costwise wired up:

| Agent | Workflow | Harness | Metadata `agent` field |
|-------|----------|---------|----------------------|
| code | `reusable-code.yml` | `code.yaml` | `"code"` |
| triage | `reusable-triage.yml` | `triage.yaml` | `"triage"` |
| review | `reusable-review.yml` | `review.yaml` | `"review"` |
| fix | `reusable-fix.yml` | `fix.yaml` | `"fix"` |
| retro | `reusable-retro.yml` | `retro.yaml` | `"retro"` |
| prioritize | `reusable-prioritize.yml` | `prioritize.yaml` | `"prioritize"` |

Each agent's `metadata.json` includes the agent name, enabling per-agent cost analysis across the full FullSend pipeline.

---

## A/B Testing Phases

Goal: measure cost optimization impact per agent across the full FullSend pipeline. Each phase is a decision point — "is this enough?"

| Phase | What | `costwise_routing` | RTK | Analytics source |
|-------|------|--------------------|-----|-----------------|
| **0 — Baseline** | Costwise proxy passthrough only. No RTK, no routing. All Opus. | `false` | off | Costwise SQLite: model, tokens, cost per request per agent |
| **1 — RTK** | Add RTK inside sandbox for input compression. Costwise still passthrough. | `false` | on | RTK `rtk gain --format json` + costwise SQLite (compare input tokens vs Phase 0) |
| **2 — Costwise (no routing)** | Costwise tracking active, routing disabled. RTK stays on. | `false` | on | Costwise SQLite |
| **3 — Costwise (routing on)** | Enable routing — cheaper models for simple requests. | `true` | on | Costwise SQLite: model distribution, FDR, per-tier costs |

**Ponytail was evaluated and excluded** — it has no self-reporting analytics (only static benchmark numbers). Savings can only be measured via A/B comparison, making it harder to isolate. RTK has `rtk gain --format json` with per-command, per-session, daily, and historical data. See `docs/ponytail-fullsend-integration.md` for research notes.

**Phase 0 is the critical number** — everything else is compared against it.

---

## Pending / Not Yet Done

- **Wheel rebuild**: Costwise code changed (PonytailReader env var fix), need to rebuild wheel (`python -m build`) and copy updated `.whl` to `vendor/` in fullsend.
- **Commit + push**: Changes in both repos (costwise + fullsend) are unstaged.
- **First baseline run**: Trigger `/fs-code` on a test issue in `guyoron1/fullsend` fork to verify end-to-end proxy + data collection.
- **Issue mirroring**: Copy representative issues from `fullsend-ai/fullsend` upstream to fork for testing.
- **Network policy**: Only needed if sandbox can't reach `http://HOST_IP:8788`. Test first.
- **RTK integration** (Phase 1): Install RTK in sandbox, configure Claude Code hooks, add `rtk gain --format json` to artifact collection step.

---

## Key Config (written to `costwise.toml` on the runner)

```toml
[costwise.proxy]
host = "0.0.0.0"
port = 8788

[costwise.proxy.vertex]
enabled = true
project_id = "<from GCP secret>"
region = "<from workflow input>"

[costwise.routing]
enabled = true/false  # controlled by costwise_routing input
enabled_providers = ["anthropic"]
simple_threshold = 0.35
complex_threshold = 0.85

[costwise.tracking]
db_path = "$RUNNER_TEMP/costwise/costwise.db"

[costwise.graph]
enabled = false

[costwise.feedback]
enabled = true

[costwise.integrations]
headroom_enabled = false
rtk_enabled = false
ponytail_enabled = false
```

---

## Related Context

- **Review**: Hofni reviewed the costwise codebase (`docs/costwise-review.html`). Key sections: 8 (build vs buy), 9 (research grounding), 12 (research backing), 13 (OSS replacement strategy). Response plan at `docs/review-response-plan.md`.
- **Review response**: We fixed all P0 measurement bugs, built eval CLI, created `ROUTING_RATIONALE.md`, and shipped this integration. Next: run baseline, collect data, then decide keep-vs-migrate based on numbers.
- **Vertex adapter**: `src/costwise/proxy/vertex.py` — Guy's only Claude access path is via Google Vertex AI (Google contract, no direct Anthropic key). The proxy handles Anthropic↔Vertex translation.
- **FullSend fork**: `guyoron1/fullsend` with remotes `guyoron1` (fork) and `gklein` (upstream). Local clone at `~/Desktop/fullsend`.
