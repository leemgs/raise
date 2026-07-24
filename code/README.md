# Risk-Adaptive HITL Reference Experiment

This directory provides a dependency-free implementation of the paper's core
idea: choose claim-level human interventions by expected loss rather than by
model confidence alone. It backs every number reported in the paper's
evaluation section.

## Layout

| File | Purpose |
| --- | --- |
| `risk_adaptive_hitl.py` | Core routing: claims, actions, risk estimator, and the routing policies (risk-adaptive plus the random, confidence, and impact-aware baselines). `RiskConfig` parameterizes signal ablations. |
| `simulation.py` | Shared synthetic-claim generator, loss evaluation, aggregation, and CSV writer used by every experiment. |
| `run_experiment.py` | Primary matched-budget comparison of all methods. |
| `run_coverage.py` | Risk–coverage sweep across review budgets. |
| `run_ablation.py` | Signal ablation (removes one routing signal at a time). |
| `test_risk_adaptive_hitl.py` | Unit tests. |
| `results/` | Generated CSV outputs (see below). |

## Run

```bash
cd code
python3 -m unittest -v

# Primary comparison (in-distribution and shifted populations)
python3 run_experiment.py --output results/summary.csv
python3 run_experiment.py --shifted --output results/shifted_summary.csv

# Risk–coverage sweep
python3 run_coverage.py --output results/coverage.csv

# Signal ablation
python3 run_ablation.py --output results/ablation.csv
python3 run_ablation.py --shifted --output results/ablation_shifted.csv
```

The simulation generates claims with evidence support, impact, novelty,
disagreement, policy sensitivity, confidence, and a hidden error outcome. The
generator intentionally lets fluent but unsupported errors keep high confidence.
It compares:

- full automation;
- **random review** — a budget-matched lower bound with no selection signal;
- **confidence review** — lowest-confidence-first validation;
- **impact-aware review** — validate the highest-consequence claims;
- **risk-adaptive routing** among auto, validate, compare, adjudicate, and govern.

All budgeted methods are matched on the number of reviewed claims, so
differences reflect *which* claims are reviewed, not how many. Results report
mean and sample standard deviation over independent seeds.

The key empirical pattern is a Pareto one: confidence review minimizes
unweighted error, impact-aware review minimizes high-impact error, and the
composed risk-adaptive policy reaches the lowest residual loss overall while
staying within one standard error of the impact specialist on high-impact error.
The ablation attributes residual-loss reduction mainly to the evidence signal
and high-impact protection to the consequence signal.

This is a controlled synthetic experiment, not evidence of effectiveness on real
users or production data.

## Result files

| File | Contents |
| --- | --- |
| `results/summary.csv` | Primary comparison, in-distribution. |
| `results/shifted_summary.csv` | Primary comparison under novelty shift. |
| `results/coverage.csv` | Residual loss / high-impact error per method across coverage. |
| `results/ablation.csv` | Signal ablation, in-distribution. |
| `results/ablation_shifted.csv` | Signal ablation under novelty shift. |

## Reproducibility

Defaults use 1,000 claims, 30 trials, a 20% review target, and seed 20260724.
The code uses only Python's standard library and writes tidy CSV output.
