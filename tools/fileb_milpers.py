"""USAspending.gov File B, FY 2025 (period 12): accounts "Military Personnel" and Medicare-Eligible Retiree Health
Fund Contribution accounts of the Department of Defense, by account x program activity x object class x D/R.

Usage (the raw file was downloaded from the internet - run only with -I, the path is an argument):
    python3 -I tools/fileb_milpers.py \
        sources/usaspending/raw/fy2025_dod_097/FY2025P01-P12_All_TAS_AccountBreakdownByPA-OC_2026-12-03_H17M55S58_1.csv \
        --appendix data/milpers/appendix_fy2027_milpers_lines.csv --outdir data/milpers

Inputs
  1) raw File B of the DoD bulk download for FY 2025 (26 968 data rows; SHA-256 is checked against
     data/usaspending/fileb_raw_manifest.csv);
  2) data/milpers/appendix_fy2027_milpers_lines.csv (tools/appendix_milpers_parse.py) - "2025 actual" column of the
     Appendix to the FY 2027 Budget, for the reconciliation.

Accounts: 11 Military Personnel / Reserve Personnel / National Guard Personnel accounts, 11 Medicare-Eligible Retiree
Health Fund Contribution accounts and 097-0041 Concurrent Receipt Accrual Payments to the Military Retirement Fund
(the 23 accounts of the section MILITARY PERSONNEL of the Appendix). The list is checked against the account names
of the raw file (every account whose name contains PERSONNEL or MEDICARE-ELIGIBLE RETIREE HEALTH FUND CONTRIBUTION).

TAS status (FY 2025): current (unexpired) if availability_type_code = X or ending_period_of_availability >= 2025,
otherwise expired. Sums are decimal.Decimal; dollars as in the source (2 decimals); millions = exact quotient
(8 decimals), no rounding. All DEFC codes are summed. Obligations = obligations_incurred; outlays =
gross_outlay_amount_FYB_to_period_end.

Writes to OUTDIR:
  fileb_fy2025_milpers_rows.csv     - every raw row of the 23 accounts (selected columns, source line number)
  fileb_fy2025_milpers_pa_oc.csv    - account x TAS status x program activity x object class x D/R
  fileb_fy2025_milpers_summary.csv  - summaries (long format, column `table`): A account totals; B service x class;
                                      C service x program activity; D classes 11.1/11.6/11.7/12.2 of all accounts
                                      (Navy misclassification); E service totals; F civilian classes in MilPers accounts
  sverka_fileb_vs_appendix_fy2025.csv - reconciliation File B (current TAS) vs Appendix 2025 actual
"""
import argparse
import collections
import csv
import hashlib
import importlib.util
import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("appendix_milpers_parse", ROOT / "tools" / "appendix_milpers_parse.py")
AMP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AMP)
ACCOUNTS = AMP.ACCOUNTS
ORDER = list(ACCOUNTS)
MLN = Decimal(1000000)
CIVIL = ("11.1", "11.3", "11.5", "11.8", "12.1")
SERVICES = ["Army", "Navy", "Marine Corps", "Air Force", "Space Force", "Defense-wide"]
COMPONENTS = ["Active", "Reserve", "National Guard", "Defense-wide"]


def rel(p):
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def q(v):
    return (v / MLN).quantize(Decimal("0.00000001"))


def status_of(r):
    if r["availability_type_code"] == "X":
        return "current"
    e = r["ending_period_of_availability"]
    return "current" if e and int(e) >= 2025 else "expired"


def lines_txt(ls):
    """Compact list of source line numbers: 12-15;20."""
    ls = sorted(ls)
    out, a, b = [], None, None
    for x in ls:
        if a is None:
            a = b = x
        elif x == b + 1:
            b = x
        else:
            out.append(f"{a}" if a == b else f"{a}-{b}")
            a = b = x
    if a is not None:
        out.append(f"{a}" if a == b else f"{a}-{b}")
    return ";".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("raw")
    ap.add_argument("--appendix", default=str(ROOT / "data/milpers/appendix_fy2027_milpers_lines.csv"))
    ap.add_argument("--manifest", default=str(ROOT / "data/usaspending/fileb_raw_manifest.csv"))
    ap.add_argument("--outdir", default=str(ROOT / "data/milpers"))
    a = ap.parse_args()
    raw_rel = rel(a.raw)

    # ---- SHA-256 against the manifest
    h = hashlib.sha256()
    with open(a.raw, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    with open(a.manifest, encoding="utf-8") as f:
        man = {r["file"]: r for r in csv.DictReader(f)}
    m = man.get(raw_rel)
    assert m and m["sha256"] == h.hexdigest(), "SHA-256 выгрузки не совпадает с манифестом"

    # ---- read
    rows, names_all, n_data = [], collections.defaultdict(set), 0
    with open(a.raw, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        for i, r in enumerate(rd):
            n_data += 1
            line = i + 2  # header = line 1 (no embedded line breaks: checked below)
            fa = r["federal_account_symbol"]
            nm = r["federal_account_name"].upper()
            if "PERSONNEL" in nm or "MEDICARE-ELIGIBLE RETIREE HEALTH FUND CONTRIBUTION" in nm or fa == "097-0041":
                names_all[fa].add(r["federal_account_name"])
            if fa in ACCOUNTS:
                r["_line"] = line
                r["_status"] = status_of(r)
                r["_obl"] = Decimal(r["obligations_incurred"] or "0")
                r["_out"] = Decimal(r["gross_outlay_amount_FYB_to_period_end"] or "0")
                r["_deob"] = Decimal(r["deobligations_or_recoveries_or_refunds_from_prior_year"] or "0")
                rows.append(r)
    with open(a.raw, "rb") as f:
        n_lines = sum(1 for _ in f)
    assert n_lines == n_data + 1 == int(m["data_rows"]) + 1, (n_lines, n_data, m["data_rows"])
    extra = sorted(set(names_all) - set(ACCOUNTS))
    missing = sorted(set(ACCOUNTS) - set(names_all))
    assert not missing, missing

    # ---- appendix 2025
    APX = collections.defaultdict(list)
    with open(a.appendix, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["year"] == "2025":
                APX[r["account_code"]].append(r)

    def apx_pa_name(acc, code):
        for r in APX[acc]:
            if r["schedule"] == "Program and Financing" and r["line"] == code:
                return r["line_title"]
        return ""

    os.makedirs(a.outdir, exist_ok=True)
    acct_name = {}
    for r in rows:
        acct_name.setdefault(r["federal_account_symbol"], r["federal_account_name"])

    def svc(acc):
        s = ACCOUNTS[acc]
        return {"service": s[0], "service_ru": s[1], "component": s[2], "component_ru": s[3], "account_kind": s[4]}

    # ---- 1. rows file
    rcols = ["source_line", "account_code", "federal_account_name", "service", "service_ru", "component", "component_ru",
             "account_kind", "submission_period", "treasury_account_symbol", "beginning_period_of_availability",
             "ending_period_of_availability", "availability_type_code", "tas_status", "program_activity_reporting_key",
             "program_activity_code", "program_activity_name", "object_class_code", "object_class_name",
             "direct_or_reimbursable_funding_source", "disaster_emergency_fund_code", "obligations_incurred",
             "gross_outlay_amount_FYB_to_period_end", "deobligations_or_recoveries_or_refunds_from_prior_year",
             "unit", "reporting_agency_name", "last_modified_date", "source_file", "note"]

    def row_note(r):
        n = []
        acc, oc, fs = r["federal_account_symbol"], r["object_class_code"], r["direct_or_reimbursable_funding_source"]
        if oc in CIVIL and ACCOUNTS[acc][4] == "milpers":
            n.append(f"класс {oc} (гражданский персонал) в счёте содержания военнослужащих")
        if acc in ("017-1453", "017-1405") and oc == "11.1":
            n.append("ошибка классификации ВМС: кассовые расходы на денежное довольствие отнесены к классу 11.1 "
                     "(обязательства — к 11.6/11.7/12.2)")
        if oc == "00.0":
            n.append("класс 00.0 Unknown")
        if r["_obl"] < 0:
            n.append("obligations_incurred < 0")
        if r["program_activity_code"] in ("0000", "0020", "0030", "0090", "0099", "00ZB", "005A", "005B", "005C",
                                          "005D", "00RB"):
            n.append("служебный код программной деятельности (нет в «Приложении»)")
        return "; ".join(n)

    with open(os.path.join(a.outdir, "fileb_fy2025_milpers_rows.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rcols)
        w.writeheader()
        for r in sorted(rows, key=lambda r: (ORDER.index(r["federal_account_symbol"]), r["_line"])):
            o = {k: r.get(k, "") for k in rcols}
            o.update(svc(r["federal_account_symbol"]))
            o.update({"source_line": r["_line"], "account_code": r["federal_account_symbol"],
                      "tas_status": r["_status"], "unit": "долл.", "source_file": raw_rel, "note": row_note(r)})
            w.writerow(o)

    # ---- 2. account x status x PA x OC x D/R
    G = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (ORDER.index(r["federal_account_symbol"]), r["_status"],
                                         r["program_activity_code"], r["object_class_code"],
                                         r["direct_or_reimbursable_funding_source"], r["_line"])):
        k = (r["federal_account_symbol"], r["_status"], r["program_activity_code"], r["program_activity_name"],
             r["object_class_code"], r["direct_or_reimbursable_funding_source"])
        g = G.setdefault(k, {"obl": Decimal(0), "out": Decimal(0), "deob": Decimal(0), "lines": [], "tas": set(),
                             "defc": set(), "ocn": r["object_class_name"]})
        g["obl"] += r["_obl"]
        g["out"] += r["_out"]
        g["deob"] += r["_deob"]
        g["lines"].append(r["_line"])
        g["tas"].add(r["treasury_account_symbol"])
        g["defc"].add(r["disaster_emergency_fund_code"])
    pcols = ["account_code", "federal_account_name", "service", "service_ru", "component", "component_ru",
             "account_kind", "tas_status", "program_activity_code", "program_activity_name",
             "program_activity_name_appendix", "object_class_code", "object_class_name", "funding", "n_rows", "n_tas",
             "tas_list", "defc_list", "obligations_usd", "obligations_mln", "outlays_usd", "outlays_mln",
             "deobligations_prior_year_usd", "unit_usd", "unit_mln", "source_file", "source_lines", "note"]
    with open(os.path.join(a.outdir, "fileb_fy2025_milpers_pa_oc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=pcols)
        w.writeheader()
        for (acc, st, pac, pan, oc, fs), g in G.items():
            n = []
            if oc in CIVIL and ACCOUNTS[acc][4] == "milpers":
                n.append(f"класс {oc} (гражданский персонал) в счёте содержания военнослужащих")
            if acc in ("017-1453", "017-1405") and oc == "11.1":
                n.append("ошибка классификации ВМС (кассовые расходы на денежное довольствие — в классе 11.1)")
            if oc == "00.0":
                n.append("класс 00.0 Unknown")
            if pac in ("0000", "0020", "0030", "0090", "0099", "00ZB", "005A", "005B", "005C", "005D", "00RB"):
                n.append("служебный код программной деятельности (нет в «Приложении»)")
            o = {"account_code": acc, "federal_account_name": acct_name[acc], **svc(acc), "tas_status": st,
                 "program_activity_code": pac, "program_activity_name": pan,
                 "program_activity_name_appendix": apx_pa_name(acc, pac), "object_class_code": oc,
                 "object_class_name": g["ocn"], "funding": fs, "n_rows": len(g["lines"]), "n_tas": len(g["tas"]),
                 "tas_list": ";".join(sorted(g["tas"])), "defc_list": ";".join(sorted(g["defc"])),
                 "obligations_usd": f"{g['obl']:.2f}", "obligations_mln": q(g["obl"]), "outlays_usd": f"{g['out']:.2f}",
                 "outlays_mln": q(g["out"]), "deobligations_prior_year_usd": f"{g['deob']:.2f}", "unit_usd": "долл.",
                 "unit_mln": "млн долл.", "source_file": raw_rel, "source_lines": lines_txt(g["lines"]),
                 "note": "; ".join(n)}
            w.writerow(o)

    # ---- 3. summary
    S = []

    def agg(pred):
        o = sum((r["_obl"] for r in rows if pred(r)), Decimal(0))
        u = sum((r["_out"] for r in rows if pred(r)), Decimal(0))
        n = sum(1 for r in rows if pred(r))
        return o, u, n

    def st_pred(st):
        return (lambda r: True) if st == "all" else (lambda r: r["_status"] == st)

    def fs_pred(fs):
        return (lambda r: True) if fs == "D+R" else (lambda r: r["direct_or_reimbursable_funding_source"] == fs)

    def add(table, keyd, dim_type, dim_code, dim_name, fs, st, pred, note=""):
        sp, fp = st_pred(st), fs_pred(fs)
        o, u, n = agg(lambda r: pred(r) and sp(r) and fp(r))
        if n == 0:
            return
        S.append({"table": table, **keyd, "dim_type": dim_type, "dim_code": dim_code, "dim_name": dim_name,
                  "funding": fs, "tas_status": st, "n_rows": n, "obligations_usd": f"{o:.2f}",
                  "obligations_mln": q(o), "outlays_usd": f"{u:.2f}", "outlays_mln": q(u), "note": note})

    def keyd_acc(acc):
        return {**svc(acc), "account_codes": acc}

    # A: account totals
    for acc in ORDER:
        for st in ("current", "expired", "all"):
            for fs in ("D", "R", "D+R"):
                add("A_account_total", keyd_acc(acc), "total", "", acct_name[acc], fs, st,
                    lambda r, acc=acc: r["federal_account_symbol"] == acc)
    # groups service x component x kind
    groups = collections.OrderedDict()
    for acc in ORDER:
        s = ACCOUNTS[acc]
        groups.setdefault((s[0], s[2], s[4]), []).append(acc)

    def keyd_grp(sv, comp, kind, accs):
        s = ACCOUNTS[accs[0]]
        return {"service": sv, "service_ru": s[1], "component": comp, "component_ru": s[3], "account_kind": kind,
                "account_codes": ";".join(accs)}

    # B: service x class
    for (sv, comp, kind), accs in groups.items():
        ocs = sorted({r["object_class_code"] for r in rows if r["federal_account_symbol"] in accs})
        for oc in ocs:
            ocn = next(r["object_class_name"] for r in rows if r["object_class_code"] == oc)
            for st in ("current", "all"):
                for fs in ("D", "R", "D+R"):
                    note = ""
                    if oc in CIVIL and kind == "milpers":
                        note = "класс гражданского персонала в счёте содержания военнослужащих"
                    if sv == "Navy" and oc == "11.1" and kind == "milpers":
                        note = "ошибка классификации ВМС: кассовые расходы на денежное довольствие — в классе 11.1"
                    add("B_service_class", keyd_grp(sv, comp, kind, accs), "object_class", oc, ocn, fs, st,
                        lambda r, accs=accs, oc=oc: r["federal_account_symbol"] in accs and r["object_class_code"] == oc,
                        note)
    # C: service x program activity
    for (sv, comp, kind), accs in groups.items():
        pas = sorted({r["program_activity_code"] for r in rows if r["federal_account_symbol"] in accs})
        for pa in pas:
            names = sorted({r["program_activity_name"] for r in rows
                            if r["federal_account_symbol"] in accs and r["program_activity_code"] == pa})
            apn = apx_pa_name(accs[0], pa)
            nm = " | ".join(names) + (f" [Приложение: {apn}]" if apn else " [в «Приложении» нет]")
            for st in ("current", "all"):
                for fs in ("D", "R", "D+R"):
                    add("C_service_pa", keyd_grp(sv, comp, kind, accs), "program_activity", pa, nm, fs, st,
                        lambda r, accs=accs, pa=pa: r["federal_account_symbol"] in accs and r["program_activity_code"] == pa)
    # D: classes of military pay and 11.1 by account (Navy misclassification shown explicitly)
    for acc in ORDER:
        if ACCOUNTS[acc][4] != "milpers":
            continue
        for oc in ("11.1", "11.6", "11.7", "12.2"):
            for st in ("current", "expired", "all"):
                for fs in ("D", "R"):
                    note = ""
                    if acc in ("017-1453", "017-1405"):
                        note = ("ВМС: обязательства по денежному довольствию — в классах 11.6/11.7/12.2, кассовые "
                                "расходы — в классе 11.1" if oc == "11.1" else
                                "ВМС: кассовые расходы по этому классу почти отсутствуют (отнесены к 11.1)")
                    add("D_military_pay_classes", keyd_acc(acc), "object_class", oc,
                        {"11.1": "Full-time permanent", "11.6": "Military personnel - basic allowance for housing",
                         "11.7": "Military personnel", "12.2": "Military personnel benefits"}[oc], fs, st,
                        lambda r, acc=acc, oc=oc: r["federal_account_symbol"] == acc and r["object_class_code"] == oc,
                        note)
    # D total row: Navy 11.1 outlays (D) 017-1453 + 017-1405
    for st in ("current", "all"):
        add("D_military_pay_classes", {"service": "Navy", "service_ru": "ВМС", "component": "Active+Reserve",
                                       "component_ru": "регулярные + резерв", "account_kind": "milpers",
                                       "account_codes": "017-1453;017-1405"},
            "object_class", "11.1", "Full-time permanent", "D", st,
            lambda r: r["federal_account_symbol"] in ("017-1453", "017-1405") and r["object_class_code"] == "11.1",
            "итог ВМС: кассовые расходы класса 11.1 (D) = ошибочно классифицированное денежное довольствие")
    # E: service totals (milpers + medicare), component totals, grand total
    for sv in SERVICES:
        for comp in COMPONENTS:
            accs = [x for x in ORDER if ACCOUNTS[x][0] == sv and ACCOUNTS[x][2] == comp]
            if not accs:
                continue
            for kind in ("milpers", "medicare", "concurrent_receipt", "all"):
                aa = [x for x in accs if kind == "all" or ACCOUNTS[x][4] == kind]
                if not aa:
                    continue
                for st in ("current", "all"):
                    for fs in ("D", "R", "D+R"):
                        add("E_service_total", {"service": sv, "service_ru": ACCOUNTS[aa[0]][1], "component": comp,
                                                "component_ru": ACCOUNTS[aa[0]][3], "account_kind": kind,
                                                "account_codes": ";".join(aa)},
                            "total", "", "", fs, st, lambda r, aa=aa: r["federal_account_symbol"] in aa)
    for sv in SERVICES:
        aa = [x for x in ORDER if ACCOUNTS[x][0] == sv]
        for st in ("current", "all"):
            for fs in ("D", "R", "D+R"):
                add("E_service_total", {"service": sv, "service_ru": ACCOUNTS[aa[0]][1], "component": "all",
                                        "component_ru": "все компоненты", "account_kind": "all",
                                        "account_codes": ";".join(aa)},
                    "total", "", "", fs, st, lambda r, aa=aa: r["federal_account_symbol"] in aa)
    for comp in COMPONENTS:
        aa = [x for x in ORDER if ACCOUNTS[x][2] == comp]
        for st in ("current", "all"):
            for fs in ("D", "R", "D+R"):
                add("E_service_total", {"service": "all", "service_ru": "все виды ВС", "component": comp,
                                        "component_ru": ACCOUNTS[aa[0]][3], "account_kind": "all",
                                        "account_codes": ";".join(aa)},
                    "total", "", "", fs, st, lambda r, aa=aa: r["federal_account_symbol"] in aa)
    for kind in ("milpers", "medicare", "concurrent_receipt"):
        aa = [x for x in ORDER if ACCOUNTS[x][4] == kind]
        for st in ("current", "all"):
            for fs in ("D", "R", "D+R"):
                add("E_service_total", {"service": "all", "service_ru": "все виды ВС", "component": "all",
                                        "component_ru": "все компоненты", "account_kind": kind,
                                        "account_codes": ";".join(aa)},
                    "total", "", "", fs, st, lambda r, aa=aa: r["federal_account_symbol"] in aa)
    for st in ("current", "expired", "all"):
        for fs in ("D", "R", "D+R"):
            add("E_service_total", {"service": "all", "service_ru": "все виды ВС", "component": "all",
                                    "component_ru": "все компоненты", "account_kind": "all",
                                    "account_codes": "23 счёта"}, "total", "", "ИТОГО", fs, st, lambda r: True)
    # F: civilian classes in milpers accounts (nonzero only)
    for acc in ORDER:
        if ACCOUNTS[acc][4] != "milpers":
            continue
        for oc in CIVIL:
            for st in ("current", "all"):
                for fs in ("D", "R", "D+R"):
                    add("F_civil_classes_in_milpers", keyd_acc(acc), "object_class", oc,
                        next((r["object_class_name"] for r in rows if r["object_class_code"] == oc), ""), fs, st,
                        lambda r, acc=acc, oc=oc: r["federal_account_symbol"] == acc and r["object_class_code"] == oc)

    scols = ["table", "service", "service_ru", "component", "component_ru", "account_kind", "account_codes",
             "dim_type", "dim_code", "dim_name", "funding", "tas_status", "n_rows", "obligations_usd",
             "obligations_mln", "outlays_usd", "outlays_mln", "unit_usd", "unit_mln", "source_file", "note"]
    with open(os.path.join(a.outdir, "fileb_fy2025_milpers_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=scols)
        w.writeheader()
        for s in S:
            s.update({"unit_usd": "долл.", "unit_mln": "млн долл.", "source_file": raw_rel})
            w.writerow(s)

    # ---- 4. reconciliation with the Appendix (2025 actual)
    V = []

    def apx(acc, sch, line, block=None):
        hits = [r for r in APX[acc] if r["schedule"] == sch and r["line"] == line and (block is None or r["block"] == block)]
        if not hits:
            return None, "", ""
        return sum(int(r["value"]) for r in hits), hits[0]["page"], hits[0]["printed_page"]

    def addv(acc, level, code, name, fs, st, fb, line, av, pg, ppg, note="", outlay=False):
        d = q(fb) - Decimal(av) if av is not None else None
        pct = (d / Decimal(av) * 100).quantize(Decimal("0.0001")) if av not in (None, 0) else None
        V.append({"account_code": acc, "account_title": acct_name[acc], **svc(acc), "level": level, "item_code": code,
                  "item_name": name, "fileb_measure": "gross_outlay_amount_FYB_to_period_end" if outlay else
                  "obligations_incurred", "fileb_funding": fs, "fileb_tas_status": st, "fileb_usd": f"{fb:.2f}",
                  "fileb_mln": q(fb), "appendix_line": line, "appendix_value_mln": "" if av is None else av,
                  "appendix_page": pg, "appendix_printed_page": ppg, "diff_mln": "" if d is None else d,
                  "diff_pct": "" if pct is None else pct,
                  "ok_0_1pct": "" if pct is None else int(abs(pct) <= Decimal("0.1")),
                  "ok_rounding_0_5mln": "" if d is None else int(abs(d) <= Decimal("0.5")), "note": note})

    def fbsum(acc, st, fs=None, pred=lambda r: True, field="_obl"):
        return sum((r[field] for r in rows if r["federal_account_symbol"] == acc and (st == "all" or r["_status"] == st)
                    and (fs is None or r["direct_or_reimbursable_funding_source"] == fs) and pred(r)), Decimal(0))

    for acc in ORDER:
        kind = ACCOUNTS[acc][4]
        t0900, pg, ppg = apx(acc, "Program and Financing", "0900")
        t999, pg9, ppg9 = apx(acc, "Object Classification", "99.9")
        addv(acc, "1_total", "0900", "Total new obligations, unexpired accounts", "D+R", "current",
             fbsum(acc, "current"), "P&F 0900" + (" = OC 99.9" if t999 is not None else ""), t0900, pg, ppg,
             "основная сверка (допуск ±0,1 %)")
        t0799, pg7, ppg7 = apx(acc, "Program and Financing", "0799")
        if t0799 is None:
            acts = [r for r in APX[acc] if r["schedule"] == "Program and Financing" and r["line"] < "0799"]
            t0799 = sum(int(r["value"]) for r in acts) if acts else None
            line_d = "Σ P&F 0001…0099"
            pg7, ppg7 = (acts[0]["page"], acts[0]["printed_page"]) if acts else ("", "")
        else:
            line_d = "P&F 0799"
        addv(acc, "2_direct", "D", "Прямые обязательства", "D", "current", fbsum(acc, "current", "D"), line_d,
             t0799, pg7, ppg7)
        reimb = [r for r in APX[acc] if r["schedule"] == "Program and Financing" and "0800" < r["line"] < "0900"]
        if reimb or fbsum(acc, "current", "R") != 0:
            addv(acc, "3_reimbursable", "R", "Возмездные обязательства", "R", "current", fbsum(acc, "current", "R"),
                 "P&F 0801", sum(int(r["value"]) for r in reimb) if reimb else 0,
                 reimb[0]["page"] if reimb else "", reimb[0]["printed_page"] if reimb else "")
        # program activities (D+R by code); codes of the Appendix and service codes of File B
        fb_pas = sorted({r["program_activity_code"] for r in rows if r["federal_account_symbol"] == acc})
        ap_pas = [r["line"] for r in APX[acc] if r["schedule"] == "Program and Financing" and r["line"] < "0900"
                  and r["line"] != "0799"]
        for pa in sorted(set(fb_pas) | set(ap_pas)):
            av, p1, p2 = apx(acc, "Program and Financing", pa)
            names = sorted({r["program_activity_name"] for r in rows if r["federal_account_symbol"] == acc
                            and r["program_activity_code"] == pa})
            nm = " | ".join(names) if names else apx_pa_name(acc, pa)
            addv(acc, "4_program_activity", pa, nm, "D+R", "current",
                 fbsum(acc, "current", None, lambda r, pa=pa: r["program_activity_code"] == pa),
                 f"P&F {pa}" if av is not None else "—", av, p1, p2,
                 "" if av is not None else "кода нет в «Приложении» (служебный код File B)")
        # object classes, direct
        if kind == "milpers":
            fb_ocs = {r["object_class_code"] for r in rows if r["federal_account_symbol"] == acc
                      and r["direct_or_reimbursable_funding_source"] == "D"}
            ap_ocs = {r["line"] for r in APX[acc] if r["schedule"] == "Object Classification" and r["block"] == "direct"
                      and not r["line"].startswith("99") and r["line"] != "11.9"}
            for oc in sorted(fb_ocs | ap_ocs):
                av, p1, p2 = apx(acc, "Object Classification", oc, "direct")
                note = ""
                if oc == "12.2":
                    note = "в «Приложении» строка 12.2 напечатана дважды — взята сумма двух строк"
                if acc in ("017-1453", "017-1405") and oc in ("11.1", "11.6", "11.7", "12.2"):
                    note = (note + "; " if note else "") + "ВМС: см. сверку кассовых расходов по этому классу"
                addv(acc, "5_object_class_direct", oc,
                     next((r["object_class_name"] for r in rows if r["object_class_code"] == oc), ""), "D", "current",
                     fbsum(acc, "current", "D", lambda r, oc=oc: r["object_class_code"] == oc),
                     f"OC {oc} (direct)" if av is not None else "—", av, p1, p2, note)
            # outlays by class, Navy error
            if acc in ("017-1453", "017-1405"):
                for oc in ("11.1", "11.6", "11.7", "12.2"):
                    av, p1, p2 = apx(acc, "Object Classification", oc, "direct")
                    addv(acc, "6_outlays_by_class_navy", oc, "кассовые расходы (все TAS) против обязательств "
                         "«Приложения» по классу", "D", "all",
                         fbsum(acc, "all", "D", lambda r, oc=oc: r["object_class_code"] == oc, "_out"),
                         f"OC {oc} (direct), обязательства" if av is not None else "—", av, p1, p2,
                         "справочно: ошибка классификации ВМС в File B (кассовые расходы по денежному довольствию в "
                         "классе 11.1)", outlay=True)
        else:
            av, p1, p2 = apx(acc, "Program and Financing", "0900")
            addv(acc, "5_object_class_direct", "12.2", "Military personnel benefits", "D", "current",
                 fbsum(acc, "current", "D", lambda r: r["object_class_code"] == "12.2"),
                 "P&F 0900 (object class 12.2)", av, p1, p2, "у счёта нет таблицы Object Classification")
        # outlays and expired accounts
        o3020, p1, p2 = apx(acc, "Program and Financing", "3020")
        addv(acc, "7_outlays_total", "3020", "Outlays (gross), все TAS", "D+R", "all",
             fbsum(acc, "all", None, field="_out"), "P&F −3020", -o3020 if o3020 is not None else None, p1, p2,
             "кассовые расходы File B по всем TAS против строки 3020 (с обратным знаком)", outlay=True)
        o3011, p1, p2 = apx(acc, "Program and Financing", "3011")
        if o3011 is not None or fbsum(acc, "expired") != 0:
            addv(acc, "8_expired_reference", "3011", "Obligations (upward adjustments), expired accounts", "D+R",
                 "expired", fbsum(acc, "expired"), "P&F 3011", o3011, p1, p2,
                 "справочно: обязательства истекших TAS в File B — нетто-величина (с отрицательными корректировками), "
                 "строка 3011 — только корректировки вверх; полного совпадения не ожидается")
    vcols = ["account_code", "account_title", "service", "service_ru", "component", "component_ru", "account_kind",
             "level", "item_code", "item_name", "fileb_measure", "fileb_funding", "fileb_tas_status", "fileb_usd",
             "fileb_mln", "appendix_line", "appendix_value_mln", "appendix_page", "appendix_printed_page", "diff_mln",
             "diff_pct", "ok_0_1pct", "ok_rounding_0_5mln", "note"]
    with open(os.path.join(a.outdir, "sverka_fileb_vs_appendix_fy2025.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=vcols)
        w.writeheader()
        w.writerows(V)

    # ---- control
    tot_o = sum((r["_obl"] for r in rows), Decimal(0))
    tot_u = sum((r["_out"] for r in rows), Decimal(0))
    g_o = sum((g["obl"] for g in G.values()), Decimal(0))
    g_u = sum((g["out"] for g in G.values()), Decimal(0))
    assert tot_o == g_o and tot_u == g_u
    print(f"raw data rows: {n_data}; rows of the 23 accounts: {len(rows)}; groups PA x OC: {len(G)}")
    print(f"accounts named *PERSONNEL* / MEDICARE-ELIGIBLE ... CONTRIBUTION in the raw file not in the list: {extra}")
    print(f"total obligations {q(tot_o)} mln; outlays {q(tot_u)} mln (= sum of groups)")
    tot = [v for v in V if v["level"] == "1_total"]
    print("reconciliation totals (current TAS vs P&F 0900, 2025):")
    for v in tot:
        print(f"  {v['account_code']} FileB {v['fileb_mln']} Apx {v['appendix_value_mln']} diff {v['diff_mln']} "
              f"({v['diff_pct']} %) ok0.1%={v['ok_0_1pct']} okRound={v['ok_rounding_0_5mln']}")
    for p in ("fileb_fy2025_milpers_rows.csv", "fileb_fy2025_milpers_pa_oc.csv", "fileb_fy2025_milpers_summary.csv",
              "sverka_fileb_vs_appendix_fy2025.csv"):
        print("wrote", os.path.join(a.outdir, p))


if __name__ == "__main__":
    main()
