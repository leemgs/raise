#!/usr/bin/env python3
"""Reproducible synthetic evaluation of risk-adaptive HITL.

Compares five system configurations at a matched claim-review budget:
full automation, and four routed policies (random review, confidence-only
review, impact-aware review, and the proposed risk-adaptive router). The three
budgeted baselines and the router all review exactly the same number of claims,
so differences reflect *which* claims are reviewed rather than how many.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from risk_adaptive_hitl import (
    ACTIONS,
    route_confidence_budget,
    route_impact_budget,
    route_random_budget,
    route_risk_adaptive,
    tune_human_weight,
)
from simulation import aggregate, evaluate, generate_claims, write_summary_csv


def one_trial(count: int, review_rate: float, seed: int, shifted: bool) -> dict[str, dict]:
    claims = generate_claims(count, seed, shifted)
    target = round(count * review_rate)
    weight = tune_human_weight(claims, target)
    adaptive = route_risk_adaptive(claims, weight)
    actual_reviews = sum(action.name != "auto" for action in adaptive.values())
    confidence = route_confidence_budget(claims, actual_reviews)
    random_review = route_random_budget(claims, actual_reviews, seed + 40_000)
    impact = route_impact_budget(claims, actual_reviews)
    return {
        "automation": evaluate(claims, {c.claim_id: ACTIONS[0] for c in claims}, seed + 10_000),
        "random": evaluate(claims, random_review, seed + 15_000),
        "confidence": evaluate(claims, confidence, seed + 20_000),
        "impact": evaluate(claims, impact, seed + 25_000),
        "adaptive": evaluate(claims, adaptive, seed + 30_000),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--review-rate", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--shifted", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("results/summary.csv"))
    args = parser.parse_args()
    if not 0 < args.review_rate < 1:
        parser.error("--review-rate must be between 0 and 1")
    trials = [
        one_trial(args.claims, args.review_rate, args.seed + index, args.shifted)
        for index in range(args.trials)
    ]
    summary = aggregate(trials)
    write_summary_csv(args.output, summary)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
