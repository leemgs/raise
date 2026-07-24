# Risk-Adaptive HITL Reference Experiment

This directory provides a dependency-free implementation of the paper's core
idea: choose claim-level human interventions by expected loss rather than by
model confidence alone.

## Run

```bash
cd code
python3 -m unittest -v
python3 run_experiment.py --output results/summary.csv
python3 run_experiment.py --shifted --output results/shifted_summary.csv
```

The simulation generates claims with evidence support, impact, novelty,
disagreement, policy sensitivity, confidence, and a hidden error outcome. It
compares:

- full automation;
- lowest-confidence-first validation;
- risk-adaptive routing among auto, validate, compare, adjudicate, and govern.

Confidence-only and risk-adaptive methods are matched on the number of reviewed
claims. Results report mean and sample standard deviation over independent
seeds. This is a controlled synthetic experiment, not evidence of effectiveness
on real users or production data.

## Reproducibility

Defaults use 1,000 claims, 30 trials, a 20% review target, and seed 20260724.
The code uses only Python's standard library and writes tidy CSV output.
