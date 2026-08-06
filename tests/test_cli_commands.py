"""Tests for CLI commands: doctor, gain."""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from costwise.cli.doctor_cmd import CheckResult, _check_config, doctor
from costwise.cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class TestDoctor:
    def test_runs_all_checks(self, runner: CliRunner) -> None:
        result = runner.invoke(doctor)
        assert result.exit_code == 0
        assert "Costwise Doctor" in result.output

    def test_json_output(self, runner: CliRunner) -> None:
        result = runner.invoke(doctor, ["--json-output"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)
        assert all("name" in item and "passed" in item for item in data)

    def test_check_config_works(self) -> None:
        result = _check_config()
        assert isinstance(result, CheckResult)
        assert result.name == "Config"

    def test_doctor_registered_in_cli(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["doctor", "--json-output"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)


class TestCLIRegistration:
    def test_gain_still_works(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["gain"])
        assert result.exit_code == 0
        assert "Costwise Gain" in result.output
