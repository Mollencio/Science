"""Extract Object Classification and Employment Summary schedules from an OMB Appendix chapter.

Usage:
    python3 -I tools/appendix_parse.py CHAPTER.pdf OUT_DIR [--prefix appendix_fy2027]

Built for "Budget of the U.S. Government, Fiscal Year 2027, Appendix", chapter Department of War
(govinfo granule BUDGET-2027-APP-2-19). The page is two-column; every schedule line is read with
word coordinates (pdfplumber), values are assigned to the 2025 actual / 2026 est. / 2027 est.
columns by the right edge of the number (x1 = 234/267/300 in the left column, 510/543/576 in the
right one). Wrapped labels (code line without numbers) are joined with the next line.

Writes to OUT_DIR:
  <prefix>_civilian_by_account.csv  - per account: FTE lines 1001/2001/3001; object classes 11.1,
                                      11.3, 11.5, 11.8, 11.9, 12.1, 13.0 by block (direct /
                                      reimbursable / allocation); 99.0 direct, 99.0 reimbursable, 99.9
  <prefix>_oc_emp_all_lines.csv     - every line of every Object Classification / Employment Summary
  <prefix>_accounts.csv             - every Program and Financing schedule of the chapter (account
                                      list) with flags: has Object Classification / Employment Summary
  <prefix>_summary_by_group.csv     - control sums by group and year (FTE; classes 11.1-13.0)
and prints the results of the arithmetic checks:
  11.1+11.3+11.5+11.6+11.7+11.8 = 11.9 (per block); detail lines = 99.0 (per block);
  99.0 direct + 99.0 reimbursable (+99.5) = 99.9; 99.9 = Program and Financing line 0900
  (or the sum of program activity lines when 0900 is not printed).
"""
import argparse
import collections
import csv
import json
import os
import re
import sys

import pdfplumber

YEARS = ("2025", "2026", "2027")
COLHDR = {"2025": "2025 actual", "2026": "2026 est.", "2027": "2027 est."}
EDGES = (198.0, 231.0, 264.0)  # right edges of value columns relative to column start (36 / 312)
NUM = re.compile(r"^-?\d{1,3}(,\d{3})*$|^-?\d+$")
DOTS = re.compile(r"^\.{5,}$")
OCCODE = re.compile(r"^\d{2}\.\d$")
EMPCODE = re.compile(r"^\d{4}$")
IDRX = re.compile(r"Identificationcode(\d{3})[–-](\d{4,6})[–-](\d)[–-](\d)[–-](\d{3})")
PAGE_OFFSET = 234  # printed page = file page + 234 (running heads: file p. 2 = printed p. 236)

# Standard object class titles (OMB Circular A-11, section 83) - printed labels sometimes lose spaces
OC_TITLES = {
    "11.1": "Full-time permanent", "11.3": "Other than full-time permanent",
    "11.5": "Other personnel compensation", "11.6": "Military personnel - basic allowance for housing",
    "11.7": "Military personnel", "11.8": "Special personal services payments",
    "11.9": "Total personnel compensation", "12.1": "Civilian personnel benefits",
    "12.2": "Military personnel benefits", "13.0": "Benefits for former personnel",
    "21.0": "Travel and transportation of persons", "22.0": "Transportation of things",
    "23.1": "Rental payments to GSA", "23.2": "Rental payments to others",
    "23.3": "Communications, utilities, and miscellaneous charges", "24.0": "Printing and reproduction",
    "25.1": "Advisory and assistance services", "25.2": "Other services from non-Federal sources",
    "25.3": "Other goods and services from Federal sources", "25.4": "Operation and maintenance of facilities",
    "25.5": "Research and development contracts", "25.6": "Medical care",
    "25.7": "Operation and maintenance of equipment", "25.8": "Subsistence and support of persons",
    "26.0": "Supplies and materials", "31.0": "Equipment", "32.0": "Land and structures",
    "33.0": "Investments and loans", "41.0": "Grants, subsidies, and contributions",
    "42.0": "Insurance claims and indemnities", "43.0": "Interest and dividends", "44.0": "Refunds",
    "99.5": "Adjustment for rounding", "99.9": "Total new obligations, unexpired accounts",
}
EMP_TITLES = {
    "1001": "Direct civilian full-time equivalent employment",
    "2001": "Reimbursable civilian full-time equivalent employment",
    "3001": "Allocation account civilian full-time equivalent employment",
}
SECTION_GROUP = {
    "MILITARY PERSONNEL": "Military Personnel",
    "OPERATION AND MAINTENANCE": "Operation and Maintenance",
    "INTERNATIONAL RECONSTRUCTION AND OTHER": "Other",
    "PROCUREMENT": "Procurement",
    "RESEARCH, DEVELOPMENT, TEST, AND EVALUATION": "RDT&E",
    "MILITARY CONSTRUCTION": "Military Construction",
    "FAMILY HOUSING": "Family Housing",
    "REVOLVING AND MANAGEMENT FUNDS": "Revolving and Management Funds",
    "TRUST FUNDS": "Other",
    "GENERAL FUND RECEIPT ACCOUNTS": "Other",
    "TITLE VIII—GENERAL PROVISIONS": "Other",
}
# accounts moved to "Other" although printed in the O&M section (former Defense Health Program)
GROUP_OVERRIDE = {"097-0130": "Other", "097-0146": "Other"}
CIV = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
MAIN_OC = ("11.1", "11.3", "11.5", "11.8", "11.9", "12.1", "13.0")


# ---------------------------------------------------------------- reading
def column_lines(pdf_path):
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            W = page.width
            words = page.extract_words(x_tolerance=1.5, extra_attrs=["fontname", "size"])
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


def fonts(l):
    return {w["fontname"].split("+")[-1] for w in l["words"]}


def is_section(l):
    return fonts(l) == {"TimesNewRomanPSStd-Bold"} and {round(w["size"], 1) for w in l["words"]} == {10.0}


def is_heading(l):
    """Account heading: small caps 8/6 pt (New Century Schoolbook or Times), upper case."""
    letters = re.sub(r"[^A-Za-z]", "", l["text"])
    if l["top"] < 50 or len(letters) < 3 or letters.upper() != letters:
        return False
    if not all(f.startswith("NewCenturySchlbk") or f.startswith("TimesNewRomanPSStd") for f in fonts(l)):
        return False
    return {round(w["size"], 1) for w in l["words"]} <= {8.0, 6.0}


def heading_text(l):
    out, prev = "", None
    for w in l["words"]:
        if prev is not None and w["x0"] - prev["x1"] > 0.5:
            out += " "
        out += w["text"]
        prev = w
    out = re.sub(r"\s+", " ", out).strip()
    # words glued by the PDF text layer (x_tolerance) in two headings of accounts without OC
    for a, b in (("INCENTIVESTO", "INCENTIVES TO"), ("DEPARTMENTOF", "DEPARTMENT OF")):
        out = out.replace(a, b)
    return out


def account_code(agency, acct):
    return f"{agency}-{acct}" if len(acct) == 4 else f"{agency}-{acct[:4]}.{acct[4:].zfill(3)}"


def values(l):
    base = 36.0 if l["side"] == "L" else 312.0
    edges = [base + e for e in EDGES]
    res, bad = {}, []
    for w in l["words"][1:]:
        t = w["text"]
        if not (NUM.match(t) or DOTS.match(t)):
            continue
        d = [abs(w["x1"] - e) for e in edges]
        k = min(range(3), key=lambda i: d[i])
        if d[k] > 6:
            if NUM.match(t):
                bad.append((t, round(w["x1"], 1)))
            continue
        if YEARS[k] in res:
            bad.append((t, "duplicate column"))
        res[YEARS[k]] = "" if DOTS.match(t) else t
    return res, bad


def label_of(l):
    lab = " ".join(w["text"] for w in l["words"][1:] if not (NUM.match(w["text"]) or DOTS.match(w["text"])))
    return re.sub(r"\.{3,}", "", lab).strip()


def parse(pdf_path):
    rows, problems = [], []
    section, heading_buf, heading_last, current_title = None, [], None, None
    titles, pf_first, pf_tot = {}, {}, {}
    state, ctx, block, pending, pf_idc, pf_pending = None, {}, None, None, None, None
    for l in column_lines(pdf_path):
        if l["top"] < 50:  # running heads
            continue
        ns = l["nospace"]
        if is_section(l):
            if l["text"].strip() in SECTION_GROUP:
                section = l["text"].strip()
            state = None
            continue
        if is_heading(l):
            txt = heading_text(l)
            if txt.startswith("("):  # (INCLUDING TRANSFER OF FUNDS) etc.
                continue
            if heading_last and heading_last["page"] == l["page"] and heading_last["side"] == l["side"] \
                    and 0 < l["top"] - heading_last["top"] < 13:
                heading_buf.append(txt)
            else:
                heading_buf = [txt]
            heading_last = l
            current_title = " ".join(heading_buf)
            state = None
            continue
        if ns.startswith("ObjectClassification"):
            state = "OC_HDR"
            if "Continued" not in ns:
                block = "direct"
            continue
        if ns.startswith("EmploymentSummary"):
            state = "EMP_HDR"
            continue
        if re.match(r"^(ProgramandFinancing|SummaryofBudget|SpecialandTrustFund|BalanceSheet|Statusof|Summaryof)", ns):
            state = "PF_HDR" if ns.startswith("ProgramandFinancing") else None
            continue
        m = IDRX.search(ns)
        if m:
            agency, acct, transm, fundtype, func = m.groups()
            code, idc = account_code(agency, acct), "-".join(m.groups())
            if state == "PF_HDR":
                titles.setdefault(idc, (current_title, section))
                pf_first.setdefault(idc, l["page"])
                state, pf_idc = "PF", idc
            elif state in ("OC_HDR", "EMP_HDR"):
                kind = "OC" if state == "OC_HDR" else "EMP"
                if ctx.get("idc") != idc or ctx.get("kind") != kind:
                    ctx = {"idc": idc, "code": code, "transm": transm, "kind": kind, "section": section,
                           "title_here": current_title}
                state = kind
            continue
        first = l["words"][0]["text"]
        if state == "PF":
            if pf_pending is not None:
                if not EMPCODE.match(first):
                    l = dict(pf_pending, words=pf_pending["words"] + l["words"])
                    first = l["words"][0]["text"]
                pf_pending = None
            if re.match(r"^0\d{3}$", first):
                vals, _ = values(l)
                if not vals:
                    pf_pending = l
                    continue
                lab = " ".join(w["text"] for w in l["words"][1:]).lower()
                pf_tot.setdefault(pf_idc, {})[first] = (vals, l["page"], "total" in lab)
            continue
        if state not in ("OC", "EMP"):
            continue
        if pending is not None:
            if not (OCCODE.match(first) or EMPCODE.match(first)):
                l = dict(pending, words=pending["words"] + l["words"], wrapped=True)
                first = l["words"][0]["text"]
            else:
                problems.append((ctx["idc"], pending["page"], pending["words"][0]["text"], "coded line without values"))
            pending = None
        if (OCCODE.match(first) or EMPCODE.match(first)) and not any(
                NUM.match(w["text"]) or DOTS.match(w["text"]) for w in l["words"][1:]):
            pending = l
            continue
        if state == "OC":
            if ns.endswith(":") and not NUM.match(first):
                low = ns.lower()
                if low.startswith("directobligations"):
                    block = "direct"
                elif low.startswith("reimbursableobligations"):
                    block = "reimbursable"
                elif "allocation" in low:
                    block = "allocation"
                continue
            if not OCCODE.match(first):
                state = None
                continue
            label = label_of(l)
            low = label.lower().replace(" ", "")
            if "reimbursableobligations:" in low:
                block = "reimbursable"
            elif "directobligations:" in low:
                block = "direct"
            elif "allocationaccount:" in low:
                block = "allocation"
            label = re.sub(r"^.*:\s*", "", label)
            blk = block
            if first == "99.0":
                blk = "reimbursable" if "reimbursable" in low else ("allocation" if "allocation" in low else "direct")
            elif first in ("99.5", "99.9"):
                blk = "total"
        else:  # EMP
            if not EMPCODE.match(first):
                state = None
                continue
            label = label_of(l)
            blk = {"1": "direct", "2": "reimbursable", "3": "allocation"}.get(first[0], "other")
        vals, bad = values(l)
        if bad:
            problems.append((ctx["idc"], l["page"], first, bad))
        for y in YEARS:
            if y not in vals:
                problems.append((ctx["idc"], l["page"], first, f"no value for {y}"))
                continue
            rows.append(dict(ctx, block=blk, line=first, label=label, year=y, raw=vals[y], page=l["page"],
                             side=l["side"], top=round(l["top"]), wrapped=bool(l.get("wrapped"))))
    return rows, problems, titles, pf_first, pf_tot


# ---------------------------------------------------------------- helpers
SMALL = {"AND", "OF", "THE", "FOR", "TO", "IN", "ON"}
KEEP = {"DOD": "DoD", "ISIS": "ISIS", "CHIPS": "CHIPS", "NATO": "NATO", "II": "II", "TRICARE": "TRICARE"}


def title_case(s):
    s = re.sub(r"\[[^\]]*\]\s*", "", s or "").strip()  # bracketed = language proposed for deletion

    def word(w, i):
        core = re.sub(r"[^A-Z0-9-]", "", w)
        parts = []
        for p in core.split("-"):
            if p in KEEP:
                parts.append(KEEP[p])
            elif i > 0 and p in SMALL:
                parts.append(p.lower())
            else:
                parts.append(p[:1] + p[1:].lower())
        return w.replace(core, "-".join(parts)) if core else w
    return " ".join(word(w, i) for i, w in enumerate(s.split()))


def v(x):
    return int(x.replace(",", "")) if x not in ("", None) else 0


def group_of(code, section):
    return GROUP_OVERRIDE.get(code[:8], SECTION_GROUP.get(section or "", "Other"))


# ---------------------------------------------------------------- checks
def run_checks(rows, pf_tot):
    oc = collections.defaultdict(list)
    for r in rows:
        if r["kind"] == "OC":
            oc[(r["idc"], r["year"])].append(r)
    issues, n_pf0900, n_pfsum = [], 0, 0
    for (idc, y), rs in oc.items():
        blocks = collections.defaultdict(list)
        for r in rs:
            blocks[r["block"]].append(r)
        for b, br in blocks.items():
            if b == "total":
                continue
            pc = [r for r in br if r["line"] in ("11.1", "11.3", "11.5", "11.6", "11.7", "11.8")]
            t119 = [r for r in br if r["line"] == "11.9"]
            if t119 and sum(v(r["raw"]) for r in pc) != v(t119[0]["raw"]):
                issues.append((idc, y, b, "11.x != 11.9"))
            if not t119 and len(pc) > 1:
                issues.append((idc, y, b, "several 11.x without 11.9"))
            detail = [r for r in br if not r["line"].startswith("99.") and r["line"] != "11.9"]
            b99 = [r for r in br if r["line"] == "99.0"]
            if detail and b99 and sum(v(r["raw"]) for r in detail) != v(b99[0]["raw"]):
                issues.append((idc, y, b, "detail != 99.0"))
        t999 = [r for r in rs if r["line"] == "99.9"]
        if not t999:
            issues.append((idc, y, "no 99.9"))
            continue
        if any(r["line"] == "99.0" for r in rs):
            s = sum(v(r["raw"]) for r in rs if r["line"] in ("99.0", "99.5"))
        else:
            s = sum(v(r["raw"]) for r in rs if not r["line"].startswith("99.") and r["line"] != "11.9") \
                + sum(v(r["raw"]) for r in rs if r["line"] == "99.5")
        if s != v(t999[0]["raw"]):
            issues.append((idc, y, "99.0 sum != 99.9", s, t999[0]["raw"]))
        d = pf_tot.get(idc, {})
        if "0900" in d:
            ptot, n_pf0900 = v(d["0900"][0].get(y, "")), n_pf0900 + 1
        else:
            ptot, n_pfsum = sum(v(vals.get(y, "")) for vals, pg, istot in d.values() if not istot), n_pfsum + 1
        if ptot != v(t999[0]["raw"]):
            issues.append((idc, y, "99.9 != P&F total", t999[0]["raw"], ptot))
    return len(oc), issues, n_pf0900, n_pfsum


# ---------------------------------------------------------------- notes
def notes_for(r, acc_has_mil, acc_has_emp):
    n = []
    code, line, y, blk = r["code"], r["line"], r["year"], r["block"]
    if r["raw"] == "":
        n.append("в документе прочерк (.................) — записано 0")
    if code == "097-4930.002" and line in ("99.0", "25.4") and blk == "direct" and y == "2025":
        n.append("ошибка классификации в источнике: все прямые обязательства 2025 г. (13 718) отнесены к "
                 "классу 25.4 (строка «Direct obligations: Operation and maintenance of facilities»); у оборотного "
                 "фонда оплата труда показывается в возмездных обязательствах; классы 11–13 за 2025 г. ниже 2026 г. "
                 "при большей численности")
    if code == "097-4930.004" and r["kind"] == "EMP":
        n.append("несоответствие: в 2025–2026 гг. численность показана как возмездная (2001), в 2027 г. — как прямая "
                 "(1001), а классы 11–13 во все годы — в прямых обязательствах")
    if code == "097-4930.004" and r["kind"] == "OC" and line in CIV + ("11.9",):
        n.append("классы 11–13 — в прямых обязательствах, тогда как численность 2025–2026 гг. — возмездная (2001)")
    if line == "3001":
        n.append("численность счёта-распределения (Allocation account); отдельного блока Allocation Account в "
                 "Object Classification у счёта нет")
    if line == "11.9" and acc_has_mil:
        n.append("11.9 включает оплату военнослужащих (классы 11.6, 11.7)")
    if r["section"] == "MILITARY PERSONNEL" and line == "13.0":
        n.append("счёт содержания военнослужащих: раздела Employment Summary нет; класс 13.0 не относится к "
                 "гражданскому персоналу счёта")
    if code == "097-0360" and line == "11.8":
        n.append("оплата труда без раздела Employment Summary (численность не показана)")
    if code == "097-0130":
        n.append("Combat and Operational Medicine Program — в 2027 фин. г. выделена из прежней Defense Health Program "
                 "(тот же код счёта 097-0130)")
    if code == "097-0146":
        n.append("Private Sector Care Program — новый счёт 2027 фин. г. (в заголовке в скобках исключаемое название "
                 "[Defense Health Program TRICARE] … [Contracts])")
    if r["transm"] != "0":
        n.append("законодательное предложение (Legislative proposal, subject to PAYGO), код передачи "
                 + r["transm"])
    if r.get("wrapped"):
        n.append("наименование строки перенесено на следующую строку документа; значения — на второй строке")
    return "; ".join(n)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf")
    ap.add_argument("outdir")
    ap.add_argument("--prefix", default="appendix_fy2027")
    ap.add_argument("--file-label", default=None, help="file path to write in the 'file' column")
    a = ap.parse_args()
    file_label = a.file_label or a.pdf
    rows, problems, titles, pf_first, pf_tot = parse(a.pdf)
    n_groups, issues, n0900, nsum = run_checks(rows, pf_tot)

    acc_info = collections.OrderedDict()
    for r in rows:
        ai = acc_info.setdefault(r["idc"], {"mil": False, "emp": False, "oc": False, "civ": False})
        ai["mil"] |= r["line"] in ("11.6", "11.7")
        ai["emp"] |= r["kind"] == "EMP"
        ai["oc"] |= r["kind"] == "OC"
        ai["civ"] |= r["kind"] == "OC" and r["line"] in CIV and v(r["raw"]) != 0
    for r in rows:
        t = titles.get(r["idc"], (r["title_here"], r["section"]))
        r["title"] = title_case(t[0] or r["title_here"])
        r["title_printed"] = t[0] or r["title_here"]
        r["group"] = group_of(r["code"], r["section"])
        r["note"] = notes_for(r, acc_info[r["idc"]]["mil"], acc_info[r["idc"]]["emp"])
        r["line_title"] = (EMP_TITLES.get(r["line"], r["label"]) if r["kind"] == "EMP" else
                           (r["label"] if r["line"] == "99.0" else OC_TITLES.get(r["line"], r["label"])))
        if r["kind"] == "OC" and r["line"] == "99.0":
            r["line_title"] = "Reimbursable obligations" if r["block"] == "reimbursable" else \
                ("Allocation account obligations" if r["block"] == "allocation" else "Direct obligations")

    os.makedirs(a.outdir, exist_ok=True)
    base_cols = ["account_code", "account_title", "group", "block", "year", "line", "line_title", "value", "unit",
                 "file", "page", "printed_page", "id_code", "schedule", "column_header", "appendix_section",
                 "value_as_printed", "note"]

    def out_row(r):
        return {"account_code": r["code"], "account_title": r["title"], "group": r["group"], "block": r["block"],
                "year": r["year"], "line": r["line"], "line_title": r["line_title"], "value": v(r["raw"]),
                "unit": "млн долл." if r["kind"] == "OC" else "чел. (FTE)", "file": file_label, "page": r["page"],
                "printed_page": r["page"] + PAGE_OFFSET, "id_code": r["idc"],
                "schedule": "Object Classification" if r["kind"] == "OC" else "Employment Summary",
                "column_header": COLHDR[r["year"]], "appendix_section": r["section"],
                "value_as_printed": r["raw"] if r["raw"] != "" else ".................", "note": r["note"]}

    def keep_main(r):
        if r["kind"] == "EMP":
            return r["line"] in ("1001", "2001", "3001")
        return r["line"] in MAIN_OC or r["line"] in ("99.0", "99.9")

    p_main = os.path.join(a.outdir, f"{a.prefix}_civilian_by_account.csv")
    p_all = os.path.join(a.outdir, f"{a.prefix}_oc_emp_all_lines.csv")
    for path, flt in ((p_main, keep_main), (p_all, lambda r: True)):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=base_cols + (["seq_in_schedule"] if path == p_all else []))
            w.writeheader()
            seq = collections.Counter()
            for r in rows:
                if flt(r):
                    o = out_row(r)
                    if path == p_all:
                        seq[(r["idc"], r["kind"], r["year"])] += 1
                        o["seq_in_schedule"] = seq[(r["idc"], r["kind"], r["year"])]
                    w.writerow(o)

    # account list (every Program and Financing schedule)
    p_acc = os.path.join(a.outdir, f"{a.prefix}_accounts.csv")
    with open(p_acc, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id_code", "account_code", "transmittal_code", "account_title", "account_title_printed",
                    "appendix_section", "group", "pf_page", "pf_printed_page", "has_object_classification",
                    "has_employment_summary", "has_civilian_classes_nonzero"])
        for idc, (title, section) in titles.items():
            ag, ac, tr, ft, fn = idc.split("-")
            code = account_code(ag, ac)
            ai = acc_info.get(idc, {"oc": False, "emp": False, "civ": False})
            w.writerow([idc, code, tr, title_case(title), title, section, group_of(code, section), pf_first[idc],
                        pf_first[idc] + PAGE_OFFSET, int(ai["oc"]), int(ai["emp"]), int(ai["civ"])])

    # control sums by group
    groups = ["Military Personnel", "Operation and Maintenance", "Procurement", "RDT&E", "Military Construction",
              "Family Housing", "Revolving and Management Funds", "Other"]
    agg = collections.defaultdict(int)
    accs = collections.defaultdict(set)
    for r in rows:
        g, y = r["group"], r["year"]
        if r["kind"] == "EMP" and r["line"] in ("1001", "2001", "3001"):
            agg[(g, y, r["line"])] += v(r["raw"])
            accs[(g, "emp")].add(r["idc"])
        if r["kind"] == "OC" and r["line"] in CIV:
            agg[(g, y, "civ_" + r["block"])] += v(r["raw"])
            if r["section"] == "MILITARY PERSONNEL":
                agg[(g, y, "civ_milpers")] += v(r["raw"])
        if r["kind"] == "OC":
            accs[(g, "oc")].add(r["idc"])
    p_sum = os.path.join(a.outdir, f"{a.prefix}_summary_by_group.csv")
    with open(p_sum, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "year", "column_header", "n_schedules_oc", "n_schedules_emp", "fte_1001_direct",
                    "fte_2001_reimbursable", "fte_3001_allocation", "fte_total",
                    "oc_11_13_direct_mln", "oc_11_13_reimbursable_detail_mln", "oc_11_13_allocation_mln",
                    "oc_11_13_total_mln", "of_which_milpers_accounts_13_0_mln"])
        for y in YEARS:
            tot = collections.Counter()
            for g in groups + ["TOTAL"]:
                if g == "TOTAL":
                    vals = tot
                    n_oc = len(set().union(*[accs[(x, "oc")] for x in groups]))
                    n_emp = len(set().union(*[accs[(x, "emp")] for x in groups]))
                else:
                    vals = collections.Counter({k: agg[(g, y, k)] for k in ("1001", "2001", "3001", "civ_direct",
                                                                         "civ_reimbursable", "civ_allocation",
                                                                         "civ_milpers")})
                    tot.update(vals)
                    n_oc, n_emp = len(accs[(g, "oc")]), len(accs[(g, "emp")])
                f_tot = vals["1001"] + vals["2001"] + vals["3001"]
                c_tot = vals["civ_direct"] + vals["civ_reimbursable"] + vals["civ_allocation"]
                w.writerow([g, y, COLHDR[y], n_oc, n_emp, vals["1001"], vals["2001"], vals["3001"], f_tot,
                            vals["civ_direct"], vals["civ_reimbursable"], vals["civ_allocation"], c_tot,
                            vals["civ_milpers"]])

    print(f"schedule lines parsed: {len(rows)}; parse problems: {len(problems)}")
    for p in problems:
        print("  PROBLEM", p)
    print(f"Program and Financing schedules: {len(titles)}; with Object Classification: "
          f"{sum(1 for x in acc_info.values() if x['oc'])}; with Employment Summary: "
          f"{sum(1 for x in acc_info.values() if x['emp'])}")
    print(f"arithmetic checks on {n_groups} (schedule, year) groups: {len(issues)} failures "
          f"(99.9 vs P&F 0900: {n0900}; vs sum of activity lines: {nsum})")
    for i in issues:
        print("  CHECK", i)
    for p in (p_main, p_all, p_acc, p_sum):
        print("wrote", p)


if __name__ == "__main__":
    main()
