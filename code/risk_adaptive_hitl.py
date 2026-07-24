"""Reference implementation of risk-adaptive HITL routing.

The implementation deliberately has no third-party dependencies so the
simulation and unit tests can run in a clean Python environment.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from typing import Iterable


@dataclass(frozen=True)
class Claim:
    """Signals available before a claim is routed."""

    claim_id: int
    confidence: float
    support: float
    impact: float
    novelty: float
    disagreement: float
    policy_sensitive: bool
    error: bool


@dataclass(frozen=True)
class Action:
    name: str
    human_cost: float
    latency_cost: float
    error_reduction: float
    suitability: tuple[float, float, float, float]


@dataclass(frozen=True)
class RiskConfig:
    """Coefficients of the transparent synthetic risk estimator.

    The defaults reproduce the primary experiment. Ablation studies disable a
    single signal at a time by zeroing its weight (or clearing ``use_impact``),
    which lets us attribute the routing gains to individual risk dimensions
    without touching the rest of the pipeline.
    """

    evidence_w: float = 0.38
    novelty_w: float = 0.18
    disagreement_w: float = 0.20
    policy_w: float = 0.08
    use_impact: bool = True


DEFAULT_CONFIG = RiskConfig()


ACTIONS = (
    Action("auto", 0.00, 0.00, 0.00, (0.0, 0.0, 0.0, 0.0)),
    Action("validate", 1.00, 0.25, 0.72, (1.0, 0.4, 0.3, 0.5)),
    Action("compare", 1.25, 0.35, 0.80, (0.5, 0.5, 0.5, 1.0)),
    Action("adjudicate", 2.40, 0.80, 0.94, (0.7, 0.7, 0.8, 1.0)),
    Action("govern", 3.00, 1.00, 0.98, (0.4, 1.0, 0.8, 0.6)),
)


def risk_features(claim: Claim) -> tuple[float, float, float, float]:
    """Return evidence, impact/policy, novelty, and disagreement risks."""

    evidence_risk = 0.55 * (1.0 - claim.support) + 0.45 * (1.0 - claim.confidence)
    policy_impact = min(1.0, claim.impact + (0.25 if claim.policy_sensitive else 0.0))
    return evidence_risk, policy_impact, claim.novelty, claim.disagreement


def estimated_error_probability(
    claim: Claim, config: RiskConfig = DEFAULT_CONFIG
) -> float:
    """Transparent synthetic risk estimator used by the reference experiment."""

    evidence, policy_impact, novelty, disagreement = risk_features(claim)
    value = (
        0.04
        + config.evidence_w * evidence
        + config.novelty_w * novelty
        + config.disagreement_w * disagreement
        + config.policy_w * policy_impact
    )
    return min(0.98, max(0.01, value))


def expected_cost(
    claim: Claim,
    action: Action,
    human_weight: float,
    latency_weight: float = 0.05,
    config: RiskConfig = DEFAULT_CONFIG,
) -> float:
    """Expected downstream loss plus human and latency costs."""

    features = risk_features(claim)
    suitability = sum(a * b for a, b in zip(features, action.suitability)) / max(
        1e-12, sum(features)
    )
    effective_reduction = action.error_reduction * (0.55 + 0.45 * suitability)
    if config.use_impact:
        consequence = (
            0.25 + 0.75 * claim.impact + (0.25 if claim.policy_sensitive else 0.0)
        )
    else:
        # Impact-blind ablation: every claim carries the mean consequence, so
        # the router can no longer prefer high-impact claims for review.
        consequence = 0.70
    residual_loss = estimated_error_probability(claim, config) * consequence * (
        1.0 - effective_reduction
    )
    return (
        residual_loss
        + human_weight * action.human_cost
        + latency_weight * action.latency_cost
    )


def route_risk_adaptive(
    claims: Iterable[Claim],
    human_weight: float,
    config: RiskConfig = DEFAULT_CONFIG,
) -> dict[int, Action]:
    return {
        claim.claim_id: min(
            ACTIONS,
            key=lambda action: expected_cost(claim, action, human_weight, config=config),
        )
        for claim in claims
    }


def route_confidence_budget(
    claims: Iterable[Claim], review_count: int
) -> dict[int, Action]:
    """Confidence-only baseline with exactly ``review_count`` reviews."""

    claims = list(claims)
    reviewed = {
        claim.claim_id
        for claim in sorted(claims, key=lambda item: item.confidence)[:review_count]
    }
    validate = next(action for action in ACTIONS if action.name == "validate")
    auto = ACTIONS[0]
    return {
        claim.claim_id: validate if claim.claim_id in reviewed else auto
        for claim in claims
    }


def route_random_budget(
    claims: Iterable[Claim], review_count: int, seed: int
) -> dict[int, Action]:
    """Random-review baseline that validates ``review_count`` random claims."""

    claims = list(claims)
    rng = random.Random(seed)
    reviewed = {
        claim.claim_id for claim in rng.sample(claims, min(review_count, len(claims)))
    }
    validate = next(action for action in ACTIONS if action.name == "validate")
    auto = ACTIONS[0]
    return {
        claim.claim_id: validate if claim.claim_id in reviewed else auto
        for claim in claims
    }


def route_impact_budget(
    claims: Iterable[Claim], review_count: int
) -> dict[int, Action]:
    """Impact-aware baseline that validates the highest-consequence claims.

    This isolates the effect of consequence alone: unlike the risk-adaptive
    router it ignores evidence weakness, novelty, and disagreement.
    """

    claims = list(claims)

    def consequence(claim: Claim) -> float:
        return 0.75 * claim.impact + (0.25 if claim.policy_sensitive else 0.0)

    reviewed = {
        claim.claim_id
        for claim in sorted(claims, key=consequence, reverse=True)[:review_count]
    }
    validate = next(action for action in ACTIONS if action.name == "validate")
    auto = ACTIONS[0]
    return {
        claim.claim_id: validate if claim.claim_id in reviewed else auto
        for claim in claims
    }


def tune_human_weight(
    claims: list[Claim], target_reviews: int, config: RiskConfig = DEFAULT_CONFIG
) -> float:
    """Binary-search the Lagrange multiplier for a matched review budget."""

    low, high = 0.0, 2.0
    for _ in range(60):
        middle = (low + high) / 2.0
        reviews = sum(
            action.name != "auto"
            for action in route_risk_adaptive(claims, middle, config).values()
        )
        if reviews > target_reviews:
            low = middle
        else:
            high = middle
    return high


def ablation_configs() -> dict[str, RiskConfig]:
    """Named routing configurations for the signal-ablation study."""

    return {
        "full": DEFAULT_CONFIG,
        "no_evidence": replace(DEFAULT_CONFIG, evidence_w=0.0),
        "no_novelty": replace(DEFAULT_CONFIG, novelty_w=0.0),
        "no_disagreement": replace(DEFAULT_CONFIG, disagreement_w=0.0),
        "no_impact": replace(DEFAULT_CONFIG, use_impact=False),
    }
