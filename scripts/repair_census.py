"""Repair/flag census from storage/omnicast.db (audit finding F-10).

Writes review/phase1/repair_census.json: per job group (FLEURS dev batch, LibriSpeech-Long dev-clean),
automatic vs manual repair actions, accepted/rolled back, and defect-flag counts per detector on the
initial (v1) quality reports. storage/ is not in git, so the DB's SHA-256 is recorded for auditability.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "storage/omnicast.db"
OUT = ROOT / "review/phase1/repair_census.json"
MANUAL_ACTIONS = {"USER_EDIT_REGEN"}
MANUAL_REASONS = {"manual_review_trigger"}
DETECTORS = {"content": "D1 round-trip CER", "timing": "D2 duration ratio", "acoustic": "D3 acoustic", "translation": "D4 empty translation"}


def census() -> dict:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    groups = {"fleurs_dev_batch": "fleurs_val_%", "librispeech_long_dev_clean": "lsl_dev_%"}
    out = {"source": str(DB.relative_to(ROOT)), "db_sha256": hashlib.sha256(DB.read_bytes()).hexdigest(), "groups": {}}
    for name, like in groups.items():
        jobs = [r["id"] for r in con.execute("SELECT id FROM projects WHERE id LIKE ? ORDER BY id", (like,))]
        segs = con.execute("SELECT COUNT(*) FROM segments WHERE project_id LIKE ?", (like,)).fetchone()[0]
        flags = collections.Counter()
        flagged_segments = 0
        for r in con.execute("SELECT flags_json FROM quality_reports WHERE project_id LIKE ? AND version = 1", (like,)):
            f = json.loads(r["flags_json"])
            flagged_segments += bool(f)
            flags.update(f)
        acts = [dict(r) for r in con.execute(
            "SELECT id, project_id, segment_idx, action, reason, accepted, before_json, after_json, created_utc "
            "FROM repair_actions WHERE project_id LIKE ? ORDER BY id", (like,))]
        auto = [a for a in acts if a["action"] not in MANUAL_ACTIONS and a["reason"] not in MANUAL_REASONS
                and a["action"] != "HUMAN_REVIEW"]
        manual = [a for a in acts if a not in auto and a["action"] != "HUMAN_REVIEW"]
        out["groups"][name] = {
            "jobs": len(jobs), "segments": segs, "v1_flagged_segments": flagged_segments,
            "v1_flags_per_detector": {DETECTORS[k]: flags.get(k, 0) for k in DETECTORS},
            "automatic_repairs": len(auto), "automatic_repairs_accepted": sum(a["accepted"] for a in auto),
            "automatic_rollbacks": sum(not a["accepted"] for a in auto),
            "manual_actions": len(manual), "manual_actions_accepted": sum(a["accepted"] for a in manual),
            "manual_rollbacks": sum(not a["accepted"] for a in manual),
            "automatic_repair_records": [
                {"repair_action_id": a["id"], "job": a["project_id"], "segment": a["segment_idx"], "action": a["action"],
                 "accepted": bool(a["accepted"]), "before_cer": json.loads(a["before_json"]).get("cer"),
                 "after_cer": json.loads(a["after_json"]).get("cer")} for a in auto],
        }
    return out


def main() -> None:
    c = census()
    OUT.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(c, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
