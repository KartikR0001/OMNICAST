# Detailed Design (§2.2)

Date: 2026-11-07 (v1 baseline design)

Each diagram is authored in Mermaid (`design/v1/*.mmd`) and rendered to both `.svg` and 2× high-resolution `.png`.

1. **System Architecture (`architecture.{mmd,svg,png}`):** Shows how the Browser Review UI and CLI share the FastAPI service, background `JobWorker`, Module-1 media pipeline, Module-2 quality/repair engine, config-driven `ModelRegistry`, SQLite database, and versioned file stores.
2. **Pipeline & Repair Decision Flowchart (`flowchart.{mmd,svg,png}`):** Traces a job from media validation (`validate_media`) through Module-1 stages into the Module-2 closed-loop verification cycle (`evaluate_segment → Policy.decide → re-run stage → verify flags & CER → accept or rollback → attempts < 2 → HUMAN_REVIEW`).
3. **UML Class Diagram (`uml_class.{mmd,svg,png}`):** Defines the domain entities (`Project`, `Segment`, `QualityReport`, `RepairAction`), model wrapper contracts (`ComponentResult`, `WhisperMLX`, `NLLB`, `ChatterboxTTS`, `MMSTTS`, `MMSCTC`), and orchestration classes (`ModelRegistry`, `RepairPolicy`, `RepairEngine`).
4. **UML Sequence Diagram (`uml_sequence.{mmd,svg,png}`):** Captures the runtime interaction across upload (`POST /api/projects → 202 Accepted`), asynchronous worker execution across Module-1 and Module-2, live status polling (`GET /api/projects/{id}`), and final `WAV`/`SRT` export.
5. **UML Use Case Diagram (`uml_usecase.{mmd,svg,png}`):** Maps the Creator/Reviewer actor to the six core studio capabilities: upload media, monitor job progress, inspect flagged segments, edit translation text, trigger selective regeneration, and export deliverables.
6. **Data Flow Diagram — Level 0 Context (`dfd_level0.{mmd,svg,png}`):** Depicts external boundaries between the Creator/Reviewer, the OMNICAST Local Studio, and the Read-Only Local Model Weights Store (`R11` zero external network inference).
7. **Data Flow Diagram — Level 1 (`dfd_level1.{mmd,svg,png}`):** Decomposes OMNICAST into processes `1.0 Ingest` through `7.0 Export` interacting with data stores `D1 Originals` (read-only), `D2 Segments & Quality DB` (SQLite), `D3 Versioned Segment Audio`, and `D4 Repair Audit Log`.

