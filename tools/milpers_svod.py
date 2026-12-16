"""Summary by service and component: Military Personnel appropriations, obligations, strength (Appendix FY 2027) and
File B FY 2025 - one long table with the address of every value.

Usage:
    python3 -I tools/milpers_svod.py [--dir data/milpers]

Reads only files produced by tools/appendix_milpers_parse.py and tools/fileb_milpers.py:
  appendix_fy2027_milpers_lines.csv, appendix_fy2027_milpers_intro.csv, fileb_fy2025_milpers_summary.csv
Writes: milpers_svod_po_vidam_vs.csv (service x component x indicator x year).
Values are copied, not rounded; the only computed values are sums of printed lines (marked in `formula`).
"""
import argparse
import collections
import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APX_FILE = "sources/omb/BUDGET-2027-APP-2-19_Department_of_War.pdf"

# service, component -> (milpers account, medicare account, intro table row, year-end group)
GROUPS = [
    ("Army", "СВ", "Active", "регулярные", "021-2010", "021-1004", "Military Personnel, Army", "active_year_end", "Army"),
    ("Navy", "ВМС", "Active", "регулярные", "017-1453", "017-1000", "Military Personnel, Navy", "active_year_end", "Navy"),
    ("Marine Corps", "МП", "Active", "регулярные", "017-1105", "017-1001", "Military Personnel, Marine Corps",
     "active_year_end", "Marine Corps"),
    ("Air Force", "ВВС", "Active", "регулярные", "057-3500", "057-1007", "Military Personnel, Air Force",
     "active_year_end", "Air Force"),
    ("Space Force", "КС", "Active", "регулярные", "057-3510", "057-1010", "Military Personnel, Space Force",
     "active_year_end", "Space Force"),
    ("Army", "СВ", "Reserve", "резерв", "021-2070", "021-1005", "Reserve Personnel, Army", "reserve_year_end",
     "Army Reserve"),
    ("Navy", "ВМС", "Reserve", "резерв", "017-1405", "017-1002", "Reserve Personnel, Navy", "reserve_year_end",
     "Navy Reserve"),
    ("Marine Corps", "МП", "Reserve", "резерв", "017-1108", "017-1003", "Reserve Personnel, Marine Corps",
     "reserve_year_end", "Marine Corps Reserve"),
    ("Air Force", "ВВС", "Reserve", "резерв", "057-3700", "057-1008", "Reserve Personnel, Air Force",
     "reserve_year_end", "Air Force Reserve"),
    ("Army", "СВ", "National Guard", "Национальная гвардия", "021-2060", "021-1006", "National Guard Personnel, Army",
     "reserve_year_end", "Army National Guard"),
    ("Air Force", "ВВС", "National Guard", "Национальная гвардия", "057-3850", "057-1009",
     "National Guard Personnel, Air Force", "reserve_year_end", "Air National Guard"),
]
YEARS = ("2025", "2026", "2027")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(ROOT / "data/milpers"))
    a = ap.parse_args()
    with open(os.path.join(a.dir, "appendix_fy2027_milpers_lines.csv"), encoding="utf-8") as f:
        L = list(csv.DictReader(f))
    with open(os.path.join(a.dir, "appendix_fy2027_milpers_intro.csv"), encoding="utf-8") as f:
        I = list(csv.DictReader(f))
    with open(os.path.join(a.dir, "fileb_fy2025_milpers_summary.csv"), encoding="utf-8") as f:
        S = list(csv.DictReader(f))

    idx = collections.defaultdict(list)
    for r in L:
        idx[(r["account_code"], r["schedule"], r["line"], r["year"], r["block"])].append(r)

    def lines(acc, sch, line, y, block=None):
        if block is None:
            return [r for (ac, s, l, yy, b), rs in idx.items() if ac == acc and s == sch and l == line and yy == y
                    for r in rs]
        return idx.get((acc, sch, line, y, block), [])

    out = []

    def add(g, ind, ind_ru, y, status, value, unit, source, page, ppage, addr, formula="", note=""):
        out.append({"service": g[0], "service_ru": g[1], "component": g[2], "component_ru": g[3],
                    "milpers_account": g[4], "medicare_account": g[5], "indicator": ind, "indicator_ru": ind_ru,
                    "year": y, "status": status, "value": value, "unit": unit, "source_file": source,
                    "page": page, "printed_page": ppage, "address": addr, "formula": formula, "note": note})

    st_apx = {"2025": "факт (2025 actual)", "2026": "оценка (2026 est.)", "2027": "оценка/запрос (2027 est.)"}
    for g in GROUPS:
        acc, mc = g[4], g[5]
        for y in YEARS:
            def one(ac, sch, line, ind, ind_ru, block=None, sign=1, note=""):
                rs = lines(ac, sch, line, y, block)
                if not rs:
                    return None
                v = sum(int(r["value"]) for r in rs) * sign
                add(g, ind, ind_ru, y, st_apx[y], v, "млн долл.", APX_FILE, rs[0]["page"], rs[0]["printed_page"],
                    f"{ac}, {sch}, строка {line}" + (f" ({block})" if block else "") +
                    (f", {len(rs)} строки" if len(rs) > 1 else ""),
                    "сумма строк" if len(rs) > 1 else ("знак изменён" if sign < 0 else ""), note)
                return v
            one(acc, "Program and Financing", "1100", "appr_1100",
                "Ассигнование счёта (дискреционное, строка 1100) — без начислений TRICARE")
            one(acc, "Program and Financing", "1200", "appr_1200_mandatory",
                "Обязательное ассигнование (строка 1200)")
            one(mc, "Program and Financing", "1100", "tricare_accrual_1100",
                "Начисления TRICARE для военных пенсионеров (счёт Medicare-Eligible, строка 1100)")
            for line in ("0001", "0002", "0003", "0004", "0005", "0006"):
                rs = lines(acc, "Program and Financing", line, y)
                if rs:
                    one(acc, "Program and Financing", line, "pa_" + line, "Обязательства: " + rs[0]["line_title"],
                        note=rs[0]["note"])
            one(acc, "Program and Financing", "0799", "obl_0799_direct", "Прямые обязательства (0799)")
            one(acc, "Program and Financing", "0801", "obl_0801_reimb", "Возмездные обязательства (0801)")
            one(acc, "Program and Financing", "0900", "obl_0900_total", "Новые обязательства, всего (0900)")
            for line in ("0001", "0002"):
                rs = lines(mc, "Program and Financing", line, y)
                if rs:
                    one(mc, "Program and Financing", line, "medicare_pa_" + line,
                        "Взнос Medicare: " + rs[0]["line_title"])
            for oc in ("11.6", "11.7", "11.9", "12.2", "13.0", "21.0", "22.0"):
                one(acc, "Object Classification", oc, "oc_" + oc, "Класс " + oc + " (прямые обязательства)", "direct",
                    note="две строки 12.2 суммированы" if oc == "12.2" else "")
            one(acc, "Object Classification", "99.9", "oc_99.9", "Класс 99.9 — всего новых обязательств")
            one(acc, "Program and Financing", "3020", "outlays_gross_3020", "Кассовые расходы (валовые), −3020",
                sign=-1)
        # intro table (2026, 2027)
        for y in ("2026", "2027"):
            for lab, ind, ru in ((g[6], "intro_appropriation", "Вводная часть: ассигнование (строка счёта)"),
                                 ("Tricare accrual (permanent, indefinite authority)", "intro_tricare_accrual",
                                  "Вводная часть: начисления TRICARE (постоянные бессрочные полномочия)"),
                                 ("Total, " + g[6], "intro_total_with_accrual",
                                  "Вводная часть: итого с начислениями TRICARE")):
                rs = [r for r in I if r["table"] == "tricare" and r["group"] == g[6] and r["row_label"] == lab
                      and r["year"] == y]
                if rs:
                    r = rs[0]
                    add(g, ind, ru, y, r["status"], int(r["value"]), "млн долл.", APX_FILE, r["page"],
                        r["printed_page"], f"Bureau Introduction, MILITARY PERSONNEL TOTALS WITH TRICARE ACCRUAL "
                        f"AMOUNTS, «{lab}», столбец «{r['column_header']}»", "", r["note"])
        # year-end numbers
        for y in YEARS:
            for r in I:
                if r["table"] == g[7] and r["group"] == g[8] and r["year"] == y:
                    ind = "ye_total" if r["row_label"] == g[8] else "ye_" + {"Officer": "Officers"}.get(r["row_label"], r["row_label"]).lower().replace(" ", "_")
                    add(g, ind, "Численность на конец года: " + r["row_label"], y, r["status"], int(r["value"]),
                        "чел.", APX_FILE, r["page"], r["printed_page"],
                        f"Bureau Introduction, {r['table_title']}, «{r['row_label']}» ({g[8]}), столбец "
                        f"«{r['column_header']}»", "", r["note"])
        # File B 2025
        for acc_, kind in ((acc, "milpers"), (mc, "medicare")):
            for st, ru in (("current", "действующие TAS"), ("all", "все TAS")):
                rs = [r for r in S if r["table"] == "A_account_total" and r["account_codes"] == acc_
                      and r["funding"] == "D+R" and r["tas_status"] == st]
                if rs:
                    r = rs[0]
                    add(g, f"fileb_{kind}_obl_{st}", f"File B: обязательства ({ru}), {acc_}", "2025",
                        "факт (File B, период 12)", r["obligations_mln"], "млн долл.", r["source_file"], "", "",
                        f"fileb_fy2025_milpers_summary.csv: A_account_total, {acc_}, D+R, {st}")
                    add(g, f"fileb_{kind}_outlays_{st}", f"File B: кассовые расходы ({ru}), {acc_}", "2025",
                        "факт (File B, период 12)", r["outlays_mln"], "млн долл.", r["source_file"], "", "",
                        f"fileb_fy2025_milpers_summary.csv: A_account_total, {acc_}, D+R, {st}")
    cols = ["service", "service_ru", "component", "component_ru", "milpers_account", "medicare_account", "indicator",
            "indicator_ru", "year", "status", "value", "unit", "source_file", "page", "printed_page", "address",
            "formula", "note"]
    p = os.path.join(a.dir, "milpers_svod_po_vidam_vs.csv")
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print(f"rows: {len(out)}; wrote {p}")


if __name__ == "__main__":
    main()
