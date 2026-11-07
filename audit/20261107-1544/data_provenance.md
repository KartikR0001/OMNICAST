# Data provenance & governance (§6) — audit 20261107-1544

Raw artefacts: `work/data/` (hashes, GCS listing, HF tree listings, manifest check). The data sub-auditor computed hashes and fetched listings, then stopped on an API rate limit. The comparisons and verdicts below were made by the lead auditor from those files.

## 6.1 Checksums
| Item | Official value (fetched 2026-11-07) | Local value | acquisition_log.jsonl | Verdict |
|---|---|---|---|---|
| LibriSpeech-Long v0_1.tar.gz | GCS JSON API `md5Hash zsvEa9p2WaSbnAlsrE5AuA==` = `cecbc46bda7659a49b9c096cac4e40b8`, size 3,237,577,635 (`work/data/gcs_listing.json`) | md5 `cecbc46b…40b8`, same size (`lsl_tar_md5.txt`) | sha256 `fa093ff1…44ef` = local sha256 | VERIFIED |
| FLEURS 10 parquet shards (en_us, hi_in, fr_fr, de_de, es_419 × validation, test) @ rev 70bb2e84 | HF tree API LFS oids (`hf_tree_*.json`) | `fleurs_sha256.txt` | identical for all 10 | VERIFIED (10/10 match) |

## 6.2 Counts / decode
LibriSpeech-Long manifest: 960 rows (dev-clean 295, dev-other 188, test-clean 270, test-other 207); 0 missing paths; 0 sha mismatches against the extracted files (`manifest_check.json`). The ~51 h total and the 50-file seeded decode were **NOT AUDITED** (sub-audit stopped).

## 6.3 Speaker independence
Per-split speaker counts: 40/33/40/33. The overlap set and LibriSpeech derivation were **NOT AUDITED**.

## 6.4 Manifests
- data_class present on every row (REAL: LSL 960, FLEURS 5,204, parallel 2,352); 0 fixture paths; 0 SYSTEM_OUTPUT rows — VERIFIED.
- FLEURS validation rows: 1,693 checked, 0 sha mismatches — VERIFIED.
- phase1_dev.csv: 20/20 flores_ids in en_us validation, 0 in test; transcript, gold_hi and gold_fr equal the FLEURS validation / parallel rows — VERIFIED. `file_sha256` is the source-row hash, not the derived WAV's hash (0/20 match the WAV) — S2, F-17.

## 6.5 Pseudo-label leakage
- Pilot WER: reference = manifest `transcript` (FLEURS gold); MT chrF: reference = `gold_hi`/`gold_fr` (FLEURS parallel by flores_id) (`scripts/run_phase1_integration.py:269-296`) — VERIFIED.
- D1 CER: reference = TTS input text (`tgt_text`, the NLLB output). This measures TTS intelligibility against its own input and is labelled in-loop; it is not a translation-quality reference. Acceptable as designed (PHASE0_VERDICT §5.2), but it must not be read as end-to-end quality.
- E0: gold_en / gold_tgt from FLEURS — VERIFIED.
- `run_phase1_integration.py:355-372` would inject `gold_{lang}` as edited text into a flagged FLEURS segment. It did not fire in the recorded run: 0 FLEURS segments were flagged, and the DB has no repair row created by it. Remove it before Phase-2 (oracle text in a "repair" path).
No S0 found.

## 6.6 Test-split contact
- Test shards downloaded and SHA-256 hashed (allowed). `build_manifests.py:57-97` **fully decodes every row including test**, and `datasets/manifests/fleurs.csv` (committed) carries **3,511 test rows with transcripts**. This contradicts slide 10's "0 reads" (S1, F-08).
- No evaluation or tuning on test: all 46 DB projects are FLEURS validation or LSL dev-clean; pilot_metrics `test_splits_touched: false`; dev WAV extraction asserts "validation" in its path (`prepare_phase1_dev.py:65`).
- `experiments/run_final.py` and `experiments/configs/` are NOT PRESENT (F-15).
- **Auditor deviation:** while checking the fleurs.csv schema, the lead auditor printed the first 40 characters of one en_us test transcript (row `fleurs/en_us/test/00000`). No further test content was read or used.

## 6.7 Governance (VoxConverse, IndicVoices-R) and dataset licences
**NOT AUDITED** (web sub-audit terminated by API rate limit before the official pages were opened).

## 6.8 Redistribution
`git ls-files` holds 25 binary media files (wav/png). Committed audio includes `datasets/derived/phase1_dev_wavs/*.wav` (FLEURS, CC-BY-4.0 per the manifest) and `experiments/results/**.wav` / `review/phase1/screenshots/c1/*.wav` (generated audio, NC-licensed models). `storage/` is untracked. The full large-blob scan and the licence/attribution compatibility check are **NOT AUDITED**. This must be confirmed before any public push, because generated audio from CC-BY-NC models is in history.
