"""Rule-based complexity classifier: SignalBundle → Tier.

Produces a complexity score from 0.0 (trivial) to 1.0 (maximum complexity),
then maps to SIMPLE / MEDIUM / COMPLEX via configurable thresholds.

classify() — full classifier for proxy context (request body with all signals)
classify_prompt() — text-only classifier for hook context (prompt text only)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from costwise.core.models import SignalBundle, Tier

_COMPLEXITY_KEYWORDS = re.compile(
    r"\b(architect(?:ure)?|design pattern|migration plan|restructure"
    r"|tradeoff|trade-off|strategy|strategic|across all|entire codebase"
    r"|multi-system|company-wide|redesign|replatform|monolith|microservice"
    r"|deep dive|propose .{0,30}(?:approach|plan|strategy))\b",
    re.IGNORECASE,
)

# ponytail: tighter than signals._RETRY_KEYWORDS
# "wrong" and "fix this" are too broad for prompt-level classification
_PROMPT_RETRY_RE = re.compile(
    r"\b(retry|re-?try|try again|one more time|that didn'?t work"
    r"|still broken|same error|still failing|didn'?t help)\b",
    re.IGNORECASE,
)


@dataclass
class ClassifierConfig:
    """Tunable weights and thresholds for the classifier."""

    simple_threshold: float = 0.20
    complex_threshold: float = 0.55

    # Signal weights (should sum to roughly 1.0 for interpretability)
    w_tools: float = 0.09
    w_token_count: float = 0.07
    w_code: float = 0.09
    w_depth: float = 0.05
    w_error: float = 0.14
    w_retry: float = 0.14
    w_images: float = 0.05
    w_code_tools_compound: float = 0.12
    w_graph_complexity: float = 0.09

    # Semantic signal weights (Phase 2)
    w_intent: float = 0.10
    w_multi_file: float = 0.06

    # Borderline zone (Phase 3): scores within this distance of a threshold
    # trigger cost-benefit comparison between adjacent tiers
    boundary_zone: float = 0.05

    # Token count breakpoints for normalization
    token_low: int = 500
    token_high: int = 10_000

    # Conversation depth breakpoints
    depth_low: int = 2
    depth_high: int = 20

    # Ponytail modifiers (negative = bias toward SIMPLE)
    ponytail_ultra_bias: float = -0.15
    ponytail_full_bias: float = -0.08
    ponytail_lite_bias: float = -0.03


@dataclass
class ClassificationResult:
    tier: Tier
    score: float
    confidence: float
    breakdown: dict[str, float] = field(default_factory=dict)
    is_borderline: bool = False
    borderline_alternative_tier: Tier | None = None

    @property
    def reason(self) -> str:
        top_signals = sorted(self.breakdown.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
        parts = [f"{k}={v:+.2f}" for k, v in top_signals if abs(v) > 0.01]
        return f"{self.tier.value} (score={self.score:.2f}): {', '.join(parts)}"


_INTENT_COMPLEXITY = {
    "chat": 0.0,
    "explain": 0.15,
    "review": 0.3,
    "test": 0.4,
    "fix": 0.6,
    "debug": 0.7,
    "generate": 0.6,
    "refactor": 0.8,
    "unknown": 0.15,
}


def classify(signals: SignalBundle, config: ClassifierConfig | None = None) -> ClassificationResult:
    cfg = config or ClassifierConfig()
    breakdown: dict[str, float] = {}

    # Tool usage: tools present → more likely to be MEDIUM+
    tool_score = 0.0
    if signals.has_tools:
        tool_score = min(1.0, 0.3 + signals.tool_count * 0.1)
    breakdown["tools"] = tool_score * cfg.w_tools

    # Token count: more tokens → more complex context
    if signals.token_count <= cfg.token_low:
        token_score = 0.0
    elif signals.token_count >= cfg.token_high:
        token_score = 1.0
    else:
        token_score = (signals.token_count - cfg.token_low) / (cfg.token_high - cfg.token_low)
    breakdown["tokens"] = token_score * cfg.w_token_count

    # Code presence: code blocks suggest editing/generation tasks
    code_score = 0.0
    if signals.has_code:
        code_score = min(1.0, 0.4 + signals.code_block_count * 0.15)
    breakdown["code"] = code_score * cfg.w_code

    # Conversation depth: deeper conversations → ongoing complex work
    if signals.conversation_depth <= cfg.depth_low:
        depth_score = 0.0
    elif signals.conversation_depth >= cfg.depth_high:
        depth_score = 1.0
    else:
        depth_score = (signals.conversation_depth - cfg.depth_low) / (
            cfg.depth_high - cfg.depth_low
        )
    breakdown["depth"] = depth_score * cfg.w_depth

    # Error severity: graduated instead of binary (Phase 2)
    error_score = signals.error_severity if signals.error_severity > 0.0 else (
        1.0 if signals.has_error_context else 0.0
    )
    breakdown["error"] = error_score * cfg.w_error

    # Retry context: retries mean the previous (possibly cheaper) model failed
    retry_score = 1.0 if signals.has_retry_context else 0.0
    breakdown["retry"] = retry_score * cfg.w_retry

    # Images: vision tasks need capable models
    image_score = min(1.0, signals.image_count * 0.5) if signals.image_count > 0 else 0.0
    breakdown["images"] = image_score * cfg.w_images

    # Compound: tools + code together = code editing work → at least MEDIUM
    compound_score = 0.0
    if signals.has_tools and signals.has_code:
        compound_score = min(1.0, 0.6 + signals.code_block_count * 0.1 + signals.tool_count * 0.05)
    breakdown["code+tools"] = compound_score * cfg.w_code_tools_compound

    # Graph complexity: high centrality files need more capable models
    breakdown["graph"] = signals.graph_complexity * cfg.w_graph_complexity

    # Intent complexity bias (Phase 2)
    intent_score = _INTENT_COMPLEXITY.get(signals.intent, 0.35)
    breakdown["intent"] = intent_score * cfg.w_intent

    # Multi-file scope bonus (Phase 2)
    multi_file_score = 0.0
    if signals.multi_file_scope and signals.has_code:
        multi_file_score = min(1.0, 0.5 + signals.referenced_file_count * 0.1)
    breakdown["multi_file"] = multi_file_score * cfg.w_multi_file

    # Sum weighted signals
    raw_score = sum(breakdown.values())

    # Apply Ponytail bias
    ponytail_bias = 0.0
    if signals.ponytail_mode == "ultra":
        ponytail_bias = cfg.ponytail_ultra_bias
    elif signals.ponytail_mode == "full":
        ponytail_bias = cfg.ponytail_full_bias
    elif signals.ponytail_mode == "lite":
        ponytail_bias = cfg.ponytail_lite_bias
    breakdown["ponytail"] = ponytail_bias

    score = max(0.0, min(1.0, raw_score + ponytail_bias))

    # Map score to tier
    if score < cfg.simple_threshold:
        tier = Tier.SIMPLE
    elif score < cfg.complex_threshold:
        tier = Tier.MEDIUM
    else:
        tier = Tier.COMPLEX

    # Confidence: how far from the nearest threshold boundary
    if tier == Tier.SIMPLE:
        distance = cfg.simple_threshold - score
        confidence = min(1.0, distance / cfg.simple_threshold) if cfg.simple_threshold > 0 else 1.0
    elif tier == Tier.COMPLEX:
        distance = score - cfg.complex_threshold
        max_distance = 1.0 - cfg.complex_threshold
        confidence = min(1.0, distance / max_distance) if max_distance > 0 else 1.0
    else:
        mid = (cfg.simple_threshold + cfg.complex_threshold) / 2
        half_range = (cfg.complex_threshold - cfg.simple_threshold) / 2
        distance = half_range - abs(score - mid)
        confidence = min(1.0, distance / half_range) if half_range > 0 else 1.0

    # Detect borderline classifications (Phase 3)
    is_borderline = False
    borderline_alt: Tier | None = None

    if tier == Tier.SIMPLE:
        distance_to_medium = cfg.simple_threshold - score
        if distance_to_medium < cfg.boundary_zone:
            is_borderline = True
            borderline_alt = Tier.MEDIUM
    elif tier == Tier.MEDIUM:
        distance_to_simple = score - cfg.simple_threshold
        distance_to_complex = cfg.complex_threshold - score
        if distance_to_simple < cfg.boundary_zone:
            is_borderline = True
            borderline_alt = Tier.SIMPLE
        elif distance_to_complex < cfg.boundary_zone:
            is_borderline = True
            borderline_alt = Tier.COMPLEX
    elif tier == Tier.COMPLEX:
        distance_to_medium = score - cfg.complex_threshold
        if distance_to_medium < cfg.boundary_zone:
            is_borderline = True
            borderline_alt = Tier.MEDIUM

    return ClassificationResult(
        tier=tier,
        score=score,
        confidence=max(0.0, confidence),
        breakdown=breakdown,
        is_borderline=is_borderline,
        borderline_alternative_tier=borderline_alt,
    )


# --- Text-only classifier for hook context ---

# ponytail: intent is the dominant signal in text-only context; feedback loop auto-tunes thresholds
_PROMPT_WEIGHTS = {
    "intent": 0.30,
    "error_severity": 0.14,
    "retry": 0.15,
    "code": 0.11,
    "multi_file": 0.09,
    "length": 0.06,
    "error_kw": 0.05,
    "complexity_kw": 0.10,
}

_PROMPT_SIMPLE_THRESHOLD = 0.10
_PROMPT_COMPLEX_THRESHOLD = 0.30


def classify_prompt(
    text: str,
    ponytail_mode: str | None = None,
    is_retry: bool = False,
    simple_threshold: float = _PROMPT_SIMPLE_THRESHOLD,
    complex_threshold: float = _PROMPT_COMPLEX_THRESHOLD,
) -> ClassificationResult:
    """Text-only classifier for hook context. No request body access."""
    from costwise.core.signals import (
        _CODE_PATTERN,
        _ERROR_KEYWORDS,
        _compute_error_severity,
        _detect_file_scope,
        _detect_intent_from_text,
    )

    w = _PROMPT_WEIGHTS
    breakdown: dict[str, float] = {}

    intent = _detect_intent_from_text(text)
    intent_score = _INTENT_COMPLEXITY.get(intent, 0.35)
    breakdown["intent"] = intent_score * w["intent"]

    breakdown["error_severity"] = _compute_error_severity(text) * w["error_severity"]

    has_retry = bool(_PROMPT_RETRY_RE.search(text)) or is_retry
    breakdown["retry"] = (1.0 if has_retry else 0.0) * w["retry"]

    code_matches = _CODE_PATTERN.findall(text)
    has_code = bool(code_matches)
    code_score = min(1.0, 0.4 + len(code_matches) * 0.15) if has_code else 0.0
    breakdown["code"] = code_score * w["code"]

    multi_file, file_count = _detect_file_scope(text)
    mf_score = min(1.0, 0.5 + file_count * 0.1) if multi_file else 0.0
    breakdown["multi_file"] = mf_score * w["multi_file"]

    prompt_len = len(text)
    if prompt_len < 50:
        length_score = 0.0
    elif prompt_len > 500:
        length_score = 1.0
    else:
        length_score = (prompt_len - 50) / 450
    breakdown["length"] = length_score * w["length"]

    has_error = bool(_ERROR_KEYWORDS.search(text))
    breakdown["error_kw"] = (0.5 if has_error else 0.0) * w["error_kw"]

    complexity_hits = len(_COMPLEXITY_KEYWORDS.findall(text))
    ckw_score = min(1.0, complexity_hits * 0.4) if complexity_hits else 0.0
    breakdown["complexity_kw"] = ckw_score * w["complexity_kw"]

    raw_score = sum(breakdown.values())

    ponytail_bias = 0.0
    if ponytail_mode == "ultra":
        ponytail_bias = -0.06
    elif ponytail_mode == "full":
        ponytail_bias = -0.03
    elif ponytail_mode == "lite":
        ponytail_bias = -0.01
    breakdown["ponytail"] = ponytail_bias

    score = max(0.0, min(1.0, raw_score + ponytail_bias))

    if score < simple_threshold:
        tier = Tier.SIMPLE
    elif score < complex_threshold:
        tier = Tier.MEDIUM
    else:
        tier = Tier.COMPLEX

    if tier == Tier.SIMPLE:
        distance = simple_threshold - score
        confidence = min(1.0, distance / simple_threshold) if simple_threshold > 0 else 1.0
    elif tier == Tier.COMPLEX:
        distance = score - complex_threshold
        max_distance = 1.0 - complex_threshold
        confidence = min(1.0, distance / max_distance) if max_distance > 0 else 1.0
    else:
        mid = (simple_threshold + complex_threshold) / 2
        half_range = (complex_threshold - simple_threshold) / 2
        distance = half_range - abs(score - mid)
        confidence = min(1.0, distance / half_range) if half_range > 0 else 1.0

    return ClassificationResult(
        tier=tier,
        score=score,
        confidence=max(0.0, confidence),
        breakdown=breakdown,
    )
