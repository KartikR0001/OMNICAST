"""Count literature_review.csv rows by peer-review status (audit finding F-04).

Writes research/literature_counts.json; the report/slides take their paper counts ONLY from it.
"""
from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "research/literature_review.csv"
OUT = ROOT / "research/literature_counts.json"


def counts() -> dict:
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    pr = collections.Counter(r["peer_reviewed"].strip().lower() for r in rows)
    src = collections.Counter(r["source_streams"] for r in rows)
    return {
        "source": str(SRC.relative_to(ROOT)),
        "total": len(rows),
        "peer_reviewed": pr.get("yes", 0),
        "preprint": pr.get("preprint", 0),
        "unknown": len(rows) - pr.get("yes", 0) - pr.get("preprint", 0),
        "guide_provided": src.get("guide_provided_papers", 0),
        "from_streams": len(rows) - src.get("guide_provided_papers", 0),
    }


def main() -> None:
    c = counts()
    OUT.write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")
    print(f"[OK] {OUT.relative_to(ROOT)}: {c}")


if __name__ == "__main__":
    main()
