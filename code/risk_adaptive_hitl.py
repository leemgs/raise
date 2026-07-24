"""Reference implementation of risk-adaptive HITL routing.

The implementation deliberately has no third-party dependencies so the
simulation and unit tests can run in a clean Python environment.
"""

from __future__ import annotations

from dataclasses import dataclass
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


def estimated_error_probability(claim: Claim) -> float:
    """Transparent synthetic risk estimator used by the reference experiment."""

    evidence, policy_impact, novelty, disagreement = risk_features(claim)
    value = (
        0.04
        + 0.38 * evidence
        + 0.18 * novelty
        + 0.20 * disagreement
        + 0.08 * policy_impact
    )
    return min(0.98, max(0.01, value))


def expected_cost(
    claim: Claim,
    action: Action,
    human_weight: float,
    latency_weight: float = 0.05,
) -> float:
    """Expected downstream loss plus human and latency costs."""

    features = risk_features(claim)
    suitability = sum(a * b for a, b in zip(features, action.suitability)) / max(
        1e-12, sum(features)
    )
    effective_reduction = action.error_reduction * (0.55 + 0.45 * suitability)
    consequence = 0.25 + 0.75 * claim.impact + (0.25 if claim.policy_sensitive else 0.0)
    residual_loss = estimated_error_probability(claim) * consequence * (
        1.0 - effective_reduction
    )
    return (
        residual_loss
        + human_weight * action.human_cost
        + latency_weight * action.latency_cost
    )


def route_risk_adaptive(
    claims: Iterable[Claim], human_weight: float
) -> dict[int, Action]:
    return {
        claim.claim_id: min(
            ACTIONS,
            key=lambda action: expected_cost(claim, action, human_weight),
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


def tune_human_weight(claims: list[Claim], target_reviews: int) -> float:
    """Binary-search the Lagrange multiplier for a matched review budget."""

    low, high = 0.0, 2.0
    for _ in range(60):
        middle = (low + high) / 2.0
        reviews = sum(
            action.name != "auto"
            for action in route_risk_adaptive(claims, middle).values()
        )
        if reviews > target_reviews:
            low = middle
        else:
            high = middle
    return high
