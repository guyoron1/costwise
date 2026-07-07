"""Tests for the Vertex AI adapter."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

from costwise.core.models import RoutingDecision, Tier
from costwise.proxy.vertex import (
    build_vertex_url,
    extract_system_messages,
    normalize_model_name,
    prepare_vertex_headers,
    remap_model,
    vertex_base_url,
)


class TestBuildVertexUrl:
    def test_non_streaming(self):
        url = build_vertex_url("us-east5", "my-project", "claude-sonnet-4-6", streaming=False)
        assert url == (
            "/v1/projects/my-project/locations/us-east5"
            "/publishers/anthropic/models/claude-sonnet-4-6:rawPredict"
        )

    def test_streaming(self):
        url = build_vertex_url("us-east5", "my-project", "claude-sonnet-4-6", streaming=True)
        assert url.endswith(":streamRawPredict")
        assert "claude-sonnet-4-6" in url

    def test_different_region(self):
        url = build_vertex_url("europe-west4", "eu-proj", "claude-haiku-4-5", streaming=False)
        assert "/locations/europe-west4/" in url
        assert "/projects/eu-proj/" in url

    def test_opus_model(self):
        url = build_vertex_url("us-east5", "proj", "claude-opus-4-7", streaming=True)
        assert "claude-opus-4-7:streamRawPredict" in url


class TestVertexBaseUrl:
    def test_us_east5(self):
        assert vertex_base_url("us-east5") == "https://us-east5-aiplatform.googleapis.com"

    def test_europe_west4(self):
        assert vertex_base_url("europe-west4") == "https://europe-west4-aiplatform.googleapis.com"

    def test_global_no_prefix(self):
        assert vertex_base_url("global") == "https://aiplatform.googleapis.com"


class TestNormalizeModelName:
    def test_haiku_date_suffix(self):
        assert normalize_model_name("claude-haiku-4-5-20251001") == "claude-haiku-4-5@20251001"

    def test_sonnet_date_suffix(self):
        assert normalize_model_name("claude-sonnet-4-5-20250929") == "claude-sonnet-4-5@20250929"

    def test_opus_no_date(self):
        assert normalize_model_name("claude-opus-4-8") == "claude-opus-4-8"

    def test_sonnet_no_date(self):
        assert normalize_model_name("claude-sonnet-4-6") == "claude-sonnet-4-6"

    def test_old_format_haiku(self):
        assert normalize_model_name("claude-3-5-haiku-20241022") == "claude-3-5-haiku@20241022"

    def test_url_uses_normalized_name(self):
        url = build_vertex_url("global", "proj", "claude-haiku-4-5-20251001", streaming=True)
        assert "claude-haiku-4-5@20251001:streamRawPredict" in url


class TestRemapModel:
    def test_remap_hit(self):
        model_map = {"claude-opus-4-8": "claude-opus-4-6"}
        assert remap_model("claude-opus-4-8", model_map) == "claude-opus-4-6"

    def test_remap_miss_passthrough(self):
        model_map = {"claude-opus-4-8": "claude-opus-4-6"}
        assert remap_model("claude-sonnet-4-6", model_map) == "claude-sonnet-4-6"

    def test_remap_empty_map(self):
        assert remap_model("claude-opus-4-8", {}) == "claude-opus-4-8"

    def test_remap_applied_in_url(self):
        model_map = {"claude-opus-4-8": "claude-opus-4-6"}
        remapped = remap_model("claude-opus-4-8", model_map)
        url = build_vertex_url("us-east5", "proj", remapped, streaming=True)
        assert "claude-opus-4-6:streamRawPredict" in url


class TestPrepareVertexHeaders:
    def test_has_bearer_token(self):
        headers = prepare_vertex_headers("ya29.fake-token")
        assert headers["Authorization"] == "Bearer ya29.fake-token"
        assert headers["Content-Type"] == "application/json"

    def test_no_api_key(self):
        headers = prepare_vertex_headers("token")
        assert "x-api-key" not in headers
        assert "anthropic-version" not in headers


class TestVertexConfig:
    def test_auto_enable_from_env(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_VERTEX_PROJECT_ID": "test-project",
            "CLOUD_ML_REGION": "us-central1",
        }):
            from costwise.config.schema import VertexConfig
            cfg = VertexConfig()
            assert cfg.enabled is True
            assert cfg.project_id == "test-project"
            assert cfg.region == "us-central1"

    def test_disabled_without_env(self):
        with patch.dict(os.environ, {}, clear=True):
            env = os.environ.copy()
            env.pop("ANTHROPIC_VERTEX_PROJECT_ID", None)
            env.pop("CLOUD_ML_REGION", None)
            with patch.dict(os.environ, env, clear=True):
                from costwise.config.schema import VertexConfig
                cfg = VertexConfig(project_id="", region="")
                assert cfg.enabled is False

    def test_explicit_config(self):
        with patch.dict(os.environ, {}, clear=True):
            env = os.environ.copy()
            env.pop("ANTHROPIC_VERTEX_PROJECT_ID", None)
            env.pop("CLOUD_ML_REGION", None)
            with patch.dict(os.environ, env, clear=True):
                from costwise.config.schema import VertexConfig
                cfg = VertexConfig(
                    enabled=True,
                    project_id="explicit-proj",
                    region="asia-southeast1",
                )
                assert cfg.enabled is True
                assert cfg.project_id == "explicit-proj"
                assert cfg.region == "asia-southeast1"

    def test_nested_in_proxy_config(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_VERTEX_PROJECT_ID": "nested-test",
            "CLOUD_ML_REGION": "us-east5",
        }):
            from costwise.config.schema import ProxyConfig
            proxy = ProxyConfig()
            assert proxy.vertex.enabled is True
            assert proxy.vertex.project_id == "nested-test"


class TestVertexAuthProvider:
    def _make_auth(self, mock_creds):
        """Create a VertexAuthProvider with mocked credentials."""
        import google.auth.transport.requests as gat_requests

        with patch("google.auth.default", return_value=(mock_creds, "proj")), \
             patch.object(gat_requests, "Request"):
            from costwise.proxy.vertex import VertexAuthProvider
            return VertexAuthProvider()

    def test_get_token_refreshes_when_expired(self):
        mock_creds = MagicMock()
        mock_creds.valid = False
        mock_creds.token = "refreshed-token"

        auth = self._make_auth(mock_creds)
        token = auth.get_token()

        mock_creds.refresh.assert_called_once()
        assert token == "refreshed-token"

    def test_get_token_cached_when_valid(self):
        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_creds.token = "cached-token"

        auth = self._make_auth(mock_creds)
        token = auth.get_token()

        mock_creds.refresh.assert_not_called()
        assert token == "cached-token"


# ---------------------------------------------------------------------------
# Thinking parameter handling on tier downgrade
# ---------------------------------------------------------------------------

class TestThinkingParameterDowngrade:
    """When routing to SIMPLE tier (Haiku), adaptive thinking must be disabled."""

    def _make_decision(self, tier: Tier, routed_model: str = "claude-haiku-4-5") -> RoutingDecision:
        return RoutingDecision(
            original_model="claude-opus-4-6",
            routed_model=routed_model,
            tier=tier,
            provider="anthropic",
            api_base="",
            confidence=0.9,
            reason="test",
        )

    def _forward(self, decision, request_body):
        from costwise.config.schema import CostwiseConfig
        from costwise.proxy.server import _prepare_forward
        config = CostwiseConfig()
        _, send_body, _ = _prepare_forward(
            config, decision, request_body, "/v1/messages", MagicMock(), lambda x: MagicMock(),
        )
        return send_body

    def test_adaptive_thinking_disabled_for_simple_tier(self):
        decision = self._make_decision(Tier.SIMPLE)
        body = {
            "model": "claude-opus-4-6",
            "messages": [{"role": "user", "content": "hi"}],
            "thinking": {"type": "adaptive"},
        }
        result = self._forward(decision, body)
        assert result["thinking"] == {"type": "disabled"}

    def test_thinking_preserved_for_medium_tier(self):
        decision = self._make_decision(Tier.MEDIUM, routed_model="claude-sonnet-4-6")
        body = {
            "model": "claude-opus-4-6",
            "messages": [{"role": "user", "content": "refactor auth"}],
            "thinking": {"type": "adaptive"},
        }
        result = self._forward(decision, body)
        assert result["thinking"] == {"type": "adaptive"}

    def test_thinking_preserved_for_complex_tier(self):
        decision = self._make_decision(Tier.COMPLEX, routed_model="claude-opus-4-6")
        body = {
            "model": "claude-opus-4-6",
            "messages": [{"role": "user", "content": "debug crash"}],
            "thinking": {"type": "adaptive"},
        }
        result = self._forward(decision, body)
        assert result["thinking"] == {"type": "adaptive"}

    def test_no_thinking_field_unchanged(self):
        decision = self._make_decision(Tier.SIMPLE)
        body = {
            "model": "claude-opus-4-6",
            "messages": [{"role": "user", "content": "hi"}],
        }
        result = self._forward(decision, body)
        assert "thinking" not in result

    def test_enabled_thinking_disabled_for_simple(self):
        decision = self._make_decision(Tier.SIMPLE)
        body = {
            "model": "claude-opus-4-6",
            "messages": [{"role": "user", "content": "hi"}],
            "thinking": {"type": "enabled", "budget_tokens": 5000},
        }
        result = self._forward(decision, body)
        assert result["thinking"] == {"type": "disabled"}


class TestExtractSystemMessages:
    def test_no_system_messages(self):
        body = {"messages": [{"role": "user", "content": "hi"}]}
        result = extract_system_messages(body)
        assert result["messages"] == [{"role": "user", "content": "hi"}]
        assert "system" not in result

    def test_no_messages_key(self):
        body = {"system": "be helpful"}
        result = extract_system_messages(body)
        assert result == {"system": "be helpful"}

    def test_string_content(self):
        body = {
            "messages": [
                {"role": "system", "content": "You are a code agent."},
                {"role": "user", "content": "fix the bug"},
            ],
        }
        result = extract_system_messages(body)
        assert result["system"] == "You are a code agent."
        assert len(result["messages"]) == 1
        assert result["messages"][0]["role"] == "user"

    def test_list_content(self):
        body = {
            "messages": [
                {"role": "system", "content": [
                    {"type": "text", "text": "You are helpful."},
                    {"type": "text", "text": "Be concise."},
                ]},
                {"role": "user", "content": "hello"},
            ],
        }
        result = extract_system_messages(body)
        assert result["system"] == "You are helpful.\n\nBe concise."
        assert len(result["messages"]) == 1

    def test_merge_with_existing_string_system(self):
        body = {
            "system": "Existing system prompt.",
            "messages": [
                {"role": "system", "content": "Additional instructions."},
                {"role": "user", "content": "hi"},
            ],
        }
        result = extract_system_messages(body)
        assert "Existing system prompt." in result["system"]
        assert "Additional instructions." in result["system"]
        assert len(result["messages"]) == 1

    def test_merge_with_existing_list_system(self):
        body = {
            "system": [{"type": "text", "text": "Existing."}],
            "messages": [
                {"role": "system", "content": "Extra."},
                {"role": "user", "content": "hi"},
            ],
        }
        result = extract_system_messages(body)
        assert isinstance(result["system"], list)
        assert len(result["system"]) == 2
        assert result["system"][1]["text"] == "Extra."

    def test_multiple_system_messages(self):
        body = {
            "messages": [
                {"role": "system", "content": "First."},
                {"role": "user", "content": "question"},
                {"role": "system", "content": "Second."},
            ],
        }
        result = extract_system_messages(body)
        assert result["system"] == "First.\n\nSecond."
        assert len(result["messages"]) == 1
        assert result["messages"][0]["role"] == "user"
