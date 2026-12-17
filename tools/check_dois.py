#!/usr/bin/env python3
"""Check specific DOIs and arXiv identifiers before they enter the bibliography."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

DOIS = [
    "10.1145/3571730",
    "10.1145/3290605.3300233",
    "10.1006/ijhc.1999.0349",
    "10.1016/j.future.2022.05.014",
    "10.1007/s11704-024-40555-y",
    "10.1007/s10462-022-10246-w",
    "10.1109/3468.844354",
    "10.1518/001872097778543886",
    "10.1016/0005-1098(83)90046-8",
    "10.1518/hfes.46.1.50.30392",
    "10.1145/302979.303030",
    "10.1145/3411764.3445717",
    "10.1145/3449287",
    "10.1038/s41586-024-07421-0",
    "10.18653/v1/2023.emnlp-main.741",
    "10.18653/v1/2024.findings-acl.212",
    "10.1016/j.apergo.2015.09.013",
    "10.1609/aimag.v35i4.2513",
]

ARXIV_IDS = [
    "2207.05221",   # Kadavath et al.
    "2501.11840",   # Schroeder et al.
    "2310.17526",   # Khraisha et al.
    "2502.11767",   # Xia et al.
    "2309.11495",   # Dhuliawala et al.
    "2203.11171",   # Wang et al. self-consistency
    "1706.04599",   # Guo et al. calibration
    "1612.01474",   # Lakshminarayanan et al.
    "1710.08012",   # Madras et al.
    "1901.09192",   # SelectiveNet
    "2002.08054",   # Mozannar & Sontag
]


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "raise-ref-check/1.0 (mailto:leemgs@gmail.com)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    print("### DOI checks")
    for doi in DOIS:
        try:
            message = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
            print(
                json.dumps(
                    {
                        "doi": doi,
                        "title": (message.get("title") or [""])[0],
                        "container": (message.get("container-title") or [""])[0],
                        "volume": message.get("volume"),
                        "issue": message.get("issue"),
                        "page": message.get("page"),
                        "article_number": message.get("article-number"),
                        "year": (message.get("issued", {}).get("date-parts") or [[None]])[0][0],
                        "authors": [
                            f"{a.get('given','')} {a.get('family','')}".strip()
                            for a in message.get("author", [])[:10]
                        ],
                    },
                    ensure_ascii=False,
                )
            )
        except Exception as exc:
            print(f"!! {doi}: {exc}")

    print("\n### arXiv checks")
    url = "http://export.arxiv.org/api/query?id_list=" + ",".join(ARXIV_IDS) + "&max_results=20"
    request = urllib.request.Request(url, headers={"User-Agent": "raise-ref-check/1.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        text = response.read().decode("utf-8")
    import re

    for entry in re.findall(r"<entry>(.*?)</entry>", text, re.S):
        ident = re.search(r"<id>(.*?)</id>", entry)
        title = re.search(r"<title>(.*?)</title>", entry, re.S)
        published = re.search(r"<published>(.*?)</published>", entry)
        authors = re.findall(r"<name>(.*?)</name>", entry)
        print(
            json.dumps(
                {
                    "id": ident.group(1) if ident else None,
                    "title": " ".join(title.group(1).split()) if title else None,
                    "published": published.group(1) if published else None,
                    "authors": authors[:8],
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
