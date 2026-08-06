"""Pydantic v2 models for Costwise configuration."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field, model_validator


def _xdg_data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def _default_db_path() -> Path:
    return _xdg_data_home() / "costwise" / "costwise.db"


class RoutingConfig(BaseModel):
    enabled: bool = True
    simple_threshold: float = 0.20
    complex_threshold: float = 0.55
    min_confidence: float = 0.1
    default_output_ratio: float = 0.3
    models: dict[str, str] = Field(default_factory=lambda: {
        "simple": "claude-haiku-4-5",
        "medium": "claude-sonnet-4-6",
        "complex": "claude-opus-4-6",
    })
    mode: str = "auto"


class BudgetConfig(BaseModel):
    max_hourly_usd: float | None = None
    max_session_usd: float | None = None
    auto_downgrade: bool = True
    warning_threshold_pct: float = 80.0


class TrackingConfig(BaseModel):
    db_path: Path = Field(default_factory=_default_db_path)
    retention_days: int = 90


class FeedbackConfig(BaseModel):
    enabled: bool = True
    retry_window_minutes: int = 5
    similarity_threshold: float = 0.7
    auto_tune: bool = True
    nudge_step: float = 0.01
    simple_threshold_min: float = 0.05
    simple_threshold_max: float = 0.40
    complex_threshold_min: float = 0.35
    complex_threshold_max: float = 0.80
    min_threshold_gap: float = 0.15
    min_requests_for_tuning: int = 20
    max_nudges_per_hour: int = 5
    target_false_downgrade_rate: float = 0.03
    weight_max_drift: float = 0.30
    weight_adjustment_interval_s: float = 3600.0
    weight_correlation_window_hours: int = 24


class IntegrationsConfig(BaseModel):
    rtk_enabled: bool = True
    rtk_db_path: str = ""
    ponytail_enabled: bool = True
    ponytail_config_path: str = ""
    ponytail_mode: str = ""


class CostwiseConfig(BaseModel):
    routing: RoutingConfig = Field(default_factory=RoutingConfig)
    budget: BudgetConfig = Field(default_factory=BudgetConfig)
    tracking: TrackingConfig = Field(default_factory=TrackingConfig)
    feedback: FeedbackConfig = Field(default_factory=FeedbackConfig)
    integrations: IntegrationsConfig = Field(default_factory=IntegrationsConfig)

    @model_validator(mode="after")
    def _ensure_db_dir(self) -> CostwiseConfig:
        self.tracking.db_path.parent.mkdir(parents=True, exist_ok=True)
        return self
