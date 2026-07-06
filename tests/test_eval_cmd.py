"""Tests for the costwise eval CLI command."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from costwise.cli.eval_cmd import (
    EvalResult,
    EvalRow,
    _parse_window,
    _run_eval,
    _signals_from_row,
    grade_result,
)
from costwise.core.models import SignalBundle
from costwise.core.pricing import PricingRegistry


class TestParseWindow:
    def test_days(self) -> None:
        assert _parse_window("7d") == 168

    def test_hours(self) -> None:
        assert _parse_window("24h") == 24

    def test_bare_number(self) -> None:
        assert _parse_window("48") == 48

    def test_whitespace(self) -> None:
        assert _parse_window("  3d  ") == 72


class TestSignalsFromRow:
    def test_reconstructs_basic_signals(self) -> None:
        row = {
            "token_count": 1500,
            "has_tools": 1,
            "tool_count": 3,
            "has_code": 1,
            "code_block_count": 2,
            "conversation_depth": 5,
            "has_error_context": 0,
            "has_retry_context": 0,
            "image_count": 0,
            "intent": "fix",
            "error_severity": 0.5,
            "multi_file_scope": 1,
            "referenced_file_count": 3,
            "graph_complexity": 0.4,
            "ponytail_mode": "full",
        }
        signals = _signals_from_row(row)
        assert signals.token_count == 1500
        assert signals.has_tools is True
        assert signals.intent == "fix"
        assert signals.multi_file_scope is True
        assert signals.ponytail_mode == "full"

    def test_handles_none_values(self) -> None:
        row: dict = {}
        signals = _signals_from_row(row)
        assert signals.token_count == 0
        assert signals.has_tools is False
        assert signals.intent == "unknown"


class TestRunEval:
    def _make_rows(self, count: int = 10, retried_indices: set[int] | None = None) -> list[EvalRow]:
        retried = retried_indices or set()
        rows = []
        for i in range(count):
            rows.append(EvalRow(
                request_id=i,
                actual_tier="COMPLEX",
                actual_model="claude-opus-4-7",
                routed_model="claude-opus-4-7",
                request_model="claude-opus-4-7",
                prompt_tokens=1000,
                completion_tokens=500,
                cost_usd=0.0175,
                saved_usd=0.0,
                was_retried=i in retried,
                signals=SignalBundle(
                    token_count=1000,
                    has_tools=i % 2 == 0,
                    has_code=i % 3 == 0,
                    intent="fix" if i % 2 == 0 else "chat",
                ),
            ))
        return rows

    def test_aggressive_saves_more(self) -> None:
        rows = self._make_rows(20)
        registry = PricingRegistry()
        conservative = _run_eval(rows, "conservative", 0.15, 0.45, registry)
        aggressive = _run_eval(rows, "aggressive", 0.30, 0.70, registry)
        assert aggressive.savings_pct >= conservative.savings_pct

    def test_all_complex_no_savings(self) -> None:
        rows = self._make_rows(5)
        registry = PricingRegistry()
        result = _run_eval(rows, "no-routing", 0.0, 0.0, registry)
        assert result.tier_counts["COMPLEX"] == 5

    def test_retry_rate_calculated(self) -> None:
        rows = self._make_rows(10, retried_indices={0, 1})
        registry = PricingRegistry()
        result = _run_eval(rows, "test", 0.20, 0.55, registry)
        assert result.retry_rate == pytest.approx(0.2)


class TestGradeResult:
    def _make_result(self, savings_pct: float, fdr: float) -> EvalResult:
        return EvalResult(
            name="test",
            simple_threshold=0.20,
            complex_threshold=0.55,
            total_requests=100,
            tier_counts={"SIMPLE": 30, "MEDIUM": 40, "COMPLEX": 30},
            total_cost_usd=10.0,
            baseline_cost_usd=20.0,
            savings_pct=savings_pct,
            retry_rate=0.05,
            false_downgrade_count=3,
            false_downgrade_rate=fdr,
        )

    def test_grade_a(self) -> None:
        assert grade_result(self._make_result(45.0, 0.02)) == "A"

    def test_grade_b(self) -> None:
        assert grade_result(self._make_result(30.0, 0.04)) == "B"

    def test_grade_c(self) -> None:
        assert grade_result(self._make_result(15.0, 0.08)) == "C"

    def test_grade_d(self) -> None:
        assert grade_result(self._make_result(5.0, 0.15)) == "D"


class TestEvalCLI:
    def test_no_data_message(self, tmp_path: Path) -> None:
        from costwise.cli.eval_cmd import eval_cmd
        runner = CliRunner()
        result = runner.invoke(eval_cmd, ["--window", "1h"], catch_exceptions=False)
        assert result.exit_code == 0

    def test_help(self) -> None:
        from costwise.cli.eval_cmd import eval_cmd
        runner = CliRunner()
        result = runner.invoke(eval_cmd, ["--help"])
        assert "Replay historical routing decisions" in result.output
