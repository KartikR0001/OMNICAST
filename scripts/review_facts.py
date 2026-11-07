"""Facts, number trace and deny-list guard for the Phase-1 review docx/pptx (audit 20261107-1544, §3).

Every number written into the report or presentation is produced by one of the helpers below, which read it
from a script-produced file (JSON metrics, junit.xml, generated CSVs, config, git) and register a row in
review/phase1/number_trace.csv. After the documents are built, `check_documents()`:

  1. extracts every number from the docx (paragraphs, tables) and pptx (slide text, tables, speaker notes);
  2. requires each to have a trace row, and RE-READS that row's source to find the value again;
  3. checks every "YYYY-MM-DD HH:MM" timestamp against `git log`;
  4. fails on deny-listed phrases (verified, resolved, closes the gap, peer-reviewed, 0 reads, weeks) unless the
     sentence carries an evidence pointer (a repository file path or a commit hash).

Sources: a trace row may only point at a file matching SOURCES below (script-produced evidence, specs, config, code);
anything else fails at registration and again at check time.

Exempt by rule: R-IDs, T-IDs, page numbers, years inside verified citation strings, template week labels, and
identifier digits (D1, C3, WP2, G-1, v2, E0, Phase-2, file names, hashes, section/table/figure numbers).
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TRACE_CSV = ROOT / "review/phase1/number_trace.csv"
TRACE: list[dict[str, str]] = []
SOURCES = (
    "review/phase1/completion.json",          # scripts/compute_completion.py
    "review/phase1/pilot_metrics.json", "review/phase1/repair_census.json", "review/phase1/junit.xml",
    "review/phase1/test_report.txt", "review/phase1/testcases.csv", "review/phase1/bugs.md",
    "experiments/results/*/metrics.json", "experiments/runs/*/metrics.json",
    "research/literature_counts.json", "research/citation_table_verified.csv", "research/PHASE0_VERDICT.md",
    "design/requirements.md", "config/*.yaml", "pipeline/*.py", "app/api/*.py",
    "scripts/bench_improvement.py",           # the pre-set 10% gain bar
)


def _allowed(source: str) -> bool:
    from fnmatch import fnmatch
    return any(fnmatch(source, pat) for pat in SOURCES)

# ----------------------------------------------------------------------------------------------- registry

def _norm(s: str) -> str:
    return s.replace(",", "").lstrip("+")


def _register(value: str, source: str, kind: str, locator: str) -> None:
    if not _allowed(source):
        raise SystemExit(f"[TRACE FAIL] {source} is not an allowed evidence source (review_facts.SOURCES)")
    TRACE.append({"value": _norm(value), "source_file": source, "kind": kind, "locator": locator})


def _get(data: Any, keypath: str) -> Any:
    for k in keypath.split("."):
        data = data[int(k)] if isinstance(data, list) else data[k]
    return data


def _fmt(v: Any, fmt: str) -> str:
    if fmt == "raw":
        return str(v)
    if fmt == "int":
        return str(int(v))
    if fmt.startswith("r"):
        return f"{float(v):.{int(fmt[1:])}f}"
    if fmt.startswith("pct"):
        return f"{float(v) * 100:.{int(fmt[3:])}f}"
    raise ValueError(fmt)


def J(path: str, keypath: str, fmt: str = "raw") -> str:
    """Value at `keypath` in JSON file `path` (repo-relative), formatted; registered for re-checking."""
    data = json.loads((ROOT / path).read_text(encoding="utf-8"))
    out = _fmt(_get(data, keypath), fmt)
    _register(out, path, "json", f"{keypath}|{fmt}")
    return out


def T(value: Any, path: str) -> str:
    """A literal value that must occur verbatim in text file `path` (config, code constants, specs)."""
    s = str(value)
    if s not in (ROOT / path).read_text(encoding="utf-8"):
        raise SystemExit(f"[TRACE FAIL] {s!r} does not occur in {path}")
    _register(s, path, "text", s)
    return s


def register_numbers_in(text: str, path: str) -> None:
    """Register every number of a text that is copied verbatim from `path` (generated CSV cells, quotes)."""
    for n in NUM_RE.findall(_strip_exempt(text)):
        T(n.replace(",", ""), path) if n.replace(",", "") in (ROOT / path).read_text(encoding="utf-8") else T(n, path)


# ----------------------------------------------------------------------------------------------- facts

def junit() -> dict[str, str]:
    root = ET.parse(ROOT / "review/phase1/junit.xml").getroot()
    ts = root if root.tag == "testsuite" else root.find("testsuite")
    out = {}
    for k in ("tests", "failures", "errors", "skipped"):
        out[k] = T(ts.get(k), "review/phase1/junit.xml")
    out["time"] = T(ts.get("time"), "review/phase1/junit.xml")
    out["passed"] = str(int(ts.get("tests")) - sum(int(ts.get(k)) for k in ("failures", "errors", "skipped")))
    _register(out["passed"], "review/phase1/junit.xml", "junit_passed", "tests-failures-errors-skipped")
    return out


def coverage_total() -> dict[str, str]:
    txt = (ROOT / "review/phase1/test_report.txt").read_text(encoding="utf-8")
    m = re.search(r"^TOTAL\s+(\d+)\s+(\d+)\s+(\d+)%", txt, re.MULTILINE)
    if not m:
        raise SystemExit("[TRACE FAIL] no TOTAL coverage line in review/phase1/test_report.txt")
    return {k: T(v, "review/phase1/test_report.txt") for k, v in zip(("stmts", "miss", "cover"), m.groups())}


def git_time(rev: str) -> str:
    return subprocess.run(["git", "show", "-s", "--format=%ad", "--date=format:%Y-%m-%d %H:%M", rev + "^{commit}"],
                          cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def g1_criterion() -> str:
    for line in (ROOT / "research/PHASE0_VERDICT.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| G-1 "):
            crit = line.split("|")[2].strip()
            register_numbers_in(crit, "research/PHASE0_VERDICT.md")
            return crit
    raise SystemExit("G-1 row not found in research/PHASE0_VERDICT.md")


def requirements_rows() -> list[list[str]]:
    """Report Table 2 rows read from design/requirements.md (the specification), not retyped."""
    rows = []
    for line in (ROOT / "design/requirements.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| **R"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            rid = cells[0].strip("*")
            req = cells[1].replace("`", "")
            register_numbers_in(req, "design/requirements.md")
            rows.append([rid, req, cells[2], cells[3]])
    return rows


def citations() -> dict[str, dict[str, str]]:
    path = "research/citation_table_verified.csv"
    rows = {r["key"]: r for r in csv.DictReader((ROOT / path).open(encoding="utf-8"))}
    for r in rows.values():
        for field in ("venue", "quoted_figure"):
            register_numbers_in(r[field], path)
    return rows


def testcases() -> dict[str, dict[str, str]]:
    path = "review/phase1/testcases.csv"
    rows = {r["test_id"]: r for r in csv.DictReader((ROOT / path).open(encoding="utf-8"))}
    for r in rows.values():
        for field in ("input", "expected", "actual"):
            register_numbers_in(r[field], path)
    return rows


# ----------------------------------------------------------------------------------------------- checker

UNITS = r"(?:%|x|×|s|ms|h|min|MB|GB|kHz|Hz|dBFS)?"
NUM_RE = re.compile(r"(?<![\w./#@:=-])(\d+(?:,\d{3})*(?:\.\d+)?)" + UNITS + r"(?![\w/])")
DATETIME_RE = re.compile(r"\b\d{4}-\d{2}-\d{2} \d{2}:\d{2}\b")
EXEMPT_PATTERNS = [
    re.compile(r"\b[RT]\d{1,2}\b"),                                     # requirement / test ids
    re.compile(r"\bWeeks? \d+(?:(?:, | and |–)\d+)*"),                 # template week labels
    re.compile(r"(?:Table|Figure|Slide|§)\s?\d+(?:\.\d+)*"),           # structural numbering
    re.compile(r"^\s*\d+(?:\.\d+)+\s"),                                 # section numbers at line start
    re.compile(r"^\d+\.\s"),                                            # numbered list items
    re.compile(r"\(\d\)"),                                              # inline list markers
    re.compile(r"\b\d\.\d (?=Ingest|ASR|NLLB|TTS|Quality|Policy|Reconstruct)"),  # DFD process ids
    re.compile(r"\b\d+(?:st|nd|rd|th)\b"),                              # ordinals
    re.compile(r"\bO\([^)]*\)"),                                        # complexity notation
]
DENY = re.compile(r"\b(verified|resolved|closes the gap|peer-reviewed|0 reads|weeks?)\b", re.IGNORECASE)
POINTER = re.compile(r"[\w.-]+/[\w./{}*,-]*\.(?:py|csv|json|jsonl|md|xml|txt|yaml|png|log|db|docx|pptx)\b"
                     r"|\b[\w.-]+\.(?:py|csv|json|jsonl|md|xml|yaml|log)\b|\bcommit [0-9a-f]{7}\b")


def _strip_exempt(text: str, citation_strings: tuple[str, ...] = ()) -> str:
    for c in sorted(citation_strings, key=len, reverse=True):
        text = text.replace(c, " ")
    text = DATETIME_RE.sub(" ", text)
    lines = text.split("\n")
    for pat in EXEMPT_PATTERNS:
        lines = [pat.sub(" ", ln) for ln in lines]
    return "\n".join(lines)


def doc_texts(docx_path: Path, pptx_path: Path) -> list[tuple[str, str]]:
    import docx
    import pptx

    out = []
    d = docx.Document(str(docx_path))
    out += [("report:paragraph", p.text) for p in d.paragraphs if p.text.strip()]
    out += [(f"report:table{ti}", c.text) for ti, t in enumerate(d.tables) for r in t.rows for c in r.cells if c.text.strip()]
    prs = pptx.Presentation(str(pptx_path))
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip():
                out.append((f"slide{i}", sh.text_frame.text))
            if getattr(sh, "has_table", False) and sh.has_table:
                out += [(f"slide{i}:table", c.text) for r in sh.table.rows for c in r.cells if c.text.strip()]
        if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
            out.append((f"slide{i}:notes", s.notes_slide.notes_text_frame.text))
    return out


def _verify_row(row: dict[str, str]) -> bool:
    if not _allowed(row["source_file"]):
        return False
    path = ROOT / row["source_file"]
    if row["kind"] == "json":
        keypath, fmt = row["locator"].rsplit("|", 1)
        return _norm(_fmt(_get(json.loads(path.read_text(encoding="utf-8")), keypath), fmt)) == row["value"]
    if row["kind"] == "junit_passed":
        root = ET.parse(path).getroot()
        ts = root if root.tag == "testsuite" else root.find("testsuite")
        return str(int(ts.get("tests")) - sum(int(ts.get(k)) for k in ("failures", "errors", "skipped"))) == row["value"]
    return row["value"] in path.read_text(encoding="utf-8").replace(",", "") or row["locator"] in path.read_text(encoding="utf-8")


def write_trace() -> None:
    seen, rows = set(), []
    for r in TRACE:
        key = (r["value"], r["source_file"], r["kind"], r["locator"])
        if key not in seen:
            seen.add(key)
            rows.append(r)
    with TRACE_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["value", "source_file", "kind", "locator"])
        w.writeheader()
        w.writerows(rows)


def check_documents(docx_path: Path, pptx_path: Path) -> None:
    trace = list(csv.DictReader(TRACE_CSV.open(encoding="utf-8")))
    by_value: dict[str, list[dict[str, str]]] = {}
    for r in trace:
        by_value.setdefault(r["value"], []).append(r)
    cites = tuple(r["citation_string"] for r in csv.DictReader((ROOT / "research/citation_table_verified.csv").open(encoding="utf-8")))
    git_times = subprocess.run(["git", "log", "--all", "--format=%ad", "--date=format:%Y-%m-%d %H:%M"],
                               cwd=ROOT, capture_output=True, text=True, check=True).stdout
    errors, checked = [], 0
    for where, text in doc_texts(docx_path, pptx_path):
        for ts in DATETIME_RE.findall(text):
            if ts not in git_times:
                errors.append(f"{where}: timestamp {ts} not found in git log")
        for n in NUM_RE.findall(_strip_exempt(text, cites)):
            checked += 1
            rows = by_value.get(_norm(n), [])
            if not rows:
                errors.append(f"{where}: number {n} has no row in number_trace.csv — {text[:110]!r}")
            elif not any(_verify_row(r) for r in rows):
                errors.append(f"{where}: number {n} not re-found in its source(s) {[r['source_file'] for r in rows]}")
        for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
            m = DENY.search(sentence)
            if m and not POINTER.search(sentence):
                errors.append(f"{where}: deny-listed {m.group(0)!r} without evidence pointer — {sentence[:110]!r}")
    if errors:
        raise SystemExit("[TRACE/DENY CHECK FAIL]\n" + "\n".join(errors))
    print(f"[TRACE CHECK PASS] {checked} numbers in docx/pptx re-found in their sources ({len(trace)} trace rows); "
          "timestamps match git; deny-list clean")
