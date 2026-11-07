# OMNICAST Project Governance & Engineering Rules (CLAUDE.md)

## 1. Mission & Scope
OMNICAST is an end-to-end local AI studio for long-form English-to-multilingual (`hi`, `fr`, `de`, `es`) audio production (Module-1) paired with a quality-assurance and selective segment repair engine (Module-2).
- **Phase-1 (REVA Review Build):** Implements the complete Module-1 pipeline (`ingest → ASR → segmentation → translation → TTS → reconstruction → export`), a **rule-based v0** quality detection and verified selective repair loop (`Module-2`), CLI + FastAPI + WaveSurfer.js review UI, and full test/evidence traceability.
- **Phase-2 (Research Contribution — Direction A′):** Implements budget-constrained, stage-attribution-driven heterogeneous action selection validated via oracle stage substitution. Phase-1 documents must **never** claim to deliver Direction A′.

## 2. Data Split Lock
- **Test splits are strictly off-limits** (`FLEURS test`, `LibriSpeech-Long test-clean`, `LibriSpeech-Long test-other`).
- Only `validation` / `dev-clean` splits may be read for threshold calibration, pilots (`E0`), demos, or integration runs.
- Unit tests must use synthetic test fixtures (`data_class=FIXTURE` in `tests/fixtures/`) and must never enter dataset manifests (`guard_rows()` in `datasets/validation/build_manifests.py`).

## 3. Reuse of Phase-0b Model Layer
All pipeline and quality stages reuse the existing wrappers:
- `ai/base.py` (`ComponentResult` carrying `output`, `model_id`, `seconds`, `extra`)
- `ai/asr/whisper_mlx.py` (`WhisperMLX`)
- `ai/asr/mms_ctc.py` (`MMSCTC`)
- `ai/translation/nllb.py` (`NLLB`)
- `ai/tts/chatterbox_client.py` (`ChatterboxTTS`) + fallback `ai/tts/mms_tts.py` (`MMSTTS`)
- `orchestration/quality/text_metrics.py` (`normalize`, `wer`, `cer`)
- `experiments/runlog.py` (`new_run`, `peak_rss_bytes`)

## 4. Local-Only & Non-Destructive Media Rules (R11)
- No external/cloud inference APIs may be called.
- Uploaded source files are stored read-only and never overwritten.
- Synthesized segment audio is versioned (`seg_000_v1.wav`, `seg_000_v2.wav`, ...) and never overwritten on repair or rollback.

## 5. Honesty & Evidence Integrity
- Nothing is mocked in production code paths (`app/`, `pipeline/`, `quality/`, `cli.py`).
- A requirement or feature is marked `PASS` only when its automated test has executed and the output is recorded.
- Never fabricate or extrapolate metrics, bugs, timings, screenshots, or completion percentages.
- If a metric cannot be computed (e.g., empty reference or failed synthesis), store `NULL` (`None`) — never impute.
- Every number in the report and presentation must trace to an auditable file in `review/phase1/` or a `VERIFIED` literature row.

## 6. Evaluator Independence
- The in-loop ASR (`WhisperMLX`, Whisper family) and the D1 round-trip quality detector ASR (`MMSCTC`, Meta MMS Wav2Vec2-CTC family) come from **disjoint model families** to prevent self-grading bias (Yu & Kang, 2026).

