# Reproducing every number in the paper

Everything reported in `paper/main.tex` is produced by the scripts in `code/`.
Nothing is typed in by hand: if a table changes, the CSV changed first.

## 1. Environment

- Python 3.9+ (standard library only; no third-party packages)
- TeX Live / TinyTeX with `IEEEtran.cls`, `IEEEtran.bst`, `booktabs`,
  `tikz` (the copy of `IEEEtran.cls` used for the build is in `paper/`)
- Optional, for the layout audit: `pymupdf`

## 2. Tests

```bash
cd code
python3 -m unittest -v
```

19 tests: router behaviour, baseline budgets and determinism, the impact-only
ablation, the calibration metric, the correction-rate scale, the perturbation
helper, and the error breakdown.

## 3. Results

Run in any order; each writes into `code/results/`. Timings are for a single
core on the machine used for the submission build.

| Command | Output | Wall time |
| --- | --- | --- |
| `python3 run_experiment.py --output results/summary.csv` | Table III | ~21 s |
| `python3 run_experiment.py --shifted --output results/shifted_summary.csv` | Table V | ~21 s |
| `python3 run_coverage.py --output results/coverage.csv` | Table VI | ~130 s |
| `python3 run_ablation.py --output results/ablation.csv` | Table VII | ~135 s |
| `python3 run_ablation.py --shifted --output results/ablation_shifted.csv` | (shift ablation, not tabulated) | ~135 s |
| `python3 run_robustness.py --output results/robustness.csv --calibration-output results/calibration.csv` | Table VIII | ~115 s |
| `python3 run_error_analysis.py --output results/error_analysis.csv` | Table IX | ~19 s |
| `python3 run_significance.py --output results/significance.csv` | Table IV | ~21 s |

All scripts default to 1,000 claims, 30 seeds, a 20% review target, and base
seed `20260724`, so the committed CSVs regenerate byte-for-byte. That was
verified during the submission build with `diff` against a clean re-run.

## 4. Build the PDF

```bash
cd paper
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Expected: `main.pdf`, **10 pages**, 0 `Overfull \hbox`, 0 undefined citations or
references, 31 bibliography entries.

## 5. Audit the layout

```bash
python3 tools/check_layout.py paper/main.pdf --verbose
```

The script derives the body area and the column edges from the PDF itself and
checks every text block, vector drawing, and image against them: nothing may
cross a body margin, and body content must sit in one column or span the full
text width (full-width floats and centred title material excepted). Exit status
is non-zero on any violation. Expected result: `violations=0`.

## 6. Audit the numbers

```bash
python3 tools/check_numbers.py
```

Every cell of every table in `paper/main.tex` is compared with the CSV it came
from (means within the third-decimal rounding, paired differences within their
printed precision). Expected result: `total cells: 37`, `mismatches: 0`. If a
script is rerun with different parameters, this check fails until the manuscript
is updated — which is the point.

## 7. Audit the bibliography

```bash
python3 tools/check_dois.py      # Crossref DOI records + arXiv identifiers
python3 tools/verify_refs.py     # title search for the remaining candidates
```

Every entry in `paper/references.bib` was checked against Crossref or the arXiv
API during this revision; titles, authors, venue, year, volume/issue, pages, and
DOI were corrected where they disagreed (for example the Hanafi et al. workshop
paper is about *pattern* extraction, not information extraction, and the
SelectiveNet pages are 2151–2159).
