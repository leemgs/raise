#!/usr/bin/env python3
"""Risk--coverage sweep for risk-adaptive HITL.

Sweeps the human-review budget from light to heavy coverage and records the
residual loss and high-impact error rate of each routed policy at every
operating point. The output traces the risk--coverage curves discussed in the
evaluation: a stronger selective system drives residual risk down faster as
review coverage grows.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, stdev

from risk_adaptive_hitl import (
    route_confidence_budget,
    route_impact_budget,
    route_random_budget,
    route_risk_adaptive,
    tune_human_weight,
)
from simulation import evaluate, generate_claims

DEFAULT_COVERAGES = (0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50)
TRACKED_METRICS = ("residual_loss", "high_impact_error_rate", "error_rate")


def one_point(count: int, review_rate: float, seed: int, shifted: bool) -> dict[str, dict]:
    claims = generate_claims(count, seed, shifted)
    target = round(count * review_rate)
    weight = tune_human_weight(claims, target)
    adaptive = route_risk_adaptive(claims, weight)
    reviews = sum(action.name != "auto" for action in adaptive.values())
    return {
        "random": evaluate(claims, route_random_budget(claims, reviews, seed + 15_000), seed + 15_000),
        "confidence": evaluate(claims, route_confidence_budget(claims, reviews), seed + 20_000),
        "impact": evaluate(claims, route_impact_budget(claims, reviews), seed + 25_000),
        "adaptive": evaluate(claims, adaptive, seed + 30_000),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--shifted", action="store_true")
    parser.add_argument(
        "--coverages",
        type=float,
        nargs="+",
        default=list(DEFAULT_COVERAGES),
    )
    parser.add_argument("--output", type=Path, default=Path("results/coverage.csv"))
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["coverage", "method", "metric", "mean", "sd"])
        for coverage in args.coverages:
            points = [
                one_point(args.claims, coverage, args.seed + index, args.shifted)
                for index in range(args.trials)
            ]
            for method in points[0]:
                for metric in TRACKED_METRICS:
                    values = [point[method][metric] for point in points]
                    writer.writerow(
                        [
                            f"{coverage:.2f}",
                            method,
                            metric,
                            mean(values),
                            stdev(values) if len(values) > 1 else 0.0,
                        ]
                    )
            print(f"coverage {coverage:.2f} done")


if __name__ == "__main__":
    main()
