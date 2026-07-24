#!/usr/bin/env python3
"""Signal-ablation study for the risk-adaptive router.

Removes one routing signal at a time (evidence weakness, novelty, disagreement,
or impact/consequence) while holding the review budget fixed, then measures how
much residual loss and high-impact error each signal was contributing. Every
variant is re-tuned to the same claim-review count, so the deltas isolate the
value of the ablated signal rather than a change in review effort.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from risk_adaptive_hitl import ablation_configs, route_risk_adaptive, tune_human_weight
from simulation import aggregate, evaluate, generate_claims, write_summary_csv


def one_trial(count: int, review_rate: float, seed: int, shifted: bool) -> dict[str, dict]:
    claims = generate_claims(count, seed, shifted)
    target = round(count * review_rate)
    results: dict[str, dict] = {}
    for name, config in ablation_configs().items():
        weight = tune_human_weight(claims, target, config)
        routes = route_risk_adaptive(claims, weight, config)
        results[name] = evaluate(claims, routes, seed + 30_000)
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=int, default=1000)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--review-rate", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=20260724)
    parser.add_argument("--shifted", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("results/ablation.csv"))
    args = parser.parse_args()
    if not 0 < args.review_rate < 1:
        parser.error("--review-rate must be between 0 and 1")
    trials = [
        one_trial(args.claims, args.review_rate, args.seed + index, args.shifted)
        for index in range(args.trials)
    ]
    summary = aggregate(trials)
    write_summary_csv(args.output, summary)
    for name, metrics in summary.items():
        print(
            f"{name:16s} residual_loss={metrics['residual_loss']['mean']:.4f} "
            f"high_impact={metrics['high_impact_error_rate']['mean']:.4f}"
        )


if __name__ == "__main__":
    main()
