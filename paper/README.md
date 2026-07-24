# Rethinking HITL for LLM-Based Information Analysis

## Recommended title
**Rethinking Human-in-the-Loop for LLM-Based Information Analysis: Risk-Adaptive Oversight, Selective Verification, and Continuous Learning**

## Alternative titles
1. Beyond Confidence Thresholds: Risk-Adaptive Human Oversight for LLM-Based Information Analysis
2. From Exception Handling to Risk Governance: A Human-in-the-Loop Framework for LLM Information Analysis
3. Selective Human Oversight for Reliable LLM-Based Information Analysis

## Files
- `main.tex`: IEEEtran conference-format paper draft
- `references.bib`: BibTeX references
- `IEEEtran.cls`: IEEE LaTeX class file
- `main.pdf`: compiled preview

## Build
```bash
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

## Notes
- The paper is written as a framework/position paper and does not fabricate experimental results.
- `../code/` contains the executable synthetic mechanism test and generated
  aggregate results cited by the paper.
- Replace the placeholder author email before submission.
- For an IEEE journal submission, change `\documentclass[conference]{IEEEtran}` to `\documentclass[journal]{IEEEtran}` and adapt the author block.
