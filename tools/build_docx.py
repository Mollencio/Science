"""Build a Word document from project Markdown in the house style (Times New Roman).

Usage:
    python3 -I tools/build_docx.py IN.md OUT.docx [--ref tools/ref_tnr.docx] [--pdf] [--body-size 14]

- Converts with pandoc (pipe tables, $$ formulas -> Word equations, images, footnote marks).
- Creates the reference document tools/ref_tnr.docx on first use (TNR, dark-blue headings).
- Post-processes tables: header row repeats on every page; rows of short tables are kept
  together (keep-with-next), long tables may break.
- --pdf also renders OUT.pdf with LibreOffice for a visual check (formulas may not show in
  the LibreOffice preview; they are present in Word).
"""
import argparse
import os
import subprocess
import sys

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))


def make_reference(path, body_size=14):
    tmp = path + ".default.docx"
    subprocess.run(["pandoc", "-o", tmp, "--print-default-data-file", "reference.docx"], check=True)
    d = docx.Document(tmp)
    for st in d.styles:
        try:
            f = st.font
        except Exception:
            continue
        if f is None:
            continue
        f.name = "Times New Roman"
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(a), "Times New Roman")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
    sizes = {"Normal": body_size, "Body Text": body_size, "First Paragraph": body_size, "Compact": body_size - 2,
             "Block Text": body_size - 1, "Image Caption": body_size - 1, "Table Caption": body_size - 1,
             "Title": body_size + 2, "Heading 1": body_size, "Heading 2": body_size, "Heading 3": body_size}
    for name, size in sizes.items():
        try:
            st = d.styles[name]
        except KeyError:
            continue
        st.font.size = Pt(size)
        if name.startswith("Heading") or name == "Title":
            st.font.bold = True
            st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    d.save(path)
    os.remove(tmp)


def fix_tables(path, keep_rows=25):
    d = docx.Document(path)
    for t in d.tables:
        rows = t.rows
        if not rows:
            continue
        trpr = rows[0]._tr.get_or_add_trPr()
        if trpr.find(qn("w:tblHeader")) is None:
            h = OxmlElement("w:tblHeader")
            h.set(qn("w:val"), "true")
            trpr.append(h)
        if len(rows) <= keep_rows:  # keep short tables on one page
            for r in rows[:-1]:
                for c in r.cells:
                    for p in c.paragraphs:
                        p.paragraph_format.keep_with_next = True
        for r in rows:  # never split a row across pages
            trpr = r._tr.get_or_add_trPr()
            if trpr.find(qn("w:cantSplit")) is None:
                cs = OxmlElement("w:cantSplit")
                cs.set(qn("w:val"), "true")
                trpr.append(cs)
    d.save(path)
    return len(d.tables)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--ref", default=os.path.join(HERE, "ref_tnr.docx"))
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--body-size", type=int, default=14)
    a = ap.parse_args()
    if not os.path.exists(a.ref):
        make_reference(a.ref, a.body_size)
        print("created reference", a.ref)
    src_dir = os.path.dirname(os.path.abspath(a.src))
    subprocess.run(["pandoc", os.path.abspath(a.src), "-f", "markdown+pipe_tables+tex_math_dollars",
                    "-o", os.path.abspath(a.out), "--reference-doc", os.path.abspath(a.ref),
                    "--resource-path", src_dir], check=True)
    n = fix_tables(a.out)
    print("saved", a.out, "tables:", n)
    if a.pdf:
        outdir = os.path.dirname(os.path.abspath(a.out))
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, a.out],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pdf = os.path.splitext(a.out)[0] + ".pdf"
        if os.path.exists(pdf):
            pages = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
            print("pdf", pdf, [l for l in pages.split("\n") if l.startswith("Pages")])
        else:
            print("pdf not created", file=sys.stderr)


if __name__ == "__main__":
    main()
