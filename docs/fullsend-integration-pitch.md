# Costwise x Fullsend: Slack Pitch

---

**Costwise integration into Fullsend — cutting agent inference costs 50-90%**

Right now every Fullsend agent run uses Opus for everything — every file read, every triage, every chat reply. Costwise can fix that.

**What is Costwise?** A Claude Code hook that classifies each prompt's complexity and routes to the cheapest model that can handle it (Haiku for simple stuff, Sonnet for medium, Opus for complex). It learns from mistakes — if a downgraded prompt gets retried, it bumps the model back up and auto-adjusts its thresholds.

**How does it fit Fullsend?** Fullsend already runs Claude Code in sandboxes and already generates `settings.json` with security hooks. Costwise is just more hooks in that same file. The sandbox already has Python. Vertex AI compatibility is a 3-line fix (short model names instead of full Anthropic IDs — Claude Code handles the translation).

**The plan — two phases:**

**Phase 1** (hours of work): Install Costwise in the sandbox image, add its hooks to the generated `settings.json`. Every prompt inside every agent run gets routed automatically. Full feedback loop, retry detection, budget enforcement. No Go code needed.

**Phase 2** (2-3 weeks): Port the routing logic to Go natively inside `internal/routing/`. Gives us persistent cross-run tracking, agent-level routing (pick the right model before the agent starts), and removes the Python dependency.

**Quick win right now** (minutes): Change harness defaults — triage agents get Haiku, review gets Sonnet, code keeps Opus. 30-40% savings on triage/review runs with zero code.

Full plan doc: `docs/fullsend-integration-plan.md`
