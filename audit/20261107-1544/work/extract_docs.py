import sys, docx, pptx
from pptx.util import Emu
out = open(sys.argv[3], 'w')
d = docx.Document(sys.argv[1])
out.write("=== DOCX PARAGRAPHS ===\n")
for i, p in enumerate(d.paragraphs):
    if p.text.strip(): out.write(f"P{i} [{p.style.name}]: {p.text}\n")
for ti, t in enumerate(d.tables):
    out.write(f"=== DOCX TABLE {ti} ===\n")
    for r in t.rows:
        out.write(" | ".join(c.text.replace('\n',' / ') for c in r.cells) + "\n")
# images + alt text
for shp in d.inline_shapes:
    try:
        de = shp._inline.docPr
        out.write(f"IMG docPr name={de.get('name')} descr={de.get('descr')}\n")
    except Exception as e: out.write(f"IMG err {e}\n")
p = pptx.Presentation(sys.argv[2])
out.write("\n=== PPTX ===\n")
for si, s in enumerate(p.slides, 1):
    out.write(f"\n--- SLIDE {si} ---\n")
    for sh in s.shapes:
        nm = sh.name
        if sh.has_text_frame and sh.text_frame.text.strip():
            out.write(f"[{nm} x={sh.left} w={sh.width}] {sh.text_frame.text}\n")
        elif sh.shape_type == 13:
            descr = sh._element.xpath('.//p:cNvPr')[0].get('descr')
            out.write(f"[PICTURE {nm} descr={descr} w={sh.width}]\n")
        elif sh.has_table if hasattr(sh,'has_table') else False:
            for r in sh.table.rows: out.write("  T: " + " | ".join(c.text for c in r.cells) + "\n")
        else:
            out.write(f"[SHAPE {nm} type={sh.shape_type} x={sh.left} w={sh.width}]\n")
    if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
        out.write(f"NOTES: {s.notes_slide.notes_text_frame.text}\n")
