# Ponytail × FullSend × Costwise Integration Plan

**Date**: 2026-07-06
**Status**: Research complete, implementation pending
**Prerequisite**: Costwise proxy integration (all 6 agents) — done

---

## What This Is

Adding [Ponytail](https://github.com/DietrichGebert/ponytail) (output token compression) to the FullSend agent pipeline, and connecting it with costwise's existing Ponytail-aware routing and tracking.

**Why**: Ponytail reduces output tokens by 20-54% by making the agent write minimal code. Combined with costwise's per-request tracking, we can measure the real savings per agent and decide whether output compression alone is sufficient or routing is also needed.

---

## How Ponytail Works

Ponytail is a Claude Code plugin that injects a "lazy senior developer" ruleset into every LLM turn. Before writing code, the agent climbs a decision ladder:

1. Does this need to exist? (YAGNI)
2. Already in this codebase? Reuse it.
3. Stdlib does it? Use it.
4. Native platform feature? Use it.
5. Installed dependency? Use it.
6. One line? One line.
7. Only then: minimum code that works.

**Modes**: `lite` (~20% output savings), `full` (~40%), `ultra` (~54%), `off` (0%)

**Key files in the Ponytail repo** (`~/Desktop/ponytail/ponytail/`):
- `.claude-plugin/plugin.json` — Claude Code plugin definition, points to hooks
- `.claude-plugin/marketplace.json` — Marketplace metadata (required for plugin registration)
- `hooks/claude-codex-hooks.json` — Registers SessionStart, SubagentStart, UserPromptSubmit hooks
- `hooks/ponytail-activate.js` — SessionStart hook: writes `.ponytail-active` flag, emits ruleset
- `hooks/ponytail-config.js` — Mode resolution: env var → config file → default (`full`)
- `hooks/ponytail-runtime.js` — Flag file management (`~/.claude/.ponytail-active`)
- `hooks/ponytail-instructions.js` — Builds mode-filtered ruleset from SKILL.md
- `skills/ponytail/SKILL.md` — The actual ruleset (the ladder, rules, intensity levels)
- `AGENTS.md` — Standalone ruleset for non-plugin environments

---

## PR #815 — FullSend Plugin Bootstrap System

**PR**: https://github.com/fullsend-ai/fullsend/pull/815
**Merged**: 2026-05-14
**Purpose**: Added gopls-lsp plugin support, but built a **generic** plugin system

### What it built (reusable for Ponytail)

1. **Harness YAML** — `Plugins []string` field. Any harness can declare plugins:
   ```yaml
   plugins:
     - plugins/gopls-lsp
     - plugins/ponytail    # ← we'd add this
   ```

2. **`bootstrapPlugins()`** in `internal/runtime/claude.go` (line 309) — Creates full marketplace emulation inside sandbox:
   - `marketplace.json` (with required schema, owner, plugins array)
   - `known_marketplaces.json` (marketplace registry)
   - `installed_plugins.json` (installed plugin state)
   - `settings.json` with `enabledPlugins` map
   - Cache and source directories with README stubs
   - Uploads plugin directory via `sandbox.Upload()`
   - Passes `--plugin-dir` flags to Claude Code

3. **Plugin name validation** — `validPluginName` regex (`^[a-zA-Z0-9_-]+$`)

4. **The key insight**: This mechanism handles **any** Claude Code plugin, not just LSP. It creates the exact file structure that Claude Code expects for marketplace plugins, enabling hooks, skills, and commands to work inside the sandboxed environment.

### What this means for Ponytail

We can install Ponytail as a **proper plugin** (not just AGENTS.md instruction-only mode), which gives us:
- ✅ SessionStart hooks (writes `.ponytail-active` flag, emits ruleset)
- ✅ SubagentStart hooks (ponytail rules propagate to subagents)
- ✅ Mode tracking via UserPromptSubmit hooks
- ✅ Slash commands (`/ponytail lite|full|ultra`)
- ✅ All skills (ponytail-review, ponytail-audit, ponytail-gain, etc.)

vs. AGENTS.md instruction-only mode:
- ✅ Core ruleset (the ladder)
- ❌ No hooks (no `.ponytail-active` flag written)
- ❌ No slash commands
- ❌ No mode switching during session
- ❌ No subagent propagation

---

## Two-Sided Integration

### Inside the Sandbox (where Claude Code + Ponytail run)

**What needs to happen:**

1. **Add plugin directory** to FullSend scaffold:
   ```
   internal/scaffold/fullsend-repo/plugins/ponytail/
   ├── .claude-plugin/
   │   ├── plugin.json       ← from ponytail repo
   │   └── marketplace.json  ← from ponytail repo
   ├── hooks/
   │   ├── claude-codex-hooks.json
   │   ├── ponytail-activate.js
   │   ├── ponytail-config.js
   │   ├── ponytail-runtime.js
   │   ├── ponytail-instructions.js
   │   ├── ponytail-subagent.js
   │   └── ponytail-mode-tracker.js
   ├── skills/
   │   └── ponytail/
   │       └── SKILL.md
   └── commands/             ← optional, for /ponytail slash command
   ```

2. **Add to harness YAMLs** for each agent:
   ```yaml
   plugins:
     - plugins/ponytail
   ```

3. **Set mode via env var** in `z-costwise-proxy.env` or a new `ponytail.env`:
   ```
   PONYTAIL_DEFAULT_MODE=full
   ```

4. **Node.js requirement**: Already available in sandbox (Claude Code requires it).

### Outside the Sandbox (where costwise proxy runs)

**The gap**: Ponytail's hooks write `.ponytail-active` inside the sandbox's `~/.claude/` directory. The costwise proxy runs on the GHA runner — it can't see that file. We need to tell the proxy what Ponytail mode is active.

**Fix needed in costwise `PonytailReader`** (`src/costwise/integrations/ponytail.py`):

Current resolution order:
1. `~/.claude/.ponytail-active` (runtime flag) — ❌ won't exist on runner
2. `~/.config/ponytail/config.json` (config file) — ❌ won't exist on runner
3. No fallback → mode = None → costwise thinks ponytail is off

**Proposed fix** — add `PONYTAIL_DEFAULT_MODE` env var as first check:
```python
def _read_mode(self) -> str | None:
    # 1. Environment variable (matches Ponytail's own resolution order)
    env_mode = os.environ.get("PONYTAIL_DEFAULT_MODE", "").strip().lower()
    if env_mode in _VALID_MODES:
        return env_mode
    # 2. Runtime flag file
    # 3. Config file
    return (
        _read_runtime_mode(self._flag_path)
        or _read_config_mode(self._config_path)
    )
```

Additionally, add `ponytail_mode` to `costwise.toml` config as an override:
```toml
[costwise.feedback]
enabled = true
ponytail_mode = "full"  # explicit override, used when env/files unavailable
```

---

## Workflow Changes

### Per-agent workflow step (in "Start Costwise proxy")

Add `PONYTAIL_DEFAULT_MODE` to the env vars exported to `$GITHUB_ENV`:

```yaml
- name: Start Costwise proxy
  env:
    # ... existing vars ...
    PONYTAIL_MODE: ${{ inputs.ponytail_mode || 'full' }}
  run: |
    # ... existing costwise.toml generation ...
    echo "PONYTAIL_DEFAULT_MODE=${PONYTAIL_MODE}" >> "${GITHUB_ENV}"
```

### New workflow input

```yaml
inputs:
  ponytail_mode:
    description: "Ponytail intensity level (off/lite/full/ultra)"
    required: false
    type: string
    default: "full"
```

---

## Test Matrix

| Phase | Ponytail | Costwise Routing | What we measure |
|-------|----------|-----------------|-----------------|
| 0 (Baseline) | off | off (passthrough) | Raw Opus cost per agent |
| 1 (Ponytail only) | full | off (passthrough) | Output token savings per agent |
| 2 (Ponytail + Routing) | full | on | Combined savings |
| 3 (Ultra Ponytail) | ultra | off | Max output compression |

---

## Costwise's Existing Ponytail Integration

Already built in costwise (no changes needed for tracking/routing):

| Component | File | What it does |
|-----------|------|-------------|
| `PonytailReader` | `src/costwise/integrations/ponytail.py` | Reads mode from flag/config files |
| Classifier bias | `src/costwise/core/classifier.py:49-51` | Adjusts complexity: ultra=-0.15, full=-0.08, lite=-0.03 |
| Proxy detection | `src/costwise/proxy/server.py:301` | Calls `PonytailReader.get_mode()` per request |
| Tracking | `src/costwise/tracking/store.py` | Records `ponytail_mode` in `routing_decisions` table |

**Only fix needed**: `PonytailReader._read_mode()` — add env var check (see above).

---

## Implementation Steps

### Step 1: Fix PonytailReader (costwise side)
- Add `PONYTAIL_DEFAULT_MODE` env var support to `_read_mode()`
- Add `ponytail_mode` config option to schema
- Update tests

### Step 2: Create Ponytail plugin in FullSend scaffold
- Copy required files from `~/Desktop/ponytail/ponytail/` to `internal/scaffold/fullsend-repo/plugins/ponytail/`
- Only include Claude Code-relevant files (hooks, skills, .claude-plugin — not cursor/windsurf/etc.)

### Step 3: Add plugin to harness YAMLs
- Add `plugins: [plugins/ponytail]` to all 6 agent harness configs
- Or add to existing `plugins:` list (code.yaml already has `plugins: [plugins/gopls-lsp]`)

### Step 4: Add env var + workflow input
- Add `ponytail_mode` input to all 6 reusable workflows
- Export `PONYTAIL_DEFAULT_MODE` to `$GITHUB_ENV` in proxy start step

### Step 5: Test
- Run baseline (ponytail=off) on a test issue
- Run with ponytail=full on the same issue
- Compare output tokens, code quality, total cost

---

## Key Files Reference

| File | Location | Purpose |
|------|----------|---------|
| Ponytail repo | `~/Desktop/ponytail/ponytail/` | Source for plugin files |
| PonytailReader | `src/costwise/integrations/ponytail.py` | Costwise mode detection (needs fix) |
| Classifier | `src/costwise/core/classifier.py` | Ponytail bias constants |
| Plugin bootstrap | `fullsend: internal/runtime/claude.go:309` | `bootstrapPlugins()` — marketplace emulation |
| gopls reference | `fullsend: internal/scaffold/fullsend-repo/plugins/gopls-lsp/` | Reference plugin structure |
| PR #815 | `fullsend-ai/fullsend/pull/815` | Plugin system implementation |

---

## Open Questions

1. **Which agents get Ponytail?** All 6, or only code-generating agents (code, fix)?
   - Triage/review/retro/prioritize mostly produce text, not code. Ponytail's ladder is code-focused. But "write less" could still reduce output tokens for text-heavy agents.
   - Recommendation: Start with all 6 at `full` mode, measure per-agent impact, then disable for agents where it hurts quality.

2. **Ponytail version pinning?** The repo is at v4.8.4. Do we vendor a specific version or track latest?
   - Recommendation: Vendor a specific version (copy files, not git submodule). Update manually when needed. Same approach as the costwise wheel.

3. **Node.js in sandbox**: Ponytail hooks require `node` on PATH. Need to verify this is available in all FullSend sandbox images (code, triage, review, fix, retro, prioritize).
