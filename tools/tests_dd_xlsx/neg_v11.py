"""Отрицательные тесты листа «Шаблон» (ред. 1.1): заполнить шаблон из наборов (как test_v11.py), внести типовую ошибку
ввода или отклонение от норматива, пересчитать в LibreOffice и проверить, что сработали нужные проверки.

Ошибки ввода (база — ВМС: есть строка 121, курсанты, корректировка Конгресса в t): должны давать итог «ЕСТЬ ОШИБКИ»
и ненулевые значения ожидаемых проверок К1–К7. Нормативные отклонения (база — СВ: все нормативы в допуске) — итог
К1–К7 «пройден», «Итог Н» — «ОТКЛОНЕНИЕ», ненулевая ожидаемая проверка К8–К11.

Запуск (из корня проекта): python3 -I tools/tests_dd_xlsx/neg_v11.py [--book <книга.xlsx>] [--keep <каталог>]
Код возврата: 0 — все случаи дали ожидаемый результат; 1 — нет.
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import load_workbook  # noqa: E402
from tdata import BOOK, recalc  # noqa: E402
from test_v11 import NOT_OK, fill, locate  # noqa: E402

KC = ((3, "оф"), (4, "рс"), (5, "t+1"), (6, "t"), (7, "t−1"), (10, "оф t"), (11, "рс t"))


def cases(loc):
    L = loc["lines"]
    sp1, sp6 = loc["spare"][0][0], loc["spare"][-1][0]
    # (название, база, правки [(строка, столбец, действие)], ожидаемые К, итог К1–К7, итог Н; None — не проверяется)
    # действие: None — очистить; "abs" — убрать минус; "plus_cad" — прибавить курсантов; ("add", x) — прибавить x;
    # ("mul", k) — умножить; ("addcell", строка, k) — прибавить k × значение другой ячейки того же столбца; число — записать
    return [
        ("t+1: пропущена стр. 121", "ВМС", [(L[121], 5, None)], {"К1", "К2"}, "ЕСТЬ ОШИБКИ", None),
        ("t: пропущена стр. 121", "ВМС", [(L[121], 6, None)], {"К1", "К2"}, "ЕСТЬ ОШИБКИ", None),
        ("t+1: пропущена стр. 300 офицеров (τ офицеров = 0 — срабатывает и К11)", "ВМС", [(loc["hc_оф"], 5, None)],
         {"К2", "К11"}, "ЕСТЬ ОШИБКИ", None),
        ("t: пропущена стр. 300 рядового состава", "ВМС", [(loc["hc_рс"], 6, None)], {"К2"}, "ЕСТЬ ОШИБКИ", None),
        ("t: возмещаемые со знаком плюс", "ВМС", [(loc["reimb"], 6, "abs")], {"К1", "К2", "К5"}, "ЕСТЬ ОШИБКИ", None),
        ("t+1: возмещаемые со знаком плюс", "ВМС", [(loc["reimb"], 5, "abs")], {"К1", "К2", "К5"}, "ЕСТЬ ОШИБКИ", None),
        ("t: пропущена корректировка Конгресса (K)", "ВМС", [(loc["undist"], 6, None)], {"К1", "К2"}, "ЕСТЬ ОШИБКИ",
         None),
        ("t+1: курсанты включены в рядовой состав", "ВМС", [(loc["es_рс"], 5, "plus_cad")], {"К4"}, "ЕСТЬ ОШИБКИ", None),
        ("t−1: пропущены курсанты", "ВМС", [(loc["es_кур"], 7, None)], {"К4"}, "ЕСТЬ ОШИБКИ", None),
        ("новая строка 12 (вне табл. 3) в запасной строке подстатьи 1, итог раздела I исправлен", "ВМС",
         [(sp1, 1, 12), (sp1, 5, 1000), (loc["t1p"], 5, ("add", 1000)), (loc["totp"], 5, ("add", 1000))],
         {"К3"}, "ЕСТЬ ОШИБКИ", None),
        ("новая строка 212 в запасной строке подстатьи 6 (относится к R автоматически), итоги исправлены", "ВМС",
         [(sp6, 1, 212), (sp6, 5, 1000), (loc["t1p"], 5, ("add", 1000)), (loc["totp"], 5, ("add", 1000))],
         set(), "пройден", None),
        ("норматив: соц. страхование офицеров t+1 × 1,1 (итоги исправлены)", "СВ",
         [(L[55], 5, ("mul_fix", 1.1))], {"К8"}, "пройден", NOT_OK),
        ("норматив: TSP рядового состава t = 6 % оклада (итоги исправлены)", "СВ",
         [(L[66], 6, ("set_pct", L[60], 0.06))], {"К10"}, "пройден", NOT_OK),
        ("норматив: пенсионный фонд офицеров t+1 × 1,02 (итоги исправлены)", "СВ",
         [(L[10], 5, ("mul_fix", 1.02))], {"К9"}, "пройден", NOT_OK),
        ("норматив: TRICARE офицеров t+1 × 1,2 (итог счёта исправлен)", "СВ",
         [(loc["hc_оф"], 5, ("mul_tot", 1.2))], {"К11"}, "пройден", NOT_OK),
    ]


def apply(ws, loc, r, c, how):
    cell = ws.cell(r, c)
    if how is None:
        cell.value = None
    elif how == "abs":
        cell.value = abs(cell.value)
    elif how == "plus_cad":
        cell.value = cell.value + ws.cell(loc["es_кур"], c).value
    elif isinstance(how, tuple) and how[0] == "add":
        cell.value = cell.value + how[1]
    elif isinstance(how, tuple) and how[0] in ("mul_fix", "set_pct", "mul_tot"):
        old = cell.value
        new = round(old * how[1]) if how[0] != "set_pct" else round(ws.cell(how[1], c).value * how[2])
        cell.value = new
        # строки раздела I меняют итог раздела I и итог счёта; строки 300 — только итог счёта
        fix = ("totp",) if how[0] == "mul_tot" else ("t1p", "totp")
        for key in fix:
            ws.cell(loc[key], c).value += new - old
    else:
        cell.value = how


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--book", default=str(BOOK))
    ap.add_argument("--keep", default=None)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="tests_dd_xlsx_neg_") as tmp:
        work = Path(a.keep) if a.keep else Path(tmp)
        work.mkdir(parents=True, exist_ok=True)
        base = {}
        for g in ("ВМС", "СВ"):
            wb = load_workbook(a.book)
            loc = locate(wb["Шаблон"])
            fill(wb["Шаблон"], loc, g)
            base[g] = work / f"base_{g}.xlsx"
            wb.save(base[g])
        ok_all = True
        for i, (name, g, edits, exp_k, exp_res, exp_n) in enumerate(cases(loc), 1):
            wb = load_workbook(base[g])
            ws = wb["Шаблон"]
            for r, c, how in edits:
                apply(ws, loc, r, c, how)
            p = work / f"neg_{i:02d}.xlsx"
            wb.save(p)
            o = load_workbook(recalc(p, work / f"lo_neg_{i:02d}"), data_only=True)["Шаблон"]
            K = loc["K"]
            nz, fired = [], set()
            for no in ("К1", "К2", "К3", "К4", "К5", "К6", "К7", "К8", "К9", "К10", "К11"):
                for col, cn in KC:
                    v = o.cell(K[no], col).value
                    lim = 0.5 if no in ("К1", "К2", "К3", "К4", "К5", "К6", "К7") else 1e-9
                    if isinstance(v, (int, float)) and abs(v) >= lim:
                        nz.append(f"{no}[{cn}]={v:,.3f}" if no in ("К8", "К9", "К10", "К11") else f"{no}[{cn}]={v:,.0f}")
                        fired.add(no)
            res, resn = o.cell(K["Итог"], 5).value, o.cell(K["Итог Н"], 5).value
            fired_k = {x for x in fired if x in ("К1", "К2", "К3", "К4", "К5", "К6", "К7")}
            fired_n = fired - fired_k
            ok = res == exp_res and exp_k <= fired and "К6" not in fired and "К7" not in fired
            if exp_n is not None:
                ok &= resn == exp_n and fired_n == exp_k
            else:
                # у ВМС К9 (2027) срабатывает и без ошибки (АН.11 расчётной таблицы); прочие нормативные — только ожидаемые
                ok &= (fired_n - {"К9"} if g == "ВМС" else fired_n) <= exp_k
            ok_all &= ok
            print(f"{'OK    ' if ok else 'ОШИБКА'} {i:2d}. [{g}] {name}: итог «{res}», нормативы «{resn}»; "
                  f"{', '.join(nz) or 'все 0'}")
    print("ИТОГ:", "все случаи дали ожидаемый результат" if ok_all else "ЕСТЬ НЕОЖИДАННЫЕ РЕЗУЛЬТАТЫ")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
