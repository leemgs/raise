# Risk-Adaptive HITL Reference Experiment

This directory provides a dependency-free implementation of the paper's core
idea: choose claim-level human interventions by expected loss rather than by
model confidence alone. It backs every number reported in the paper's
evaluation section.

## Layout

| File | Purpose |
| --- | --- |
| `risk_adaptive_hitl.py` | Core routing: claims, actions, risk estimator, and the routing policies (risk-adaptive plus the random, confidence, and impact-aware baselines). `RiskConfig` parameterizes signal ablations. |
| `simulation.py` | Shared synthetic-claim generator, loss evaluation (including a scaled correction rate), expected calibration error, aggregation, and CSV writer. |
| `run_experiment.py` | Primary matched-budget comparison of all methods, in-distribution and shifted. |
| `run_coverage.py` | Risk–coverage sweep across review budgets. |
| `run_ablation.py` | Signal ablation (removes one routing signal at a time). |
| `run_robustness.py` | Signal-noise sweep and correction-rate misspecification, plus the calibration error of the risk estimate at each noise level. |
| `run_error_analysis.py` | Decomposes residual loss into selection versus correction failures; reports catch rate on high-impact errors and review precision. |
| `run_significance.py` | Paired per-seed differences with 95% confidence intervals. |
| `test_risk_adaptive_hitl.py`, `test_analysis.py` | Unit tests (19 total). |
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

# Perturbation studies and calibration
python3 run_robustness.py --output results/robustness.csv \
    --calibration-output results/calibration.csv

# Error analysis and paired significance
python3 run_error_analysis.py --output results/error_analysis.csv
python3 run_significance.py --output results/significance.csv
```

The simulation generates claims with evidence support, impact, novelty,
disagreement, policy sensitivity, confidence, and a hidden error outcome. The
generator intentionally lets fluent but unsupported errors keep high confidence,
and makes the error probability increase with evidence weakness, novelty,
disagreement, and policy sensitivity — an alignment with the router's signals
that the paper states as its main threat to validity. It compares:

- full automation;
- **random review** — a budget-matched lower bound with no selection signal;
- **confidence review** — lowest-confidence-first validation;
- **impact-aware review** — validate the highest-consequence claims;
- **risk-adaptive routing** among auto, validate, compare, adjudicate, and govern.

All budgeted methods are matched on the number of reviewed claims, so
differences reflect *which* claims are reviewed, not how many. Results report
mean and sample standard deviation over independent seeds.

The empirical pattern is a Pareto one: confidence review minimizes unweighted
error, impact-aware review minimizes high-impact error, and the composed
risk-adaptive policy reaches the lowest residual loss overall while matching the
impact specialist on high-impact error to within a paired confidence interval
that includes zero.

## Result files

| File | Contents |
| --- | --- |
| `results/summary.csv` | Primary comparison, in-distribution (Table III). |
| `results/shifted_summary.csv` | Primary comparison under novelty shift (Table V). |
| `results/coverage.csv` | Residual loss / high-impact error per method across coverage (Table VI). |
| `results/ablation.csv` | Signal ablation, in-distribution (Table VII). |
| `results/ablation_shifted.csv` | Signal ablation under novelty shift (not tabulated). |
| `results/robustness.csv` | Signal-noise and correction-rate perturbation results (Table VIII). |
| `results/calibration.csv` | Expected calibration error of the risk estimate per noise level (§VII-I). |
| `results/error_analysis.csv` | Catch rate, review precision, loss composition (Table IX). |
| `results/significance.csv` | Paired differences and 95% intervals (Table IV). |

## Reproducibility

Defaults use 1,000 claims, 30 trials, a 20% review target, and seed 20260724.
The code uses only Python's standard library, writes tidy CSV output, and has
no stochastic dependence on machine state: re-running a script reproduces the
committed CSV byte for byte.

This is a controlled synthetic experiment, not evidence of effectiveness on real
users or production data.
