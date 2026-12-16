"""Appendix FY 2027, chapter Department of War: section MILITARY PERSONNEL (file pages 1-13).

Usage (the PDF was downloaded from the internet - run only with -I):
    python3 -I tools/appendix_milpers_parse.py sources/omb/BUDGET-2027-APP-2-19_Department_of_War.pdf data/milpers \
        --file-label sources/omb/BUDGET-2027-APP-2-19_Department_of_War.pdf \
        --oc-all data/appendix/appendix_fy2027_oc_emp_all_lines.csv

Reads the section MILITARY PERSONNEL of "Appendix, Budget of the U.S. Government, Fiscal Year 2027" (chapter
Department of War, govinfo granule BUDGET-2027-APP-2-19): the Bureau Introduction (file pages 1-2, printed 235-236)
and the 23 accounts of the section (Military Personnel / Reserve Personnel / National Guard Personnel accounts,
Medicare-Eligible Retiree Health Fund Contribution accounts, Concurrent Receipt Accrual Payments to the Military
Retirement Fund).

Reuses tools/appendix_parse.py (reading helpers: two-column layout, value columns by the right edge of the number,
x1 = 234/267/300 pt in the left column and 510/543/576 pt in the right one). Words are read with x_tolerance = 1.0
(not 1.5) so that the narrow spaces (1.45 pt) of condensed labels are kept ("Unobligated balance brought forward").
Object Classification lines are NOT re-extracted: they are taken from data/appendix/appendix_fy2027_oc_emp_all_lines.csv
(already checked, see data/appendix/README.md); this script only re-reads them to confirm the values and to add the
column side (L/R).

Writes to OUT_DIR:
  appendix_fy2027_milpers_lines.csv     - every line of Program and Financing (all codes 0001-4190) and Object
                                          Classification of the 23 accounts, 3 years; appropriation language amounts
  appendix_fy2027_milpers_intro.csv     - Bureau Introduction: table "Military personnel totals with TRICARE accrual
                                          amounts" (2026 enacted, 2027 request), YEAR-END NUMBER (active, reserve
                                          forces), officers commissioned from ROTC / HPSP, quantitative statements
  appendix_fy2027_milpers_intro_text.md - verbatim text of the introduction and of the appropriation language
  appendix_fy2027_milpers_checks.csv    - arithmetic checks per account and year
  appendix_fy2027_milpers_key.csv       - key lines per account and year (one row per account x year)
"""
import argparse
import collections
import csv
import importlib.util
import os
import re
import sys
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("appendix_parse", ROOT / "tools" / "appendix_parse.py")
AP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AP)

YEARS, COLHDR, PAGE_OFFSET = AP.YEARS, AP.COLHDR, AP.PAGE_OFFSET
NUM, DOTS, IDRX = AP.NUM, AP.DOTS, AP.IDRX
CODE4 = re.compile(r"^\d{4}$")
LAST_PAGE = 13  # the section ends on file page 13 (OPERATION AND MAINTENANCE starts there)

# account -> (service, service_ru, component, component_ru, kind)
ACCOUNTS = {
    "021-2010": ("Army", "СВ", "Active", "регулярные", "milpers"),
    "021-1004": ("Army", "СВ", "Active", "регулярные", "medicare"),
    "017-1453": ("Navy", "ВМС", "Active", "регулярные", "milpers"),
    "017-1000": ("Navy", "ВМС", "Active", "регулярные", "medicare"),
    "017-1105": ("Marine Corps", "МП", "Active", "регулярные", "milpers"),
    "017-1001": ("Marine Corps", "МП", "Active", "регулярные", "medicare"),
    "057-3500": ("Air Force", "ВВС", "Active", "регулярные", "milpers"),
    "057-1007": ("Air Force", "ВВС", "Active", "регулярные", "medicare"),
    "057-3510": ("Space Force", "КС", "Active", "регулярные", "milpers"),
    "057-1010": ("Space Force", "КС", "Active", "регулярные", "medicare"),
    "021-2070": ("Army", "СВ", "Reserve", "резерв", "milpers"),
    "021-1005": ("Army", "СВ", "Reserve", "резерв", "medicare"),
    "017-1405": ("Navy", "ВМС", "Reserve", "резерв", "milpers"),
    "017-1002": ("Navy", "ВМС", "Reserve", "резерв", "medicare"),
    "017-1108": ("Marine Corps", "МП", "Reserve", "резерв", "milpers"),
    "017-1003": ("Marine Corps", "МП", "Reserve", "резерв", "medicare"),
    "057-3700": ("Air Force", "ВВС", "Reserve", "резерв", "milpers"),
    "057-1008": ("Air Force", "ВВС", "Reserve", "резерв", "medicare"),
    "021-2060": ("Army", "СВ", "National Guard", "Национальная гвардия", "milpers"),
    "021-1006": ("Army", "СВ", "National Guard", "Национальная гвардия", "medicare"),
    "057-3850": ("Air Force", "ВВС", "National Guard", "Национальная гвардия", "milpers"),
    "057-1009": ("Air Force", "ВВС", "National Guard", "Национальная гвардия", "medicare"),
    "097-0041": ("Defense-wide", "МО (общеминистерский)", "Defense-wide", "все компоненты", "concurrent_receipt"),
}
KIND_RU = {"milpers": "содержание военнослужащих", "medicare": "взнос в фонд Medicare для военных пенсионеров",
           "concurrent_receipt": "отчисления в фонд военных пенсий (одновременное получение)"}


def pf_block(code):
    c = int(code)
    if c < 1000:
        return "Obligations by program activity"
    if c < 3000:
        return "Budgetary resources"
    if c < 4000:
        return "Change in obligated balance"
    return "Budget authority and outlays, net"


def pf_dr(code):
    c = int(code)
    if c < 800:
        return "direct" if c != 799 else "direct_total"
    if c < 900:
        return "reimbursable"
    if c == 900:
        return "total"
    return ""


# ---------------------------------------------------------------- reading
def read_lines(pdf_path, last_page, x_tol=1.0):
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages[:last_page], 1):
            W = page.width
            words = page.extract_words(x_tolerance=x_tol, extra_attrs=["fontname", "size"])
            for side, (a, b) in (("L", (0, W / 2)), ("R", (W / 2, W))):
                ws = sorted((w for w in words if a <= w["x0"] < b), key=lambda w: (w["top"], w["x0"]))
                lines = []
                for w in ws:
                    if lines and abs(lines[-1]["top"] - w["top"]) < 2.6:
                        lines[-1]["words"].append(w)
                    else:
                        lines.append({"page": pno, "side": side, "top": w["top"], "words": [w]})
                for l in sorted(lines, key=lambda l: l["top"]):
                    l["words"].sort(key=lambda w: w["x0"])
                    l["text"] = " ".join(w["text"] for w in l["words"])
                    l["nospace"] = l["text"].replace(" ", "")
                    out.append(l)
    return out


def is_leader(w):
    """Dot leader of a label (wide) - not a dash in a value column (a dash is about 24.5 pt wide)."""
    return bool(DOTS.match(w["text"])) and (w["x1"] - w["x0"]) > 30


def split_words(l):
    """Label words (right edge left of base + 180 pt) and value words; "Oct 1" stays in the label."""
    base = 36.0 if l["side"] == "L" else 312.0
    lab = [w for w in l["words"] if w["x1"] < base + 180]
    val = [w for w in l["words"] if w["x1"] >= base + 180 and not is_leader(w)]
    return lab, val


def vals(l):
    """Values by column; leaders are dropped first (in the TRICARE table the leader ends exactly at x1 = 234/510)."""
    lab, val = split_words(l)
    return AP.values(dict(l, words=[l["words"][0]] + val))


def label_of(l, skip_first=False):
    lab, _ = split_words(l)
    if skip_first:
        lab = lab[1:]
    return label_text(lab, keep_numbers=True)


def label_text(words, keep_numbers=False):
    lab = " ".join(w["text"] for w in words if keep_numbers or not (NUM.match(w["text"]) or DOTS.match(w["text"])))
    lab = re.sub(r"\.{3,}", "", lab)
    lab = re.sub(r"\s+", " ", lab).strip()
    return lab.replace("( ", "(").replace(" )", ")")


def is_body_text(l):
    return all(f.startswith("TimesNewRomanPSStd") for f in AP.fonts(l)) and \
        {round(w["size"], 1) for w in l["words"]} == {9.0}


# ---------------------------------------------------------------- parse
def parse(pdf_path):
    lines = read_lines(pdf_path, LAST_PAGE)
    intro_rows, intro_text, lang = [], [], collections.OrderedDict()
    pf_rows, oc_rows, problems = [], [], []
    phase = "intro"
    section, heading_buf, heading_last, current_title = None, [], None, None
    state, idc, code = None, None, None
    table, table_title, parent, pf_pending, oc_pending, stack = None, None, None, None, None, []
    oc_block = "direct"
    seq = collections.Counter()
    footnotes = []
    for l in lines:
        if l["top"] < 50:  # running heads
            continue
        ns = l["nospace"]
        if l["page"] == LAST_PAGE and AP.is_section(l) and l["text"].strip() == "OPERATION AND MAINTENANCE":
            break
        if AP.is_section(l):
            section = l["text"].strip()
            if phase == "intro":
                intro_text.append({"kind": "heading", "page": l["page"], "side": l["side"], "text": section})
            state = None
            continue
        if phase == "intro":
            if ns == "FederalFunds":
                phase = "accounts"
                continue
            if ns.startswith("MILITARYPERSONNELTOTALSWITHTRICARE"):
                table, table_title, parent = "tricare", label_text(l["words"]).rstrip("1,2").strip(), None
                table_title = "MILITARY PERSONNEL TOTALS WITH TRICARE ACCRUAL AMOUNTS"
                intro_text.append({"kind": "table_title", "page": l["page"], "side": l["side"], "text": table_title + "¹,²"})
                continue
            if ns.startswith("YEAR-ENDNUMBER"):
                table = "active_year_end" if section == "ACTIVE FORCES" else "reserve_year_end"
                table_title = "YEAR-END NUMBER" + ("—Continued" if "Continued" in ns else "")
                parent = parent if "Continued" in ns else None
                continue
            sizes = {round(w["size"], 1) for w in l["words"]}
            if max(sizes) <= 6.0:  # column headers (6 pt), superscripts and footnotes (4.5-4.9 pt)
                if "2025actual" in ns and section == "RESERVE FORCES" and table == "reserve_year_end" and \
                        l["page"] == 2 and l["top"] > 300:
                    table, parent = "commissioned_officers", None
                    table_title = "numbers of commissioned officers graduated from these programs"
                continue
            if ns == "✦":
                table = None
                continue
            # footnote text on page 2 (6.5 pt after a 4.9 pt superscript): "1 The 2026 column reflects ..."
            if ns.startswith("The2026column") or ns.startswith("TheFY2026column"):
                continue
            if is_body_text(l):
                colbase = 36.0 if l["side"] == "L" else 312.0
                intro_text.append({"kind": "text", "page": l["page"], "side": l["side"], "top": round(l["top"], 1),
                                   "x0_rel": round(l["words"][0]["x0"] - colbase, 1), "text": l["text"]})
                continue
            v, bad = vals(l)
            lab = label_of(l)
            if not v:
                if table == "commissioned_officers" and lab.endswith(":"):
                    parent = lab[:-1]
                continue
            if bad:
                problems.append(("intro", l["page"], lab, bad))
            colbase = 36.0 if l["side"] == "L" else 312.0
            indent = round(l["words"][0]["x0"] - colbase, 1)
            if table in ("active_year_end", "reserve_year_end"):
                level = 0 if indent < 3 else 1
                if level == 0:
                    parent = lab
                grp = lab if level == 0 else parent
            elif table == "tricare":
                level = 1 if indent >= 3 else 0
                grp = parent
                if not lab.startswith("Tricare") and not lab.startswith("Total"):
                    parent = grp = lab
                if lab.startswith("Total, Appropriated") or lab.startswith("Total, Permanent") or \
                        lab == "Total, Military Personnel":
                    grp = "Total"
            else:
                level = 1 if lab.startswith("Total") else 0
                grp = parent or lab
                if lab == "Marine Corps officer candidates":
                    parent = grp = lab
            for y in YEARS:
                if y not in v:
                    continue
                if table == "tricare" and y == "2025":
                    problems.append(("intro", l["page"], lab, "value in 2025 column of the TRICARE table"))
                    continue
                intro_rows.append({"table": table, "table_title": table_title, "group": grp, "row_label": lab,
                                   "level": level, "year": y, "raw": v[y], "page": l["page"], "side": l["side"],
                                   "top": round(l["top"], 1), "section": section})
            continue

        # ------------------------------------------------ accounts
        if AP.is_heading(l):
            txt = AP.heading_text(l)
            if txt.startswith("("):
                continue
            if heading_last and heading_last["page"] == l["page"] and heading_last["side"] == l["side"] \
                    and 0 < l["top"] - heading_last["top"] < 13:
                heading_buf.append(txt)
            else:
                heading_buf = [txt]
            heading_last = l
            current_title = " ".join(heading_buf)
            state = "LANG" if "Continued" not in current_title else None
            continue
        if ns.startswith("ObjectClassification"):
            state = "OC_HDR"
            if "Continued" not in ns:
                oc_block = "direct"
            continue
        if ns.startswith("ProgramandFinancing"):
            state = "PF_HDR"
            if "Continued" not in ns:
                stack = []
            continue
        m = IDRX.search(ns)
        if m:
            idc = "-".join(m.groups())
            code = AP.account_code(m.group(1), m.group(2))
            state = {"PF_HDR": "PF", "OC_HDR": "OC"}.get(state, state)
            continue
        if ns == "✦":
            state = None
            continue
        first = l["words"][0]["text"]
        if state == "LANG":
            if "—Continued" in l["text"]:  # second line of a "...—Continued" heading
                lang.pop(current_title, None)
                state = None
                continue
            if is_body_text(l) or l["text"].strip():
                lang.setdefault(current_title, []).append({"page": l["page"], "side": l["side"],
                                                           "top": round(l["top"], 1), "text": l["text"]})
            continue
        if state == "PF":
            if pf_pending is not None:
                if not CODE4.match(first):
                    l = dict(pf_pending, words=pf_pending["words"] + l["words"], wrapped=True)
                    first = l["words"][0]["text"]
                else:
                    problems.append((idc, pf_pending["page"], pf_pending["words"][0]["text"], "PF line without values"))
                pf_pending = None
            if not CODE4.match(first):
                if ns.endswith(":") or l["words"][0]["fontname"].endswith("BoldCond"):
                    hx = l["words"][0]["x0"] - (36.0 if l["side"] == "L" else 312.0)  # relative to the column
                    while stack and stack[-1][0] >= hx - 0.5:
                        stack.pop()
                    stack.append((hx, label_text(l["words"]).rstrip(":")))
                continue
            v, bad = vals(l)
            if not v:
                pf_pending = l
                continue
            lab = label_of(l, skip_first=True)
            lx = (l["words"][1]["x0"] if len(l["words"]) > 1 else l["words"][0]["x1"]) - \
                (36.0 if l["side"] == "L" else 312.0)
            path = [t for (x, t) in stack if x <= lx + 0.5]
            if bad:
                problems.append((idc, l["page"], first, bad))
            seq[(idc, "PF")] += 1
            for y in YEARS:
                if y not in v:
                    problems.append((idc, l["page"], first, f"no value for {y}"))
                    continue
                pf_rows.append({"idc": idc, "code": code, "title": current_title.replace("—Continued", "").strip(),
                                "schedule": "Program and Financing", "line": first, "label": lab, "year": y,
                                "raw": v[y], "page": l["page"], "side": l["side"], "top": round(l["top"], 1),
                                "seq": seq[(idc, "PF")], "path": " / ".join(path), "wrapped": bool(l.get("wrapped"))})
            continue
        if state == "OC":
            if oc_pending is not None:
                if not AP.OCCODE.match(first):
                    l = dict(oc_pending, words=oc_pending["words"] + l["words"], wrapped=True)
                    first = l["words"][0]["text"]
                oc_pending = None
            if not AP.OCCODE.match(first):
                low = ns.lower()
                if low.startswith("directobligations"):
                    oc_block = "direct"
                elif low.startswith("reimbursableobligations"):
                    oc_block = "reimbursable"
                continue
            v, bad = vals(l)
            if not v:
                oc_pending = l
                continue
            lab = label_of(l, skip_first=True)
            seq[(idc, "OC")] += 1
            for y in YEARS:
                if y in v:
                    oc_rows.append({"idc": idc, "code": code, "line": first, "label": lab, "year": y, "raw": v[y],
                                    "page": l["page"], "side": l["side"], "seq": seq[(idc, "OC")]})
            continue
    return intro_rows, intro_text, lang, pf_rows, oc_rows, problems


# a hyphen at the end of a line is kept for real compounds (full-time, non-cash ...)
KEEP_HYPHEN = re.compile(r"(?:^|\s)(?:full|non|part|self|one|tax)-$", re.I)


def iv(x):
    return int(str(x).replace(",", "")) if x not in ("", None) else 0


# ---------------------------------------------------------------- appropriation language
def lang_amounts(lang):
    """Total amount and the amount available until 30 Sep 2028 (PCS travel) from the appropriation language."""
    out = {}
    for title, ls in lang.items():
        txt = ""
        for x in ls:
            t = x["text"]
            if txt.endswith("-") and t[:1].islower() and not KEEP_HYPHEN.search(txt):
                txt = txt[:-1] + t
            elif txt.endswith("-"):
                txt = txt + t
            else:
                txt = (txt + " " + t).strip()
        amounts = re.findall(r"\$(\d{1,3}(?:,\d{3})+|\d+)", txt)
        m_pcs = re.search(r"of which \$(\d{1,3}(?:,\d{3})+)\s+shall\s+remain available until September 30,\s*2028", txt)
        out[title] = {"text": txt, "total": amounts[0] if amounts else None,
                      "pcs": m_pcs.group(1) if m_pcs else None, "first": ls[0], "last": ls[-1]}
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf")
    ap.add_argument("outdir")
    ap.add_argument("--file-label", default=None)
    ap.add_argument("--oc-all", default=str(ROOT / "data/appendix/appendix_fy2027_oc_emp_all_lines.csv"))
    a = ap.parse_args()
    flabel = a.file_label or a.pdf
    intro_rows, intro_text, lang, pf_rows, oc_parsed, problems = parse(a.pdf)
    la = lang_amounts(lang)

    # --- reuse Object Classification rows of the existing data set
    with open(a.oc_all, encoding="utf-8") as f:
        oc_reused = [r for r in csv.DictReader(f)
                     if r["appendix_section"] == "MILITARY PERSONNEL" and r["schedule"] == "Object Classification"]
    parsed_idx = {(r["idc"], r["year"], r["seq"]): r for r in oc_parsed}
    oc_mismatch = []
    for r in oc_reused:
        p = parsed_idx.get((r["id_code"], r["year"], int(r["seq_in_schedule"])))
        if p is None or p["line"] != r["line"] or iv(p["raw"]) != int(r["value"]) or p["page"] != int(r["page"]):
            oc_mismatch.append((r["id_code"], r["year"], r["line"], r["value"], p and p["raw"]))
    if len(oc_parsed) != len(oc_reused):
        oc_mismatch.append(("count", len(oc_parsed), len(oc_reused)))

    titles = {}
    for r in pf_rows:
        titles.setdefault(r["idc"], r["title"])

    os.makedirs(a.outdir, exist_ok=True)
    # ------------------------------------------------ lines CSV
    cols = ["account_code", "account_title", "service", "service_ru", "component", "component_ru", "account_kind",
            "schedule", "pf_block", "subheader_path", "block", "line", "line_title", "seq_in_schedule", "year",
            "column_header", "value", "value_as_printed", "unit", "file", "page", "printed_page", "column_side",
            "id_code", "source", "note"]
    out = []

    def base(code, idc):
        s = ACCOUNTS[code]
        return {"account_code": code, "account_title": AP.title_case(titles.get(idc, "")), "service": s[0],
                "service_ru": s[1], "component": s[2], "component_ru": s[3], "account_kind": s[4], "id_code": idc,
                "file": flabel}

    for r in pf_rows:
        o = base(r["code"], r["idc"])
        n = []
        if r["raw"] == "":
            n.append("в документе прочерк (.................) — записано 0")
        if r["wrapped"]:
            n.append("наименование строки перенесено на следующую строку документа")
        o.update({"schedule": "Program and Financing", "pf_block": pf_block(r["line"]), "subheader_path": r["path"],
                  "block": pf_dr(r["line"]) if int(r["line"]) < 1000 else "", "line": r["line"],
                  "line_title": r["label"], "seq_in_schedule": r["seq"], "year": r["year"],
                  "column_header": COLHDR[r["year"]], "value": iv(r["raw"]),
                  "value_as_printed": r["raw"] if r["raw"] != "" else ".................", "unit": "млн долл.",
                  "page": r["page"], "printed_page": r["page"] + PAGE_OFFSET, "column_side": r["side"],
                  "source": "разобрано tools/appendix_milpers_parse.py", "note": "; ".join(n)})
        out.append(o)
    side_idx = {(r["idc"], r["year"], r["seq"]): r["side"] for r in oc_parsed}
    for r in oc_reused:
        o = base(r["account_code"], r["id_code"])
        n = [r["note"]] if r["note"] else []
        o.update({"schedule": "Object Classification", "pf_block": "", "subheader_path": "", "block": r["block"],
                  "line": r["line"], "line_title": r["line_title"], "seq_in_schedule": r["seq_in_schedule"],
                  "year": r["year"], "column_header": r["column_header"], "value": r["value"],
                  "value_as_printed": r["value_as_printed"], "unit": r["unit"], "page": r["page"],
                  "printed_page": r["printed_page"],
                  "column_side": side_idx.get((r["id_code"], r["year"], int(r["seq_in_schedule"])), ""),
                  "source": "повторно использовано: data/appendix/appendix_fy2027_oc_emp_all_lines.csv "
                            "(значение подтверждено повторным чтением)", "note": "; ".join(n)})
        out.append(o)
    # appropriation language amounts (FY 2027 request, dollars)
    for title, d in la.items():
        idc = next((i for i, t in titles.items() if t == title), None)
        if idc is None:
            problems.append(("lang", title, "no account for appropriation language"))
            continue
        code = AP.account_code(*idc.split("-")[:2])
        for key, val, lt in (("LANG.total", d["total"], "Сумма ассигнования в тексте законопроекта (appropriation language), долл."),
                             ("LANG.pcs_until_2028", d["pcs"], "в т. ч. доступно до 30.09.2028 на переезды к новому месту службы "
                                                               "(permanent change of station travel) и командировки между местами службы, долл.")):
            if val is None:
                continue
            o = base(code, idc)
            o.update({"schedule": "Appropriations language", "pf_block": "", "subheader_path": "", "block": "",
                      "line": key, "line_title": lt, "seq_in_schedule": "", "year": "2027",
                      "column_header": "запрос на 2027 фин. г. (текст ассигнования)", "value": iv(val),
                      "value_as_printed": "$" + val, "unit": "долл.", "page": d["first"]["page"],
                      "printed_page": d["first"]["page"] + PAGE_OFFSET, "column_side": d["first"]["side"],
                      "source": "разобрано tools/appendix_milpers_parse.py",
                      "note": f"текст ассигнования: с. {d['first']['page']}{d['first']['side']}–{d['last']['page']}"
                              f"{d['last']['side']} файла"})
            out.append(o)

    # ------------------------------------------------ notes on source peculiarities
    idx = collections.defaultdict(dict)
    for o in out:
        idx[(o["account_code"], o["schedule"], o["line"], o["seq_in_schedule"])][o["year"]] = o
    pcs_lang = {o["account_code"]: o["value"] for o in out if o["line"] == "LANG.pcs_until_2028"}

    def add_note(o, s):
        o["note"] = (o["note"] + "; " if o["note"] else "") + s

    dup122 = collections.Counter()
    for o in out:
        if o["schedule"] == "Object Classification" and o["line"] == "12.2" and o["year"] == "2025":
            dup122[o["account_code"]] += 1
    for o in out:
        c, ln, y = o["account_code"], o["line"], o["year"]
        if o["schedule"] == "Object Classification" and ln == "12.2" and dup122[c] > 1:
            add_note(o, "строка 12.2 «Military personnel benefits» напечатана в таблице дважды с одинаковым "
                        "наименованием; различаются по seq_in_schedule; содержание строк в документе не раскрыто")
        if o["schedule"] == "Program and Financing" and ln == "0004" and y == "2027":
            if c == "021-2010":
                add_note(o, f"2027: строка 0004 «Subsistence of enlisted personnel» = {o['value']} млн долл. совпадает с суммой "
                            f"на переезды (PCS) в тексте ассигнования (${pcs_lang.get(c, 0):,}), а строка 0005 PCS — "
                            "прочерк; у остальных видов ВС 0004 за 2027 г. — прочерк, 0005 — сумма PCS из текста "
                            "ассигнования; вероятно смещение строки в источнике (не исправлялось)")
            elif o["value"] == 0:
                add_note(o, "2027: питание рядового состава отдельной строкой не показано (прочерк)")
        if o["schedule"] == "Program and Financing" and ln == "0005" and y == "2027" and c in pcs_lang:
            if o["value"] == 0:
                add_note(o, "2027: прочерк; сумма PCS из текста ассигнования показана в строке 0004 (см. её примечание)")
            else:
                add_note(o, f"совпадает с суммой PCS в тексте ассигнования (${pcs_lang[c]:,}) с округлением")
        if c == "017-1405" and y == "2026" and ((o["schedule"] == "Program and Financing" and ln in ("0001", "0801")) or
                                                (o["schedule"] == "Object Classification" and ln == "99.0")):
            add_note(o, "2026: Program and Financing 0001 = 2 754, 0801 = 42; Object Classification 99.0 прямые = 2 755, "
                        "возмездные = 41 (итог 0900 = 99.9 = 2 796 совпадает) — расхождение в источнике на 1 млн долл.")
        if c == "057-3510" and o["schedule"] == "Object Classification" and ln == "99.9":
            add_note(o, "у счёта нет строк 99.0 (возмездных обязательств нет); 99.9 = сумма строк классов")
        if o["account_kind"] == "medicare" and o["schedule"] == "Program and Financing" and ln == "0900":
            add_note(o, "в документе: «Total new obligations, unexpired accounts (object class 12.2)» — таблицы Object "
                        "Classification у счёта нет, все обязательства — класс 12.2")
        if c == "097-0041":
            add_note(o, "счёт раздела MILITARY PERSONNEL без деления по видам ВС; обязательные ассигнования; справочно")

    out.sort(key=lambda o: (list(ACCOUNTS).index(o["account_code"]),
                            {"Appropriations language": 0, "Program and Financing": 1, "Object Classification": 2}[o["schedule"]],
                            int(o["seq_in_schedule"] or 0), o["year"]))
    p_lines = os.path.join(a.outdir, "appendix_fy2027_milpers_lines.csv")
    with open(p_lines, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    # ------------------------------------------------ checks
    V = collections.defaultdict(lambda: collections.defaultdict(list))
    for o in out:
        V[(o["account_code"], o["year"])][(o["schedule"], o["line"], o["block"])].append(int(o["value"]))

    def g(acc, y, sch, line, block=None, default=None):
        d = V[(acc, y)]
        hits = [v for (s, l, b), vs in d.items() if s == sch and l == line and (block is None or b == block) for v in vs]
        return sum(hits) if hits else default

    checks = []

    def chk(acc, y, name, left, right, formula):
        if left is None or right is None:
            return
        checks.append({"account_code": acc, "year": y, "check": name, "formula": formula, "left": left, "right": right,
                       "diff": left - right, "ok": int(left == right)})

    for acc in ACCOUNTS:
        for y in YEARS:
            d = V[(acc, y)]
            if not d:
                continue
            act = sum(v for (s, l, b), vs in d.items() if s == "Program and Financing" and l < "0799" for v in vs)
            reimb = sum(v for (s, l, b), vs in d.items() if s == "Program and Financing" and "0800" < l < "0900" for v in vs)
            t0799, t0900 = g(acc, y, "Program and Financing", "0799"), g(acc, y, "Program and Financing", "0900")
            if t0799 is not None:
                chk(acc, y, "P&F: сумма строк программной деятельности = 0799", act, t0799, "Σ 0001…0099 = 0799")
                chk(acc, y, "P&F: 0799 + возмездные = 0900", t0799 + reimb, t0900, "0799 + Σ 0801…0899 = 0900")
            else:
                chk(acc, y, "P&F: сумма строк программной деятельности = 0900", act + reimb, t0900, "Σ 0001…0899 = 0900")
            chk(acc, y, "P&F: 0900 = 3010", t0900, g(acc, y, "Program and Financing", "3010"), "0900 = 3010")
            o4020, o4110 = g(acc, y, "Program and Financing", "4020"), g(acc, y, "Program and Financing", "4110")
            o4010, o4100 = g(acc, y, "Program and Financing", "4010"), g(acc, y, "Program and Financing", "4100")
            o4101 = g(acc, y, "Program and Financing", "4101")
            gross = (o4020 if o4020 is not None else (o4010 or 0)) + \
                    (o4110 if o4110 is not None else (o4100 or 0) + (o4101 or 0))
            o3020 = g(acc, y, "Program and Financing", "3020")
            if o3020 is not None:
                chk(acc, y, "P&F: кассовые расходы (валовые) дискр. + обяз. = −3020", gross, -o3020,
                    "4020 (или 4010) + 4110 (или 4100 + 4101) = −3020")
            a1100 = [v for (s, l, b), vs in d.items() if s == "Program and Financing" and l in ("1100", "1120", "1121")
                     for v in vs]
            t1160 = g(acc, y, "Program and Financing", "1160")
            if t1160 is not None:
                chk(acc, y, "P&F: 1100 + 1120 + 1121 = 1160", sum(a1100), t1160, "1100 + Σ1120 + Σ1121 = 1160")
            # Object Classification
            if any(s == "Object Classification" for (s, l, b) in d):
                c116, c117, c119 = (g(acc, y, "Object Classification", x) for x in ("11.6", "11.7", "11.9"))
                chk(acc, y, "OC: 11.6 + 11.7 = 11.9", (c116 or 0) + (c117 or 0), c119, "11.6 + 11.7 = 11.9")
                det = sum(v for (s, l, b), vs in d.items() if s == "Object Classification" and b == "direct"
                          and not l.startswith("99") and l not in ("11.6", "11.7") for v in vs)
                d990 = g(acc, y, "Object Classification", "99.0", "direct")
                r990 = g(acc, y, "Object Classification", "99.0", "reimbursable")
                t999 = g(acc, y, "Object Classification", "99.9")
                if d990 is not None:
                    chk(acc, y, "OC: сумма прямых классов = 99.0 (прямые)", det, d990, "11.9 + 12.2 + … + 43.0 = 99.0 D")
                    chk(acc, y, "OC: 99.0 D + 99.0 R = 99.9", d990 + (r990 or 0), t999, "99.0 D + 99.0 R = 99.9")
                    chk(acc, y, "OC 99.0 D = P&F 0799 (или Σ 0001…0099)", d990, t0799 if t0799 is not None else act,
                        "99.0 D = 0799 / Σ 0001…0099")
                    chk(acc, y, "OC 99.0 R = P&F 0801", r990 or 0, reimb, "99.0 R = Σ 0801…0899")
                else:
                    chk(acc, y, "OC: сумма классов = 99.9", det, t999, "11.9 + 12.2 + … = 99.9 (строк 99.0 нет)")
                chk(acc, y, "OC 99.9 = P&F 0900", t999, t0900, "99.9 = 0900")
            # Medicare accounts: officers + enlisted = 0900 = 1100
            if ACCOUNTS[acc][4] in ("medicare", "concurrent_receipt"):
                chk(acc, y, "P&F: 0900 = 1100 (или 1260)", t0900,
                    g(acc, y, "Program and Financing", "1100") or g(acc, y, "Program and Financing", "1260"),
                    "0900 = 1100 / 1260")
        if acc in pcs_lang or any(o["line"] == "LANG.total" and o["account_code"] == acc for o in out):
            tot = next((o["value"] for o in out if o["line"] == "LANG.total" and o["account_code"] == acc), None)
            a1100_27 = g(acc, "2027", "Program and Financing", "1100")
            if tot is not None and a1100_27 is not None:
                checks.append({"account_code": acc, "year": "2027", "check": "Текст ассигнования ≈ 1100 (2027)",
                               "formula": "round(LANG.total / 10^6) = 1100", "left": round(tot / 1e6),
                               "right": a1100_27, "diff": round(tot / 1e6) - a1100_27,
                               "ok": int(round(tot / 1e6) == a1100_27)})
            if acc in pcs_lang:
                p05 = g(acc, "2027", "Program and Financing", "0005")
                p04 = g(acc, "2027", "Program and Financing", "0004")
                checks.append({"account_code": acc, "year": "2027", "check": "Сумма PCS в тексте ассигнования ≈ 0005 (2027)",
                               "formula": "round(LANG.pcs / 10^6) = 0005", "left": round(pcs_lang[acc] / 1e6),
                               "right": p05, "diff": round(pcs_lang[acc] / 1e6) - (p05 or 0),
                               "ok": int(round(pcs_lang[acc] / 1e6) == p05),
                               "note": "" if round(pcs_lang[acc] / 1e6) == p05 else
                               f"не совпадает; строка 0004 (Subsistence) за 2027 г. = {p04}"})

    # ------------------------------------------------ intro rows -> CSV + intro checks
    intro_out = []
    seqi = collections.Counter()
    for r in intro_rows:
        seqi[(r["table"], r["year"])] += 1
        hdr = {"tricare": {"2026": "2026 Appropriation Enacted ($ mil) With Accrual",
                           "2027": "2027 Appropriation Request ($ mil) With Accrual"}}.get(r["table"], {
            "2025": "2025 actual", "2026": "2026 est.¹", "2027": "2027 est."})[r["year"]]
        status = {"tricare": {"2026": "утверждено (enacted)", "2027": "запрос (request)"}}.get(
            r["table"], {"2025": "факт (actual)", "2026": "оценка (est.)", "2027": "оценка/запрос (est.)"})[r["year"]]
        unit = "млн долл." if r["table"] == "tricare" else "чел."
        intro_out.append({"table": r["table"], "table_title": r["table_title"], "section": r["section"],
                          "group": r["group"], "row_label": r["row_label"], "level": r["level"],
                          "seq_in_table": seqi[(r["table"], r["year"])], "year": r["year"], "column_header": hdr,
                          "status": status, "value": iv(r["raw"]), "value_as_printed": r["raw"], "unit": unit,
                          "file": flabel, "page": r["page"], "printed_page": r["page"] + PAGE_OFFSET,
                          "column_side": r["side"], "note": ""})
    # statements of the text
    paras = build_paragraphs(intro_text)
    stm = statements(paras)
    for s in stm:
        intro_out.append({"table": "text", "table_title": "текст вводной части (Bureau Introduction)",
                          "section": s["section"], "group": s["id"], "row_label": s["label"], "level": "",
                          "seq_in_table": "", "year": s["year"], "column_header": "", "status": s["status"],
                          "value": s["value"], "value_as_printed": s["printed"], "unit": s["unit"], "file": flabel,
                          "page": s["page"], "printed_page": s["page"] + PAGE_OFFSET, "column_side": s["side"],
                          "note": "цитата: «" + s["quote"] + "»"})
    for o in intro_out:
        if o["table"] == "tricare" and o["row_label"].startswith("Tricare") and o["group"] == "Military Personnel, Army" \
                and o["year"] == "2026":
            o["note"] = "в счёте 021-1004 (Medicare-Eligible Retiree Health Fund Contribution, Army) строка 1100 за 2026 г. = 3 552 (расхождение 1 млн долл.)"
        if o["table"] in ("active_year_end", "reserve_year_end") and o["year"] == "2026":
            o["note"] = ("сноска 1: «The FY 2026 column reflects the projected end strength levels.»"
                         if o["table"] == "active_year_end" else
                         "сноска 1: «The 2026 column reflects the FY 2026 projected end strength levels.»")
        if o["table"] == "reserve_year_end" and o["year"] == "2027" and o["group"] == "Defense total" and \
                o["row_label"] in ("Defense total", "Full-time active duty"):
            o["note"] += ("; несоответствие в источнике: сумма категорий Defense total за 2027 г. = 625 788 + 50 988 + "
                          "95 524 = 772 300 ≠ 769 300; сумма Full-time active duty по шести компонентам = 92 524 "
                          "(в строке Defense total — 95 524, на 3 000 больше); Defense total 769 300 = сумме "
                          "компонентов; не исправлялось")
        if o["table"] == "commissioned_officers" and o["year"] == "2026":
            o["note"] = "в шапке столбца знак сноски 1, текст сноски у этой таблицы не приведён"
        if o["table"] == "tricare":
            o["note"] = (o["note"] + "; " if o["note"] else "") + "сноски таблицы: «1 Direct.» «2 Totals may not add due to rounding.»"
    p_intro = os.path.join(a.outdir, "appendix_fy2027_milpers_intro.csv")
    icols = ["table", "table_title", "section", "group", "row_label", "level", "seq_in_table", "year", "column_header",
             "status", "value", "value_as_printed", "unit", "file", "page", "printed_page", "column_side", "note"]
    with open(p_intro, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=icols)
        w.writeheader()
        w.writerows(intro_out)

    # intro checks
    IT = collections.defaultdict(dict)
    for o in intro_out:
        if o["table"] != "text":
            IT[(o["table"], o["year"])][(o["group"], o["row_label"])] = o["value"]
    acc_by_title = {"Military Personnel, Army": ("021-2010", "021-1004"), "Military Personnel, Navy": ("017-1453", "017-1000"),
                    "Military Personnel, Marine Corps": ("017-1105", "017-1001"),
                    "Military Personnel, Air Force": ("057-3500", "057-1007"),
                    "Military Personnel, Space Force": ("057-3510", "057-1010"),
                    "Reserve Personnel, Army": ("021-2070", "021-1005"), "Reserve Personnel, Navy": ("017-1405", "017-1002"),
                    "Reserve Personnel, Marine Corps": ("017-1108", "017-1003"),
                    "Reserve Personnel, Air Force": ("057-3700", "057-1008"),
                    "National Guard Personnel, Army": ("021-2060", "021-1006"),
                    "National Guard Personnel, Air Force": ("057-3850", "057-1009")}
    for y in ("2026", "2027"):
        t = IT[("tricare", y)]
        sa = st = 0
        for title, (am, mc) in acc_by_title.items():
            ap_, tr_, tot_ = t.get((title, title)), t.get((title, "Tricare accrual (permanent, indefinite authority)")), \
                t.get((title, "Total, " + title))
            sa += ap_ or 0
            st += tr_ or 0
            checks.append({"account_code": am, "year": y, "check": "Вводная часть: ассигнование + TRICARE = итог",
                           "formula": f"{title} + Tricare accrual = Total", "left": (ap_ or 0) + (tr_ or 0),
                           "right": tot_, "diff": (ap_ or 0) + (tr_ or 0) - (tot_ or 0), "ok": int((ap_ or 0) + (tr_ or 0) == tot_)})
            v1100 = g(am, y, "Program and Financing", "1100")
            checks.append({"account_code": am, "year": y, "check": "Вводная часть: ассигнование = строка 1100 счёта",
                           "formula": f"{title} (вводная часть) = {am} 1100", "left": ap_, "right": v1100,
                           "diff": (ap_ or 0) - (v1100 or 0), "ok": int(ap_ == v1100)})
            m1100 = g(mc, y, "Program and Financing", "1100")
            checks.append({"account_code": mc, "year": y, "check": "Вводная часть: TRICARE accrual = 1100 счёта Medicare",
                           "formula": f"Tricare accrual ({title}) = {mc} 1100", "left": tr_, "right": m1100,
                           "diff": (tr_ or 0) - (m1100 or 0), "ok": int(tr_ == m1100)})
        for nm, val in (("Total, Appropriated Military Personnel Accounts", sa), ("Total, Permanent, Indefinite Authority", st),
                        ("Total, Military Personnel", sa + st)):
            checks.append({"account_code": "вводная часть", "year": y, "check": f"Вводная часть: сумма строк = {nm}",
                           "formula": "Σ по 11 счетам", "left": val, "right": t.get(("Total", nm)),
                           "diff": val - (t.get(("Total", nm)) or 0), "ok": int(val == t.get(("Total", nm)))})
    for tb in ("active_year_end", "reserve_year_end"):
        for y in YEARS:
            t = IT[(tb, y)]
            groups = collections.OrderedDict()
            for (grp, lab), v in t.items():
                groups.setdefault(grp, {})[lab] = v
            comp_sum = collections.Counter()
            tot_name = "Defense total"
            for grp, d in groups.items():
                parts = {k: v for k, v in d.items() if k != grp}
                checks.append({"account_code": "вводная часть", "year": y, "check": f"{tb}: {grp} = сумма категорий",
                               "formula": " + ".join(parts), "left": sum(parts.values()), "right": d.get(grp),
                               "diff": sum(parts.values()) - (d.get(grp) or 0), "ok": int(sum(parts.values()) == d.get(grp))})
                if grp != tot_name:
                    comp_sum[grp] = d.get(grp) or 0
                    for k, v in parts.items():
                        key = {"Officer": "Officers"}.get(k, k)
                        if "Academy" in k or "midshipmen" in k:
                            key = "Academy cadets and midshipmen"
                        comp_sum["cat:" + key] += v
            dt = groups.get(tot_name, {})
            checks.append({"account_code": "вводная часть", "year": y, "check": f"{tb}: Defense total = сумма видов ВС",
                           "formula": "Σ видов ВС / компонентов", "left": sum(v for k, v in comp_sum.items() if not k.startswith("cat:")),
                           "right": dt.get(tot_name), "diff": sum(v for k, v in comp_sum.items() if not k.startswith("cat:")) - (dt.get(tot_name) or 0),
                           "ok": int(sum(v for k, v in comp_sum.items() if not k.startswith("cat:")) == dt.get(tot_name))})
            for k, v in dt.items():
                if k == tot_name:
                    continue
                s = comp_sum.get("cat:" + k, 0)
                checks.append({"account_code": "вводная часть", "year": y, "check": f"{tb}: Defense total / {k} = сумма по видам ВС",
                               "formula": f"Σ {k}", "left": s, "right": v, "diff": s - v, "ok": int(s == v)})
    t = None
    for y in YEARS:
        t = IT[("commissioned_officers", y)]
        rotc = [v for (grp, lab), v in t.items() if grp == "ROTC" and lab != "Total"]
        hp = [v for (grp, lab), v in t.items() if grp.startswith("Health") and lab != "Total"]
        for grp, parts in (("ROTC", rotc), ("Health Professions scholarship", hp)):
            tot = next((v for (gg, lab), v in t.items() if gg.startswith(grp[:6]) and lab == "Total"), None)
            checks.append({"account_code": "вводная часть", "year": y, "check": f"commissioned_officers: {grp} Total = сумма",
                           "formula": "Army + Navy + Air Force", "left": sum(parts), "right": tot,
                           "diff": sum(parts) - (tot or 0), "ok": int(sum(parts) == tot)})

    for c in checks:  # explanations of the failed checks (source peculiarities, not parsing errors)
        if c["ok"]:
            continue
        nt = c.get("note", "")
        if c["check"].startswith("Вводная часть: сумма строк") and abs(c["diff"]) <= 1:
            nt = "округление: сноска 2 таблицы «Totals may not add due to rounding»"
        elif c["check"].startswith("Вводная часть: TRICARE accrual") and c["account_code"] == "021-1004":
            nt = "расхождение в источнике: вводная часть 3 551, счёт 021-1004 строки 0900 и 1100 — 3 552"
        elif c["check"].startswith("reserve_year_end"):
            nt = ("несоответствие в источнике: Full-time active duty в строке Defense total за 2027 г. = 95 524, сумма "
                  "по шести компонентам = 92 524; Defense total 769 300 = сумме компонентов")
        elif c["account_code"] == "017-1405" and c["year"] == "2026" and c["check"].startswith("OC 99.0"):
            nt = ("расхождение в источнике: P&F 0001 = 2 754, 0801 = 42; Object Classification 99.0 D = 2 755, "
                  "99.0 R = 41; итог 2 796 совпадает")
        elif c["check"].startswith("Сумма PCS") and c["account_code"] == "021-2010":
            nt = (nt + "; " if nt else "") + ("сумма PCS из текста ассигнования (1 992 млн долл.) напечатана в строке 0004 "
                                              "«Subsistence of enlisted personnel», строка 0005 — прочерк")
        c["note"] = nt

    p_chk = os.path.join(a.outdir, "appendix_fy2027_milpers_checks.csv")
    with open(p_chk, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["account_code", "year", "check", "formula", "left", "right", "diff", "ok", "note"])
        w.writeheader()
        for c in checks:
            w.writerow(c)

    # ------------------------------------------------ key table (one row per account x year)
    key_pf = ["0001", "0002", "0003", "0004", "0005", "0006", "0010", "0799", "0801", "0900", "1100", "1160", "1200",
              "1700", "1800", "1900", "3010", "3011", "3020", "3041", "4010", "4011", "4020", "4100", "4101", "4110",
              "4070", "4180", "4190"]
    key_oc = ["11.6", "11.7", "11.9", "12.2#1", "12.2#2", "13.0", "21.0", "22.0", "25.3", "25.7", "25.8", "26.0",
              "31.0", "41.0", "42.0", "43.0", "99.0D", "99.0R", "99.9"]
    p_key = os.path.join(a.outdir, "appendix_fy2027_milpers_key.csv")
    with open(p_key, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["account_code", "account_title", "service_ru", "component_ru", "account_kind", "year", "column_header"]
                   + ["PF_" + k for k in key_pf] + ["OC_" + k for k in key_oc] + ["pages_file", "pages_printed", "unit"])
        for acc in ACCOUNTS:
            rows_acc = [o for o in out if o["account_code"] == acc]
            if not rows_acc:
                continue
            pages = sorted({int(o["page"]) for o in rows_acc})
            for y in YEARS:
                rec = []
                for k in key_pf:
                    hits = [int(o["value"]) for o in rows_acc if o["schedule"] == "Program and Financing" and o["line"] == k
                            and o["year"] == y]
                    rec.append(sum(hits) if hits else "")
                occ = [o for o in rows_acc if o["schedule"] == "Object Classification" and o["year"] == y]
                n122 = 0
                for k in key_oc:
                    if k.startswith("12.2#"):
                        hs = [o for o in occ if o["line"] == "12.2"]
                        i = int(k[-1]) - 1
                        rec.append(int(hs[i]["value"]) if len(hs) > i else "")
                    elif k in ("99.0D", "99.0R"):
                        b = "direct" if k.endswith("D") else "reimbursable"
                        hs = [int(o["value"]) for o in occ if o["line"] == "99.0" and o["block"] == b]
                        rec.append(sum(hs) if hs else "")
                    else:
                        hs = [int(o["value"]) for o in occ if o["line"] == k]
                        rec.append(sum(hs) if hs else "")
                w.writerow([acc, rows_acc[0]["account_title"], ACCOUNTS[acc][1], ACCOUNTS[acc][3], ACCOUNTS[acc][4], y,
                            COLHDR[y]] + rec + [f"{pages[0]}–{pages[-1]}", f"{pages[0] + PAGE_OFFSET}–{pages[-1] + PAGE_OFFSET}",
                                                "млн долл."])

    # ------------------------------------------------ text md
    p_md = os.path.join(a.outdir, "appendix_fy2027_milpers_intro_text.md")
    write_md(p_md, flabel, paras, stm, la, titles)

    # ------------------------------------------------ report
    bad = [c for c in checks if not c["ok"]]
    print(f"intro rows: {len(intro_rows)}; statements: {len(stm)}; P&F rows: {len(pf_rows)}; "
          f"OC rows reused: {len(oc_reused)} (re-read: {len(oc_parsed)}, mismatches: {len(oc_mismatch)})")
    for m in oc_mismatch[:20]:
        print("  OC MISMATCH", m)
    print(f"accounts: {len(titles)}; appropriation language blocks: {len(la)}")
    print(f"parse problems: {len(problems)}")
    for p in problems:
        print("  PROBLEM", p)
    print(f"checks: {len(checks)}; failed: {len(bad)}")
    for c in bad:
        print("  FAIL", c)
    for p in (p_lines, p_intro, p_chk, p_key, p_md):
        print("wrote", p)


# ---------------------------------------------------------------- text helpers
def build_paragraphs(intro_text):
    """Join body-text lines into paragraphs (a new paragraph starts with an indented line, x0 = column + 6)."""
    paras, cur = [], None
    for x in intro_text:
        if x["kind"] != "text":
            if cur:
                paras.append(cur)
            cur = None
            paras.append({"kind": x["kind"], "text": x["text"], "page": x["page"], "side": x["side"], "lines": [x]})
            continue
        if cur is None or _indented(x):
            if cur:
                paras.append(cur)
            cur = {"kind": "text", "text": "", "page": x["page"], "side": x["side"], "lines": []}
        t = x["text"]
        if cur["text"].endswith("-") and t[:1].islower() and not KEEP_HYPHEN.search(cur["text"]):
            cur["text"] = cur["text"][:-1] + t
        elif cur["text"].endswith("-"):
            cur["text"] = cur["text"] + t
        else:
            cur["text"] = (cur["text"] + " " + t).strip()
        cur["lines"].append(x)
    if cur:
        paras.append(cur)
    return paras


def _indented(x):
    return x.get("x0_rel", None) is not None and x["x0_rel"] > 3


STATEMENTS = [
    ("pay_raise_E5_below", r"military pay raise of (7) percent for all military personnel ranked E-5 and below", "%",
     "Повышение денежного довольствия: E-5 и ниже", "2027"),
    ("pay_raise_E6_O3", r"(6) percent for E-6 to O-3", "%", "Повышение денежного довольствия: E-6 — O-3", "2027"),
    ("pay_raise_O4_above", r"(5) percent for O-4 and above", "%", "Повышение денежного довольствия: O-4 и выше", "2027"),
    ("rmc_enlisted_avg", r"average more than \$([\d,]+) for enlisted personnel", "долл.",
     "Среднее «регулярное военное вознаграждение» (Regular Military Compensation), рядовой и сержантский состав, более",
     "2027"),
    ("rmc_officers_avg", r"more than \$([\d,]+) for officers in FY 2027", "долл.",
     "Среднее «регулярное военное вознаграждение» (Regular Military Compensation), офицеры, более", "2027"),
    ("pl_108_375", r"Fiscal Year 2005 \(P\.L\. (108–375)\)", "", "Закон о полномочиях на национальную оборону на 2005 фин. г. "
     "(P.L. 108–375): постоянные бессрочные ассигнования на начисления TRICARE", "2005"),
    ("pl_119_75", r"FY 2026 Consolidated Appropriations \(P\.L\. (119–75)\)", "", "Сводный закон об ассигнованиях на 2026 фин. г. "
     "(P.L. 119–75) — основа столбца 2026 таблицы", "2026"),
    ("total_milpers_req_2027", r"total FY 2027 military personnel require-?\s*ments are \$([\d,]+) million", "млн долл.",
     "Общая потребность на содержание военнослужащих на 2027 фин. г. (с начислениями TRICARE)", "2027"),
    ("rotc_min_service", r"minim-?um of (three) years", "лет", "Выпускники ROTC: минимальный срок действительной службы", ""),
    ("rotc_scholarship_min_service", r"minimum period of (four) years on active duty", "лет",
     "Стипендиаты ROTC: минимальный срок действительной службы", ""),
]


SENT_END = re.compile(r"(?<![A-Z])(?<!P\.L)\.\s+(?=[A-Z])")


def statements(paras):
    out = []
    for sid, rx, unit, label, year in STATEMENTS:
        hit = None
        for p in paras:
            if p["kind"] != "text":
                continue
            m = re.search(rx, p["text"])
            if m:
                hit = (p, m)
                break
        if hit is None:
            raise SystemExit(f"statement not found: {sid}")
        p, m = hit
        # sentence around the match
        ends = [e.end() for e in SENT_END.finditer(p["text"])]
        s0 = max([e for e in ends if e <= m.start()], default=0)
        s1 = min([e for e in ends if e > m.end()], default=len(p["text"]))
        quote = p["text"][s0:s1].strip()
        val = m.group(1)
        num = {"three": 3, "four": 4}.get(val, val)
        try:
            num = int(str(num).replace(",", "")) if re.match(r"^[\d,]+$", str(num)) else num
        except ValueError:
            pass
        # line where the match starts
        pos, ln = 0, p["lines"][0]
        for x in p["lines"]:
            if pos > m.start():
                break
            ln = x
            pos += len(x["text"]) + 1
        out.append({"id": sid, "label": label, "value": num, "printed": m.group(0), "unit": unit, "year": year,
                    "status": "запрос (2027 фин. г.)" if year == "2027" else "", "page": ln["page"], "side": ln["side"],
                    "quote": quote, "section": "MILITARY PERSONNEL — ACTIVE AND RESERVE FORCES"
                    if sid not in ("rotc_min_service", "rotc_scholarship_min_service") else "RESERVE FORCES"})
    return out


def write_md(path, flabel, paras, stm, la, titles):
    L = []
    L.append("# «Приложение к бюджету правительства США на 2027 фин. г.»: раздел «Содержание военнослужащих» "
             "(Military Personnel) — текст\n")
    L.append(f"Источник: `{flabel}` (глава Department of War). Страницы: файл / печатная (печатная = файл + 234). "
             "Текст — дословно, как в документе; переносы слов в конце строк сняты; таблицы вводной части — в "
             "`appendix_fy2027_milpers_intro.csv`. Создано `tools/appendix_milpers_parse.py`.\n")
    L.append("## 1. Вводная часть (Bureau Introduction), с. 1–2 файла / 235–236 печатные\n")
    for p in paras:
        pg = f"с. {p['page']} файла / {p['page'] + PAGE_OFFSET} печ., колонка {'левая' if p['side'] == 'L' else 'правая'}"
        if p["kind"] == "heading":
            L.append(f"**{p['text']}** ({pg})\n")
        elif p["kind"] == "table_title":
            L.append(f"*Таблица:* {p['text']} ({pg}) — значения в CSV, таблица `tricare`\n")
        else:
            L.append(f"> {p['text']}\n>\n> — {pg}\n")
    L.append("## 2. Количественные утверждения вводной части\n")
    L.append("| № | Показатель | Значение | Ед. | Страница (файл / печ.) | Цитата |")
    L.append("|:--|:--|--:|:--|:--|:--|")
    for i, s in enumerate(stm, 1):
        L.append(f"| {i} | {s['label']} | {s['value']} | {s['unit']} | {s['page']} / {s['page'] + PAGE_OFFSET} | «{s['quote']}» |")
    L.append("")
    L.append("## 3. Тексты ассигнований (appropriation language) по счетам, запрос на 2027 фин. г.\n")
    L.append("Пояснительных текстов (narrative) у счетов раздела нет: за заголовком счёта следует только текст "
             "ассигнования (у счетов Medicare и 097-0041 нет и его), затем таблицы Program and Financing и Object "
             "Classification.\n")
    L.append("| Счёт | Сумма в тексте, долл. | в т. ч. до 30.09.2028 (PCS), долл. | Страница (файл / печ.) |")
    L.append("|:--|--:|--:|:--|")
    for title, d in la.items():
        idc = next((i for i, t in titles.items() if t == title), "")
        L.append(f"| {AP.title_case(title)} ({idc[:8]}) | {d['total'] or ''} | {d['pcs'] or '—'} | "
                 f"{d['first']['page']}{d['first']['side']}–{d['last']['page']}{d['last']['side']} / "
                 f"{d['first']['page'] + PAGE_OFFSET}–{d['last']['page'] + PAGE_OFFSET} |")
    L.append("")
    for title, d in la.items():
        L.append(f"**{title}** (с. {d['first']['page']} файла / {d['first']['page'] + PAGE_OFFSET} печ.)\n")
        L.append(f"> {d['text']}\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
