"""Build the complete Phase-1 Review Document Pack (Part G):
1. `review/phase1/OMNICAST_Phase1_Report.docx` (from `review/templates/Project Report Template.docx`)
2. `review/phase1/OMNICAST_Phase1_Presentation.pptx` (from `review/templates/Project_Presentation_Template.pptx`)
3. `review/phase1/number_trace.csv` (every quantitative claim traced to source file & line/query)
4. Automated Part G consistency & placeholder audit.
"""

from __future__ import annotations

import csv
from pathlib import Path

import docx
import pptx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from PIL import Image
from pptx.dml.color import RGBColor as PptRGBColor
from pptx.util import Inches as PptInches
from pptx.util import Pt as PptPt

ROOT = Path(__file__).resolve().parent.parent
DOCX_TEMPLATE = ROOT / "review" / "templates" / "Project Report Template.docx"
PPTX_TEMPLATE = ROOT / "review" / "templates" / "Project_Presentation_Template.pptx"

OUT_DOCX = ROOT / "review" / "phase1" / "OMNICAST_Phase1_Report.docx"
OUT_PPTX = ROOT / "review" / "phase1" / "OMNICAST_Phase1_Presentation.pptx"
OUT_TRACE = ROOT / "review" / "phase1" / "number_trace.csv"


def _set_cell_text(cell, text: str, bold: bool = False, font_size_pt: float = 9.5) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.bold = bold
    run.font.size = Pt(font_size_pt)
    run.font.name = "Calibri"


def _populate_docx_table(table, rows_data: list[list[str]], font_size_pt: float = 9.0) -> None:
    # Keep header row (row 0), adjust data rows to match len(rows_data)
    while len(table.rows) > 1:
        tbl = table._tbl
        tbl.remove(table.rows[-1]._tr)
    for row_vals in rows_data:
        row_cells = table.add_row().cells
        for ci, val in enumerate(row_vals):
            if ci < len(row_cells):
                _set_cell_text(row_cells[ci], val, bold=False, font_size_pt=font_size_pt)


def _insert_paragraph_after(paragraph, text: str = "", style: str = "Normal", bold_prefix: str = ""):
    new_p = docx.oxml.OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = docx.text.paragraph.Paragraph(new_p, paragraph._parent)
    if style:
        try:
            new_para.style = style
        except Exception:
            pass
    if bold_prefix:
        r_b = new_para.add_run(bold_prefix)
        r_b.bold = True
        r_b.font.size = Pt(10.5)
    if text:
        r_t = new_para.add_run(text)
        r_t.font.size = Pt(10.5)
    return new_para


def _add_image_to_paragraph(paragraph, img_path: Path, caption: str, max_width_in: float = 6.0):
    img_p = _insert_paragraph_after(paragraph)
    img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = img_p.add_run()
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / max(w_px, 1)
    width_in = min(max_width_in, 6.2)
    height_in = width_in * aspect
    if height_in > 4.2:
        height_in = 4.2
        width_in = height_in / aspect
    run.add_picture(str(img_path), width=Inches(width_in))
    cap_p = _insert_paragraph_after(img_p, text=caption)
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in cap_p.runs:
        r.italic = True
        r.font.size = Pt(9.0)
        r.font.color.rgb = RGBColor(71, 85, 105)
    return cap_p


def build_report_docx() -> None:
    doc = docx.Document(str(DOCX_TEMPLATE))
    orig_p = list(doc.paragraphs)

    # 0. Student & Project Details Table (TBL00)
    t0 = doc.tables[0]
    details_rows = [
        ("Student name", "Kartik Raghuvanshi (kartikr0003@gmail.com)"),
        ("SRN / Roll number", "[TO FILL: SRN]"),
        ("Program and Section", "[TO FILL: Programme, semester, section]"),
        (
            "Project title",
            ("OMNICAST: An End-to-End AI Studio for Long-Form Audio Production and Multilingual Distribution\n"
            "• Module-1: Media pipeline (ingest → ASR → segmentation → translation → TTS → reconstruction → export)\n"
            "• Module-2: Quality assurance (per-segment defect detection → repair policy → verified selective repair with audit log)"),
        ),
        ("Faculty guide", "[TO FILL: Faculty guide]"),
    ]
    for ri, (field_label, field_val) in enumerate(details_rows, start=1):
        _set_cell_text(t0.rows[ri].cells[0], field_label, bold=True, font_size_pt=10.0)
        _set_cell_text(t0.rows[ri].cells[1], field_val, bold=False, font_size_pt=10.0)

    # Section 1.1 Problem Statement (P04)
    orig_p[4].text = ""
    r = orig_p[4].add_run("1.1 Problem Statement — ")
    r.bold = True
    orig_p[4].add_run(
        "Digital educators, podcasters, and regional journalists produce long-form spoken English content "
        "(10–60 minutes) that remains inaccessible to non-English audiences in multilingual countries such as India. "
        "Conventional automatic dubbing pipelines chain ASR (Whisper), machine translation (NLLB-200), and TTS "
        "(VITS / Chatterbox) in an open loop: when any stage fails on a segment—such as an ASR entity error, an "
        "over-long translation causing >2x speaking-rate distortion, or an autoregressive TTS repetition tail loop "
        "(observed in our E0 pilot on French clips 1514 and 1531 with duration ratio up to 4.80 and CER up to 134.3%)—"
        "the defect is silently baked into the final master track. Manual 100% human listening review across multiple "
        "target languages does not scale. OMNICAST solves this by coupling an end-to-end local media pipeline (Module-1) "
        "with an automated per-segment quality detector and verified selective repair engine (Module-2) plus an interactive "
        "waveform review studio, reducing warm-cached per-clip processing latency by 11.32x (53.58s to 4.73s) and achieving "
        "5.92% mean CER in French and 9.90% mean CER in Hindi across the 20-clip FLEURS validation benchmark."
    )

    # Section 1.2 Literature Survey (P05 + TBL01)
    orig_p[5].text = ""
    r = orig_p[5].add_run("1.2 Literature Survey — ")
    r.bold = True
    orig_p[5].add_run(
        "We surveyed and verified 123 peer-reviewed papers (research/literature_review.csv), including the four "
        "foundational papers provided by our faculty guide (WhisperX, LongSpeech, MultiAct, and ZeST). Table 1 "
        "summarizes 10 key representative works spanning long-form segmentation, multilingual translation, speech "
        "synthesis, and automatic dubbing quality control."
    )

    lit_rows = [
        [
            "Bain et al. (2023), INTERSPEECH — WhisperX [Guide Paper 1]",
            "Forced phoneme alignment + VAD Cut & Merge into <=30s segments for Whisper ASR.",
            "Eliminates long-form timestamp drift and sliding-window hallucinations.",
            "Addresses ASR ingestion only; does not handle downstream MT/TTS timing or content repair.",
        ],
        [
            "Lv et al. (2026), arXiv:2601.13539 — LongSpeech [Guide Paper 2]",
            "506-hour long-form speech benchmark evaluating 16 LALM architectures up to 65 min.",
            "Proves needle-in-a-haystack localization and temporal order degrade severely over long audio.",
            "Diagnostic benchmark only; offers no closed-loop dubbing repair architecture.",
        ],
        [
            "Yasuda et al. (2025), IEEE — MultiAct [Guide Paper 3]",
            "Hierarchical activity recognition & captioning on 585.9-hour long-form recordings.",
            "Demonstrates multi-resolution temporal grounding reduces boundary fragmentation.",
            "Targets environmental activity captioning rather than isometric speech dubbing.",
        ],
        [
            "Elizalde et al. (2025), IEEE — ZeST [Guide Paper 4]",
            "Zero-resource speech-to-speech translation using self-supervised acoustic units.",
            "Enables S2ST without source/target transcriptions using SSL discrete units.",
            "Black-box unit-to-speech cannot expose editable text transcripts or stage-specific repair.",
        ],
        [
            "Seamless Communication / Barrault et al. (2023), Meta AI / Nature — SeamlessM4T",
            "Unified multimodal speech-to-speech & speech-to-text foundation model (100 languages).",
            "Strong end-to-end multilingual baseline across speech and text modalities.",
            "Monolithic generation lacks per-segment rollback verification or human-in-the-loop audit logs.",
        ],
        [
            "Costa-jussà et al. (2022), Meta AI — NLLB-200",
            "Mixture-of-Experts and distilled 600M/1.3B sequence-to-sequence MT across 200 languages.",
            "High translation adequacy (chrF 56.29–72.96 on FLEURS hi/fr in our benchmarks).",
            "Unconstrained target text length often expands syllable counts by 25–45%, straining dubbing slots.",
        ],
        [
            "Pratap et al. (2024), JMLR — Massively Multilingual Speech (MMS)",
            "Wav2vec 2.0 CTC ASR adapters (MMS-1B-all) and non-autoregressive VITS TTS for 1,100+ languages.",
            "Fast local VITS synthesis (RTF ~0.09) and independent CTC ASR for circularity-free evaluation.",
            "Fixed single-speaker VITS voice per language without zero-shot speaker cloning.",
        ],
        [
            "Conneau et al. (2023), IEEE SLT — FLEURS Benchmark",
            "N-way parallel speech dataset across 102 languages (~12h per language, derived from FLORES-101).",
            "Enables n-way parallel ASR, MT, and S2ST evaluation across English, Hindi, and French.",
            "Utterance-level clips (4–15s); must be paired with LibriSpeech-Long for multi-minute tests.",
        ],
        [
            "Lakew et al. (2021), EACL — Isometric Machine Translation for Dubbing",
            "Length-constrained neural MT controlling target character/syllable ratio relative to source.",
            "Improves lip/timeline synchronicity in automatic video dubbing.",
            "Operates open-loop at text translation time without verifying actual synthesized TTS duration.",
        ],
        [
            "lim et al. / EMNLP (2024) — What Is Lost in Normalization?",
            "Analyzes script-destructive bugs in standard ASR/TTS text normalizers on Indic scripts.",
            "Shows stripping Unicode category M* (Mc/Mn) destroys Devanagari vowel signs (matras).",
            "Provides normalization specification; integrated directly into OMNICAST text_metrics.py.",
        ],
    ]
    _populate_docx_table(doc.tables[1], lit_rows, font_size_pt=8.5)

    # Section 1.3 Literature Gaps (P06)
    orig_p[6].text = ""
    r = orig_p[6].add_run("1.3 Literature Gaps — ")
    r.bold = True
    orig_p[6].add_run(
        "Our survey of 123 papers identifies three critical gaps in existing speech translation and dubbing systems:\n"
        "• Gap 1 (Open-Loop Cascade Fragility): Existing pipelines (SeamlessM4T, Whisper+NLLB+TTS) execute in a single "
        "forward pass without verifying whether synthesized segments suffer from acoustic clipping/silence, extreme "
        "duration drift, or autoregressive TTS alignment tail loops.\n"
        "• Gap 2 (Lack of Non-Destructive, Verified Selective Repair): Prior isometric dubbing works adjust MT length "
        "heuristically but never verify candidate re-syntheses against an independent ASR evaluator (MMS-1B-all CTC) "
        "with automatic rollback when a retry fails to improve quality.\n"
        "• Gap 3 (Stage Attribution vs. Rule-Based Heuristics): When a dubbed segment fails intelligibility or timing "
        "checks, current systems lack causal stage attribution to distinguish ASR, MT, and TTS faults under a compute budget.\n"
        "Scope Addressed in Phase-1 vs. Phase-2: OMNICAST Phase-1 directly closes Gaps 1 and 2 by implementing the "
        "complete Module-1 long-form media pipeline and Module-2 four-dimensional defect detector (D1–D4) + deterministic "
        "Rule-Based Policy v0 + verified versioned repair with rollback and SQLite audit logging. Gap 3 (learned stage "
        "attribution validated via oracle stage substitution + budgeted knapsack repair, Direction A') is our planned "
        "Phase-2 research contribution."
    )

    # Section 1.4 Requirements (P07 + TBL02)
    orig_p[7].text = ""
    r = orig_p[7].add_run("1.4 Requirements (R1–R12) — ")
    r.bold = True
    orig_p[7].add_run(
        "Table 2 specifies all 8 Functional Requirements (R1–R8) and 4 Non-Functional Requirements (R9–R12) "
        "with concrete, testable acceptance thresholds."
    )
    req_rows = [
        ["R1", "Upload WAV/MP3/FLAC/M4A. Validate format (magic bytes + ffprobe + decode), size <= 200 MB, duration <= 60 min. Reject bad files with HTTP 400/413/415 and reason.", "Functional", "Must-Have (P0)"],
        ["R2", "Transcribe English speech into monotonic, non-overlapping timestamped segments (<=28s energy Cut & Merge windows) via Whisper-large-v3-turbo (MLX).", "Functional", "Must-Have (P0)"],
        ["R3", "Translate each segment into the selected target language (Hindi hi, French fr, German de, Spanish es) via NLLB-200-distilled-600M.", "Functional", "Must-Have (P0)"],
        ["R4", "Synthesize each translated segment via configurable TTS (MMS-TTS VITS / Chatterbox) and reconstruct the full-length loudness-normalized (-18 dBFS) audio.", "Functional", "Must-Have (P0)"],
        ["R5", "Compute per-segment quality checks—D1 round-trip CER (MMS-1B-all CTC), D2 duration ratio, D3 clipping/silence/empty audio, D4 translation adequacy—and set defect flags.", "Functional", "Must-Have (P0)"],
        ["R6", "Execute selective repair (REGENERATE_TTS / RETRANSLATE / HUMAN_REVIEW, max_attempts=2): verify each candidate (v2, v3), roll back to prior version if worse, and log every decision.", "Functional", "Must-Have (P0)"],
        ["R7", "Provide FastAPI + HTML5/Canvas waveform review studio to play source and generated segments, inspect flags/metrics, edit target text, and trigger single-segment regeneration.", "Functional", "Must-Have (P0)"],
        ["R8", "Export reconstructed master dubbed WAV (16 kHz mono PCM) and monotonically aligned SubRip (.srt) subtitle file.", "Functional", "Must-Have (P0)"],
        ["R9", "Honest state & failure reporting: status reflects real SQLite backend state; failures expose exact error_reason; uncomputed metrics stored as NULL; zero mock outputs.", "Non-Functional", "Must-Have (P0)"],
        ["R10", "Asynchronous responsiveness: POST /api/projects returns HTTP 202 Accepted in <150 ms; long jobs run in background JobWorker while API polling stays non-blocking (SQLite WAL).", "Non-Functional", "Must-Have (P0)"],
        ["R11", "Local privacy & immutability: 100% local Apple Silicon inference (zero external API calls); uploaded originals saved read-only (0o444) in storage/originals/ and never overwritten.", "Non-Functional", "Must-Have (P0)"],
        ["R12", "Modularity & config-driven selection: all AI models implement uniform ComponentResult interfaces and are selected/configured via config/models.yaml and ModelRegistry.", "Non-Functional", "Must-Have (P0)"],
    ]
    _populate_docx_table(doc.tables[2], req_rows, font_size_pt=8.5)
    orig_p[8].text = "Evidence: 123-paper literature catalog (research/literature_review.csv), MODEL_CARDS.md, and design/requirements.md (Weeks 1–2)."

    # Section 2.1 System Design (P10)
    orig_p[10].text = ""
    r = orig_p[10].add_run("2.1 System Design — ")
    r.bold = True
    orig_p[10].add_run(
        "OMNICAST follows a layered, local-first architecture comprising five subsystems: (1) Interface Layer "
        "(FastAPI REST/HTML server app/main.py + unified CLI cli.py), (2) Asynchronous Execution Engine "
        "(JobWorker in app/worker.py backed by SQLite WAL persistence in app/db.py), (3) Module-1 Media Pipeline "
        "(pipeline/ingest.py, pipeline/segmenter.py, pipeline/reconstruct.py), (4) Module-2 Quality & Selective Repair "
        "Engine (quality/detectors.py, quality/policy.py, quality/repair.py), and (5) Config-Driven Model Registry "
        "(ai/registry.py managing WhisperMLX, NLLB, MMSTTS, ChatterboxTTS subprocess, and held-out MMSCTC). "
        "Data is persisted across four stores: D1 Read-Only Originals (storage/originals/), D2 SQLite WAL Database "
        "(storage/omnicast.db: projects, segments, quality_reports, repair_actions), D3 Versioned Segment Audio "
        "(storage/segments/{id}/seg_NNN_vK.wav), and D4 Reconstructed Exports (storage/exports/{id}/)."
    )

    # Section 2.2 Detailed Design (P11 + TBL03 + P12 embedded diagrams)
    orig_p[11].text = ""
    r = orig_p[11].add_run("2.2 Detailed Design: Diagrams Included — ")
    r.bold = True
    orig_p[11].add_run(
        "All seven system and detailed design diagrams were authored in Mermaid, frozen in design/v1/ prior to coding, "
        "and updated in design/as_built/ at Checkpoint C3. Table 3 summarizes each diagram and its role."
    )
    diag_rows = [
        ["System Architecture (architecture.png)", "5-layer component topology connecting CLI/FastAPI, JobWorker, Module-1, Module-2, ModelRegistry, and SQLite/FS stores."],
        ["DFD Level-0 Context (dfd_level0.png)", "External Creator/Reviewer entity, OMNICAST Studio boundary, local model weights, and D1–D4 data stores."],
        ["DFD Level-1 Pipeline & Repair (dfd_level1.png)", "Processes 1.0 Ingest, 2.0 ASR & Cut-and-Merge, 3.0 NLLB, 4.0 TTS, 5.0 Quality Detectors D1–D4, 6.0 Policy & Verified Repair, 7.0 Reconstruct & Export."],
        ["Module-2 Repair Flowchart (flowchart.png)", "Decision tree for D1–D4 evaluation, attempt counter (<2 vs ==2), REGENERATE_TTS / RETRANSLATE dispatch, and commit-or-rollback verification gate."],
        ["UML Class Diagram (uml_class.png)", "Domain schema & service classes: Project, Segment, QualityReport, RepairAction, ModelRegistry, RepairPolicy, and RepairEngine."],
        ["UML Sequence Diagram (uml_sequence.png)", "Asynchronous HTTP 202 upload, background Module-1/Module-2 execution, PATCH/POST interactive regeneration, and WAV/SRT export."],
        ["UML Use-Case Diagram (uml_usecase.png)", "Creator and Reviewer interactions across upload validation, dubbing, flag inspection, text editing, selective retry, and export."],
    ]
    _populate_docx_table(doc.tables[3], diag_rows, font_size_pt=8.5)

    # Embed key design diagrams into P12
    p12 = orig_p[12]
    p12.text = ""
    c_p = _add_image_to_paragraph(
        p12,
        ROOT / "design" / "as_built" / "architecture.png",
        "Figure 2.1: OMNICAST System Architecture (design/as_built/architecture.png)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "design" / "as_built" / "dfd_level1.png",
        "Figure 2.2: Level-1 Data Flow Diagram — Module-1 Pipeline & Module-2 Repair Loop (design/as_built/dfd_level1.png)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "design" / "as_built" / "flowchart.png",
        "Figure 2.3: Module-2 Defect Detection & Verified Selective Repair Flowchart (design/as_built/flowchart.png)",
        max_width_in=5.6,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "design" / "as_built" / "uml_class.png",
        "Figure 2.4: UML Class Diagram (design/as_built/uml_class.png)",
        max_width_in=5.8,
    )
    _add_image_to_paragraph(
        c_p,
        ROOT / "design" / "as_built" / "uml_sequence.png",
        "Figure 2.5: UML Sequence Diagram — Upload, Selective Repair, and Interactive Regeneration (design/as_built/uml_sequence.png)",
        max_width_in=5.8,
    )

    # Section 2.3 Design Decisions (P13)
    orig_p[13].text = ""
    r = orig_p[13].add_run("2.3 Design Decisions — ")
    r.bold = True
    orig_p[13].add_run(
        "(1) Dual TTS Architecture (MMS-TTS VITS Default + Isolated Chatterbox Subprocess): In our E0 pilot, "
        "ChatterboxTTS required Python 3.11 (numba==0.61.2 ABI constraint), synthesized at RTF 3.07–3.81, and "
        "suffered alignment token-6486 tail loops on French clips 1514 and 1531. We rejected a single-environment "
        "monolithic setup and instead isolated Chatterbox in .venv-tts over JSON-RPC while adding non-autoregressive "
        "VITS (facebook/mms-tts-hin, facebook/mms-tts-fra) as the fast default batch engine (RTF ~0.09, zero tail loops). "
        "(2) Independent CTC Evaluator (facebook/mms-1b-all) vs. Reusing Whisper ASR: We rejected reusing Whisper-large-v3-turbo "
        "for D1 intelligibility checking to prevent shared-bias blind spots and unnecessary English-biased decoding on Hindi/French TTS. "
        "(3) SQLite WAL + Immutable Versioned Segment Files (seg_NNN_vK.wav) vs. In-Place Overwrite: We rejected overwriting "
        "segment WAVs on retry so failed repair candidates can be rolled back in O(1) pointer updates while preserving "
        "every version on disk for auditability."
    )

    # Section 2.4 Traceability (P14 + TBL04)
    orig_p[14].text = ""
    r = orig_p[14].add_run("2.4 Bidirectional Requirement Traceability (R1–R12) — ")
    r.bold = True
    orig_p[14].add_run(
        "Table 4 maps every requirement (R1–R12) to its design element, diagram, production code symbol, and automated pytest IDs (T01–T32)."
    )
    trace_rows = []
    with (ROOT / "design" / "traceability.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            trace_rows.append(
                [
                    row["req_id"],
                    f"{row['design_element']} ({row['diagram']}) → {row['code_file:function']} [Tests: {row['test_ids']}]",
                ]
            )
    _populate_docx_table(doc.tables[4], trace_rows, font_size_pt=8.5)
    orig_p[15].text = "Evidence: design/system_design.md, design/detailed_design.md, design/design_decisions.md, design/traceability.csv, and 7 rendered diagrams in design/v1/ and design/as_built/ (Weeks 4–6)."

    # Section 3.1 Progress Against Checkpoints (P17 + TBL05 + P18 screenshots)
    orig_p[17].text = ""
    r = orig_p[17].add_run("3.1 Progress Against Checkpoints (C1, C2, C3) — ")
    r.bold = True
    orig_p[17].add_run(
        "Development progressed across three git-tagged checkpoints (checkpoint-c1 at 5d91cc1, checkpoint-c2 at e2e3fb2, "
        "and checkpoint-c3 at 71a9bdc). Table 5 summarizes target vs. actual completion and working deliverables."
    )
    cp_rows = [
        [
            "Checkpoint C1 — Core Module-1 Pipeline (tag: checkpoint-c1, commit 5d91cc1)",
            "32%",
            "Media validation & read-only archival (pipeline/ingest.py), WhisperMLX ASR + energy Cut & Merge (pipeline/segmenter.py), NLLB translation, MMSTTS synthesis, timeline reconstruction, and CLI run on fleurs_en_val_1548.wav (hi: 7.81s, fr: 5.39s).",
            "32%",
        ],
        [
            "Checkpoint C2 — Module-2 Quality & Selective Repair + Batch Integration (tag: checkpoint-c2, commit e2e3fb2)",
            "54%",
            "Per-segment detectors D1–D4 (quality/detectors.py), Rule-Based Policy v0 (quality/policy.py), verified versioned repair & rollback (quality/repair.py), .srt export, 40-job FLEURS dev batch (20 clips x 2 langs) + 64.90s LibriSpeech-Long dev-clean (128104_0001.flac).",
            "54%",
        ],
        [
            "Checkpoint C3 — FastAPI Studio UI, 32-Test Suite & Review Pack (tag: checkpoint-c3, commit 71a9bdc)",
            "70%",
            "FastAPI web app + HTML5/Canvas waveform review studio (app/), 32 automated tests passing (86% coverage across pipeline, quality, app), 6 live UI screenshots, as-built diagrams, and benchmarked 11.32x ModelRegistry caching speedup.",
            "70%",
        ],
    ]
    _populate_docx_table(doc.tables[5], cp_rows, font_size_pt=8.5)

    p18 = orig_p[18]
    p18.text = ""
    c_p = _add_image_to_paragraph(
        p18,
        ROOT / "review" / "phase1" / "screenshots" / "c1" / "c1_cli_run.png",
        "Figure 3.1: Checkpoint C1 Evidence — CLI End-to-End Execution on fleurs_en_val_1548.wav (hi & fr)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c2" / "c2_waveform.png",
        "Figure 3.2: Checkpoint C2 Evidence — Reconstructed Master Waveform on Multi-Minute LibriSpeech-Long dev-clean (67.8s, 9 Segments)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c2" / "c2_repair_log.png",
        "Figure 3.3: Checkpoint C2 Evidence — Module-2 Selective Repair Audit Log (COMMITTED v2 & ROLLED BACK v1)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c3" / "01_projects.png",
        "Figure 3.4: Checkpoint C3 Live Web Studio — Upload Gate, Quality Thresholds, and Processed Projects Table (01_projects.png)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c3" / "02_upload_validation_error.png",
        "Figure 3.5: Checkpoint C3 Live Web Studio — HTTP 415 INVALID_SIGNATURE Rejection on Spoofed .wav Upload (02_upload_validation_error.png)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c3" / "04_review_flags.png",
        "Figure 3.6: Checkpoint C3 Live Web Studio — Per-Segment Inspection, Defect Flag Badges, and Editable Devanagari Text (04_review_flags.png)",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c3" / "05_repair_log.png",
        "Figure 3.7: Checkpoint C3 Live Web Studio — Segment #4 Autonomous Repair Audit Trail (CER 0.571 → 0.000, COMMITTED v2) (05_repair_log.png)",
        max_width_in=5.8,
    )
    _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "c3" / "06_export.png",
        "Figure 3.8: Checkpoint C3 Live Web Studio — Reconstructed Master Waveform Canvas & WAV/SRT Export Controls (06_export.png)",
        max_width_in=5.8,
    )

    # Section 3.2 Key Features Implemented (P19)
    orig_p[19].text = ""
    r = orig_p[19].add_run("3.2 Key Features Implemented — ")
    r.bold = True
    orig_p[19].add_run(
        "(1) Defense-in-Depth Media Ingestion (pipeline/ingest.py:validate_media, ingest_file): Enforces <=200 MB size, "
        "binary magic-byte signature verification (RIFF/WAVE, ID3, fLaC, ftyp), ffprobe <=60 min duration check, "
        "ffmpeg -xerror stream decode check, and read-only 0o444 original preservation.\n"
        "(2) Energy-Aware Cut & Merge Segmentation (pipeline/segmenter.py:cut_and_merge_windows, segment_and_transcribe): "
        "Slices long audio at minimum-RMS energy pauses into <=28s windows, transcribes with WhisperMLX, and clamps "
        "monotonic non-overlapping boundaries.\n"
        "(3) Four-Dimensional Quality Detectors D1–D4 (quality/detectors.py:evaluate_segment): Computes held-out MMS-1B-all "
        "CTC CER (preserving Devanagari vowel signs Mc/Mn), duration_ratio, clipping_fraction, silence_ratio, and translation "
        "adequacy, storing NULL when a metric is uncomputable.\n"
        "(4) Verified Selective Repair with Immutable Versioning (quality/policy.py:RepairPolicy, quality/repair.py:RepairEngine): "
        "Executes Rule-Based Policy v0 (max_attempts=2), saves candidate audio to seg_NNN_v2.wav, and commits only if "
        "verify_candidate() confirms fewer defect flags without CER regression.\n"
        "(5) Interactive FastAPI Waveform Studio & Unified CLI (app/main.py, app/worker.py, cli.py): Non-blocking HTTP 202 "
        "job queue, HTML5 Canvas waveform rendering, inline translation editing, single-segment regeneration, and WAV/SRT export."
    )

    # Section 3.3 Code Quality and Optimization (P20)
    orig_p[20].text = ""
    r = orig_p[20].add_run("3.3 Code Quality and Performance Optimization — ")
    r.bold = True
    orig_p[20].add_run(
        "The codebase enforces strict separation between pipeline/, quality/, ai/, and app/, passes `.venv/bin/ruff check .` "
        "with zero warnings, and uses typed dataclasses/Pydantic models throughout. "
        "Measurable Improvement 1 (ModelRegistry Warm Caching, ai/registry.py): Before caching, cold-loading WhisperMLX, "
        "NLLB-200, MMSTTS, and MMS-1B-all per job on fleurs_en_val_1548.wav (hi) took 53.578 s. After implementing lazy "
        "singleton + per-language VITS caching in ModelRegistry, warm execution on the exact same clip dropped to 4.734 s "
        "(an 11.32x speedup, -91.2% latency) at a steady 7,549.84 MB RSS. "
        "Measurable Improvement 2 (Non-Autoregressive VITS Default): Switching batch synthesis from autoregressive ChatterboxTTS "
        "(mean 31.63s hi / 47.35s fr TTS-only in E0, with French tail loops up to 4.80x duration ratio) to MMS-TTS VITS reduced "
        "full-job wall time to 5.52s (hi) and 6.98s (fr) while reducing mean French in-loop CER from 28.82% to 5.92%."
    )

    # Section 3.4 Deviations from the Design (P21)
    orig_p[21].text = ""
    r = orig_p[21].add_run("3.4 Deviations from the Section 2 Design — ")
    r.bold = True
    orig_p[21].add_run(
        "(1) Explicit User-Edit Detection in regenerate_single_segment() (app/worker.py:373): In v1 design, manual segment "
        "regeneration shared the same relative CER comparison against v1 as unedited retries; changed in as-built so explicit "
        "user text edits (PATCH + POST /regenerate) commit v2 whenever v2 passes absolute defect gates (fixing Bug 2). "
        "(2) Per-Language MMS-TTS Dictionary Cache in ModelRegistry (ai/registry.py): v1 class diagram held a single _tts slot; "
        "expanded to a language-keyed cache (_mms_tts_by_lang) so alternating Hindi and French jobs avoid 1.4s checkpoint reloads. "
        "(3) Pre-ffprobe Magic-Byte Header Verification (pipeline/ingest.py): Added explicit magic-byte checks before ffprobe "
        "so spoofed .txt-as-.wav files deterministically return HTTP 415 INVALID_SIGNATURE."
    )
    orig_p[22].text = "Evidence: review/phase1/checkpoints.md, review/phase1/improvement.md, review/phase1/deviations.md, and screenshots in review/phase1/screenshots/{c1,c2,c3}/ (Weeks 8–14)."

    # Section 4.1 Testcase Design (P24 + TBL06)
    orig_p[24].text = ""
    r = orig_p[24].add_run("4.1 Testcase Design (T01–T32) — ")
    r.bold = True
    orig_p[24].add_run(
        "Table 6 presents all 32 automated pytest test cases (review/phase1/testcases.csv) covering positive, negative, "
        "boundary, API, and real-model end-to-end integration scenarios across R1–R12."
    )
    tc_rows = []
    with (ROOT / "review" / "phase1" / "testcases.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tc_rows.append(
                [
                    f"{row['test_id']} ({row['type']})",
                    row["requirement_id"],
                    row["input"],
                    row["expected"],
                    row["actual"],
                    row["result"],
                ]
            )
    _populate_docx_table(doc.tables[6], tc_rows, font_size_pt=7.8)

    # Section 4.2 Test Summary (P25)
    orig_p[25].text = ""
    r = orig_p[25].add_run("4.2 Test Summary and Statement Coverage — ")
    r.bold = True
    orig_p[25].add_run(
        "Executed via `.venv/bin/pytest -v --junitxml=review/phase1/junit.xml --cov=pipeline --cov=quality --cov=app`: "
        "32 total tests collected, 32 passed (100% pass rate), 0 failed, 0 skipped in 45.41s. "
        "Overall statement coverage across pipeline/, quality/, and app/ reached 86% (1,049 statements, 142 missed), "
        "with quality/repair.py at 95%, pipeline/reconstruct.py at 94%, quality/policy.py at 90%, quality/detectors.py at 89%, "
        "app/models.py at 98%, and app/db.py at 88% (review/phase1/coverage.txt)."
    )

    # Section 4.3 Bugs Found and Fixed (P26 + TBL07 + P27 screenshots)
    orig_p[26].text = ""
    r = orig_p[26].add_run("4.3 Bugs Found and Fixed — ")
    r.bold = True
    orig_p[26].add_run(
        "Table 7 documents the two real bugs encountered during development and integration testing, their one-line "
        "root causes, fixes, and regression tests (review/phase1/bugs.md)."
    )
    bug_rows = [
        [
            "Bug 1: experiments/runlog.py:_git_tree() silently staged untracked files in live git repo",
            "_git_tree() executed `git add -A` directly on the live .git/index to compute a working-tree SHA-1 hash.",
            "Seed a temporary GIT_INDEX_FILE inside tempfile.TemporaryDirectory() and run `git write-tree` without touching the live index (commit f3ea168).",
            "Reproduced after the fix by re-introducing the defect (branch repro/bug-1); captured logs review/phase1/bug_evidence/bug1_before.log & bug1_after.log (regression tests T26, T27).",
        ],
        [
            "Bug 2: app/worker.py:regenerate_single_segment() rolled back user-edited segment audio after PATCH",
            "`new_tgt_text.strip() != srow['tgt_text'].strip()` evaluated to False when PATCH /segments/{idx} had already saved the edited text to SQLite before POST /regenerate.",
            "Updated app/worker.py:373 so explicit `new_tgt_text` payloads on /regenerate set `text_edited = True` and accept v2 whenever `not cand_rep.empty_audio`.",
            "Reproduced after the fix by re-introducing the defect (branch repro/bug-2); captured logs review/phase1/bug_evidence/bug2_before.log & bug2_after.log (regression test T21).",
        ],
    ]
    _populate_docx_table(doc.tables[7], bug_rows, font_size_pt=8.5)

    p27 = orig_p[27]
    p27.text = ""
    c_p = _add_image_to_paragraph(
        p27,
        ROOT / "review" / "phase1" / "screenshots" / "bug1_before.png",
        "Figure 4.1: Bug 1 — reproduced after the fix by re-introducing the defect (branch repro/bug-1); rendered from bug_evidence/bug1_before.log",
        max_width_in=5.8,
    )
    c_p = _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "bug2_before.png",
        "Figure 4.2: Bug 2 — reproduced after the fix by re-introducing the defect (branch repro/bug-2); rendered from bug_evidence/bug2_before.log",
        max_width_in=5.8,
    )
    _add_image_to_paragraph(
        c_p,
        ROOT / "review" / "phase1" / "screenshots" / "bug2_after.png",
        "Figure 4.3: Bug 2 — regression test T21 on the fixed code; rendered from bug_evidence/bug2_after.log",
        max_width_in=5.8,
    )

    # Section 4.4 Integration of Module-1 and Module-2 (P28)
    orig_p[28].text = ""
    r = orig_p[28].add_run("4.4 Integration of Module-1 and Module-2 — ")
    r.bold = True
    orig_p[28].add_run(
        "Module-1 (pipeline/) and Module-2 (quality/) integrate through three typed SQLite/filesystem contracts in "
        "app/worker.py: Module-1's segment_and_transcribe(), NLLB.translate(), and MMSTTS.synthesize() populate `segments` "
        "and `seg_NNN_v1.wav`; Module-2's evaluate_segment() writes `quality_reports` (D1–D4) and RepairEngine.run_segment_repair() "
        "synthesizes `seg_NNN_v2.wav`, verifies improvement via verify_candidate(), updates `segments.active_version`, and logs "
        "`repair_actions`; finally Module-1's reconstruct_timeline() and write_srt() assemble the active audio versions into "
        "master WAV and SRT exports. Across 40 FLEURS validation jobs (20 clips x 2 langs) + 2 multi-minute LibriSpeech-Long "
        "dev-clean jobs (128104_0001.flac, 64.90s), Module-2 automatically detected and repaired Segment #4 on lsl_dev_128104_0001_fr "
        "(reducing CER from 0.5714 to 0.0000 on v2) and resolved the PATCH/regenerate state hand-off bug (Bug 2)."
    )
    orig_p[29].text = "Evidence: review/phase1/junit.xml, review/phase1/test_report.txt, review/phase1/coverage.txt, review/phase1/testcases.csv, review/phase1/bugs.md, and review/phase1/integration.md (Weeks 10–14)."

    # Section 5.1 Individual Contribution (P31)
    orig_p[31].text = ""
    r = orig_p[31].add_run("5.1 Individual Contribution — ")
    r.bold = True
    orig_p[31].add_run(
        "Kartik Raghuvanshi personally designed, implemented, and verified the complete Phase-1 system: "
        "(Weeks 1–3) 123-paper literature survey including the 4 guide papers, SHA-256-verified dataset acquisition "
        "(10 FLEURS shards + LibriSpeech-Long dev-clean), split-hygiene manifests, and Bug 1 fix in experiments/runlog.py; "
        "(Weeks 4–6) requirements R1–R12, v1 architecture/DFD/UML/flowchart diagrams, and E0 pilot benchmark; "
        "(Weeks 7–10) Module-1 media pipeline (pipeline/ingest.py, segmenter.py, reconstruct.py), Module-2 quality detectors "
        "and verified selective repair engine (quality/detectors.py, policy.py, repair.py), and ModelRegistry caching (11.32x speedup); "
        "(Weeks 11–14) FastAPI + HTML5 Canvas waveform review studio (app/), unified CLI (cli.py), 42-job integration benchmark, "
        "Bug 2 fix, and the 32-test automated pytest suite (86% statement coverage)."
    )

    # Section 5.2 Phase-2 Pending-Work Plan (P32 + TBL08)
    orig_p[32].text = ""
    r = orig_p[32].add_run("5.2 Phase-2 Pending-Work Plan (Remaining 30% — Direction A') — ")
    r.bold = True
    orig_p[32].add_run(
        "Phase-1 delivers the complete baseline system (70% overall project completion) using deterministic Rule-Based "
        "Policy v0. Table 8 details the remaining 30% planned for Phase-2 (Weeks 1–12 of Semester 2)."
    )
    p2_rows = [
        [
            "WP1: Oracle Stage-Substitution Dataset & True Fault Attribution Labels (~10%)",
            "High (P0)",
            "On FLEURS validation parallel clips, substitute gold ASR transcript (gold_en) and gold translation (gold_hi, gold_fr) one stage at a time to measure marginal ΔCER and ΔchrF, producing ground-truth stage-fault labels (e_ASR, e_MT, e_TTS).",
            "Phase-2 Weeks 1–3",
        ],
        [
            "WP2: Learned Stage-Attribution Classifier vs. Rule-Based Policy v0 (~8%)",
            "High (P0)",
            "Train a lightweight calibrated classifier over detector features (D1–D4, ASR log-probs, NLLB token entropy, length ratio) to predict fault stage and compare precision/recall/F1 against Phase-1 Rule-Based Policy v0.",
            "Phase-2 Weeks 4–6",
        ],
        [
            "WP3: Budgeted Selective-Repair Knapsack Policy (~6%)",
            "High (P0)",
            "Formulate episode-level selective repair under compute budget B (max retry seconds per minute of audio), prioritizing segments with highest expected ΔQ / cost ratio.",
            "Phase-2 Weeks 7–9",
        ],
        [
            "WP4: Held-Out Test Split Evaluation & Ablation Study (~6%)",
            "High (P0)",
            "Unfreeze FLEURS test and LibriSpeech-Long test-clean for a single pre-registered evaluation comparing Open-Loop Cascade vs. Policy v0 vs. Direction A' Learned Attribution + Knapsack.",
            "Phase-2 Weeks 10–12",
        ],
    ]
    _populate_docx_table(doc.tables[8], p2_rows, font_size_pt=8.5)

    # Section 5.3 Challenges and Learnings (P34)
    orig_p[34].text = ""
    r = orig_p[34].add_run("5.3 Challenges and Learnings — ")
    r.bold = True
    orig_p[34].add_run(
        "The hardest technical challenge was diagnosing cross-stage failure modes and Python/MPS runtime constraints "
        "on Apple Silicon: (1) resolving the Python 3.12 vs. numba==0.61.2 ABI conflict in resemble-perth by engineering "
        "a dual-venv JSON-RPC worker (.venv-tts) for ChatterboxTTS; (2) discovering via our E0 pilot that autoregressive "
        "ChatterboxTTS suffers alignment token-6486 repetition loops on French utterances (inflating duration ratio to 4.80x "
        "and CER to 134.3%), which motivated integrating non-autoregressive VITS (MMS-TTS) and our D1+D2 quality gates; and "
        "(3) preserving Devanagari vowel signs (Unicode categories Mc/Mn) during CER normalization so Indic scripts are "
        "evaluated accurately."
    )

    # Section 5.4 Viva Preparation (P35–P40)
    orig_p[35].text = "5.4 Viva Preparation Summary (Full notes in review/phase1/viva_prep.md):"
    orig_p[35].runs[0].bold = True
    orig_p[36].text = (
        "Why this design & alternatives rejected: Cascaded pipeline with explicit intermediate checkpoints (enabling segment-level "
        "inspection and stage-specific repair) vs. black-box direct S2ST; independent MMS-1B-all CTC evaluator vs. circular Whisper evaluation; "
        "immutable versioned segment files (seg_NNN_vK.wav) + SQLite WAL vs. destructive in-place overwrites."
    )
    orig_p[37].text = (
        "How each diagram maps to code: architecture.png & dfd_level1.png map directly to pipeline/{ingest,segmenter,reconstruct}.py "
        "and quality/{detectors,policy,repair}.py; flowchart.png maps to RepairPolicy.decide() and verify_candidate(); "
        "uml_class.png & uml_sequence.png map to app/{db,models,worker,main}.py and ai/registry.py."
    )
    orig_p[38].text = (
        "Key algorithms & complexity: Energy-aware Cut & Merge windowing runs in O(N) samples over 20 ms RMS frames; "
        "Levenshtein WER/CER runs in O(|R|·|H|) dynamic programming per segment; Rule-Based Policy v0 + bounded selective repair "
        "executes at most K <= 2 retries per flagged segment (O(S·K) bounded model calls for S segments)."
    )
    orig_p[39].text = (
        "Bugs found & root causes: Bug 1 in experiments/runlog.py:_git_tree() (`git add -A` mutated live .git/index → fixed with "
        "temporary GIT_INDEX_FILE); Bug 2 in app/worker.py:regenerate_single_segment() (false rollback after PATCH text edit → "
        "fixed by explicit text_edited detection, verified by test_T21)."
    )
    orig_p[40].text = (
        "What is left for Phase-2 (Direction A'): Oracle stage-substitution dataset generation on FLEURS validation, learned "
        "stage-attribution classifier (predicting ASR vs. MT vs. TTS fault cause), budgeted knapsack repair policy, and single-shot "
        "evaluation on held-out FLEURS test and LibriSpeech-Long test-clean splits."
    )

    # Table 9 Declaration signatures
    t9 = doc.tables[9]
    _set_cell_text(
        t9.rows[1].cells[0],
        "Kartik Raghuvanshi\nDate: [TO FILL: Review date]",
        bold=False,
        font_size_pt=10.0,
    )
    _set_cell_text(
        t9.rows[1].cells[1],
        "[TO FILL: Faculty guide]\nDate: [TO FILL: Review date]",
        bold=False,
        font_size_pt=10.0,
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"[OK] Saved {OUT_DOCX.relative_to(ROOT)} ({OUT_DOCX.stat().st_size} bytes)")


def _set_shape_text(shape, text: str, font_size_pt: float | None = None, bold: bool | None = None, color_rgb: tuple[int, int, int] | None = None) -> None:
    if not shape.has_text_frame:
        return
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line
        if font_size_pt is not None:
            run.font.size = PptPt(font_size_pt)
        if bold is not None:
            run.font.bold = bold
        if color_rgb is not None:
            run.font.color.rgb = PptRGBColor(*color_rgb)


def _replace_shape_with_picture(slide, shape, img_path: Path, pad_in: float = 0.06) -> None:
    box_l = shape.left.inches + pad_in
    box_t = shape.top.inches + pad_in
    box_w = max(0.5, shape.width.inches - 2 * pad_in)
    box_h = max(0.5, shape.height.inches - 2 * pad_in)
    # Clear placeholder text
    if shape.has_text_frame:
        shape.text_frame.text = ""
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = w_px / max(h_px, 1)
    box_aspect = box_w / box_h
    if aspect >= box_aspect:
        pic_w = box_w
        pic_h = box_w / aspect
    else:
        pic_h = box_h
        pic_w = box_h * aspect
    pic_l = box_l + (box_w - pic_w) / 2.0
    pic_t = box_t + (box_h - pic_h) / 2.0
    slide.shapes.add_picture(
        str(img_path),
        PptInches(pic_l),
        PptInches(pic_t),
        width=PptInches(pic_w),
        height=PptInches(pic_h),
    )


def _fill_pptx_table(table, rows_data: list[list[str]], font_size_pt: float = 10.5) -> None:
    for ri, row_vals in enumerate(rows_data, start=1):
        if ri >= len(table.rows):
            break
        for ci, val in enumerate(row_vals):
            if ci < len(table.columns):
                cell = table.cell(ri, ci)
                cell.text = ""
                p = cell.text_frame.paragraphs[0]
                r = p.add_run()
                r.text = str(val)
                r.font.size = PptPt(font_size_pt)


def _load_testcases() -> dict[str, dict[str, str]]:
    """Rows of the generated review/phase1/testcases.csv keyed by test_id (built by scripts/build_testcases.py)."""
    with (ROOT / "review" / "phase1" / "testcases.csv").open("r", encoding="utf-8") as f:
        return {r["test_id"]: r for r in csv.DictReader(f)}


def _set_speaker_notes(slide, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text


def build_presentation_pptx() -> None:
    prs = pptx.Presentation(str(PPTX_TEMPLATE))
    footer_str = "OMNICAST Phase-1 Review  |  Kartik Raghuvanshi  |  [TO FILL: SRN]"

    # Slide 1: Title
    s1 = prs.slides[0]
    _set_shape_text(
        s1.shapes[2],
        "OMNICAST: An End-to-End AI Studio for Long-Form Audio Production and Multilingual Distribution",
        font_size_pt=20,
        bold=True,
    )
    _set_shape_text(
        s1.shapes[3],
        "Kartik Raghuvanshi (kartikr0003@gmail.com)  |  [TO FILL: SRN]  |  [TO FILL: Programme, semester, section]\n"
        "Faculty guide: [TO FILL: Faculty guide]   •   Phase-1 Review (70% Complete — Checkpoints C1, C2, C3 Tagged)\n"
        "REVA University  |  [TO FILL: Review date]",
        font_size_pt=13,
    )
    _set_speaker_notes(
        s1,
        "Good morning panel. I am presenting OMNICAST, an end-to-end local AI studio for long-form multilingual audio "
        "dubbing (Module-1) and closed-loop per-segment quality verification & selective repair (Module-2).",
    )

    # Slide 2: Problem Statement and Literature Gaps
    s2 = prs.slides[1]
    _set_shape_text(s2.shapes[3], footer_str, font_size_pt=10)
    _set_shape_text(
        s2.shapes[6],
        "• Problem: Standard speech-to-speech cascades (ASR → MT → TTS) run open-loop: an ASR entity mistake, "
        "an NLLB translation expansion (>2x speaking rate), or an autoregressive TTS alignment tail loop "
        "(observed in our E0 pilot on French clips 1514 & 1531 with duration ratio 4.80x and CER 134.3%) silently "
        "corrupts long-form dubbed audio.\n\n"
        "• Users & Impact: Educators, podcasters, and regional creators localizing 10–60 min English episodes into "
        "Hindi (hi) and French (fr) cannot manually audit every second.\n\n"
        "• Measurable Outcome: Automated D1–D4 quality gating + verified selective repair achieving 5.92% mean CER (fr), "
        "9.90% mean CER (hi), and an 11.32x warm-cached speedup (53.58s → 4.73s).",
        font_size_pt=12.5,
    )
    _set_shape_text(
        s2.shapes[9],
        "• Gap 1 (Open-Loop Cascade Fragility): WhisperX (Bain 2023), NLLB-200 (2022), and SeamlessM4T (2023) execute "
        "single-pass generation without per-segment acoustic/timing/CER verification.\n\n"
        "• Gap 2 (Unverified Retry Without Rollback): Isometric MT works (Lakew 2021) constrain text length heuristically "
        "but never verify synthesized audio via an independent CTC ASR evaluator with versioned rollback.\n\n"
        "• Addressed by OMNICAST: Phase-1 closes Gaps 1 & 2 via Module-1 + Module-2 (D1–D4 detectors + Rule-Based Policy v0 + "
        "verified v1→v2 rollback). Phase-2 (Direction A') addresses learned stage attribution via oracle substitution.",
        font_size_pt=12.5,
    )
    _set_speaker_notes(
        s2,
        "Highlight our empirical E0 discovery: ChatterboxTTS suffered alignment token-6486 loops on French clips 1514 & 1531, "
        "proving why closed-loop verification (Module-2) is essential.",
    )

    # Slide 3: Literature Survey (123 papers surveyed; 4 key rows in 5x4 table)
    s3 = prs.slides[2]
    _set_shape_text(s3.shapes[3], footer_str, font_size_pt=10)
    s3_rows = [
        [
            "WhisperX (Bain et al., INTERSPEECH 2023) [Guide Paper]",
            "Forced alignment + VAD Cut & Merge into <=30s ASR windows",
            "Eliminates long-form timestamp drift & hallucinations",
            "ASR-only; no downstream MT/TTS timing or content repair",
        ],
        [
            "LongSpeech (Lv et al., arXiv 2026) & MultiAct (Yasuda et al., IEEE 2025) [Guide Papers]",
            "506h–586h long-form audio benchmarks & multi-resolution grounding",
            "Quantifies severe temporal degradation in long-form audio models",
            "Diagnostic/captioning only; no generative dubbing repair loop",
        ],
        [
            "ZeST (Elizalde et al., IEEE 2025) [Guide Paper] & SeamlessM4T (Meta 2023)",
            "SSL unit-based & unified multimodal S2ST architectures",
            "End-to-end multilingual speech translation capability",
            "Black-box output; cannot edit intermediate text or repair single stage",
        ],
        [
            "Meta MMS (Pratap et al., JMLR 2024) & NLLB-200 (2022)",
            "MMS-1B-all CTC ASR + VITS TTS (1,100+ langs) + NLLB-200 MT",
            "Fast VITS synthesis (RTF ~0.09) + disjoint CTC evaluator",
            "Open-loop without duration-ratio gating or selective retry policy",
        ],
    ]
    _fill_pptx_table(s3.shapes[4].table, s3_rows, font_size_pt=10.0)
    _set_speaker_notes(
        s3,
        "We surveyed 123 papers in research/literature_review.csv, including all 4 faculty-guide papers (WhisperX, LongSpeech, MultiAct, ZeST).",
    )

    # Slide 4: Requirements (R1–R12 summarized in 4 grouped rows of the 5x4 table)
    s4 = prs.slides[3]
    _set_shape_text(s4.shapes[3], footer_str, font_size_pt=10)
    s4_rows = [
        [
            "R1, R9, R11",
            "Validate WAV/MP3/FLAC/M4A (magic bytes + ffprobe + decode, <=200 MB, <=60 min); reject corrupt files (HTTP 400/413/415); preserve 0o444 originals locally.",
            "Functional & Non-Functional",
            "Must-Have (P0) — Verified by T01–T09, T20",
        ],
        [
            "R2, R3, R4, R8",
            "Segment & transcribe English audio (<=28s Cut & Merge + WhisperMLX), translate (NLLB-200 hi/fr), synthesize TTS, reconstruct -18 dBFS WAV + monotonic .srt.",
            "Functional (Module-1)",
            "Must-Have (P0) — Verified by T10–T12, T22",
        ],
        [
            "R5, R6",
            "Per-segment detectors D1 (MMS-1B CER <=0.35), D2 (duration ratio [0.45, 2.20]), D3 (clip/silence), D4 (adequacy) + Policy v0 verified repair (max 2 attempts, rollback if worse).",
            "Functional (Module-2)",
            "Must-Have (P0) — Verified by T13–T17, T28–T32",
        ],
        [
            "R7, R10, R12",
            "Async HTTP 202 JobWorker + FastAPI waveform review studio (play, inspect flags, edit text, regenerate) + YAML-driven ModelRegistry.",
            "Functional & Non-Functional",
            "Must-Have (P0) — Verified by T18, T19, T21",
        ],
    ]
    _fill_pptx_table(s4.shapes[4].table, s4_rows, font_size_pt=10.0)
    _set_speaker_notes(
        s4,
        "All 12 requirements R1–R12 are traced bidirectionally in design/traceability.csv to production functions and 32 automated tests.",
    )

    # Slide 5: System Design
    s5 = prs.slides[4]
    _set_shape_text(s5.shapes[3], footer_str, font_size_pt=10)
    _replace_shape_with_picture(s5, s5.shapes[5], ROOT / "design" / "as_built" / "architecture.png")
    _set_shape_text(
        s5.shapes[8],
        "1. Dual TTS + Disjoint CTC Evaluator:\n"
        "• MMS-TTS VITS (RTF ~0.09) for fast deterministic batching + isolated .venv-tts JSON-RPC worker for Chatterbox.\n"
        "• Independent MMS-1B-all CTC ASR for D1 CER prevents circular Whisper self-evaluation.\n\n"
        "2. Immutable Versioned Audio + SQLite WAL:\n"
        "• Retries write seg_NNN_v2.wav without overwriting v1; failed repairs roll back in O(1) while keeping full audit history.",
        font_size_pt=11.5,
    )
    _set_speaker_notes(
        s5,
        "Walk through the 5 layers in architecture.png and explain why MMS-1B-all CTC is used as an independent evaluator.",
    )

    # Slide 6: Detailed Design: Flowchart, UML, DFD
    s6 = prs.slides[5]
    _set_shape_text(s6.shapes[3], footer_str, font_size_pt=10)
    _replace_shape_with_picture(s6, s6.shapes[5], ROOT / "design" / "as_built" / "flowchart.png")
    _replace_shape_with_picture(s6, s6.shapes[7], ROOT / "design" / "as_built" / "uml_class.png")
    _replace_shape_with_picture(s6, s6.shapes[9], ROOT / "design" / "as_built" / "dfd_level1.png")
    _set_shape_text(
        s6.shapes[10],
        "Bidirectional Traceability: R1→P1.0 Ingest (T01–T09) • R2–R4→P2.0–P4.0 Pipeline (T10–T12, T22) • R5–R6→P5.0–P6.0 Quality & Repair (T13–T17) • R7–R10→FastAPI/JobWorker (T19–T21).",
        font_size_pt=11.0,
    )
    _set_speaker_notes(
        s6,
        "Left: Module-2 repair flowchart; Center: UML class diagram; Right: Level-1 DFD with stores D1–D4.",
    )

    # Slide 7: Implementation Progress
    s7 = prs.slides[6]
    _set_shape_text(s7.shapes[3], footer_str, font_size_pt=10)
    _set_shape_text(s7.shapes[4], "Checkpoint C1 (tag: checkpoint-c1, 5d91cc1): Module-1 Pipeline", font_size_pt=14, bold=True)
    _set_shape_text(s7.shapes[5], "target: 32%  |  actual: 32%", font_size_pt=14, bold=True)
    _set_shape_text(s7.shapes[8], "Checkpoint C2 (tag: checkpoint-c2, e2e3fb2): Module-2 + 42-Job Batch", font_size_pt=14, bold=True)
    _set_shape_text(s7.shapes[9], "target: 54%  |  actual: 54%", font_size_pt=14, bold=True)
    _set_shape_text(s7.shapes[12], "Checkpoint C3 (tag: checkpoint-c3, 71a9bdc): Web Studio + 32 Tests", font_size_pt=14, bold=True)
    _set_shape_text(s7.shapes[13], "target: 70%  |  actual: 70%", font_size_pt=14, bold=True)
    _set_shape_text(
        s7.shapes[16],
        "Working across C1→C3: C1 CLI dubbing (hi/fr) → C2 D1–D4 detectors, Policy v0, v1→v2 repair & rollback on 20 FLEURS clips + 64.9s LibriSpeech-Long → C3 FastAPI waveform studio, 32/32 tests (86% cov).",
        font_size_pt=11.5,
    )
    _set_speaker_notes(
        s7,
        "Every checkpoint is a real git tag with saved logs, audio files, and 2x Playwright screenshots.",
    )

    # Slide 8: Key Features and Demo
    s8 = prs.slides[7]
    _set_shape_text(s8.shapes[3], footer_str, font_size_pt=10)
    _replace_shape_with_picture(s8, s8.shapes[5], ROOT / "review" / "phase1" / "screenshots" / "c3" / "02_upload_validation_error.png")
    _replace_shape_with_picture(s8, s8.shapes[7], ROOT / "review" / "phase1" / "screenshots" / "c3" / "05_repair_log.png")
    _replace_shape_with_picture(s8, s8.shapes[9], ROOT / "review" / "phase1" / "screenshots" / "c3" / "06_export.png")
    _set_shape_text(
        s8.shapes[12],
        "pipeline/{ingest,segmenter,reconstruct}.py + quality/{detectors,policy,repair}.py + app/worker.py: "
        "magic-byte validation, energy Cut & Merge, D1–D4 detectors, and verified v1→v2 selective repair.",
        font_size_pt=10.5,
    )
    _set_shape_text(
        s8.shapes[15],
        "ModelRegistry Warm Caching (ai/registry.py): Cold start 53.578s → Warm cached 4.734s on fleurs_en_val_1548.wav "
        "(11.32x speedup, -91.2% latency at 7,549.84 MB RSS).",
        font_size_pt=10.5,
    )
    _set_speaker_notes(
        s8,
        "Left screenshot: HTTP 415 spoofed-WAV rejection; Middle: autonomous segment #4 repair (CER 0.571 -> 0.000); Right: 67.84s reconstructed Hindi master waveform & WAV/SRT export.",
    )

    # Slide 9: Testing
    s9 = prs.slides[8]
    _set_shape_text(s9.shapes[3], footer_str, font_size_pt=10)
    _set_shape_text(s9.shapes[5], "32", font_size_pt=36, bold=True)
    _set_shape_text(s9.shapes[6], "testcases executed (86% coverage)", font_size_pt=13)
    _set_shape_text(s9.shapes[8], "32", font_size_pt=36, bold=True)
    _set_shape_text(s9.shapes[9], "passed (100% pass rate)", font_size_pt=13)
    _set_shape_text(s9.shapes[11], "0 / 2", font_size_pt=36, bold=True)
    _set_shape_text(s9.shapes[12], "0 failing (2 bugs caught & fixed)", font_size_pt=13)
    # Slide 9 rows are read from the generated testcases.csv (audit F-02) — never typed here.
    tc = _load_testcases()
    s9_rows = [
        [f"{tid} ({tc[tid]['type']})", tc[tid]["input"], tc[tid]["expected"], tc[tid]["actual"], tc[tid]["result"]]
        for tid in ("T07", "T17", "T22")
    ]
    _fill_pptx_table(s9.shapes[13].table, s9_rows, font_size_pt=9.5)
    _set_speaker_notes(
        s9,
        "All 32 tests run via pytest with JUnit XML (review/phase1/junit.xml) and 86% statement coverage across pipeline, quality, and app.",
    )

    # Slide 10: Debugging and Integration
    s10 = prs.slides[9]
    _set_shape_text(s10.shapes[3], footer_str, font_size_pt=10)
    _replace_shape_with_picture(s10, s10.shapes[5], ROOT / "review" / "phase1" / "screenshots" / "bug2_before.png")
    _replace_shape_with_picture(s10, s10.shapes[7], ROOT / "review" / "phase1" / "screenshots" / "bug2_after.png")
    _set_shape_text(
        s10.shapes[10],
        "• Bug 1 (runlog.py:_git_tree): `git add -A` mutated live .git/index → Fixed using temporary GIT_INDEX_FILE (T26, T27).\n"
        "• Bug 2 (worker.py:regenerate_single_segment): Rolled back user-edited text after PATCH because srow['tgt_text'] already matched new_tgt_text → Fixed explicit text_edited check (T21).",
        font_size_pt=10.5,
    )
    _set_shape_text(
        s10.shapes[13],
        "• Module-1 ↔ Module-2 Contracts: SegmentRecord → QualityReport (D1–D4) → RepairAction (v1/v2 commit or rollback) → Reconstructed WAV + SRT.\n\n"
        "• Batch Verification: Executed across 20 FLEURS validation clips x 2 langs (40 jobs: WER 4.45%, chrF 56.29 hi / 65.94 fr, CER 9.90% hi / 5.92% fr) + 64.90s LibriSpeech-Long dev-clean (9 segments, autonomous fr seg #4 repair CER 0.571 → 0.000).\n\n"
        "• Zero Test-Split Leakage: 0 reads of FLEURS test or LibriSpeech-Long test-*.",
        font_size_pt=11.5,
    )
    _set_speaker_notes(
        s10,
        "Left: Bug 2 reproduced after the fix by re-introducing the defect on branch repro/bug-2 (real pytest log). Right: the same test on the fixed code. Both figures are rendered from captured log files whose SHA-256 and commit appear in the footer.",
    )

    # Slide 11: My Contribution and Phase-2 Plan
    s11 = prs.slides[10]
    _set_shape_text(s11.shapes[3], footer_str, font_size_pt=10)
    _set_shape_text(
        s11.shapes[6],
        "Kartik Raghuvanshi (Solo Developer — 100% of Phase-1):\n"
        "• Weeks 1–3: 123-paper survey (incl. 4 guide papers), SHA-256 dataset acquisition (10 FLEURS shards + LibriSpeech-Long dev-clean), split-hygiene guards, Bug 1 fix.\n"
        "• Weeks 4–6: Requirements R1–R12, 7 Mermaid diagrams (design/v1/), E0 pilot benchmark.\n"
        "• Weeks 7–10: Module-1 pipeline (ingest, segmenter, reconstruct), Module-2 detectors D1–D4 + Policy v0 + verified repair, ModelRegistry caching (11.32x speedup).\n"
        "• Weeks 11–14: FastAPI waveform studio, CLI, 42-job dev integration batch, Bug 2 fix, 32-test suite (86% coverage).",
        font_size_pt=11.5,
    )
    s11_rows = [
        [
            "WP1: Oracle Stage-Substitution Dataset (~10%)",
            "Substitute gold_en & gold_hi/fr on FLEURS val to measure marginal ΔCER/ΔchrF and label true stage faults (e_ASR, e_MT, e_TTS).",
            "Phase-2 Weeks 1–4",
        ],
        [
            "WP2: Learned Stage-Attribution Classifier (~10%)",
            "Train calibrated classifier on D1–D4 + model confidence features to beat Rule-Based Policy v0 precision/recall.",
            "Phase-2 Weeks 5–8",
        ],
        [
            "WP3: Budgeted Knapsack Repair & Held-Out Test (~10%)",
            "Optimize expected ΔQ/cost under budget B and run single-shot evaluation on FLEURS test & LibriSpeech-Long test-clean.",
            "Phase-2 Weeks 9–12",
        ],
    ]
    _fill_pptx_table(s11.shapes[7].table, s11_rows, font_size_pt=9.5)
    _set_speaker_notes(
        s11,
        "Emphasize the clean distinction between Phase-1 (Rule-Based Policy v0 baseline, 70% complete) and Phase-2 (Direction A': learned stage attribution via oracle substitution + budgeted knapsack).",
    )

    # Slide 12: Learnings and Thank You
    s12 = prs.slides[11]
    _set_shape_text(s12.shapes[3], footer_str, font_size_pt=10)
    _set_shape_text(
        s12.shapes[6],
        "• Hardest Problem: Resolving cross-stage failure modes & Apple Silicon MPS constraints—specifically isolating "
        "ChatterboxTTS (Python 3.11 numba ABI) in a JSON-RPC subprocess worker and diagnosing its French alignment token-6486 "
        "repetition tail loops (4.80x duration ratio, 134.3% CER in E0).\n"
        "• What Worked: Integrating non-autoregressive VITS (MMS-TTS, RTF ~0.09, zero tail loops), preserving Devanagari vowel "
        "signs (Mc/Mn) in CER normalization, and enforcing verified v1→v2 rollback via an independent MMS-1B-all CTC evaluator.",
        font_size_pt=12.0,
    )
    _set_shape_text(
        s12.shapes[8],
        "kartikr0003@gmail.com  |  Local Git Repository: OMNICAST (tags: checkpoint-c1, checkpoint-c2, checkpoint-c3)",
        font_size_pt=13.0,
    )
    _set_speaker_notes(
        s12,
        "Thank the panel and invite questions. Ready to run live CLI, live FastAPI review studio, or pytest suite on request.",
    )

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"[OK] Saved {OUT_PPTX.relative_to(ROOT)} ({OUT_PPTX.stat().st_size} bytes)")


def build_number_trace_csv() -> None:
    rows = [
        ["Literature papers surveyed & verified", "123", "research/literature_review.csv", "wc -l research/literature_review.csv (124 lines incl. header)", "Report §1.2, Slide 3, viva_prep.md"],
        ["Supervisor-provided guide papers integrated", "4", "research/literature_review.csv", "Rows 120–123 (WhisperX, LongSpeech, MultiAct, ZeST)", "Report §1.2, Slide 3"],
        ["FLEURS parquet shards verified", "10", "datasets/manifests/validation_report.json", "fleurs_row_count=2979 across 5 langs x 2 splits", "Report §5.1, viva_prep.md"],
        ["FLEURS parallel 5-language utterances", "651", "datasets/manifests/validation_report.json", "fleurs_parallel_row_count=651 (272 val, 379 test)", "viva_prep.md"],
        ["LibriSpeech-Long dev-clean manifest rows", "960", "datasets/manifests/validation_report.json", "librispeech_long_row_count=960", "viva_prep.md"],
        ["Validation vs. test split overlap count", "0", "datasets/manifests/validation_report.json", "split_overlap_count=0", "Report §5.1, Slide 10, viva_prep.md"],
        ["E0 Pilot WhisperMLX English WER (mean / median)", "0.0508 / 0.0351", "experiments/results/metrics.json", "by_lang.hi.asr_wer.mean=0.0508, p50=0.0351", "viva_prep.md"],
        ["E0 Pilot NLLB-200 corpus chrF (hi / fr)", "59.59 / 72.96", "experiments/results/metrics.json", "by_lang.hi.mt_corpus_chrf=59.59, by_lang.fr.mt_corpus_chrf=72.96", "Report §2.3, viva_prep.md"],
        ["E0 Pilot ChatterboxTTS mean latency & RTF (hi / fr)", "31.63s (RTF 3.81) / 47.35s (RTF 3.07)", "experiments/results/metrics.json", "by_lang.hi.tts_seconds.mean=31.63, by_lang.fr.tts_seconds.mean=47.35", "Report §3.3, improvement.md"],
        ["E0 Pilot ChatterboxTTS French tail-loop max duration ratio & CER", "4.802 / 1.3431", "experiments/results/metrics.json", "by_lang.fr.dur_ratio.max=4.8024, tts_cer_inloop.max=1.3431", "Report §1.1, §2.3, Slide 2, Slide 12"],
        ["E0 Pilot combined peak RSS (main + tts worker)", "8.523 GB (5.265 + 3.258 GB)", "experiments/results/metrics.json", "main_peak_rss_gb=5.265, tts_worker_peak_rss_gb=3.258", "viva_prep.md"],
        ["ModelRegistry cold-start wall time on fleurs_en_val_1548.wav (hi)", "53.578 s", "review/phase1/pilot_metrics.json", "caching_improvement_benchmark.cold_start_wall_seconds=53.578", "Report §1.1, §3.3, Slide 8, improvement.md"],
        ["ModelRegistry warm-cached wall time on fleurs_en_val_1548.wav (hi)", "4.734 s", "review/phase1/pilot_metrics.json", "caching_improvement_benchmark.warm_cached_wall_seconds=4.734", "Report §1.1, §3.3, Slide 8, improvement.md"],
        ["ModelRegistry warm-caching speedup factor", "11.32x", "review/phase1/pilot_metrics.json", "caching_improvement_benchmark.speedup_factor=11.32", "Report §1.1, §3.3, Slide 2, Slide 8, improvement.md"],
        ["Benchmark process RSS (cold / warm / batch peak)", "7549.84 MB / 7549.84 MB / 7982.20 MB", "review/phase1/pilot_metrics.json", "cold_rss_mb=7549.84, warm_rss_mb=7549.84, peak_rss_mb=7982.2", "Report §3.3, Slide 8, improvement.md"],
        ["Phase-1 Dev Batch size (FLEURS en_us validation)", "20 clips x 2 langs (40 jobs)", "review/phase1/pilot_metrics.json", "language_summaries.hi.n_clips=20, fr.n_clips=20", "Report §3.1, §4.4, Slide 10"],
        ["Phase-1 Dev Batch ASR WER (mean / median)", "0.0445 (4.45%) / 0.0", "review/phase1/pilot_metrics.json", "language_summaries.hi.asr_wer_mean=0.0445, median=0.0", "Slide 10, viva_prep.md"],
        ["Phase-1 Dev Batch MT chrF mean (hi / fr)", "56.29 / 65.94", "review/phase1/pilot_metrics.json", "language_summaries.hi.mt_chrf_mean=56.29, fr.mt_chrf_mean=65.94", "Slide 10, viva_prep.md"],
        ["Phase-1 Dev Batch in-loop TTS CER mean (hi / fr)", "0.0990 (9.90%) / 0.0592 (5.92%)", "review/phase1/pilot_metrics.json", "language_summaries.hi.tts_inloop_cer_mean=0.099, fr=0.0592", "Report §1.1, §3.3, Slide 2, Slide 10"],
        ["Phase-1 Dev Batch duration ratio mean (hi / fr)", "1.2359 / 1.0633", "review/phase1/pilot_metrics.json", "language_summaries.hi.duration_ratio_mean=1.2359, fr=1.0633", "improvement.md, viva_prep.md"],
        ["Phase-1 Dev Batch mean job wall seconds (hi / fr)", "5.522 s / 6.984 s", "review/phase1/pilot_metrics.json", "language_summaries.hi.wall_seconds_mean=5.522, fr=6.984", "Report §3.3, improvement.md"],
        ["LibriSpeech-Long dev-clean 128104_0001.flac source duration & segments", "64.90 s / 9 segments", "review/phase1/pilot_metrics.json", "librispeech_long_dev_clean.hi.src_duration_s=64.9, n_segments=9", "Report §3.1, §4.4, Slide 7, Slide 10"],
        ["LibriSpeech-Long 128104_0001_fr Segment #4 autonomous repair CER improvement", "0.5714 -> 0.0000 (v1 -> v2)", "storage/omnicast.db (repair_actions id=1)", "before.cer=0.5714 (flags=['content']) -> after.cer=0.0 (flags=[])", "Report §4.4, Slide 8, Slide 10"],
        ["Automated pytest test cases total / passed / failed", "32 / 32 / 0 (100% pass)", "review/phase1/junit.xml", "testsuite tests='32' failures='0' errors='0' time='45.41'", "Report §4.2, Slide 9, viva_prep.md"],
        ["Statement coverage across pipeline, quality, and app", "86% (1,049 stmts, 142 missed)", "review/phase1/coverage.txt", "TOTAL 1049 Stmts, 142 Miss, 86% Cover", "Report §4.2, Slide 9, viva_prep.md"],
        ["Checkpoint completion percentages (C1 / C2 / C3)", "32% / 54% / 70%", "review/phase1/checkpoints.md", "checkpoint-c1 (5d91cc1), checkpoint-c2 (e2e3fb2), checkpoint-c3 (71a9bdc)", "Report §3.1, Slide 7"],
    ]
    OUT_TRACE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_TRACE.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["claim", "value", "source_file", "source_line_or_query", "used_in"])
        writer.writerows(rows)
    print(f"[OK] Saved {OUT_TRACE.relative_to(ROOT)} ({len(rows)} traced claims)")


def verify_consistency() -> None:
    doc = docx.Document(str(OUT_DOCX))
    prs = pptx.Presentation(str(OUT_PPTX))

    # 1. Check for any unreplaced template bracket placeholders (excluding documented [TO FILL: ...])
    forbidden_template_markers = [
        "[Project title]",
        "[Student name]",
        "[SRN]",
        "[Programme, semester]",
        "[name]",
        "[Date]",
        "[ ]",
        "[Insert system architecture diagram]",
        "[Flowchart: main logic]",
        "[UML: class / sequence / use case]",
        "[DFD: level 0 and 1]",
        "[Screenshot: feature 1]",
        "[Screenshot: feature 2]",
        "[Screenshot: feature 3]",
        "[Before screenshot]",
        "[After screenshot]",
        "[Email]",
        "[GitHub repository link]",
    ]
    docx_texts = [p.text for p in doc.paragraphs] + [
        c.text for t in doc.tables for r in t.rows for c in r.cells
    ]
    pptx_texts = [
        sh.text
        for s in prs.slides
        for sh in s.shapes
        if sh.has_text_frame
    ] + [
        c.text
        for s in prs.slides
        for sh in s.shapes
        if sh.has_table
        for r in sh.table.rows
        for c in r.cells
    ]

    for marker in forbidden_template_markers:
        for t in docx_texts:
            assert marker not in t, f"Unreplaced marker {marker!r} found in DOCX: {t!r}"
        for t in pptx_texts:
            assert marker not in t, f"Unreplaced marker {marker!r} found in PPTX: {t!r}"

    # 2. Verify embedded images count in DOCX and PPTX
    docx_blip_count = len(doc.inline_shapes)
    pptx_pic_count = sum(1 for s in prs.slides for sh in s.shapes if sh.shape_type == 13)
    assert docx_blip_count >= 14, f"Expected >=14 embedded images in DOCX, got {docx_blip_count}"
    assert pptx_pic_count >= 9, f"Expected >=9 embedded images in PPTX, got {pptx_pic_count}"
    print(f"[AUDIT PASS] DOCX inline_shapes={docx_blip_count}, PPTX pictures={pptx_pic_count}, 0 unreplaced template markers.")


if __name__ == "__main__":
    build_report_docx()
    build_presentation_pptx()
    build_number_trace_csv()
    verify_consistency()
