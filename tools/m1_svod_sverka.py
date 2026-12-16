"""Elements of military pay by service (M-1 lines, H. Rept. 119-715 and JES to P.L. 119-75) and reconciliation of the
account totals with the "Appendix, Budget of the U.S. Government, FY 2027".

Usage:
    python3 -I tools/m1_svod_sverka.py [--dir data/milpers]

Reads (in --dir): m1_elements_fy2027_request_hrpt119-715.csv, m1_elements_fy2026_enacted_jes.csv (written by
tools/m1_congress_parse.py), appendix_fy2027_milpers_lines.csv, appendix_fy2027_milpers_intro.csv
(tools/appendix_milpers_parse.py).
Writes: m1_elements_po_vidam_vs.csv (element x service x component x year/column, with shares) and
m1_sverka_appendix.csv (account totals and budget-activity sums against the Appendix).
Values are copied from the M-1 tables; sums are exact integers (thousand dollars); shares are percentages rounded
to 4 decimals (ROUND_HALF_UP) - the only rounded numbers.
"""
import argparse
import csv
import os
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ACCOUNTS = [  # title, code, service, component, medicare account
    ("Military Personnel, Army", "021-2010", "СВ", "регулярные", "021-1004"),
    ("Military Personnel, Navy", "017-1453", "ВМС", "регулярные", "017-1000"),
    ("Military Personnel, Marine Corps", "017-1105", "МП", "регулярные", "017-1001"),
    ("Military Personnel, Air Force", "057-3500", "ВВС", "регулярные", "057-1007"),
    ("Military Personnel, Space Force", "057-3510", "КС", "регулярные", "057-1010"),
    ("Reserve Personnel, Army", "021-2070", "СВ", "резерв", "021-1005"),
    ("Reserve Personnel, Navy", "017-1405", "ВМС", "резерв", "017-1002"),
    ("Reserve Personnel, Marine Corps", "017-1108", "МП", "резерв", "017-1003"),
    ("Reserve Personnel, Air Force", "057-3700", "ВВС", "резерв", "057-1008"),
    ("National Guard Personnel, Army", "021-2060", "СВ", "Национальная гвардия", "021-1006"),
    ("National Guard Personnel, Air Force", "057-3850", "ВВС", "Национальная гвардия", "057-1009"),
]

OFF, ENL = "офицеры", "рядовой и сержантский состав"
# element code, Russian name, English name, {category: [M-1 lines]}
ELEMENTS_ACTIVE = [
    ("basic_pay", "оклад", "Basic Pay", {OFF: [5], ENL: [60]}),
    ("retired_pay_accrual", "начисления в фонд военных пенсий", "Retired Pay Accrual", {OFF: [10], ENL: [65]}),
    ("tsp", "взносы в TSP", "Thrift Savings Plan Matching Contributions", {OFF: [11], ENL: [66]}),
    ("bah", "пособие на жильё (BAH)", "Basic Allowance for Housing", {OFF: [25], ENL: [80]}),
    ("bas", "пособие на питание (BAS)", "Basic Allowance for Subsistence", {OFF: [30], ENL: [115]}),
    ("incentive_pays", "поощрительные выплаты", "Incentive Pays", {OFF: [35], ENL: [85]}),
    ("special_pays", "специальные выплаты", "Special Pays", {OFF: [40], ENL: [90]}),
    ("allowances", "пособия", "Allowances", {OFF: [45], ENL: [95]}),
    ("separation_pay", "выходные пособия", "Separation Pay", {OFF: [50], ENL: [100]}),
    ("social_security_tax", "налог на социальное страхование", "Social Security Tax", {OFF: [55], ENL: [105]}),
    ("cadets", "курсанты военных академий (подстатья 3)", "Academy Cadets / Midshipmen", {"курсанты": [110]}),
    ("subsistence_in_kind", "питание рядового состава в натуральной форме и дополнительное пособие семьям (подстатья 4 "
     "без BAS)", "Subsistence-in-Kind; Family Subsistence Supplemental Allowance", {ENL: [120, 121]}),
    ("pcs", "переезды к новому месту службы (подстатья 5)", "Permanent Change of Station Travel",
     {"всего": list(range(125, 166))}),
    ("other", "прочие расходы (подстатья 6)", "Other Military Personnel Costs", {"всего": list(range(170, 220))}),
]
BA_ACTIVE = [("BA1", "подстатья 1 — оклады и надбавки офицеров", "Pay and Allowances of Officers", 5, 55),
             ("BA2", "подстатья 2 — оклады и надбавки рядового и сержантского состава",
              "Pay and Allowances of Enlisted Personnel", 60, 105),
             ("BA3", "подстатья 3 — курсанты", "Pay and Allowances of Cadets", 110, 110),
             ("BA4", "подстатья 4 — питание рядового и сержантского состава", "Subsistence of Enlisted Personnel",
              115, 121),
             ("BA5", "подстатья 5 — переезды к новому месту службы", "Permanent Change of Station Travel", 125, 165),
             ("BA6", "подстатья 6 — прочие расходы", "Other Military Personnel Costs", 170, 219)]
RESERVE_RU = {
    10: "подготовка группы A (15 дней сборов и учебные сборы 24/48)", 20: "подготовка группы B (замещение в "
    "действующих силах)", 30: "подготовка группы F (новобранцы)", 40: "подготовка группы P (новобранцы до "
    "начальной подготовки)", 60: "мобилизационная подготовка", 70: "обучение в учебных заведениях",
    80: "специальная подготовка", 90: "администрирование и обеспечение", 94: "взносы в TSP",
    95: "программа подготовки командиров взводов", 100: "льготы на образование",
    120: "стипендии на медицинское образование", 130: "прочие программы (администрирование и обеспечение)"}

COLUMNS = [  # year, status, document label, file key, column
    ("2026", "закон (Final Bill)", "JES (P.L. 119-75, разд. A)", "jes", "Final Bill"),
    ("2026", "запрос", "JES (P.L. 119-75, разд. A)", "jes", "Budget Request"),
    ("2026", "обязательное финансирование (Mandatory), справочно", "JES (P.L. 119-75, разд. A)", "jes", "Mandatory"),
    ("2027", "запрос", "H. Rept. 119-715", "hrpt", "Budget Request"),
    ("2027", "рекомендация комитета", "H. Rept. 119-715", "hrpt", "Committee Recommended"),
]


def pct(a, b):
    if not b:
        return ""
    return str((Decimal(a) * 100 / Decimal(b)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def fmt(d):
    """Decimal -> plain string without exponent and trailing zeros."""
    if d == d.to_integral_value():
        return str(int(d))
    return format(d.normalize(), "f")


def pages_of(rs):
    ps = sorted({int(r["стр_файла"]) for r in rs})
    pp = []
    for r in rs:
        if r["стр_печатная"] not in pp:
            pp.append(r["стр_печатная"])
    return ", ".join(map(str, ps)), ", ".join(pp)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(ROOT / "data/milpers"))
    a = ap.parse_args()
    rd = lambda n: list(csv.DictReader(open(os.path.join(a.dir, n), encoding="utf-8")))
    src = {"hrpt": rd("m1_elements_fy2027_request_hrpt119-715.csv"), "jes": rd("m1_elements_fy2026_enacted_jes.csv")}
    apx = rd("appendix_fy2027_milpers_lines.csv")
    intro = rd("appendix_fy2027_milpers_intro.csv")
    for k in src:
        for r in src[k]:
            r["v"] = int(r["значение_тыс_долл"])

    out = []
    for year, status, docname, key, col in COLUMNS:
        agg = {}  # active totals across services: (element, category) -> value
        for title, code, svc, comp, mc in ACCOUNTS:
            rs = [r for r in src[key] if r["счёт"] == title and r["столбец"] == col]
            if not rs:
                continue
            fname = rs[0]["файл"]
            lines = [r for r in rs if r["тип_строки"] == "m1_line"]
            t1 = [r for r in rs if r["тип_строки"] == "total_title_I"]
            T1 = t1[0]["v"] if t1 else None
            S = sum(r["v"] for r in lines)

            def emit(level, el, el_ru, el_en, cat, m1s, val, used, formula, note="", share=True):
                pf, pp = pages_of(used) if used else ("", "")
                out.append({"вид_ВС": svc, "компонент": comp, "счёт": title, "код_счёта": code, "год": year,
                            "статус": status, "документ": docname, "столбец_источника": col, "уровень": level,
                            "элемент": el_ru, "элемент_en": el_en, "код_элемента": el, "категория": cat,
                            "строки_M1": m1s, "значение_тыс_долл": val,
                            "итог_раздела_I_тыс_долл": T1 if (share and col != "Mandatory") else "",
                            "доля_в_итоге_раздела_I_проц": pct(val, T1) if (share and col != "Mandatory") else "",
                            "сумма_строк_M1_тыс_долл": S if (share and col != "Mandatory") else "",
                            "доля_в_сумме_строк_M1_проц": pct(val, S) if (share and col != "Mandatory") else "",
                            "файл": fname, "стр_файла": pf, "стр_печатная": pp, "формула": formula, "note": note})
                if comp == "регулярные" and col != "Mandatory":
                    agg.setdefault((level, el, el_ru, el_en, cat), []).append(val)

            if comp == "регулярные":
                for el, ru, en, cats in ELEMENTS_ACTIVE:
                    tot_used, tot_val = [], 0
                    for cat, nums in cats.items():
                        used = [r for r in lines if int(r["строка_M1"]) in nums]
                        if not used and col == "Mandatory":
                            continue
                        v = sum(r["v"] for r in used)
                        tot_used += used
                        tot_val += v
                        m1s = "+".join(r["строка_M1"] for r in used) if used else "—"
                        if len(cats) > 1:
                            emit("элемент по категориям", el, ru, en, cat, m1s, v, used,
                                 "Σ строк " + m1s if used else "строк нет",
                                 "" if used else "строк M-1 нет в таблице — записано 0")
                    if not tot_used and col == "Mandatory":
                        continue
                    m1s = "+".join(r["строка_M1"] for r in tot_used) if tot_used else "—"
                    emit("элемент", el, ru, en, "всего", m1s, tot_val, tot_used,
                         ("Σ строк " + m1s) if tot_used else "строк нет",
                         "" if tot_used else "строк M-1 нет в таблице — записано 0")
                for ba, ru, en, lo, hi in BA_ACTIVE:
                    used = [r for r in lines if lo <= int(r["строка_M1"]) <= hi]
                    if col == "Mandatory" and not used:
                        continue
                    m1s = "+".join(r["строка_M1"] for r in used) if used else "—"
                    emit("подстатья (сумма строк)", ba, ru, en, "всего", m1s, sum(r["v"] for r in used), used,
                         ("Σ строк " + m1s) if used else "строк нет",
                         "в таблицах H. Rept. 119-715 и JES рубрики и итоги подстатей не напечатаны; состав — по "
                         "рубрикам S. Rept. 119-52" + ("" if used else "; строк нет — записано 0"))
            else:
                for r in lines:
                    n = int(r["строка_M1"])
                    emit("элемент", "m1_" + r["строка_M1"], RESERVE_RU.get(n, r["название"]), r["название"], "всего",
                         r["строка_M1"], r["v"], [r], "строка " + r["строка_M1"])
            if col == "Mandatory":
                if lines:
                    emit("итог", "sum_mandatory", "сумма обязательного финансирования по счёту (вычислено)",
                         "Mandatory, sum of printed lines", "всего", "+".join(r["строка_M1"] for r in lines),
                         S, lines, "Σ напечатанных значений столбца Mandatory",
                         "в таблице итог столбца Mandatory не напечатан; в итог раздела I не входит", share=False)
                continue
            emit("итог", "sum_m1_lines", "сумма строк M-1 (до вычета возмещаемых и корректировок; вычислено)",
                 "Sum of M-1 lines", "всего", f"{len(lines)} строк", S, lines, "Σ всех строк M-1 (кроме 300)")
            for rt, el, ru, en in (("less_reimbursables", "less_reimbursables", "за вычетом возмещаемых",
                                    "Less Reimbursables"),
                                   ("undistributed_adjustment", "undistributed", "нераспределённая корректировка",
                                    "Undistributed Adjustment"),
                                   ("total_title_I", "total_title_I", "итог счёта (раздел I — ассигнование, без "
                                    "начислений TRICARE)", "Total, Title I")):
                used = [r for r in rs if r["тип_строки"] == rt]
                if used:
                    emit("корректировка" if rt != "total_title_I" else "итог", el, ru, en, "всего", "", used[0]["v"],
                         used, "как напечатано")
            hc = [r for r in rs if r["тип_строки"] == "health_care_contribution"]
            emit("справочно (вне раздела I)", "tricare_accrual",
                 "начисления на медицинское обеспечение военных пенсионеров (TRICARE; строки 300)",
                 "Health Care Contribution (TRICARE accrual)", "всего", "+".join("300" for _ in hc),
                 sum(r["v"] for r in hc), hc, "Σ строк 300 " + " + ".join(r["название"].split("CONTRIBUTION")[-1]
                                                                          .strip(" -—") for r in hc))
            ta = [r for r in rs if r["тип_строки"] == "total_account"]
            emit("справочно (вне раздела I)", "total_with_tricare", "итог с начислениями TRICARE", "Total", "всего",
                 "", ta[0]["v"], ta, "как напечатано",
                 "JES: в столбце Budget Request у КС итог 1 577 151 ≠ 1 496 608 + 38 000 + 43 000 = 1 577 608 "
                 "(ошибка источника)" if (key == "jes" and title.endswith("Space Force") and col == "Budget Request")
                 else "")
        # all active services (sum over the 5 Military Personnel accounts)
        if col != "Mandatory":
            s_all = sum(sum(v) for k, v in agg.items() if k[1] == "sum_m1_lines")
            t1_all = sum(sum(v) for k, v in agg.items() if k[1] == "total_title_I")
            for (level, el, ru, en, cat), vals in agg.items():
                if len(vals) != 5:
                    continue
                val = sum(vals)
                out.append({"вид_ВС": "всего (5 видов ВС)", "компонент": "регулярные",
                            "счёт": "5 счетов Military Personnel", "код_счёта": "", "год": year, "статус": status,
                            "документ": docname, "столбец_источника": col, "уровень": level, "элемент": ru,
                            "элемент_en": en, "код_элемента": el, "категория": cat, "строки_M1": "по видам ВС",
                            "значение_тыс_долл": val, "итог_раздела_I_тыс_долл": t1_all,
                            "доля_в_итоге_раздела_I_проц": pct(val, t1_all), "сумма_строк_M1_тыс_долл": s_all,
                            "доля_в_сумме_строк_M1_проц": pct(val, s_all), "файл": "", "стр_файла": "",
                            "стр_печатная": "", "формула": "Σ по 5 видам ВС (строки этого файла)", "note": ""})
    fields = ["вид_ВС", "компонент", "счёт", "код_счёта", "год", "статус", "документ", "столбец_источника", "уровень",
              "элемент", "элемент_en", "код_элемента", "категория", "строки_M1", "значение_тыс_долл",
              "итог_раздела_I_тыс_долл", "доля_в_итоге_раздела_I_проц", "сумма_строк_M1_тыс_долл",
              "доля_в_сумме_строк_M1_проц", "файл", "стр_файла", "стр_печатная", "формула", "note"]
    with open(os.path.join(a.dir, "m1_elements_po_vidam_vs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    # control: element rows (category 'всего') of an account sum to Σ lines
    bad = 0
    for year, status, docname, key, col in COLUMNS:
        if col == "Mandatory":
            continue
        for title, *_ in ACCOUNTS:
            el = [r for r in out if r["счёт"] == title and r["столбец_источника"] == col and r["год"] == year
                  and r["уровень"] == "элемент"]
            s = [r for r in out if r["счёт"] == title and r["столбец_источника"] == col and r["год"] == year
                 and r["код_элемента"] == "sum_m1_lines"]
            ba = [r for r in out if r["счёт"] == title and r["столбец_источника"] == col and r["год"] == year
                  and r["уровень"].startswith("подстатья")]
            if sum(r["значение_тыс_долл"] for r in el) != s[0]["значение_тыс_долл"]:
                bad += 1
                print("ELEMENT SUM MISMATCH", title, year, col)
            if ba and sum(r["значение_тыс_долл"] for r in ba) != s[0]["значение_тыс_долл"]:
                bad += 1
                print("BA SUM MISMATCH", title, year, col)
    print(f"m1_elements_po_vidam_vs.csv: {len(out)} rows; element/BA sum mismatches: {bad}")

    # ---------------- reconciliation with the Appendix ----------------
    def apx_val(code, line, year, schedule="Program and Financing"):
        xs = [r for r in apx if r["account_code"] == code and r["line"] == line and r["year"] == year
              and r["schedule"] == schedule]
        return xs[0] if xs else None

    def intro_val(group, label, year):
        xs = [r for r in intro if r["table"] == "tricare" and r["group"] == group and r["row_label"] == label
              and r["year"] == year]
        return xs[0] if xs else None

    sv = []

    EXPECT = ("итог раздела I (ассигнование счёта)", "начисления TRICARE (Σ строк 300)", "итог с начислениями TRICARE",
              "строка 300", "BA5 переезды (Σ строк 125–165)", "итог раздела I всех 11 счетов",
              "начисления TRICARE всех 11 счетов", "итог с начислениями TRICARE, 11 счетов")

    def add(title, code, svc, comp, year, what, m1val, m1addr, apx_row, apx_label, note="", tol_n=1):
        kind = ("должно совпадать" if what.startswith(EXPECT) and "0799" not in apx_label
                else "справочно (разные показатели)")
        if apx_row is None:
            sv.append({"счёт": title, "код_счёта": code, "вид_ВС": svc, "компонент": comp, "год": year,
                       "вид_сопоставления": kind,
                       "показатель": what, "значение_M1_тыс_долл": m1val, "адрес_M1": m1addr,
                       "строка_Приложения": apx_label, "значение_Приложения": "", "единица_Приложения": "",
                       "значение_Приложения_тыс_долл": "", "адрес_Приложения": "", "разница_тыс_долл": "",
                       "разница_проц": "", "допуск_тыс_долл": "", "ok": "", "note": note or "строки нет"})
            return
        unit = apx_row.get("unit", "")
        v = Decimal(apx_row["value"])
        if unit == "долл.":
            vt = v / 1000
            tol = Decimal(0)
        else:
            vt = v * 1000
            tol = Decimal(500) * tol_n
        diff = Decimal(m1val) - vt
        sv.append({"счёт": title, "код_счёта": code, "вид_ВС": svc, "компонент": comp, "год": year,
                   "вид_сопоставления": kind,
                   "показатель": what, "значение_M1_тыс_долл": m1val, "адрес_M1": m1addr,
                   "строка_Приложения": apx_label, "значение_Приложения": apx_row["value"],
                   "единица_Приложения": unit, "значение_Приложения_тыс_долл": fmt(vt),
                   "адрес_Приложения": f"{apx_row['file']}, с. {apx_row['page']} ({apx_row['printed_page']})",
                   "разница_тыс_долл": fmt(diff),
                   "разница_проц": pct(diff, vt) if vt else "", "допуск_тыс_долл": str(tol),
                   "ok": int(abs(diff) <= tol), "note": note})

    for title, code, svc, comp, mc in ACCOUNTS:
        for key, year, col, ystr in (("hrpt", "2027", "Budget Request", "2027"), ("jes", "2026", "Final Bill", "2026")):
            rs = [r for r in src[key] if r["счёт"] == title and r["столбец"] == col]
            doc = "H. Rept. 119-715" if key == "hrpt" else "JES"

            def addr(used):
                pf, pp = pages_of(used)
                return f"{doc}, {col}, с. {pf} ({pp})"
            t1 = [r for r in rs if r["тип_строки"] == "total_title_I"]
            lines = [r for r in rs if r["тип_строки"] == "m1_line"]
            hc = [r for r in rs if r["тип_строки"] == "health_care_contribution"]
            reimb = [r for r in rs if r["тип_строки"] == "less_reimbursables"]
            und = [r for r in rs if r["тип_строки"] == "undistributed_adjustment"]
            ta = [r for r in rs if r["тип_строки"] == "total_account"]
            if year == "2027":
                lang = [r for r in apx if r["account_code"] == code and r["line"] == "LANG.total"]
                add(title, code, svc, comp, year, "итог раздела I (ассигнование счёта)", t1[0]["v"], addr(t1),
                    lang[0] if lang else None, "текст ассигнования (appropriations language), долл.")
            add(title, code, svc, comp, year, "итог раздела I (ассигнование счёта)", t1[0]["v"], addr(t1),
                apx_val(code, "1100", ystr), f"P&F 1100 Appropriation, {ystr}")
            ir = intro_val(title, title, ystr)
            add(title, code, svc, comp, year, "итог раздела I (ассигнование счёта)", t1[0]["v"], addr(t1), ir,
                "вводная часть, таблица Military Personnel Totals with TRICARE Accrual Amounts, строка счёта")
            add(title, code, svc, comp, year, "начисления TRICARE (Σ строк 300)", sum(r["v"] for r in hc), addr(hc),
                apx_val(mc, "1100", ystr), f"счёт {mc}, P&F 1100, {ystr}")
            ir = intro_val(title, "Tricare accrual (permanent, indefinite authority)", ystr)
            add(title, code, svc, comp, year, "начисления TRICARE (Σ строк 300)", sum(r["v"] for r in hc), addr(hc),
                ir, "вводная часть, строка Tricare accrual (permanent, indefinite authority)")
            ir = intro_val(title, "Total, " + title, ystr)
            add(title, code, svc, comp, year, "итог с начислениями TRICARE", ta[0]["v"], addr(ta), ir,
                f"вводная часть, строка Total, {title}", "допуск 1 млн долл.: итог вводной части — сумма двух "
                "округлённых слагаемых (сноска «Totals may not add due to rounding»)", tol_n=2)
            if comp == "регулярные":
                for i, r in enumerate(hc):
                    ln = "0001" if "OFFICERS" in r["название"] else "0002"
                    add(title, code, svc, comp, year, f"строка 300 {r['название']}", r["v"], addr([r]),
                        apx_val(mc, ln, ystr), f"счёт {mc}, P&F {ln}, {ystr}")
            else:
                add(title, code, svc, comp, year, "строка 300 (резервный компонент)", hc[0]["v"], addr(hc),
                    apx_val(mc, "0001", ystr), f"счёт {mc}, P&F 0001, {ystr}")
            S = sum(r["v"] for r in lines)
            if reimb:
                add(title, code, svc, comp, year, "возмещаемые (− Less Reimbursables)", -reimb[0]["v"], addr(reimb),
                    apx_val(code, "0801", ystr), f"P&F 0801 Reimbursable program activity, {ystr}")
            add(title, code, svc, comp, year, "сумма строк M-1 (валовая программа)", S, addr(lines),
                apx_val(code, "0900", ystr), f"P&F 0900 Total new obligations, {ystr}",
                "обязательства «Приложения» — оценка; M-1 — ассигнование; сопоставление справочное")
            if comp == "регулярные":
                add(title, code, svc, comp, year, "итог раздела I (ассигнование счёта)", t1[0]["v"], addr(t1),
                    apx_val(code, "0799", ystr), f"P&F 0799 Total direct obligations, {ystr}",
                    "справочно: прямые обязательства «Приложения» против ассигнования")
            if comp == "регулярные":
                bas = {}
                for ba, ru, en, lo, hi in BA_ACTIVE:
                    used = [r for r in lines if lo <= int(r["строка_M1"]) <= hi]
                    bas[ba] = (sum(r["v"] for r in used), used)
                pa = {"BA1": "0001", "BA2": "0002", "BA3": "0003", "BA4": "0004", "BA5": "0005", "BA6": "0006"}
                for ba, ln in pa.items():
                    v, used = bas[ba]
                    if not used and apx_val(code, ln, ystr) is None:
                        continue
                    add(title, code, svc, comp, year, f"{ba} (Σ строк подстатьи)", v, addr(used) if used else "",
                        apx_val(code, ln, ystr), f"P&F {ln} (прямые обязательства по программной деятельности), "
                        f"{ystr}", "M-1 — валовая программа (с возмещаемыми); P&F 0001–0006 — прямые обязательства")
                v = bas["BA2"][0] + bas["BA4"][0]
                add(title, code, svc, comp, year, "BA2 + BA4 (Σ строк)", v, addr(bas["BA2"][1] + bas["BA4"][1]),
                    apx_val(code, "0002", ystr), f"P&F 0002, {ystr}",
                    "проверка гипотезы: в «Приложении» за 2027 г. питание рядового состава включено в 0002")
                if year == "2027":
                    pcs = [r for r in apx if r["account_code"] == code and r["line"] == "LANG.pcs_until_2028"]
                    add(title, code, svc, comp, year, "BA5 переезды (Σ строк 125–165)", bas["BA5"][0],
                        addr(bas["BA5"][1]), pcs[0] if pcs else None,
                        "текст ассигнования: сумма на переезды, доступная до 30.09.2028, долл.")
                    if code == "021-2010":
                        add(title, code, svc, comp, year, "BA5 переезды (Σ строк 125–165)", bas["BA5"][0],
                            addr(bas["BA5"][1]), apx_val(code, "0004", ystr), "P&F 0004 (у СВ за 2027 г. в строке "
                            "0004 «Subsistence» напечатана сумма PCS)", "")
            else:
                add(title, code, svc, comp, year, "BA1 (Σ всех строк M-1)", S, addr(lines),
                    apx_val(code, "0001", ystr), f"P&F 0001 Reserve component training and support, {ystr}",
                    "M-1 — валовая программа; P&F 0001 — прямые обязательства")
            if key == "jes":
                man = [r for r in src[key] if r["счёт"] == title and r["столбец"] == "Mandatory"]
                if man:
                    add(title, code, svc, comp, year, "Mandatory (Σ напечатанных значений)", sum(r["v"] for r in man),
                        addr(man), apx_val(code, "1200", ystr), f"P&F 1200 Appropriation (mandatory), {ystr}",
                        "справочно; в «Приложении» за 2026 г. строка 1200 — прочерк")
                    add(title, code, svc, comp, year, "Mandatory (Σ напечатанных значений)", sum(r["v"] for r in man),
                        addr(man), apx_val(code, "1200", "2025"), "P&F 1200 Appropriation (mandatory), 2025",
                        "справочно: обязательное ассигнование 2025 фин. г. (TAS 2025/2029 по File B)")
    # all 11 accounts
    for key, year, col in (("hrpt", "2027", "Budget Request"), ("jes", "2026", "Final Bill")):
        rs = [r for r in src[key] if r["столбец"] == col]
        doc = "H. Rept. 119-715" if key == "hrpt" else "JES"
        for what, rt, label, tn in (("итог раздела I всех 11 счетов", "total_title_I",
                                     "Total, Appropriated Military Personnel Accounts", 11),
                                    ("начисления TRICARE всех 11 счетов", "health_care_contribution",
                                     "Total, Permanent, Indefinite Authority", 11),
                                    ("итог с начислениями TRICARE, 11 счетов", "total_account",
                                     "Total, Military Personnel", 22)):
            used = [r for r in rs if r["тип_строки"] == rt]
            pf, pp = pages_of(used)
            add("все 11 счетов", "", "всего", "все компоненты", year, what, sum(r["v"] for r in used),
                f"{doc}, {col}, Σ по таблицам счетов, с. {pf}", intro_val("Total", label, year),
                f"вводная часть, строка {label}", f"допуск {tn}×0,5 млн долл. (сумма округлённых строк)", tol_n=tn)
    sfields = ["счёт", "код_счёта", "вид_ВС", "компонент", "год", "вид_сопоставления", "показатель", "значение_M1_тыс_долл", "адрес_M1",
               "строка_Приложения", "значение_Приложения", "единица_Приложения", "значение_Приложения_тыс_долл",
               "адрес_Приложения", "разница_тыс_долл", "разница_проц", "допуск_тыс_долл", "ok", "note"]
    with open(os.path.join(a.dir, "m1_sverka_appendix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sfields)
        w.writeheader()
        w.writerows(sv)
    ex = [r for r in sv if r["вид_сопоставления"] == "должно совпадать"]
    print(f"m1_sverka_appendix.csv: {len(sv)} rows; must-match {len(ex)}: ok {sum(1 for r in ex if r['ok'] == 1)}, "
          f"not ok {sum(1 for r in ex if r['ok'] == 0)}")
    for r in ex:
        if r["ok"] == 0:
            print("  DIFF", r["код_счёта"], r["год"], r["показатель"], r["значение_M1_тыс_долл"],
                  r["строка_Приложения"], r["значение_Приложения_тыс_долл"], r["разница_тыс_долл"])


if __name__ == "__main__":
    main()
