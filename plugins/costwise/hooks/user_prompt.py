#!/usr/bin/env python3
"""UserPromptSubmit hook: classify prompt → switch model if needed.

Phases 2+3: records routing decisions to SQLite, detects retries via
fingerprint similarity, bumps tier on false-downgrade retries, enforces
budget limits from SQLite spend data.
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "src"))

from hookio import current_model, fail_open, log, read_event, write_settings  # noqa: E402

from costwise.core.classifier import classify_prompt  # noqa: E402
from costwise.core.models import Tier  # noqa: E402

TIER_MODELS = {
    Tier.SIMPLE: "claude-haiku-4-5",
    Tier.MEDIUM: "claude-sonnet-4-6",
    Tier.COMPLEX: "claude-opus-4-6",
}

TIER_EFFORT = {
    Tier.SIMPLE: None,
    Tier.MEDIUM: "medium",
    Tier.COMPLEX: "high",
}

_TIER_FROM_MODEL = {
    "haiku": Tier.SIMPLE,
    "sonnet": Tier.MEDIUM,
    "opus": Tier.COMPLEX,
}

_TIER_RANK = {Tier.SIMPLE: 0, Tier.MEDIUM: 1, Tier.COMPLEX: 2}

_TIER_DOWNGRADE = {Tier.COMPLEX: Tier.MEDIUM, Tier.MEDIUM: Tier.SIMPLE}

# ponytail: rough cost estimates per request by tier, for budget tracking
_EST_COST_USD = {
    Tier.SIMPLE: 0.007,
    Tier.MEDIUM: 0.060,
    Tier.COMPLEX: 0.175,
}


def _detect_tier(model: str | None) -> Tier | None:
    if not model:
        return None
    model_lower = model.lower()
    for key, tier in _TIER_FROM_MODEL.items():
        if key in model_lower:
            return tier
    return None


def _session_id() -> str:
    ppid = os.getppid()
    return f"cc-{ppid}"


def _get_store_and_config():
    """Lazy-init SQLite store + config. Returns (store, config) or (None, None)."""
    try:
        from costwise.config.loader import load_config
        config = load_config()
        from costwise.tracking.store import TrackingStore
        store = TrackingStore(config.tracking.db_path)
        store._get_conn()
        return store, config
    except Exception:
        return None, None


def _check_budget(store, config, session_id, tier):
    """SQLite-based budget check. Returns (action, new_tier_or_None, reason)."""
    budget = config.budget
    if budget.max_hourly_usd is None and budget.max_session_usd is None:
        return "allow", None, ""

    hourly = store.get_hourly_spend()
    session = store.get_session_spend(session_id)
    warn_pct = budget.warning_threshold_pct / 100.0

    exceeded_h = budget.max_hourly_usd is not None and hourly >= budget.max_hourly_usd
    exceeded_s = budget.max_session_usd is not None and session >= budget.max_session_usd

    if exceeded_h or exceeded_s:
        source = "hourly" if exceeded_h else "session"
        if budget.auto_downgrade and tier in _TIER_DOWNGRADE:
            new_tier = _TIER_DOWNGRADE[tier]
            return "downgrade", new_tier, f"{source} budget exceeded, {tier.value}→{new_tier.value}"
        return "block", None, f"{source} budget exceeded (${hourly:.2f}h/${session:.2f}s)"

    warn_h = budget.max_hourly_usd is not None and hourly >= budget.max_hourly_usd * warn_pct
    warn_s = budget.max_session_usd is not None and session >= budget.max_session_usd * warn_pct
    if warn_h or warn_s:
        return "warn", None, "approaching budget limit"

    return "allow", None, ""


@fail_open
def main():
    t0 = time.monotonic()

    event = read_event()
    prompt = event.get("message", {}).get("content", "")
    if not prompt or not isinstance(prompt, str):
        sys.exit(0)

    if prompt.lstrip().startswith("~"):
        log("bypass ~")
        sys.exit(0)

    ponytail_mode = None
    try:
        from costwise.integrations.ponytail import PonytailReader
        ponytail_mode = PonytailReader().get_mode()
    except Exception:
        pass

    # retry detection
    is_retry = False
    retry_event = None
    store, config = _get_store_and_config()
    sid = _session_id()
    content_hash = None
    normalized = None

    if store:
        try:
            from costwise.feedback.fingerprint import fingerprint_text, normalize
            normalized = normalize(prompt)
            content_hash = fingerprint_text(prompt)

            from costwise.feedback.detector import RetryDetector
            detector = RetryDetector(store)
            retry_event = detector.check(sid, prompt, content_hash=content_hash)
            if retry_event and retry_event.was_downgraded:
                is_retry = True
        except Exception:
            pass

    result = classify_prompt(prompt, ponytail_mode=ponytail_mode, is_retry=is_retry)
    tier = result.tier

    # on false-downgrade retry, bump to at least the original tier
    if retry_event and retry_event.was_downgraded:
        orig_tier_str = retry_event.original_tier.upper()
        orig_tier_map = {"SIMPLE": Tier.SIMPLE, "MEDIUM": Tier.MEDIUM, "COMPLEX": Tier.COMPLEX}
        orig_tier = orig_tier_map.get(orig_tier_str)
        if orig_tier and _TIER_RANK.get(orig_tier, 0) > _TIER_RANK.get(tier, 0):
            tier = orig_tier
            log(f"retry bump: {result.tier.value}→{tier.value} (was false-downgrade)")

    # budget enforcement
    budget_action = "allow"
    if store and config:
        try:
            budget_action, new_tier, budget_reason = _check_budget(store, config, sid, tier)
            if budget_action == "downgrade" and new_tier:
                log(f"budget downgrade: {budget_reason}")
                sys.stderr.write(f"costwise: {budget_reason}\n")
                tier = new_tier
            elif budget_action == "block":
                log(f"budget block: {budget_reason}")
                sys.stderr.write(f"costwise: BLOCKED — {budget_reason}\n")
                sys.exit(0)
            elif budget_action == "warn":
                sys.stderr.write(f"costwise: warning — {budget_reason}\n")
        except Exception:
            pass

    target_model = TIER_MODELS[tier]
    target_effort = TIER_EFFORT[tier]

    cur = current_model()
    cur_tier = _detect_tier(cur)

    hook_latency_ms = (time.monotonic() - t0) * 1000

    # record routing decision with estimated cost
    if store:
        try:
            from costwise.tracking.store import RoutingRecord
            est_cost = _EST_COST_USD.get(tier, 0.06)
            store.record_request(RoutingRecord(
                session_id=sid,
                request_model=cur or "unknown",
                routed_model=target_model if cur_tier != tier else None,
                tier=tier.value,
                request_tier=cur_tier.value if cur_tier else None,
                content_hash=content_hash,
                ponytail_mode=ponytail_mode,
                normalized_content=normalized,
                hook_latency_ms=hook_latency_ms,
                classification=result.reason,
                cost_usd=est_cost,
            ))
        except Exception:
            pass

    if cur_tier == tier:
        log(f"keep tier={tier.value} model={cur} score={result.score:.3f}")
        sys.exit(0)

    write_settings(target_model, target_effort)
    reason = result.reason
    msg = f"costwise: {reason} → {target_model}"
    sys.stderr.write(msg + "\n")
    log(f"route tier={tier.value} model={target_model} from={cur} score={result.score:.3f}")

    sys.exit(2)


if __name__ == "__main__":
    main()
