# RAISE — Rethinking Human-in-the-Loop for LLM-Based Information Analysis

This repository accompanies a framework/position paper on **risk-adaptive human
oversight** for LLM-based information analysis. Instead of routing human
attention by model confidence alone, the work proposes selecting claim-level
human interventions by **expected loss** — accounting for evidence support,
impact, novelty, disagreement, and policy sensitivity.

The repository is organized into two folders:

## `./code`
A dependency-free (Python standard library only) reference implementation and
controlled synthetic experiment for the paper's core idea.

- `risk_adaptive_hitl.py` — the risk-adaptive routing mechanism.
- `run_experiment.py` — runs the simulation and writes tidy CSV output.
- `test_risk_adaptive_hitl.py` — unit tests.
- `results/` — generated aggregate results (`summary.csv`, `shifted_summary.csv`).

It compares full automation, lowest-confidence-first validation, and
risk-adaptive routing (auto / validate / compare / adjudicate / govern), with
confidence-only and risk-adaptive methods matched on the number of reviewed
claims. Results report mean and sample standard deviation over independent
seeds. This is a controlled synthetic experiment, not evidence of effectiveness
on real users or production data.

```bash
cd code
python3 -m unittest -v
python3 run_experiment.py --output results/summary.csv
python3 run_experiment.py --shifted --output results/shifted_summary.csv
```

See [`code/README.md`](code/README.md) for details.

## `./paper`
The LaTeX source and compiled preview of the paper, in IEEEtran conference
format.

- `main.tex` — paper draft.
- `references.bib` — BibTeX references.
- `IEEEtran.cls` — IEEE LaTeX class file.
- `main.pdf` — compiled preview.

The paper is written as a framework/position paper and does not fabricate
experimental results; the aggregate results it cites are produced by the code in
`./code`.

```bash
cd paper
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

See [`paper/README.md`](paper/README.md) for details.
