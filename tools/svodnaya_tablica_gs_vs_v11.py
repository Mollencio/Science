#!/usr/bin/env python3
"""Сводная таблица по гражданским служащим МО США по видам ВС — редакция 1.1 (табл. 3 методики и рабочая книга Excel).

Ред. 1 (tools/svodnaya_tablica_gs_vs.py → svodnaya_tablica_gs_vs_fy2025.md, svodnaya_tablica_gs_po_vidam_vs.xlsx) не изменяется.

Читает:
  data/reconciliation/po_vidam_vs_fy2025_v1.1.csv — расчётная таблица ред. 1.1 (python3 -I tools/po_vidam_vs.py --red 1.1);
  data/reconciliation/po_vidam_vs_fy2025_v1.1_scheta.csv — исходные данные по счетам (ввод 2 книги; тот же запуск).
Пишет:
  data/reconciliation/svodnaya_tablica_gs_vs_fy2025_v1.1.md — табл. 3 ред. 1.1 (pipe-таблица pandoc);
  docs/methodology/svodnaya_tablica_gs_po_vidam_vs_v1.1.xlsx — рабочая книга для ежегодного заполнения:
    «2025 фин. г.» — параметры, табл. 3 (формулы), контроль, ввод по видам ВС, суммы по счетам, ввод по счетам (заполнено);
    «Шаблон» — тот же лист без исходных данных (год t — параметр, подписи строится формулами);
    «Счета» — табл. 1 (счета с численностью; страницы «Приложения»); «Адреса» — места показателей (документ, таблица,
    строка, страница); «Ряды» — значения по годам (база для строк 22–23 следующего года).
Все значения табл. 3 в книге — формулы от исходных данных (ввод 1 и 2); округление — ROUND (арифметическое, от нуля),
как civcalc.r (ROUND_HALF_UP); «—» — показателя нет или он равен 0; «Б» — заполняется по формам OP-8 видов ВС; «…» — со
второго года (нужны значения базового года). Значения md — из расчётной таблицы (civcalc.r по точным значениям); их
совпадение с книгой после пересчёта проверяется тестами tools/tests_gs_xlsx/.

Запуск: python3 -I tools/svodnaya_tablica_gs_vs_v11.py [--calc …] [--sch …] [--out-md …] [--out-xlsx …]
"""
import argparse
import csv
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)
D = Decimal
NB = " "

ap = argparse.ArgumentParser(description="Табл. 3 и рабочая книга ред. 1.1 / 1.2")
ap.add_argument("--red", choices=["1.1", "1.2"], default="1.1",
                help="редакция методики: 1.2 отличается только источниками повышения окладов (письма Президента "
                     "об альтернативных планах [8] вместо сводки знаний); числа те же")
ap.add_argument("--calc", default=str(ROOT / "data/reconciliation/po_vidam_vs_fy2025_v1.1.csv"))
ap.add_argument("--sch", default=str(ROOT / "data/reconciliation/po_vidam_vs_fy2025_v1.1_scheta.csv"))
ap.add_argument("--out-md", default=None)
ap.add_argument("--out-xlsx", default=None)
A = ap.parse_args()
RED = A.red
_sfx = "v1.1" if RED == "1.1" else "v1.2"
if A.out_md is None:
    A.out_md = str(ROOT / f"data/reconciliation/svodnaya_tablica_gs_vs_fy2025_{_sfx}.md")
if A.out_xlsx is None:
    A.out_xlsx = str(ROOT / f"docs/methodology/svodnaya_tablica_gs_po_vidam_vs_{_sfx}.xlsx")

VAL = {}
with open(A.calc, encoding="utf-8") as f:
    for x in csv.DictReader(f):
        VAL[x["id"]] = D(x["значение_точно"]) if x["значение_точно"] not in ("", None) else None
with open(A.sch, encoding="utf-8") as f:
    SCH = list(csv.DictReader(f))

T0 = 2025                                   # год факта (параметр книги; в md — подписи по нему)
SERV = ["СВ", "ВМС", "МП", "ВВС", "КС", "ОМО", "МО"]
HEAD = ["СВ", "ВМС", "в т. ч. МП", "ВВС", "в т. ч. КС", "ОМО", "МО, всего"]
COL = dict(zip(SERV, "DEFGHIJ"))
TOP4 = ["СВ", "ВМС", "ВВС", "ОМО"]
U_TCH, U_MLRD, U_PCT, U_TD = "тыс. чел.", "млрд долл.", "%", "тыс. долл."
K = D("0.001")


def v(id_):
    if id_ not in VAL:
        raise SystemExit(f"нет строки {id_} в {A.calc}")
    return VAL[id_]


# ============================================================================= строки табл. 3 (ред. 1.1)
# n, подпись ({t}, {t1}, {t2} — годы), единица, источник, вид, значения: шаблон id ({s} — вид ВС) и масштаб; skip — «—»
# виды: sec — заголовок группы; val — значение; op8 — «Б» по видам ВС, МО — из сводной формы OP-8; dyn — «…»
def R_(n, label, unit, src, kind="val", ids=None, scale=1, skip=(), mo100=False, xl=None):
    return dict(n=n, label=label, unit=unit, src=src, kind=kind, ids=ids, scale=D(str(scale)), skip=skip, mo100=mo100, xl=xl)


NOMP = ("МП", "КС")
ROWS = [
    R_("", "**Численность**", "", "", "sec"),
    R_("1", "Среднегодовая численность гражданского персонала с косвенным наймом", U_TCH, "[1], с. 86 файла",
       ids="А1.{s}", scale=K, skip=NOMP, xl="ovw"),
    R_("2", "Среднегодовая численность прямого найма $N_s$", U_TCH, "[3], стр. 1001 + 2001", ids="А2.{s}.2025.T12", scale=K,
       xl="N"),
    R_("2.1", "в т. ч. оборотные фонды", U_TCH, "[3], стр. 1001 + 2001 счетов фондов", ids="А2.{s}.2025.FUNDS", scale=K,
       xl="Nf"),
    R_("2.2", "Справочно: численность по распределительным счетам (не входит в стр. 2)", U_TCH, "[3], стр. 3001",
       ids="А2.{s}.2025.3001", scale=K, xl="N3"),
    R_("3", "Косвенный найм (оценка)", U_TCH, "стр. 1 − стр. 2, формула (2)", ids="А3.{s}", scale=K, skip=NOMP, xl="ind"),
    R_("4", "Доля вида ВС в численности прямого найма МО", U_PCT, "стр. 2", ids="А4.{s}.2025.T12", mo100=True, xl="shN"),
    R_("5", "Граждане США прямого найма", U_TCH, "[2], OP-8, T1, столбец c; МО — [1], с. 127 файла", "op8", ids="Г0.T1.c",
       scale=K, xl="op8_T1c"),
    R_("5.1", "Иностранные граждане прямого найма", U_TCH, "[2], OP-8, T2, столбец c; МО — [1]", "op8", ids="Г0.T2.c", scale=K,
       xl="op8_T2c"),
    R_("6", "Прямой найм на начало года", U_TCH, "[2], OP-8, T3, столбец a; МО — [1]", "op8", ids="Г0.T3.a", scale=K,
       xl="op8_T3a"),
    R_("6.1", "Прямой найм на конец года", U_TCH, "[2], OP-8, T3, столбец b; МО — [1]", "op8", ids="Г0.T3.b", scale=K,
       xl="op8_T3b"),
    R_("7", "Военнослужащие регулярных сил на конец года", U_TCH, "[3], раздел Military Personnel, вводная часть",
       ids="Н3.{s}.mil", scale=K, skip=("ОМО",), xl="mil"),
    R_("8", "Отношение $N_s$ к сумме $N_s$ и численности военнослужащих регулярных сил на конец года", U_PCT,
       "стр. 2 / (стр. 2 + стр. 7)", ids="Н3.{s}.доля", skip=("ОМО",), xl="shMil"),
    R_("", "**Оклады и стоимость содержания одного служащего**", "", "", "sec"),
    R_("9", "Средний оклад (граждане США)", U_TD, "[2], OP-8, T1, формула (3): Σd / Σc; МО — [1]", "op8", ids="Г0.T1.o",
       scale=K, xl="op8_o"),
    R_("10", "Оклады (классы 11.1 + 11.3) на одного служащего", U_TD, "[4] / [3]", ids="Г1.{s}.ALL.o", xl="o"),
    R_("11", "Переменные выплаты (класс 11.5) в процентах окладов", U_PCT, "[4]", ids="Г1.{s}.ALL.k_пер", xl="kper"),
    R_("12", "Социальные выплаты (класс 12.1) в процентах окладов", U_PCT, "[4]", ids="Г1.{s}.ALL.k_соц", xl="ksoc"),
    R_("13", "Стоимость содержания одного служащего", U_TD, "формула (4)", ids="Г1.{s}.ALL.c", xl="c"),
    R_("13.1", "то же по действующим счетам Казначейства", U_TD, "[4] / [3]; база (б) формулы (8)", ids="Г3.{s}.ALL.c_cur",
       xl="ccur"),
    R_("", "**Ассигнования (факт)**", "", "", "sec"),
    R_("14", "Ассигнования, всего (классы 11.1–13.0)", U_MLRD, "[4], формула (5)", ids="Б1.{s}.ALL.DR", scale=K, xl="F"),
    R_("14.1", "в т. ч. оборотные фонды", U_MLRD, "[4]", ids="Б1.{s}.FUNDS.DR", scale=K, xl="Ff"),
    R_("14.2", "в т. ч. по истекшим счетам Казначейства", U_MLRD, "[4]", ids="Б5.{s}.ALL.exp", scale=K, xl="Fexp"),
    R_("15", "Без оборотных фондов", U_MLRD, "[4]", ids="Б1.{s}.NOFUNDS.DR", scale=K, xl="Fnf"),
    R_("15.1", "«БП и МТО войск» регулярных сил", U_MLRD, "[4]", ids="Б2.{s}.OM_ACT.DR", scale=K, xl="F_oma"),
    R_("15.2", "«БП и МТО войск» резервов и Национальной гвардии", U_MLRD, "[4]", ids="Б2.{s}.OM_RES.DR", scale=K, xl="F_omr"),
    R_("15.3", "«НИОКР»", U_MLRD, "[4]", ids="Б2.{s}.RDTE.DR", scale=K, xl="F_rd"),
    R_("15.4", "«Программа здравоохранения МО»", U_MLRD, "[4]", ids="Б2.{s}.DHP.DR", scale=K, xl="F_dhp"),
    R_("15.5", "Строительство, жилищное обеспечение, прочие", U_MLRD, "[4]", ids=("Б2.{s}.MCFH.DR", "Б2.{s}.OTHER.DR"),
       scale=K, xl="F_oth"),
    R_("16", "Доля вида ВС в ассигнованиях МО без оборотных фондов", U_PCT, "стр. 15", ids="Б4.{s}.NOFUNDS", mo100=True,
       xl="shF"),
    R_("17", "Доля прямого финансирования", U_PCT, "[4]", ids="Б4.{s}.D.доля", xl="shD"),
    R_("", "**План («Приложение к бюджету»)**", "", "", "sec"),
    R_("18", "Численность прямого найма $N_s$: {t1} фин. г. (оценка)", U_TCH, "[3], стр. 1001 + 2001", ids="А2.{s}.2026.T12",
       scale=K, xl="N1"),
    R_("19", "то же, {t2} фин. г. (запрос)", U_TCH, "[3], стр. 1001 + 2001", ids="А2.{s}.2027.T12", scale=K, xl="N2"),
    R_("19.1", "Ассигнования: {t} фин. г. по «Приложению к бюджету» (порядок строк 20–21)", U_MLRD, "[3], столбец «{t} actual»",
       ids="В1.{s}.2025.TOT", scale=K, xl="P0"),
    R_("19.2", "то же с поправкой на занижение по оборотному фонду ВМС (E2)", U_MLRD, "стр. 19.1 + E2 (раздел 6, п. 2)",
       ids="В5.{s}.2025.TOT_cmp", scale=K, xl="P0E"),
    R_("20", "Ассигнования: {t1} фин. г. (оценка)", U_MLRD, "[3]", ids="В1.{s}.2026.TOT", scale=K, xl="P1"),
    R_("20.1", "Изменение к стр. 19.2", U_PCT, "(стр. 20 / стр. 19.2 − 1) × 100", ids="В5.{s}.2026_cmp", xl="dP1"),
    R_("21", "то же, {t2} фин. г. (запрос)", U_MLRD, "[3]", ids="В1.{s}.2027.TOT", scale=K, xl="P2"),
    R_("21.1", "Изменение к стр. 20", U_PCT, "(стр. 21 / стр. 20 − 1) × 100", ids="В5.{s}.2027_cmp", xl="dP2"),
    R_("", "**Оценка по формуле (8)**", "", "", "sec"),
    R_("21.2", "{t1} фин. г.: база — «Приложение к бюджету» тем же порядком, что план (стр. 19.1 / стр. 2)", U_MLRD,
       "формула (8), Δk = 0", ids="П8.{s}.2026.а", scale=K, xl="A8a1"),
    R_("21.3", "{t2} фин. г.: та же база", U_MLRD, "формула (8), Δk = 0", ids="П8.{s}.2027.а", scale=K, xl="A8a2"),
    R_("21.4", "Справочно: {t1} фин. г., база — стр. 19.2 / стр. 2 (с поправкой E2)", U_MLRD, "формула (8), Δk = 0",
       ids="П8.{s}.2026.аE|П8.{s}.2026.а", scale=K, xl="A8e1"),
    R_("21.5", "Справочно: {t1} фин. г., база — стр. 13.1 (File B, действующие счета)", U_MLRD, "формула (8), Δk = 0",
       ids="П8.{s}.2026.б", scale=K, xl="A8b1"),
    R_("", "**Динамика (со второго года заполнения)**", "", "", "sec"),
    R_("22", "Изменение ассигнований к предыдущему году", U_PCT, "стр. 14", "dyn", xl="dyn22"),
    R_("23.1", "в т. ч. за счёт численности", U_MLRD, "формула (6)", "dyn", xl="dyn231"),
    R_("23.2", "в т. ч. за счёт стоимости содержания одного служащего", U_MLRD, "формула (6)", "dyn", xl="dyn232"),
]
OLD_NEW = {"1": "1", "2": "2 (без строки 3001)", "2.1": "2.1", "3": "3", "4": "4 (по стр. 2 без 3001)", "5": "5", "5.1": "5.1",
           "6": "6", "6.1": "6.1", "7": "7", "8": "8 (по стр. 2 без 3001; название по С6)", "9": "9", "10": "10", "11": "11",
           "12": "12", "13": "13", "14": "14", "14.1": "14.1", "15": "15", "15.1": "15.1", "15.2": "15.2", "15.3": "15.3",
           "15.4": "15.4", "15.5": "15.5", "16": "16", "17": "17", "18": "18 (без 3001)", "19": "19 (без 3001)", "20": "20",
           "21": "21", "22": "22", "23": "23.1 и 23.2"}


def labl(row, t=T0):
    return row["label"].format(t=t, t1=t + 1, t2=t + 2)


def cell_value(row, s):
    """Точное значение ячейки по расчётной таблице (None — «—»)."""
    if row["mo100"] and s == "МО":
        return D(100)
    if s in row["skip"]:
        return None
    ids = row["ids"] if isinstance(row["ids"], tuple) else (row["ids"],)
    # «a|b» — первая существующая строка (П8.<вид>.<год>.аE есть только у видов ВС с поправкой E2; у прочих = .а)
    ids = [next((x for x in i.format(s=s).split("|") if x in VAL), i.format(s=s).split("|")[-1]) for i in ids]
    vals = [v(i) for i in ids]
    if all(x is None for x in vals):
        return None
    return sum((x or D(0) for x in vals), D(0)) * row["scale"]


def fmt(x):
    if x is None or x == 0:
        return "—"
    s = civcalc.r(x, 1)
    if s in ("−0,0",):
        s = "0,0"
    return s.replace(" ", NB)


# ============================================================================= Markdown
def build_md():
    lines = ["| № | Показатель | " + " | ".join(HEAD) + " |",
             "|:------|:-------------------------|" + "--------:|" * len(HEAD)]
    cells_all = {}
    for row in ROWS:
        if row["kind"] == "sec":
            lines.append(f"| | {row['label']} | " + " | ".join([""] * len(HEAD)) + " |")
            continue
        label = labl(row) + (f", {row['unit']}" if row["unit"] else "") + (f"; {row['src'].format(t=T0)}" if row["src"] else "")
        if row["kind"] == "op8":
            cells = ["Б"] * (len(SERV) - 1) + [fmt(v(row["ids"]) * row["scale"])]
        elif row["kind"] == "dyn":
            cells = ["…"] * len(SERV)
        else:
            cells = [fmt(cell_value(row, s)) for s in SERV]
        cells_all[row["n"]] = cells
        lines.append(f"| {row['n']} | {label} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n", cells_all


MD, MD_CELLS = build_md()
with open(A.out_md, "w", encoding="utf-8") as f:
    f.write(MD)

# ============================================================================= Excel
from openpyxl import Workbook  # noqa: E402
from openpyxl.formatting.rule import CellIsRule, FormulaRule  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from openpyxl.workbook.properties import CalcProperties  # noqa: E402

thin = Side(style="thin", color="999999")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFILL = PatternFill("solid", fgColor="DDE6F0")
SFILL = PatternFill("solid", fgColor="F2F2F2")
IFILL = PatternFill("solid", fgColor="FFF6D5")     # ввод
CFILL = PatternFill("solid", fgColor="E2EFDA")     # контроль
RFILL = PatternFill("solid", fgColor="F8CBAD")     # ошибка (условное форматирование)
NF1 = '0.0;"−"0.0;0.0'
NF0 = '#,##0;"−"#,##0;0'
NF3 = '0.000;"−"0.000;0.000'
NF8 = '0.00000000;"−"0.00000000;0'


KEYFONT = Font(size=7, color="808080")


def rowkey(ws, r, k):
    """Служебный ключ строки в столбце A (для тестов и ссылок): «п:» — параметр, «в1:» — ввод 1, «σ:» — сумма по счетам."""
    c = ws.cell(row=r, column=1, value=k)
    c.font = KEYFONT
    c.border = BORDER


def put(ws, r, c, val, fmt_=None, bold=False, fill=None, center=False, wrap=True, italic=False):
    cell = ws.cell(row=r, column=c, value=val)
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=wrap, vertical="center", horizontal="center" if center else None)
    if fmt_:
        cell.number_format = fmt_
    if bold or italic:
        cell.font = Font(bold=bold, italic=italic)
    if fill:
        cell.fill = fill
    return cell


def header(ws, r, cols, c0=1):
    for j, c in enumerate(cols, c0):
        put(ws, r, j, c, bold=True, fill=HFILL, center=True)


def title(ws, r, text, size=11):
    c = ws.cell(row=r, column=1, value=text)
    c.font = Font(bold=True, size=size)


def note(ws, r, text, c1=1, c2=12, height=None):
    c = ws.cell(row=r, column=c1, value=text)
    c.font = Font(italic=True, size=9)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
    if height:
        ws.row_dimensions[r].height = height


# --- ввод 2: столбцы таблицы счетов
ACC_COLS = [  # ключ, заголовок, ширина, ввод?, формат
    ("acc", "Счёт (097-4930 — по подсчёту)", 13, True, None), ("name", "Наименование", 30, True, None),
    ("svc", "Вид ВС (СВ, ВМС, ВВС, ОМО)", 8, True, None), ("sub", "в т. ч. (МП, КС)", 6, True, None),
    ("art", "Статья", 11, True, None), ("op8", "Форма OP-8", 8, True, None), ("pg", "С. «Приложения»", 8, True, None),
    ("n1_0", "1001, t", 9, True, NF0), ("n2_0", "2001, t", 9, True, NF0), ("n3_0", "3001, t", 8, True, NF0),
    ("cl_0", "Классы 11.1–13.0, t, млн долл.¹", 10, True, NF0), ("r99_0", "99.0 возмездных, t", 9, True, NF0),
    ("n1_1", "1001, t + 1", 9, True, NF0), ("n2_1", "2001, t + 1", 9, True, NF0), ("n3_1", "3001, t + 1", 8, True, NF0),
    ("cl_1", "Классы, t + 1¹", 10, True, NF0), ("r99_1", "99.0 возм., t + 1", 9, True, NF0),
    ("n1_2", "1001, t + 2", 9, True, NF0), ("n2_2", "2001, t + 2", 9, True, NF0), ("n3_2", "3001, t + 2", 8, True, NF0),
    ("cl_2", "Классы, t + 2¹", 10, True, NF0), ("r99_2", "99.0 возм., t + 2", 9, True, NF0),
    ("a999", "99.9, t (все классы)", 10, True, NF0),
    ("fb", "File B: классы 11.1–13.0, D + R, млн долл.", 12, True, NF3), ("fbD", "в т. ч. прямые (D)", 11, True, NF3),
    ("fbE", "в т. ч. истекшие счета", 11, True, NF3), ("fb113", "11.1 + 11.3", 11, True, NF3), ("fb115", "11.5", 10, True, NF3),
    ("fb121", "12.1", 10, True, NF3), ("fbAll", "File B: все классы, действующие счета", 12, True, NF3),
    ("N0", "N = 1001 + 2001, t", 9, False, NF0), ("P0", "План t², млн долл.", 10, False, NF1),
    ("P1", "План t + 1²", 10, False, NF1), ("P2", "План t + 2²", 10, False, NF1),
    ("c", "Стоимость содержания, тыс. долл. (сверка 4)", 10, False, NF1), ("s4", "Сверка 4", 9, False, None),
    ("d5", "Сверка 5: File B − 99.9, млн долл.", 10, False, NF1), ("p5", "то же, %", 8, False, '0.00;"−"0.00;0.00'),
    ("s5", "Сверка 5", 9, False, None),
]
AC = {k: get_column_letter(i) for i, (k, *_r) in enumerate(ACC_COLS, 1)}
SCH_MAP = {"acc": "счёт", "name": "наименование", "svc": "вид_ВС", "sub": "в_т_ч", "art": "статья", "op8": "форма_OP8",
           "pg": "стр_Приложения", "n1_0": "n1001_2025", "n2_0": "n2001_2025", "n3_0": "n3001_2025", "cl_0": "app_cls_2025",
           "r99_0": "app_r99_2025", "n1_1": "n1001_2026", "n2_1": "n2001_2026", "n3_1": "n3001_2026", "cl_1": "app_cls_2026",
           "r99_1": "app_r99_2026", "n1_2": "n1001_2027", "n2_2": "n2001_2027", "n3_2": "n3001_2027", "cl_2": "app_cls_2027",
           "r99_2": "app_r99_2027", "a999": "app_99_9_2025", "fb": "fb_cls_DR", "fbD": "fb_cls_D", "fbE": "fb_cls_exp",
           "fb113": "fb_11_1_3", "fb115": "fb_11_5", "fb121": "fb_12_1", "fbAll": "fb_all_cur"}
ARTS = ["БП и МТО рег.", "БП и МТО рез.", "НИОКР", "ПЗ МО", "Строит.", "Жил. обесп.", "Прочие", "Фонд"]
SVCS = ["СВ", "ВМС", "ВВС", "ОМО", "ПР"]

# --- ввод 1: показатели по видам ВС (строки), столбцы D..J
IN1 = [  # ключ, подпись, ед., какие столбцы вводятся (None — все виды ВС + МО), примечание (где взять)
    ("ovw", "Среднегодовая численность гражданского персонала с косвенным наймом (МО — итог таблицы, как напечатан)", "чел.",
     ("СВ", "ВМС", "ВВС", "ОМО", "МО"), "[1], раздел Civilian Personnel, таблица DoD Civilians by Organization…, строки Army, "
                                         "Navy, Air Force, Defense-Wide, итог; факт t"),
    ("mil", "Военнослужащие регулярных сил на конец года t (ВМС — Navy + Marine Corps, ВВС — Air Force + Space Force; МО — "
            "Defense total, как напечатан)", "чел.", ("СВ", "ВМС", "МП", "ВВС", "КС", "МО"),
     "[3], раздел Military Personnel, вводная часть, таблица Year-End Number, Active Forces, столбец «t actual»"),
    ("op8_T1c", "Граждане США прямого найма, среднегодовая численность (OP-8, T1, c)", "чел.", None,
     "по видам ВС — сумма форм OP-8 статей вида ВС [2]; МО — сводная форма OP-8 [1]"),
    ("op8_T2c", "Иностранные граждане прямого найма (OP-8, T2, c)", "чел.", None, "то же"),
    ("op8_T3a", "Прямой найм на начало года (OP-8, T3, a)", "чел.", None, "то же"),
    ("op8_T3b", "Прямой найм на конец года (OP-8, T3, b)", "чел.", None, "то же"),
    ("op8_T1d", "Оклады граждан США прямого найма (OP-8, T1, d), тыс. долл.", "тыс. долл.", None, "то же (числитель стр. 9)"),
    ("op8_T3c", "Прямой найм, среднегодовая численность (OP-8, T3, c) — для контроля К7 и ставки", "чел.", ("МО",),
     "[1], сводная форма OP-8 по МО, факт t"),
    ("op8_T3k", "Прямой найм, вознаграждение и социальные выплаты (OP-8, T3, k), тыс. долл.", "тыс. долл.", ("МО",),
     "то же; ставка для счетов с численностью без классов (k / c)"),
    ("op8_T4c", "Косвенный найм (OP-8, T4, c) — для контроля К8", "чел.", ("МО",), "то же"),
    ("ctlF", "Контрольный итог МО: классы 11.1–13.0 по File B, млн долл. («Методика определения ассигнований»)", "млн долл.",
     ("МО",), "расчёт по «Методике определения ассигнований» (подразд. 5.2), тот же год"),
    ("E2", "Поправка на ошибку «Приложения» в столбце «t actual» (E2), млн долл.", "млн долл.", ("СВ", "ВМС", "ВВС", "ОМО"),
     "вводится только при выявленной ошибке (2025 фин. г. — оборотный фонд ВМС; формула — раздел 6, п. 2)"),
    ("N0", "Базовый год t − 1: N_s (стр. 2 таблицы прошлого года, без пересчёта)", "чел.", None,
     "лист «Ряды» или таблица t − 1; пусто — строки 22–23 «…»"),
    ("A0", "Базовый год t − 1: ассигнования (стр. 14 таблицы прошлого года), млн долл.", "млн долл.", None, "то же"),
]


def build_year(ws, filled):
    """Лист года: параметры, табл. 3 (формулы), контроль, ввод 1 (по видам ВС), суммы по счетам, ввод 2 (по счетам)."""
    widths = [7, 50, 10] + [11] * 7 + [30, 24]
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    nacc = len(SCH) if filled else 0
    cap = max(nacc + 30, 120)               # строк ввода 2 (запас для новых счетов)
    # ---------------- раскладка строк
    P0 = 4                                   # параметры
    PAR = ["t", "g0", "g1", "g2", "dk1", "dk2", "lo", "hi", "gfy1", "gfy2", "rate0", "rate1", "rate2"]
    PR = {k: P0 + i for i, k in enumerate(PAR)}
    TAB_T = P0 + len(PAR) + 1
    TAB_H = TAB_T + 1
    TR = {}
    r_ = TAB_H + 1
    for row in ROWS:
        if row["kind"] != "sec":
            TR[row["n"]] = r_
        r_ += 1
    TAB_END = r_ - 1
    CTL_T = TAB_END + 3
    CTL = ["К1", "К2", "К3", "К4", "К5", "К6", "К7", "К8", "К9", "К10", "К11", "К12", "К13"]
    CR = {k: CTL_T + 2 + i for i, k in enumerate(CTL)}
    CTL_RES = CTL_T + 2 + len(CTL)
    IN_T = CTL_RES + 3
    IR = {k: IN_T + 3 + i for i, (k, *_r) in enumerate(IN1)}
    AG_KEYS = ["N", "Nf", "N3", "N1", "N2", "F", "Ff", "FD", "Fexp", "F113", "F115", "F121", "F_oma", "F_omr", "F_rd",
               "F_dhp", "F_oth", "P0", "P1", "P2"]
    AG_T = IN_T + 3 + len(IN1) + 2
    AGR = {k: AG_T + 2 + i for i, k in enumerate(AG_KEYS)}
    ACC_T = AG_T + 2 + len(AG_KEYS) + 2
    ACC_H = ACC_T + 2
    a0, a1 = ACC_H + 1, ACC_H + cap
    rng = lambda k: f"${AC[k]}${a0}:${AC[k]}${a1}"  # noqa: E731
    p = lambda k: f"$D${PR[k]}"  # noqa: E731

    # ---------------- заголовок и параметры
    ws["A1"] = (f'="Численность и ассигнования на содержание гражданских служащих МО США по видам ВС: факт "&{p("t")}&'
                f'" фин. г., план "&({p("t")}+1)&" и "&({p("t")}+2)&" фин. гг. (табл. 3 методики, ред. {RED})"')
    ws["A1"].font = Font(bold=True, size=12)
    note(ws, 2, "Порядок: (1) указать год t и параметры (жёлтые ячейки); (2) заполнить «Ввод 1» (по видам ВС) и «Ввод 2» "
                "(по счетам; одна строка — один счёт или подсчёт 097-4930) — числа как в документах: численность в чел., суммы "
                "«Приложения» — в млн долл. (целые), File B — в млн долл.; (3) проверить раздел «Контроль» — итог «пройден»; "
                "(4) таблица 3 и оценка по формуле (8) рассчитываются формулами — их не изменять. Документы и страницы — лист "
                "«Адреса»; перечень счетов — лист «Счета». «Б» — значение заполняется по формам OP-8 видов ВС (ввод 1); "
                "«—» — показателя нет или он равен 0; «…» — нужны значения базового года (ввод 1, строки N0, A0).",
         height=64)
    title(ws, P0 - 1, "Параметры")
    PLAB = {"t": ("Год факта t (фин. г.); выпуск документов — t + 2", "год"),
            "g0": ("Повышение окладов гражданских служащих с 1 января года t", "%"),
            "g1": ("то же, года t + 1", "%"), "g2": ("то же, года t + 2 (запрос)", "%"),
            "dk1": ("Δk_{t+1} — изменение доли переменных и социальных выплат (по умолчанию 0)", "доля"),
            "dk2": ("Δk_{t+2}", "доля"), "lo": ("Сверка 4: нижняя граница стоимости содержания", "тыс. долл."),
            "hi": ("Сверка 4: верхняя граница", "тыс. долл."),
            "gfy1": ("g_{t+1} = 0,25 g_t + 0,75 g_{t+1} (повышение в финансовом году t + 1)", "доля"),
            "gfy2": ("g_{t+2} = 0,25 g_{t+1} + 0,75 g_{t+2}", "доля"),
            "rate0": ("Ставка для счетов без классов: k / c строки T3 формы OP-8 (МО), год t", "млн долл. на 1 чел."),
            "rate1": ("то же, t + 1: × (1 + g_{t+1})", "млн долл. на 1 чел."),
            "rate2": ("то же, t + 2: × (1 + g_{t+1})(1 + g_{t+2})", "млн долл. на 1 чел.")}
    PVAL = {"t": T0, "g0": float(v("П8.gкг.2025")), "g1": float(v("П8.gкг.2026")), "g2": float(v("П8.gкг.2027")),
            "dk1": 0, "dk2": 0, "lo": 120, "hi": 185}
    PSRC = {"t": "", "g0": "НОБ, табл. 5-12; 2025 — 1,7 + 0,3 % (альтернативный план); указ № 14132",
            "g1": "НОБ, табл. 5-12; указ № 14368, Schedule 1 (GS-1/1: 22 360 → 22 584 долл.)", "g2": "НОБ, табл. 5-2 (запрос)",
            "dk1": "формула (8); при отсутствии данных 0", "dk2": "", "lo": "«Методика … OP-8», табл. 6.1", "hi": "то же",
            "gfy1": "формула (8)", "gfy2": "формула (8)", "rate0": "раздел 6, п. 8", "rate1": "", "rate2": ""}
    if RED == "1.2":
        PSRC.update({
            "g0": "альтернативный план на 2025 г. [8] (DCPD-202400737, с. 1): 1,7 + 0,3 = 2,0 %; указ № 14132",
            "g1": "альтернативный план на 2026 г. [8] (H. Doc. 119-87, с. 3 файла): 1,0 %; указ № 14368, Schedule 1 "
                  "(GS-1/1: 22 360 → 22 584 долл.)",
            "g2": "альтернативный план на 2027 г. [8] (H. Doc. 119-189, с. 3 файла): ставки 2026 г. не меняются, 0,0 %"})
    for k in PAR:
        rr = PR[k]
        rowkey(ws, rr, "п:" + k)
        put(ws, rr, 2, PLAB[k][0])
        put(ws, rr, 3, PLAB[k][1])
        if k in ("gfy1", "gfy2", "rate0", "rate1", "rate2"):
            f_ = {"gfy1": f"=(0.25*{p('g0')}+0.75*{p('g1')})/100", "gfy2": f"=(0.25*{p('g1')}+0.75*{p('g2')})/100",
                  "rate0": f"=IFERROR($J${IR['op8_T3k']}/$J${IR['op8_T3c']}/1000,0)",
                  "rate1": f"={p('rate0')}*(1+{p('gfy1')})", "rate2": f"={p('rate1')}*(1+{p('gfy2')})"}[k]
            put(ws, rr, 4, f_, '0.000000', fill=CFILL)
        else:
            put(ws, rr, 4, (PVAL[k] if filled or k in ("dk1", "dk2", "lo", "hi") else None),
                "0" if k == "t" else ('0.00' if k.startswith("g") else ('0.000' if k.startswith("dk") else '0')), fill=IFILL)
        put(ws, rr, 5, PSRC[k], italic=True)
        ws.merge_cells(start_row=rr, start_column=5, end_row=rr, end_column=12)

    # ---------------- суммы по счетам (выражения)
    def agg_f(key, s):
        crit = {"СВ": ("svc", "СВ"), "ВМС": ("svc", "ВМС"), "ВВС": ("svc", "ВВС"), "ОМО": ("svc", "ОМО"),
                "МП": ("sub", "МП"), "КС": ("sub", "КС"), "МО": None}[s]

        def sm(col, extra=()):
            conds = ([(crit[0], crit[1])] if crit else []) + list(extra)
            if not conds:
                return f"SUM({rng(col)})"
            return f"SUMIFS({rng(col)}," + ",".join(f'{rng(c)},"{val}"' for c, val in conds) + ")"
        fund = (("art", "Фонд"),)
        return {"N": f"{sm('n1_0')}+{sm('n2_0')}", "Nf": f"{sm('n1_0', fund)}+{sm('n2_0', fund)}", "N3": sm("n3_0"),
                "N1": f"{sm('n1_1')}+{sm('n2_1')}", "N2": f"{sm('n1_2')}+{sm('n2_2')}", "F": sm("fb"), "Ff": sm("fb", fund),
                "FD": sm("fbD"), "Fexp": sm("fbE"), "F113": sm("fb113"), "F115": sm("fb115"), "F121": sm("fb121"),
                "F_oma": sm("fb", (("art", "БП и МТО рег."),)), "F_omr": sm("fb", (("art", "БП и МТО рез."),)),
                "F_rd": sm("fb", (("art", "НИОКР"),)), "F_dhp": sm("fb", (("art", "ПЗ МО"),)),
                "F_oth": "+".join(sm("fb", (("art", a_),)) for a_ in ("Строит.", "Жил. обесп.", "Прочие")),
                "P0": sm("P0"), "P1": sm("P1"), "P2": sm("P2")}[key]

    def ag(key, s):
        return f"${COL[s]}${AGR[key]}"

    def ii(key, s):
        return f"${COL[s]}${IR[key]}"

    # ---------------- табл. 3: выражения (точные значения)
    def expr(x, s):
        N, F = ag("N", s), ag("F", s)
        e2 = ii("E2", s) if s not in ("МП", "КС") else "0"
        P0E = f"({ag('P0', s)}+{e2})"
        return {
            "ovw": f"{ii('ovw', s)}/1000", "N": f"{N}/1000", "Nf": f"{ag('Nf', s)}/1000", "N3": f"{ag('N3', s)}/1000",
            "ind": f"({ii('ovw', s)}-{N})/1000", "shN": f"{N}/{ag('N', 'МО')}*100",
            "mil": f"{ii('mil', s)}/1000", "shMil": f"{N}/({N}+{ii('mil', s)})*100",
            "o": f"{ag('F113', s)}/{N}*1000", "kper": f"{ag('F115', s)}/{ag('F113', s)}*100",
            "ksoc": f"{ag('F121', s)}/{ag('F113', s)}*100", "c": f"{F}/{N}*1000", "ccur": f"({F}-{ag('Fexp', s)})/{N}*1000",
            "F": f"{F}/1000", "Ff": f"{ag('Ff', s)}/1000", "Fexp": f"{ag('Fexp', s)}/1000", "Fnf": f"({F}-{ag('Ff', s)})/1000",
            "F_oma": f"{ag('F_oma', s)}/1000", "F_omr": f"{ag('F_omr', s)}/1000", "F_rd": f"{ag('F_rd', s)}/1000",
            "F_dhp": f"{ag('F_dhp', s)}/1000", "F_oth": f"{ag('F_oth', s)}/1000",
            "shF": f"({F}-{ag('Ff', s)})/({ag('F', 'МО')}-{ag('Ff', 'МО')})*100", "shD": f"{ag('FD', s)}/{F}*100",
            "N1": f"{ag('N1', s)}/1000", "N2": f"{ag('N2', s)}/1000", "P0": f"{ag('P0', s)}/1000", "P0E": f"{P0E}/1000",
            "P1": f"{ag('P1', s)}/1000", "dP1": f"({ag('P1', s)}/{P0E}-1)*100", "P2": f"{ag('P2', s)}/1000",
            "dP2": f"({ag('P2', s)}/{ag('P1', s)}-1)*100",
            "A8a1": f"{ag('N1', s)}*{ag('P0', s)}/{N}*(1+{p('gfy1')})*(1+{p('dk1')})/1000",
            "A8a2": f"{ag('N2', s)}*{ag('P0', s)}/{N}*(1+{p('gfy1')})*(1+{p('gfy2')})*(1+{p('dk1')})*(1+{p('dk2')})/1000",
            "A8e1": f"{ag('N1', s)}*{P0E}/{N}*(1+{p('gfy1')})*(1+{p('dk1')})/1000",
            "A8b1": f"{ag('N1', s)}*({F}-{ag('Fexp', s)})/{N}*(1+{p('gfy1')})*(1+{p('dk1')})/1000",
            "dyn22": f"({F}/{ii('A0', s)}-1)*100", "dyn231": f"({N}-{ii('N0', s)})*{ii('A0', s)}/{ii('N0', s)}/1000",
            "dyn232": f"{N}*({F}/{N}-{ii('A0', s)}/{ii('N0', s)})/1000",
            "op8_T1c": f"{ii('op8_T1c', s)}/1000", "op8_T2c": f"{ii('op8_T2c', s)}/1000", "op8_T3a": f"{ii('op8_T3a', s)}/1000",
            "op8_T3b": f"{ii('op8_T3b', s)}/1000", "op8_o": f"{ii('op8_T1d', s)}/{ii('op8_T1c', s)}",
        }[x]

    title(ws, TAB_T, f"Таблица 3 — Численность и ассигнования на содержание гражданских служащих МО США по видам ВС")
    header(ws, TAB_H, ["№", "Показатель", "Ед."] + HEAD + ["Источник", "Строка расчётной таблицы (t = 2025)"])
    r = TAB_H + 1
    for row in ROWS:
        if row["kind"] == "sec":
            for j in range(1, 13):
                put(ws, r, j, None, fill=SFILL)
            put(ws, r, 2, row["label"].replace("**", ""), bold=True, fill=SFILL)
            r += 1
            continue
        put(ws, r, 1, row["n"])
        lab = row["label"].replace("$N_s$", "N_s")
        if "{t" in lab:
            parts = lab.replace("{t1}", "\x00t1\x00").replace("{t2}", "\x00t2\x00").replace("{t}", "\x00t\x00").split("\x00")
            fx = "&".join(f'"{x_}"' if i % 2 == 0 else {"t": p("t"), "t1": f"({p('t')}+1)", "t2": f"({p('t')}+2)"}[x_]
                          for i, x_ in enumerate(parts) if x_ != "" or i % 2 == 0)
            put(ws, r, 2, "=" + fx)
        else:
            put(ws, r, 2, lab)
        put(ws, r, 3, row["unit"])
        src = row["src"]
        if "{t}" in src:
            put(ws, r, 11, '="' + src.replace("{t}", '"&' + p("t") + '&"') + '"')
        else:
            put(ws, r, 11, src)
        ids = row["ids"] if isinstance(row["ids"], tuple) else ((row["ids"],) if row["ids"] else ())
        put(ws, r, 12, " + ".join(ids).replace("|", " или ") if ids else "—")
        for s in SERV:
            c = 4 + SERV.index(s)
            if row["kind"] == "dyn":
                e = expr(row["xl"], s)
                put(ws, r, c, f'=IF(OR({ii("N0", s)}="",{ii("A0", s)}=""),"…",IFERROR(ROUND({e},1),"—"))', NF1)
            elif row["kind"] == "op8":
                key = {"op8_T1c": "op8_T1c", "op8_T2c": "op8_T2c", "op8_T3a": "op8_T3a", "op8_T3b": "op8_T3b",
                       "op8_o": "op8_T1d"}[row["xl"]]
                e = expr(row["xl"], s)
                put(ws, r, c, f'=IF({ii(key, s)}="","Б",IFERROR(ROUND({e},1),"—"))', NF1)
            elif row["mo100"] and s == "МО":
                e = expr(row["xl"], s)
                put(ws, r, c, f'=IFERROR(ROUND({e},1),"—")', NF1)
            elif s in row["skip"]:
                put(ws, r, c, "—", center=True)
            else:
                e = expr(row["xl"], s)
                put(ws, r, c, f'=IFERROR(IF(({e})=0,"—",ROUND({e},1)),"—")', NF1)
        r += 1

    for rr in TR.values():                      # значения, «—», «Б», «…» — по правому краю
        for c in range(4, 11):
            ws.cell(rr, c).alignment = Alignment(horizontal="right", vertical="center")

    # ---------------- контроль
    title(ws, CTL_T, "Контроль (К1–К9, К13 — ошибки ввода: все значения должны быть равны 0; К10–К12 — предупреждения: "
                     "объяснить в тексте)")
    header(ws, CTL_T + 1, ["№", "Проверка", "Ед.", "1", "2", "3", "", "", "", "", "Что означает ненулевое значение "
                                                                               "(1–3 — столбцы D–F)", "Тип"])
    svc_list = ",".join(f'"{x_}"' for x_ in SVCS)
    art_list = ",".join(f'"{x_}"' for x_ in ARTS)
    filled_rows = f'SUMPRODUCT(--({rng("acc")}<>""))'
    CROWS = {
        "К1": ("Σ видов ВС − МО: численность N, File B (стр. 14), план t + 1", "чел.; млн долл.",
               {"D": f"={ag('N', 'СВ')}+{ag('N', 'ВМС')}+{ag('N', 'ВВС')}+{ag('N', 'ОМО')}-{ag('N', 'МО')}",
                "E": f"={ag('F', 'СВ')}+{ag('F', 'ВМС')}+{ag('F', 'ВВС')}+{ag('F', 'ОМО')}-{ag('F', 'МО')}",
                "F": f"={ag('P1', 'СВ')}+{ag('P1', 'ВМС')}+{ag('P1', 'ВВС')}+{ag('P1', 'ОМО')}-{ag('P1', 'МО')}"},
               "у счёта не указан или неверно указан вид ВС (1 — численность, 2 — File B, 3 — план)", "ошибка"),
        "К2": ("Счета с недопустимым видом ВС; МП не у ВМС или КС не у ВВС", "счетов",
               {"D": f"={filled_rows}-SUMPRODUCT(--({rng('acc')}<>\"\"),--ISNUMBER(MATCH({rng('svc')},{{{svc_list}}},0)))",
                "E": f"=COUNTIFS({rng('sub')},\"МП\",{rng('svc')},\"<>ВМС\")+COUNTIFS({rng('sub')},\"КС\",{rng('svc')},\"<>ВВС\")"
                     f"+SUMPRODUCT(--({rng('sub')}<>\"\"),--({rng('sub')}<>\"МП\"),--({rng('sub')}<>\"КС\"))"},
               "1 — код вида ВС не из списка (СВ, ВМС, ВВС, ОМО, ПР); 2 — неверная пометка «в т. ч.»", "ошибка"),
        "К3": ("Счета с недопустимым кодом статьи; стр. 15 − Σ стр. 15.1–15.5 (МО)", "счетов; млн долл.",
               {"D": f"={filled_rows}-SUMPRODUCT(--({rng('acc')}<>\"\"),--ISNUMBER(MATCH({rng('art')},{{{art_list}}},0)))",
                "E": f"=({ag('F', 'МО')}-{ag('Ff', 'МО')})-({ag('F_oma', 'МО')}+{ag('F_omr', 'МО')}+{ag('F_rd', 'МО')}"
                     f"+{ag('F_dhp', 'МО')}+{ag('F_oth', 'МО')})"},
               "1 — код статьи не из списка (список — в примечании ввода 2): счёт не попадает в стр. 15.1–15.5; 2 — то же "
               "в суммах", "ошибка"),
        "К4": ("Повторяющиеся счета во вводе 2", "счетов",
               {"D": f"=SUMPRODUCT(--({rng('acc')}<>\"\"),--(COUNTIF({rng('acc')},{rng('acc')})>1))"},
               "счёт введён дважды — удалить повтор", "ошибка"),
        "К5": ("Стр. 1: Σ видов ВС − итог таблицы обзорного тома, как напечатан", "чел.",
               {"D": f"={ii('ovw', 'СВ')}+{ii('ovw', 'ВМС')}+{ii('ovw', 'ВВС')}+{ii('ovw', 'ОМО')}-{ii('ovw', 'МО')}"},
               "ошибка ввода численности по обзорному тому", "ошибка"),
        "К6": ("Стр. 7: СВ + ВМС + ВВС − Defense total; МП > ВМС или КС > ВВС", "чел.",
               {"D": f"={ii('mil', 'СВ')}+{ii('mil', 'ВМС')}+{ii('mil', 'ВВС')}-{ii('mil', 'МО')}",
                "E": f"=--({ii('mil', 'МП')}>{ii('mil', 'ВМС')})+--({ii('mil', 'КС')}>{ii('mil', 'ВВС')})"},
               "1 — ошибка ввода итога или видов ВС; 2 — ВМС введены без МП или ВВС без КС", "ошибка"),
        "К7": ("N МО (стр. 2) против OP-8 T3 c: отклонение сверх ±0,1 %, %", "%",
               {"D": f"=IF({ii('op8_T3c', 'МО')}=\"\",0,IF(ABS({ag('N', 'МО')}/{ii('op8_T3c', 'МО')}-1)<=0.001,0,"
                     f"({ag('N', 'МО')}/{ii('op8_T3c', 'МО')}-1)*100))"},
               "пропущен или повторён счёт, строка 3001 введена в 1001/2001 («Методика определения ассигнований», "
               "подразд. 5.5: допуск ±0,1 %)", "ошибка"),
        "К8": ("Стр. 3 (косвенный найм) отрицательна или больше 10 % стр. 1 (сверка 2)", "видов ВС",
               {"D": "=" + "+".join(f"--OR(({ii('ovw', s)}-{ag('N', s)})<0,({ii('ovw', s)}-{ag('N', s)})>0.1*{ii('ovw', s)})"
                                    for s in TOP4)},
               "ошибка отнесения счёта или фонда к виду ВС, строка 3001 в 1001/2001", "ошибка"),
        "К9": ("Стр. 14 МО − контрольный итог File B, млн долл. (допуск ±0,1)", "млн долл.",
               {"D": f"=IF({ii('ctlF', 'МО')}=\"\",0,IF(ABS({ag('F', 'МО')}-{ii('ctlF', 'МО')})<=0.1,0,"
                     f"{ag('F', 'МО')}-{ii('ctlF', 'МО')}))"},
               "пропущен или повторён счёт, суммы File B введены не в млн долл.", "ошибка"),
        "К10": ("Стр. 13 вне диапазона сверки 4 (по видам ВС)", "видов ВС",
                {"D": "=" + "+".join(f"IFERROR(--OR({ag('F', s)}/{ag('N', s)}*1000<{p('lo')},{ag('F', s)}/{ag('N', s)}*1000>"
                                     f"{p('hi')}),0)" for s in SERV)},
                "объяснить (2025 фин. г.: КС — высокие оклады)", "предупреждение"),
        "К11": ("Сверка 4 по счетам: счетов вне диапазона", "счетов",
                {"D": f"=COUNTIF({rng('s4')},\"выше\")+COUNTIF({rng('s4')},\"ниже\")"},
                "перечислить в тексте с причинами (столбец «Сверка 4» ввода 2)", "предупреждение"),
        "К12": ("Сверка 5: счетов вне допуска (±0,1 % и ±1 млн долл.)", "счетов",
                {"D": f"=COUNTIF({rng('s5')},\"вне допуска\")",
                 "E": f"=COUNTIF({rng('s5')},\"≤ 1 млн долл.\")"},
                "1 — вне допуска (2025: оборотный фонд ВМС); 2 — больше 0,1 %, но не больше 1 млн долл. (округление)",
                "предупреждение"),
        "К13": ("Численность: отрицательные или дробные значения во вводе 2", "ячеек",
                {"D": "=" + "+".join(f"SUMPRODUCT(--({rng(k)}<0))+SUMPRODUCT(--({rng(k)}<>INT({rng(k)})))"
                                     for k in ("n1_0", "n2_0", "n3_0", "n1_1", "n2_1", "n3_1", "n1_2", "n2_2", "n3_2"))},
                "ошибка ввода численности", "ошибка"),
    }
    for k in CTL:
        nm, unit, fs, what, typ = CROWS[k]
        rr = CR[k]
        put(ws, rr, 1, k)
        put(ws, rr, 2, nm)
        put(ws, rr, 3, unit)
        for s in SERV:
            col = COL[s]
            if col in fs:
                put(ws, rr, 4 + SERV.index(s), fs[col], '0.0;"−"0.0;0', fill=CFILL)
            else:
                put(ws, rr, 4 + SERV.index(s), None, fill=SFILL)
        put(ws, rr, 11, what)
        put(ws, rr, 12, typ)
    err_rows = [CR[k] for k in CTL if CROWS[k][4] == "ошибка"]
    put(ws, CTL_RES, 2, "Итог контроля (ошибки ввода)", bold=True)
    put(ws, CTL_RES, 4, f'=IF({filled_rows}=0,"нет данных",IF(' + "+".join(f"SUMPRODUCT(ABS(D{x_}:J{x_}))" for x_ in err_rows)
        + '<0.0005,"пройден","ЕСТЬ ОШИБКИ"))', bold=True)
    ws.merge_cells(start_row=CTL_RES, start_column=4, end_row=CTL_RES, end_column=6)
    put(ws, CTL_RES, 7, "Предупреждений:", bold=True)
    put(ws, CTL_RES, 8, "=" + "+".join(f"SUM(D{CR[k]}:J{CR[k]})" for k in ("К10", "К11", "К12")), '0')
    WFILL = PatternFill("solid", fgColor="FFE699")
    for k in CTL:
        ws.conditional_formatting.add(f"D{CR[k]}:F{CR[k]}", CellIsRule(operator="notEqual", formula=["0"],
                                                                       fill=RFILL if CROWS[k][4] == "ошибка" else WFILL))
    ws.conditional_formatting.add(f"D{CTL_RES}", FormulaRule(formula=[f'D{CTL_RES}="ЕСТЬ ОШИБКИ"'], fill=RFILL))

    # ---------------- ввод 1
    title(ws, IN_T, "Ввод 1. Показатели по видам ВС (жёлтые ячейки; пусто — нет данных)")
    note(ws, IN_T + 1, "Численность — чел.; суммы — тыс. или млн долл., как указано. МП входит в ВМС, КС — в ВВС; ПР (прочие коды "
                       "ведомств) в «Приложении» и File B по множеству J отсутствуют.", height=24)
    header(ws, IN_T + 2, ["", "Показатель", "Ед."] + HEAD + ["Где взять (лист «Адреса»)", "Строка расчётной таблицы"])
    IN_IDS = {"ovw": "А1.{s}", "mil": "Н3.{s}.mil", "op8_T1c": "Г0.T1.c", "op8_T2c": "Г0.T2.c", "op8_T3a": "Г0.T3.a",
              "op8_T3b": "Г0.T3.b", "op8_T1d": "Г0.T1.d", "op8_T3c": "Г0.T3.c", "op8_T3k": "Г0.T3.k", "op8_T4c": "Г0.T4.c",
              "ctlF": "К.Р.TOTAL.DR", "E2": "В1.{s}.2025.E2", "N0": "—", "A0": "—"}
    nw = next((i for i, x_ in enumerate(SCH) if x_["счёт"] == "097-4930.002"), None)
    for k, nm, unit, cols, where in IN1:
        rr = IR[k]
        rowkey(ws, rr, "в1:" + k)
        put(ws, rr, 2, nm)
        put(ws, rr, 3, unit)
        put(ws, rr, 11, where, italic=True)
        put(ws, rr, 12, IN_IDS[k])
        for s in SERV:
            c = 4 + SERV.index(s)
            allowed = (cols is None and s not in ("МП", "КС")) or (cols is not None and s in cols)
            if k in ("op8_T1c", "op8_T2c", "op8_T3a", "op8_T3b", "op8_T1d", "N0", "A0") and s in ("МП", "КС"):
                allowed = True
            if k == "E2" and s == "МО":
                put(ws, rr, c, f"=SUM(D{rr},E{rr},G{rr},I{rr})", NF1, fill=CFILL)
                continue
            if not allowed:
                put(ws, rr, c, None, fill=SFILL)
                continue
            val = None
            if filled:
                if k == "ovw":
                    val = v(f"А1.{s}")
                elif k == "mil":
                    val = v(f"Н3.{s}.mil")
                elif k in ("op8_T1c", "op8_T2c", "op8_T3a", "op8_T3b", "op8_T3c", "op8_T4c") and s == "МО":
                    val = v(IN_IDS[k])
                elif k == "op8_T1d" and s == "МО":
                    val = v("Г0.T1.d") * 1000
                elif k == "op8_T3k" and s == "МО":
                    val = v("Г0.T3.k") * 1000
                elif k == "ctlF" and s == "МО":
                    val = v("К.Р.TOTAL.DR")
            if k == "E2" and s == "ВМС" and filled and nw is not None:
                rn = a0 + nw
                # E2 = N2001_t × (классы_{t+1} / N2001_{t+1}) / (1 + g_{t+1}) − классы_t (раздел 6, п. 2)
                put(ws, rr, c, f"={AC['n2_0']}{rn}*{AC['cl_1']}{rn}/{AC['n2_1']}{rn}/(1+{p('gfy1')})-{AC['cl_0']}{rn}", NF1,
                    fill=CFILL)
                continue
            put(ws, rr, c, None if val is None else float(val), NF0 if unit != "млн долл." else NF1, fill=IFILL)

    # ---------------- суммы по счетам
    title(ws, AG_T, "Расчёт: суммы ввода 2 по видам ВС (формулы; точные значения для табл. 3)")
    header(ws, AG_T + 1, ["", "Показатель", "Ед."] + HEAD + ["Формула", ""])
    AG_LAB = {"N": ("N = 1001 + 2001, t", "чел."), "Nf": ("в т. ч. оборотные фонды", "чел."), "N3": ("3001, t", "чел."),
              "N1": ("N, t + 1", "чел."), "N2": ("N, t + 2", "чел."), "F": ("File B: классы 11.1–13.0, D + R", "млн долл."),
              "Ff": ("в т. ч. фонды", "млн долл."), "FD": ("в т. ч. прямые (D)", "млн долл."),
              "Fexp": ("в т. ч. истекшие счета Казначейства", "млн долл."), "F113": ("11.1 + 11.3", "млн долл."),
              "F115": ("11.5", "млн долл."), "F121": ("12.1", "млн долл."), "F_oma": ("«БП и МТО» регулярных сил", "млн долл."),
              "F_omr": ("«БП и МТО» резервов и НГ", "млн долл."), "F_rd": ("«НИОКР»", "млн долл."),
              "F_dhp": ("«Программа здравоохранения МО»", "млн долл."),
              "F_oth": ("строительство, жилищное обеспечение, прочие", "млн долл."),
              "P0": ("План по «Приложению», t (порядок строк 20–21)", "млн долл."), "P1": ("План, t + 1", "млн долл."),
              "P2": ("План, t + 2", "млн долл.")}
    for k in AG_KEYS:
        rr = AGR[k]
        rowkey(ws, rr, "σ:" + k)
        put(ws, rr, 2, AG_LAB[k][0])
        put(ws, rr, 3, AG_LAB[k][1])
        for s in SERV:
            put(ws, rr, 4 + SERV.index(s), "=" + agg_f(k, s), NF8 if AG_LAB[k][1] == "млн долл." else NF0, fill=CFILL)
        put(ws, rr, 11, "СУММЕСЛИМН по столбцу «Вид ВС» (МП, КС — «в т. ч.»); МО — по всем счетам", italic=True)

    # ---------------- ввод 2
    title(ws, ACC_T, "Ввод 2. Счета вида ВС: «Приложение к бюджету» (численность — чел., классы и строки 99.0, 99.9 — млн долл.) "
                     "и File B (млн долл.)")
    note(ws, ACC_T + 1, "¹ Классы 11.1–13.0: у счетов, финансируемых ассигнованиями, — прямые обязательства; у фондов (статья "
                        "«Фонд») — прямые и возмездные. Статьи: " + ", ".join(ARTS) + ". ² План = классы + оценка оплаты служащих "
                        "строки 2001 по формуле (3) «Методики определения ассигнований» (2001 × классы / 1001, не более 99.0 "
                        "возмездных); при отсутствии 1001 или классов — 2001 × ставка T3 (параметры), а при 1001 без классов — также "
                        "1001 × ставка T3; у фондов — классы. Серые "
                        "столбцы — формулы.", c2=20, height=36)
    for j, (k_, h_, w_, inp, f_) in enumerate(ACC_COLS, 1):
        put(ws, ACC_H, j, h_, bold=True, fill=HFILL if inp else CFILL, center=True)
        if j > 12:
            ws.column_dimensions[get_column_letter(j)].width = max(ws.column_dimensions[get_column_letter(j)].width or 0, w_)
    for i in range(cap):
        rr = a0 + i
        src = SCH[i] if (filled and i < nacc) else None
        for j, (k_, h_, w_, inp, f_) in enumerate(ACC_COLS, 1):
            if inp:
                val = None
                if src is not None:
                    raw = src[SCH_MAP[k_]]
                    if k_ in ("acc", "name", "svc", "sub", "art", "op8", "pg"):
                        val = raw or None
                    else:
                        val = None if raw == "" else (int(D(raw)) if D(raw) == D(raw).to_integral_value() else float(D(raw)))
                put(ws, rr, j, val, f_, fill=IFILL)
            else:
                A_ = lambda k: f"{AC[k]}{rr}"  # noqa: E731

                def plan(y):
                    n1, n2, cl, r9 = A_(f"n1_{y}"), A_(f"n2_{y}"), A_(f"cl_{y}"), A_(f"r99_{y}")
                    return (f'=IF({A_("acc")}="","",IF({A_("art")}="Фонд",{cl},{cl}+IF({n2}>0,IF(AND({n1}>0,{cl}>0),'
                            f'MIN({n2}*{cl}/{n1},{r9}),MIN({n2}*{p("rate" + y)},{r9})),0)'
                            f'+IF(AND({n1}>0,{cl}=0),{n1}*{p("rate" + y)},0)))')
                fx = {"N0": f'=IF({A_("acc")}="","",{A_("n1_0")}+{A_("n2_0")})', "P0": plan("0"), "P1": plan("1"),
                      "P2": plan("2"),
                      "c": f'=IF(OR({A_("acc")}="",N(${AC["N0"]}{rr})=0),"",{A_("fb")}/{A_("N0")}*1000)',
                      "s4": f'=IF({A_("c")}="","",IF({A_("c")}<{p("lo")},"ниже",IF({A_("c")}>{p("hi")},"выше","в диапазоне")))',
                      "d5": f'=IF(OR({A_("acc")}="",{A_("a999")}=""),"",{A_("fbAll")}-{A_("a999")})',
                      "p5": f'=IF(OR({A_("d5")}="",N({A_("a999")})=0),"",{A_("d5")}/{A_("a999")}*100)',
                      "s5": f'=IF({A_("p5")}="","",IF(ABS({A_("p5")})<=0.1,"≤ 0,1 %",IF(ABS({A_("d5")})<=1,"≤ 1 млн долл.",'
                            f'"вне допуска")))'}[k_]
                put(ws, rr, j, fx, f_, fill=CFILL)
    ws.freeze_panes = ws.cell(row=TAB_H + 1, column=4)
    return dict(PR=PR, TR=TR, CR=CR, CTL_RES=CTL_RES, IR=IR, AGR=AGR, a0=a0, a1=a1, ACC_H=ACC_H)


wb = Workbook()
ws = wb.active
ws.title = f"{T0} фин. г."
LAY = build_year(ws, True)
ws2 = wb.create_sheet("Шаблон")
build_year(ws2, False)

# ----------------------------------------------------------------------------- Счета (табл. 1)
ws = wb.create_sheet("Счета")
ws["A1"] = ("Таблица 1 — Счета видов ВС с гражданским персоналом (численность хотя бы в одном году выпуска) и печатные страницы "
            "«Приложения к бюджету» (выпуск на 2027 фин. г.); обновить по новому выпуску. Полный перечень счетов с классами "
            "11.1–13.0 (в т. ч. без численности) — ввод 2 листа года.")
ws["A1"].font = Font(bold=True)
ws["A1"].alignment = Alignment(wrap_text=True)
ws.merge_cells("A1:G1")
ws.row_dimensions[1].height = 44
header(ws, 3, ["Вид ВС", "в т. ч.", "Статья", "Счёт", "Наименование", "С. «Приложения»", "Форма OP-8"])
r = 4
ordr = {"СВ": 0, "ВМС": 1, "ВВС": 2, "ОМО": 3}
for x in sorted((x for x in SCH if any(int(x[f"n{l}_{y}"]) for l in ("1001", "2001", "3001") for y in ("2025", "2026", "2027"))),
                key=lambda x: (ordr.get(x["вид_ВС"], 9), ARTS.index(x["статья"]), x["счёт"])):
    for j, k in enumerate(("вид_ВС", "в_т_ч", "статья", "счёт", "наименование", "стр_Приложения", "форма_OP8"), 1):
        put(ws, r, j, x[k] or None)
    r += 1
for j, w in enumerate([8, 7, 13, 14, 60, 12, 11], 1):
    ws.column_dimensions[get_column_letter(j)].width = w

# ----------------------------------------------------------------------------- Адреса
ws = wb.create_sheet("Адреса")
ws["A1"] = ("Адреса показателей табл. 3: документ, таблица или форма, строка и столбец, страница выпуска на 2027 фин. г. "
            "(в следующих выпусках — по названию таблицы), набор данных проекта и место ввода в листе года")
ws["A1"].font = Font(bold=True)
header(ws, 3, ["Стр. табл. 3", "Показатель", "Документ", "Таблица, форма, раздел", "Строка, столбец", "Страница (выпуск на 2027)",
               "Набор данных проекта", "Ввод в листе года"])
APP = "«Приложение к бюджету правительства США» [3], глава Department of War (BUDGET-2027-APP-2-19.pdf)"
OVW = "Обзор статьи «БП и МТО войск» (Operation and Maintenance Overview) [1]"
FB = "USAspending.gov, File B (Account Breakdown by Program Activity & Object Class) [4], год t, период 12"
JB = "Бюджетные обоснования видов ВС (Justification Books) [2]"
NOB = "«Национальные оценки оборонного бюджета на t + 2 фин. г.» [5]"
ADDR = [
    ("1", "Численность с косвенным наймом", OVW, "раздел Civilian Personnel, таблица DoD Civilians by Organization, Type of Hire, "
     "and Appropriation", "строки Army, Navy, Air Force, Defense-Wide и итог; столбец факта t", "с. 86 файла",
     "data/op8/fte_by_component_fy2025.csv", "ввод 1, строка «ovw»"),
    ("2, 2.1, 18, 19", "N_s = 1001 + 2001 (t, t + 1, t + 2)", APP, "таблица Employment Summary каждого счёта (лист «Счета»)",
     "строки 1001, 2001; столбцы «t actual», «t + 1 est.», «t + 2 est.»", "по счетам — лист «Счета» (с. 248–331)",
     "data/appendix/appendix_fy2027_civilian_by_account.csv", "ввод 2, столбцы 1001, 2001"),
    ("2.2", "Справочно: распределительные счета", APP, "Employment Summary", "строка 3001", "с. 255 (097-0100)",
     "то же", "ввод 2, столбцы 3001"),
    ("3", "Косвенный найм (оценка)", "расчёт", "формула (2)", "стр. 1 − стр. 2", "—", "—", "—"),
    ("5–6.1, 9", "Показатели форм OP-8", JB + "; МО — " + OVW, "форма OP-8 Civilian Personnel Costs (МО — сводная форма)",
     "строки T1, T2, T3; столбцы a, b, c, d (по видам ВС — сумма форм статей)", "МО — с. 127 файла (печ. 122); видов ВС — "
     "поиск «Civilian Personnel Costs»", "data/op8/dod_summary_fy2025.csv", "ввод 1, строки op8_*"),
    ("7", "Военнослужащие регулярных сил", APP, "раздел Military Personnel, вводная часть, таблица Year-End Number, Active Forces",
     "строки Army, Navy, Marine Corps, Air Force, Space Force, Defense total; столбец «t actual»", "с. 235",
     "data/milpers/voennosl_po_vidam_vs_fy2025.csv", "ввод 1, строка «mil»"),
    ("10–13, 13.1, 14–17", "Обязательства по классам 11.1–13.0", FB, "выгрузка по счетам МО (agency 126), подфункция 051, "
     "множество J («Методика определения ассигнований», разд. 4)", "object_class_code 11.1–13.0; "
     "direct_or_reimbursable_funding_source; obligations_incurred; ending_period_of_availability (истекшие — < t)", "—",
     "data/usaspending/fileb_dod_fy2025_classes_by_account_subaccount.csv; сырая выгрузка sources/usaspending/raw/",
     "ввод 2, столбцы File B"),
    ("19.1, 20, 21", "План по «Приложению»", APP, "таблицы Object Classification и Employment Summary каждого счёта",
     "строки 11.1, 11.3, 11.5, 11.8, 12.1, 13.0 прямых обязательств (у фондов — прямых и возмездных), 99.0 возмездных, "
     "1001, 2001; столбцы «t actual», «t + 1 est.», «t + 2 est.»", "лист «Счета»", "data/appendix/appendix_fy2027_civilian_by_"
     "account.csv", "ввод 2, столбцы классов и 99.0"),
    ("19.2", "Поправка E2", "расчёт", "раздел 6, п. 2 методики", "N2001_t × классы_{t+1} / N2001_{t+1} / (1 + g_{t+1}) − "
     "классы_t (оборотный фонд ВМС)", "с. 326", "строка В1.ВМС.2025.E2 расчётной таблицы", "ввод 1, строка «E2»"),
    ("21.2–21.5", "Повышение окладов g", NOB + "; указы Президента № 14132, № 14368", "табл. 5-12 (факт), 5-2 (запрос); "
     "Schedule 1 (General Schedule)", "повышение с 1 января года", "EO 14368 — с. 3 файла (90 FR 60523)",
     "docs/knowledge_base_v1.2.md, табл. 8.1", "параметры g_t, g_{t+1}, g_{t+2}"),
    ("контроль К7", "Прямой найм по форме OP-8", OVW, "сводная форма OP-8 по МО", "строка T3, столбцы c, k; T4, c",
     "с. 127 файла", "data/op8/dod_summary_fy2025.csv", "ввод 1, строки op8_T3c, op8_T3k, op8_T4c"),
    ("контроль К9", "Итог File B по «Методике определения ассигнований»", "расчёт", "docs/methodology/metodika_finansirovaniya_v2.md, "
     "подразд. 5.2", "вариант Р, классы 11.1–13.0, D + R", "—", "data/reconciliation/fileb_distribution_fy2025_v1.1.csv",
     "ввод 1, строка ctlF"),
    ("сверка 5", "Итог обязательств счёта", APP + "; " + FB, "Object Classification; File B — все классы", "строка 99.9 «Total new "
     "obligations, unexpired accounts»; File B — действующие счета Казначейства", "лист «Счета»",
     "data/appendix/appendix_fy2027_oc_emp_all_lines.csv", "ввод 2, столбцы 99.9 и «все классы»"),
]
if RED == "1.2":
    _i = next(i for i, r in enumerate(ADDR) if r[0] == "21.2–21.5")
    ADDR[_i] = ("21.2–21.5", "Повышение окладов g", "письма Президента об альтернативных планах повышения окладов [8]; "
                "указы Президента № 14132, № 14368; " + NOB, "письмо (5 U.S.C. § 5303(b), § 5304a); Schedule 1 (General "
                "Schedule) указа; табл. 5-12, 5-2", "повышение с 1 января года",
                "DCPD-202400737 — с. 1; H. Doc. 119-87 и H. Doc. 119-189 — с. 3 файла; EO 14368 — с. 3 файла (90 FR 60523)",
                "sources/law/ (DCPD-202400737, HDoc119-87, HDoc119-189); sources/milpers/EO14132…, EO14368…",
                "параметры g_t, g_{t+1}, g_{t+2}")
r = 4
for row in ADDR:
    for j, x in enumerate(row, 1):
        put(ws, r, j, x)
    r += 1
for j, w in enumerate([12, 28, 40, 40, 44, 18, 36, 24], 1):
    ws.column_dimensions[get_column_letter(j)].width = w

# ----------------------------------------------------------------------------- Ряды
ws = wb.create_sheet("Ряды")
ws["A1"] = ("Ряды по годам: точные значения листов года (база для строк 22–23 следующего года — вводятся в «Ввод 1», строки N0 "
            "и A0, без пересчёта). Для нового года добавить столбец со ссылками на новый лист.")
ws["A1"].font = Font(bold=True)
ws["A1"].alignment = Alignment(wrap_text=True)
ws.merge_cells("A1:F1")
ws.row_dimensions[1].height = 32
header(ws, 3, ["Показатель", "Вид ВС", "Ед.", f"{T0}", f"{T0 + 1}", f"{T0 + 2}"])
r = 4
sh = f"'{T0} фин. г.'"
for key, nm, unit in (("N", "N_s (стр. 2)", "чел."), ("F", "Ассигнования (стр. 14)", "млн долл."),
                      ("Fexp", "в т. ч. истекшие счета (стр. 14.2)", "млн долл."), ("P1", "План t + 1 (стр. 20)", "млн долл.")):
    for s in SERV:
        put(ws, r, 1, nm)
        put(ws, r, 2, s)
        put(ws, r, 3, unit)
        put(ws, r, 4, f"={sh}!{COL[s]}{LAY['AGR'][key]}", NF1 if unit != "чел." else NF0)
        put(ws, r, 5, None, fill=IFILL)
        put(ws, r, 6, None, fill=IFILL)
        r += 1
for j, w in enumerate([34, 8, 10, 14, 14, 14], 1):
    ws.column_dimensions[get_column_letter(j)].width = w

# формулы без сохранённых значений: Excel и LibreOffice пересчитывают книгу при открытии
wb.calculation = CalcProperties(fullCalcOnLoad=True)
wb.save(A.out_xlsx)
sys.stdout.write(MD)
print(f"\nфайлы: {A.out_md}, {A.out_xlsx}; строк ввода 2: {len(SCH)}; раскладка листа: табл. 3 — строки "
      f"{min(LAY['TR'].values())}–{max(LAY['TR'].values())}, контроль — {min(LAY['CR'].values())}–{LAY['CTL_RES']}, "
      f"ввод 2 — {LAY['a0']}–{LAY['a1']}")
