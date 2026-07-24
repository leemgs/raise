"""Shared synthetic-claim generator and evaluation utilities.

Every experiment script (``run_experiment``, ``run_coverage``,
``run_ablation``) draws claims and scores routes through this module so that
seeds, the data-generating process, and the loss definition stay identical
across studies.
"""

from __future__ import annotations

import csv
import math
import random
from pathlib import Path
from statistics import mean, stdev

from risk_adaptive_hitl import ACTIONS, Claim


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def generate_claims(count: int, seed: int, shifted: bool = False) -> list[Claim]:
    rng = random.Random(seed)
    claims = []
    for claim_id in range(count):
        impact = rng.betavariate(2.0, 2.5)
        novelty = rng.betavariate(2.0 if not shifted else 3.2, 4.0 if not shifted else 2.2)
        disagreement = rng.betavariate(1.7, 4.2)
        policy = rng.random() < (0.12 + 0.10 * impact)
        latent_difficulty = 0.45 * novelty + 0.35 * disagreement + 0.20 * rng.random()
        support = min(1.0, max(0.0, 1.0 - latent_difficulty + rng.gauss(0, 0.12)))
        error_probability = sigmoid(
            -3.0
            + 2.4 * (1.0 - support)
            + 1.4 * novelty
            + 1.7 * disagreement
            + 0.45 * policy
        )
        error = rng.random() < error_probability
        # Fluent unsupported errors can be confidently wrong.
        confidence = min(
            0.99,
            max(
                0.01,
                0.91
                - 0.30 * latent_difficulty
                - 0.12 * error
                + 0.16 * error * (1.0 - support)
                + rng.gauss(0, 0.08),
            ),
        )
        claims.append(
            Claim(
                claim_id,
                confidence,
                support,
                impact,
                novelty,
                disagreement,
                policy,
                error,
            )
        )
    return claims


def evaluate(
    claims: list[Claim], routes: dict[int, object], seed: int
) -> dict[str, float]:
    rng = random.Random(seed)
    by_id = {claim.claim_id: claim for claim in claims}
    residual_errors = 0
    residual_loss = 0.0
    human_cost = 0.0
    reviewed = 0
    high_impact_errors = 0
    action_counts = {action.name: 0 for action in ACTIONS}
    for claim_id, action in routes.items():
        claim = by_id[claim_id]
        action_counts[action.name] += 1
        reviewed += action.name != "auto"
        human_cost += action.human_cost
        remaining_error = claim.error and rng.random() > action.error_reduction
        if remaining_error:
            residual_errors += 1
            consequence = 0.25 + 0.75 * claim.impact + 0.25 * claim.policy_sensitive
            residual_loss += consequence
            high_impact_errors += claim.impact >= 0.7
    result = {
        "error_rate": residual_errors / len(claims),
        "residual_loss": residual_loss / len(claims),
        "high_impact_error_rate": high_impact_errors / len(claims),
        "review_rate": reviewed / len(claims),
        "human_cost": human_cost / len(claims),
    }
    result.update(
        {f"action_{key}": value / len(claims) for key, value in action_counts.items()}
    )
    return result


def aggregate(trials: list[dict[str, dict]]) -> dict[str, dict]:
    result = {}
    for method in trials[0]:
        result[method] = {}
        for metric in trials[0][method]:
            values = [trial[method][metric] for trial in trials]
            result[method][metric] = {
                "mean": mean(values),
                "sd": stdev(values) if len(values) > 1 else 0.0,
            }
    return result


def write_summary_csv(path: Path, summary: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["method", "metric", "mean", "sd"])
        for method, metrics in summary.items():
            for metric, values in metrics.items():
                writer.writerow([method, metric, values["mean"], values["sd"]])
