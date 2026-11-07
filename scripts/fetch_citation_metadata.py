"""Fetch bibliographic metadata for every paper named in the Phase-1 report/slides (audit finding F-03).

Bibliographic fields come from DOI content negotiation (doi.org, CSL-JSON) at run time; MMS (no DOI) uses the
JMLR landing page values recorded below with their URL. Quoted figures carry the exact location checked on the
primary source on the access date. Output: research/citation_table_verified.csv. The report/slides
literature rows are generated ONLY from that file (scripts/build_review_docs.py).
"""
from __future__ import annotations

import csv
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/citation_table_verified.csv"
ACCESS_DATE = "2026-11-07"

# key, citation_string (exact text used in docs), short_name, doi, landing_url, venue_note,
# quoted_figure, figure_location, approach, strength, limitation
PAPERS = [
    ("whisperx", "Bain et al. (2023)", "WhisperX", "10.21437/Interspeech.2023-78",
     "https://www.isca-archive.org/interspeech_2023/bain23_interspeech.html", "",
     "", "", "Long-form Whisper ASR with VAD Cut & Merge pre-segmentation, batched decoding and phoneme forced alignment",
     "Word-level timestamps for long-form audio; faster batched inference", "ASR stage only; no translation or speech generation"),
    ("longspeech", "Yang et al. (2026)", "LongSpeech", "10.1109/icassp55912.2026.11461821",
     "https://arxiv.org/abs/2601.13539", "Proceedings DOI (ICASSP 2026); arXiv 2601.13539",
     "over 100,000 speech segments, each approximately 10 minutes long", "arXiv abstract",
     "Benchmark for transcription, translation and understanding of long speech",
     "Large long-form evaluation set across several tasks", "Evaluates understanding/transcription; no speech generation or repair"),
    ("multiact", "Zhang et al. (2026)", "MultiAct", "10.1109/ICASSP55912.2026.11461538",
     "https://arxiv.org/abs/2602.06765", "Proceedings DOI (ICASSP 2026); arXiv 2602.06765",
     "MultiAct comprises 8.97 hours of long-form audio", "arXiv HTML, Section 2 (Dataset)",
     "Hierarchical activity recognition and captioning from long-form kitchen audio",
     "Multi-level temporal structure for long-form audio", "Non-speech activity audio; not translation or dubbing"),
    ("zest", "Nguyen & Sakti (2025)", "ZeST", "10.1109/ACCESS.2025.3527012",
     "https://doi.org/10.1109/ACCESS.2025.3527012", "",
     "", "", "Zero-resource speech-to-speech translation for unknown, unpaired and untranscribed languages",
     "S2ST without parallel transcribed data", "No editable intermediate text and no segment-level repair loop"),
    ("seamlessm4t", "SEAMLESS Communication Team (2025)", "SeamlessM4T", "10.1038/s41586-024-08359-z",
     "https://doi.org/10.1038/s41586-024-08359-z", "",
     "", "", "Joint speech and text translation model (SeamlessM4T)",
     "Single multilingual model for speech and text translation", "Monolithic; no per-segment verification or rollback described in our use"),
    ("nllb", "NLLB Team (2024)", "NLLB-200", "10.1038/s41586-024-07335-x",
     "https://doi.org/10.1038/s41586-024-07335-x", "",
     "", "", "Massively multilingual neural machine translation (NLLB-200)",
     "Covers en-hi/fr/de/es used by OMNICAST (distilled 600M checkpoint)", "Translation length is not controlled for dubbing"),
    ("mms", "Pratap et al. (2024)", "MMS", "",
     "https://jmlr.org/papers/v25/23-1318.html", "JMLR 25(97):1-52, 2024 (no DOI)",
     "a single multilingual automatic speech recognition model for 1,107 languages", "JMLR abstract",
     "Massively multilingual speech: wav2vec 2.0 CTC ASR and VITS TTS",
     "Provides OMNICAST's held-out CTC evaluator and default TTS", "Single voice per language; no zero-shot speaker cloning"),
    ("fleurs", "Conneau et al. (2023)", "FLEURS", "10.1109/slt54892.2023.10023141",
     "https://doi.org/10.1109/slt54892.2023.10023141", "IEEE SLT 2022 workshop, published 2023",
     "", "", "N-way parallel speech benchmark built on FLoRes sentences",
     "Gold transcripts and parallel human translations for en/hi/fr/de/es", "Sentence-level clips, not long-form"),
    ("isometric", "Lakew et al. (2022)", "Isometric MT", "10.1109/icassp43922.2022.9747023",
     "https://doi.org/10.1109/icassp43922.2022.9747023", "",
     "", "", "Length-controlled neural MT for automatic dubbing",
     "Controls output length relative to the source", "Text-level length control; synthesized audio is not re-checked"),
    ("normalization", "Manohar & Pillai (2024)", "What is lost in Normalization?", "10.18653/v1/2024.emnlp-main.607",
     "https://aclanthology.org/2024.emnlp-main.607/", "",
     "", "", "Analysis of text normalisation pitfalls in multilingual ASR evaluation",
     "Motivates keeping Indic vowel signs in OMNICAST's normaliser", "Evaluation methodology only"),
    ("voxevaluator", "Wang et al. (2026a)", "Vox-Evaluator", "10.1609/aaai.v40i39.40636",
     "https://doi.org/10.1609/aaai.v40i39.40636", "AAAI 2026 proceedings title differs from arXiv title",
     "", "", "Multi-level evaluator that locates erroneous TTS spans for regeneration",
     "Published detect-and-regenerate loop for TTS", "Monolingual TTS; one corrective action"),
    ("laci", "Wang et al. (2026b)", "LACI", "10.48550/arXiv.2609.16989",
     "https://arxiv.org/abs/2609.16989", "arXiv preprint (not peer-reviewed)",
     "improves worst-of-N WER for Qwen3-TTS-0.6B from 35.2% to 3.4%", "arXiv abstract",
     "Online error detection with rollback and regeneration for long-form TTS",
     "Published detect-rollback-regenerate loop for long-form TTS", "Monolingual TTS; preprint"),
    ("audirector", "Ren et al. (2026)", "AuDirector", "10.21437/interspeech.2026-1180",
     "https://doi.org/10.21437/interspeech.2026-1180", "",
     "", "", "Self-reflective closed-loop audio storytelling with critic-triggered regeneration",
     "Published closed-loop audit-and-regenerate system for long-form audio", "No translation stage"),
]
MMS_AUTHORS = ("Vineel Pratap; Andros Tjandra; Bowen Shi; Paden Tomasello; Arun Babu; Sayani Kundu; Ali Elkahky; "
               "Zhaoheng Ni; Apoorv Vyas; Maryam Fazel-Zarandi; Alexei Baevski; Yossi Adi; Xiaohui Zhang; Wei-Ning Hsu; "
               "Alexis Conneau; Michael Auli")
MMS_META = ("Scaling Speech Technology to 1,000+ Languages", MMS_AUTHORS, "2024", "Journal of Machine Learning Research 25(97):1-52")


def csl(doi: str) -> tuple[str, str, str, str]:
    req = urllib.request.Request(f"https://doi.org/{doi}", headers={
        "Accept": "application/vnd.citationstyles.csl+json", "User-Agent": "omnicast-citation-check/1.0"})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    authors = "; ".join((a.get("given", "") + " " + a.get("family", "")).strip() or a.get("name", "")
                        for a in d.get("author", []))
    year = str(d.get("issued", {}).get("date-parts", [[""]])[0][0])
    venue = d.get("container-title") or d.get("publisher") or ""
    if isinstance(venue, list):
        venue = venue[0] if venue else ""
    pages = d.get("page") or ""
    vol = d.get("volume") or ""
    venue_full = venue + (f" {vol}" if vol else "") + (f", pp. {pages}" if pages else "")
    return d.get("title", ""), authors, year, venue_full


def main() -> None:
    rows = []
    for key, cite, short, doi, url, note, fig, loc, approach, strength, limitation in PAPERS:
        if doi:
            title, authors, year, venue = csl(doi)
            method = f"doi.org CSL-JSON ({doi})"
        else:
            title, authors, year, venue = MMS_META
            method = f"landing page {url}"
        assert cite.split("(")[-1].startswith(year), f"{key}: citation year {cite} != metadata year {year}"
        rows.append({"key": key, "citation_string": cite, "short_name": short, "title": title, "authors": authors,
                     "year": year, "venue": venue, "venue_note": note, "doi": doi, "landing_url": url,
                     "verified_via": method, "access_date": ACCESS_DATE, "quoted_figure": fig,
                     "figure_location": loc, "approach": approach, "strength": strength, "limitation": limitation})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] {OUT.relative_to(ROOT)}: {len(rows)} verified rows")


if __name__ == "__main__":
    main()
