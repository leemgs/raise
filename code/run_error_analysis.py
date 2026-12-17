#!/usr/bin/env python3
"""Error analysis: where does residual risk survive, and why?

The aggregate loss tables say how much risk remains; this script says where it
comes from. For every policy it separates three sources of residual loss:

* errors on claims that were never reviewed (a selection failure),
* errors on claims that were reviewed but not fully corrected
  (a correction failure),
* the impact composition of the surviving loss (low, medium, high).

It also reports two review-efficiency measures: the *catch rate* on high-impact
errors (of all wrong high-impact claims, how many received human review) and
*review precision* (of all reviewed claims, how many were actually wrong).
"""

from __future__ import annotations

import argparse
import csv
import random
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
from simulation import generate_claims

METRICS = (
    "loss_share_unreviewed",
    "loss_share_uncorrected",
    "loss_share_impact_low",
    "loss_share_impact_mid",
    "loss_share_impact_high",
    "catch_rate_high_impact",
    "review_precision",
)


def consequence(claim) -> float:
    return 0.25 + 0.75 * claim.impact + 0.25 * claim.policy_sensitive


def breakdown(claims, routes, seed: int) -> dict[str, float]:
    rng = random.Random(seed)
    total_loss = 0.0
    unreviewed = 0.0
    uncorrected = 0.0
    low = mid = high = 0.0
    reviewed = 0
    reviewed_wrong = 0
    high_impact_wrong = 0
    high_impact_caught = 0
    for claim in claims:
        action = routes[claim.claim_id]
        reviewed_here = action.name != "auto"
        if reviewed_here:
            reviewed += 1
            if claim.error:
                reviewed_wrong += 1
        if claim.impact >= 0.7 and claim.error:
            high_impact_wrong += 1
            if reviewed_here:
                high_impact_caught += 1
        if not claim.error:
            continue
        survives = True if not reviewed_here else rng.random() > action.error_reduction
        if not survives:
            continue
        cost = consequence(claim)
        total_loss += cost
        if reviewed_here:
            uncorrected += cost
        else:
            unreviewed += cost
        if claim.impact < 0.5:
            low += cost
        elif claim.impact < 0.7:
            mid += cost
        else:
            high += cost
    scale = total_loss if total_loss else 1.0
    return {
        "loss_share_unreviewed": unreviewed / scale,
        "loss_share_uncorrected": uncorrected / scale,
        "loss_share_impact_low": low / scale,
        "loss_share_impact_mid": mid / scale,
        "loss_share_impact_high": high / scale,
        "catch_rate_high_impact": high_impact_caught / high_impact_wrong if high_impact_wrong else 1.0,
        "review_precision": reviewed_wrong / reviewed if reviewed else 0.0,
    }


def one_trial(count: int, review_rate: float, seed: int, shifted: bool) -> dict[str, dict]:
    claims = generate_claims(count, seed, shifted)
    target = round(count * review_rate)
    weight = tune_human_weight(claims, target)
    adaptive = route_risk_adaptive(claims, weight)
    reviews = sum(action.name != "auto" for action in adaptive.values())
    routes = {
        "automation": {claim.claim_id: ACTIONS[0] for claim in claims},
        "random": route_random_budget(claims, reviews, seed + 40_000),
        "confidence": route_confidence_budget(claims, reviews),
        "impact": route_impact_budget(claims, reviews),
        "adaptive": adaptive,
    }
    return {
        method: breakdown(claims, route, seed + 50_000 + index)
        for index, (method, route) in enumerate(routes.items())
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--review-rate", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--shifted", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("results/error_analysis.csv"))
    args = parser.parse_args()

    trials = [
        one_trial(args.claims, args.review_rate, args.seed + index, args.shifted)
        for index in range(args.trials)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["method", "metric", "mean", "sd"])
        for method in trials[0]:
            for metric in METRICS:
                values = [trial[method][metric] for trial in trials]
                writer.writerow(
                    [
                        method,
                        metric,
                        mean(values),
                        stdev(values) if len(values) > 1 else 0.0,
                    ]
                )
                print(f"{method:11s} {metric:26s} {mean(values):.4f} +- {stdev(values):.4f}")


if __name__ == "__main__":
    main()
