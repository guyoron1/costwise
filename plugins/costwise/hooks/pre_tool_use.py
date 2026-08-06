#!/usr/bin/env python3
"""PreToolUse hook: route sub-agent spawns to appropriate models."""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "src"))

from hookio import fail_open, log  # noqa: E402

from costwise.core.classifier import classify_prompt  # noqa: E402
from costwise.core.models import Tier  # noqa: E402

TIER_MODELS = {
    Tier.SIMPLE: "haiku",
    Tier.MEDIUM: "sonnet",
    Tier.COMPLEX: "opus",
}


@fail_open
def main():
    event = json.load(sys.stdin)

    tool_name = event.get("tool_name", "")
    if tool_name not in ("Agent", "Task", "TaskCreate"):
        sys.exit(0)

    tool_input = event.get("tool_input", {})

    # don't override if caller explicitly set a model
    if tool_input.get("model"):
        sys.exit(0)

    prompt = tool_input.get("prompt", "") or tool_input.get("description", "")
    if not prompt:
        sys.exit(0)

    result = classify_prompt(prompt)
    target = TIER_MODELS[result.tier]

    log(f"subagent tier={result.tier.value} model={target} score={result.score:.3f}")

    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "updatedInput": {**tool_input, "model": target},
        }
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()
