# Code authenticity (§7) — audit 20261107-1544

## 7.1 Static sweep
Script: `work/static_sweep.sh`. Raw output: `work/static_sweep.txt`. Scope: pipeline/, quality/, app/, ai/, orchestration/, cli.py, scripts/, experiments/, datasets/acquisition, datasets/validation.

| Hit | Triage |
|---|---|
| mock/fake/stub/dummy/placeholder in production dirs | **none**. Hits are only in `scripts/build_review_docs.py` (doc generator: "placeholder audit" text). `legitimate` |
| Result-like numeric literals | Production: thresholds/defaults only (`detectors.py:51` clip 0.999; `worker.py:260` speaking-rate 0.94). `legitimate`. **All report numbers are string literals in `scripts/build_review_docs.py`** (e.g. :125-130, :469-474, :1099-1115, including `number_trace.csv` rows). Not production code, but numbers are hand-typed rather than read from evidence files → traced individually in `report_slides_trace.csv` |
| `random.` | `scripts/prepare_phase1_dev.py:58`, `experiments/pilot/e0_pilot.py:73`, both seeded. `legitimate` |
| sleep / timers | UI polling `setInterval` 1 s (`index.html:215`) reads real backend `stage`; progress % is a fixed per-stage map (`index.html:198-206`). No fake progress. `legitimate` (S3: FAILED renders as 100 %) |
| broad except | `detectors.py:124` unreadable audio → flags `acoustic`, metrics NULL (`legitimate`); `worker.py:324` sets FAILED + reason then re-raises (`legitimate`); `worker.py:512` `except Exception: pass` in JobWorker loop (`error-swallowing`, S3: status already FAILED); `segments.py:73` returns HTTP 500 with message (`legitimate`); chatterbox_worker reports error JSON (`legitimate`) |
| env switches | `OMNICAST_STORAGE`, `OMNICAST_DATA`, `GIT_INDEX_FILE` only; no DEMO switches. `legitimate` |
| cached outputs / fixtures read at runtime | none in production paths |

**Verdict: no production mock found (VERIFIED).**

## 7.2 Dynamic proof (script `repro/repro_models.py`, log `repro/repro_models.log`, results `repro/repro_models_result.json`; run with `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`)

| Check | Result | Verdict |
|---|---|---|
| 1 Kill test (MT model id → `facebook/this-model-does-not-exist-audit`, config copy) on fleurs_en_val_1514 | Raised `OSError: We couldn't connect to 'https://huggingface.co' …`; DB status `FAILED`, stage `FAILED`, `error_reason` populated; no export/TTS files (only intermediate `segments/<id>/seg_000_src.wav`) | VERIFIED |
| 2 Seed sensitivity (MMS-TTS, fr, seg-4 text) | seed 0 twice → identical sha256 `0559dfb1…`; seed 101 → `c63a7ff8…` | VERIFIED |
| 3 Input sensitivity | 40 FLEURS jobs in DB have distinct transcripts/translations matching their manifest ids (recompute in `repro/recompute_pilot.json`; WER vs gold mean 0.0445) | VERIFIED |
| 4 Offline / no external API | Full model stack (MMS-CTC, MMS-TTS, Whisper-MLX, NLLB) loaded and ran with HF offline flags. Network sampling (nettop/lsof) **NOT AUDITED** | VERIFIED-WITH-CAVEAT |
| 5 Status truthfulness / kill worker mid-job | Stages written to SQLite at each step (`worker.py:204,215,256,319,321`). Mid-job worker kill not performed; code has no startup reconciliation, so a killed worker would leave `RUNNING` indefinitely (SUSPECTED, not reproduced) | NOT AUDITED |
| 6 Originals never overwritten | T09 passes; `storage/originals/*` 0o444; RepairEngine refuses existing vN (`repair.py:116`). Manual regen path lacks that guard (F-18) | VERIFIED-WITH-CAVEAT |
| 7 Repair loop authenticity | Re-ran D1 (MMS-CTC) on stored `seg_004_v1/v2.wav` of `lsl_dev_128104_0001_fr`: v1 CER 0.5714 ("en vête", flags [content]), v2 CER 0.0 ("en fait", flags []) — identical to `repair_actions` id 1; acceptance follows `verify_candidate` rule (flags 1→0, CER not worse). Only 1 autonomous repair exists in the DB, so "3 repaired segments" could not be sampled. D1 call path = `ModelRegistry.get_eval_asr` → `MMSCTC` (disjoint from WhisperMLX) | VERIFIED (n=1) |
| 8 Interface reality (R12) | Config copy with `asr.provider: faster_whisper` → registry still instantiated `WhisperMLX`; `provider`/`fallback_provider`/`eval_asr.model_id` keys are not read (`ai/registry.py`) | CONTRADICTED (S2, F-12) |

## 7.3 Code-quality claims
`ruff check . --exclude audit` → "All checks passed!" (14 hits without the exclude were in the auditor's own `audit/work` scripts). Report §3.3 claim VERIFIED. No type checker configured; "typed dataclasses/Pydantic models throughout" not assessed.

## Other code observations
- D4 is only an empty-translation check in production (F-11).
- User-edit regeneration bypasses verification (F-14).
