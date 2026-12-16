"""Сверка таблиц 4–10 ред. 1.1: data/milpers/dd_tablicy_po_vidam_vs_v1.1.md ↔ листы книги
docs/methodology/dd_tablicy_po_vidam_vs_v1.1.xlsx (номера и названия строк, заголовки столбцов, значения, округлённые
как в md, — арифметически, ROUND_HALF_UP). С ключом --metodika <файл.md> дополнительно сравниваются строки таблиц 4–10
текста методики с md-таблицами скрипта.

Запуск (из корня проекта): python3 -I tools/tests_dd_xlsx/cmp_tables.py [--book <книга.xlsx>] [--md <таблицы.md>]
                                                                   [--metodika <методика.md>]
Код возврата: 0 — расхождений нет; 1 — есть.
"""
import argparse
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import load_workbook  # noqa: E402
from tdata import BOOK, MD  # noqa: E402

SHEETS = ["СВ", "ВМС", "МП", "ВВС", "КС", "Резервы и НГ", "Сводная"]


def tables(text):
    out = []
    for m in re.finditer(r"Table: (Таблица \d+) — (.*?)\n\n((?:\|.*\n)+)", text):
        rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in m.group(3).strip().split("\n")]
        out.append((m.group(1), m.group(2), rows[0], rows[2:]))
    return out


def num(s):
    s = s.replace(" ", "").replace(" ", "").replace(" ", "").replace(",", ".").replace("−", "-")
    try:
        return Decimal(s)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--book", default=str(BOOK))
    ap.add_argument("--md", default=str(MD))
    ap.add_argument("--metodika", default=None)
    a = ap.parse_args()
    tab = tables(Path(a.md).read_text(encoding="utf-8"))
    names = [t[0] for t in tab]
    exp_names = [f"Таблица {i}" for i in range(4, 11)]
    bad = 0
    if names != exp_names:
        print("номера таблиц в md:", names)
        bad += 1
    if a.metodika:
        met = {t[0]: t for t in tables(Path(a.metodika).read_text(encoding="utf-8"))}
        nerr = 0
        for t in tab:
            m = met.get(t[0])
            if m is None:
                print("в методике нет", t[0])
                nerr += 1
                continue
            if m[2] != t[2]:
                print("заголовок ≠", t[0])
                nerr += 1
            for x, y in zip(m[3], t[3]):
                if x != y:
                    nerr += 1
                    print("методика ≠ md", t[0], x[:3], "|", y[:3])
            if len(m[3]) != len(t[3]):
                nerr += 1
                print("число строк", t[0], len(m[3]), len(t[3]))
        print("таблицы методики ↔ md: расхождений", nerr)
        bad += nerr
    wb = load_workbook(a.book)
    tot = 0
    for (tn, _, head, rows), sh in zip(tab, SHEETS):
        ws = wb[sh]
        hrow = 3 if sh == "Резервы и НГ" else 4
        # заголовки столбцов в md сокращены («Офиц.», «Изм., %»), в книге — полные и есть столбец «Строки расчётной
        # таблицы»: сравниваются первые два столбца и число столбцов
        xh = [str(ws.cell(hrow, j).value or "") for j in range(1, ws.max_column + 1)]
        xh = xh[:max(i for i, h in enumerate(xh, 1) if h)]
        if xh[:2] != head[:2] or not (len(xh) == len(head) or (len(xh) == len(head) + 1 and xh[-1].startswith("Строк"))):
            print("заголовок", sh, xh, "|", head)
            bad += 1
        xr = list(ws.iter_rows(min_row=hrow + 1, values_only=True))
        if len([r for r in xr if any(v is not None for v in r)]) < len(rows):
            print("строк в листе меньше, чем в md:", sh)
            bad += 1
        nb = 0
        for i, row in enumerate(rows):
            xrow = xr[i]
            if str(xrow[0] or "") != row[0]:
                print("№", sh, i, xrow[0], row[0])
                nb += 1
            if (xrow[1] or "").replace("**", "") != row[1].replace("**", ""):
                print("название", sh, row[0], "|", (xrow[1] or "")[:60], "|", row[1][:60])
                nb += 1
            for j, cell in enumerate(row[2:]):
                x = xrow[2 + j]
                v = num(cell)
                tot += 1
                if v is None:
                    if cell in ("—", "") and x not in (None, 0, 0.0, "—", ""):
                        print("прочерк ≠ значение", sh, row[0], head[2 + j], cell, x)
                        nb += 1
                    continue
                if not isinstance(x, (int, float)):
                    print("значение ≠ пусто", sh, row[0], head[2 + j], cell, x)
                    nb += 1
                    continue
                q = Decimal(1).scaleb(-(len(cell.split(",")[1]) if "," in cell else 0))
                if Decimal(str(x)).quantize(q, ROUND_HALF_UP) != v:
                    print("значение", sh, row[0], head[2 + j], "md:", cell, "xlsx:", x)
                    nb += 1
        print(f"{tn} ↔ лист «{sh}»: строк {len(rows)}, расхождений {nb}")
        bad += nb
    print(f"ячеек со значениями: {tot}; ИТОГ: {'расхождений нет' if not bad else f'расхождений {bad}'}")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
