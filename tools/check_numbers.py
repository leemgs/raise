#!/usr/bin/env python3
"""Cross-check every number printed in the paper's tables against the CSVs.

The manuscript must never carry a number that the released scripts do not
produce. This script locates each table by its caption label, parses the rows,
and compares every printed value with the CSV mean or standard deviation,
allowing only the rounding tolerance of the third decimal.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "paper" / "main.tex"
RESULTS = ROOT / "code" / "results"
TOL = 8e-4


def load(name: str, key_fields: tuple[str, ...]) -> dict[tuple[str, ...], dict[str, tuple[float, float]]]:
    table: dict[tuple[str, ...], dict[str, tuple[float, float]]] = {}
    with (RESULTS / name).open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[field] for field in key_fields)
            table.setdefault(key, {})[row["metric"]] = (float(row["mean"]), float(row["sd"]))
    return table


def numbers(cell: str) -> list[float]:
    cell = cell.replace("\\textbf{", "").replace("\\pm", " ").replace("$", "")
    cell = cell.replace("{", "").replace("}", "").replace("\\mbox", "")
    return [float(item) for item in re.findall(r"-?\.\d+", cell)]


def table_block(text: str, label: str) -> str:
    start = text.index("\\label{" + label + "}")
    end = text.find("\\end{tabular}", start)
    return text[start:end]


def row_cells(block: str, label: str) -> list[str] | None:
    pattern = re.compile(r"^\s*" + re.escape(label) + r"\s*&(.+?)\\\\", re.M)
    match = pattern.search(block)
    return [cell.strip() for cell in match.group(1).split("&")] if match else None


def main() -> None:
    text = TEX.read_text(encoding="utf-8")
    problems: list[str] = []
    counts: dict[str, int] = {}

    def compare(table: str, where: str, printed: list[float], expected: list[float]) -> None:
        counts[table] = counts.get(table, 0) + 1
        if len(printed) != len(expected):
            problems.append(f"{table} {where}: printed {printed} vs csv {expected}")
            return
        for got, want in zip(printed, expected):
            if abs(got - want) > TOL:
                problems.append(f"{table} {where}: printed {printed} vs csv {[round(v, 4) for v in expected]}")
                return

    names = {
        "Automation": "automation",
        "Random HITL": "random",
        "Confidence HITL": "confidence",
        "Impact HITL": "impact",
        "Risk-adaptive": "adaptive",
    }
    metrics = ("error_rate", "residual_loss", "high_impact_error_rate")

    for label, csv_name in (("tab:synthetic", "summary.csv"), ("tab:shift", "shifted_summary.csv")):
        block = table_block(text, label)
        source = load(csv_name, ("method",))
        for method_label, method in names.items():
            cells = row_cells(block, method_label)
            if cells is None:
                problems.append(f"{label}: missing row {method_label}")
                continue
            printed: list[float] = []
            expected: list[float] = []
            for metric, cell in zip(metrics, cells):
                mean, sd = source[(method,)][metric]
                printed.extend(numbers(cell))
                expected.extend([mean, sd])
            compare(label, method, printed, expected)

    # Table IV: paired differences (cells are parsed positionally, no regex)
    block = table_block(text, "tab:paired")
    with (RESULTS / "significance.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    parsed: list[list[float]] = []
    for line in block.splitlines():
        line = line.strip()
        if "&" not in line or not line.startswith(("\\multirow", "&")):
            continue
        line = line.rstrip("\\").rstrip()
        cells = [cell.strip() for cell in line.split("&")]
        if len(cells) != 5:
            continue
        relative = re.search(r"([+-]?\d+(?:\.\d+)?)", cells[4].replace("\\%", ""))
        values = numbers(cells[2]) + numbers(cells[3]) + ([float(relative.group(1))] if relative else [])
        parsed.append(values)
    if len(parsed) != len(rows):
        problems.append(f"Table IV: parsed {len(parsed)} rows, csv has {len(rows)}")
    for printed, row in zip(parsed, rows):
        counts["tab:paired"] = counts.get("tab:paired", 0) + 1
        expected = [
            float(row["mean_difference"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            float(row["relative_percent"]),
        ]
        tolerance = [TOL, TOL, TOL, 0.051]
        if len(printed) != 4 or any(
            abs(got - want) > limit for got, want, limit in zip(printed, expected, tolerance)
        ):
            problems.append(
                f"Table IV {row['comparison']} {row['metric']}: printed {printed} "
                f"vs csv {[round(value, 4) for value in expected]}"
            )

    # Table VI: risk-coverage
    block = table_block(text, "tab:coverage")
    coverage = load("coverage.csv", ("coverage", "method"))
    for line in re.findall(r"^(\d+)\\%\s*&([^\\\\]+)\\\\", block, re.M):
        level = f"{int(line[0]) / 100:.2f}"
        cells = [cell.strip() for cell in line[1].split("&")]
        printed = [numbers(cell)[0] for cell in cells]
        expected = [coverage[(level, method)]["residual_loss"][0] for method in ("random", "confidence", "impact", "adaptive")]
        compare("tab:coverage", f"coverage {level}", printed, expected)

    # Table VII: ablation
    block = table_block(text, "tab:ablation")
    ablation = load("ablation.csv", ("method",))
    for label, key in (("Full risk vector", "full"), ("$-$ evidence", "no_evidence"),
                       ("$-$ novelty", "no_novelty"), ("$-$ disagreement", "no_disagreement"),
                       ("$-$ impact/consequence", "no_impact")):
        cells = row_cells(block, label)
        if cells is None:
            problems.append(f"Table VII: missing row {label}")
            continue
        printed: list[float] = []
        expected: list[float] = []
        for metric, cell in zip(("residual_loss", "high_impact_error_rate"), cells):
            mean, sd = ablation[(key,)][metric]
            printed.extend(numbers(cell))
            expected.extend([mean, sd])
        compare("tab:ablation", key, printed, expected)

    # Table VIII: robustness
    block = table_block(text, "tab:robust")
    robustness = load("robustness.csv", ("block", "param", "method"))
    rows = [(rf"$\sigma={param}$", "signal_noise", param) for param in ("0.00", "0.05", "0.10", "0.15", "0.20", "0.30")]
    # k = 1.0 is the noise-free nominal condition, emitted in the signal_noise block
    rows += [(rf"$k={param}$", "correction_rate", param) for param in ("0.8", "0.6")]
    rows.append((r"$k=1.0$", "signal_noise", "0.00"))
    for label, block_key, param in rows:
        cells = row_cells(block, label)
        if cells is None:
            problems.append(f"Table VIII: missing row {label}")
            continue
        printed = [numbers(cell)[0] for cell in cells[:6]]
        expected = [robustness[(block_key, param, method)][metric][0]
                    for metric in ("residual_loss", "high_impact_error_rate")
                    for method in ("confidence", "impact", "adaptive")]
        compare("tab:robust", f"{block_key} {param}", printed, expected)

    # Table IX: error analysis
    block = table_block(text, "tab:errors")
    errors = load("error_analysis.csv", ("method",))
    for label, method in (("Random HITL", "random"), ("Confidence HITL", "confidence"),
                          ("Impact HITL", "impact"), ("Risk-adaptive", "adaptive")):
        cells = row_cells(block, label)
        if cells is None:
            problems.append(f"Table IX: missing row {label}")
            continue
        printed = [numbers(cell)[0] for cell in cells[:4]]
        expected = [errors[(method,)][metric][0] for metric in
                    ("catch_rate_high_impact", "review_precision", "loss_share_unreviewed", "loss_share_impact_high")]
        compare("tab:errors", method, printed, expected)

    print("cells checked per table:", dict(sorted(counts.items())))
    print(f"total cells: {sum(counts.values())}")
    print(f"mismatches: {len(problems)}")
    for item in problems:
        print("  ", item)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
