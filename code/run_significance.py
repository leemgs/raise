#!/usr/bin/env python3
"""Paired effect sizes and 95% confidence intervals for the primary comparison.

The paper reports means over 30 independent seeds. Because every method is
scored on the same generated claim population within a seed, the honest
uncertainty statement is a *paired* one: the per-seed difference between two
methods. This script reports the mean paired difference with a two-sided 95%
confidence interval using the t distribution (29 degrees of freedom) and the
corresponding relative reduction.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from statistics import mean, stdev

from risk_adaptive_hitl import (
    ACTIONS,
    route_confidence_budget,
    route_impact_budget,
    route_random_budget,
    route_risk_adaptive,
    tune_human_weight,
)
from simulation import evaluate, generate_claims

T_CRIT_95_DF29 = 2.045
METRICS = ("residual_loss", "high_impact_error_rate", "error_rate")
COMPARISONS = (
    ("adaptive", "confidence"),
    ("adaptive", "impact"),
    ("adaptive", "random"),
)


def one_trial(count: int, review_rate: float, seed: int, shifted: bool) -> dict[str, dict]:
    claims = generate_claims(count, seed, shifted)
    target = round(count * review_rate)
    weight = tune_human_weight(claims, target)
    adaptive = route_risk_adaptive(claims, weight)
    reviews = sum(action.name != "auto" for action in adaptive.values())
    return {
        "automation": evaluate(claims, {c.claim_id: ACTIONS[0] for c in claims}, seed + 10_000),
        "random": evaluate(claims, route_random_budget(claims, reviews, seed + 15_000), seed + 15_000),
        "confidence": evaluate(claims, route_confidence_budget(claims, reviews), seed + 20_000),
        "impact": evaluate(claims, route_impact_budget(claims, reviews), seed + 25_000),
        "adaptive": evaluate(claims, adaptive, seed + 30_000),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--review-rate", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--shifted", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("results/significance.csv"))
    args = parser.parse_args()

    trials = [
        one_trial(args.claims, args.review_rate, args.seed + index, args.shifted)
        for index in range(args.trials)
    ]
    rows = []
    for better, worse in COMPARISONS:
        for metric in METRICS:
            differences = [
                trial[better][metric] - trial[worse][metric] for trial in trials
            ]
            center = mean(differences)
            spread = stdev(differences)
            half_width = T_CRIT_95_DF29 * spread / math.sqrt(len(differences))
            baseline = mean(trial[worse][metric] for trial in trials)
            relative = 100.0 * center / baseline if baseline else 0.0
            rows.append(
                [
                    f"{better}_vs_{worse}",
                    metric,
                    center,
                    center - half_width,
                    center + half_width,
                    relative,
                ]
            )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            ["comparison", "metric", "mean_difference", "ci95_low", "ci95_high", "relative_percent"]
        )
        writer.writerows(rows)

    for row in rows:
        print(
            f"{row[0]:22s} {row[1]:24s} diff={row[2]:+.4f} "
            f"CI95=[{row[3]:+.4f}, {row[4]:+.4f}] rel={row[5]:+.1f}%"
        )


if __name__ == "__main__":
    main()
