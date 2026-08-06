"""Health checks for Costwise integration points."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path

import click


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    install_hint: list[str] = field(default_factory=list)


def _check_config() -> CheckResult:
    try:
        from costwise.config.loader import find_config_file, load_config

        path = find_config_file()
        load_config(path)
        detail = str(path) if path else "defaults (no config file)"
        return CheckResult("Config", True, detail)
    except Exception as e:
        return CheckResult("Config", False, str(e))


def _check_db() -> CheckResult:
    try:
        from costwise.config.loader import load_config

        config = load_config()
        db_path = config.tracking.db_path
        if db_path.exists():
            import sqlite3

            conn = sqlite3.connect(str(db_path), timeout=2)
            row = conn.execute("SELECT COUNT(*) FROM routing_decisions").fetchone()
            conn.close()
            return CheckResult("Tracking DB", True, f"{row[0]} records at {db_path}")
        return CheckResult("Tracking DB", False, f"not found at {db_path}")
    except Exception as e:
        return CheckResult("Tracking DB", False, str(e))


def _check_plugin() -> CheckResult:
    # Check hook-based architecture: .claude-plugin/plugin.json relative to package
    plugin_dir = Path(__file__).resolve().parents[3] / "plugins" / "costwise"
    plugin_json = plugin_dir / ".claude-plugin" / "plugin.json"
    if plugin_json.exists():
        try:
            meta = json.loads(plugin_json.read_text())
            ver = meta.get("version", "?")
            return CheckResult("Plugin", True, f"costwise plugin v{ver} (hook-based)")
        except Exception:
            return CheckResult("Plugin", True, "costwise plugin found (hook-based)")

    # Legacy check: installed_plugins.json
    plugin_dir = Path.home() / ".claude" / "plugins"
    if plugin_dir.exists():
        try:
            installed = json.loads((plugin_dir / "installed_plugins.json").read_text())
            for p in installed:
                if isinstance(p, dict) and "costwise" in p.get("name", "").lower():
                    return CheckResult("Plugin", True, "costwise plugin installed (legacy)")
        except Exception:
            pass

    return CheckResult("Plugin", False, "costwise plugin not found", [
        "Ensure plugins/costwise/.claude-plugin/plugin.json exists",
    ])


def _check_rtk() -> CheckResult:
    try:
        if shutil.which("rtk") is None:
            return CheckResult("RTK", False, "binary not found on PATH")
        from costwise.integrations.rtk import RtkReader

        reader = RtkReader()
        if reader.available:
            summary = reader.get_summary()
            reader.close()
            return CheckResult("RTK", True, f"{summary.total_commands} commands tracked")
        return CheckResult("RTK", False, "tracking.db not found")
    except Exception:
        return CheckResult("RTK", False, "not installed")


def _check_ponytail() -> CheckResult:
    try:
        from costwise.integrations.ponytail import PonytailReader

        reader = PonytailReader()
        mode = reader.get_mode()
        if mode:
            return CheckResult("Ponytail", True, f"mode: {mode}")
        return CheckResult("Ponytail", False, "not detected")
    except Exception:
        return CheckResult("Ponytail", False, "not detected")


_ALL_CHECKS = [
    _check_config,
    _check_db,
    _check_plugin,
    _check_rtk,
    _check_ponytail,
]


def _format_results(results: list[CheckResult]) -> str:
    lines = []
    for r in results:
        icon = "+" if r.passed else "x"
        detail = f" ({r.detail})" if r.detail else ""
        lines.append(f"  {icon} {r.name}{detail}")

    passed = sum(1 for r in results if r.passed)
    total = len(results)
    lines.append(f"  {passed}/{total} checks passed")

    width = max(len(line) for line in lines) + 2
    top = f"+-- Costwise Doctor {'-' * (width - 18)}+"
    bot = f"+{'-' * (width + 1)}+"
    body = "\n".join(f"|{line.ljust(width)}|" for line in lines)
    return f"{top}\n{body}\n{bot}"


@click.command("doctor")
@click.option("--json-output", "as_json", is_flag=True, help="Output as JSON")
def doctor(as_json: bool) -> None:
    """Health checks for Costwise integration points."""
    results = [check() for check in _ALL_CHECKS]

    if as_json:
        click.echo(json.dumps([asdict(r) for r in results], indent=2))
        return

    click.echo(_format_results(results))
