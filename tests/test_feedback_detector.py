"""Tests for feedback retry detector."""

from __future__ import annotations

from pathlib import Path

import pytest

from costwise.feedback.detector import RetryDetector, RetryEvent
from costwise.feedback.fingerprint import extract_user_text, fingerprint, normalize
from costwise.tracking.store import RoutingRecord, TrackingStore


@pytest.fixture
async def store(tmp_path: Path) -> TrackingStore:
    s = TrackingStore(tmp_path / "test.db")
    await s.initialize()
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
    async def test_no_history_returns_none(self, store: TrackingStore) -> None:
        detector = RetryDetector(store)
        msgs = [{"role": "user", "content": "fix the bug"}]
        result = await detector.check("sess1", msgs)
        assert result is None

    async def test_identical_retry_detected(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "fix the authentication bug"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5", tier="SIMPLE",
            request_tier="COMPLEX",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert isinstance(result, RetryEvent)
        assert result.similarity_score == 1.0
        assert result.was_downgraded is True

    async def test_different_session_not_detected(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "fix the bug"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            session_id="other_session", content_hash=h, routed_model="claude-haiku-4-5",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is None

    async def test_non_downgraded_not_flagged_as_downgrade(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "fix the bug"}]
        h = fingerprint(msgs)
        await store.record_request(_record(content_hash=h, routed_model=None))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    async def test_dissimilar_content_not_detected(self, store: TrackingStore) -> None:
        original_msgs = [{"role": "user", "content": "deploy the kubernetes cluster"}]
        retry_msgs = [{"role": "user", "content": "fix the authentication error in login flow"}]
        h_orig = fingerprint(original_msgs)
        norm_orig = normalize(extract_user_text(original_msgs))
        await store.record_request(_record(
            content_hash=h_orig, routed_model="claude-haiku-4-5",
            normalized_content=norm_orig,
        ))
        detector = RetryDetector(store, similarity_threshold=0.7)
        result = await detector.check("sess1", retry_msgs)
        assert result is None

    async def test_rephrased_retry_detected(self, store: TrackingStore) -> None:
        """Rephrased content should be detected as a retry via word-set Jaccard."""
        original_msgs = [{"role": "user", "content": "fix the authentication bug in login"}]
        retry_msgs = [{"role": "user", "content": "please fix the authentication bug in the login"}]
        h_orig = fingerprint(original_msgs)
        norm_orig = normalize(extract_user_text(original_msgs))
        await store.record_request(_record(
            content_hash=h_orig, routed_model="claude-haiku-4-5",
            request_tier="COMPLEX", normalized_content=norm_orig,
        ))
        detector = RetryDetector(store, similarity_threshold=0.6)
        result = await detector.check("sess1", retry_msgs)
        assert result is not None
        assert result.similarity_score > 0.6

    async def test_returns_correct_original_id(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "explain the codebase"}]
        h = fingerprint(msgs)
        row_id = await store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.original_request_id == row_id

    async def test_no_content_hash_skipped(self, store: TrackingStore) -> None:
        await store.record_request(_record(content_hash=None))
        msgs = [{"role": "user", "content": "fix the bug"}]
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs)
        assert result is None

    async def test_custom_window(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "fix something"}]
        h = fingerprint(msgs)
        await store.record_request(_record(content_hash=h, routed_model="haiku"))
        detector = RetryDetector(store, window_minutes=1)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None

    async def test_custom_threshold(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "fix the bug"}]
        h = fingerprint(msgs)
        await store.record_request(_record(content_hash=h, routed_model="haiku"))
        detector = RetryDetector(store, similarity_threshold=1.1)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is None

    async def test_original_tier_recorded(self, store: TrackingStore) -> None:
        msgs = [{"role": "user", "content": "refactor the module"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            content_hash=h, routed_model="claude-haiku-4-5", tier="MEDIUM",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.original_tier == "MEDIUM"

    async def test_lateral_reroute_not_downgrade(self, store: TrackingStore) -> None:
        """Same-tier reroute (Sonnet-A → Sonnet-B) should NOT count as downgrade."""
        msgs = [{"role": "user", "content": "explain this function"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            content_hash=h,
            request_model="claude-sonnet-4-6",
            routed_model="claude-sonnet-4-6-google",
            tier="MEDIUM",
            request_tier="MEDIUM",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    async def test_upgrade_not_downgrade(self, store: TrackingStore) -> None:
        """Upgrade (SIMPLE → MEDIUM) should NOT count as downgrade."""
        msgs = [{"role": "user", "content": "write a unit test"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            content_hash=h,
            request_model="claude-haiku-4-5",
            routed_model="claude-sonnet-4-6",
            tier="MEDIUM",
            request_tier="SIMPLE",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.was_downgraded is False

    async def test_genuine_downgrade_detected(self, store: TrackingStore) -> None:
        """Genuine tier downgrade (COMPLEX → SIMPLE) should count as downgrade."""
        msgs = [{"role": "user", "content": "refactor the auth module"}]
        h = fingerprint(msgs)
        await store.record_request(_record(
            content_hash=h,
            request_model="claude-opus-4-7",
            routed_model="claude-haiku-4-5",
            tier="SIMPLE",
            request_tier="COMPLEX",
        ))
        detector = RetryDetector(store)
        result = await detector.check("sess1", msgs, content_hash=h)
        assert result is not None
        assert result.was_downgraded is True


class TestRetentionPurge:
    async def test_purge_deletes_old_records(self, store: TrackingStore) -> None:
        """Records older than retention_days should be deleted."""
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
        counts = await store.purge_old_records(retention_days=90)
        assert counts["routing_decisions"] == 1
        rows = conn.execute(
            "SELECT session_id FROM routing_decisions"
        ).fetchall()
        assert len(rows) == 1
        assert rows[0]["session_id"] == "recent"

    async def test_purge_preserves_recent_records(self, store: TrackingStore) -> None:
        """Records within retention window should survive."""
        await store.record_request(_record(session_id="fresh"))
        counts = await store.purge_old_records(retention_days=90)
        assert counts["routing_decisions"] == 0
        rows = store._get_conn().execute(
            "SELECT COUNT(*) as c FROM routing_decisions"
        ).fetchone()
        assert rows["c"] == 1

    async def test_purge_fk_safe_order(self, store: TrackingStore) -> None:
        """Signal snapshots should be purged before their parent routing_decisions."""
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
        counts = await store.purge_old_records(retention_days=90)
        assert counts["signal_snapshots"] == 1
        assert counts["routing_decisions"] == 1
