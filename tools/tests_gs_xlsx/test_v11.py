"""Положительные тесты книги docs/methodology/svodnaya_tablica_gs_po_vidam_vs_v1.1.xlsx (табл. 3 методики «по видам ВС»,
ред. 1.1). Книга пересчитывается в LibreOffice без интерфейса.

П1. Лист «2025 фин. г.»: нет ошибок формул; все ячейки табл. 3 = табл. 3 в md (data/reconciliation/
    svodnaya_tablica_gs_vs_fy2025_v1.1.md); суммы по счетам = расчётной таблице до 1e-6 (численность, File B, план 2025–
    2027, E2); сверки 4 и 5 по счетам = разделам С4 и С5; итог контроля «пройден»; предупреждения К10–К12 = 1 / 15 / 1 и 8.
П2. Лист «Шаблон», заполненный из наборов data/ и сырой выгрузки File B независимым загрузчиком (tdata.fill_template):
    табл. 3 = md; итог контроля «пройден» — книга воспроизводит расчёт без расчётной таблицы.
П3. Годы — параметр: шаблон с t = 2026 — подписи строк 18–21.5 и заголовок листа переходят на 2027–2028 фин. гг.
П4. Округление арифметическое (как civcalc.r, ROUND_HALF_UP): в пустом шаблоне один счёт с N = 1000 — стр. 13 при
    File B = 152,25 млн долл. даёт 152,3; стр. 20.1 при плане −1,25 % даёт −1,3; стр. 14.2 при 0,05 млрд долл. — 0,1.
П5. Пустой шаблон: итог контроля «нет данных», ошибок формул нет, табл. 3 — только «—», «Б», «…».

Запуск (из корня проекта): python3 -I tools/tests_gs_xlsx/test_v11.py [--book <книга.xlsx>] [--keep <каталог>]
Код возврата: 0 — все тесты пройдены; 1 — нет.
"""
import argparse
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import load_workbook  # noqa: E402
from tdata import (BOOK, SERV, SHEET, TPL, expected, fill_template, formula_errors, locate, md_num, md_table,  # noqa: E402
                   r1, recalc)

D = Decimal
FAIL = []


def check(name, ok, detail=""):
    print(("ОК   " if ok else "СБОЙ ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAIL.append(name)


def cell_str(v):
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        return r1(v)
    return v


def cmp_t3(ws, loc, md, name):
    bad = []
    for n, cells in md.items():
        r = loc["t3"].get(n)
        if r is None:
            bad.append((n, "нет строки"))
            continue
        for j, s in enumerate(SERV):
            got = cell_str(ws.cell(r, 4 + j).value)
            exp = md_num(cells[j])
            if isinstance(got, Decimal) and isinstance(exp, Decimal):
                if got != exp:
                    bad.append((n, s, str(got), cells[j]))
            elif str(got) != str(exp):
                bad.append((n, s, got, cells[j]))
    extra = set(loc["t3"]) - set(md)
    check(f"{name}: табл. 3 = md ({len(md)} строк × 7 столбцов)", not bad and not extra, f"{bad[:8]} лишние: {extra}")


AGG = {  # ключ суммы по счетам → id расчётной таблицы ({s}) и множитель
    "σ:N": ("А2.{s}.2025.T12", 1), "σ:Nf": ("А2.{s}.2025.FUNDS", 1), "σ:N3": ("А2.{s}.2025.3001", 1),
    "σ:N1": ("А2.{s}.2026.T12", 1), "σ:N2": ("А2.{s}.2027.T12", 1), "σ:F": ("Б1.{s}.ALL.DR", 1),
    "σ:Ff": ("Б1.{s}.FUNDS.DR", 1), "σ:FD": ("Б1.{s}.ALL.D", 1), "σ:Fexp": ("Б5.{s}.ALL.exp", 1),
    "σ:P0": ("В1.{s}.2025.TOT", 1), "σ:P1": ("В1.{s}.2026.TOT", 1), "σ:P2": ("В1.{s}.2027.TOT", 1),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--book", default=str(BOOK))
    ap.add_argument("--keep", default=None, help="каталог для пересчитанных копий (по умолчанию — временный)")
    a = ap.parse_args()
    work = Path(a.keep or tempfile.mkdtemp(prefix="gs_xlsx_"))
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    md = md_table()
    X = expected()

    # --- подготовка копий: П1 — как есть; П2 — шаблон из наборов; П3 — t = 2026; П4 — округление; П5 — пустой шаблон
    wb = load_workbook(a.book)
    fill_template(wb[TPL])
    wb.save(src / "p2.xlsx")
    wb = load_workbook(src / "p2.xlsx")
    loc = locate(wb[TPL])
    wb[TPL].cell(loc["key"]["п:t"], 4).value = 2026
    wb.save(src / "p3.xlsx")
    wb = load_workbook(a.book)
    ws = wb[TPL]
    loc = locate(ws)
    C = loc["acc_cols"]
    r = loc["acc0"]
    for h, v in (("Счёт (097-4930 — по подсчёту)", "999-0001"), ("Вид ВС (СВ, ВМС, ВВС, ОМО)", "СВ"), ("Статья", "Прочие"),
                 ("1001, t", 1000), ("Классы 11.1–13.0, t, млн долл.¹", 1000), ("Классы, t + 1¹", 987.5),
                 ("File B: классы 11.1–13.0, D + R, млн долл.", 152.25), ("в т. ч. истекшие счета", 50)):
        ws.cell(r, C[h]).value = v
    ws.cell(loc["key"]["п:t"], 4).value = 2025
    wb.save(src / "p4.xlsx")
    wb = load_workbook(a.book)
    wb.save(src / "p5.xlsx")
    import shutil
    shutil.copy(a.book, src / "p1.xlsx")
    outs = recalc([src / f"p{i}.xlsx" for i in range(1, 6)], work / "rc")
    R = {i + 1: load_workbook(o, data_only=True) for i, o in enumerate(outs)}

    # --- П1
    wb = R[1]
    errs = formula_errors(wb)
    check("П1: ошибок формул нет", not errs, str(errs[:5]))
    ws = wb[SHEET]
    loc = locate(ws)
    cmp_t3(ws, loc, md, "П1")
    bad = []
    for k, (id_, m) in AGG.items():
        for j, s in enumerate(SERV):
            idf = id_.format(s=s)
            if idf not in X:
                continue
            got = ws.cell(loc["key"][k], 4 + j).value
            if got is None or abs(D(str(got)) - X[idf] * m) > D("0.000001"):
                bad.append((k, s, got, X[idf]))
    e2 = ws.cell(loc["key"]["в1:E2"], 5).value
    if abs(D(str(e2)) - X["В1.ВМС.2025.E2"]) > D("0.000001"):
        bad.append(("E2", e2, X["В1.ВМС.2025.E2"]))
    check(f"П1: суммы по счетам и E2 = расчётной таблице (до 1e-6; {len(AGG)} показателей × виды ВС)", not bad, str(bad[:6]))
    C = loc["acc_cols"]
    bad, n4, n5 = [], 0, 0
    r = loc["acc0"]
    while ws.cell(r, C["Счёт (097-4930 — по подсчёту)"]).value:
        acc = ws.cell(r, C["Счёт (097-4930 — по подсчёту)"]).value
        c = ws.cell(r, C["Стоимость содержания, тыс. долл. (сверка 4)"]).value
        if f"С4.{acc}.c" in X:
            n4 += 1
            if c in (None, "") or abs(D(str(c)) - X[f"С4.{acc}.c"]) > D("0.00001"):
                bad.append(("С4", acc, c, X[f"С4.{acc}.c"]))
        d5 = ws.cell(r, C["Сверка 5: File B − 99.9, млн долл."]).value
        if f"С5.{acc}.d" in X:
            n5 += 1
            if d5 in (None, "") or abs(D(str(d5)) - X[f"С5.{acc}.d"]) > D("0.000001"):
                bad.append(("С5", acc, d5, X[f"С5.{acc}.d"]))
        r += 1
    check(f"П1: сверка 4 ({n4} счетов) и сверка 5 ({n5} счетов) по счетам = разделам С4, С5", not bad and n4 == 35 and n5 == 37,
          str(bad[:6]))
    res = ws.cell(loc["res"], 4).value
    warn = {k: [ws.cell(loc["ctl"][k], c).value for c in (4, 5)] for k in ("К10", "К11", "К12")}
    check("П1: итог контроля «пройден»", res == "пройден", str(res))
    check("П1: предупреждения К10 = 1 (КС), К11 = 15, К12 = 1 и 8",
          warn["К10"][0] == 1 and warn["К11"][0] == 15 and warn["К12"] == [1, 8], str(warn))

    # --- П2
    wb = R[2]
    errs = formula_errors(wb)
    check("П2: ошибок формул нет", not errs, str(errs[:5]))
    ws = wb[TPL]
    loc = locate(ws)
    cmp_t3(ws, loc, md, "П2 (шаблон из наборов)")
    res = ws.cell(loc["res"], 4).value
    check("П2: итог контроля «пройден»", res == "пройден",
          f"{res}; " + str({k: [ws.cell(r_, c).value for c in (4, 5, 6)] for k, r_ in loc["ctl"].items()}))

    # --- П3
    ws = R[3][TPL]
    loc = locate(ws)
    l18, l212, l191 = (ws.cell(loc["t3"][n], 2).value for n in ("18", "21.2", "19.1"))
    ttl = ws.cell(1, 1).value
    ok = ("2027 фин. г." in l18 and "2027 фин. г." in l212 and "2026 фин. г." in l191 and "факт 2026 фин. г., план 2027 и 2028"
          in ttl)
    check("П3: t = 2026 — подписи строк и заголовок переходят на 2026–2028 фин. гг.", ok, f"{l18} | {l212} | {l191} | {ttl}")

    # --- П4
    ws = R[4][TPL]
    loc = locate(ws)
    g = {n: ws.cell(loc["t3"][n], 4).value for n in ("13", "14.2", "20.1", "13.1")}
    check("П4: ROUND арифметический: 152,25 → 152,3; 0,05 → 0,1; −1,25 → −1,3; 102,25 → 102,3",
          g["13"] == 152.3 and g["14.2"] == 0.1 and g["20.1"] == -1.3 and g["13.1"] == 102.3, str(g))

    # --- П5
    wb = R[5]
    ws = wb[TPL]
    loc = locate(ws)
    vals = {ws.cell(r_, c).value for r_ in loc["t3"].values() for c in range(4, 11)}
    check("П5: пустой шаблон — «нет данных», в табл. 3 только «—», «Б», «…»",
          ws.cell(loc["res"], 4).value == "нет данных" and vals <= {"—", "Б", "…"} and not formula_errors(wb),
          f"{ws.cell(loc['res'], 4).value}; {vals}")

    print(f"\nкопии: {work}")
    print("ИТОГ: " + ("все тесты пройдены" if not FAIL else f"не пройдены: {FAIL}"))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
