"""Controlled-perturbation repair demo (Phase-1 finish F5) — controlled perturbation, not natural defects.

Pre-declared in RESEARCH_LOG.md ("F5 pre-declaration") before any run. Production code is unchanged: the demo
wraps the TTS model returned by the registry so that, for the pre-selected segments only, the freshly synthesised
v1 audio is replaced by a perturbed copy before Module-2 sees it. Repair candidates (v2, v3) are never perturbed.

  Perturbations (applied to the v1 TTS waveform):
    truncate_50   keep the first 50% of the samples
    clip_plus12db multiply by 10**(12/20) and hard-clip to [-1, 1]
    silence       replace every sample with 0.0 (same length)

  Selection (seed SEED): 5 clips = random.Random(SEED).sample(sorted FLEURS dev flores_ids in phase1_dev.csv, 5);
  languages hi and fr; a pre-pass segments each clip once (Module-1 ASR + Cut & Merge, language-independent);
  pool = every (clip, lang, segment) ; k = ceil(0.30 * |pool|) chosen by random.Random(SEED).shuffle(pool)[:k];
  types assigned round-robin in the order above along the shuffled order. The plan is written before any job runs.

  Labels: a side table `segment_labels(project_id, segment_idx, data_class, perturbation, seed)` in the demo
  database marks perturbed segments data_class = PERTURBED and all others REAL. The demo uses its own storage root
  (storage/perturbation_demo/<run_id>/), so storage/omnicast.db and the natural-defect census are untouched.

Output: experiments/runs/<UTC>_perturbation/{config.json, environment.json, plan.json, segments.csv, metrics.json}

  .venv/bin/python experiments/pilot/perturbation_demo.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import random
import sqlite3
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ai.registry import ModelRegistry
from app.db import db_conn, init_db
from app.worker import create_project_from_file, run_pipeline_job
from experiments.runlog import _git_tree
from pipeline.segmenter import segment_and_transcribe

SEED = 20261107
N_CLIPS = 5
LANGS = ("hi", "fr")
FRACTION = 0.30
TYPES = ("truncate_50", "clip_plus12db", "silence")
EXPECTED = {  # pre-declared: detector(s) expected to fire, and the Policy v0 action
    "truncate_50": {"detectors": ["content"], "may_also": ["timing"], "action": "REGENERATE_TTS"},
    "clip_plus12db": {"detectors": ["acoustic"], "may_also": ["content"], "action": "REGENERATE_TTS"},
    "silence": {"detectors": ["acoustic", "content"], "may_also": [], "action": "REGENERATE_TTS"},
}
MANIFEST = ROOT / "datasets/manifests/phase1_dev.csv"


def perturb(x: np.ndarray, kind: str) -> np.ndarray:
    if kind == "truncate_50":
        return x[: len(x) // 2]
    if kind == "clip_plus12db":
        return np.clip(x * (10.0 ** (12.0 / 20.0)), -1.0, 1.0).astype(np.float32)
    if kind == "silence":
        return np.zeros_like(x)
    raise ValueError(kind)


class PerturbingTTS:
    """Delegates to the real TTS; for planned (project, segment) pairs, writes a perturbed v1 file."""

    def __init__(self, real, plan: dict[tuple[str, int], str]):
        self.real, self.plan, self.project = real, plan, None
        self.applied: list[dict] = []

    def synthesize(self, text, language, prompt_wav=None, out_wav="out.wav", seed=0, **kw):
        name = Path(out_wav).name
        key = None
        if name.endswith("_v1.wav") and self.project is not None:
            key = (self.project, int(name.split("_")[1]))
        if key is None or key not in self.plan:
            return self.real.synthesize(text, language, prompt_wav, out_wav, seed=seed, **kw)
        with tempfile.TemporaryDirectory() as td:
            tmp = str(Path(td) / name)
            res = self.real.synthesize(text, language, prompt_wav, tmp, seed=seed, **kw)
            x, sr = sf.read(tmp, dtype="float32")
            y = perturb(x, self.plan[key])
            sf.write(out_wav, y, sr, subtype="FLOAT")
        self.applied.append({"project_id": key[0], "segment_idx": key[1], "perturbation": self.plan[key],
                             "samples_before": len(x), "samples_after": len(y), "sr": int(sr),
                             "peak_before": round(float(np.max(np.abs(x))), 4) if len(x) else None})
        return res

    def __getattr__(self, item):
        return getattr(self.real, item)


class PerturbRegistry(ModelRegistry):
    def __init__(self, plan):
        super().__init__()
        self.plan = plan
        self.wrapper: PerturbingTTS | None = None

    def get_tts(self, provider=None):
        real = super().get_tts(provider)
        if self.wrapper is None or self.wrapper.real is not real:
            self.wrapper = PerturbingTTS(real, self.plan)
        return self.wrapper


def main() -> int:
    rid = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "_perturbation"
    run_dir = ROOT / "experiments/runs" / rid
    run_dir.mkdir(parents=True, exist_ok=False)
    storage = ROOT / "storage/perturbation_demo" / rid
    init_db(storage)
    code = _git_tree()

    rows = {r["flores_id"]: r for r in csv.DictReader(MANIFEST.open(encoding="utf-8"))}
    assert all(r["source_split"] == "validation" for r in rows.values()), "dev manifest must be validation only"
    clips = random.Random(SEED).sample(sorted(rows), N_CLIPS)
    config = {"script": "experiments/pilot/perturbation_demo.py", "label": "controlled perturbation, not natural defects",
              "seed": SEED, "clips": clips, "langs": list(LANGS), "fraction": FRACTION, "types": list(TYPES),
              "expected": EXPECTED, "storage": str(storage.relative_to(ROOT)), "split": "FLEURS validation (dev)"}
    (run_dir / "config.json").write_text(json.dumps(config, indent=2))
    (run_dir / "environment.json").write_text(json.dumps({"run_id": rid, "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                                                          "python": sys.version, "platform": platform.platform(), "code": code}, indent=2))

    # pre-pass: segment each clip once (ASR is language-independent) to build the pool
    reg = PerturbRegistry(plan={})
    n_segs = {}
    for fid in clips:
        x, sr = sf.read(ROOT / rows[fid]["wav_path"], dtype="float32")
        with tempfile.TemporaryDirectory() as td:
            n_segs[fid] = len(segment_and_transcribe(x, reg.get_asr(), td, sr=sr, language="en"))
    pool = [(fid, lang, i) for fid in clips for lang in LANGS for i in range(n_segs[fid])]
    order = pool[:]
    random.Random(SEED).shuffle(order)
    k = math.ceil(FRACTION * len(pool))
    chosen = {order[j]: TYPES[j % len(TYPES)] for j in range(k)}
    pid = {(fid, lang): f"pert_{fid}_{lang}" for fid in clips for lang in LANGS}
    reg.plan.update({(pid[(f, lang)], i): t for (f, lang, i), t in chosen.items()})
    plan = {"pool_size": len(pool), "k": k, "segments_per_clip": n_segs,
            "perturbed": [{"project_id": pid[(f, lang)], "flores_id": f, "lang": lang, "segment_idx": i, "perturbation": t}
                          for (f, lang, i), t in chosen.items()]}
    (run_dir / "plan.json").write_text(json.dumps(plan, indent=2))
    print(f"[PLAN] pool={len(pool)} perturbed={k}: " + ", ".join(f"{p['project_id']}#{p['segment_idx']}={p['perturbation']}" for p in plan["perturbed"]), flush=True)

    with db_conn(storage) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS segment_labels (project_id TEXT, segment_idx INTEGER, data_class TEXT, "
                     "perturbation TEXT, seed INTEGER, PRIMARY KEY (project_id, segment_idx))")
    for fid in clips:
        for lang in LANGS:
            p = pid[(fid, lang)]
            create_project_from_file(ROOT / rows[fid]["wav_path"], lang, storage_root=storage, project_id=p)
            reg.get_tts()  # ensure wrapper exists
            reg.wrapper.project = p
            detail = run_pipeline_job(p, registry=reg, storage_root=storage, enable_quality_repair=True)
            with db_conn(storage) as conn:
                for s in detail["segments"]:
                    t = reg.plan.get((p, s["idx"]))
                    conn.execute("INSERT OR REPLACE INTO segment_labels VALUES (?, ?, ?, ?, ?)",
                                 (p, s["idx"], "PERTURBED" if t else "REAL", t, SEED))
            print(f"[JOB] {p}: {detail['status']}", flush=True)
    reg.close()

    # ---------------------------------------------------------------- report from the DB
    db = storage / "omnicast.db"
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    out_rows = []
    for lab in con.execute("SELECT * FROM segment_labels ORDER BY project_id, segment_idx"):
        p, i = lab["project_id"], lab["segment_idx"]
        v1 = con.execute("SELECT * FROM quality_reports WHERE project_id=? AND segment_idx=? AND version=1 ORDER BY id LIMIT 1", (p, i)).fetchone()
        acts = con.execute("SELECT * FROM repair_actions WHERE project_id=? AND segment_idx=? ORDER BY id", (p, i)).fetchall()
        seg = con.execute("SELECT status, active_version FROM segments WHERE project_id=? AND idx=?", (p, i)).fetchone()
        out_rows.append({
            "project_id": p, "segment_idx": i, "data_class": lab["data_class"], "perturbation": lab["perturbation"] or "",
            "v1_flags": ";".join(json.loads(v1["flags_json"])) if v1 else "", "v1_cer": v1["cer"] if v1 else None,
            "v1_duration_ratio": v1["duration_ratio"] if v1 else None, "v1_clipping_fraction": v1["clipping_fraction"] if v1 else None,
            "v1_silence_ratio": v1["silence_ratio"] if v1 else None,
            "repair_attempts": sum(a["action"] in ("REGENERATE_TTS", "RETRANSLATE") for a in acts),
            "repairs_accepted": sum(a["action"] in ("REGENERATE_TTS", "RETRANSLATE") and a["accepted"] == 1 for a in acts),
            "repairs_rolled_back": sum(a["action"] in ("REGENERATE_TTS", "RETRANSLATE") and a["accepted"] == 0 for a in acts),
            "escalated_human_review": int(any(a["action"] == "HUMAN_REVIEW" for a in acts)),
            "actions": ";".join(f"{a['action']}:{'accepted' if a['accepted'] else 'rejected'}:{a['verification_note']}" for a in acts),
            "final_status": seg["status"], "active_version": seg["active_version"]})
    con.close()
    with (run_dir / "segments.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)

    pert = [r for r in out_rows if r["data_class"] == "PERTURBED"]
    real = [r for r in out_rows if r["data_class"] == "REAL"]
    per_type = {}
    for t in TYPES:
        rs = [r for r in pert if r["perturbation"] == t]
        exp = EXPECTED[t]["detectors"]
        per_type[t] = {
            "n": len(rs),
            "flagged_any": sum(bool(r["v1_flags"]) for r in rs),
            "recall_any_detector": round(sum(bool(r["v1_flags"]) for r in rs) / len(rs), 3) if rs else None,
            "expected_detectors": exp,
            "flagged_by_all_expected": sum(all(d in r["v1_flags"].split(";") for d in exp) for r in rs),
            "flags_seen": sorted({r["v1_flags"] for r in rs}),
            "repairs_attempted": sum(r["repair_attempts"] for r in rs),
            "repairs_accepted": sum(r["repairs_accepted"] for r in rs),
            "repairs_rolled_back": sum(r["repairs_rolled_back"] for r in rs),
            "escalated_human_review": sum(r["escalated_human_review"] for r in rs),
            "final_status": {s: sum(r["final_status"] == s for r in rs) for s in sorted({r["final_status"] for r in rs})},
        }
    metrics = {
        "run_id": rid, "label": "controlled perturbation, not natural defects", "commit": code.get("commit"),
        "worktree_tree_hash": code.get("worktree_tree_hash"), "seed": SEED, "clips": clips, "langs": list(LANGS),
        "jobs": len(clips) * len(LANGS), "segments": len(out_rows), "perturbed_segments": len(pert), "real_segments": len(real),
        "perturbations_applied_by_wrapper": len(reg.wrapper.applied) if reg.wrapper else 0,
        "applied": reg.wrapper.applied if reg.wrapper else [],
        "per_type": per_type,
        "totals_perturbed": {k: sum(per_type[t][k] for t in TYPES) for k in
                             ("n", "flagged_any", "repairs_attempted", "repairs_accepted", "repairs_rolled_back", "escalated_human_review")},
        "unperturbed": {"n": len(real), "false_flags": sum(bool(r["v1_flags"]) for r in real),
                        "repairs_attempted": sum(r["repair_attempts"] for r in real)},
        "db": str(db.relative_to(ROOT)), "db_sha256": hashlib.sha256(db.read_bytes()).hexdigest(),
        "source_of_counts": "SQLite tables segment_labels, quality_reports, repair_actions, segments in the demo DB; per-segment rows in segments.csv",
    }
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"[OK] {run_dir.relative_to(ROOT)}/metrics.json")
    print(json.dumps({t: {k: v for k, v in d.items() if k != 'flags_seen'} for t, d in per_type.items()}, indent=1))
    print("unperturbed:", metrics["unperturbed"])
    return 0


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    sys.exit(main())
