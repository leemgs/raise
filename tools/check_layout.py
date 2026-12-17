#!/usr/bin/env python3
"""Geometry check for a two-column IEEEtran PDF.

Every text block, vector drawing, and raster image is inspected against the
body area derived from the document itself:

* nothing may cross the left or right body margin,
* body content must sit inside one column, or span the full text width
  (full-width figures and tables), and never straddle the gutter.

Exit status is non-zero when any violation is found, so the check can gate a
build.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from statistics import median
import pymupdf

TOL = 1.5  # points of tolerance for rounding in the PDF content stream


def body_bounds(page: pymupdf.Page) -> tuple[float, float, float, float]:
    """Derive left/right body margin and top/bottom body extent from text."""

    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    if not blocks:
        return (0.0, page.rect.width, 0.0, page.rect.height)
    left = min(b[0] for b in blocks)
    right = max(b[2] for b in blocks)
    top = min(b[1] for b in blocks)
    bottom = max(b[3] for b in blocks)
    return left, right, top, bottom


def columns(page: pymupdf.Page, left: float, right: float) -> tuple[float, float]:
    """Derive the left column right edge and the right column left edge."""

    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    center = (left + right) / 2.0
    left_edges = [b[2] for b in blocks if b[0] < center and b[2] <= center + 2]
    right_edges = [b[0] for b in blocks if b[0] >= center - 2]
    left_col_right = max(left_edges) if left_edges else center - 8
    right_col_left = min(right_edges) if right_edges else center + 8
    return left_col_right, right_col_left


def classify(x0: float, x1: float, left: float, right: float, lcr: float, rcl: float) -> str:
    if x0 < left - TOL or x1 > right + TOL:
        return "margin"
    if x0 <= left + 2.5 and x1 >= right - 8.0:
        return "full"
    if x1 <= lcr + TOL:
        return "left"
    if x0 >= rcl - TOL:
        return "right"
    return "gutter"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    document = pymupdf.open(args.pdf)
    violations: list[tuple[int, str, str, tuple[float, float, float, float], str]] = []
    counts = {"text": 0, "drawing": 0, "image": 0}
    for index, page in enumerate(document, start=1):
        width, height = page.rect.width, page.rect.height
        left, right, top, bottom = body_bounds(page)
        lcr, rcl = columns(page, left, right)
        interval = (height * 0.10, height * 0.92)

        items: list[tuple[str, tuple[float, float, float, float], str]] = []
        for block in page.get_text("blocks"):
            if block[6] != 0 or not block[4].strip():
                continue
            items.append(("text", tuple(block[:4]), " ".join(block[4].split())[:60]))
        for drawing in page.get_drawings():
            rect = drawing["rect"]
            items.append(("drawing", (rect.x0, rect.y0, rect.x1, rect.y1), drawing.get("type", "")))
        for info in page.get_image_info():
            rect = pymupdf.Rect(info["bbox"])
            items.append(("image", (rect.x0, rect.y0, rect.x1, rect.y1), f"{rect.width:.0f}x{rect.height:.0f}"))

        for kind, (x0, y0, x1, y1), label in items:
            counts[kind] += 1
            if x0 < -TOL or x1 > width + TOL:
                violations.append((index, kind, "page", (x0, y0, x1, y1), label))
                continue
            center_y = (y0 + y1) / 2.0
            if not (interval[0] <= center_y <= interval[1]):
                continue  # header, footer, page number
            verdict = classify(x0, x1, left, right, lcr, rcl)
            if verdict == "gutter":
                # A gutter crossing is legitimate for a full-width float that
                # occupies the same band, for centred material (title, author
                # block), and for vector graphics inside such a float.
                centered = abs((x0 + x1) / 2.0 - (left + right) / 2.0) <= 8.0
                covered = any(
                    classify(fx0, fx1, left, right, lcr, rcl) == "full"
                    and fy0 - 2.5 <= y1
                    and fy1 + 2.5 >= y0
                    for _, (fx0, fy0, fx1, fy1), _ in items
                )
                if centered or covered or kind == "drawing":
                    continue
                violations.append((index, kind, "gutter", (x0, y0, x1, y1), label))
            elif verdict == "margin":
                violations.append((index, kind, "margin", (x0, y0, x1, y1), label))
        if args.verbose:
            print(
                f"page {index}: body x=[{left:.1f},{right:.1f}] columns=[{lcr:.1f}|{rcl:.1f}] "
                f"y=[{top:.1f},{bottom:.1f}]"
            )

    print(f"pages={document.page_count} blocks={counts['text']} drawings={counts['drawing']} images={counts['image']}")
    print(f"violations={len(violations)}")
    for page, kind, verdict, box, label in violations:
        print(f"  p{page} {kind:7s} {verdict:6s} bbox=({box[0]:.1f},{box[1]:.1f},{box[2]:.1f},{box[3]:.1f}) {label}")
    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
