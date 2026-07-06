# Costwise × FullSend Integration Plan

## Context

Hofni (colleague) asked for a baseline cost measurement: run a representative issue through FullSend, measure what each step costs with Opus-only, then measure with Costwise routing enabled, and verify quality isn't degraded. Guy only runs FullSend via GitHub Actions (OpenShell sandboxes), so the integration must happen in the GHA workflow.

**Core idea**: Run the Costwise proxy on the GHA runner as a sidecar. Override the sandbox's Claude Code env to call the proxy instead of Vertex AI directly. Costwise handles Vertex forwarding (it already has the adapter), classifies requests, optionally routes to cheaper models, and records everything in SQLite. After the agent finishes, collect results.

---

## Architecture

```
GHA Runner (ubuntu-latest)
├── GCP credentials (from setup-gcp action)
├── Costwise proxy (0.0.0.0:8788)
│   ├── Receives Anthropic-format requests from sandbox
│   ├── Classifies complexity, records signal snapshots
│   ├── Routes to appropriate tier model (if routing enabled)
│   └── Forwards to Vertex AI using runner's GCP creds
│
└── OpenShell Sandbox (Podman container)
    ├── z-costwise-proxy.env overrides gcp-vertex.env:
    │     CLAUDE_CODE_USE_VERTEX=0
    │     ANTHROPIC_BASE_URL=http://HOST_IP:8788/v1
    └── claude --agent code.md → API calls → proxy
```

**Key constraint**: `CLAUDE_CODE_USE_VERTEX=1` makes Claude Code call Vertex directly, ignoring `ANTHROPIC_BASE_URL`. We must set it to `0` and let Costwise handle the Vertex translation.

**Network**: The fetchserver pattern (`internal/cli/fetchserver.go`) proves sandbox → host HTTP works when the host binds to `0.0.0.0`. Network policies likely only apply to TLS (SNI-based), not plain HTTP to host IPs. Test first, add policy entry only if needed.

---

## How FullSend Currently Works

1. `reusable-code.yml` workflow runs on `ubuntu-latest` GHA runner
2. Sets up GCP credentials via Workload Identity Federation (`setup-gcp` action)
3. Copies scaffold files from `internal/scaffold/fullsend-repo/` → workspace
4. Runs composite action (`action.yml`) which installs fullsend CLI, OpenShell, Podman
5. `fullsend run code` creates sandbox, runs `claude --agent code.md` inside it
6. Inside sandbox, `.env.d/*.env` files sourced alphabetically before Claude runs:
   - `code-agent.env` — GH_TOKEN, git identity, retry config
   - `gcp-vertex.env` — sets `CLAUDE_CODE_USE_VERTEX=1`, GCP project/region, credentials path

**Env file ordering matters**: files in `.env.d/` are sourced alphabetically (`for f in .env.d/*.env; do . "$f"; done`). Our override file must sort AFTER `gcp-vertex.env` — hence the `z-` prefix.

**Env expansion**: `host_files` with `expand: true` undergo `os.ExpandEnv` on the runner before upload to sandbox. So `${COSTWISE_PROXY_URL}` in the env file gets replaced with the actual value from the runner's `$GITHUB_ENV`.

---

## Tasks

### Task 1: Build and vendor Costwise wheel

**In `/Users/goron/Desktop/the_next_big_thing`:**
```bash
python -m build
```

Copy `dist/costwise-0.1.0-py3-none-any.whl` to FullSend fork at `vendor/`.

The wheel already exists at `dist/costwise-0.1.0-py3-none-any.whl`. Costwise is not on PyPI, so vendoring the wheel is the simplest installation path for GHA.

### Task 2: Create sandbox env override

**NEW: `internal/scaffold/fullsend-repo/env/z-costwise-proxy.env`**

```bash
# z- prefix ensures alphabetical sort AFTER gcp-vertex.env
# ${COSTWISE_PROXY_URL} expanded from runner env (expand: true in harness)
export CLAUDE_CODE_USE_VERTEX=0
export ANTHROPIC_BASE_URL=${COSTWISE_PROXY_URL}
export ANTHROPIC_API_KEY=sk-ant-api03-costwise-proxy-passthrough
```

- `CLAUDE_CODE_USE_VERTEX=0` overrides the `=1` set by `gcp-vertex.env` (sourced earlier alphabetically)
- `ANTHROPIC_BASE_URL` points Claude Code at the Costwise proxy on the runner host
- `ANTHROPIC_API_KEY` is a dummy — Costwise proxy doesn't validate it; it authenticates to Vertex using GCP credentials on the runner side

### Task 3: Add env file to harness

**MODIFY: `internal/scaffold/fullsend-repo/harness/code.yaml`**

Add to `host_files` list:
```yaml
  - src: env/z-costwise-proxy.env
    dest: /sandbox/workspace/.env.d/z-costwise-proxy.env
    expand: true
```

### Task 4: Add Costwise lifecycle steps to workflow

**MODIFY: `.github/workflows/reusable-code.yml`**

#### 4a. Add workflow input

```yaml
      costwise_routing:
        description: "Enable Costwise routing (true) or passthrough tracking only (false)"
        required: false
        type: string
        default: "false"
```

#### 4b. Add steps after "Setup GCP and prepare credentials" (before "Resolve bot identity")

**Step: Install Costwise proxy**
```yaml
      - name: Install Costwise proxy
        run: |
          set -euo pipefail
          pip install --quiet vendor/costwise-*.whl[proxy,vertex]
          costwise --version
```

**Step: Start Costwise proxy**
```yaml
      - name: Start Costwise proxy
        env:
          ANTHROPIC_VERTEX_PROJECT_ID: ${{ secrets.FULLSEND_GCP_PROJECT_ID }}
          CLOUD_ML_REGION: ${{ inputs.gcp_region }}
          COSTWISE_ROUTING: ${{ inputs.costwise_routing }}
        run: |
          set -euo pipefail

          if [[ "${COSTWISE_ROUTING}" == "true" ]]; then
            ROUTING_ENABLED="true"
          else
            ROUTING_ENABLED="false"
          fi

          COSTWISE_DB="${RUNNER_TEMP}/costwise/costwise.db"
          mkdir -p "$(dirname "${COSTWISE_DB}")"

          cat > costwise.toml << TOML
          [costwise.proxy]
          host = "0.0.0.0"
          port = 8788

          [costwise.proxy.vertex]
          enabled = true
          project_id = "${ANTHROPIC_VERTEX_PROJECT_ID}"
          region = "${CLOUD_ML_REGION}"

          [costwise.routing]
          enabled = ${ROUTING_ENABLED}
          enabled_providers = ["anthropic"]
          simple_threshold = 0.35
          complex_threshold = 0.85

          [costwise.tracking]
          db_path = "${COSTWISE_DB}"

          [costwise.graph]
          enabled = false

          [costwise.feedback]
          enabled = true

          [costwise.integrations]
          headroom_enabled = false
          rtk_enabled = false
          ponytail_enabled = false
          TOML

          costwise proxy --host 0.0.0.0 --port 8788 > "${RUNNER_TEMP}/costwise-proxy.log" 2>&1 &
          COSTWISE_PID=$!
          echo "COSTWISE_PID=${COSTWISE_PID}" >> "${GITHUB_ENV}"
          echo "COSTWISE_DB=${COSTWISE_DB}" >> "${GITHUB_ENV}"

          for i in $(seq 1 30); do
            if curl -sf http://127.0.0.1:8788/ready >/dev/null 2>&1; then
              echo "Costwise proxy ready (PID ${COSTWISE_PID})"
              break
            fi
            if ! kill -0 "${COSTWISE_PID}" 2>/dev/null; then
              echo "::error::Costwise proxy died during startup"
              cat "${RUNNER_TEMP}/costwise-proxy.log"
              exit 1
            fi
            sleep 1
          done

          if ! curl -sf http://127.0.0.1:8788/ready >/dev/null 2>&1; then
            echo "::error::Costwise proxy failed to become ready in 30s"
            cat "${RUNNER_TEMP}/costwise-proxy.log"
            exit 1
          fi

          HOST_IP=$(hostname -I | awk '{print $1}')
          COSTWISE_PROXY_URL="http://${HOST_IP}:8788/v1"
          echo "COSTWISE_PROXY_URL=${COSTWISE_PROXY_URL}" >> "${GITHUB_ENV}"
          echo "::notice::Costwise proxy URL for sandbox: ${COSTWISE_PROXY_URL}"
```

#### 4c. Add step after agent finishes (if: always())

**Step: Collect Costwise results**
```yaml
      - name: Stop Costwise proxy and collect results
        if: always()
        run: |
          set -euo pipefail

          if [[ -n "${COSTWISE_PID:-}" ]]; then
            kill "${COSTWISE_PID}" 2>/dev/null || true
            wait "${COSTWISE_PID}" 2>/dev/null || true
          fi

          mkdir -p "${GITHUB_WORKSPACE}/output/costwise"

          cp "${RUNNER_TEMP}/costwise-proxy.log" \
             "${GITHUB_WORKSPACE}/output/costwise/" 2>/dev/null || true

          if [[ -f "${COSTWISE_DB:-}" ]]; then
            cp "${COSTWISE_DB}" "${GITHUB_WORKSPACE}/output/costwise/"
          else
            echo "::warning::Costwise DB not found"
            exit 0
          fi

          echo "=== Costwise Eval ==="
          costwise eval --json-output > "${GITHUB_WORKSPACE}/output/costwise/eval.json" 2>&1 || true
          costwise eval || true

          echo "=== Costwise Gain ==="
          costwise gain > "${GITHUB_WORKSPACE}/output/costwise/gain.txt" 2>&1 || true

          cat > "${GITHUB_WORKSPACE}/output/costwise/metadata.json" << EOF
          {
            "routing_enabled": "${COSTWISE_ROUTING:-false}",
            "run_id": "${GITHUB_RUN_ID}",
            "run_url": "${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}"
          }
          EOF
```

Results go to `output/costwise/` which is automatically included in the existing fullsend artifact upload (`action.yml` line 432-438 uploads `${{ github.workspace }}/output`).

### Task 5: Add network policy (ONLY if needed)

**MAYBE MODIFY: `internal/scaffold/fullsend-repo/policies/code.yaml`**

Only if testing shows sandbox can't reach `http://HOST_IP:8788`. The fetchserver pattern suggests host-local HTTP traffic bypasses TLS-based network policies.

If needed, add:
```yaml
  costwise_proxy:
    name: costwise-proxy
    endpoints:
      - host: "*"
        port: 8788
        protocol: rest
        enforcement: enforce
        access: read-write
    binaries:
      - path: "**/claude"
      - path: "**/node"
```

---

## Key Files Reference

| File | Repo | Purpose |
|------|------|---------|
| `internal/scaffold/fullsend-repo/env/gcp-vertex.env` | fullsend | Current Vertex config (sets USE_VERTEX=1) |
| `internal/scaffold/fullsend-repo/env/z-costwise-proxy.env` | fullsend | NEW: override Vertex, point at proxy |
| `internal/scaffold/fullsend-repo/harness/code.yaml` | fullsend | Harness config — add host_files entry |
| `internal/scaffold/fullsend-repo/policies/code.yaml` | fullsend | Network policy — maybe add proxy entry |
| `.github/workflows/reusable-code.yml` | fullsend | Workflow — add proxy lifecycle steps |
| `src/costwise/proxy/server.py` | costwise | Proxy server (has /ready endpoint) |
| `src/costwise/proxy/vertex.py` | costwise | Vertex AI adapter (handles translation) |
| `src/costwise/proxy/health.py` | costwise | Health endpoints (/ready, /health) |
| `internal/cli/fetchserver.go` | fullsend | Reference: host→sandbox networking pattern |
| `internal/cli/run.go:1143` | fullsend | bootstrapEnv: how .env.d/ files get sourced |

---

## Usage

**Baseline run (all Opus, just measure costs):**
- Set `costwise_routing=false` (default)
- Trigger `/fs-code` on a representative issue
- Download artifact → `costwise/gain.txt` shows total Opus cost
- This is Hofni's "baseline" number

**Routed run (Costwise actively downgrades):**
- Set `costwise_routing=true`
- Trigger `/fs-code` on similar issue
- Download artifact → `costwise/eval.json` shows savings %, FDR
- `costwise/gain.txt` shows total cost with routing
- Retries automatically trigger retry_events → FDR measures quality impact

Compare the two for Hofni's baseline vs. routed analysis.

---

## Risks and Mitigations

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Sandbox can't reach host proxy (network policy) | Medium | Test first; add policy entry (Task 5) if blocked |
| Host IP discovery wrong for Podman networking | Medium | Try `hostname -I`; fallback: `10.0.2.2` (slirp4netns default) |
| `ANTHROPIC_API_KEY` format rejected by Claude Code | Low | SDK accepts any non-empty string for the key |
| Proxy crash during 35-min agent run | Low | uvicorn is production-grade; logs captured in artifacts |
| Costwise wheel deps conflict with runner Python | Low | Use `--quiet` and isolated install |

---

## Verification Checklist

1. Push changes to fork (`guyoron1/fullsend`)
2. Trigger `/fs-code` on a trivial test issue in a repo using the fork
3. Check GHA logs:
   - [ ] `costwise --version` prints version
   - [ ] Proxy startup shows "ready"
   - [ ] `COSTWISE_PROXY_URL` is set in env
   - [ ] Agent completes without connection errors
4. Download artifacts:
   - [ ] `costwise/costwise.db` exists and has data
   - [ ] `costwise/eval.json` has results
   - [ ] `costwise/gain.txt` shows cost summary
5. If network fails → add policy entry (Task 5), re-run
6. Run baseline (routing=false) and routed (routing=true) on similar issues, compare numbers
