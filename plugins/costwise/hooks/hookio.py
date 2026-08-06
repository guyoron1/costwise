"""Hook I/O: stdin parsing, settings.json writer, fail-open decorator, logging."""

import json
import os
import sys
import tempfile
import time
from functools import wraps
from pathlib import Path

_CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
_LOG_PATH = _CLAUDE_DIR / "hooks" / "costwise.log"


def read_event() -> dict:
    """Read hook event JSON from stdin. Returns empty dict on failure."""
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def current_model() -> str | None:
    """Read the current model from settings.json."""
    settings_path = _CLAUDE_DIR / "settings.json"
    try:
        data = json.loads(settings_path.read_text())
        return data.get("model")
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def write_settings(model: str, effort: str | None = None) -> None:
    """Atomically write model (and optionally effort) to settings.json."""
    settings_path = _CLAUDE_DIR / "settings.json"
    try:
        data = json.loads(settings_path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    data["model"] = model
    if effort is not None:
        data["effortLevel"] = effort
    else:
        data.pop("effortLevel", None)

    fd, tmp = tempfile.mkstemp(dir=str(_CLAUDE_DIR), suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(tmp, str(settings_path))
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def log(msg: str) -> None:
    """Append a log line. Best-effort, never raises."""
    try:
        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(_LOG_PATH, "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except OSError:
        pass


def fail_open(fn):
    """Decorator: any exception → exit 0 (never block the session)."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SystemExit:
            raise
        except Exception as e:
            log(f"ERROR {fn.__name__}: {e}")
            sys.exit(0)
    return wrapper


def src_root() -> str:
    """Return path to src/ so hooks can import from costwise.*"""
    return str(Path(__file__).resolve().parent.parent.parent / "src")
