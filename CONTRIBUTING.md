# Contributing to Costwise

Thanks for your interest in contributing! This guide covers setup, testing, and PR guidelines.

## Development Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/costwise.git
cd costwise

# Create a virtual environment (Python 3.10+)
python -m venv .venv
source .venv/bin/activate

# Install with all extras in editable mode
pip install -e ".[dev]"
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run a specific test file
pytest tests/test_budget.py -v

# Run with coverage
pytest tests/ --cov=costwise --cov-report=term-missing
```

## Linting

```bash
# Check for issues
ruff check src/ tests/

# Auto-fix what's possible
ruff check src/ tests/ --fix

# Format
ruff format src/ tests/
```

Ruff config is in `pyproject.toml`: Python 3.10 target, 100-char line length, E/F/I/UP rules.

## Code Style

- **No comments** unless explaining a non-obvious *why* (hidden constraint, workaround, surprising behavior)
- Never explain *what* the code does — use clear names instead
- No references to tickets, issues, or callers in comments
- 100-character line length
- Type annotations on all public functions
- Pydantic models for data structures, dataclasses for internal config

## Architecture

Costwise 2.0 is a **Claude Code plugin** — no proxy server, no infrastructure. Everything runs through hooks.

### Python Package (`src/costwise/`)

| Package | Responsibility |
|---------|---------------|
| `core/` | Classifier, signals, models, pricing, budget enforcer |
| `feedback/` | Retry detector, fingerprint comparison, metrics aggregator, threshold auto-tuner, weight learner |
| `tracking/` | SQLite store for routing decisions, signal snapshots, and cost data |
| `integrations/` | RTK + Ponytail readers |
| `config/` | TOML loader + Pydantic schema |
| `cli/` | Click CLI: `gain`, `doctor`, `eval` commands |

### Plugin (`plugins/costwise/`)

| Hook | Event | What it does |
|------|-------|-------------|
| `session_start.py` | `SessionStart` | Emits routing rules, initializes session |
| `user_prompt.py` | `UserPromptSubmit` | Classifies prompt → routes to model → tracks decision |
| `pre_tool_use.py` | `PreToolUse` (Agent/Task) | Routes sub-agent spawns to appropriate model |

## PR Process

1. Fork the repo and create a feature branch
2. Make your changes
3. Run `ruff check src/ tests/` and fix any issues
4. Run `pytest tests/ -v` and ensure all tests pass
5. Write tests for new functionality
6. Open a PR with a clear description of what changed and why

## Questions?

Open an issue for questions, bug reports, or feature requests.
