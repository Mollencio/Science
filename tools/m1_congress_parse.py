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
Corrections of the OCR text layer are listed in JES_FIX (each one checked against the page image) and are reported in
the `note` column. Nothing is rounded.

Writes (in --outdir):
  m1_elements_fy2027_request_hrpt119-715.csv, m1_elements_fy2026_enacted_jes.csv  (one row = line x column)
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
SRPT_PAGES = {0: [26, 27], 1: [27, 28, 29], 2: [29, 30, 31], 3: [31, 32], 4: [33, 34], 5: [34, 35], 6: [35, 36],
              7: [36, 37], 8: [37, 38], 9: [38, 39], 10: [39, 40]}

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
JES_TITLE_FIX = {
    "INCENTIVE PAVS": "INCENTIVE PAYS",
    "INCENTIVE PA VS": "INCENTIVE PAYS",
    "SPECIAL PA VS": "SPECIAL PAYS",
    "LESS REIMBURSABLE$": "LESS REIMBURSABLES",
    "HEALTH CARE CONTRIBUTlpN - OFFICERS": "HEALTH CARE CONTRIBUTION - OFFICERS",
    "PAY GROUP A TRAINING (15 DA VS & DRILLS 24/48)": "PAY GROUP A TRAINING (15 DAYS & DRILLS 24/48)",
    "PAY GROUP A TRAINING (15 DAVS & DRILLS 24/48)": "PAY GROUP A TRAINING (15 DAYS & DRILLS 24/48)",
    "•PAY GROUP F TRAINING (RECRUITS)": "PAY GROUP F TRAINING (RECRUITS)",
}
# value-level OCR artefacts that are stripped automatically (stray "." / "," before a number, blanks inside a number)
# are reported in `note`; explicit value corrections (none needed if empty) go here: (page, line, column) -> value
JES_VALUE_FIX = {}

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
            ws = words_of(page, 3.0 if doc == "jes" else 1.5)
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
                self.rows.append({"page": pno, "top": ln["top"], "m1": m1, "title": full_title,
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
            if doc == "jes":
                fixed = JES_TITLE_FIX.get(title)
                if fixed:
                    notes.append(f"OCR текстового слоя: «{title}»; название по изображению страницы")
                    title = fixed
            ba = ba_of(acc_i, r["m1"]) if rt == "m1_line" else ""
            if rt == "m1_line":
                notes.append("подстатья в таблице не напечатана; отнесена по номеру строки M-1 (рубрики ACTIVITY "
                             "1–6 S. Rept. 119-52, 2026 фин. г.)")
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
                fix = JES_VALUE_FIX.get((r["page"], r["m1"] or title, col)) if doc == "jes" else None
                if fix is not None:
                    n2.append(f"OCR: «{raw}»; исправлено по изображению страницы на {fix}")
                    v = fix
                if doc == "jes" and col == "Budget Request" and "Budget" not in hdr:
                    n2.append("шапка столбца на странице — «Request»")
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
        res[doc] = (pdf, tabs)
        if a.dump:
            for i, t in tabs.items():
                print("=" * 10, doc, ACCOUNTS[i][0], {p: {k: round(v, 1) for k, v in e[0].items()}
                                                         for p, e in t.cols.items()})
                for r in t.rows:
                    print(f"  p{r['page']} {r['m1'] or '':>4} {row_type(r):26} {r['title'][:60]:60} {r['vals']}")
                if t.trailing:
                    print("  TRAILING:", t.trailing)
    if a.dump:
        return
    return res


if __name__ == "__main__":
    main()
