#!/usr/bin/env python3
"""SessionStart hook: emit routing rules as additionalContext."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "src"))

from hookio import fail_open, log  # noqa: E402


ROUTING_TABLE = """\
COSTWISE MODEL ROUTING ACTIVE

| Task Type | Model | Effort |
|-----------|-------|--------|
| Simple (chat, explain, list) | haiku | low |
| Medium (fix, test, generate) | sonnet | medium |
| Complex (refactor, debug multi-file, architecture) | opus | high |

Costwise auto-switches the model based on prompt complexity.
Bypass: prefix prompt with ~ to skip routing."""


@fail_open
def main():
    log("session_start")
    sys.stdout.write(ROUTING_TABLE)


if __name__ == "__main__":
    main()
