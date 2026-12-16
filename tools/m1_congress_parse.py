"""Military Personnel tables by M-1 line from two congressional documents -> long CSV with the address of every value.

Usage:
    python3 -I tools/m1_congress_parse.py [--outdir data/milpers] [--dump]

Sources (read only; run with python3 -I):
  sources/milpers/HRpt119-715_DoD_Appropriations_Act_2027.pdf   H. Rept. 119-715 (typeset text, GPO)
  sources/milpers/JES_DivA_DoD_Appropriations_Act_2026_PL119-75.pdf  Joint Explanatory Statement, Div. A (scan + OCR)
  sources/milpers/SRpt119-52_DoD_Appropriations_Bill_2026.pdf  S. Rept. 119-52 (auxiliary: budget-activity headings
      and the FY 2026 budget estimate by line - used only for checks of the JES OCR and of the budget activity mapping)

Words are read with pdfplumber; a value belongs to the column whose right edge is nearest to the right edge of the
number (columns: H. Rept. - three right-most clusters of number edges on the page; JES - right edges of the header
words Mandatory / Request / Bill). OCR fragments of one number inside one column ("1 , 494,342") are joined.
Corrections of the OCR text layer are listed in JES_TITLE_FIX (each one checked against the page image) and are reported in
the `note` column. Nothing is rounded.

Writes (in --outdir):
  m1_elements_fy2027_request_hrpt119-715.csv, m1_elements_fy2026_enacted_jes.csv  (one row = line x column)
  m1_end_strength_hrpt_jes.csv  (end strength tables), m1_text_quotes_hrpt_jes.csv  (pay raise etc., verbatim)
  m1_checks.csv  (arithmetic and cross-document checks)
"""
import argparse
import csv
import os
import re
import sys
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
HRPT = "sources/milpers/HRpt119-715_DoD_Appropriations_Act_2027.pdf"
JES = "sources/milpers/JES_DivA_DoD_Appropriations_Act_2026_PL119-75.pdf"
SRPT = "sources/milpers/SRpt119-52_DoD_Appropriations_Bill_2026.pdf"

# key, account title (Appendix), account code, service_ru, component_ru
ACCOUNTS = [
    ("MILITARY PERSONNEL, ARMY", "Military Personnel, Army", "021-2010", "СВ", "регулярные"),
    ("MILITARY PERSONNEL, NAVY", "Military Personnel, Navy", "017-1453", "ВМС", "регулярные"),
    ("MILITARY PERSONNEL, MARINE CORPS", "Military Personnel, Marine Corps", "017-1105", "МП", "регулярные"),
    ("MILITARY PERSONNEL, AIR FORCE", "Military Personnel, Air Force", "057-3500", "ВВС", "регулярные"),
    ("MILITARY PERSONNEL, SPACE FORCE", "Military Personnel, Space Force", "057-3510", "КС", "регулярные"),
    ("RESERVE PERSONNEL, ARMY", "Reserve Personnel, Army", "021-2070", "СВ", "резерв"),
    ("RESERVE PERSONNEL, NAVY", "Reserve Personnel, Navy", "017-1405", "ВМС", "резерв"),
    ("RESERVE PERSONNEL, MARINE CORPS", "Reserve Personnel, Marine Corps", "017-1108", "МП", "резерв"),
    ("RESERVE PERSONNEL, AIR FORCE", "Reserve Personnel, Air Force", "057-3700", "ВВС", "резерв"),
    ("NATIONAL GUARD PERSONNEL, ARMY", "National Guard Personnel, Army", "021-2060", "СВ", "Национальная гвардия"),
    ("NATIONAL GUARD PERSONNEL, AIR FORCE", "National Guard Personnel, Air Force", "057-3850", "ВВС",
     "Национальная гвардия"),
]

# file pages of the M-1 tables (checked: account heading on the first page, TOTAL line on the last)
HRPT_PAGES = {0: [31, 32], 1: [33, 34], 2: [35, 36], 3: [37, 38], 4: [39, 40], 5: [41], 6: [42], 7: [43], 8: [44],
              9: [45], 10: [46]}
JES_PAGES = {0: [27, 28], 1: [30, 31], 2: [33, 34], 3: [36, 37], 4: [39, 40], 5: [42], 6: [44], 7: [46], 8: [48],
             9: [50], 10: [52]}
# JES intro pages ("The agreement provides $... for ...") and printed page numbers. Table pages carry hand-written
# numbers in a circle at the bottom (read from the page image, the OCR layer has "~", "@", "§" there).
JES_INTRO = {0: 26, 1: 29, 2: 32, 3: 35, 4: 38, 5: 41, 6: 43, 7: 45, 8: 47, 9: 49, 10: 51}
JES_PRINTED = {22: "22", 23: "22a", 24: "23", 25: "24", 26: "25", 27: "25a", 28: "25b", 29: "26", 30: "26a",
               31: "26b", 32: "27", 33: "27a", 34: "27b", 35: "28", 36: "28a", 37: "28b", 38: "29", 39: "29a",
               40: "29b", 41: "30", 42: "30a", 43: "31", 44: "31a", 45: "32", 46: "32a", 47: "33", 48: "33a",
               49: "34", 50: "34a", 51: "35", 52: "35a"}
# Budget activities (headings are printed only in S. Rept. 119-52; H. Rept. 119-715 and the JES print no headings and
# no subtotals). Mapping by M-1 line number, verified against S. Rept. 119-52 headings (check `ba_mapping_srpt`).
BA_ACTIVE = [
    (5, 55, "BA1", "Pay and Allowances of Officers"),
    (60, 105, "BA2", "Pay and Allowances of Enlisted Personnel"),
    (110, 110, "BA3", "Pay and Allowances of Cadets (Navy: Midshipmen)"),
    (115, 121, "BA4", "Subsistence of Enlisted Personnel"),
    (125, 165, "BA5", "Permanent Change of Station Travel"),
    (170, 219, "BA6", "Other Military Personnel Costs"),
]
BA_RESERVE = (10, 130, "BA1", "Reserve Component Training and Support")

# OCR corrections of the JES text layer: (file page, OCR text) -> printed text; every case was compared with the
# page image (pdftoppm, 150-200 dpi). Titles: printed text is stored in `название`, the OCR text in `note`.
JES_TITLE_FIX = [  # (OCR text, printed text) - replacements inside a title
    ("HEALT H", "HEALTH"), ("HEAL TH", "HEALTH"), ("TOT AL", "TOTAL"), ("PAVS", "PAYS"), ("PA VS", "PAYS"),
    ("DA VS", "DAYS"), ("DAVS", "DAYS"), ("CONTRIBUTlpN", "CONTRIBUTION"), ("REIMBURSABLE$", "REIMBURSABLES"),
    ("•P AY", "PAY"), ("•PAY", "PAY"),
]


def jes_fix_title(t):
    out = t
    for a, b in JES_TITLE_FIX:
        out = out.replace(a, b)
    return out
# value-level OCR artefacts that are stripped automatically (stray "." / "," before a number, blanks inside a number)
# are reported in `note`; explicit value corrections (none needed if empty) go here: (page, line, column) -> value
JES_VALUE_FIX = {}

# peculiarities of the source documents (checked on the page image; recorded, not corrected):
# (doc, file page, title, column or None) -> note
SOURCE_NOTES = {
    ("jes", 40, "TOTAL, MILITARY PERSONNEL, SPACE FORCE", "Budget Request"):
        "ошибка источника: 1 496 608 + 38 000 + 43 000 = 1 577 608 ≠ 1 577 151 (−457); сводная таблица JES "
        "(с. 23, Grand Total TRICARE, Budget Request 12 850 165) согласуется с 1 577 151; в S. Rept. 119-52 "
        "(с. 34) запрос КС с начислениями — 1 577 608 (38 000 + 43 000)",
    ("jes", 52, "TOTAL, TITLE I, NATIONAL GUARD PERSONNEL, AIR", None):
        "так напечатано (слово FORCE в строке итога отсутствует)",
    ("jes", 50, "Program increase - irregular warfare training excercises", None):
        "так напечатано («excercises»); знак «\\» в OCR-слое — помарка скана, в название не включён",
    ("jes", 37, "Other", None): "так напечатано (строчными буквами)",
}
MINUS = "ØÐ¥−–\\-"
NUMTOK = re.compile(r"^[" + MINUS + r"+.,•'`]*\d[\d,. ]*$|^[.,•]$|^[" + MINUS + r"]$")


def is_num(t):
    return bool(NUMTOK.match(t))


def parse_num(raw):
    """raw string as printed (possibly several OCR fragments) -> (int or None, artefact note)."""
    s = raw.replace(" ", "")
    neg = False
    note = []
    s2 = s.lstrip(".,•'`")
    if s2 != s:
        note.append(f"OCR: лишний знак перед числом «{raw}»")
    s = s2
    if s and s[0] in MINUS:
        neg = True
        s = s[1:]
    if not re.fullmatch(r"\d{1,3}(,\d{3})*", s):
        return None, f"не разобрано «{raw}»"
    v = int(s.replace(",", ""))
    if " " in raw.strip() and not note:
        note.append(f"OCR: пробел внутри числа «{raw}»")
    return (-v if neg else v), "; ".join(note)


def words_of(page, xtol=1.5):
    ws = page.extract_words(x_tolerance=xtol, y_tolerance=2, extra_attrs=["upright", "size"])
    return [w for w in ws if w.get("upright", True)]


def group_lines(ws, ytol):
    ws = sorted(ws, key=lambda w: ((w["top"] + w["bottom"]) / 2, w["x0"]))
    lines = []
    for w in ws:
        cy = (w["top"] + w["bottom"]) / 2
        if lines and abs(cy - lines[-1]["cy"]) <= ytol:
            lines[-1]["w"].append(w)
            n = len(lines[-1]["w"])
            lines[-1]["cy"] = (lines[-1]["cy"] * (n - 1) + cy) / n
        else:
            lines.append({"cy": cy, "w": [w]})
    for ln in lines:
        ln["w"].sort(key=lambda w: w["x0"])
        ln["top"] = min(w["top"] for w in ln["w"])
    return lines


def clusters(xs, tol=2.5):
    xs = sorted(xs)
    out = []
    for x in xs:
        if out and x - out[-1][-1] <= tol:
            out[-1].append(x)
        else:
            out.append([x])
    return out


class Table:
    """Parse one account's M-1 table from its pages."""

    def __init__(self, pdf, pages, doc):
        self.rows = []
        self.cols = {}
        self.doc = doc
        pending = []
        for pno in pages:
            page = pdf.pages[pno - 1]
            ws = words_of(page, 1.5)
            ytol = 2.6 if doc in ("hrpt", "srpt") else 4.0
            lines = group_lines(ws, ytol)
            # header line
            hdr_i = None
            for i, ln in enumerate(lines):
                texts = [w["text"] for w in ln["w"]]
                lead = "".join(texts[:3])
                if lead.startswith(("M–1", "M-1", "M01", "Line")) and ln["w"][0]["x0"] < 170:
                    hdr_i = i
                    break
            if hdr_i is None:
                raise SystemExit(f"{doc}: no table header on page {pno}")
            hdr = lines[hdr_i]
            body = [ln for ln in lines[hdr_i + 1:]]
            if doc == "jes":
                edges = {}
                for w in hdr["w"]:
                    if w["text"] == "Mandatory":
                        edges["Mandatory"] = w["x1"]
                    elif w["text"] == "Request":
                        edges["Budget Request"] = w["x1"]
                    elif w["text"] == "Bill":
                        edges["Final Bill"] = w["x1"]
                hdr_text = " ".join(w["text"] for w in hdr["w"])
                colnames = ["Mandatory", "Budget Request", "Final Bill"]
                num_x = edges["Mandatory"] - 60
            else:
                # numbers right of the title area; three right-most clusters of right edges
                xs = []
                for ln in body:
                    for w in ln["w"]:
                        if w["x1"] > 330 and re.search(r"\d", w["text"]) and is_num(w["text"]):
                            xs.append(round(w["x1"], 1))
                cl = [c for c in clusters(xs) if len(c) >= 2]
                cl = cl[-3:]
                colnames = (["Budget Request", "Committee Recommended", "Change from Request"] if doc == "hrpt"
                            else ["2026 budget estimate", "Committee recommendation", "Change from budget estimate"])
                edges = {n: max(c) for n, c in zip(colnames, cl)}
                hdr_text = " ".join(w["text"] for w in hdr["w"])
                num_x = min(edges.values()) - 60
            self.cols[pno] = (edges, hdr_text)
            for ln in body:
                text_all = " ".join(w["text"] for w in ln["w"])
                if re.search(r"VerDate|Jkt|Frm \d|Dmwilson|^\(\d+\)$", text_all):
                    continue
                vals_tok = {n: [] for n in colnames}
                title_tok = []
                for w in ln["w"]:
                    t = w["text"]
                    if w["x1"] > num_x and is_num(t) and not (doc != "jes" and set(t) <= set("."))\
                            and not re.fullmatch(r"\.{3,}", t):
                        best = min(colnames, key=lambda n: abs(edges[n] - w["x1"]) if n in edges else 1e9)
                        if abs(edges[best] - w["x1"]) > 14 and t not in MINUS and t not in ".,•":
                            title_tok.append(w)
                            continue
                        if t in MINUS or t in ".,•":
                            # glyph standing alone: attach to the column of the next number on the line
                            nxt = [v for v in ln["w"] if v["x0"] >= w["x1"] - 0.5 and v is not w
                                   and re.search(r"\d", v["text"])]
                            if nxt:
                                best = min(colnames, key=lambda n: abs(edges[n] - nxt[0]["x1"]))
                        vals_tok[best].append(w)
                    else:
                        if re.fullmatch(r"\.{3,}|\.+", t):
                            continue
                        title_tok.append(w)
                # stray OCR marks (a lone backslash on JES p. 50) are not part of the printed text
                title_tok = [w for w in title_tok if w["text"] not in ("\\", "|")]
                title = " ".join(w["text"] for w in title_tok).strip()
                title = re.sub(r"\s*\.{2,}\s*", " ", title).strip()
                vals = {}
                for n in colnames:
                    if vals_tok[n]:
                        vals[n] = " ".join(w["text"] for w in sorted(vals_tok[n], key=lambda w: w["x0"]))
                m1 = None
                if title_tok and re.fullmatch(r"\d{1,3}", title_tok[0]["text"]) and title_tok[0]["x0"] < 170:
                    m1 = title_tok[0]["text"]
                    title = " ".join(w["text"] for w in title_tok[1:]).strip()
                    title = re.sub(r"\s*\.{2,}\s*", " ", title).strip()
                    # S. Rept. prints "UNDIST" in the line column of its adjustments table
                if not vals and m1 is None:
                    # heading or continuation text
                    if not title or len(re.sub(r"[^A-Za-z0-9]", "", title)) <= 2:
                        continue
                    if re.match(r"(EXPLANATION OF PROJECT|\[In thousands|COMMITTEE RECOMMENDED|The following table|"
                                r"Committee:|the Committee|appropriation, the|recommended adjustments)", title) or \
                            re.fullmatch(r"((Budget|Request|Recommended|Committee|Change|from|Mandatory|Final|Bill)\s*)+",
                                         title):
                        pending = []
                        continue
                    pending.append((title, pno, ln["top"]))
                    continue
                full_title = " ".join([p[0] for p in pending] + ([title] if title else []))
                ocr_title = full_title
                if doc == "jes":
                    full_title = jes_fix_title(full_title)
                self.rows.append({"page": pno, "top": ln["top"], "m1": m1, "title": full_title,
                                  "ocr_title": ocr_title,
                                  "title_pending": [p[0] for p in pending], "vals": vals,
                                  "words": ln["w"]})
                pending = []
        self.trailing = pending


def row_type(r):
    t = r["title"].upper()
    if t.startswith("LESS REIMBURSABLE"):
        return "less_reimbursables"
    if t.startswith("UNDISTRIBUTED ADJUSTMENT"):
        return "undistributed_adjustment"
    if t.startswith("TOTAL, TITLE I"):
        return "total_title_I"
    if t.startswith("TOTAL, BUDGET ACTIVITY"):
        return "ba_total"
    if t.startswith("TOTAL, TRICARE"):
        return "total_tricare"
    if t.startswith("TOTAL,"):
        return "total_account"
    if r["m1"] == "300":
        return "health_care_contribution"
    if r["m1"]:
        return "m1_line"
    return "adjustment_detail"


def ba_of(acc_i, m1):
    if m1 is None:
        return ""
    n = int(m1)
    if acc_i >= 5:
        lo, hi, code, name = BA_RESERVE
        return f"{code} {name}" if lo <= n <= hi else ""
    for lo, hi, code, name in BA_ACTIVE:
        if lo <= n <= hi:
            return f"{code} {name}"
    return ""


TYPE_RU = {
    "m1_line": "строка M-1",
    "health_care_contribution": "строка M-1 300 — взнос в фонд Medicare (начисления TRICARE; бессрочное ассигнование, вне раздела I)",
    "less_reimbursables": "корректировка: за вычетом возмещаемых (Less Reimbursables)",
    "undistributed_adjustment": "корректировка: нераспределённая (Undistributed Adjustment)",
    "adjustment_detail": "детализация корректировки (сумма изменения)",
    "total_title_I": "итог раздела I по счёту (Total, Title I) — ассигнование счёта",
    "total_account": "итог по счёту с начислениями TRICARE (Total)",
}


def printed_page_hrpt(pdf, pno):
    """Printed page number of H. Rept.: number in the running head, or '(N)' at the bottom of a title page."""
    txt = pdf.pages[pno - 1].extract_text() or ""
    first = [l.strip() for l in txt.splitlines() if l.strip()][:2]
    for l in first:
        if re.fullmatch(r"\d{1,3}", l):
            return l
    m = re.search(r"^\((\d{1,3})\)$", txt, re.M)
    return m.group(1) if m else ""


def build_rows(doc, tables, pdf, file_label):
    out = []
    for acc_i, tab in tables.items():
        key, title_apx, code, svc, comp = ACCOUNTS[acc_i]
        seq = 0
        parent = None
        for r in tab.rows:
            seq += 1
            rt = row_type(r)
            if rt == "m1_line":
                parent = r["m1"]
            elif rt == "undistributed_adjustment":
                parent = "UNDISTRIBUTED"
            title = r["title"]
            notes = []
            if doc == "jes" and r["ocr_title"] != title:
                notes.append(f"OCR текстового слоя: «{r['ocr_title']}»; название — по изображению страницы")
            ba = ba_of(acc_i, r["m1"]) if rt == "m1_line" else ""
            if rt == "m1_line":
                notes.append("подстатья в таблице не напечатана; отнесена по номеру строки M-1 (рубрики ACTIVITY "
                             "1–6 S. Rept. 119-52, 2026 фин. г.)")
            if rt == "health_care_contribution" and doc == "jes":
                notes.append("в столбце Final Bill — округлено до млн долл. (так напечатано)")
            if rt == "adjustment_detail":
                notes.append(f"детализация к {'строке M-1 ' + parent if parent and parent != 'UNDISTRIBUTED' else 'нераспределённой корректировке'}")
            if doc == "hrpt":
                pp = printed_page_hrpt(pdf, r["page"])
                if pp and int(pp) != r["page"] - 8:
                    notes.append(f"печатная страница {pp} ≠ файл − 8")
            else:
                pp = JES_PRINTED[r["page"]]
                if pp.endswith(("a", "b")):
                    notes.append(f"печатная страница {pp} — рукописный номер на скане")
            edges, hdr = tab.cols[r["page"]]
            for col, raw in r["vals"].items():
                v, art = parse_num(raw)
                n2 = list(notes)
                if art:
                    n2.append(art)
                if doc == "hrpt" and raw[:1] in "ØÐ¥":
                    n2.append(f"знак минус в текстовом слое GPO — глиф «{raw[0]}»; на изображении страницы — «−»")
                fix = JES_VALUE_FIX.get((r["page"], r["m1"] or title, col)) if doc == "jes" else None
                if fix is not None:
                    n2.append(f"OCR: «{raw}»; исправлено по изображению страницы на {fix}")
                    v = fix
                if doc == "jes" and col == "Budget Request" and "Budget" not in hdr:
                    n2.append("шапка столбца на странице — «Request»")
                for (sd, sp, st, sc), sn in SOURCE_NOTES.items():
                    if sd == doc and sp == r["page"] and st == title and sc in (None, col):
                        n2.append(sn)
                if doc == "hrpt":
                    year, status = "2027", {"Budget Request": "запрос", "Committee Recommended":
                                            "рекомендация комитета", "Change from Request": "разница"}[col]
                else:
                    year, status = "2026", {"Mandatory": "обязательное финансирование (Mandatory)",
                                            "Budget Request": "запрос", "Final Bill": "закон (Final Bill)"}[col]
                out.append({
                    "счёт": title_apx, "вид_ВС": svc, "компонент": comp, "строка_M1": r["m1"] or "",
                    "название": title, "подстатья": ba, "столбец": col, "значение_тыс_долл": "" if v is None else v,
                    "файл": file_label, "стр_файла": r["page"], "стр_печатная": pp, "note": "; ".join(n2),
                    "код_счёта": code, "тип_строки": rt, "тип_строки_ru": TYPE_RU.get(rt, rt), "год": year,
                    "статус": status, "как_напечатано": raw, "порядок_в_таблице": seq,
                    "родительская_строка": parent if rt == "adjustment_detail" else "",
                })
    return out


def parse_srpt(pdf_path):
    """S. Rept. 119-52, tables 'COMMITTEE RECOMMENDED PROGRAM': account -> {lines: {m1: (BA, request)}, ba_total:
    {BA: request}, title1: request, pages}. Layout text; only the first numeric column (2026 budget estimate)."""
    import subprocess
    acc_re = re.compile(r"^\s+((?:MILITARY|RESERVE|NATIONAL GUARD) PERSONNEL, [A-Z ]+?)\s*$")
    keys = [a[0] for a in ACCOUNTS]
    out = {}
    cur = None
    ba = None
    in_prog = False
    wrap_total = False
    for pno in range(26, 41):
        txt = subprocess.run(["pdftotext", "-layout", "-f", str(pno), "-l", str(pno), pdf_path, "-"],
                             capture_output=True, text=True, check=True).stdout
        for line in txt.splitlines():
            m = acc_re.match(line)
            if m and m.group(1) in keys:
                cur = keys.index(m.group(1))
                out.setdefault(cur, {"lines": {}, "ba_total": {}, "title1": None, "pages": set(), "ba_names": {}})
                continue
            if "COMMITTEE RECOMMENDED PROGRAM" in line:
                in_prog = True
                continue
            if "COMMITTEE RECOMMENDED ADJUSTMENTS" in line:
                in_prog = False
                continue
            if not in_prog or cur is None:
                continue
            nums = re.findall(r"(?<![\d,])(¥?\d{1,3}(?:,\d{3})*)(?![\d,])|(\.{8,})", line.split("..", 1)[-1]
                              if ".." in line else "")
            m = re.match(r"^\s+ACTIVITY (\d): (.+?)\s*$", line)
            if m:
                ba = "BA" + m.group(1)
                out[cur]["ba_names"][ba] = m.group(2)
                continue
            first = None
            mm = re.search(r"\.{2,}\s+(¥?\d{1,3}(?:,\d{3})*|\.{8,})\s", line + " ")
            if mm:
                first = mm.group(1)
            m = re.match(r"^\s*(\d{1,3})\s{2,}([A-Z].*?)\s*\.{2,}", line)
            if m and first:
                out[cur]["lines"][m.group(1)] = (ba, int(first.replace(",", "").replace("¥", "-")), pno)
                out[cur]["pages"].add(pno)
                continue
            m = re.match(r"^\s+TOTAL, BUDGET ACTIVITY (\d)", line)
            if m and first:
                out[cur]["ba_total"]["BA" + m.group(1)] = (int(first.replace(",", "")), pno)
                continue
            if re.match(r"^\s+TOTAL, TITLE I", line):
                if first:
                    out[cur]["title1"] = (int(first.replace(",", "")), pno)
                else:
                    wrap_total = True
                continue
            if wrap_total and first:
                out[cur]["title1"] = (int(first.replace(",", "")), pno)
                wrap_total = False
                continue
    return out


def layout(pdf_path, pno):
    import subprocess
    return subprocess.run(["pdftotext", "-layout", "-f", str(pno), "-l", str(pno), str(ROOT / pdf_path), "-"],
                          capture_output=True, text=True, check=True).stdout


def nums_after(line):
    """Numbers at the end of a layout line (after dotted leaders); OCR blanks inside numbers are removed."""
    m = re.search(r"\.{3,}|\. \. \.", line)
    tail = line[m.end():] if m else line
    tail = re.sub(r"\.{2,}|(?<=\s)\.(?=\s)", " ", tail)
    tail = re.sub(r"(\d)\s*,\s*(\d)", r"\1,\2", tail)
    tail = re.sub(r"(\d) (\d)", r"\1\2", tail)
    out = []
    for t in re.findall(r"[¥Ø−\-+]?\d{1,3}(?:,\d{3})*", tail):
        neg = t[0] in "¥Ø−-"
        out.append(-int(re.sub(r"\D", "", t)) if neg else int(re.sub(r"\D", "", t)))
    return out


def parse_recap(doc):
    """Recapitulation table of Title I: H. Rept. p. 27, JES p. 23 -> {name: [values]}, file, page."""
    fn, pno = (HRPT, 27) if doc == "hrpt" else (JES, 23)
    txt = layout(fn, pno)
    out = {}
    buf = []
    for line in txt.splitlines():
        s = line.strip()
        if not s or s in ("RECAPITULATION", "RECAP ITU LA TI ON", "MILITARY PERSONNEL"):
            buf = []
            continue
        v = nums_after(s) if re.search(r"\.{3,}|\. \. \.|\s{3,}\d", s) else []
        name = re.split(r"\s*(?:\.\s?){3,}|\s{3,}", s)[0].strip(" .:")
        if len(v) >= 2 and name.isupper():
            out[re.sub(r"\s+", " ", " ".join(buf + [name]))] = v
            buf = []
        elif s.isupper() and not v:
            buf.append(s)
        else:
            buf = []
    return out, fn, pno


def run_checks(doc, rows, srpt, apx_text):
    """Arithmetic checks on the long rows of one document."""
    chk = []

    def add(acc, name, col, left, right, formula, note="", tol=0):
        ok = (left is not None and right is not None and abs(left - right) <= tol)
        chk.append({"документ": "H. Rept. 119-715" if doc == "hrpt" else "JES (P.L. 119-75, разд. A)",
                    "счёт": acc, "проверка": name, "столбец": col, "левая_часть": left, "правая_часть": right,
                    "разница": (left - right) if left is not None and right is not None else "",
                    "ok": 1 if ok else 0, "формула": formula, "note": note})

    by_acc = {}
    for r in rows:
        by_acc.setdefault(r["счёт"], []).append(r)
    cols = (["Budget Request", "Committee Recommended", "Change from Request"] if doc == "hrpt"
            else ["Budget Request", "Final Bill"])
    for acc, rs in by_acc.items():
        def val(rt, col, cond=lambda r: True):
            xs = [r["значение_тыс_долл"] for r in rs if r["тип_строки"] == rt and r["столбец"] == col and cond(r)]
            return xs
        pages = sorted({r["стр_файла"] for r in rs})
        for col in cols:
            lines = val("m1_line", col)
            reimb = val("less_reimbursables", col)
            und = val("undistributed_adjustment", col)
            t1 = val("total_title_I", col)
            hc = val("health_care_contribution", col)
            tot = val("total_account", col)
            left = sum(lines) + sum(reimb) + sum(und)
            add(acc, "1_строки_плюс_корректировки_=_итог_раздела_I", col, left, t1[0] if t1 else None,
                f"Σ {len(lines)} строк M-1 + Less Reimbursables + Undistributed = Total, Title I (с. {pages})")
            add(acc, "2_итог_раздела_I_плюс_строки_300_=_итог_счёта", col, (t1[0] if t1 else 0) + sum(hc),
                tot[0] if tot else None, f"Total, Title I + Σ {len(hc)} строк 300 = Total (с. {pages})")
        # detail lines
        seq = sorted({(r["порядок_в_таблице"], r["тип_строки"], r["строка_M1"], r["родительская_строка"])
                      for r in rs})
        colR = "Committee Recommended" if doc == "hrpt" else "Final Bill"
        und = [r["значение_тыс_долл"] for r in rs if r["тип_строки"] == "undistributed_adjustment"
               and r["столбец"] == colR]
        det_u = [r["значение_тыс_долл"] for r in rs if r["тип_строки"] == "adjustment_detail"
                 and r["родительская_строка"] == "UNDISTRIBUTED"]
        if und:
            add(acc, "3_детализация_=_нераспределённая_корректировка", colR, sum(det_u), und[0],
                "Σ строк детализации под Undistributed Adjustment = Undistributed Adjustment")
        # changes on M-1 lines
        line_vals = {}
        for r in rs:
            if r["тип_строки"] in ("m1_line", "health_care_contribution"):
                line_vals.setdefault((r["порядок_в_таблице"], r["строка_M1"], r["название"]), {})[r["столбец"]] = \
                    r["значение_тыс_долл"]
        det_l = {}
        for r in rs:
            if r["тип_строки"] == "adjustment_detail" and r["родительская_строка"] not in ("UNDISTRIBUTED", None, ""):
                det_l.setdefault(r["родительская_строка"], []).append(r["значение_тыс_долл"])
        n_eq = n_tot = 0
        for (sq, m1, title), v in sorted(line_vals.items()):
            req, fin = v.get("Budget Request"), v.get(colR)
            if doc == "hrpt":
                ch = v.get("Change from Request")
                add(acc, "4_рекомендация_минус_запрос_=_разница", f"строка {m1} {title}", fin - req, ch,
                    "Committee Recommended − Budget Request = Change from Request")
            if m1 in det_l:
                add(acc, "5_детализация_изменения_строки", f"строка {m1} {title}", sum(det_l[m1]), fin - req,
                    f"Σ детализации под строкой = {colR} − Budget Request")
            elif m1 != "300":
                n_tot += 1
                n_eq += (req == fin)
                if req != fin:
                    add(acc, "6_строка_без_детализации:_запрос_=_итог", f"строка {m1} {title}", fin, req,
                        f"{colR} = Budget Request (строка без детализации изменения)")
        add(acc, "6_строки_без_детализации:_запрос_=_итог (число строк)", colR, n_eq, n_tot,
            f"число строк M-1 без детализации, у которых {colR} = Budget Request / всего таких строк")
        if doc == "jes" and srpt is not None:
            i = [a[1] for a in ACCOUNTS].index(acc)
            sr = srpt.get(i)
            if sr:
                for (sq, m1, title), v in sorted(line_vals.items()):
                    if m1 == "300":
                        continue
                    s_line = sr["lines"].get(m1)
                    add(acc, "7_запрос_JES_=_S._Rept._119-52_(2026 budget estimate)", f"строка {m1} {title}",
                        v.get("Budget Request"), s_line[1] if s_line else None,
                        f"JES Budget Request = S. Rept. 119-52, с. {s_line[2] if s_line else '—'}")
                    mine = ba_of(i, m1).split(" ")[0]
                    add(acc, "8_подстатья_по_номеру_строки_=_рубрика_S._Rept.", f"строка {m1} {title}",
                        1 if s_line and s_line[0] == mine else 0, 1,
                        f"рубрика S. Rept.: {s_line[0] if s_line else '—'}; по номеру строки: {mine}")
                n_j = len([1 for k in line_vals if k[1] != "300"])
                add(acc, "7a_число_строк_M-1:_JES_=_S._Rept.", "Budget Request", n_j, len([k for k in sr["lines"] if k != "300"]),
                    "число строк M-1 (без 300) в JES = в S. Rept. 119-52")
                for ba, (tv, pg) in sorted(sr["ba_total"].items()):
                    mine = sum(r["значение_тыс_долл"] for r in rs if r["тип_строки"] == "m1_line" and
                               r["столбец"] == "Budget Request" and r["подстатья"].startswith(ba + " "))
                    add(acc, "9_Σ_строк_подстатьи_(запрос_JES)_=_TOTAL,_BUDGET_ACTIVITY_S._Rept.", ba, mine, tv,
                        f"Σ строк {ba} (JES Budget Request) = TOTAL, BUDGET ACTIVITY {ba[2:]} S. Rept. 119-52, с. {pg}")
                t1 = [r["значение_тыс_долл"] for r in rs if r["тип_строки"] == "total_title_I"
                      and r["столбец"] == "Budget Request"]
                if sr["title1"]:
                    add(acc, "10_итог_раздела_I_запрос_JES_=_S._Rept.", "Budget Request", t1[0], sr["title1"][0],
                        f"S. Rept. 119-52, с. {sr['title1'][1]}")
        if doc == "jes" and apx_text:
            i = [a[1] for a in ACCOUNTS].index(acc)
            t1 = [r["значение_тыс_долл"] for r in rs if r["тип_строки"] == "total_title_I"
                  and r["столбец"] == "Final Bill"]
            if i in apx_text:
                add(acc, "11_текст_«The agreement provides $…»_=_итог_раздела_I_Final_Bill", "Final Bill",
                    apx_text[i][0] // 1000, t1[0], f"текст на с. {apx_text[i][1]} (долл. / 1000)",
                    note=apx_text[i][2])
    return chk


def jes_intro_texts():
    out = {}
    for i, pno in JES_INTRO.items():
        txt = layout(JES, pno)
        m = re.search(r"The agreement provides \$([\d,]+) for ([A-Za-z ,]+?), as follows", txt)
        if m:
            out[i] = (int(m.group(1).replace(",", "")), pno, m.group(0))
    return out


ES_ROWS = [  # label as printed (start) -> service_ru, component_ru
    ("Army Reserve", "СВ", "резерв"), ("Navy Reserve", "ВМС", "резерв"), ("Marine Corps Reserve", "МП", "резерв"),
    ("Air Force Reserve", "ВВС", "резерв"), ("Army National Guard", "СВ", "Национальная гвардия"),
    ("Air National Guard", "ВВС", "Национальная гвардия"), ("Total, Active Forces", "всего", "регулярные"),
    ("Total, Selected", "всего", "резервные компоненты (Selected Reserve)"),
    ("Total, Military", "всего", "все компоненты"),
    ("Army", "СВ", "регулярные"), ("Navy", "ВМС", "регулярные"), ("Marine Corps", "МП", "регулярные"),
    ("Air Force", "ВВС", "регулярные"), ("Space Force", "КС", "регулярные"),
]


def es_numbers(tail):
    tail = re.sub(r"\.{2,}|(?<=\s)\.(?=\s)|\s\.\s*$", " ", tail)
    out = []
    for t in re.findall(r"–––|---|[¥\-−]?\d{1,3}(?:,\d{3})*", tail):
        out.append(t)
    return out


def parse_end_strength():
    """End strength tables: H. Rept. 119-715 file p. 29 (and overall tables p. 28), JES file p. 24."""
    out = []
    specs = [
        ("H. Rept. 119-715", HRPT, 29, "Summary of Military Personnel End Strength",
         [("2026", "Fiscal year 2026 authorized", "утверждено законом (authorized)"),
          ("2027", "Fiscal year 2027 Budget Request", "запрос"),
          ("2027", "Fiscal year 2027 Committee Recommended", "рекомендация комитета"),
          ("2027", "Change from request", "разница"),
          ("2027", "Change from fiscal year 2026", "разница")]),
        ("JES (P.L. 119-75, разд. A)", JES, 24, "Summary of Military Personnel End Strength",
         [("2025", "Fiscal year 2025 Authorized", "утверждено законом (authorized)"),
          ("2026", "Fiscal year 2026 Budget Request", "запрос"),
          ("2026", "Fiscal year 2026 Final Bill", "закон (Final Bill)"),
          ("2026", "Change from request", "разница"),
          ("2026", "Change from fiscal year 2025", "разница")]),
    ]
    for docname, fn, pno, table, cols in specs:
        txt = layout(fn, pno)
        pp = str(pno - 8) if fn == HRPT else JES_PRINTED[pno]
        buf = None
        seq = 0
        for line in txt.splitlines():
            s0 = line.strip()
            if not s0:
                continue
            lab = None
            for name, svc, comp in ES_ROWS:
                if re.match(re.escape(name) + r"(\b|\s|\.)", s0):
                    lab = (name, svc, comp)
                    break
            if lab is None and buf is None:
                continue
            if lab is not None:
                rest = s0[len(lab[0]):]
            else:
                rest = s0
            nums = es_numbers(rest)
            if lab is not None and len(nums) < 3:
                buf = lab
                continue
            if lab is None:
                lab, buf = buf, None
                if len(nums) < 3:
                    continue
            buf = None
            if docname.startswith("JES") and len(nums) == 4:
                # the "Change from request" column is printed as a dash ("---") on the image; the OCR layer lost it
                nums = nums[:3] + ["---"] + nums[3:]
            seq += 1
            for (year, col, status), raw in zip(cols, nums):
                note = ""
                if raw in ("–––", "---"):
                    v = 0
                    note = "прочерк (" + raw + ") — записано 0"
                    if docname.startswith("JES"):
                        note += "; в OCR-слое прочерк отсутствует, виден на изображении страницы"
                else:
                    v = int(re.sub(r"\D", "", raw)) * (-1 if raw[0] in "¥-−" else 1)
                    if raw[0] == "¥":
                        note = "знак минус набран глифом «¥» (так в текстовом слое GPO; на изображении — «−»)"
                out.append({"документ": docname, "таблица": table, "строка": lab[0].replace("Total, Selected",
                            "Total, Selected Reserve").replace("Total, Military", "Total, Military Personnel"),
                            "вид_ВС": lab[1], "компонент": lab[2], "столбец": col, "год": year, "статус": status,
                            "значение_чел": v, "как_напечатано": raw, "файл": fn, "стр_файла": pno,
                            "стр_печатная": pp, "порядок": seq, "note": note})
    # overall tables of H. Rept. (p. 28)
    txt = layout(HRPT, 28)
    tab = None
    for line in txt.splitlines():
        s0 = line.strip()
        if s0 == "OVERALL ACTIVE END STRENGTH":
            tab, comp = "Overall Active End Strength", "регулярные"
            continue
        if s0 == "OVERALL SELECTED RESERVE END STRENGTH":
            tab, comp = "Overall Selected Reserve End Strength", "резервные компоненты (Selected Reserve)"
            continue
        if tab is None:
            continue
        m = re.match(r"^(Fiscal year 202\d [a-z ]+?|Compared with fiscal year 202\d(?: budget request)?)\s*\.{2,}\s*"
                     r"(–––|[\d,]+)\s*$", s0)
        if m:
            lab, raw = m.group(1), m.group(2)
            v = 0 if raw == "–––" else int(raw.replace(",", ""))
            year = re.search(r"202\d", lab).group(0)
            out.append({"документ": "H. Rept. 119-715", "таблица": tab, "строка": lab, "вид_ВС": "всего",
                        "компонент": comp, "столбец": "value", "год": year,
                        "статус": ("утверждено законом (authorized)" if "authorized" in lab else
                                   "запрос" if "request" in lab and "Compared" not in lab else
                                   "рекомендация комитета" if "recommendation" in lab else "разница"),
                        "значение_чел": v, "как_напечатано": raw, "файл": HRPT, "стр_файла": 28, "стр_печатная": "20",
                        "порядок": "", "note": "прочерк (–––) — записано 0" if raw == "–––" else ""})
    return out


def dehyph(text):
    text = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_quotes():
    out = []
    specs = [
        ("H. Rept. 119-715", HRPT, 14, "6", r"In title I of the Act, the Committee recommends.*?effective January 1, 2027\.",
         "повышение денежного довольствия на 2027 фин. г.: 7 % (E-5 и ниже), 6 % (E-6 — O-3), 5 % (O-4 и выше); "
         "итог раздела I с начислениями TRICARE — 204 152 890 тыс. долл."),
        ("H. Rept. 119-715", HRPT, 28, "20", r"The President.s budget request for fiscal year 2027 includes.*?levels\.",
         "рост численности на конец года: +40 100 (регулярные силы), +4 400 (Selected Reserve) к 2026 фин. г."),
        ("JES (P.L. 119-75, разд. A)", JES, 22, "22", r"The agreement provides \$[\d,]+ in Title I, Military Personnel\.",
         "итог раздела I с начислениями TRICARE (Grand Total, Military Personnel) — 193 280 322 тыс. долл."),
        ("JES (P.L. 119-75, разд. A)", JES, 24, "23", r"The agreement provides the resources required for.*?"
         r"budget request\.", "повышение денежного довольствия на 2026 фин. г. — 3,8 % для всех военнослужащих с "
         "1 января 2026 г.; численность 1 302 800 (регулярные силы) и 764 900 (Selected Reserve)"),
    ]
    for docname, fn, pno, pp, rx, what in specs:
        txt = dehyph(layout(fn, pno))
        m = re.search(rx, txt)
        out.append({"документ": docname, "файл": fn, "стр_файла": pno, "стр_печатная": pp,
                    "цитата": m.group(0) if m else "НЕ НАЙДЕНО", "содержание": what,
                    "note": ("текст OCR; сверен с изображением страницы" if fn == JES else
                             "текстовый слой GPO; переносы слов сняты")})
    return out


def end_strength_checks(es):
    chk = []
    for doc in ("H. Rept. 119-715", "JES (P.L. 119-75, разд. A)"):
        rows = [r for r in es if r["документ"] == doc and r["таблица"].startswith("Summary")]
        for col in sorted({r["столбец"] for r in rows}):
            v = {(r["вид_ВС"], r["компонент"]): r["значение_чел"] for r in rows if r["столбец"] == col}
            act = sum(x for (s, c), x in v.items() if c == "регулярные" and s != "всего")
            res = sum(x for (s, c), x in v.items() if c in ("резерв", "Национальная гвардия"))
            for name, left, right in (
                    ("16_численность:_Σ_видов_ВС_=_Total, Active Forces", act, v.get(("всего", "регулярные"))),
                    ("17_численность:_Σ_резервных_компонентов_=_Total, Selected Reserve", res,
                     v.get(("всего", "резервные компоненты (Selected Reserve)"))),
                    ("18_численность:_регулярные_+_резерв_=_Total, Military Personnel",
                     (v.get(("всего", "регулярные")) or 0) + (v.get(("всего",
                                                                     "резервные компоненты (Selected Reserve)")) or 0),
                     v.get(("всего", "все компоненты")))):
                chk.append({"документ": doc, "счёт": "численность", "проверка": name, "столбец": col,
                            "левая_часть": left, "правая_часть": right, "разница": left - right if right is not None
                            else "", "ok": int(right is not None and left == right), "формула": name, "note": ""})
    # H. Rept. FY 2026 authorized = JES FY 2026 Final Bill, by row
    h = {(r["вид_ВС"], r["компонент"]): r["значение_чел"] for r in es if r["документ"].startswith("H.")
         and r["столбец"] == "Fiscal year 2026 authorized"}
    j = {(r["вид_ВС"], r["компонент"]): r["значение_чел"] for r in es if r["документ"].startswith("JES")
         and r["столбец"] == "Fiscal year 2026 Final Bill"}
    for k in h:
        chk.append({"документ": "H. Rept. 119-715 / JES", "счёт": "численность",
                    "проверка": "19_численность_2026:_authorized_(H. Rept.)_=_Final Bill_(JES)",
                    "столбец": f"{k[0]} {k[1]}", "левая_часть": h[k], "правая_часть": j.get(k),
                    "разница": h[k] - j[k] if k in j else "", "ok": int(j.get(k) == h[k]),
                    "формула": "H. Rept. с. 29 (21) = JES с. 24 (23)", "note": ""})
    return chk


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


FIELDS = ["счёт", "вид_ВС", "компонент", "строка_M1", "название", "подстатья", "столбец", "значение_тыс_долл",
          "файл", "стр_файла", "стр_печатная", "note", "код_счёта", "тип_строки", "тип_строки_ru", "год", "статус",
          "как_напечатано", "порядок_в_таблице", "родительская_строка"]
CHK_FIELDS = ["документ", "счёт", "проверка", "столбец", "левая_часть", "правая_часть", "разница", "ok", "формула",
              "note"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outdir", default=str(ROOT / "data/milpers"))
    ap.add_argument("--dump", action="store_true", help="print parsed rows")
    a = ap.parse_args()

    res = {}
    for doc, fn, pagemap in (("hrpt", HRPT, HRPT_PAGES), ("jes", JES, JES_PAGES)):
        pdf = pdfplumber.open(str(ROOT / fn))
        tabs = {}
        for i, pages in pagemap.items():
            tabs[i] = Table(pdf, pages, doc)
            if tabs[i].trailing:
                raise SystemExit(f"{doc} {ACCOUNTS[i][0]}: unassigned text {tabs[i].trailing}")
        res[doc] = (pdf, tabs)
        if a.dump:
            for i, t in tabs.items():
                print("=" * 10, doc, ACCOUNTS[i][0], {p: {k: round(v, 1) for k, v in e[0].items()}
                                                         for p, e in t.cols.items()})
                for r in t.rows:
                    print(f"  p{r['page']} {r['m1'] or '':>4} {row_type(r):26} {r['title'][:60]:60} {r['vals']}")
    if a.dump:
        return
    srpt = parse_srpt(str(ROOT / SRPT))
    intro = jes_intro_texts()
    allchk = []
    for doc, fname, label in (("hrpt", "m1_elements_fy2027_request_hrpt119-715.csv", HRPT),
                              ("jes", "m1_elements_fy2026_enacted_jes.csv", JES)):
        pdf, tabs = res[doc]
        rows = build_rows(doc, tabs, pdf, label)
        bad = [r for r in rows if r["значение_тыс_долл"] == ""]
        if bad:
            raise SystemExit(f"unparsed values: {bad[:3]}")
        write_csv(os.path.join(a.outdir, fname), rows, FIELDS)
        print(f"{fname}: {len(rows)} rows")
        allchk += run_checks(doc, rows, srpt if doc == "jes" else None, intro if doc == "jes" else None)
        # recapitulation table
        rec, rfn, rp = parse_recap(doc)
        colR = "Committee Recommended" if doc == "hrpt" else "Final Bill"
        for i, (key, title_apx, code, svc, comp) in enumerate(ACCOUNTS):
            rv = rec.get(key)
            for k, col in ((0, "Budget Request"), (1, colR)):
                t1 = [r["значение_тыс_долл"] for r in rows if r["счёт"] == title_apx and
                      r["тип_строки"] == "total_title_I" and r["столбец"] == col]
                allchk.append({"документ": "H. Rept. 119-715" if doc == "hrpt" else "JES (P.L. 119-75, разд. A)",
                               "счёт": title_apx, "проверка": "12_итог_раздела_I_=_сводная_таблица_(Recapitulation)",
                               "столбец": col, "левая_часть": t1[0] if t1 else "", "правая_часть": rv[k] if rv else "",
                               "разница": (t1[0] - rv[k]) if t1 and rv else "",
                               "ok": 1 if t1 and rv and t1[0] == rv[k] else 0,
                               "формула": f"Total, Title I (таблица счёта) = строка счёта в Recapitulation, с. {rp}",
                               "note": ""})
        # recap totals
        accs = [rec.get(k[0]) for k in ACCOUNTS]
        tkey = [k for k in rec if k.startswith(("TOTAL, TITLE I", "GRAND TOTAL, TITLE I"))]
        trik = [k for k in rec if "TRICARE" in k]
        gkey = [k for k in rec if k.startswith(("TOTAL, MILITARY PERSONNEL", "GRAND TOTAL, MILITARY PERSONNEL"))]
        for k, col in ((0, "Budget Request"), (1, colR)):
            s1 = sum(v[k] for v in accs if v)
            allchk.append({"документ": "H. Rept. 119-715" if doc == "hrpt" else "JES (P.L. 119-75, разд. A)",
                           "счёт": "все 11 счетов", "проверка": "13_Σ_счетов_=_итог_раздела_I_(Recapitulation)",
                           "столбец": col, "левая_часть": s1, "правая_часть": rec[tkey[0]][k],
                           "разница": s1 - rec[tkey[0]][k], "ok": int(s1 == rec[tkey[0]][k]),
                           "формула": f"Σ 11 строк = «{tkey[0]}», с. {rp}", "note": ""})
            hc = sum(r["значение_тыс_долл"] for r in rows if r["тип_строки"] == "health_care_contribution"
                     and r["столбец"] == col)
            allchk.append({"документ": "H. Rept. 119-715" if doc == "hrpt" else "JES (P.L. 119-75, разд. A)",
                           "счёт": "все 11 счетов", "проверка": "14_Σ_строк_300_=_итог_TRICARE_(Recapitulation)",
                           "столбец": col, "левая_часть": hc, "правая_часть": rec[trik[0]][k],
                           "разница": hc - rec[trik[0]][k], "ok": int(hc == rec[trik[0]][k]),
                           "формула": f"Σ строк 300 всех таблиц = «{trik[0]}», с. {rp}", "note": ""})
            g = rec[tkey[0]][k] + rec[trik[0]][k]
            allchk.append({"документ": "H. Rept. 119-715" if doc == "hrpt" else "JES (P.L. 119-75, разд. A)",
                           "счёт": "все 11 счетов", "проверка": "15_итог_раздела_I_+_TRICARE_=_всего",
                           "столбец": col, "левая_часть": g, "правая_часть": rec[gkey[0]][k],
                           "разница": g - rec[gkey[0]][k], "ok": int(g == rec[gkey[0]][k]),
                           "формула": f"«{tkey[0]}» + «{trik[0]}» = «{gkey[0]}», с. {rp}", "note": ""})
    es = parse_end_strength()
    write_csv(os.path.join(a.outdir, "m1_end_strength_hrpt_jes.csv"), es,
              ["документ", "таблица", "строка", "вид_ВС", "компонент", "столбец", "год", "статус", "значение_чел",
               "как_напечатано", "файл", "стр_файла", "стр_печатная", "порядок", "note"])
    print(f"m1_end_strength_hrpt_jes.csv: {len(es)} rows")
    allchk += end_strength_checks(es)
    qs = parse_quotes()
    write_csv(os.path.join(a.outdir, "m1_text_quotes_hrpt_jes.csv"), qs,
              ["документ", "файл", "стр_файла", "стр_печатная", "цитата", "содержание", "note"])
    print(f"m1_text_quotes_hrpt_jes.csv: {len(qs)} rows")
    # printed page numbers of H. Rept. (= file page - 8)
    hp = res["hrpt"][0]
    for pno in [14, 27, 28, 29] + [p for ps in HRPT_PAGES.values() for p in ps]:
        pp = printed_page_hrpt(hp, pno)
        allchk.append({"документ": "H. Rept. 119-715", "счёт": "", "проверка": "20_печатная_страница_=_файл_−_8",
                       "столбец": f"с. файла {pno}", "левая_часть": int(pp) if pp else "", "правая_часть": pno - 8,
                       "разница": (int(pp) - (pno - 8)) if pp else "", "ok": int(bool(pp) and int(pp) == pno - 8),
                       "формула": "номер в колонтитуле (или «(N)» внизу титульной страницы раздела)", "note": ""})
    # amounts in the text = totals of the recapitulation tables
    for doc, q, rk in (("hrpt", qs[0], "TOTAL, MILITARY PERSONNEL"), ("jes", qs[2], "GRAND TOTAL, MILITARY PERSONNEL")):
        m = re.search(r"\$([\d,]+)", q["цитата"])
        rec = parse_recap(doc)[0]
        tv = int(m.group(1).replace(",", "")) // 1000 if m else None
        colk = 1
        allchk.append({"документ": q["документ"], "счёт": "все 11 счетов",
                       "проверка": "21_сумма_в_тексте_=_итог_сводной_таблицы", "столбец": "рекомендация / закон",
                       "левая_часть": tv, "правая_часть": rec[rk][colk], "разница": tv - rec[rk][colk],
                       "ok": int(tv == rec[rk][colk]), "формула": f"текст с. {q['стр_файла']} (долл./1000) = «{rk}»",
                       "note": ""})
    for c in allchk:
        if c["ok"] != 1 and "Space Force" in c["счёт"] and c["проверка"].startswith("2_"):
            c["note"] = ("ошибка источника, проверено по изображению с. 40 (29b): строки 300 — 38 000 и 43 000, "
                         "итог — 1 577 151")
        if c["ok"] != 1 and c["проверка"].startswith("14_") and c["документ"].startswith("JES"):
            c["note"] = ("разница 457 — та же ошибка итога КС (с. 40): итог сводной таблицы согласуется с итогом "
                         "КС 1 577 151, а не со строками 300")
    write_csv(os.path.join(a.outdir, "m1_checks.csv"), allchk, CHK_FIELDS)
    nok = sum(1 for c in allchk if c["ok"] == 1)
    print(f"m1_checks.csv: {len(allchk)} checks, ok {nok}, failed {len(allchk) - nok}")
    for c in allchk:
        if c["ok"] != 1:
            print("  FAIL", c["документ"], c["счёт"], c["проверка"], c["столбец"], c["левая_часть"],
                  c["правая_часть"], c["note"])


if __name__ == "__main__":
    main()
