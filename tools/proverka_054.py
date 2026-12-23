"""Независимая перепроверка состава подфункции 054 «Оборонная деятельность вне МО» (Defense-related
activities) по «Общедоступной базе данных бюджета» (Public Budget Database) к бюджету на 2027 фин. г.

Скрипт написан отдельно от tools/funkcii_054.py: столбцы находятся по заголовкам строки 1, а не
по буквам, группировка — по названиям ведомств и счетов. Итоги сверяются с «Историческими
таблицами» (Historical Tables) 3.2 и 5.1 (строка «054»).

Запуск (входные файлы — недоверенные загрузки, только чтение):
    python3 -I tools/proverka_054.py sources/funkcii/budauth_fy2027.xlsx \
        sources/funkcii/outlays_fy2027.xlsx sources/milpers/OMB_Historical_Tables_FY2027_Table3-2.xlsx \
        sources/milpers/OMB_Historical_Tables_FY2027_Table5-1.xlsx data/funkcii/proverka_054_v1.csv
Значения базы — тыс. долл.; на выходе — млн долл. (точно) и млрд долл. (1 знак, ROUND_HALF_UP).
"""
import csv
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

import openpyxl

YEARS = ["2025", "2026", "2027"]


def r1(x):
    return Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def load(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    it = ws.iter_rows(values_only=True)
    head = [str(h).strip() if h is not None else "" for h in next(it)]
    col = {h: i for i, h in enumerate(head) if h}
    rows = []
    for n, r in enumerate(it, start=2):
        sub = r[col["Subfunction Code"]]
        rows.append((n, r, str(sub).strip().zfill(3) if sub is not None else ""))
    return col, rows


def num(v):
    if v is None or v == "":
        return Decimal(0)
    return Decimal(str(v).replace(",", ""))


def group(row, col):
    ag = row[col["Agency Name"]]
    bu = row[col["Bureau Name"]]
    acc = str(row[col["Account Code"]])
    name = row[col["Account Name"]] or ""
    if ag == "Department of Justice":
        if bu == "Federal Bureau of Investigation":
            return "Минюст: ФБР"
        if "Radiation" in name:
            return "Минюст: компенсации пострадавшим от радиации (RECA)"
        return "Минюст: прочие счета"
    if ag == "Department of Homeland Security":
        return "Минвнутрбез"
    if ag == "Intelligence Community Management Account":
        return "Счёт управления разведывательным сообществом"
    if ag == "Central Intelligence Agency":
        return "Фонд пенсий ЦРУ"
    if ag == "Department of Transportation":
        return "Минтранс: MARAD"
    if ag == "Department of Commerce":
        return "Минторг: BIS"
    if ag == "Other Defense--Civil Programs" and acc in ("0040", "809730", "0850", "547230"):
        return "Платежи в фонды военных пенсий и медобеспечения (взаимно погашаются)"
    return "Прочие: " + str(ag)


def main(ba_p, ou_p, h32_p, h51_p, out_p):
    out = []
    totals = {}
    for kind, p in (("BA", ba_p), ("OUT", ou_p)):
        col, rows = load(p)
        g = defaultdict(lambda: defaultdict(Decimal))
        fbi = defaultdict(lambda: defaultdict(Decimal))
        for n, r, sub in rows:
            ag, bu, acc = r[col["Agency Name"]], r[col["Bureau Name"]], str(r[col["Account Code"]])
            if bu == "Federal Bureau of Investigation" and acc == "0200":
                key = sub + " " + str(r[col["BEA Category"]])
                for y in YEARS:
                    fbi[key][y] += num(r[col[y]])
            if sub != "054":
                continue
            k = group(r, col)
            for y in YEARS:
                g[k][y] += num(r[col[y]])
        tot = {y: sum(g[k][y] for k in g) for y in YEARS}
        totals[kind] = tot
        for k in sorted(g, key=lambda k: -g[k]["2027"]):
            out.append([kind, k] + [g[k][y] / 1000 for y in YEARS] + [r1(g[k][y] / 1000 / 1000) for y in YEARS]
                       + [r1(g[k][y] / tot[y] * 100) if tot[y] else "" for y in YEARS])
        out.append([kind, "ИТОГО 054"] + [tot[y] / 1000 for y in YEARS] + [r1(tot[y] / 1000 / 1000) for y in YEARS]
                   + ["100.0"] * 3)
        for k in sorted(fbi):
            out.append([kind, "ФБР 015-0200, подфункция " + k] + [fbi[k][y] / 1000 for y in YEARS] + [""] * 6)
    # сверка с Historical Tables: строка, где в первом столбце «054 Defense-related activities»
    for kind, p, nm in (("OUT", h32_p, "табл. 3.2"), ("BA", h51_p, "табл. 5.1")):
        ws = openpyxl.load_workbook(p, data_only=True).active  # не read_only: в файле неверные размеры листа
        hdr = None
        for n, r in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = [str(v).strip() if v is not None else "" for v in r]
            if hdr is None and "2025" in vals and "2027 estimate" in vals:
                hdr = vals
            if (vals and vals[0].startswith(("051 Subtotal", "053", "054", "Total, National Defense")) and hdr
                    and isinstance(r[hdr.index("2025")], (int, float))):
                for y in YEARS:
                    i = hdr.index(y if y == "2025" else y + " estimate")
                    out.append([kind, f"Historical Tables, {nm}, строка {n}: {vals[0]}, {y}", "", "", "", "", "", "",
                                f"{Decimal(str(r[i]))}", "", ""])
            if vals and vals[0].startswith("054"):
                for y in YEARS:
                    lab = y if y == "2025" else y + " estimate"
                    i = hdr.index(lab)
                    v = Decimal(str(r[i]))
                    diff = totals[kind][y] / 1000 - v
                    out.append([kind, f"Historical Tables, {nm}, строка {n}, {y}", "", "", "", "", "", "",
                                f"{v}", "разница с базой: " + str(diff), ""])
    with open(out_p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["показатель", "группа"] + [f"млн_{y}" for y in YEARS] + [f"млрд_{y}" for y in YEARS]
                   + [f"доля_{y}_%" for y in YEARS])
        w.writerows(out)
    for r in out:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main(*sys.argv[1:6])
