# Rethinking HITL for LLM-Based Information Analysis

This repository accompanies a framework paper on **risk-adaptive human oversight**
for LLM-based information analysis. Instead of routing human attention by model
confidence alone, the work selects claim-level human interventions by **expected
loss**, accounting for evidence support, impact, novelty, disagreement, and policy
sensitivity.

**Submission target:** *IEEE Transactions on Human-Machine Systems* (THMS),
traditional (subscription) route, regular paper — no author-side publication fee
within the 10-page allowance. The selection record, fee evidence, and compliance
checklist are in [`JOURNAL_SELECTION.md`](JOURNAL_SELECTION.md); the remaining
author tasks are in [`REVIEWER_ACCEPT_TODO.md`](REVIEWER_ACCEPT_TODO.md).

## What is in the paper

- A claim-level risk vector that separates evidence weakness, consequence,
  novelty, policy sensitivity, and disagreement.
- Heterogeneous intervention selection across five human roles (label, validate,
  compare, adjudicate, govern) as budget-constrained expected-loss routing,
  positioned against types-and-levels-of-automation, selective prediction,
  learning-to-defer, cost-sensitive learning, and active-learning HITL.
- A controlled, matched-review-budget mechanism study: primary comparison,
  paired effect sizes with 95% intervals, distribution shift, risk–coverage
  sweep, signal ablation, robustness to noisy signals and misspecified
  correction rates, an error analysis separating selection from correction
  failures, and a calibration check of the risk estimate itself.
- Explicit threats to validity and the confirmatory human-subjects protocol the
  study does not replace.

## `./code`

A dependency-free (Python standard library only) reference implementation and
the controlled synthetic experiments behind every table.

- `risk_adaptive_hitl.py` — risk-adaptive routing, baselines, ablation configs.
- `simulation.py` — claim generator, loss evaluation, calibration error.
- `run_experiment.py` — primary matched-budget comparison (in-distribution and
  shifted).
- `run_coverage.py` — risk–coverage sweep across review budgets.
- `run_ablation.py` — signal ablation, one routing signal removed at a time.
- `run_robustness.py` — signal-noise and correction-rate perturbations, plus
  expected calibration error per noise level.
- `run_error_analysis.py` — where residual risk survives: catch rate, review
  precision, selection versus correction failures.
- `run_significance.py` — paired differences with 95% confidence intervals.
- `test_risk_adaptive_hitl.py`, `test_analysis.py` — 19 unit tests.
- `results/` — generated aggregates used by the paper.

```bash
cd code
python3 -m unittest -v
python3 run_experiment.py --output results/summary.csv
python3 run_experiment.py --shifted --output results/shifted_summary.csv
python3 run_coverage.py --output results/coverage.csv
python3 run_ablation.py --output results/ablation.csv
python3 run_ablation.py --shifted --output results/ablation_shifted.csv
python3 run_robustness.py --output results/robustness.csv \
    --calibration-output results/calibration.csv
python3 run_error_analysis.py --output results/error_analysis.csv
python3 run_significance.py --output results/significance.csv
```

This is a controlled synthetic experiment, not evidence of effectiveness on real
users or production data. The paper says so in the abstract, in
Section VII-A, and at length in Section VIII.

## `./paper`

LaTeX source and compiled preview, in IEEE Transactions (journal) format.

- `main.tex` — the paper (10 pages, 7 tables, 1 figure).
- `references.bib` — 31 references, every entry verified against Crossref or
  arXiv during this revision.
- `IEEEtran.cls` — IEEE LaTeX class file.
- `main.pdf` — compiled preview.

```bash
cd paper
pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

## `./tools`

- `check_layout.py` — geometry audit of the built PDF (margins, column edges,
  gutter crossings); must report `violations=0`.
- `check_numbers.py` — cross-checks every table cell in the manuscript against
  the CSV that produced it; must report `mismatches: 0`.
- `check_dois.py`, `verify_refs.py` — bibliography verification against
  Crossref and arXiv.

See [`REPRODUCE.md`](REPRODUCE.md) for the full reproduction and audit procedure.
