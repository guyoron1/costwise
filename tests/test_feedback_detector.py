"""Tests for feedback retry detector."""

from __future__ import annotations

from pathlib import Path

import pytest

from costwise.feedback.detector import RetryDetector, RetryEvent
from costwise.feedback.fingerprint import fingerprint_text, normalize
from costwise.tracking.store import RoutingRecord, TrackingStore


@pytest.fixture
def store(tmp_path: Path) -> TrackingStore:
    s = TrackingStore(tmp_path / "test.db")
    s._get_conn()
    return s


def _record(
    session_id: str = "sess1",
    request_model: str = "claude-opus-4-7",
    routed_model: str | None = None,
    tier: str = "SIMPLE",
    content_hash: str | None = None,
    prompt_tokens: int = 500,
    status_code: int = 200,
    request_tier: str | None = None,
    normalized_content: str | None = None,
) -> RoutingRecord:
    return RoutingRecord(
        endpoint="/v1/messages",
        session_id=session_id,
        request_model=request_model,
        routed_model=routed_model,
        tier=tier,
        content_hash=content_hash,
        prompt_tokens=prompt_tokens,
        status_code=status_code,
        request_tier=request_tier,
        normalized_content=normalized_content,
    )


class TestRetryDetector:
    def test_no_history_returns_none(self, store: TrackingStore) -> None:
        detector = RetryDetector(store)
        result = detector.check("sess1", "fix the bug")
        assert result is None

    def test_identical_retry_detected(self, store: TrackingStore) -> None:
        text = "fix the authentication bug"
        h = fingerprint_text(text)
        store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5", tier="SIMPLE",
            request_tier="COMPLEX",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert isinstance(result, RetryEvent)
        assert result.similarity_score == 1.0
        assert result.was_downgraded is True

    def test_different_session_not_detected(self, store: TrackingStore) -> None:
        text = "fix the bug"
        h = fingerprint_text(text)
        store.record_request(_record(
            session_id="other_session", content_hash=h, routed_model="claude-haiku-4-5",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is None

    def test_non_downgraded_not_flagged_as_downgrade(self, store: TrackingStore) -> None:
        text = "fix the bug"
        h = fingerprint_text(text)
        store.record_request(_record(content_hash=h, routed_model=None))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    def test_dissimilar_content_not_detected(self, store: TrackingStore) -> None:
        original_text = "deploy the kubernetes cluster"
        retry_text = "fix the authentication error in login flow"
        h_orig = fingerprint_text(original_text)
        norm_orig = normalize(original_text)
        store.record_request(_record(
            content_hash=h_orig, routed_model="claude-haiku-4-5",
            normalized_content=norm_orig,
        ))
        detector = RetryDetector(store, similarity_threshold=0.7)
        result = detector.check("sess1", retry_text)
        assert result is None

    def test_rephrased_retry_detected(self, store: TrackingStore) -> None:
        original_text = "fix the authentication bug in login"
        retry_text = "please fix the authentication bug in the login"
        h_orig = fingerprint_text(original_text)
        norm_orig = normalize(original_text)
        store.record_request(_record(
            content_hash=h_orig, routed_model="claude-haiku-4-5",
            request_tier="COMPLEX", normalized_content=norm_orig,
        ))
        detector = RetryDetector(store, similarity_threshold=0.6)
        result = detector.check("sess1", retry_text)
        assert result is not None
        assert result.similarity_score > 0.6

    def test_returns_correct_original_id(self, store: TrackingStore) -> None:
        text = "explain the codebase"
        h = fingerprint_text(text)
        row_id = store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.original_request_id == row_id

    def test_no_content_hash_skipped(self, store: TrackingStore) -> None:
        store.record_request(_record(content_hash=None))
        detector = RetryDetector(store)
        result = detector.check("sess1", "fix the bug")
        assert result is None

    def test_custom_window(self, store: TrackingStore) -> None:
        text = "fix something"
        h = fingerprint_text(text)
        store.record_request(_record(content_hash=h, routed_model="haiku"))
        detector = RetryDetector(store, window_minutes=1)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None

    def test_custom_threshold(self, store: TrackingStore) -> None:
        text = "fix the bug"
        h = fingerprint_text(text)
        store.record_request(_record(content_hash=h, routed_model="haiku"))
        detector = RetryDetector(store, similarity_threshold=1.1)
        result = detector.check("sess1", text, content_hash=h)
        assert result is None

    def test_original_tier_recorded(self, store: TrackingStore) -> None:
        text = "refactor the module"
        h = fingerprint_text(text)
        store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5", tier="MEDIUM",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.original_tier == "MEDIUM"

    def test_lateral_reroute_not_downgrade(self, store: TrackingStore) -> None:
        text = "explain this function"
        h = fingerprint_text(text)
        store.record_request(_record(
            content_hash=h,
            request_model="claude-sonnet-4-6",
            routed_model="claude-sonnet-4-6-v2",  # ponytail: lateral reroute, not a real model
            tier="MEDIUM",
            request_tier="MEDIUM",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    def test_upgrade_not_downgrade(self, store: TrackingStore) -> None:
        text = "write a unit test"
        h = fingerprint_text(text)
        store.record_request(_record(
            content_hash=h,
            request_model="claude-haiku-4-5",
            routed_model="claude-sonnet-4-6",
            tier="MEDIUM",
            request_tier="SIMPLE",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    def test_genuine_downgrade_detected(self, store: TrackingStore) -> None:
        text = "refactor the auth module"
        h = fingerprint_text(text)
        store.record_request(_record(
            content_hash=h,
            request_model="claude-opus-4-7",
            routed_model="claude-haiku-4-5",
            tier="SIMPLE",
            request_tier="COMPLEX",
        ))
        detector = RetryDetector(store)
        result = detector.check("sess1", text, content_hash=h)
        assert result is not None
        assert result.was_downgraded is True


class TestRetentionPurge:
    def test_purge_deletes_old_records(self, store: TrackingStore) -> None:
        conn = store._get_conn()
        conn.execute(
            """INSERT INTO routing_decisions
               (timestamp, session_id, request_model, endpoint, status_code)
               VALUES (strftime('%Y-%m-%dT%H:%M:%fZ', datetime('now', '-100 days')),
                       'old', 'claude-opus-4-7', '/v1/messages', 200)"""
        )
        conn.execute(
            """INSERT INTO routing_decisions
               (timestamp, session_id, request_model, endpoint, status_code)
               VALUES (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                       'recent', 'claude-opus-4-7', '/v1/messages', 200)"""
        )
        conn.commit()
        counts = store.purge_old_records(retention_days=90)
        assert counts["routing_decisions"] == 1
        rows = conn.execute(
            "SELECT session_id FROM routing_decisions"
        ).fetchall()
        assert len(rows) == 1
        assert rows[0]["session_id"] == "recent"

    def test_purge_preserves_recent_records(self, store: TrackingStore) -> None:
        store.record_request(_record(session_id="fresh"))
        counts = store.purge_old_records(retention_days=90)
        assert counts["routing_decisions"] == 0
        rows = store._get_conn().execute(
            "SELECT COUNT(*) as c FROM routing_decisions"
        ).fetchone()
        assert rows["c"] == 1

    def test_purge_fk_safe_order(self, store: TrackingStore) -> None:
        conn = store._get_conn()
        conn.execute(
            """INSERT INTO routing_decisions
               (id, timestamp, session_id, request_model, endpoint, status_code)
               VALUES (999, strftime('%Y-%m-%dT%H:%M:%fZ', datetime('now', '-100 days')),
                       'old', 'claude-opus-4-7', '/v1/messages', 200)"""
        )
        conn.execute(
            """INSERT INTO signal_snapshots (request_id, token_count)
               VALUES (999, 500)"""
        )
        conn.commit()
        counts = store.purge_old_records(retention_days=90)
        assert counts["signal_snapshots"] == 1
        assert counts["routing_decisions"] == 1
