# OMNICAST: Dataset Feasibility Report

- **Verified on:** 2026-11-07
- **Scope:** Documentation and verification only. No audio was downloaded. HTTP `HEAD` requests were used to read file sizes, and only cards, READMEs, licence pages, TSV headers, stats JSON and papers were fetched.
- **Machine-readable registry:** `/Users/kartik0003/Desktop/OMNICAST/datasets/registry/dataset_feasibility.csv`
- **Conventions:**
  - Values in quotes are verbatim from the cited source.
  - "NOT STATED" means the official source does not give the value.
  - "UNVERIFIED" means the value could not be confirmed from an official source.
  - Values marked "(computed)" are my own arithmetic on published numbers.

## Summary

| Dataset | Status | One-line reason |
|---|---|---|
| Common Voice (SCS v27.0 / SPS v5.0) | USABLE_WITH_CONDITIONS | The data is CC0-1.0, but access is only through Mozilla Data Collective (MDC), which needs an account and acceptance of its Terms of Service. The terms forbid re-hosting the data and re-identifying contributors. |
| FLEURS | USABLE | CC BY 4.0, not gated. Parquet configs load under `datasets` 4.x. N-way parallel, so it provides human references. |
| CoVoST 2 | UNVERIFIED | The README requires CV **v4** audio, but MDC lists only v27.0. The licence also conflicts: GitHub says CC0 and the HF card says CC BY-NC 4.0. The HF loader is a script and does not load under `datasets` 4.x. |
| Multilingual LibriSpeech | USABLE | CC BY 4.0. The HF version is parquet (no English config) and includes 9h/1h subsets. |
| LibriSpeech | USABLE | CC BY 4.0. MD5 checksums are published. |
| LibriSpeech-Long | USABLE | CC BY 4.0 single tarball, 3.24 GB. Marked as a work-in-progress preprint. |
| LibriTTS | USABLE | CC BY 4.0, 24 kHz, MD5s published. |
| LibriTTS-R | USABLE | CC BY 4.0, `md5sum.txt` published. |
| AMI + BUT diarization setup | USABLE | AMI is CC BY 4.0. RTTM/UEM/lists come from the BUT repo (Apache-2.0). Mirror URLs were verified. |
| VoxConverse | BLOCKED | RTTMs are on GitHub, but the official audio is "currently not available" and the zip links return HTTP 401. |
| IndicVoices | USABLE_WITH_CONDITIONS | CC BY 4.0. Gated on HF with auto-approval. The Dec-2025 figures on the card match the brief. |
| IndicVoices-R | BLOCKED | Licence conflict: CC BY 4.0 from AI4Bharat channels vs CC BY-ND 4.0 on AIKosh. See K. |
| IndicVoices-ST (BhasaAnuvaad) | USABLE_WITH_CONDITIONS | CC BY 4.0 and gated. The English side is mined or synthetic, so it should not be used as gold references. |
| mTEDx (long-form candidate) | USABLE_WITH_CONDITIONS | CC BY-NC-ND 4.0. |

## Verification of claims in the project brief

### Claim 1: "September 2026 metadata identifies Scripted Speech v27.0 and Spontaneous Speech v5.0"

**VERIFIED.**

- **cv-dataset README** (https://github.com/common-voice/cv-dataset): the table header reads "Latest (2026-09)" and lists:
  - Scripted Speech "v27.0", 295 languages
  - Spontaneous Speech "v5.0", 80 languages
- **SCS CHANGELOG:** Corpus 27.0 shows "Date released: 16 September 2026" and "Clip cut-off date: 11 September 2026". It also gives 42,593 total hours, 29,295 validated hours and 295 languages. The stats file is `cv-corpus-27.0-2026-09-11.json`.
- **SPS README:** v5.0 is dated 2026-09-11, with 80 languages, 541 total hours and 302 validated hours.
- **Caveat from the README:** the "date" in releases "represents the cut-off date for data collection and validation, not the actual release date".
- **MDC listing:** the organization page lists "Common Voice Scripted Speech 27.0" and "Common Voice Spontaneous Speech 5.0", all "CC0-1.0".

### Claim 2: "IndicVoices Dec 2025 update with ~23,700 h audio / 11,200 h transcribed"

**VERIFIED** on the HF card (https://huggingface.co/datasets/ai4bharat/IndicVoices). It says:

- "[23 December 2025] We now have 11,200 hours of transcribed data!"
- "a total of 23.7K hours of read (8%), extempore (76%) and conversational (15%) audio from 51K speakers covering 400+ Indian districts and 22 languages. Of these 23.7K hours, 11.2K hours have already been transcribed."

The card does not give hours per language (NOT STATED).

### Claim 3: IndicVoices-R licence

**DISCREPANCY CONFIRMED.** Details are in section K below. Recommendation: **BLOCKED.**

## Per-dataset findings

### A. Mozilla Common Voice

**Sources**
- https://github.com/common-voice/cv-dataset (README, `datasets/scripted-speech/README.md`, `CHANGELOG.md`, `cv-corpus-27.0-2026-09-11.json`, `datasets/spontaneous-speech/README.md`)
- https://mozilladatacollective.com/organization/cmfh0j9o10006ns07jq45h7xk
- https://mozilladatacollective.com/terms
- https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0

**Access**
- The cv-dataset README says to "visit the Mozilla Data Collective Common Voice section to download the latest datasets". There are three routes: the browser, the MDC API, and the MDC Python SDK (`datacollective-python`, which loads data as pandas DataFrames).
- The HF mirrors are no longer official. `mozilla-foundation/common_voice_17_0` now holds only `README.md` and `.gitattributes`, with this text: "Effective October 2025, Mozilla Common Voice datasets are now exclusively available through Mozilla Data Collective."
- The MDC FAQ says: "We have no plans to host Mozilla community datasets through third parties at this time."

**Licence**
- Every Common Voice entry on the MDC listing shows "CC0-1.0". The SPS README says "All audio contributions are released under the CC-0 license".
- The MDC Terms add obligations on top of that:
  - 2(b)(ix) prohibits "hosting, storing or making the Dataset available on any platform, server or repository other than the Platform", except as the Data Consumer License permits.
  - 2(b)(viii) prohibits attempts to "re-identify the individual contributor".
  - Section 1(e) says rights are "solely as granted in that Data Consumer License".
- The cv-dataset repository itself is MPL-2.0. That covers the code, not the data.

**Format**
- Archives are named `cv-corpus-{version}-{date}-{lang}.tar.gz`. Each contains `clips/*.mp3` and `train`/`dev`/`test`/`validated`/`invalidated`/`other`/`reported.tsv`, plus `clip_durations.tsv`, `validated_sentences.tsv`, `unvalidated_sentences.tsv`, and a per-locale `README.md` datasheet (since v25.0).
- The splits come from CorporaCreator.
- TSV fields: `client_id` ("hashed UUID of a given user"), `path`, `sentence_id`, `sentence`, `sentence_domain`, `up_votes`, `down_votes`, `age`, `gender`, `accents`, `variant`, `locale`, `segment`.

**v27.0 sizes**

| Locale | MDC archive size | Validated hours (from JSON) |
|---|---|---|
| en | 88.43 GB | 2826.8 |
| hi | 546.57 MB | 15.71 |
| ta | 8.58 GB | 234.82 |
| fr | 28.55 GB | 1108.28 |
| de | 34.82 GB | 1394.83 |
| es | 48.38 GB | 597.6 |

**Limitations**
- Only whole-locale archives are offered. I found no test-only download.
- MDC lists no older SCS versions; the only other numbered entries are a 7.0 single-word set and a v24 en-AU subset. A note on HF says researchers needing older versions can contact Mozilla.
- MDC does not publish checksums (NOT STATED).

### B. Google FLEURS

**Sources**
- https://huggingface.co/datasets/google/fleurs (card plus Hub API)
- https://arxiv.org/abs/2205.12446

**Licence:** cardData `cc-by-4.0`. The card says "All datasets are licensed under the [Creative Commons license (CC-BY)]".

**Coverage:** 102 languages. The paper says "approximately 12 hours of speech supervision per language". The card says "Training sets have around 10 hours of supervision".

**Splits and speakers**
- Sentences are split 1509 / 150 / 350 for train / dev / test. Each config has about 1000 train, 400 validation and 400 test examples, because each sentence has 1–3 recordings (2.3 on average).
- The card says "Speakers of the train sets are different than speakers from the dev/test sets". It does not say whether dev and test speakers are disjoint from each other (NOT STATED).
- There is no speaker id field. The only speaker attribute is `gender`.

**Loading**
- Not gated. There is no loading script; the configs point to `parquet-data/<lang>/{train,validation,test}-*.parquet`, so they work with `datasets` 4.x.
- `datasets` 4.0.0 (2025-07-09) is the release that removed loading scripts: "Remove scripts altogether", "`trust_remote_code` is no longer supported".
- The raw `data/<lang>/audio/*.tar.gz` and TSVs are also in the repo.

**Test parquet sizes:** en_us 402 MB, hi_in 306 MB, fr_fr 445 MB, de_de 726 MB, es_419 703 MB, ta_in 489 MB, bn_in 791 MB, ja_jp 542 MB, cmn_hans_cn 696 MB.

**Using it for S2TT:** join on the FLoRes sentence `id` across configs. For example, `hi_in` audio can use the `en_us` `raw_transcription` as its English reference, and the translations come from human-translated FLoRes. Check `id` coverage per language after download, because not every sentence is guaranteed to appear in every language (UNVERIFIED).

### C. CoVoST 2

**Sources**
- https://github.com/facebookresearch/covost (README, LICENSE)
- https://huggingface.co/datasets/facebook/covost2

**Language directions**
- X→En, 21 sources: fr, de, es, ca, it, ru, zh-CN, pt, fa, et, mn, nl, tr, ar, sv-SE, lv, sl, ta, ja, id, cy
- En→X, 15 targets: de, ca, zh-CN, fa, et, mn, tr, ar, sv-SE, lv, sl, ta, ja, id, cy
- Size: "total 2,880 hours of speech and is diversified with 78K speakers".

**Audio**
- The README says: "Download Common Voice audio clips and transcripts (version 4)". It then joins the CoVoST TSVs to CV `validated.tsv` and runs `get_covost_splits.py`. The resulting split TSVs have `path`, `sentence`, `translation` and `client_id`.
- Today, MDC lists only SCS **27.0**; CV v4 is not offered.
- Whether every v4 clip is still present in the v27 archives is **UNVERIFIED**. Clips are removed on contributor request, and filename continuity was not checked.
- The translation TSVs are still live. I checked on 2026-11-07: `covost_v2.fr_en.tsv.tar.gz` returns 200 at 7.3 MB, `en_de` at 25.8 MB, and `tatoeba.zip` at 0.56 MB.

**Licence (verbatim from the GitHub README)**

| Component | Licence |
|---|---|
| CoVoST data | "CC0" |
| Tatoeba sentences | "CC BY 2.0 FR" |
| Tatoeba speeches | "Various CC licenses (please check out the "audio_license" column …)" |
| Anything else | "CC BY-NC 4.0" |

The HF card states `cc-by-nc-4.0`, which is a **discrepancy** with the GitHub README.

**HF loader:** `facebook/covost2` contains only `covost2.py`, a loading script. It cannot load with `datasets` ≥4.0.

**Status:** UNVERIFIED until the audio provenance is resolved. Use FLEURS for human-reference S2TT instead.

### D. Multilingual LibriSpeech

**Sources**
- https://www.openslr.org/94/
- https://huggingface.co/datasets/facebook/multilingual_librispeech
- arXiv:2012.03411, Table 2

**Licence:** OpenSLR says "License: CC BY 4.0". The HF card says "Public Domain, Creative Commons Attribution 4.0 International Public License (CC-BY-4.0)".

**Hours and archive sizes**

| Language | Train / dev / test hours (paper) | OpenSLR FLAC / Opus |
|---|---|---|
| English | 44,659.74 / 15.75 / 15.55 | 2.4T / 651G |
| German | 1,966.51 / 14.28 / 14.29 | 115G / 29G |
| Dutch | 1,554.24 / 12.76 / 12.76 | 86G / 23G |
| French | 1,076.58 / 10.07 / 10.07 | 61G / 16G |
| Spanish | 917.68 / 9.99 / 10 | 50G / 14G |
| Italian | 247.38 / 5.18 / 5.27 | 15G / 3.8G |
| Portuguese | 160.96 / 3.64 / 3.74 | 9.3G / 2.5G |
| Polish | 103.65 / 2.08 / 2.14 | 6.2G / 1.6G |

**Smaller subsets**
- The OpenSLR page mentions limited-supervision train sets of 10 hr, 1 hr and 10 min inside the archives.
- HF has the splits `dev`, `test`, `train`, `9_hours` and `1_hours` as parquet, for the 7 non-English languages only.
- HF test parquet sizes: de 225 MB, fr 158 MB, es 158 MB.

**Checksums:** `md5sum.txt` is published on OpenSLR.

### E. LibriSpeech (SLR12)

- **Licence:** "License: CC BY 4.0".
- **Archives:** dev-clean 337M, dev-other 314M, test-clean 346M, test-other 328M, train-clean-100 6.3G, train-clean-360 23G, train-other-500 30G, intro-disclaimers 695M, original-mp3 87G, original-books 297M, raw-metadata 33M.
- **Checksums:** `md5sum.txt` is published. For example, test-clean is `32fa31d27d2e1cad72775fee3f4849a9` and dev-clean is `42e2234ba48799c1f50f24a7926300a1`.
- **Hours (paper Table 1):** dev-clean 5.4, test-clean 5.4, dev-other 5.3, test-other 5.1, train-clean-100 100.6, train-clean-360 363.6, train-other-500 496.7.

### F. LibriSpeech-Long

**Source:** https://github.com/google-deepmind/librispeech-long (repo licence: CC-BY-4.0) and arXiv:2412.18603.

**Files:** one tarball, `https://storage.googleapis.com/librispeech_long/v0_1.tar.gz`. The README describes it as "audio, ground-truth transcripts, and per-file durations for all splits (3GB)". The HTTP Content-Length is 3,237,577,635 bytes and it was last modified 2024-12-23.

**Derivation:** built from the LibriSpeech dev and test sets, "reprocessed into contiguous examples of up to 4 minutes in length". The paper says the authors "reprocessed their source uncut audio files".

**Paper Table 1**

| Split | Hours | Examples | Avg duration (s) | Chapters | Speakers |
|---|---|---|---|---|---|
| dev-clean | 16.0 | 295 | 194.8 | 97 | 40 |
| dev-other | 9.5 | 188 | 182.4 | 91 | 33 |
| test-clean | 14.8 | 270 | 197.6 | 87 | 40 |
| test-clean (>3.5 min) | 12.6 | 193 | 234.2 | 82 | 40 |
| test-other | 10.7 | 207 | 185.9 | 90 | 33 |
| test-other (>3.5 min) | 8.2 | 126 | 234.4 | 77 | 32 |

**Licence:** "The software and materials, except for the underlying LibriSpeech data, are licensed under the Creative Commons Attribution 4.0 International License (CC-BY)." LibriSpeech is also CC BY 4.0.

**Caveats**
- The README says: "dataset may be subject to change".
- The hours are larger than LibriSpeech's own dev and test hours (16.0 h vs 5.4 h for dev-clean), which fits the use of uncut source audio. The README does not say how transcripts for the extra spans were produced. Inspect after download.

### G. LibriTTS (SLR60) and LibriTTS-R (SLR141)

**LibriTTS**
- **Licence:** "License: CC BY 4.0".
- **Description:** "approximately 585 hours of read English speech at 24kHz sampling rate".
- **Hours (paper Table 2):** dev-clean 8.97, test-clean 8.56, dev-other 6.43, test-other 6.69, train-clean-100 53.78, train-clean-360 191.29, train-other-500 310.08; total 585.80 across 2,456 speakers. test-clean has 39 speakers.
- **Archive sizes:** dev-clean 1.2G, dev-other 924M, test-clean 1.2G, test-other 964M, train-clean-100 7.7G, train-clean-360 27G, train-other-500 44G.
- **Checksums:** MD5s are printed on the page, for example test-clean `7bed3bdb047c4c197f1ad3bc412db59f`.

**LibriTTS-R**
- **Licence:** "License: CC BY 4.0". The page says "The constituent samples of LibriTTS-R are identical to those of LibriTTS, with only the sound quality improved" (restored with Miipher).
- **Archive sizes:** dev_clean 1.3G, dev_other 975M, test_clean 1.2G, test_other 1.0G, train_clean_100 8.1G, train_clean_360 28G, train_other_500 46G. There is also a 106K list of failed restorations.
- **Checksums:** `md5sum.txt` is published, for example test_clean `4d373d453eb96c0691e598061bbafab7`.
- **Sample rate:** the SLR141 page describes LibriTTS as 24 kHz but does not separately restate the rate for LibriTTS-R, so it is UNVERIFIED from that page.

### H. AMI Meeting Corpus

**Sources**
- https://groups.inf.ed.ac.uk/ami/corpus/
- https://groups.inf.ed.ac.uk/ami/download/
- https://groups.inf.ed.ac.uk/ami/corpus/license.shtml
- https://github.com/BUTSpeechFIT/AMI-diarization-setup

**Size:** "100 hours of meeting recordings".

**Licence:** the signals, transcription and some annotations are "released publicly under the Creative Commons Attribution 4.0 International Licence (CC BY 4.0)". The licence has no NC or SA terms.

**Download route**
- Select meetings and streams on the download page, or use mirror URLs of the form `https://groups.inf.ed.ac.uk/ami/AMICorpusMirror/amicorpus/<MTG>/audio/<MTG>.Mix-Headset.wav`. I verified HTTP 200 on ES2004a; both Mix-Headset and Array1-01 are 33.6 MB.
- Per-meeting sizes from the download page: Headset mix 30M, Lapel mix 30M, Individual headsets 120M, Microphone array 360M.

**Annotations**
- AMI manual annotations v1.6.2 (22MB, NXT format).
- The BUT setup provides RTTMs derived from v1.6.2 in two variants, `only_words` and `word_and_vocalsounds`, plus UEMs and train/dev/test meeting lists. The test meetings are EN2002a-d, ES2004a-d, IS1009a-d and TS3003a-d. The repo licence is Apache-2.0.
- The test set is 16 meetings with Mix-Headset totalling 1,043,969,928 bytes, about 9.1 h (computed). The 18 dev meetings total 1.08 GB.

### I. VoxConverse

**Sources**
- https://www.robots.ox.ac.uk/~vgg/data/voxconverse/
- https://github.com/joonson/voxconverse

**Annotations:** RTTMs are on GitHub. Version 0.3 on the master branch fixes errors in the test RTTMs; there are 216 dev files and 232 test files.

**Audio**
- The website says: "The audio files are currently not available on this website."
- The README's direct zip links redirect to `thor.robots.ox.ac.uk` and return **HTTP 401**, so a password is required.
- The website still publishes MD5s: dev `2a6e07e7473d9841abb132554a698a36`, test `834558bbd9b1ffd2d4893181556ceddd`.

**Licence:** "available to download for research purposes under a Creative Commons Attribution 4.0 International License. The copyright remains with the original owners of the video." The audio is YouTube-derived (political debates and news).

**Status:** **BLOCKED** for audio. Do not use third-party mirrors. Use AMI instead.

### J. AI4Bharat IndicVoices

**Source:** https://huggingface.co/datasets/ai4bharat/IndicVoices (Hub API `gated: "auto"`, lastModified 2026-06-15).

**Licence:** "This dataset is released under the [CC BY 4.0]". The AIKosh listing also says "Attribution 4.0 International (CC BY- 4.0)".

**Gating:** the API reports `gated: "auto"`, which means you agree to share contact info and get automatic approval; an HF token is required. The card has no extra terms-of-use text beyond the licence.

**Configs:** 22 language configs, each with `train` and `valid` splits. There is no test split on HF.

**Fields:** `speaker_id`, `gender`, `age_group`, `district`, `state`, `verbatim`, `normalized`, and others.

**Hindi sizes**
- valid: 5,530 examples, 517.7 MB parquet.
- train: 82 parquet files totalling 49.3 GB according to the Hub tree. The card YAML says `download_size` 36.26 GB, which looks stale after the update.

**Full-length audio:** distributed as incremental archives `v1..v5_<LANGUAGE>_train.tgz` on `iv-release.objectstore.e2enetworks.net`. These contain long-form Indic audio with per-file JSON metadata.

### K. AI4Bharat IndicVoices-R: licence discrepancy

**Sources that state CC BY 4.0**

| Source | Exact text |
|---|---|
| HF card, https://huggingface.co/datasets/ai4bharat/indicvoices_r | YAML `license: cc-by-4.0`; body "## License CC-BY-4.0" |
| GitHub, https://github.com/AI4Bharat/IndicVoices-R/blob/master/LICENSE.md | "Attribution 4.0 International" (full CC BY 4.0 legal text); GitHub API licence `CC-BY-4.0` |
| NeurIPS 2024 D&B paper (proceedings PDF; arXiv 2409.05356v2 has the same text) | "The dataset leverages anonymized speech from its parent dataset IndicVoices and is released under the same CC BY 4.0 license." |
| Same paper, datasheet | "The dataset is released under CC-BY-4.0 License." |
| Same paper, authors' statement | "By releasing this transformed dataset under the CC-BY-4.0 license, we support its free and open use, including for commercial purposes" |
| Zenodo DOI 10.5281/zenodo.14016558 (record "AI4Bharat/IndicVoices-R: Download Instructions", v1.0.2, 2024-10-31) | licence `cc-by-4.0` |

**Source that states CC BY-ND 4.0**

| Source | Exact text |
|---|---|
| AIKosh (IndiaAI, Government of India), https://aikosh.indiaai.gov.in/home/datasets/details/indicvoices_r.html | "LICENSE Attribution-No Derivatives 4.0 International (CC BY-ND 4.0)". Metadata: "Source Organisation AI4Bharat", "Author IIT, Madras Team". Page shows "updated 06 Nov 2026". |

**How the two compare**
- **The core conflict:** CC BY 4.0 allows adaptations and sharing them. CC BY-ND 4.0 forbids sharing adapted material, and TTS fine-tuning outputs or processed derivatives could fall under that.
- **Same organisation on both sides:** the AIKosh entry names AI4Bharat as the source organisation and was updated the day before this check.
- **Parent dataset is consistent:** AIKosh lists the parent IndicVoices as CC BY 4.0, so the conflict is specific to IndicVoices-R.
- **Where the sources agree:** every channel run by AI4Bharat itself (HF, GitHub, paper, Zenodo) says CC BY 4.0.
- **No source settles it:** no single source says it supersedes the others.

**Recommendation: BLOCKED** until AI4Bharat confirms in writing which licence governs. The paper lists contacts, and the NeurIPS datasheet promises to update "in accordance with any changes to the license terms". It is not needed for the minimal plan: use IndicVoices for Indic ASR/speakers instead.

### Extra checks

**Indic speech translation with references**
- `ai4bharat/IndicVoices-ST` is the IndicVoices subset of BhasaAnuvaad. It covers 13 Indic→En languages, is CC BY 4.0, and is gated with Name/Email/Affiliation/Position fields. Its YAML `download_size` is about 2.14 GB.
- The card says it is "parallel data for Speech Translation synthetically generated from IndicVoices". It has fields `en_text`, `en_mining_score` and `alignment_score`, and only per-language splits (no test).
- Its English side is **mined or synthetic, not human gold**, so it is unsuitable for semantic-fidelity references.
- The BhasaAnuvaad HF collection also lists WordProject, Mann-ki-Baat, NPTEL, UGCE-Resources, SeamlessAlign, Spoken-Tutorial and Vanipedia, all gated. I did not inspect them individually (UNVERIFIED).
- **Best human-reference Indic S2TT option: FLEURS** (hi_in, ta_in, bn_in and others, joined to en_us via FLoRes `id`). CoVoST 2 has Tamil only as an En→ta target.

**Long-form multilingual speech with transcripts**
- **mTEDx (SLR100):** CC BY-NC-ND 4.0. Covers 8 source languages, with talk audio "automatically aligned at the sentence level with their manual transcriptions and translations". Example sizes: fr-en 9.8G, es-en 13G, ru-en 2.3G, el-en 2.4G. Hours are NOT STATED on the page.
- **IndicVoices full-length archives** (see J) are long-form Indic audio with metadata.
- LibriSpeech-Long is English only.

## Leakage and contamination notes

- **LibriSpeech family overlap:** LibriSpeech, LibriTTS, LibriTTS-R and LibriSpeech-Long all share speakers and chapters within dev/test. Log the source of any reference-speaker prompt. Never use an utterance from the same chapter as both a TTS prompt and the evaluation target without flagging it.
- **FLEURS:** FLoRes sentences are standard MT and LLM benchmarks and may be in the training data of MT/LLM components. Many speech models are fine-tuned on FLEURS train. Use the test split only.
- **Common Voice and CoVoST:** CV splits are regenerated every release, so CV27 test ≠ CoVoST (v4) test. Do not mix them.
- **AMI and VoxConverse:** both are common in diarization training sets, including pyannote. Use the BUT test list only, and check each model card.
- **IndicVoices family:** IndicVoices-R, IndicVoices-ST and BhasaAnuvaad all derive from IndicVoices. Speaker overlap with IndicVoices `valid` is UNVERIFIED.

## Recommended minimal laptop subset plan

The machine is an M3 Pro with 18 GB RAM and about 500 GB free. Sizes below are compressed download sizes from the official pages or Hub API. Allow roughly 2× during extraction; archives can then be deleted.

### (i) English long-form TTS and round-trip, about 4.8 GB

| Item | Size | Notes |
|---|---|---|
| LibriSpeech-Long `v0_1.tar.gz` | 3.24 GB | All four splits. Primary: test-clean (270 examples, 14.8 h) or its >3.5 min subset (193 examples). |
| LibriTTS-R `test_clean.tar.gz` | 1.2G | 39 held-out reference speakers, 24 kHz. Same speakers as LibriSpeech test-clean, which allows speaker-similarity checks against ground truth. |
| LibriSpeech `test-clean.tar.gz` | 346M | Optional short-form sanity ASR baseline. |

Verify every download against the published MD5s.

### (ii) Multilingual S2TT with human references, about 2.6 GB

- FLEURS **test** parquet for en_us (402 MB, the English reference side), hi_in (306 MB), fr_fr (445 MB), de_de (726 MB) and es_419 (703 MB).
- Optionally add ja_jp (542 MB) and cmn_hans_cn (696 MB) for typological spread, about 1.2 GB more.
- References come from the en_us `raw_transcription` joined on `id`.
- Do not depend on CoVoST 2 until CV v4 audio access is resolved.

### (iii) Diarization evaluation, about 1.05 GB

- AMI **test**: 16 meetings, Mix-Headset WAVs from the mirror, 1.04 GB.
- BUT `only_words/rttms/test/*.rttm` plus UEMs (KB-scale).
- Optionally add AMI dev (18 meetings, 1.08 GB) for tuning.
- Skip VoxConverse; its audio is BLOCKED.

### (iv) One Indic language (Hindi recommended), about 1.4 GB

| Item | Size | Notes |
|---|---|---|
| FLEURS hi_in test | 306 MB | Already counted in (ii). Gives human English references through FLoRes. |
| IndicVoices `hindi` valid parquet | 518 MB | Gated with auto-approval. 5,530 utterances with `speaker_id`; spontaneous and conversational speech. |
| Common Voice SCS 27.0 Hindi | 546.57 MB | Whole-locale archive from MDC; needs an account and ToS acceptance. 15.71 validated hours, `client_id`. Optional. |

Tamil is an alternative. Its FLEURS test is 489 MB and its IndicVoices valid is 478 MB, but its CV27 archive is 8.58 GB.

**Total for the minimal plan:** about 10 GB compressed, or about 20 GB of working space during extraction. This fits the laptop easily.
