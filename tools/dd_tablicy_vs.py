#!/usr/bin/env python3
"""Презентационные таблицы денежного довольствия (ДД) военнослужащих США по видам ВС.

Читает расчётную таблицу data/milpers/dd_po_vidam_vs.csv (tools/dd_po_vidam_vs.py) — все числа берутся из неё по id;
страницы источников для листа «Адреса» — из наборов data/milpers (строки M-1 и «Приложение»).
Пишет:
  - data/milpers/dd_tablicy_po_vidam_vs.md — таблицы для методики (pipe-таблицы pandoc): по одной на каждый вид ВС
    регулярных сил (элементы ДД), таблица резервов и Национальной гвардии, сводная таблица по видам ВС;
  - docs/methodology/dd_tablicy_po_vidam_vs.xlsx — листы «СВ», «ВМС», «МП», «ВВС», «КС», «Резервы и НГ», «Сводная»,
    «Шаблон» (форма для следующего года с формулами), «Адреса» (документ, страница, строка M-1 каждого показателя).

Оформление Markdown: ширина столбцов задаётся числом дефисов в разделительной строке (№ — 3, показатель — 30,
числовые — по 10: при 7 числовых столбцах числа до 5 знаков и с запятой не переносятся в docx, проверено сборкой
tools/build_docx.py); числа — с запятой, неразрывный пробел для разрядов только от 10 000, «—» — нет значения.
Суммы в таблицах видов ВС — млн долл.: целые, если в таблице есть суммы от 10 000 млн долл. (значения меньше 1 млн —
с одним знаком), иначе с одним знаком.

Запуск: python3 -I tools/dd_tablicy_vs.py
"""
import csv
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)

CALC = ROOT / "data/milpers/dd_po_vidam_vs.csv"
F_K1 = ROOT / "data/milpers/m1_elements_fy2027_request_hrpt119-715.csv"
F_K2 = ROOT / "data/milpers/m1_elements_fy2026_enacted_jes.csv"
F_LINES = ROOT / "data/milpers/appendix_fy2027_milpers_lines.csv"
OUT_MD = ROOT / "data/milpers/dd_tablicy_po_vidam_vs.md"
OUT_XLSX = ROOT / "docs/methodology/dd_tablicy_po_vidam_vs.xlsx"
NB = " "
D = Decimal

VAL, ROW = {}, {}
with open(CALC, encoding="utf-8") as f:
    for x in csv.DictReader(f):
        ROW[x["id"]] = x
        VAL[x["id"]] = D(x["значение_точно"]) if x["значение_точно"] not in ("", None) else None


def v(id_, scale=1):
    if id_ not in VAL:
        raise SystemExit(f"нет строки {id_} в {CALC}")
    x = VAL[id_]
    return None if x is None else x * D(str(scale))


def vo(id_, scale=1):
    """То же, но без ошибки, если строки нет (элемент у вида ВС отсутствует)."""
    return v(id_, scale) if id_ in VAL else None


def fmt(x, p=1, zero_dash=True, small_p=None):
    if x is None:
        return "—"
    x = D(x)
    if zero_dash and x == 0:
        return "—"
    if small_p is not None and abs(x) < 1:
        p = small_p
    s = civcalc.r(x, p)
    if s.startswith("−") and not any(c in "123456789" for c in s):
        s = s[1:]
    return s.replace(" ", NB)


def rnd(x, p=1):
    return None if x is None else float(round(D(x), p))


# ----------------------------------------------------------------------------- страницы источников
def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


ACC = {"СВ": "021-2010", "ВМС": "017-1453", "МП": "017-1105", "ВВС": "057-3500", "КС": "057-3510",
       "СВр": "021-2070", "ВМСр": "017-1405", "МПр": "017-1108", "ВВСр": "057-3700", "СВнг": "021-2060",
       "ВВСнг": "057-3850"}
MED = {"СВ": "021-1004", "ВМС": "017-1000", "МП": "017-1001", "ВВС": "057-1007", "КС": "057-1010",
       "СВр": "021-1005", "ВМСр": "017-1002", "МПр": "017-1003", "ВВСр": "057-1008", "СВнг": "021-1006",
       "ВВСнг": "057-1009"}
PAGES = {}
for tag, path in (("K1", F_K1), ("K2", F_K2)):
    for x in read(path):
        PAGES.setdefault((tag, x["код_счёта"]), set()).add((int(x["стр_файла"]), x["стр_печатная"]))
for x in read(F_LINES):
    if x["page"]:
        PAGES.setdefault(("APP", x["account_code"]), set()).add((int(x["page"]), x["printed_page"]))


def pg(tag, acct, printed=True):
    ps = sorted(PAGES[(tag, acct)])
    sel = [p[1] if printed else str(p[0]) for p in ps]
    return sel[0] if len(sel) == 1 else f"{sel[0]}–{sel[-1]}"


# ----------------------------------------------------------------------------- таблицы видов ВС
SVC_NAME = {"СВ": "сухопутные войска (СВ)", "ВМС": "военно-морские силы (ВМС; без морской пехоты)",
            "МП": "морская пехота (МП)", "ВВС": "военно-воздушные силы (ВВС; без Космических сил)",
            "КС": "Космические силы (КС)"}
HEAD_SVC = ["Офицеры, 2027", "Рядовой и сержантский состав, 2027", "Всего, 2027", "Всего, 2026", "Изменение, %",
            "Доля в итоге счёта, 2027, %", "На 1 чел., 2027, тыс. долл."]
# в Markdown/docx — краткие заголовки: при ширине числового столбца ~1,6 см слова длиннее 6 знаков переносятся по буквам
HEAD_SVC_MD = ["Офиц., 2027", "Ряд. и серж. сост., 2027", "Всего, 2027", "Всего, 2026", "Изм., %", "Доля, %",
               "На 1 чел., тыс. долл."]
# (№, показатель, код элемента в расчётной таблице, есть ли разбивка офицеры / рядовой состав, строки M-1)
AMT_ROWS = [
    ("", "**Регулярное денежное довольствие (бюджетный аналог RMC)**"),
    ("1", "Базовый оклад", "basic", True, "5, 60"),
    ("2", "Пособие на жильё (BAH)", "bah", True, "25, 80"),
    ("3", "Пособие на питание (BAS)", "bas", True, "30, 115"),
    ("4", "Итого бюджетный аналог RMC (стр. 1–3)", "rmc", True, "—"),
    ("", "**Другие выплаты и пособия**"),
    ("5", "Питание в натуральной форме и доп. пособие на питание семьям", "sik", True, "120, 121"),
    ("6", "Поощрительные выплаты", "inc", True, "35, 85"),
    ("7", "Специальные выплаты", "spec", True, "40, 90"),
    ("8", "Прочие пособия", "allow", True, "45, 95"),
    ("9", "Выходные пособия", "sep", True, "50, 100"),
    ("", "**Отчисления государства-работодателя**"),
    ("10", "Начисления в пенсионный фонд", "rpa", True, "10, 65"),
    ("11", "Встречные взносы в Сберегательный план (TSP)", "tsp", True, "11, 66"),
    ("12", "Взносы на социальное страхование", "sst", True, "55, 105"),
    ("13", "**ДД офицеров и рядового состава** (стр. 1–3, 5–12)", "dd", True, "подстатьи 1, 2, 4"),
    ("", "**Расходы, не зависящие напрямую от численности (R)**"),
    ("14", "Курсанты военных академий", "cadets", False, "110"),
    ("15", "Переезды к новому месту службы", "pcs", False, "125–165"),
    ("16", "Прочие расходы на военнослужащих", "other", False, "170–219"),
    ("17", "Возмещаемые расходы (вычитаются)", "reimb", False, "Less Reimbursables"),
    ("18", "Нераспределённая корректировка", "undist", False, "Undistributed Adjustment"),
    ("19", "**Итог счёта — ассигнование** (стр. 13–18)", "title1", False, "Total, Title I"),
    ("20", "Начисления TRICARE", "tricare", True, "300"),
    ("21", "**ДД с начислениями** (стр. 19 + 20)", "total", False, "Total"),
]
PP_CODES = {"basic", "bah", "bas", "rmc", "sik", "inc", "spec", "allow", "sep", "rpa", "tsp", "sst", "dd", "tricare",
            "title1", "total"}
# (№, показатель, шаблон id по категориям (y, cat) или None, только «всего», id изменения, знаков)
PP_ROWS = [
    ("", "**Численность и показатели на одного военнослужащего**"),
    ("22", "Средняя численность (оценка), тыс. чел.", "Б.{g}.N.{y}.{c}", False, "Б.{g}.N.изм.всего", 1, 0.001),
    ("23", "Средний базовый оклад b, тыс. долл.", "Г.{g}.{y}.b.{c}", False, "Г.{g}.изм.b.всего", 1, 1),
    ("24", "ДД офицеров и рядового состава (стр. 13) на 1 чел., тыс. долл.", "В.{g}.{y}.dd.{c}.на1", False,
     "В.{g}.изм.dd.всего.на1", 1, 1),
    ("25", "Бюджетный аналог RMC (стр. 4) на 1 чел., тыс. долл.", "В.{g}.{y}.rmc.{c}.на1", False,
     "В.{g}.изм.rmc.всего.на1", 1, 1),
    ("26", "ДД с начислениями без R (стр. 13 + 20) на 1 чел., тыс. долл.", "В.{g}.{y}.noR.{c}.на1", False,
     "В.{g}.изм.noR.всего.на1", 1, 1),
    ("27", "ДД с начислениями (стр. 21) на 1 чел., тыс. долл.", "В.{g}.{y}.total.{c}.на1", True,
     "В.{g}.изм.total.всего.на1", 1, 1),
]


def svc_rows(g):
    """Строки таблицы вида ВС: список (№, показатель, [7 значений], точность сумм) + данные для Excel."""
    amts = []
    for row in AMT_ROWS:
        if len(row) == 2:
            continue
        code = row[2]
        for c in ("оф", "рс", "всего"):
            x = vo(f"А.{g}.2027.{code}.{c}", D("0.001"))
            if x is not None:
                amts.append(abs(x))
    p = 0 if max(amts) >= 10000 else 1
    out = []
    for row in AMT_ROWS:
        if len(row) == 2:
            out.append((row[0], row[1], None, None, None))
            continue
        num, name, code, split, lines = row
        cells = []
        for c in ("оф", "рс"):
            cells.append(vo(f"А.{g}.2027.{code}.{c}", D("0.001")) if split else None)
        cells.append(v(f"А.{g}.2027.{code}.всего", D("0.001")))
        cells.append(v(f"А.{g}.2026.{code}.всего", D("0.001")))
        cells.append(v(f"А.{g}.изм.{code}.всего"))
        absent = not cells[2]  # элемента у вида ВС нет (нет строки M-1 или сумма 0) -> доля и «на 1 чел.» — «—»
        cells.append(None if absent else v(f"А.{g}.2027.{code}.всего.доля"))
        cells.append(v(f"В.{g}.2027.{code}.всего.на1") if (code in PP_CODES and not absent) else None)
        kinds = ["amt"] * 4 + ["pct", "pct", "pp"]
        label = f"{name} ({'стр. ' + lines if lines[0].isdigit() else lines})" if lines != "—" else name
        out.append((num, label, cells, kinds, f"А.{g}.2027.{code}.*"))
    for num_name in PP_ROWS:
        if len(num_name) == 2:
            out.append((num_name[0], num_name[1], None, None, None))
            continue
        num, name, tmpl, only_total, ch, pr, sc = num_name
        cells = []
        for c in ("оф", "рс", "всего"):
            cells.append(None if (only_total and c != "всего") else v(tmpl.format(g=g, y="2027", c=c), sc))
        cells.append(v(tmpl.format(g=g, y="2026", c="всего"), sc))
        cells.append(v(ch.format(g=g)))
        cells += [None, None]
        out.append((num, name, cells, ["x1"] * 4 + ["pct", "pct", "pp"], tmpl.format(g=g, y="2027", c="*")))
    return out, p


def cell_txt(x, kind, p):
    if kind == "amt":
        return fmt(x, p, small_p=1 if p == 0 else None)
    if kind == "pct":
        if x is None:
            return "—"
        return fmt(x, 1, zero_dash=False)
    return fmt(x, 1, zero_dash=False) if x is not None else "—"


def md_table(head, rows_txt, caption):
    sep = "|:-----|:" + "-" * 23 + "|" + ("-" * 9 + ":|") * len(head)
    lines = [f"Table: {caption}", "", "| № | Показатель | " + " | ".join(head) + " |", sep]
    for num, label, cells in rows_txt:
        if cells is None:
            lines.append(f"| | {label} |" + " |" * len(head))
        else:
            lines.append(f"| {num} | {label} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def pages_note(g):
    a = ACC[g]
    return (f"запрос на 2027 фин. г. — доклад H. Rept. 119-715, с. {pg('K1', a)}; закон на 2026 фин. г. — совместное "
            f"пояснительное заявление к P.L. 119-75, с. {pg('K2', a)} (печатные номера; строки M-1 счёта {a})")


MD = []
MD.append("# Денежное довольствие военнослужащих США по видам ВС: таблицы выплат и надбавок (2026–2027 фин. гг.)\n")
MD.append("Расчётная таблица — `data/milpers/dd_po_vidam_vs.csv` (скрипт `tools/dd_po_vidam_vs.py`); таблицы построены "
          "скриптом `tools/dd_tablicy_vs.py`. Финансовый год (фин. г.) начинается 1 октября предыдущего календарного года. "
          "2027 — запрос (Budget Request), 2026 — закон (Final Bill), 2025 — факт. Средняя численность — оценка: "
          "полусумма численности на конец предыдущего и текущего года по «Приложению к бюджету США на 2027 фин. г.» "
          "(с. 235); курсанты в знаменатель не входят. «—» — показателя нет.\n")
XL_SVC = {}
tno = 0
for g in ("СВ", "ВМС", "МП", "ВВС", "КС"):
    tno += 1
    rows, p = svc_rows(g)
    XL_SVC[g] = (rows, p)
    txt = []
    for num, label, cells, kinds, _ in rows:
        if cells is None:
            txt.append((num, label, None))
        else:
            txt.append((num, label, [cell_txt(x, k, p) for x, k in zip(cells, kinds)]))
    unit = "млн долл." + ("" if p else "")
    MD.append(md_table(HEAD_SVC_MD, txt, f"Таблица {tno} — Денежное довольствие военнослужащих регулярных сил: "
                                      f"{SVC_NAME[g]}, млн долл."))
    MD.append("")
    prec = ("суммы округлены до целых млн долл. (менее 1 млн — с одним знаком)" if p == 0 else
            "суммы — млн долл. с одним знаком")
    MD.append(f"Примечание: {pages_note(g)}; численность — «Приложение к бюджету США на 2027 фин. г.», с. 235. {prec.capitalize()}. "
              "Офиц. — офицеры; ряд. и серж. сост. — рядовой и сержантский состав; изм. — изменение 2027 г. к 2026 г. "
              "Доля — в процентах итога счёта (стр. 19) в 2027 г.; начисления TRICARE (стр. 20) — сверх итога счёта, "
              "поэтому доля стр. 21 больше 100 %. «На 1 чел.» — 2027 г., сумма столбца «Всего» / средняя численность "
              "офицеров и рядового состава (без курсантов); в стр. 22–27 столбцы «Офиц.» и «Ряд. и серж. сост.» — на 1 офицера "
              "(подстатья 1) и на 1 военнослужащего рядового и сержантского состава (подстатьи 2 и 4). Расчёт — строки "
              f"А.{g}.*, Б.{g}.*, В.{g}.*, Г.{g}.* расчётной таблицы.\n")

# ----------------------------------------------------------------------------- резервы и НГ
RES_COLS = [("СВр", "Резерв СВ"), ("СВнг", "НГ СВ"), ("ВМСр", "Резерв ВМС"), ("МПр", "Резерв МП"), ("ВВСр", "Резерв ВВС"),
            ("ВВСнг", "НГ ВВС"), ("РЕЗ", "Всего")]
LNAME = {10: "Pay Group A: сборы 15 дней и тренировки", 20: "Pay Group B: замещение военнослужащих регулярных сил",
         30: "Pay Group F: начальная подготовка новобранцев", 40: "Pay Group P: новобранцы до начальной подготовки",
         60: "Мобилизационная подготовка", 70: "Школьное обучение", 80: "Специальная подготовка",
         90: "Административное обеспечение и сопровождение (Administration and Support)",
         94: "Встречные взносы в TSP", 95: "Курсы командиров взводов (МП)", 100: "Льготы на образование",
         120: "Стипендии медицинского профиля", 130: "Прочие программы (адм. обеспечение)"}
RES_ROWS = [("", "**Строки M-1, 2027 (запрос), млн долл.**")]
for i, l in enumerate(LNAME, 1):
    RES_ROWS.append((str(i), f"{LNAME[l]} (стр. {l})", "Ж.{k}.2027.L" + str(l), D("0.001"), "amt"))
n = len(LNAME)
RES_ROWS += [
    (str(n + 1), "Нераспределённая корректировка", "Ж.{k}.2027.undist", D("0.001"), "amt"),
    ("", "**Итоги, млн долл.**"),
    (str(n + 2), "Ассигнование (раздел I), 2027 (запрос)", "Ж.{k}.2027.title1", D("0.001"), "amt"),
    (str(n + 3), "то же, 2026 (закон)", "Ж.{k}.2026.title1", D("0.001"), "amt"),
    (str(n + 4), "Изменение ассигнования, %", "Ж.{k}.изм.title1", 1, "pct"),
    (str(n + 5), "Начисления TRICARE, 2027 (стр. 300)", "Ж.{k}.2027.tricare", D("0.001"), "amt"),
    (str(n + 6), "ДД с начислениями, 2027", "Ж.{k}.2027.total", D("0.001"), "amt"),
    (str(n + 7), "то же, 2026", "Ж.{k}.2026.total", D("0.001"), "amt"),
    (str(n + 8), "Изменение ДД с начислениями, %", "Ж.{k}.изм.total", 1, "pct"),
    ("", "**Численность и показатели на одного военнослужащего**"),
    (str(n + 9), "Отобранный резерв на конец 2027 г. (запрос), тыс. чел.", "Ж.{k}.ES.2027", D("0.001"), "x1"),
    (str(n + 10), "то же, на конец 2026 г. (оценка), тыс. чел.", "Ж.{k}.ES.2026", D("0.001"), "x1"),
    (str(n + 11), "ДД с начислениями на 1 военнослужащего, 2027, тыс. долл.", "Ж.{k}.2027.total.на1", 1, "x1"),
    (str(n + 12), "то же, 2026, тыс. долл.", "Ж.{k}.2026.total.на1", 1, "x1"),
    (str(n + 13), "Доля стр. 90 (Administration and Support) в ассигновании, 2027, %", "Ж.{k}.2027.L90.доля", 1, "pct"),
    (str(n + 14), "Доля стр. 10 (Pay Group A) в ассигновании, 2027, %", "Ж.{k}.2027.L10.доля", 1, "pct"),
    (str(n + 15), "Взносы в TSP на 1 военнослужащего, 2027, долл.", "Ж.{k}.2027.tsp.на1", 1, "int"),
]


def res_rows():
    out = []
    for row in RES_ROWS:
        if len(row) == 2:
            out.append((row[0], row[1], None, None))
            continue
        num, name, tmpl, sc, kind = row
        cells = [vo(tmpl.format(k=k), sc) for k, _ in RES_COLS]
        out.append((num, name, cells, kind))
    return out


RR = res_rows()
tno += 1
txt = []
for num, name, cells, kind in RR:
    if cells is None:
        txt.append((num, name, None))
    elif kind == "amt":
        txt.append((num, name, [fmt(x, 0, small_p=1) for x in cells]))
    elif kind == "int":
        txt.append((num, name, [fmt(x, 0) for x in cells]))
    else:
        txt.append((num, name, [fmt(x, 1, zero_dash=False) if x is not None else "—" for x in cells]))
MD.append(md_table([c for _, c in RES_COLS], txt, f"Таблица {tno} — Денежное довольствие военнослужащих резервов и "
                                                  "Национальной гвардии (НГ) по видам подготовки, млн долл."))
MD.append("")
MD.append("Примечание: строки M-1 резервов и НГ построены по видам подготовки, а не по элементам ДД; единственный элемент "
          "отдельной строкой — взносы в TSP (стр. 94). Запрос на 2027 фин. г. — H. Rept. 119-715, с. "
          f"{pg('K1', ACC['СВр'])}–{pg('K1', ACC['ВВСнг']).split('–')[-1]}; закон на 2026 фин. г. — JES, с. "
          f"{pg('K2', ACC['СВр'])}–{pg('K2', ACC['ВВСнг']).split('–')[-1]}; численность отобранного резерва (Selected Reserve) — "
          "«Приложение к бюджету США на 2027 фин. г.», с. 235–236 (включает военнослужащих на постоянной действительной "
          "службе, чьё ДД — в стр. 90). Суммы округлены до целых млн долл. (менее 1 млн — с одним знаком). На 1 "
          "военнослужащего — по численности на конец года. Расчёт — строки Ж.* расчётной таблицы.\n")

# ----------------------------------------------------------------------------- сводная таблица
SUM_COLS = [("СВ", "СВ"), ("ВМС", "ВМС"), ("МП", "МП"), ("ВВС", "ВВС"), ("КС", "КС"), ("РЕЗ", "Резервы и НГ"),
            ("МО", "МО")]
B = D("0.000001")  # тыс. долл. -> млрд долл.
M = D("0.001")     # млн -> млрд; чел. -> тыс. чел.; тыс. -> млн


def S(reg, res=None, mo=None, sc=1, kind="x1"):
    return (reg, res, mo, sc, kind)


SUM_ROWS = [
    ("", "**Численность, тыс. чел.**", None),
    ("1", "На конец 2025 фин. г. (факт)", S("Б.{g}.ES.2025.итог", "Ж.РЕЗ.ES.2025", "З.МО.ES.2025", M)),
    ("2", "На конец 2026 фин. г. (оценка)", S("Б.{g}.ES.2026.итог", "Ж.РЕЗ.ES.2026", "З.МО.ES.2026", M)),
    ("3", "На конец 2027 фин. г. (запрос)", S("Б.{g}.ES.2027.итог", "Ж.РЕЗ.ES.2027", "З.МО.ES.2027", M)),
    ("3.1", "в т. ч. офицеры, 2027 («МО» — регулярные силы)", S("Б.{g}.ES.2027.оф", None, "Б.РЕГ.ES.2027.оф", M)),
    ("3.2", "рядовой и сержантский состав, 2027 («МО» — регулярные силы)",
     S("Б.{g}.ES.2027.рс", None, "Б.РЕГ.ES.2027.рс", M)),
    ("4", "Средняя численность 2027 (оценка; регулярные силы — без курсантов; «МО» — регулярные силы)",
     S("Б.{g}.N.2027.всего", "Ж.РЕЗ.N.2027", "Б.РЕГ.N.2027.всего", M)),
    ("", "**Денежное довольствие, млрд долл.**", None),
    ("5", "Ассигнование (раздел I), 2026 (закон)", S("А.{g}.2026.title1.всего", "Ж.РЕЗ.2026.title1", "З.МО.2026.title1", B)),
    ("6", "то же, 2027 (запрос)", S("А.{g}.2027.title1.всего", "Ж.РЕЗ.2027.title1", "З.МО.2027.title1", B)),
    ("7", "Начисления TRICARE, 2027", S("А.{g}.2027.tricare.всего", "Ж.РЕЗ.2027.tricare", "З.МО.2027.tricare", B)),
    ("8", "ДД с начислениями, 2026 (закон)", S("А.{g}.2026.total.всего", "Ж.РЕЗ.2026.total", "З.МО.2026.total", B)),
    ("9", "ДД с начислениями, 2027 (запрос)", S("А.{g}.2027.total.всего", "Ж.РЕЗ.2027.total", "З.МО.2027.total", B)),
    ("10", "Изменение ДД с начислениями, %", S("А.{g}.изм.total.всего", "Ж.РЕЗ.изм.total", "З.МО.изм.total", 1, "pct")),
    ("", "**Элементы ДД регулярных сил, 2027 (запрос), млрд долл.** (столбец «МО» — регулярные силы)", None),
    ("11", "Базовый оклад", S("А.{g}.2027.basic.всего", None, "А.РЕГ.2027.basic.всего", B)),
    ("12", "Пособие на жильё (BAH)", S("А.{g}.2027.bah.всего", None, "А.РЕГ.2027.bah.всего", B)),
    ("13", "Пособие на питание (BAS) и питание в натуральной форме",
     S("А.{g}.2027.grp_пит.всего", None, "А.РЕГ.2027.grp_пит.всего", B)),
    ("14", "Поощрительные и специальные выплаты", S("А.{g}.2027.grp_сп.всего", None, "А.РЕГ.2027.grp_сп.всего", B)),
    ("15", "Прочие и выходные пособия", S("А.{g}.2027.grp_проч.всего", None, "А.РЕГ.2027.grp_проч.всего", B)),
    ("16", "Пенсионный фонд, TSP, социальное страхование",
     S("А.{g}.2027.grp_отч.всего", None, "А.РЕГ.2027.grp_отч.всего", B)),
    ("17", "R: курсанты, переезды, прочие, возмещаемые, корректировки", S("А.{g}.2027.R.всего", None, "А.РЕГ.2027.R.всего", B)),
    ("", "**На одного военнослужащего, 2027, тыс. долл.** (резервы и НГ — на 1 военнослужащего отобранного резерва; "
         "столбец «МО» — регулярные силы)", None),
    ("18", "Средний базовый оклад b", S("Г.{g}.2027.b.всего", None, "Г.РЕГ.2027.b.всего")),
    ("19", "ДД офицеров и рядового состава (подстатьи 1, 2, 4)", S("В.{g}.2027.dd.всего.на1", None, "В.РЕГ.2027.dd.всего.на1")),
    ("20", "ДД с начислениями", S("В.{g}.2027.total.всего.на1", "Ж.РЕЗ.2027.total.на1", "В.РЕГ.2027.total.всего.на1")),
    ("21", "Бюджетный аналог RMC (оклад + BAH + BAS): офицеры", S("В.{g}.2027.rmc.оф.на1", None, "В.РЕГ.2027.rmc.оф.на1")),
    ("22", "то же: рядовой и сержантский состав", S("В.{g}.2027.rmc.рс.на1", None, "В.РЕГ.2027.rmc.рс.на1")),
    ("23", "RMC по «Приложению» (с. 235), более: офицеры", S(None, None, "В.РЕГ.2027.rmc.оф.App")),
    ("24", "то же: рядовой и сержантский состав", S(None, None, "В.РЕГ.2027.rmc.рс.App")),
    ("", "**Коэффициенты модели, 2027 (доли оклада)**", None),
    ("25", "k_жил (BAH)", S("Г.{g}.2027.k_жил.всего", None, "Г.РЕГ.2027.k_жил.всего", 1, "k")),
    ("26", "k_пит (BAS и питание в натуральной форме)", S("Г.{g}.2027.k_пит.всего", None, "Г.РЕГ.2027.k_пит.всего", 1, "k")),
    ("27", "k_сп (поощрительные и специальные выплаты)", S("Г.{g}.2027.k_сп.всего", None, "Г.РЕГ.2027.k_сп.всего", 1, "k")),
    ("28", "k_проч (прочие и выходные пособия)", S("Г.{g}.2027.k_проч.всего", None, "Г.РЕГ.2027.k_проч.всего", 1, "k")),
    ("29", "k_отч (пенсионный фонд, TSP, соц. страхование, TRICARE)",
     S("Г.{g}.2027.k_отч.всего", None, "Г.РЕГ.2027.k_отч.всего", 1, "k")),
    ("30", "Σk, 2027", S("Г.{g}.2027.Σk.всего", None, "Г.РЕГ.2027.Σk.всего", 1, "k")),
    ("31", "Σk, 2026", S("Г.{g}.2026.Σk.всего", None, "Г.РЕГ.2026.Σk.всего", 1, "k")),
    ("", "**Рост 2027 к 2026** (столбец «МО» — регулярные силы)", None),
    ("32", "Рост среднего оклада b, % (ожидаемый рост ставок — 5,6 %)", S("Д.{g}.b_рост.всего", None, "Д.РЕГ.b_рост.всего", 1, "pct")),
    ("33", "Прирост ДД с начислениями, млрд долл.", S("Д.{g}.безR.dДД", "Ж.РЕЗ.Δ.total", "Д.РЕГ.безR.dДД", B)),
    ("34", "в т. ч. за счёт средней численности", S("Д.{g}.безR.dA_N", None, "Д.РЕГ.безR.dA_N", B)),
    ("35", "за счёт ДД на 1 чел. (без R)", S("Д.{g}.безR.dA_c", None, "Д.РЕГ.безR.dA_c", B)),
    ("36", "за счёт изменения R", S("Д.{g}.безR.dR", None, "Д.РЕГ.безR.dR", B)),
    ("37", "Начисления в пенсионный фонд, % оклада: 2026", S("Д.{g}.rpa_pct.2026.всего", None, "Д.РЕГ.rpa_pct.2026.всего", 1, "pct")),
    ("38", "то же: 2027", S("Д.{g}.rpa_pct.2027.всего", None, "Д.РЕГ.rpa_pct.2027.всего", 1, "pct")),
    ("", "**Факт 2025 фин. г.** («Приложение»; File B)", None),
    ("39", "Обязательства (0900), млрд долл.", S("Е.{g}.2025.App.0900", "Е.РЕЗ.2025.App.0900", "Е.МО.2025.App.0900", M)),
    ("40", "Начисления TRICARE, млрд долл.", S("Е.{g}.2025.App.tricare", "Е.РЕЗ.2025.App.tricare", "Е.МО.2025.App.tricare", M)),
    ("41", "ДД с начислениями (прямые обязательства 0799, у резервов и НГ — 0001, + TRICARE), млрд долл.",
     S("Е.{g}.2025.App.dd_dir", "Е.РЕЗ.2025.App.dd_dir", "Е.МО.2025.App.dd_dir", M)),
    ("42", "File B: обязательства (D + R), млрд долл.", S("Е.{g}.2025.FB.0900", "Е.РЕЗ.2025.FB.0900", "Е.МО.2025.FB.0900", M)),
    ("43", "File B минус «Приложение» (0900), млн долл.", S("Е.{g}.2025.разн.0900", "Е.РЕЗ.2025.разн.0900", "Е.МО.2025.разн.0900", 1, "pct")),
    ("44", "ДД с начислениями на 1 чел. (по численности на конец года — приближение; «МО» — регулярные силы), тыс. долл.",
     S("Е.{g}.2025.на1.full", "Е.РЕЗ.2025.на1.full", "Е.РЕГ.2025.на1.full")),
]


def sum_cells(spec):
    reg, res, mo, sc, kind = spec
    out = []
    for key, _ in SUM_COLS:
        if key == "РЕЗ":
            tmpl = res
        elif key == "МО":
            tmpl = mo
        else:
            tmpl = reg
        out.append(None if tmpl is None else vo(tmpl.format(g=key), sc))
    return out


tno += 1
txt, XL_SUM = [], []
for num, name, spec in SUM_ROWS:
    if spec is None:
        txt.append((num, name, None))
        XL_SUM.append((num, name, None, None, None))
        continue
    cells = sum_cells(spec)
    kind = spec[4]
    if kind == "k":
        c_txt = [fmt(x, 3, zero_dash=False) if x is not None else "—" for x in cells]
    elif kind == "pct":
        c_txt = [fmt(x, 1, zero_dash=False) if x is not None else "—" for x in cells]
    else:
        c_txt = [fmt(x, 1, zero_dash=False) if x is not None else "—" for x in cells]
    txt.append((num, name, c_txt))
    XL_SUM.append((num, name, cells, kind, spec))
MD.append(md_table([c.replace("Резервы и НГ", "Рез. и НГ") for _, c in SUM_COLS], txt, f"Таблица {tno} — Сводная таблица денежного довольствия "
                                                  "военнослужащих по видам ВС (заполняется ежегодно)"))
MD.append("")
MD.append("Примечание: Рез. и НГ — резервы и Национальная гвардия. ВМС — без МП, ВВС — без КС (у МП и КС собственные счета статьи «Содержание военнослужащих»; "
          "министерство ВМС = ВМС + МП, министерство ВВС = ВВС + КС — строки «МинВМС», «МинВВС» расчётной таблицы). "
          "Численность регулярных сил на конец года включает курсантов военных академий (СВ, ВМС, ВВС); резервы и НГ — "
          "отобранный резерв (Selected Reserve). 2026 — закон (JES к P.L. 119-75), 2027 — запрос (H. Rept. 119-715); "
          "начисления TRICARE 2026 г. по JES на 10 млн долл. больше, чем во вводной части «Приложения» (193 280,3 против "
          "193 270 млн долл.). Ожидаемый рост ставок оклада в 2027 фин. г. — 0,25 · 3,8 + 0,75 · 6,2 = 5,6 % (повышение "
          "с 1 января 2026 г. — 3,8 %, JES, с. 23; с 1 января 2027 г. — 7/6/5 %, в среднем 6,2 %, «Приложение», с. 235; "
          "CRS IN12706, с. 2). RMC по «Приложению» включает стоимость предоставленного жилья и налоговую выгоду, которых "
          "нет в бюджете ДД. Факт 2025 г. — «Приложение», с. 236–247, и USAspending.gov (File B, действующие TAS). "
          "Расчёт — строки А–З расчётной таблицы.\n")

with open(OUT_MD, "w", encoding="utf-8") as f:
    f.write("\n".join(MD))

# ============================================================================= Excel
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

thin = Side(style="thin", color="999999")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFILL = PatternFill("solid", fgColor="DDE6F0")
SFILL = PatternFill("solid", fgColor="F2F2F2")
IFILL = PatternFill("solid", fgColor="FFF6D5")
wb = Workbook()


def header(ws, r, cols, widths):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=r, column=j, value=c)
        cell.font = Font(bold=True)
        cell.fill = HFILL
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def put(ws, r, c, val, fmt_=None, bold=False, fill=None):
    cell = ws.cell(row=r, column=c, value=val)
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="center")
    if fmt_:
        cell.number_format = fmt_
    if bold:
        cell.font = Font(bold=True)
    if fill:
        cell.fill = fill
    return cell


NF = {0: "#,##0", 1: "#,##0.0", 3: "0.000"}
first = True
for g in ("СВ", "ВМС", "МП", "ВВС", "КС"):
    ws = wb.active if first else wb.create_sheet()
    first = False
    ws.title = g
    rows, p = XL_SVC[g]
    ws["A1"] = f"Денежное довольствие военнослужащих регулярных сил: {SVC_NAME[g]}; суммы — млн долл."
    ws["A1"].font = Font(bold=True, size=12)
    ws["A2"] = pages_note(g) + "; численность — «Приложение к бюджету США на 2027 фин. г.», с. 235."
    ws["A2"].font = Font(italic=True, size=9)
    cols = ["№", "Показатель"] + HEAD_SVC + ["Строки расчётной таблицы (dd_po_vidam_vs.csv)"]
    header(ws, 4, cols, [5, 52] + [13] * 7 + [34])
    r = 5
    for num, label, cells, kinds, ref in rows:
        put(ws, r, 1, num)
        put(ws, r, 2, label.replace("**", ""), bold=label.startswith("**"))
        if cells is None:
            for j in range(1, len(cols) + 1):
                ws.cell(row=r, column=j).fill = SFILL
                ws.cell(row=r, column=j).border = BORDER
        else:
            for j, (x, k) in enumerate(zip(cells, kinds), 3):
                put(ws, r, j, rnd(x, 1), NF[1])
            put(ws, r, len(cols), ref)
        r += 1
    ws.freeze_panes = "C5"

ws = wb.create_sheet("Резервы и НГ")
ws["A1"] = "Денежное довольствие военнослужащих резервов и Национальной гвардии по видам подготовки (строки M-1)"
ws["A1"].font = Font(bold=True, size=12)
cols = ["№", "Показатель"] + [c for _, c in RES_COLS] + ["Строка расчётной таблицы"]
header(ws, 3, cols, [5, 52] + [13] * 7 + [26])
r = 4
for (num, name, cells, kind), row in zip(RR, RES_ROWS):
    put(ws, r, 1, num)
    put(ws, r, 2, name.replace("**", ""), bold=name.startswith("**"))
    if cells is None:
        for j in range(1, len(cols) + 1):
            ws.cell(row=r, column=j).fill = SFILL
            ws.cell(row=r, column=j).border = BORDER
    else:
        for j, x in enumerate(cells, 3):
            put(ws, r, j, rnd(x, 1), NF[0] if kind == "int" else NF[1])
        put(ws, r, len(cols), row[2].replace("{k}", "<счёт>"))
    r += 1
ws.freeze_panes = "C4"

ws = wb.create_sheet("Сводная")
ws["A1"] = "Сводная таблица денежного довольствия военнослужащих по видам ВС: 2025 (факт), 2026 (закон), 2027 (запрос)"
ws["A1"].font = Font(bold=True, size=12)
ws["A2"] = "ВМС — без МП, ВВС — без КС; суммы — млрд долл., численность — тыс. чел., на 1 чел. — тыс. долл."
ws["A2"].font = Font(italic=True, size=9)
cols = ["№", "Показатель"] + [c for _, c in SUM_COLS] + ["Строки расчётной таблицы (вид ВС / резервы и НГ / МО)"]
header(ws, 4, cols, [5, 60] + [11] * 7 + [52])
r = 5
for num, name, cells, kind, spec in XL_SUM:
    put(ws, r, 1, num)
    put(ws, r, 2, name.replace("**", ""), bold=name.startswith("**"))
    if cells is None:
        for j in range(1, len(cols) + 1):
            ws.cell(row=r, column=j).fill = SFILL
            ws.cell(row=r, column=j).border = BORDER
    else:
        pr = 3 if kind == "k" else 1
        for j, x in enumerate(cells, 3):
            put(ws, r, j, rnd(x, pr), NF[pr])
        put(ws, r, len(cols), " / ".join(s_ or "—" for s_ in spec[:3]).replace("{g}", "<вид ВС>"))
    r += 1
ws.freeze_panes = "C5"

# ----------------------------------------------------------------------------- Шаблон
ws = wb.create_sheet("Шаблон")
ws["A1"] = "Шаблон для следующего года: элементы ДД одного вида ВС (регулярные силы). Вид ВС: ________  Год запроса t + 1: ____"
ws["A1"].font = Font(bold=True, size=12)
ws["A2"] = ("Жёлтые ячейки — ввод из доклада Комитета по ассигнованиям Палаты представителей к законопроекту об ассигнованиях МО "
            "на t + 1 (столбец Budget Request) и совместного пояснительного заявления к закону на t (столбец Final Bill), "
            "в тыс. долл. как напечатано; численность — «Приложение к бюджету США на t + 1», вводная часть (Year-end number). "
            "Остальное — формулы. Где брать каждую строку — столбец «Где взять» и лист «Адреса».")
ws["A2"].font = Font(italic=True, size=9)
ws["A2"].alignment = Alignment(wrap_text=True)
ws.row_dimensions[2].height = 42
cols = ["№", "Показатель", "Строки M-1", "Офицеры, t + 1", "Рядовой и сержантский состав, t + 1", "Всего, t + 1",
        "Всего, t", "Изменение, %", "Доля в итоге счёта, %", "На 1 чел., тыс. долл.", "Где взять"]
header(ws, 4, cols, [5, 50, 14, 14, 14, 14, 14, 11, 11, 12, 46])
TPL = [  # (№, показатель, строки M-1, тип: e — элемент с разбивкой, t — только всего, s — сумма, h — заголовок)
    ("", "Регулярное денежное довольствие", "", "h"),
    ("1", "Базовый оклад", "5, 60", "e"), ("2", "Пособие на жильё (BAH)", "25, 80", "e"),
    ("3", "Пособие на питание (BAS)", "30, 115", "e"), ("4", "Итого бюджетный аналог RMC (стр. 1–3)", "", "s:1-3"),
    ("", "Другие выплаты и пособия", "", "h"),
    ("5", "Питание в натуральной форме и доп. пособие семьям", "120, 121", "e"), ("6", "Поощрительные выплаты", "35, 85", "e"),
    ("7", "Специальные выплаты", "40, 90", "e"), ("8", "Прочие пособия", "45, 95", "e"), ("9", "Выходные пособия", "50, 100", "e"),
    ("", "Отчисления государства-работодателя", "", "h"),
    ("10", "Начисления в пенсионный фонд", "10, 65", "e"), ("11", "Встречные взносы в TSP", "11, 66", "e"),
    ("12", "Взносы на социальное страхование", "55, 105", "e"),
    ("13", "ДД офицеров и рядового состава (стр. 1–3, 5–12)", "подстатьи 1, 2, 4", "s:1-3,5-12"),
    ("", "Расходы, не зависящие напрямую от численности (R)", "", "h"),
    ("14", "Курсанты военных академий", "110", "t"), ("15", "Переезды (подстатья 5)", "125–165", "t"),
    ("16", "Прочие расходы (подстатья 6)", "170–219", "t"), ("17", "Возмещаемые расходы (со знаком минус)", "Less Reimbursables", "t"),
    ("18", "Нераспределённая корректировка", "Undistributed Adjustment", "t"),
    ("19", "Итог счёта — ассигнование (стр. 13–18)", "Total, Title I", "s:13-18"),
    ("19.1", "Контроль: итог счёта как напечатано", "Total, Title I", "t"),
    ("20", "Начисления TRICARE", "300", "e"),
    ("21", "ДД с начислениями (стр. 19 + 20)", "Total", "s:19,20"),
    ("", "Численность («Приложение», вводная часть, Year-end number), чел.", "", "h"),
    ("22", "Численность на конец года t (оценка)", "—", "n"), ("23", "Численность на конец года t + 1 (запрос)", "—", "n"),
    ("24", "Средняя численность t + 1 (оценка) = (стр. 22 + стр. 23) / 2", "—", "avg"),
    ("", "Коэффициенты модели (t + 1)", "", "h"),
    ("25", "b — средний базовый оклад, тыс. долл. (стр. 1 / стр. 24)", "", "k:b"),
    ("26", "k_жил = стр. 2 / стр. 1", "", "k:2"), ("27", "k_пит = (стр. 3 + стр. 5) / стр. 1", "", "k:3,5"),
    ("28", "k_сп = (стр. 6 + стр. 7) / стр. 1", "", "k:6,7"), ("29", "k_проч = (стр. 8 + стр. 9) / стр. 1", "", "k:8,9"),
    ("30", "k_отч = (стр. 10 + 11 + 12 + 20) / стр. 1", "", "k:10,11,12,20"),
    ("31", "Проверка: N̄·b(1 + Σk) + R − стр. 21 (должно быть 0)", "", "chk"),
]
WHERE = {"e": "H. Rept. (t + 1), таблица Military Personnel, <вид ВС>, столбец Budget Request; JES (t), столбец Final Bill",
         "t": "там же, строка итога / корректировки", "n": "«Приложение к бюджету США на t + 1», вводная часть, "
         "Year-end number: Officers, Enlisted (столбцы t est., t + 1 est.)", "s": "формула", "avg": "формула",
         "k": "формула", "chk": "формула (контроль модели)"}
rowno = {}
r = 5
for num, name, lines, typ in TPL:
    rowno[num] = r
    r += 1
r = 5
for num, name, lines, typ in TPL:
    put(ws, r, 1, num)
    put(ws, r, 2, name, bold=(typ == "h" or typ.startswith("s")))
    put(ws, r, 3, lines)
    kind = typ.split(":")[0]
    put(ws, r, 11, WHERE.get(kind, ""))
    if typ == "h":
        for j in range(1, 12):
            ws.cell(row=r, column=j).fill = SFILL
    elif kind in ("e", "t"):
        if kind == "e":
            put(ws, r, 4, None, NF[0], fill=IFILL)
            put(ws, r, 5, None, NF[0], fill=IFILL)
            put(ws, r, 6, f"=D{r}+E{r}", NF[0])
        else:
            put(ws, r, 6, None, NF[0], fill=IFILL)
        put(ws, r, 7, None, NF[0], fill=IFILL)
        put(ws, r, 8, f'=IF(G{r}<>0,(F{r}/G{r}-1)*100,"")', NF[1])
        put(ws, r, 9, f'=IF($F${rowno["19"]}<>0,F{r}/$F${rowno["19"]}*100,"")', NF[1])
        if kind == "e":
            put(ws, r, 10, f'=IF($F${rowno["24"]}<>0,F{r}/$F${rowno["24"]},"")', NF[1])
    elif kind == "s":
        parts = []
        for seg in typ.split(":")[1].split(","):
            if "-" in seg:
                a_, b_ = seg.split("-")
                parts += [str(i) for i in range(int(a_), int(b_) + 1)]
            else:
                parts.append(seg)
        parts = [p_ for p_ in parts if p_ in rowno and p_ != "4"]
        for col in "DEFG":
            if col in "DE" and num in ("19", "21"):
                continue
            put(ws, r, "DEFG".index(col) + 4, "=" + "+".join(f"{col}{rowno[p_]}" for p_ in parts), NF[0])
        put(ws, r, 8, f'=IF(G{r}<>0,(F{r}/G{r}-1)*100,"")', NF[1])
        put(ws, r, 9, f'=IF($F${rowno["19"]}<>0,F{r}/$F${rowno["19"]}*100,"")', NF[1])
        put(ws, r, 10, f'=IF($F${rowno["24"]}<>0,F{r}/$F${rowno["24"]},"")', NF[1])
    elif kind == "n":
        put(ws, r, 4, None, NF[0], fill=IFILL)
        put(ws, r, 5, None, NF[0], fill=IFILL)
        put(ws, r, 6, f"=D{r}+E{r}", NF[0])
    elif kind == "avg":
        for j, col in ((4, "D"), (5, "E"), (6, "F")):
            put(ws, r, j, f"=({col}{rowno['22']}+{col}{rowno['23']})/2", NF[1])
    elif kind == "k":
        arg = typ.split(":")[1]
        for j, col in ((4, "D"), (5, "E"), (6, "F")):
            if arg == "b":
                f_ = f'=IF({col}{rowno["24"]}<>0,{col}{rowno["1"]}/{col}{rowno["24"]},"")'
            else:
                f_ = (f'=IF({col}{rowno["1"]}<>0,(' + "+".join(f"{col}{rowno[x]}" for x in arg.split(",")) +
                      f')/{col}{rowno["1"]},"")')
            put(ws, r, j, f_, NF[3] if arg != "b" else NF[1])
    elif kind == "chk":
        ks = "+".join(f"F{rowno[x]}" for x in ("26", "27", "28", "29", "30"))
        rsum = "+".join(f"F{rowno[x]}" for x in ("14", "15", "16", "17", "18"))
        put(ws, r, 6, f"=IF(AND(F{rowno['24']}<>0,F{rowno['1']}<>0),"
                      f"F{rowno['24']}*F{rowno['25']}*(1+{ks})+{rsum}-F{rowno['21']},\"\")", NF[0])
        put(ws, r + 1, 2, "Контроль: стр. 19 − стр. 19.1 (должно быть 0)")
        put(ws, r + 1, 6, f"=F{rowno['19']}-F{rowno['19.1']}", NF[0])
    r += 1
r += 3
ws.cell(row=r, column=1, value="Сводная таблица (форма для заполнения): строки и источники — как на листе «Сводная»; "
        "значения — из расчётной таблицы следующего года.").font = Font(bold=True)
r += 1
cols2 = ["№", "Показатель"] + [c for _, c in SUM_COLS] + ["Строки расчётной таблицы"]
for j, c in enumerate(cols2, 1):
    cell = ws.cell(row=r, column=j, value=c)
    cell.font = Font(bold=True)
    cell.fill = HFILL
    cell.border = BORDER
r += 1
for num, name, cells, kind, spec in XL_SUM:
    put(ws, r, 1, num)
    put(ws, r, 2, name.replace("**", "").replace("2027", "t + 1").replace("2026", "t").replace("2025", "t − 1"),
        bold=name.startswith("**"))
    for j in range(3, 3 + len(SUM_COLS)):
        put(ws, r, j, None, fill=None if cells is None else IFILL)
    if spec is not None:
        put(ws, r, 3 + len(SUM_COLS), " / ".join(s_ or "—" for s_ in spec[:3]).replace("{g}", "<вид ВС>"))
    r += 1
ws.freeze_panes = "C5"

# ----------------------------------------------------------------------------- Адреса
ws = wb.create_sheet("Адреса")
ws["A1"] = ("Адреса показателей: документ, место, страницы выпуска на 2027 фин. г. (печатные; в скобках — страницы файла) "
            "и набор данных проекта")
ws["A1"].font = Font(bold=True, size=12)
SV = ["СВ", "ВМС", "МП", "ВВС", "КС", "СВр", "ВМСр", "МПр", "ВВСр", "СВнг", "ВВСнг"]
SVH = ["СВ", "ВМС", "МП", "ВВС", "КС", "Резерв СВ", "Резерв ВМС", "Резерв МП", "Резерв ВВС", "НГ СВ", "НГ ВВС"]
cols = ["Показатель", "Документ", "Место (таблица, строка)"] + SVH + ["Набор данных (data/milpers)"]
header(ws, 3, cols, [40, 42, 46] + [12] * len(SV) + [40])


def pp(tag, k):
    a = ACC[k] if tag != "MED" else MED[k]
    t_ = "APP" if tag == "MED" else tag
    return f"{pg(t_, a)} ({pg(t_, a, printed=False)})"


ADDR = [
    ("Элементы ДД регулярных сил (строки M-1 5–219), возмещаемые, корректировка, итог раздела I, начисления TRICARE "
     "(стр. 300), итог с TRICARE — запрос на 2027 фин. г.",
     "Доклад Комитета по ассигнованиям Палаты представителей H. Rept. 119-715 (Department of Defense Appropriations Act, 2027)",
     "таблицы «Military Personnel, <вид ВС>» / «Reserve Personnel …» / «National Guard Personnel …», столбец Budget Request; "
     "строки: оклад 5, 60; пенсионный фонд 10, 65; TSP 11, 66 (резервы — 94); BAH 25, 80; BAS 30, 115; поощрительные 35, 85; "
     "специальные 40, 90; пособия 45, 95; выходные 50, 100; соц. страхование 55, 105; курсанты 110; питание в натуральной "
     "форме 120, 121; переезды 125–165; прочие 170–219; TRICARE 300",
     {k: pp("K1", k) for k in SV}, "m1_elements_fy2027_request_hrpt119-715.csv"),
    ("То же — закон на 2026 фин. г.",
     "Совместное пояснительное заявление к разд. A закона P.L. 119-75 (Joint Explanatory Statement, DoD Appropriations Act, 2026)",
     "те же таблицы, столбец Final Bill (печатные номера страниц таблиц — рукописные: 25a, 25b …)",
     {k: pp("K2", k) for k in SV}, "m1_elements_fy2026_enacted_jes.csv"),
    ("Численность на конец года: 2025 (факт), 2026 (оценка), 2027 (запрос); офицеры, рядовой и сержантский состав, "
     "курсанты; отобранный резерв", "«Приложение к бюджету США на 2027 фин. г.», глава Department of War, раздел MILITARY PERSONNEL",
     "вводная часть, таблица YEAR-END NUMBER (Active Forces; Reserve Forces)", {k: ("235 (1)" if i < 5 else "235–236 (1–2)") for i, k in enumerate(SV)},
     "milpers_svod_po_vidam_vs.csv (indicator ye_*)"),
    ("Численность, утверждённая законом (2025, 2026), и запрос 2027", "JES к P.L. 119-75; H. Rept. 119-715",
     "Summary of Military Personnel End Strength", {k: "JES 23 (24); H. Rept. 21 (29)" for k in SV}, "m1_end_strength_hrpt_jes.csv"),
    ("Ассигнования с начислениями TRICARE (2026 — закон, 2027 — запрос), итоги МО", "«Приложение к бюджету США на 2027 фин. г.»",
     "вводная часть, таблица Military Personnel Totals with TRICARE Accrual Amounts", {k: "235 (1)" for k in SV},
     "appendix_fy2027_milpers_intro.csv (table = tricare)"),
    ("Факт 2025: обязательства по программной деятельности 0001–0006, 0799, 0801, 0900; ассигнования 1100, 1200",
     "«Приложение к бюджету США на 2027 фин. г.»", "счёт «Содержание военнослужащих» вида ВС, таблица Program and Financing, столбец 2025 actual",
     {k: pp("APP", k) for k in SV}, "appendix_fy2027_milpers_lines.csv"),
    ("Факт 2025: классы 11.6, 11.7, 12.2 (две строки), 13.0", "«Приложение к бюджету США на 2027 фин. г.»",
     "тот же счёт, таблица Object Classification (direct)", {k: pp("APP", k) for k in SV}, "appendix_fy2027_milpers_lines.csv"),
    ("Начисления TRICARE (факт 2025, оценка 2026, запрос 2027)", "«Приложение к бюджету США на 2027 фин. г.»",
     "счёт Medicare-Eligible Retiree Health Fund Contribution вида ВС, Program and Financing, строки 0001–0002, 0900, 1100",
     {k: f"{MED[k]}: " + pp("MED", k) for k in SV}, "appendix_fy2027_milpers_lines.csv"),
    ("Факт 2025 по данным исполнения", "USAspending.gov, File B (Account Breakdown by Program Activity & Object Class), 2025 фин. г., период 12",
     "поля federal_account_symbol, program_activity_code, object_class_code, direct_or_reimbursable, obligations_incurred (действующие TAS)",
     {k: ACC[k] for k in SV}, "fileb_fy2025_milpers_summary.csv"),
    ("Повышение оклада: 2026 — 3,8 %; 2027 — 7/6/5 %; RMC 2027 — более 90 000 / 155 400 долл.",
     "JES к P.L. 119-75; «Приложение к бюджету США на 2027 фин. г.»; H. Rept. 119-715",
     "JES с. 23 (24 файла); «Приложение» с. 235, вводная часть; H. Rept. с. 6 (14 файла)", {}, "m1_text_quotes_hrpt_jes.csv; appendix_fy2027_milpers_intro.csv (table = text)"),
    ("Повышение 2027 г. в среднем — 6,2 %", "CRS Insight IN12706 (14.07.2026)", "с. 2, Table 1, примечание a", {}, "проверяется по PDF скриптом"),
]
r = 4
for name, doc, place, pages, ds in ADDR:
    put(ws, r, 1, name)
    put(ws, r, 2, doc)
    put(ws, r, 3, place)
    for j, k in enumerate(SV, 4):
        put(ws, r, j, pages.get(k, ""))
    put(ws, r, 4 + len(SV), ds)
    r += 1
ws.freeze_panes = "A4"
wb.save(OUT_XLSX)
sys.stdout.write("\n".join(MD)[:3000] + "\n…\n")
print(f"файлы: {OUT_MD.relative_to(ROOT)}, {OUT_XLSX.relative_to(ROOT)}")
