"""Generate review/phase1/testcases.csv from real test evidence (audit finding F-02).

Inputs (all produced by running the suite, never typed by hand):
  review/phase1/junit.xml                  -> pass/fail per test
  review/phase1/test_observations.jsonl    -> values each test observed (tests/conftest.py `observe`)

Run the suite first:
  .venv/bin/pytest -v -p no:cacheprovider --junitxml=review/phase1/junit.xml \
      --observations=review/phase1/test_observations.jsonl ...

Rules enforced here (build fails otherwise):
  * the `actual` column is built ONLY from observations; a test without an observation gets
    "see junit: PASS" / "see junit: FAIL" and never a number;
  * every number in the hand-written `input` / `expected` descriptions must literally occur in
    that test function's source code (so a description cannot claim a 45 s clip when the test uses 40 s);
  * every catalogued test must exist in junit.xml, and every junit test must be catalogued.
"""
from __future__ import annotations

import ast
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUNIT = ROOT / "review/phase1/junit.xml"
OBS = ROOT / "review/phase1/test_observations.jsonl"
OUT = ROOT / "review/phase1/testcases.csv"
NUM_RE = re.compile(r"\d+(?:\.\d+)?")

# test_id: (file, function, requirement_ids, type, input, expected)
CATALOG: dict[str, tuple[str, str, str, str, str, str]] = {
    "T01": ("tests/unit/test_ingest_validation.py", "test_T01_valid_wav_mp3_flac_m4a", "R1", "positive",
            "Synthetic sine WAV transcoded to MP3, FLAC and M4A (AAC)",
            "validate_media() accepts all four containers with mono metadata and a SHA-256"),
    "T02": ("tests/unit/test_ingest_validation.py", "test_T02_stereo_8khz_and_48khz_decoded_to_16k_mono", "R1", "positive",
            "Stereo 48 kHz and mono 8 kHz WAV files",
            "decode_to_16k_mono() writes 16 kHz mono WAV of matching duration"),
    "T03": ("tests/unit/test_ingest_validation.py", "test_T03_negative_zero_byte_file_rejected", "R1;R9", "negative",
            "0-byte file empty.wav",
            "MediaValidationError EMPTY_FILE, HTTP 400"),
    "T04": ("tests/unit/test_ingest_validation.py", "test_T04_negative_txt_renamed_to_wav_rejected", "R1;R9", "negative",
            "Plain-text file saved as spoofed.wav",
            "MediaValidationError INVALID_SIGNATURE, HTTP 415"),
    "T05": ("tests/unit/test_ingest_validation.py", "test_T05_negative_truncated_corrupt_mp3_rejected", "R1;R9", "negative",
            "ID3 header followed by zero bytes (no decodable MP3 frames)",
            "MediaValidationError with a corrupt/no-stream/empty-audio code"),
    "T06": ("tests/unit/test_ingest_validation.py", "test_T06_negative_unsupported_extension_rejected", "R1;R9", "negative",
            "script.exe with an MZ header",
            "MediaValidationError UNSUPPORTED_FORMAT, HTTP 415"),
    "T07": ("tests/unit/test_ingest_validation.py", "test_T07_boundary_201mb_file_rejected", "R1;R9", "boundary (over-limit)",
            "Sparse 201 MB file (limit 200 MB; exact-limit case not tested)",
            "MediaValidationError FILE_TOO_LARGE, HTTP 413"),
    "T08": ("tests/unit/test_ingest_validation.py", "test_T08_boundary_61_minute_silent_file_rejected", "R1;R9", "boundary (over-limit)",
            "61-minute silent 8 kHz WAV (limit 60 min; exact-limit case not tested)",
            "MediaValidationError DURATION_EXCEEDED"),
    "T09": ("tests/unit/test_ingest_validation.py", "test_T09_ingest_file_preserves_readonly_original", "R11", "positive",
            "Sine WAV ingested twice into the same project id",
            "Original stored without owner-write bit (0o444); second ingest raises FileExistsError"),
    "T10": ("tests/unit/test_segmenter_and_reconstruct.py", "test_T10_segment_boundary_normalization_monotonic_and_clamped", "R2", "boundary",
            "Overlapping, out-of-order, negative and beyond-duration raw ASR timestamps",
            "normalize_segment_boundaries() returns clamped, monotonic, non-overlapping segments"),
    "T11": ("tests/unit/test_segmenter_and_reconstruct.py", "test_T11_cut_and_merge_windows_splits_long_audio_at_min_energy", "R2", "positive",
            "Synthetic 40 s signal with a low-energy valley",
            "cut_and_merge_windows() returns 2 windows, first ending in the valley"),
    "T12": ("tests/unit/test_segmenter_and_reconstruct.py", "test_T12_reconstruct_timeline_monotonic_srt_and_valid_wav", "R4;R8", "positive",
            "2 synthesized segment WAVs with Devanagari subtitle text",
            "reconstruct_timeline() + write_srt() give a valid WAV and monotonic SRT"),
    "T13": ("tests/unit/test_detectors_policy_repair.py", "test_T13_detector_clipping_silence_and_empty_audio", "R5", "positive",
            "Clipped sine, mostly-silent signal, and a missing file",
            "Clipping and silence detected; missing file -> empty_audio and NULL metrics"),
    "T14": ("tests/unit/test_detectors_policy_repair.py", "test_T14_evaluate_segment_flags_content_timing_acoustic_translation", "R5", "positive",
            "Constant-amplitude 5 s WAV vs 1.5 s source, wrong stub transcript, unrelated back-translation",
            "content, timing, acoustic and translation flags all set"),
    "T15": ("tests/unit/test_detectors_policy_repair.py", "test_T15_policy_decision_table_and_attempt_cap", "R6", "boundary",
            "Clean, content-flagged and translation-flagged reports; attempt counter at 0 and 2",
            "ACCEPT / REGENERATE_TTS / RETRANSLATE, and HUMAN_REVIEW once attempts reach max_attempts"),
    "T16": ("tests/unit/test_detectors_policy_repair.py", "test_T16_repair_engine_commits_improvement_and_versions_audio", "R6;R11", "positive",
            "Content-flagged v1; stub evaluator transcribes the candidate correctly",
            "v2 committed, v1 file preserved, one accepted RepairAction"),
    "T17": ("tests/unit/test_detectors_policy_repair.py", "test_T17_repair_engine_rolls_back_when_candidate_fails_to_improve", "R6;R11", "negative",
            "Content-flagged v1; every candidate is clipped and mis-transcribed",
            "Active version stays v1, all candidates rejected, HUMAN_REVIEW escalation"),
    "T18": ("tests/unit/test_detectors_policy_repair.py", "test_T18_config_driven_model_registry_reads_yaml", "R12", "positive",
            "config/models.yaml loaded by ModelRegistry with a TTS override",
            "ASR repo and MT model id read from YAML; TTS override kept (ASR/MT provider swap NOT tested)"),
    "T19": ("tests/api/test_api_endpoints.py", "test_T19_api_upload_valid_returns_202_and_completes", "R7;R9;R10", "api",
            "POST /api/projects with a valid WAV (stub models, synchronous worker)",
            "HTTP 202 with status QUEUED; project then COMPLETED (latency not measured)"),
    "T20": ("tests/api/test_api_endpoints.py", "test_T20_api_upload_bad_files_return_400_and_415_with_reason", "R1;R9", "api",
            "POST /api/projects with a 0-byte file and a spoofed .wav",
            "HTTP 400 EMPTY_FILE and HTTP 415 INVALID_SIGNATURE"),
    "T21": ("tests/api/test_api_endpoints.py", "test_T21_api_segment_edit_regenerate_and_exports", "R7;R8;R9", "api",
            "PATCH segment text, POST regenerate, GET audio and exports (stub models)",
            "Edited text committed as new version; audio, WAV and SRT endpoints return HTTP 200"),
    "T22": ("tests/integration/test_e2e_fleurs_dev.py", "test_T22_integration_real_fleurs_validation_clip_hi_and_fr", "R2;R3;R4;R5;R6;R8", "integration",
            "Real FLEURS en_us validation clip (DEV_CLIP_ID in the test) run for hi and fr with real models",
            "COMPLETED for both languages; 16000 Hz WAV + SRT exported; every segment CER non-NULL and in [0, 1]"),
    "T23": ("tests/test_acquisition_common.py", "test_file_hashes", "R11", "positive",
            "Known byte string written to a file", "file_hashes() equals hashlib SHA-256 and MD5"),
    "T24": ("tests/test_acquisition_common.py", "test_gcs_md5_header_parsing", "R11", "positive",
            "x-goog-hash header with base64 MD5; empty header", "Hex MD5 parsed; None when header missing"),
    "T25": ("tests/test_acquisition_common.py", "test_manifest_fixture_path_guard", "R11", "negative",
            "Manifest rows with a tests/fixtures path or data_class FIXTURE", "FixtureInManifestError raised; REAL row written"),
    "T26": ("tests/test_runlog.py", "test_git_tree_does_not_modify_staging_area", "R11", "positive",
            "_git_tree() in a scratch repo with staged and untracked files", "git status --porcelain identical before and after"),
    "T27": ("tests/test_runlog.py", "test_git_tree_hash_includes_uncommitted_changes", "R11", "positive",
            "_git_tree() before and after editing a tracked file", "Different worktree tree hashes"),
    "T28": ("tests/test_text_metrics.py", "test_normalize_keeps_indic_vowel_signs", "R5", "positive",
            "Devanagari text with vowel signs (कि की कु)", "normalize() leaves the vowel signs intact"),
    "T29": ("tests/test_text_metrics.py", "test_normalize_strips_punctuation_and_case", "R5", "positive",
            "Mixed-case French/English text with punctuation", "Lower-cased text without punctuation"),
    "T30": ("tests/test_text_metrics.py", "test_wer_undefined_without_reference", "R5;R9", "boundary",
            "Empty / whitespace reference", "wer() and cer() return None (stored as NULL)"),
    "T31": ("tests/test_text_metrics.py", "test_empty_hypothesis_is_full_error", "R5", "boundary",
            "Non-empty reference, empty hypothesis", "wer() returns 1.0"),
    "T32": ("tests/test_text_metrics.py", "test_wer_basic", "R5", "positive",
            "Identical sentence; sentence with 1 substituted word of 3", "wer() returns 0.0 and 1/3"),
    "T33": ("tests/test_render_bug_screenshots.py", "test_renderer_rejects_typed_text_string", "R9", "negative",
            "Bug-figure renderer called with a typed string instead of a log file", "TypeError (typed text cannot become a figure)"),
    "T34": ("tests/test_render_bug_screenshots.py", "test_renderer_rejects_missing_file", "R9", "negative",
            "Bug-figure renderer called with a non-existent log path", "FileNotFoundError"),
    "T35": ("tests/test_render_bug_screenshots.py", "test_renderer_rejects_log_without_commit_line", "R9", "negative",
            "Log file whose second line is not a commit hash", "ValueError"),
    "T36": ("tests/test_render_bug_screenshots.py", "test_committed_bug_logs_are_valid_captures", "R9", "positive",
            "The committed bug_evidence logs", "Each has a 64-hex digest and 40-hex commit; before logs FAILED, after logs PASSED only"),
    "T37": ("tests/test_split_lock.py", "test_open_manifests_have_no_test_rows", "R9", "negative",
            "Every CSV in datasets/manifests/ (non-locked)", "No row from a test split"),
    "T38": ("tests/test_split_lock.py", "test_locked_manifests_hold_ids_and_checksums_only", "R9", "positive",
            "datasets/manifests/locked/*.csv", "Only id, path, checksum, split and data_class columns"),
    "T39": ("tests/test_split_lock.py", "test_only_run_final_loads_test_transcripts", "R9", "negative",
            "All project Python files", "Test-transcript loaders referenced only in experiments/run_final.py"),
    "T40": ("tests/test_split_lock.py", "test_manifest_writer_refuses_test_rows", "R9", "negative",
            "build_manifests.write_csv() given a test-split row", "ValueError; no file written"),
    "T41": ("tests/test_split_lock.py", "test_run_final_refuses_without_committed_plan", "R9", "negative",
            "run_final.py with a missing and an uncommitted analysis plan", "Refuses with exit code 2 in both cases"),
    "T42": ("tests/test_review_guard.py", "test_guard_rejects_untraceable_number", "R9", "negative",
            "Document containing a number with no number_trace.csv row", "Build guard exits with the number named"),
    "T43": ("tests/test_review_guard.py", "test_guard_rejects_deny_phrase_without_pointer", "R9", "negative",
            "Sentence with a deny-listed phrase and no evidence pointer", "Build guard exits"),
    "T44": ("tests/test_review_guard.py", "test_guard_rejects_timestamp_not_in_git", "R9", "negative",
            "Timestamp that is not a git commit time", "Build guard exits"),
    "T45": ("tests/test_review_guard.py", "test_guard_accepts_traced_number_with_pointer", "R9", "positive",
            "A value taken from number_trace.csv, with a file pointer", "Build guard passes"),
    "T46": ("tests/test_completion.py", "test_item_needs_all_mapped_tests_passing", "R9", "negative",
            "Requirement with one failing mapped test; requirement with one missing mapped test", "Both items FAIL; completion 0.0"),
    "T47": ("tests/test_completion.py", "test_phase2_counts_zero_and_suite_needs_min_tests", "R9", "boundary",
            "Phase-2 item; suite at and below the minimum test count", "Phase-2 item FAIL; suite PASS only at the minimum; 50.0"),
    "T48": ("tests/test_review_guard.py", "test_guard_checks_viva_markdown", "R9", "negative",
            "Markdown viva notes containing a number with no number_trace.csv row", "Build guard exits naming the markdown line"),
}


def _function_source(file: str, func: str) -> str:
    src = (ROOT / file).read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef) and node.name == func:
            return ast.get_source_segment(src, node) or ""
    raise SystemExit(f"[FAIL] {func} not found in {file}")


def _junit_results() -> dict[str, str]:
    res: dict[str, str] = {}
    for tc in ET.parse(JUNIT).getroot().iter("testcase"):
        name = tc.get("name", "").split("[")[0]
        failed = any(child.tag in ("failure", "error") for child in tc)
        skipped = any(child.tag == "skipped" for child in tc)
        res[name] = "FAIL" if failed else ("SKIP" if skipped else "PASS")
    return res


def _fmt(v, top: bool = True) -> str:
    if isinstance(v, dict):
        body = "; ".join(f"{k}={_fmt(x, False)}" for k, x in v.items())
        return body if top else "{" + body + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_fmt(x, False) for x in v) + "]"
    return str(v)


def build() -> list[dict[str, str]]:
    junit = _junit_results()
    obs: dict[str, dict] = {}
    if OBS.exists():
        for line in OBS.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                obs[rec["test_function"]] = rec
    errors: list[str] = []
    catalogued = {v[1] for v in CATALOG.values()}
    for name in junit:
        if name not in catalogued:
            errors.append(f"junit test {name} is not catalogued in build_testcases.py")
    rows = []
    for tid, (file, func, req, typ, inp, exp) in CATALOG.items():
        src = _function_source(file, func)
        for col, text in (("input", inp), ("expected", exp)):
            for n in NUM_RE.findall(text):
                if n not in src:
                    errors.append(f"{tid} {col}: number {n!r} does not occur in {file}::{func}")
        if func not in junit:
            errors.append(f"{tid}: {func} missing from junit.xml")
            continue
        result = junit[func]
        if func in obs and result == "PASS":
            actual = _fmt(obs[func]["values"])
            obs_ref = f"test_observations.jsonl@{obs[func]['utc']}"
        else:
            actual = f"see junit: {result}"
            obs_ref = ""
        rows.append({
            "test_id": tid, "requirement_id": req, "type": typ, "input": inp, "expected": exp,
            "actual": actual, "result": result, "test_ref": f"{file}::{func}", "observation_ref": obs_ref,
        })
    if errors:
        for e in errors:
            print("[FAIL]", e)
        raise SystemExit(1)
    return rows


def main() -> None:
    rows = build()
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    n_obs = sum(1 for r in rows if r["observation_ref"])
    print(f"[OK] {OUT.relative_to(ROOT)}: {len(rows)} rows, {n_obs} with observed actuals")


if __name__ == "__main__":
    sys.exit(main())
