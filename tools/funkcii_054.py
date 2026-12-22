"""Subfunction 054 "Defense-related activities" of the FY 2027 Budget: accounts, agencies, FBI split.

Usage (from the repository root; the inputs are untrusted downloads, run with -I):
    python3 -I tools/funkcii_054.py \
        --budauth DIR/budauth_fy2027.xlsx --outlays DIR/outlays_fy2027.xlsx \
        --t32 sources/milpers/OMB_Historical_Tables_FY2027_Table3-2.xlsx \
        --t51 sources/milpers/OMB_Historical_Tables_FY2027_Table5-1.xlsx \
        --appendix DIR/BUDGET-2027-APP-2-13.pdf [more Appendix chapter PDFs ...] \
        --usas-054 DIR/se_accounts_054_fy2025.json --usas-other DIR/se_accounts_751_fy2025.json [...] \
        --outdir data/funkcii

Inputs:
  budauth/outlays - Public Budget Database, FY 2027 Budget (OMB), one sheet "Sheet1",
                    amounts in thousands of dollars (= budget millions x 1000, User's Guide p. 4).
  t32 / t51       - Historical Tables, FY 2027: Table 3.2 (outlays by subfunction),
                    Table 5.1 (budget authority by subfunction), millions of dollars.
  appendix        - chapters of the Appendix (govinfo BUDGET-2027-APP-2-NN.pdf); used for the
                    account identification codes (last three digits = subfunction or 999) and
                    for the FBI account totals.
  usas-*          - responses of POST https://api.usaspending.gov/api/v2/spending/ (Spending
                    Explorer, type federal_account, FY 2025 period 12; amount = obligations).

Outputs (CSV, UTF-8; obligatory columns of data/README.md first):
  podfunkciya_054_fy2027_po_schetam.csv   every Public Budget Database row coded 054, FY 2025-2027
  podfunkciya_054_fy2027_po_byuro.csv     sums by OMB agency and bureau
  podfunkciya_054_fy2027_po_vedomstvam.csv sums by OMB agency with shares of the 054 total
  podfunkciya_054_kody_prilozheniya.csv   Appendix identification codes of the 054 accounts
  fbi_podfunkcii_fy2025-2027.csv          FBI accounts 015-0200 and 015-0203 by subfunction
  sverka_054_bd_vs_hist_tables.csv        database sums vs Historical Tables 3.2 and 5.1
  usaspending_054_fy2025.csv              USAspending view: accounts coded 054 and split accounts

Amounts in the database are integers in thousands; million-dollar values are exact quotients
(value / 1000, Decimal). Shares are computed from exact values; the rounded column uses
ROUND_HALF_UP to one decimal.
"""
import argparse
import csv
import json
import os
import re
import subprocess
from collections import OrderedDict, defaultdict
from decimal import Decimal, ROUND_HALF_UP

import openpyxl
from openpyxl.utils import get_column_letter

YEARS = ("2025", "2026", "2027")
YEAR_NOTE = {"2024": "факт", "2025": "факт", "2026": "оценка", "2027": "оценка (запрос)"}
URL_BA = "https://www.whitehouse.gov/wp-content/uploads/2026/04/budauth_fy2027.xlsx"
URL_OUT = "https://www.whitehouse.gov/wp-content/uploads/2026/04/outlays_fy2027.xlsx"
URL_T32 = "https://www.whitehouse.gov/wp-content/uploads/2026/04/hist03z2_fy2027.xlsx"
URL_T51 = "https://www.whitehouse.gov/wp-content/uploads/2026/04/hist05z1_fy2027.xlsx"
APP_URL = "https://www.govinfo.gov/content/pkg/BUDGET-2027-APP/pdf/{}"
MEAS = {"BA": "Бюджетные полномочия (Budget authority)", "OUT": "Кассовые расходы (Outlays)"}
BASE = ["показатель", "год", "значение", "единица", "файл", "страница", "строка_или_код", "примечание"]
MLN = "млн долл."
K = Decimal(1000)


def d2s(x):
    s = format(x.normalize(), "f") if isinstance(x, Decimal) else str(x)
    return "0" if s in ("-0", "") else s


def r1(x):
    return str(x.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def load_db(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    hdr = list(next(it))
    ix = {h: i for i, h in enumerate(hdr)}
    rows = [(n, r) for n, r in enumerate(it, 2)]
    return ws.title, hdr, ix, rows


def key(r, ix):
    return f"{r[ix['Agency Code']]}-{r[ix['Bureau Code']]}-{r[ix['Account Code']]}"


def pdf_pages(path):
    out = subprocess.run(["pdfinfo", path], capture_output=True, text=True, check=True).stdout
    n = int(re.search(r"Pages:\s+(\d+)", out).group(1))
    return [subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), path, "-"],
                           capture_output=True, text=True).stdout for p in range(1, n + 1)]


def printed_offset(pages):
    """Even pages start with the printed page number in the running head (e.g. '704')."""
    for i, t in enumerate(pages[1:6], 2):
        if i % 2:
            continue
        for line in t.split("\n")[:4]:
            m = re.match(r"^\s*(\d{2,4})\s{2,}", line)
            if m:
                return int(m.group(1)) - i
    return None


def hist_row(path, prefix):
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    hdr = {c.column_letter: str(c.value) for c in ws[3] if c.value is not None}
    for r in ws.iter_rows(min_row=4):
        if r[0].value and str(r[0].value).startswith(prefix):
            vals = {hdr[c.column_letter][:4]: (c.coordinate, c.value) for c in r
                    if c.column_letter in hdr and hdr[c.column_letter][:4].isdigit()}
            return ws.title, r[0].coordinate, str(r[0].value), vals
    raise SystemExit(f"row {prefix} not found in {path}")


def write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    print(f"{path}: {len(rows)} rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budauth", required=True)
    ap.add_argument("--outlays", required=True)
    ap.add_argument("--t32", required=True)
    ap.add_argument("--t51", required=True)
    ap.add_argument("--appendix", nargs="+", required=True)
    ap.add_argument("--usas-054", required=True)
    ap.add_argument("--usas-other", nargs="*", default=[])
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)

    db = {"BA": (os.path.basename(a.budauth), URL_BA) + load_db(a.budauth),
          "OUT": (os.path.basename(a.outlays), URL_OUT) + load_db(a.outlays)}

    # ---- Appendix identification codes -------------------------------------------------
    app_pages = {}
    for p in a.appendix:
        pages = pdf_pages(p)
        app_pages[os.path.basename(p)] = (pages, printed_offset(pages))
        print("appendix", os.path.basename(p), "pages", len(pages), "printed = file +", app_pages[os.path.basename(p)][1])

    def find_codes(cgac, acct):
        rx = re.compile(r"Identification code (%s)[–-](%s)[–-](\d)[–-](\d)[–-](\d{3})" % (cgac, acct))
        hits = OrderedDict()
        for fn, (pages, off) in app_pages.items():
            for i, t in enumerate(pages, 1):
                for m in rx.finditer(t):
                    code = "-".join(m.groups())
                    hits.setdefault(code, (fn, i, i + off if off is not None else ""))
        return hits

    # ---- 1. all 054 rows -----------------------------------------------------------------
    acct_rows = []
    acct_info = OrderedDict()
    for meas, (fn, url, sheet, hdr, ix, rows) in db.items():
        allkeys = defaultdict(set)
        for n, r in rows:
            allkeys[key(r, ix)].add(r[ix["Subfunction Code"]])
        for n, r in rows:
            if r[ix["Subfunction Code"]] != "054":
                continue
            k = key(r, ix)
            acc = str(r[ix["Account Code"]])
            receipt = len(acc) == 6
            info = acct_info.setdefault(k, {
                "agency_code": r[ix["Agency Code"]], "agency": r[ix["Agency Name"]],
                "bureau_code": r[ix["Bureau Code"]], "bureau": r[ix["Bureau Name"]],
                "account": acc, "account_name": r[ix["Account Name"]],
                "cgac": r[ix["CGAC Agency Code"]] or "", "receipt": receipt, "subf": set()})
            info["subf"] |= allkeys[k]
            for y in YEARS:
                v = r[ix[y]]
                note = [YEAR_NOTE[y]]
                if receipt:
                    note.append("поступление, засчитываемое в уменьшение расходов (offsetting receipt), со знаком минус")
                if len(allkeys[k]) > 1:
                    note.append("счёт разделён между подфункциями: " + ", ".join(sorted(allkeys[k])))
                acct_rows.append({
                    "показатель": MEAS[meas], "год": y, "значение": d2s(Decimal(v) / K), "единица": MLN,
                    "файл": f"{fn} ({url})", "страница": f"лист {sheet}",
                    "строка_или_код": f"строка {n}, столбец {get_column_letter(ix[y] + 1)}",
                    "примечание": "; ".join(note),
                    "код_ведомства_OMB": info["agency_code"], "ведомство": info["agency"],
                    "код_бюро": info["bureau_code"], "бюро": info["bureau"],
                    "счёт": acc, "название_счёта": info["account_name"],
                    "категория_BEA": r[ix["BEA Category"]],
                    "грант": r[ix["Grant/non-grant split"]] if "Grant/non-grant split" in ix else "",
                    "бюджет": r[ix["On- or Off- Budget"]], "значение_тыс_долл": v})
    cols1 = BASE + ["код_ведомства_OMB", "ведомство", "код_бюро", "бюро", "счёт", "название_счёта",
                    "категория_BEA", "грант", "бюджет", "значение_тыс_долл"]
    write(os.path.join(a.outdir, "podfunkciya_054_fy2027_po_schetam.csv"), cols1, acct_rows)

    # ---- 2-3. sums by bureau and agency ------------------------------------------------------
    tot = defaultdict(Decimal)
    by_ag = defaultdict(lambda: defaultdict(Decimal))
    by_bu = defaultdict(lambda: defaultdict(Decimal))
    rows_ag = defaultdict(list)
    rows_bu = defaultdict(list)
    for x in acct_rows:
        m = "BA" if x["показатель"] == MEAS["BA"] else "OUT"
        v = Decimal(x["значение"])
        ag = (x["код_ведомства_OMB"], x["ведомство"])
        bu = ag + (x["код_бюро"], x["бюро"])
        tot[(m, x["год"])] += v
        by_ag[ag][(m, x["год"])] += v
        by_bu[bu][(m, x["год"])] += v
        rn = x["строка_или_код"].split(",")[0].replace("строка ", "")
        if rn not in rows_ag[(ag, m, x["год"])]:
            rows_ag[(ag, m, x["год"])].append(rn)
        if rn not in rows_bu[(bu, m, x["год"])]:
            rows_bu[(bu, m, x["год"])].append(rn)
    ag_rows, bu_rows = [], []
    for m in ("BA", "OUT"):
        fn, url = db[m][0], db[m][1]
        for y in YEARS:
            for ag in sorted(by_ag):
                v = by_ag[ag][(m, y)]
                if v == 0 and all(by_ag[ag][(mm, yy)] == 0 for mm in ("BA", "OUT") for yy in YEARS):
                    continue
                sh = v / tot[(m, y)] * 100
                ag_rows.append({"показатель": MEAS[m], "год": y, "значение": d2s(v), "единица": MLN,
                                "файл": f"{fn} ({url})", "страница": "лист Sheet1",
                                "строка_или_код": "сумма строк " + ", ".join(rows_ag[(ag, m, y)]),
                                "примечание": YEAR_NOTE[y] + "; нетто (с учётом поступлений, засчитываемых в уменьшение расходов)",
                                "код_ведомства_OMB": ag[0], "ведомство": ag[1],
                                "доля_в_054_проц": r1(sh), "доля_точно": d2s(sh.quantize(Decimal("0.0001")))})
            ag_rows.append({"показатель": MEAS[m], "год": y, "значение": d2s(tot[(m, y)]), "единица": MLN,
                            "файл": f"{fn} ({url})", "страница": "лист Sheet1",
                            "строка_или_код": "все строки с Subfunction Code = 054",
                            "примечание": YEAR_NOTE[y] + "; итого по подфункции 054",
                            "код_ведомства_OMB": "", "ведомство": "ИТОГО 054 Defense-related activities",
                            "доля_в_054_проц": "100.0", "доля_точно": "100"})
            for bu in sorted(by_bu):
                v = by_bu[bu][(m, y)]
                if all(by_bu[bu][(mm, yy)] == 0 for mm in ("BA", "OUT") for yy in YEARS):
                    continue
                sh = v / tot[(m, y)] * 100
                bu_rows.append({"показатель": MEAS[m], "год": y, "значение": d2s(v), "единица": MLN,
                                "файл": f"{fn} ({url})", "страница": "лист Sheet1",
                                "строка_или_код": "сумма строк " + ", ".join(rows_bu[(bu, m, y)]),
                                "примечание": YEAR_NOTE[y],
                                "код_ведомства_OMB": bu[0], "ведомство": bu[1], "код_бюро": bu[2], "бюро": bu[3],
                                "доля_в_054_проц": r1(sh), "доля_точно": d2s(sh.quantize(Decimal("0.0001")))})
    write(os.path.join(a.outdir, "podfunkciya_054_fy2027_po_vedomstvam.csv"),
          BASE + ["код_ведомства_OMB", "ведомство", "доля_в_054_проц", "доля_точно"], ag_rows)
    write(os.path.join(a.outdir, "podfunkciya_054_fy2027_po_byuro.csv"),
          BASE + ["код_ведомства_OMB", "ведомство", "код_бюро", "бюро", "доля_в_054_проц", "доля_точно"], bu_rows)

    # ---- 4. Appendix identification codes ---------------------------------------------------
    id_rows = []
    for k, info in acct_info.items():
        if info["receipt"] or not info["cgac"]:
            codes = {}
        else:
            codes = find_codes(re.escape(info["cgac"]), info["account"])
        base = {"код_ведомства_OMB": info["agency_code"], "ведомство": info["agency"],
                "бюро": info["bureau"], "счёт_OMB": k, "название_счёта": info["account_name"],
                "подфункции_в_базе": " ".join(sorted(info["subf"]))}
        if not codes:
            why = ("поступление (receipt account) — отдельного кода в «Приложении» нет" if info["receipt"]
                   else "счёт в «Приложении» к бюджету на 2027 фин. г. не найден (закрытый или исторический)"
                   if not info["cgac"] else "не найден в загруженных главах «Приложения»")
            id_rows.append(dict(base, **{"показатель": "Идентификационный код счёта (Identification code)",
                                         "год": "2027", "значение": "", "единица": "",
                                         "файл": "", "страница": "", "строка_или_код": "",
                                         "примечание": why}))
            continue
        nz054 = any(Decimal(x["значение"]) != 0 for x in acct_rows
                    if x["счёт"] == info["account"] and x["код_бюро"] == info["bureau_code"]
                    and x["код_ведомства_OMB"] == info["agency_code"])
        for code, (fn, pg, prn) in codes.items():
            last = code.split("-")[-1]
            note = ("999 — счёт отнесён к подфункциям разных функций (A-11, разд. 79.4(d))" if last == "999"
                    else f"одна подфункция {last}" if last == "054" or len(info["subf"]) == 1
                    else f"в коде указана подфункция {last}")
            if not nz054 and len(info["subf"]) > 1:
                note += "; строки 054 в базе за 2025–2027 фин. гг. нулевые"
            if code.split("-")[2] != "0":
                note += "; код передачи (transmittal code) " + code.split("-")[2] + " — законодательное предложение"
            id_rows.append(dict(base, **{"показатель": "Идентификационный код счёта (Identification code)",
                                         "год": "2027", "значение": code, "единица": "",
                                         "файл": f"{fn} ({APP_URL.format(re.match(r'(BUDGET-2027-APP-[0-9-]+)', fn).group(1).rstrip('-') + '.pdf')})",
                                         "страница": f"с. {pg} файла (печатная {prn})",
                                         "строка_или_код": "заголовок Program and Financing / Object Classification",
                                         "примечание": note}))
    write(os.path.join(a.outdir, "podfunkciya_054_kody_prilozheniya.csv"),
          BASE + ["код_ведомства_OMB", "ведомство", "бюро", "счёт_OMB", "название_счёта", "подфункции_в_базе"], id_rows)

    # ---- 5. FBI ---------------------------------------------------------------------------
    fbi_rows = []
    for m in ("BA", "OUT"):
        fn, url, sheet, hdr, ix, rows = db[m]
        acc_tot = defaultdict(Decimal)
        parts = []
        for n, r in rows:
            k = key(r, ix)
            if k in ("011-10-0200", "011-10-0203"):
                for y in YEARS:
                    v = Decimal(r[ix[y]]) / K
                    acc_tot[(k, y)] += v
                    parts.append((k, r[ix["Account Name"]], r[ix["Subfunction Code"]], r[ix["BEA Category"]], n, y, v,
                                  get_column_letter(ix[y] + 1)))
        fbi_tot = defaultdict(Decimal)
        for (k, y), v in acc_tot.items():
            fbi_tot[y] += v
        for k, name, sf, bea, n, y, v, col in parts:
            fbi_rows.append({"показатель": MEAS[m], "год": y, "значение": d2s(v), "единица": MLN,
                             "файл": f"{fn} ({url})", "страница": f"лист {sheet}",
                             "строка_или_код": f"строка {n}, столбец {col}", "примечание": YEAR_NOTE[y],
                             "счёт_OMB": k, "название_счёта": name, "подфункция": sf, "категория_BEA": bea,
                             "доля_в_счёте_проц": r1(v / acc_tot[(k, y)] * 100) if acc_tot[(k, y)] else "",
                             "доля_в_ФБР_проц": r1(v / fbi_tot[y] * 100) if fbi_tot[y] else ""})
        for (k, y), v in sorted(acc_tot.items()):
            fbi_rows.append({"показатель": MEAS[m], "год": y, "значение": d2s(v), "единица": MLN,
                             "файл": f"{fn} ({url})", "страница": f"лист {sheet}",
                             "строка_или_код": "сумма строк счёта", "примечание": YEAR_NOTE[y] + "; итого по счёту",
                             "счёт_OMB": k, "подфункция": "все", "доля_в_счёте_проц": "100.0",
                             "доля_в_ФБР_проц": r1(v / fbi_tot[y] * 100)})
        if m == "BA":
            # share of subfunction 054 in the discretionary budget authority of 015-0200
            for y in YEARS:
                d054 = sum(v for k, name, sf, bea, n, yy, v, col in parts
                           if k == "011-10-0200" and yy == y and sf == "054" and bea == "Discretionary")
                dall = sum(v for k, name, sf, bea, n, yy, v, col in parts
                           if k == "011-10-0200" and yy == y and bea == "Discretionary")
                rr = [str(n) for k, name, sf, bea, n, yy, v, col in parts
                      if k == "011-10-0200" and yy == y and bea == "Discretionary"]
                fbi_rows.append({"показатель": "Доля подфункции 054 в дискреционных бюджетных полномочиях счёта 015-0200",
                                 "год": y, "значение": d2s((d054 / dall * 100).quantize(Decimal("0.0001"))),
                                 "единица": "%", "файл": f"{fn} ({url})", "страница": f"лист {sheet}",
                                 "строка_или_код": "строки " + ", ".join(sorted(set(rr))),
                                 "примечание": YEAR_NOTE[y] + f"; {d2s(d054)} / {d2s(dall)}",
                                 "счёт_OMB": "011-10-0200", "подфункция": "054", "категория_BEA": "Discretionary",
                                 "доля_в_счёте_проц": r1(d054 / dall * 100)})
    # Appendix totals (verified against the page text)
    app = app_pages.get("BUDGET-2027-APP-2-13.pdf")
    checks = [  # (page, account, line, label regex, values, measure)
        (22, "011-10-0200", "4070", r"Budget authority, net \(discretionary\)", ("10,662", "10,609", "12,500"), "BA"),
        (22, "011-10-0200", "4160", r"Budget authority, net \(mandatory\)", ("418", "16", "13"), "BA"),
        (22, "011-10-0200", "4180", r"Budget authority, net \(total\)", ("11,080", "10,625", "12,513"), "BA"),
        (22, "011-10-0200", "4080", r"Outlays, net \(discretionary\)", ("10,739", "10,484", "12,049"), "OUT"),
        (22, "011-10-0200", "4170", r"Outlays, net \(mandatory\)", ("23", "242", "25"), "OUT"),
        (22, "011-10-0200", "4190", r"Outlays, net \(total\)", ("10,762", "10,726", "12,074"), "OUT"),
        (23, "011-10-0203", "4180", r"Budget authority, net \(total\)", ("30", "15", "30"), "BA"),
        (23, "011-10-0203", "4190", r"Outlays, net \(total\)", ("411", "406", "379"), "OUT"),
    ]
    if app:
        pages, off = app
        for pg, k, line, lab, vals, m in checks:
            rx = re.compile(line + r"\s+" + lab + r"\s*\.*\s+" + r"\s+".join(re.escape(v) for v in vals) + r"(\s|$)")
            if not rx.search(pages[pg - 1]):
                raise SystemExit(f"Appendix check failed: p.{pg} line {line} {vals}")
            for y, v in zip(YEARS, vals):
                fbi_rows.append({"показатель": MEAS[m], "год": y, "значение": v.replace(",", ""), "единица": MLN,
                                 "файл": "BUDGET-2027-APP-2-13.pdf (" + APP_URL.format("BUDGET-2027-APP-2-13.pdf") + ")",
                                 "страница": f"с. {pg} файла (печатная {pg + off})",
                                 "строка_или_код": f"Program and Financing, строка {line}",
                                 "примечание": YEAR_NOTE[y] + "; «Приложение к бюджету» — для сверки с базой данных",
                                 "счёт_OMB": k, "подфункция": "999" if k.endswith("0200") else "751"})
    write(os.path.join(a.outdir, "fbi_podfunkcii_fy2025-2027.csv"),
          BASE + ["счёт_OMB", "название_счёта", "подфункция", "категория_BEA", "доля_в_счёте_проц", "доля_в_ФБР_проц"],
          fbi_rows)

    # ---- 6. reconciliation with Historical Tables --------------------------------------------
    sv = []
    for m, path, url, tname in (("OUT", a.t32, URL_T32, "Table 3.2"), ("BA", a.t51, URL_T51, "Table 5.1")):
        sheet, coord, title, vals = hist_row(path, "054")
        for y in ("2024",) + YEARS:
            dbv = sum((Decimal(r[db[m][4][y]]) / K for n, r in db[m][5] if r[db[m][4]["Subfunction Code"]] == "054"),
                      Decimal(0))
            c, hv = vals[y]
            sv.append({"показатель": MEAS[m], "год": y, "значение": d2s(Decimal(str(hv)).normalize()), "единица": MLN,
                       "файл": f"{os.path.basename(path)} ({url})", "страница": f"лист {sheet}",
                       "строка_или_код": f"ячейка {c} (строка «{title}»)",
                       "примечание": YEAR_NOTE[y] + f"; Historical Tables, {tname}",
                       "сумма_по_базе": d2s(dbv), "расхождение": d2s(dbv - Decimal(str(hv)))})
    write(os.path.join(a.outdir, "sverka_054_bd_vs_hist_tables.csv"),
          BASE + ["сумма_по_базе", "расхождение"], sv)

    # ---- 7. USAspending ----------------------------------------------------------------------
    us = []
    d = json.load(open(a.usas_054, encoding="utf-8"))
    for r in d["results"]:
        us.append({"показатель": "Обязательства (obligations), USAspending Spending Explorer", "год": "2025",
                   "значение": d2s(Decimal(str(r["amount"])) / Decimal(10 ** 6)), "единица": MLN,
                   "файл": os.path.basename(a.usas_054) + " (POST https://api.usaspending.gov/api/v2/spending/, "
                   "type=federal_account, fy=2025, period=12, budget_function=050, budget_subfunction=054; 22.12.2026)",
                   "страница": "", "строка_или_код": f"счёт {r['code']}",
                   "примечание": "факт; подфункция по классификации USAspending (одна на счёт казначейства)",
                   "счёт": r["code"], "название_счёта": r["name"], "подфункция_USAspending": "054"})
    wanted = {"0200", "0203", "0610", "0613", "0566", "0412", "0805", "0413", "0414", "0700", "0300", "0100",
              "0800", "0860", "0411", "1752"}
    keys = ("Federal Bureau of Investigation", "Cybersecurity and Infrastructure", "Coast Guard",
            "Federal Emergency", "Bureau of Industry", "Research and Related Activities, National Science",
            "Science and Technology", "Countering Weapons", "Maritime Guaranteed")
    for p in a.usas_other:
        sf = re.search(r"se_accounts_(\d{3})_", os.path.basename(p)).group(1)
        d = json.load(open(p, encoding="utf-8"))
        for r in d["results"]:
            if r["code"] in wanted and any(k in r["name"] for k in keys):
                us.append({"показатель": "Обязательства (obligations), USAspending Spending Explorer", "год": "2025",
                           "значение": d2s(Decimal(str(r["amount"])) / Decimal(10 ** 6)), "единица": MLN,
                           "файл": os.path.basename(p) + f" (POST https://api.usaspending.gov/api/v2/spending/, "
                           f"type=federal_account, fy=2025, period=12, budget_subfunction={sf}; 22.12.2026)",
                           "страница": "", "строка_или_код": f"счёт {r['code']}",
                           "примечание": "факт; счёт, который OMB делит между 054 и другой подфункцией; USAspending относит его целиком к " + sf,
                           "счёт": r["code"], "название_счёта": r["name"], "подфункция_USAspending": sf})
    write(os.path.join(a.outdir, "usaspending_054_fy2025.csv"),
          BASE + ["счёт", "название_счёта", "подфункция_USAspending"], us)


if __name__ == "__main__":
    main()
