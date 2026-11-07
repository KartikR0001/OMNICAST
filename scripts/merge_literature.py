"""Merge per-stream literature CSVs into research/literature_review.csv.

Deduplicates on normalised title; keeps the first row and records every stream
that found the paper. No content is generated here — rows are copied verbatim.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "research/literature_review/raw"
STREAMS = ["stream1_longform", "stream2_dubbing_s2st", "stream3_quality_eval", "stream4_adaptive_repair"]

def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())

rows, seen = [], {}
for s in STREAMS:
    with open(RAW / f"{s}.csv", newline="") as f:
        for r in csv.DictReader(f):
            k = norm(r["paper_title"])
            if k in seen:
                seen[k]["source_streams"] += ";" + s
                continue
            r["source_streams"] = s
            seen[k] = r
            rows.append(r)

fields = list(rows[0].keys())
with open(ROOT / "research/literature_review.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader(); w.writerows(rows)

from collections import Counter

print("unique papers:", len(rows))
print("verification:", Counter(r["verification_status"] for r in rows))
print("peer_reviewed:", Counter(r["peer_reviewed"] for r in rows))
print("overlap:", Counter(r["overlap"] for r in rows))
print("multi-stream:", sum(";" in r["source_streams"] for r in rows))
