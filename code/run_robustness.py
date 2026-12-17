#!/usr/bin/env python3
"""Robustness of risk-adaptive routing to noisy signals and misspecified rates.

The primary protocol is an idealization: the router observes every signal
exactly, and the stipulated correction rate of each intervention is the rate
that actually holds. This script relaxes both assumptions.

1. Signal noise. Each router-visible signal (confidence, evidence support,
   impact, novelty, disagreement) receives additive Gaussian noise of scale
   ``sigma`` and is clipped to [0, 1]. Every policy sees the *same* perturbed
   vector, so the comparison remains matched on information. Routing uses the
   perturbed signals; the loss is scored on the unperturbed ground truth.
2. Misspecified correction rates. Every action's stipulated correction rate is
   scaled by ``k`` at evaluation time while the router keeps planning with the
   nominal rate, which is what happens when reviewers are less corrective than
   the deployment assumed.

The script also reports the expected calibration error (ECE) of the risk
estimator's predicted error probability at each noise level.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import replace
from pathlib import Path
from statistics import mean, stdev

from risk_adaptive_hitl import (
    ACTIONS,
    Claim,
    estimated_error_probability,
    route_confidence_budget,
    route_impact_budget,
    route_random_budget,
    route_risk_adaptive,
    tune_human_weight,
)
from simulation import calibration_error, evaluate, generate_claims

DEFAULT_SIGMAS = (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)
DEFAULT_SCALES = (1.0, 0.8, 0.6)
TRACKED_METRICS = ("residual_loss", "high_impact_error_rate", "error_rate", "review_rate")


def _clip(value: float) -> float:
    return min(1.0, max(0.0, value))


def perturb(claims: list[Claim], sigma: float, seed: int) -> list[Claim]:
    """Add Gaussian noise of scale ``sigma`` to every router-visible signal."""

    if sigma <= 0.0:
        return list(claims)
    import random

    rng = random.Random(seed + 90_000)
    return [
        replace(
            claim,
            confidence=_clip(claim.confidence + rng.gauss(0.0, sigma)),
            support=_clip(claim.support + rng.gauss(0.0, sigma)),
            impact=_clip(claim.impact + rng.gauss(0.0, sigma)),
            novelty=_clip(claim.novelty + rng.gauss(0.0, sigma)),
            disagreement=_clip(claim.disagreement + rng.gauss(0.0, sigma)),
        )
        for claim in claims
    ]


def one_trial(
    count: int, review_rate: float, seed: int, sigma: float, scales: tuple[float, ...]
) -> tuple[dict[str, dict[str, dict]], dict[str, float]]:
    """Route on perturbed signals and score on the ground truth."""

    truth = generate_claims(count, seed)
    observed = perturb(truth, sigma, seed)
    target = round(count * review_rate)
    weight = tune_human_weight(observed, target)
    adaptive = route_risk_adaptive(observed, weight)
    reviews = sum(action.name != "auto" for action in adaptive.values())
    routes = {
        "automation": {claim.claim_id: ACTIONS[0] for claim in observed},
        "random": route_random_budget(observed, reviews, seed + 40_000),
        "confidence": route_confidence_budget(observed, reviews),
        "impact": route_impact_budget(observed, reviews),
        "adaptive": adaptive,
    }
    # Per-method evaluation seeds match ``run_experiment.py``, so the sigma=0
    # rows reproduce the primary table exactly.
    evaluation_seeds = {
        "automation": seed + 10_000,
        "random": seed + 15_000,
        "confidence": seed + 20_000,
        "impact": seed + 25_000,
        "adaptive": seed + 30_000,
    }
    results: dict[str, dict[str, dict]] = {}
    for scale in scales:
        results[f"{scale:.1f}"] = {
            method: evaluate(
                truth,
                route,
                evaluation_seeds[method],
                reduction_scale=scale,
            )
            for method, route in routes.items()
        }
    predicted = [estimated_error_probability(claim) for claim in observed]
    outcomes = [claim.error for claim in truth]
    calibration = {
        "ece": calibration_error(predicted, outcomes),
        "mean_predicted": mean(predicted),
        "observed_error": sum(1.0 for item in outcomes if item) / len(outcomes),
    }
    return results, calibration


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--review-rate", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--sigmas", type=float, nargs="+", default=list(DEFAULT_SIGMAS))
    parser.add_argument("--scales", type=float, nargs="+", default=list(DEFAULT_SCALES))
    parser.add_argument("--output", type=Path, default=Path("results/robustness.csv"))
    parser.add_argument(
        "--calibration-output", type=Path, default=Path("results/calibration.csv")
    )
    args = parser.parse_args()

    scales = tuple(args.scales)
    rows: list[list[object]] = []
    calibration_rows: list[list[object]] = []
    for sigma in args.sigmas:
        trials = [
            one_trial(args.claims, args.review_rate, args.seed + index, sigma, scales)
            for index in range(args.trials)
        ]
        calibrations = [trial[1] for trial in trials]
        calibration_rows.append(
            [
                f"{sigma:.2f}",
                mean(item["ece"] for item in calibrations),
                stdev(item["ece"] for item in calibrations) if len(calibrations) > 1 else 0.0,
                mean(item["mean_predicted"] for item in calibrations),
                mean(item["observed_error"] for item in calibrations),
            ]
        )
        for scale in scales:
            if scale != 1.0 and sigma != 0.0:
                continue
            block = "signal_noise" if scale == 1.0 else "correction_rate"
            for method in trials[0][0][f"{scale:.1f}"]:
                for metric in TRACKED_METRICS:
                    values = [trial[0][f"{scale:.1f}"][method][metric] for trial in trials]
                    rows.append(
                        [
                            block,
                            f"{sigma:.2f}" if block == "signal_noise" else f"{scale:.1f}",
                            method,
                            metric,
                            mean(values),
                            stdev(values) if len(values) > 1 else 0.0,
                        ]
                    )
        print(f"sigma {sigma:.2f} done")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["block", "param", "method", "metric", "mean", "sd"])
        writer.writerows(rows)

    with args.calibration_output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["sigma", "ece", "ece_sd", "mean_predicted_error", "observed_error_rate"])
        writer.writerows(calibration_rows)

    for row in rows:
        if row[3] in ("residual_loss", "high_impact_error_rate"):
            print(f"{row[0]:16s} {row[1]:>5s} {row[2]:11s} {row[3]:24s} {row[4]:.4f} +- {row[5]:.4f}")
    for row in calibration_rows:
        print(f"ECE sigma={row[0]}: {row[1]:.4f} (predicted {row[3]:.3f} vs observed {row[4]:.3f})")


if __name__ == "__main__":
    main()
