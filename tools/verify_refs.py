#!/usr/bin/env python3
"""Verify candidate references against the Crossref REST API.

Prints the best match for each query so that only metadata that actually
exists is used in the bibliography.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request

QUERIES = [
    ("parasuraman2000model", "A model for types and levels of automation: issues in interaction design"),
    ("parasuraman1997humans", "Humans and automation: use, misuse, disuse, abuse"),
    ("bainbridge1983ironies", "Ironies of automation"),
    ("lee2004trust", "Trust in automation: designing for appropriate reliance"),
    ("horvitz1999principles", "Principles of mixed-initiative user interfaces"),
    ("amershi2019guidelines", "Guidelines for human-AI interaction"),
    ("bansal2021whole", "Does the whole exceed its parts? The effect of AI explanations on complementary team performance"),
    ("bucinca2021trust", "To trust or to think: cognitive forcing functions can reduce overreliance on AI in AI-assisted decision-making"),
    ("guo2017calibration", "On calibration of modern neural networks"),
    ("kadavath2022language", "Language models (mostly) know what they know"),
    ("farquhar2024detecting", "Detecting hallucinations in large language models using semantic entropy"),
    ("min2023factscore", "FActScore: fine-grained atomic evaluation of factual precision in long form text generation"),
    ("dhuliawala2024chain", "Chain-of-verification reduces hallucination in large language models"),
    ("wang2023selfconsistency", "Self-consistency improves chain of thought reasoning in language models"),
    ("lakshminarayanan2017simple", "Simple and scalable predictive uncertainty estimation using deep ensembles"),
    ("madras2018predict", "Predict responsibly: improving fairness and accuracy by learning to defer to an expert"),
    ("wu2022survey", "A survey of human-in-the-loop for machine learning"),
    ("mosqueira2023human", "Human-in-the-loop machine learning: a state of the art"),
    ("geifman2019selectivenet", "SelectiveNet: a deep neural network with an integrated reject option"),
    ("amershi2014power", "Power to the people: the role of humans in interactive machine learning"),
    ("skitka2000accountability", "Accountability and automation bias"),
    ("vagia2016literature", "A literature review on the levels of automation during the years. What are the different taxonomies that have been proposed?"),
    ("ji2023survey", "Survey of hallucination in natural language generation"),
    ("xu2024survey", "Large language models for generative information extraction: a survey"),
    ("geifman2017selective", "Selective classification for deep neural networks"),
    ("mozannar2020consistent", "Consistent estimators for learning to defer to an expert"),
    ("elkan2001foundations", "The foundations of cost-sensitive learning"),
    ("xia2025active", "A survey of LLM-based active learning"),
    ("khraisha2023systematic", "Can large language models replace humans in the systematic review process"),
    ("schroeder2025aide", "Large language models with human-in-the-loop validation for systematic review data extraction"),
    ("hanafi2022comparative", "A comparative analysis between human-in-the-loop systems and large language models for information extraction"),
]


def lookup(query: str) -> dict:
    params = urllib.parse.urlencode(
        {"query.bibliographic": query, "rows": "3", "select": "DOI,title,author,container-title,volume,issue,page,issued,type,publisher,event"}
    )
    url = "https://api.crossref.org/works?" + params
    request = urllib.request.Request(url, headers={"User-Agent": "raise-ref-check/1.0 (mailto:leemgs@gmail.com)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    results = {}
    for key, query in QUERIES:
        try:
            payload = lookup(query)
            items = payload["message"]["items"]
        except Exception as exc:  # pragma: no cover - network diagnostics
            print(f"!! {key}: {exc}", file=sys.stderr)
            results[key] = {"error": str(exc)}
            time.sleep(1)
            continue
        entry = []
        for item in items:
            authors = []
            for author in item.get("author", [])[:8]:
                given = author.get("given", "")
                family = author.get("family", "")
                authors.append(f"{given} {family}".strip())
            entry.append(
                {
                    "doi": item.get("DOI"),
                    "title": (item.get("title") or [""])[0],
                    "container": (item.get("container-title") or [""])[0],
                    "volume": item.get("volume"),
                    "issue": item.get("issue"),
                    "page": item.get("page"),
                    "year": (item.get("issued", {}).get("date-parts") or [[None]])[0][0],
                    "type": item.get("type"),
                    "publisher": item.get("publisher"),
                    "authors": authors,
                }
            )
        results[key] = entry
        print(f"== {key} :: {query}")
        for candidate in entry:
            print(json.dumps(candidate, ensure_ascii=False))
        print()
        time.sleep(0.4)
    with open("tools/ref_lookup.json", "w", encoding="utf-8") as stream:
        json.dump(results, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
