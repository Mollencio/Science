#!/usr/bin/env python3
"""Презентационные таблицы денежного довольствия (ДД) военнослужащих США по видам ВС.

Читает расчётную таблицу data/milpers/dd_po_vidam_vs.csv (tools/dd_po_vidam_vs.py) — все числа берутся из неё по id;
страницы источников для листа «Адреса» — из наборов data/milpers (строки M-1 и «Приложение»).
Пишет:
  - data/milpers/dd_tablicy_po_vidam_vs.md — таблицы для методики (pipe-таблицы pandoc): по одной на каждый вид ВС
    регулярных сил (элементы ДД), таблица резервов и Национальной гвардии, сводная таблица по видам ВС;
  - docs/methodology/dd_tablicy_po_vidam_vs_v1.1.xlsx (ред. 1.1; ред. 1 — dd_tablicy_po_vidam_vs.xlsx, не перезаписывается) —
    листы «СВ», «ВМС», «МП», «ВВС», «КС», «Резервы и НГ», «Сводная» (значения и точность — как в табл. 4–10 методики,
    арифметическое округление), «Шаблон» (форма для следующего года: ввод строк M-1 по одной, как напечатано, численность,
    повышение окладов, факт t − 1; формулы (1)–(7); контроль К1–К7; перенос в табл. 10), «Пример (СВ, 2027)» (тот же шаблон,
    заполненный по наборам data/milpers), «Адреса» (документ, страница, строка M-1 каждого показателя, раздел шаблона).

Ред. 1.1 книги (16.12.2026): исправлено округление (round() по Decimal округлял «к чётному»: КС, стр. 1, 2026 — 809,8 вместо
809,9; СВ, стр. 10, 2027 — 6015,2 вместо 6015,3; МП, стр. 6, 2026 — 62,2 вместо 62,3), значения листов приведены к точности
таблиц методики; шаблон переработан (ввод по строкам M-1 вместо ручных сумм, модель и факторы года t, контроль года t,
строки 300, численности; тождество (4) помечено как контроль формул).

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
OUT_XLSX = ROOT / "docs/methodology/dd_tablicy_po_vidam_vs_v1.1.xlsx"  # ред. 1 (dd_tablicy_po_vidam_vs.xlsx) не перезаписывается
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
from decimal import ROUND_HALF_UP  # noqa: E402

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from openpyxl.workbook.properties import CalcProperties  # noqa: E402

thin = Side(style="thin", color="999999")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFILL = PatternFill("solid", fgColor="DDE6F0")
SFILL = PatternFill("solid", fgColor="F2F2F2")
IFILL = PatternFill("solid", fgColor="FFF6D5")
CFILL = PatternFill("solid", fgColor="E2EFDA")
wb = Workbook()


def header(ws, r, cols, widths=None):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=r, column=j, value=c)
        cell.font = Font(bold=True)
        cell.fill = HFILL
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for j, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def put(ws, r, c, val, fmt_=None, bold=False, fill=None, center=False):
    cell = ws.cell(row=r, column=c, value=val)
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center" if center else None)
    if fmt_:
        cell.number_format = fmt_
    if bold:
        cell.font = Font(bold=True)
    if fill:
        cell.fill = fill
    return cell


# числовые форматы: знак минус — «−» (U+2212), как в таблицах методики; разряды — по языковым настройкам
NF = {0: '#,##0;"−"#,##0;0', 1: '#,##0.0;"−"#,##0.0;0.0', 3: '0.000;"−"0.000;0.000'}


def xl(x, p):
    """Значение для ячейки: арифметическое округление (как civcalc.r) до p знаков; «—» — нет значения или 0 в таблице."""
    if x is None:
        return "—", None
    q = D(x).quantize(D(1).scaleb(-p), rounding=ROUND_HALF_UP)
    return (0.0 if q == 0 else float(q)), NF[p]


def put_x(ws, r, c, x, p, dash_zero=False):
    """Ячейка таблиц 4–10: то же значение и та же точность, что в Markdown (fmt/cell_txt)."""
    if x is None or (dash_zero and D(x) == 0):
        return put(ws, r, c, "—", center=True)
    val, f_ = xl(x, p)
    return put(ws, r, c, val, f_)


def amt_p(x, p):
    """Точность суммы в таблицах видов ВС: p; при p = 0 значения меньше 1 млн долл. — с одним знаком."""
    return 1 if (p == 0 and x is not None and abs(D(x)) < 1) else p


first = True
for g in ("СВ", "ВМС", "МП", "ВВС", "КС"):
    ws = wb.active if first else wb.create_sheet()
    first = False
    ws.title = g
    rows, p = XL_SVC[g]
    ws["A1"] = f"Денежное довольствие военнослужащих регулярных сил: {SVC_NAME[g]}; суммы — млн долл."
    ws["A1"].font = Font(bold=True, size=12)
    ws["A2"] = (pages_note(g) + "; численность — «Приложение к бюджету США на 2027 фин. г.», с. 235. Значения — как в "
                "таблице методики (" + ("суммы — целые млн долл., менее 1 млн — с одним знаком" if p == 0 else
                                        "суммы — млн долл. с одним знаком") +
                "); точные значения — в расчётной таблице (столбец «Строки расчётной таблицы»).")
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
                if k == "amt":
                    put_x(ws, r, j, x, amt_p(x, p), dash_zero=True)
                else:
                    put_x(ws, r, j, x, 1)
            put(ws, r, len(cols), ref)
        r += 1
    ws.freeze_panes = "C5"

ws = wb.create_sheet("Резервы и НГ")
ws["A1"] = "Денежное довольствие военнослужащих резервов и Национальной гвардии по видам подготовки (строки M-1)"
ws["A1"].font = Font(bold=True, size=12)
ws["A2"] = ("Значения — как в таблице методики (суммы — целые млн долл., менее 1 млн — с одним знаком); точные значения — "
            "в расчётной таблице.")
ws["A2"].font = Font(italic=True, size=9)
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
            if kind == "amt":
                put_x(ws, r, j, x, amt_p(x, 0), dash_zero=True)
            elif kind == "int":
                put_x(ws, r, j, x, 0, dash_zero=True)
            else:
                put_x(ws, r, j, x, 1)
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
            put_x(ws, r, j, x, pr)
        put(ws, r, len(cols), " / ".join(s_ or "—" for s_ in spec[:3]).replace("{g}", "<вид ВС>"))
    r += 1
ws.freeze_panes = "C5"

# ----------------------------------------------------------------------------- Шаблон (ред. 1.1)
# Ввод — по одной строке M-1, как напечатано (тыс. долл.); группировка по табл. 3 методики выполняется формулами
# (СУММЕСЛИ по номеру строки), поэтому вручную ничего не суммируется. Расчёт — формулы (1)–(7) методики.
EL_T3 = [  # код, № строки табл. 4, строки офицеров, строки рядового и сержантского состава, группа табл. 3
    ("basic", "1", [5], [60], "базовый оклад (b)"), ("bah", "2", [25], [80], "пособие на жильё (k_жил)"),
    ("bas", "3", [30], [115], "пособие на питание (k_пит)"), ("sik", "5", [], [120, 121], "питание в натуральной форме (k_пит)"),
    ("inc", "6", [35], [85], "поощрительные выплаты (k_сп)"), ("spec", "7", [40], [90], "специальные выплаты (k_сп)"),
    ("allow", "8", [45], [95], "прочие пособия (k_проч)"), ("sep", "9", [50], [100], "выходные пособия (k_проч)"),
    ("rpa", "10", [10], [65], "пенсионный фонд (k_отч)"), ("tsp", "11", [11], [66], "TSP (k_отч)"),
    ("sst", "12", [55], [105], "социальное страхование (k_отч)")]
R_T3 = [("cadets", "14", 110, 110, "курсанты (R)"), ("pcs", "15", 125, 165, "переезды (R)"), ("other", "16", 170, 219, "прочие расходы (R)")]
LINE_GRP = {}
for code, _, lo, le, nm in EL_T3:
    for l_ in lo:
        LINE_GRP[l_] = nm + ", офицеры"
    for l_ in le:
        LINE_GRP[l_] = nm + ", рядовой и сержантский состав"
for code, _, a_, b_, nm in R_T3:
    for l_ in range(a_, b_ + 1):
        LINE_GRP[l_] = nm
BA_OF = [(5, 55, "BA1"), (60, 105, "BA2"), (110, 110, "BA3"), (115, 121, "BA4"), (125, 165, "BA5"), (170, 219, "BA6")]


def ba_of(l_):
    for a_, b_, ba in BA_OF:
        if a_ <= l_ <= b_:
            return ba
    return "?"


# строки M-1 регулярных сил, встречающиеся в выпуске (оба доклада, все пять счетов), с названиями как напечатано
REG_ACCTS = {ACC[k] for k in ("СВ", "ВМС", "МП", "ВВС", "КС")}
M1_LINES, M1_TITLE = set(), {}
M1_IN = {}  # (год, счёт) -> {"lines": {номер: тыс. долл.}, служебные строки}
for path, col, yy in ((F_K1, "Budget Request", "2027"), (F_K2, "Final Bill", "2026")):
    for x in read(path):
        if x["код_счёта"] not in REG_ACCTS or x["столбец"] != col:
            continue
        d_ = M1_IN.setdefault((yy, x["код_счёта"]), {"lines": {}})
        t_ = x["тип_строки"]
        if t_ == "m1_line":
            ln_ = int(x["строка_M1"])
            M1_LINES.add(ln_)
            M1_TITLE.setdefault(ln_, x["название"])
            d_["lines"][ln_] = int(x["значение_тыс_долл"])
        elif t_ == "health_care_contribution":
            d_["hc_оф" if "OFFICER" in x["название"].upper() else "hc_рс"] = int(x["значение_тыс_долл"])
        elif t_ in ("less_reimbursables", "undistributed_adjustment", "total_title_I", "total_account"):
            d_[t_] = int(x["значение_тыс_долл"])
SPARE = {"BA1": 1, "BA2": 1, "BA4": 1, "BA5": 2, "BA6": 3}  # запасные строки для новых номеров строк M-1
ES_IN = {}
for x in read(ROOT / "data/milpers/milpers_svod_po_vidam_vs.csv"):
    if x["indicator"].startswith("ye_"):
        ES_IN[(x["milpers_account"], x["year"], x["indicator"])] = int(x["value"])
ES_PG = {}
for x in read(ROOT / "data/milpers/milpers_svod_po_vidam_vs.csv"):
    if x["indicator"].startswith("ye_"):
        ES_PG.setdefault(x["milpers_account"], set()).add((int(x["page"]), x["printed_page"]))


def template(ws, g=None):
    """Лист-шаблон для одного вида ВС (регулярные силы). g — вид ВС для примера заполнения (None — пустой шаблон)."""
    acct = ACC.get(g)
    ex7 = M1_IN.get(("2027", acct), {}) if g else {}
    ex6 = M1_IN.get(("2026", acct), {}) if g else {}
    W = [9, 58, 13, 13, 14, 14, 11, 11, 12, 13, 13, 44]
    for j, w in enumerate(W, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws["A1"] = ("Шаблон расчёта ДД военнослужащих регулярных сил одного вида ВС (формулы (1)–(7) методики; табл. 4–8 и "
                "столбец вида ВС табл. 10)" + (f" — ПРИМЕР ЗАПОЛНЕНИЯ: {SVC_NAME[g]}, выпуск на 2027 фин. г." if g else ""))
    ws["A1"].font = Font(bold=True, size=12)
    ws["A2"] = (
        "Порядок: (1) заполнить жёлтые ячейки разделов «Ввод 1–4» — числа как напечатаны в документах (суммы M-1 — тыс. долл., "
        "возмещаемые расходы и корректировка — со знаком минус; при копировании из PDF минус иногда выглядит как «Ø»); "
        "(2) проверить раздел «Контроль» — все значения должны быть равны 0; (3) перенести раздел «Расчёт 1» в таблицу вида ВС "
        "(табл. 4–8 методики), раздел «Перенос в табл. 10» — в столбец вида ВС сводной таблицы. Остальные ячейки — формулы, "
        "их не изменять. Для каждого вида ВС — отдельная копия листа. Страницы документов по видам ВС — лист «Адреса»; "
        "образец — лист «Пример (СВ, 2027)».")
    ws["A2"].font = Font(italic=True, size=9)
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("A2:L2")
    ws.row_dimensions[2].height = 66
    put(ws, 3, 1, "Вид ВС", bold=True)
    put(ws, 3, 2, SVC_NAME[g] if g else None, fill=IFILL)
    put(ws, 3, 3, "Счёт ДД", bold=True)
    put(ws, 3, 4, acct if g else None, fill=IFILL)
    put(ws, 3, 5, "Год t + 1 (запрос)", bold=True)
    put(ws, 3, 6, 2027 if g else None, "0", fill=IFILL)
    put(ws, 3, 7, "Год t", bold=True)
    put(ws, 3, 8, "=IF(F3=\"\",\"\",F3-1)", "0")
    R = {}
    r = 5

    def section(title, cols, note=None):
        nonlocal r
        r += 1
        c = ws.cell(row=r, column=1, value=title)
        c.font = Font(bold=True, size=11)
        r += 1
        if note:
            c = ws.cell(row=r, column=1, value=note)
            c.font = Font(italic=True, size=9)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=12)
            ws.row_dimensions[r].height = 26
            r += 1
        header(ws, r, cols)
        r += 1

    # ---------------- Ввод 1. Строки M-1
    where_m1 = ("Где взять: t + 1 — доклад Комитета по ассигнованиям Палаты представителей к законопроекту об ассигнованиях МО "
                "на t + 1 фин. г., таблица «Military Personnel, <вид ВС>», столбец Budget Request; t — «Совместное пояснительное "
                "заявление» к закону об ассигнованиях на t фин. г., та же таблица, столбец Final Bill (страницы — лист «Адреса», "
                "стр. 4–5). Строку, которой у вида ВС нет, оставить пустой.")
    section("Ввод 1. Строки формы M-1 счёта ДД вида ВС, тыс. долл. (как напечатано)",
            ["Строка M-1", "Название строки (как в докладе)", "Подстатья", "", "t + 1: запрос (Budget Request)",
             "t: закон (Final Bill)", "", "", "", "", "", "Группа (табл. 3 методики)"], note=where_m1)
    lines_sorted = sorted(M1_LINES)
    R["L0"] = r
    for ba in ("BA1", "BA2", "BA3", "BA4", "BA5", "BA6"):
        for l_ in [x for x in lines_sorted if ba_of(x) == ba]:
            put(ws, r, 1, l_, "0")
            put(ws, r, 2, M1_TITLE[l_])
            put(ws, r, 3, ba)
            put(ws, r, 5, ex7.get("lines", {}).get(l_) if g else None, NF[0], fill=IFILL)
            put(ws, r, 6, ex6.get("lines", {}).get(l_) if g else None, NF[0], fill=IFILL)
            put(ws, r, 12, LINE_GRP.get(l_, "не отнесена — см. контроль К3"))
            r += 1
        for _ in range(SPARE.get(ba, 0)):
            put(ws, r, 1, None, "0", fill=IFILL)
            put(ws, r, 2, f"запасная строка подстатьи {ba[-1]} (новый номер строки M-1 — ввести в столбец A)", fill=IFILL)
            put(ws, r, 3, ba)
            put(ws, r, 5, None, NF[0], fill=IFILL)
            put(ws, r, 6, None, NF[0], fill=IFILL)
            put(ws, r, 12, "по номеру строки: подстатьи 1, 2, 4 — см. контроль К3; 3, 5, 6 — в R")
            r += 1
    R["L1"] = r - 1
    for key, nm, note in (
            ("reimb", "LESS REIMBURSABLES — возмещаемые расходы (со знаком минус)", "R; итоговая строка таблицы счёта"),
            ("undist", "UNDISTRIBUTED ADJUSTMENT — нераспределённая корректировка (пусто или 0, если нет)", "R"),
            ("t1p", "TOTAL, TITLE I — итог раздела I (для контроля К1)", "контроль"),
            ("hc_оф", "300 HEALTH CARE CONTRIBUTION—OFFICERS — начисления TRICARE, офицеры", "k_отч, офицеры (после итога раздела I)"),
            ("hc_рс", "300 HEALTH CARE CONTRIBUTION—ENLISTED — начисления TRICARE, рядовой и сержантский состав",
             "k_отч, рядовой и сержантский состав"),
            ("totp", "TOTAL, MILITARY PERSONNEL — итог счёта с начислениями TRICARE (для контроля К2)", "контроль; последняя строка")):
        R[key] = r
        put(ws, r, 1, "—", center=True)
        put(ws, r, 2, nm)
        src = {"reimb": "less_reimbursables", "undist": "undistributed_adjustment", "t1p": "total_title_I",
               "hc_оф": "hc_оф", "hc_рс": "hc_рс", "totp": "total_account"}[key]
        put(ws, r, 5, ex7.get(src) if g else None, NF[0], fill=IFILL)
        put(ws, r, 6, ex6.get(src) if g else None, NF[0], fill=IFILL)
        put(ws, r, 12, note)
        r += 1
    LA = f"$A${R['L0']}:$A${R['L1']}"

    def lsum(col, lines):
        return "+".join(f"SUMIF({LA},{l_},${col}${R['L0']}:${col}${R['L1']})" for l_ in lines) or "0"

    def lrange(col, a_, b_):
        return f'SUMIFS(${col}${R["L0"]}:${col}${R["L1"]},{LA},">={a_}",{LA},"<={b_}")'

    # ---------------- Ввод 2. Численность
    section("Ввод 2. Численность на конец года (30 сентября), чел.",
            ["", "Категория", "", "", "t + 1: запрос", "t: оценка", "t − 1: факт", "", "", "", "", "Примечание"],
            note="Где взять: «Приложение к бюджету США на t + 1 фин. г.», статья Military Personnel, вводная часть, таблица "
                 "YEAR-END NUMBER, раздел Active Forces, строки вида ВС (столбцы t − 1 actual, t est., t + 1 est.; лист "
                 "«Адреса», стр. 6).")
    esk = {"оф": "ye_officers", "рс": "ye_enlisted", "итог": "ye_total"}
    cadk = ("ye_military_academy_cadets", "ye_naval_academy_midshipmen", "ye_air_force_academy_cadets")
    for key, nm in (("оф", "Офицеры (Officers; включая уоррент-офицеров)"), ("рс", "Рядовой и сержантский состав (Enlisted)"),
                    ("кур", "Курсанты военных академий (Cadets / Midshipmen; у МП и КС нет)"),
                    ("итог", "Итог вида ВС, как напечатано (для контроля К4)")):
        R["es_" + key] = r
        put(ws, r, 2, nm)
        for j, yy in ((5, "2027"), (6, "2026"), (7, "2025")):
            if g:
                v_ = (sum(ES_IN.get((acct, yy, c_), 0) for c_ in cadk) if key == "кур" else ES_IN.get((acct, yy, esk[key])))
                v_ = v_ or None
            else:
                v_ = None
            put(ws, r, j, v_, NF[0], fill=IFILL)
        put(ws, r, 12, {"кур": "в среднюю численность не входят", "итог": "контроль К4"}.get(key, "формула (1)"))
        r += 1

    # ---------------- Ввод 3. Повышение окладов
    section("Ввод 3. Повышение базового оклада с 1 января, % (для формулы (7))",
            ["", "Показатель", "", "", "Значение, %", "", "", "", "", "", "", "Где взять"])
    rz = {k: VAL.get(k) for k in ("Д.повыш.2026", "Д.повыш.2027.средн", "Д.повыш.2027._O4_above", "Д.повыш.2027._E6_O3",
                                  "Д.повыш.2027._E5_below")}
    for key, nm, ex, where in (
            ("g_t", "g_t — повышение с 1 января года t (всем военнослужащим)", rz["Д.повыш.2026"],
             "«Совместное пояснительное заявление» к закону на t фин. г., раздел Military Personnel (2026 г. — с. 23)"),
            ("g_avg", "g_(t+1) — запрошенное повышение с 1 января года t + 1, в среднем по ВС", rz["Д.повыш.2027.средн"],
             "CRS Insight по повышению окладов / обзор бюджета МО (2027 г. — IN12706, с. 2)"),
            ("of_min", "то же, офицеры: наименьший процент (2027 г. — O-4 и выше)", rz["Д.повыш.2027._O4_above"],
             "«Приложение к бюджету США на t + 1 фин. г.», вводная часть статьи Military Personnel (с. 235)"),
            ("of_max", "то же, офицеры: наибольший процент (2027 г. — O-1 — O-3)", rz["Д.повыш.2027._E6_O3"], "там же"),
            ("rs_min", "то же, рядовой и сержантский состав: наименьший процент (2027 г. — E-6 и выше)",
             rz["Д.повыш.2027._E6_O3"], "там же"),
            ("rs_max", "то же, рядовой и сержантский состав: наибольший процент (2027 г. — E-5 и ниже)",
             rz["Д.повыш.2027._E5_below"], "там же")):
        R[key] = r
        put(ws, r, 2, nm)
        put(ws, r, 5, float(ex) if (g and ex is not None) else None, NF[1], fill=IFILL)
        put(ws, r, 12, where)
        r += 1

    # ---------------- Ввод 4. Факт t − 1
    section("Ввод 4. Факт t − 1 фин. г., млн долл. (для строк 39–44 табл. 10)",
            ["", "Показатель", "", "", "", "", "t − 1: факт", "", "", "", "", "Где взять"])
    fk = {"o799": f"Е.{g}.2025.App.0799", "o900": f"Е.{g}.2025.App.0900", "med": f"Е.{g}.2025.App.tricare",
          "fb": f"Е.{g}.2025.FB.0900"} if g else {}
    for key, nm, where, p_ in (
            ("o799", "Строка 0799 — прямые обязательства счёта ДД", "«Приложение к бюджету США на t + 1 фин. г.», таблица "
             "Program and Financing счёта ДД, столбец t − 1 actual", 0),
            ("o900", "Строка 0900 — обязательства счёта ДД, всего", "там же", 0),
            ("med", "Строка 0900 счёта взносов на медицинское обеспечение (начисления TRICARE)",
             "там же, счёт Medicare-Eligible Retiree Health Fund Contribution вида ВС", 0),
            ("fb", "File B: обязательства счёта ДД (D + R), действующие счета Казначейства, период 12",
             "USAspending.gov, Account Breakdown by Program Activity & Object Class (сумма obligations_incurred)", 1)):
        R[key] = r
        put(ws, r, 2, nm)
        vv = VAL.get(fk[key]) if g else None
        put(ws, r, 7, float(vv) if vv is not None else None, NF[p_], fill=IFILL)
        put(ws, r, 12, where)
        r += 1

    # ---------------- Расчёт 1. Элементы ДД (табл. 4–8)
    section("Расчёт 1. Элементы ДД, млн долл. (табл. 4–8 методики; «Изм.» — t + 1 к t; «Доля» — в итоге раздела I, t + 1)",
            ["№", "Показатель", "Офиц., t + 1", "Ряд. и серж. сост., t + 1", "Всего, t + 1", "Всего, t", "Изм., %",
             "Доля, %", "На 1 чел., тыс. долл.", "Офиц., t", "Ряд. и серж. сост., t", "Формула"])
    # номера строк Расчёта 1 заранее (нужны для ссылок вперёд)
    layout = [x for x in AMT_ROWS] + [x for x in PP_ROWS]
    rr0 = r
    for x in layout:
        R["T" + x[0] if x[0] else "h" + str(rr0)] = rr0
        rr0 += 1
    # номера строк модели (Расчёт 2) — после пустой строки, заголовка раздела и шапки
    m_keys = ["N", "b", "k_жил", "k_пит", "k_сп", "k_проч", "k_отч", "Σk", "d", "R", "RN", "dfull", "rpa"]
    m0 = rr0 + 3
    for i, k_ in enumerate(m_keys):
        R["M" + k_] = m0 + i
    f0 = m0 + len(m_keys) + 3
    f_keys = ["dDD", "dN", "dc", "dR", "db", "dk_жил", "dk_пит", "dk_сп", "dk_проч", "dk_отч", "bg", "gexp", "glo", "ghi", "gin"]
    for i, k_ in enumerate(f_keys):
        R["F" + k_] = f0 + i
    T = lambda n_: R["T" + n_]  # noqa: E731
    M = lambda k_: R["M" + k_]  # noqa: E731
    Fr = lambda k_: R["F" + k_]  # noqa: E731
    PP_SET = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "19", "20", "21"}
    el = {x[1]: x for x in EL_T3}
    rt = {x[1]: x for x in R_T3}
    for x in layout:
        num = x[0]
        if not num:
            put(ws, r, 2, x[1].replace("**", ""), bold=True)
            for j in range(1, 13):
                ws.cell(row=r, column=j).fill = SFILL
                ws.cell(row=r, column=j).border = BORDER
            r += 1
            continue
        put(ws, r, 1, num)
        put(ws, r, 2, x[1].replace("**", "") + (f" ({'стр. ' + x[4] if x[4][0].isdigit() else x[4]})"
                                               if len(x) == 5 and x[4] != "—" else ""), bold=x[1].startswith("**"))
        n_ = int(num) if num.isdigit() else 0
        fC = fD = fE = fF = fJ = fK = None
        note = ""
        if num in el:
            code, _, lo, le, _ = el[num]
            fC = f"=({lsum('E', lo)})/1000" if lo else None
            fD = f"=({lsum('E', le)})/1000"
            fJ = f"=({lsum('F', lo)})/1000" if lo else None
            fK = f"=({lsum('F', le)})/1000"
            fE = f"=SUM(C{r},D{r})"
            fF = f"=SUM(J{r},K{r})"
            note = "строки M-1 " + " / ".join(", ".join(map(str, z)) or "—" for z in (lo, le)) + " (оф / рс)"
        elif num == "4":
            fC, fD, fE, fF, fJ, fK = (f"=SUM({c}{T('1')}:{c}{T('3')})" for c in "CDEFJK")
            note = "стр. 1 + 2 + 3"
        elif num == "13":
            parts = ["1", "2", "3", "5", "6", "7", "8", "9", "10", "11", "12"]
            fC, fD, fE, fF, fJ, fK = ("=SUM(" + ",".join(f"{c}{T(p_)}" for p_ in parts) + ")" for c in "CDEFJK")
            note = "стр. 1–3, 5–12 (подстатьи 1, 2, 4)"
        elif num in rt:
            _, _, a_, b_, _ = rt[num]
            fE = f"={lrange('E', a_, b_)}/1000"
            fF = f"={lrange('F', a_, b_)}/1000"
            note = f"Σ строк M-1 {a_}–{b_}" if a_ != b_ else f"строка M-1 {a_}"
        elif num in ("17", "18"):
            key = "reimb" if num == "17" else "undist"
            fE, fF = f"=E{R[key]}/1000", f"=F{R[key]}/1000"
            note = "итоговая строка (со знаком, как напечатано)"
        elif num == "19":
            fE, fF = (f"=SUM({c}{T('13')}:{c}{T('18')})" for c in "EF")
            note = "стр. 13 + 14 + … + 18 (формула (2) без TRICARE)"
        elif num == "20":
            fC, fD = f"=E{R['hc_оф']}/1000", f"=E{R['hc_рс']}/1000"
            fJ, fK = f"=F{R['hc_оф']}/1000", f"=F{R['hc_рс']}/1000"
            fE, fF = f"=SUM(C{r},D{r})", f"=SUM(J{r},K{r})"
            note = "строки 300 (оф / рс)"
        elif num == "21":
            fE, fF = (f"={c}{T('19')}+{c}{T('20')}" for c in "EF")
            note = "стр. 19 + 20 (формула (2))"
        elif num == "22":
            fC, fD, fE, fF, fJ, fK = (f"={c}{M('N')}/1000" for c in "CDEFJK")
            note = "формула (1), тыс. чел."
        elif num == "23":
            fC, fD, fE, fF, fJ, fK = (f"={c}{M('b')}" for c in "CDEFJK")
            note = "формула (3)"
        elif num in ("24", "25", "26", "27"):
            src_ = {"24": ["13"], "25": ["4"], "26": ["13", "20"], "27": ["21"]}[num]
            cols_ = "EF" if num == "27" else "CDEFJK"
            for c in cols_:
                f_ = f"=IFERROR((" + "+".join(f"{c}{T(s_)}" for s_ in src_) + f")*1000/{c}{M('N')},\"—\")"
                if c == "C":
                    fC = f_
                elif c == "D":
                    fD = f_
                elif c == "E":
                    fE = f_
                elif c == "F":
                    fF = f_
                elif c == "J":
                    fJ = f_
                else:
                    fK = f_
            note = "(стр. " + " + ".join(src_) + ") / средняя численность категории"
        is_amt = n_ <= 21
        nf_ = NF[0] if is_amt else NF[1]
        for c, f_ in (("C", fC), ("D", fD), ("E", fE), ("F", fF), ("J", fJ), ("K", fK)):
            col = "CDEFJK".index(c)
            colno = [3, 4, 5, 6, 10, 11][col]
            if f_ is None:
                put(ws, r, colno, None, fill=SFILL)
            else:
                put(ws, r, colno, f_, nf_ if not (n_ >= 22) else (NF[1]))
        put(ws, r, 7, f'=IFERROR(IF(N(F{r})=0,"—",(E{r}/F{r}-1)*100),"—")', NF[1])
        if is_amt:
            put(ws, r, 8, f'=IF(N(E{r})=0,"—",IFERROR(E{r}/E${T("19")}*100,"—"))', NF[1])
            if num in PP_SET:
                put(ws, r, 9, f'=IF(N(E{r})=0,"—",IFERROR(E{r}*1000/E${M("N")},"—"))', NF[1])
            else:
                put(ws, r, 9, "—", center=True)
        else:
            put(ws, r, 8, "—", center=True)
            put(ws, r, 9, "—", center=True)
        put(ws, r, 12, note)
        r += 1
    # ---------------- Расчёт 2. Модель
    section("Расчёт 2. Модель ДД: формулы (1), (3), (4) методики",
            ["№", "Показатель", "Офиц., t + 1", "Ряд. и серж. сост., t + 1", "Всего, t + 1", "Всего, t", "Изменение",
             "", "", "Офиц., t", "Ряд. и серж. сост., t", "Формула"])
    assert r == M("N"), (r, M("N"))
    es = lambda k_, c: f"{c}{R['es_' + k_]}"  # noqa: E731
    KPARTS = {"k_жил": ["2"], "k_пит": ["3", "5"], "k_сп": ["6", "7"], "k_проч": ["8", "9"], "k_отч": ["10", "11", "12", "20"]}
    MROWS = [
        ("N", "М1", "Средняя численность N̄, чел. (без курсантов)", "%", NF[1],
         {"C": f"=({es('оф', 'F')}+{es('оф', 'E')})/2", "D": f"=({es('рс', 'F')}+{es('рс', 'E')})/2",
          "J": f"=({es('оф', 'G')}+{es('оф', 'F')})/2", "K": f"=({es('рс', 'G')}+{es('рс', 'F')})/2",
          "E": f"=C{M('N')}+D{M('N')}", "F": f"=J{M('N')}+K{M('N')}"},
         "(1): N̄ = (ES на конец предыдущего года + ES на конец года) / 2; t + 1 — по t и t + 1, t — по t − 1 и t"),
        ("b", "М2", "b — средний базовый оклад, тыс. долл.", "%", NF[1],
         {c: f'=IFERROR({c}{T("1")}*1000/{c}{M("N")},"")' for c in "CDEFJK"}, "(3): b = стр. 1 / N̄"),
    ]
    for kc, parts in KPARTS.items():
        MROWS.append((kc, "М" + str(len(MROWS) + 1), f"{kc} = (стр. {' + '.join(parts)}) / стр. 1", "Δ", NF[3],
                      {c: f'=IFERROR((' + "+".join(f"{c}{T(p_)}" for p_ in parts) + f')/{c}{T("1")},"")' for c in "CDEFJK"},
                      "(3): k_j = A_j / окладный фонд; группы — табл. 3"))
    MROWS += [
        ("Σk", "М8", "Σk — сумма коэффициентов", "Δ", NF[3],
         {c: f'=IF({c}{M("k_жил")}="","",SUM({c}{M("k_жил")}:{c}{M("k_отч")}))' for c in "CDEFJK"}, "k_жил + k_пит + k_сп + k_проч + k_отч"),
        ("d", "М9", "d = b(1 + Σk) — ДД с начислениями без R на 1 чел., тыс. долл.", "%", NF[1],
         {c: f'=IFERROR({c}{M("b")}*(1+{c}{M("Σk")}),"")' for c in "CDEFJK"}, "(4)"),
        ("R", "М10", "R — расходы, не зависящие напрямую от численности (стр. 14–18), млн долл.", "%", NF[0],
         {c: f"=SUM({c}{T('14')}:{c}{T('18')})" for c in "EF"}, "стр. 14 + 15 + 16 + 17 + 18"),
        ("RN", "М11", "R / N̄, тыс. долл. на 1 чел.", "%", NF[1],
         {c: f'=IFERROR({c}{M("R")}*1000/{c}{M("N")},"")' for c in "EF"}, "R / N̄"),
        ("dfull", "М12", "d + R / N̄ — ДД с начислениями на 1 чел., тыс. долл. (= стр. 27)", "%", NF[1],
         {c: f'=IFERROR({c}{M("d")}+{c}{M("RN")},"")' for c in "EF"}, "(4): полное ДД с начислениями на 1 чел."),
        ("rpa", "М13", "Начисления в пенсионный фонд, % оклада (стр. 10 / стр. 1 × 100)", "п. п.", NF[1],
         {c: f'=IFERROR({c}{T("10")}/{c}{T("1")}*100,"")' for c in "CDEFJK"}, "табл. 10, стр. 37–38"),
    ]
    for key, no, nm, chg, nf_, fs, note in MROWS:
        assert r == M(key)
        put(ws, r, 1, no)
        put(ws, r, 2, nm)
        for c, colno in (("C", 3), ("D", 4), ("E", 5), ("F", 6), ("J", 10), ("K", 11)):
            if c in fs:
                put(ws, r, colno, fs[c], nf_)
            else:
                put(ws, r, colno, None, fill=SFILL)
        if chg == "%":
            put(ws, r, 7, f'=IFERROR((E{r}/F{r}-1)*100,"—")', NF[1])
        else:
            put(ws, r, 7, f'=IFERROR(E{r}-F{r},"—")', NF[3] if chg == "Δ" else NF[1])
        put(ws, r, 8, "%" if chg == "%" else ("разность" if chg == "Δ" else "п. п."))
        put(ws, r, 12, note)
        r += 1
    # ---------------- Расчёт 3. Факторы
    section("Расчёт 3. Факторы изменения ДД t + 1 к t: формулы (5)–(7) методики (табл. 10, стр. 32–36)",
            ["№", "Показатель", "Офицеры", "Ряд. и серж. сост.", "Всего, млн долл. (или %)", "Всего, млрд долл.", "", "",
             "", "", "", "Формула"])
    assert r == Fr("dDD")
    Me = lambda k_, c="E": f"{c}{M(k_)}"  # noqa: E731
    FROWS = [
        ("dDD", "Ф1", "Прирост ДД с начислениями", {"E": f"=E{T('21')}-F{T('21')}"}, "стр. 21: t + 1 − t"),
        ("dN", "Ф2", "в т. ч. за счёт средней численности: (N̄1 − N̄0)·d0",
         {"E": f'=IFERROR(({Me("N")}-{Me("N", "F")})*{Me("d", "F")}/1000,"")'}, "(5), первое слагаемое"),
        ("dc", "Ф3", "за счёт ДД на 1 чел. без R: N̄1·(d1 − d0)",
         {"E": f'=IFERROR({Me("N")}*({Me("d")}-{Me("d", "F")})/1000,"")'}, "(5), второе слагаемое"),
        ("dR", "Ф4", "за счёт изменения R: R1 − R0", {"E": f"={Me('R')}-{Me('R', 'F')}"}, "(5), третье слагаемое"),
        ("db", "Ф5", "из Ф3 — рост среднего оклада: N̄1·(b1 − b0)·(1 + Σk0)",
         {"E": f'=IFERROR({Me("N")}*({Me("b")}-{Me("b", "F")})*(1+{Me("Σk", "F")})/1000,"")'}, "(6), первое слагаемое × N̄1"),
    ]
    for kc in ("k_жил", "k_пит", "k_сп", "k_проч", "k_отч"):
        FROWS.append(("d" + kc, "Ф" + str(len(FROWS) + 1), f"из Ф3 — изменение {kc}: N̄1·b1·Δ{kc}",
                      {"E": f'=IFERROR({Me("N")}*{Me("b")}*({Me(kc)}-{Me(kc, "F")})/1000,"")'}, "(6), второе слагаемое × N̄1"))
    FROWS += [
        ("bg", "Ф11", "Рост среднего оклада b, %",
         {"C": f'=IFERROR(({Me("b", "C")}/{Me("b", "J")}-1)*100,"")', "D": f'=IFERROR(({Me("b", "D")}/{Me("b", "K")}-1)*100,"")',
          "E": f'=IFERROR(({Me("b")}/{Me("b", "F")}-1)*100,"")'}, "табл. 10, стр. 32"),
        ("gexp", "Ф12", "Ожидаемый рост ставок оклада в t + 1 фин. г. (средний), %",
         {"E": f'=IF(OR(E{R["g_t"]}="",E{R["g_avg"]}=""),"",0.25*E{R["g_t"]}+0.75*E{R["g_avg"]})'},
         "(7): 0,25·g_t + 0,75·g_(t+1)"),
        ("glo", "Ф13", "то же, нижняя граница по категории, %",
         {"C": f'=IF(E{R["of_min"]}="","",0.25*E{R["g_t"]}+0.75*E{R["of_min"]})',
          "D": f'=IF(E{R["rs_min"]}="","",0.25*E{R["g_t"]}+0.75*E{R["rs_min"]})'}, "(7) по наименьшему проценту"),
        ("ghi", "Ф14", "то же, верхняя граница по категории, %",
         {"C": f'=IF(E{R["of_max"]}="","",0.25*E{R["g_t"]}+0.75*E{R["of_max"]})',
          "D": f'=IF(E{R["rs_max"]}="","",0.25*E{R["g_t"]}+0.75*E{R["rs_max"]})'}, "(7) по наибольшему проценту"),
        ("gin", "Ф15", "Рост b в границах ожидаемого (оф., ряд.); отклонение от среднего ожидаемого, п. п. (всего)",
         {"C": f'=IF(OR(C{Fr("bg")}="",C{Fr("glo")}="",C{Fr("ghi")}=""),"",IF(AND(C{Fr("bg")}>=C{Fr("glo")},C{Fr("bg")}<=C{Fr("ghi")}),"да","нет"))',
          "D": f'=IF(OR(D{Fr("bg")}="",D{Fr("glo")}="",D{Fr("ghi")}=""),"",IF(AND(D{Fr("bg")}>=D{Fr("glo")},D{Fr("bg")}<=D{Fr("ghi")}),"да","нет"))',
          "E": f'=IFERROR(E{Fr("bg")}-E{Fr("gexp")},"")'}, "Ф11 против Ф12–Ф14"),
    ]
    for key, no, nm, fs, note in FROWS:
        assert r == Fr(key)
        put(ws, r, 1, no)
        put(ws, r, 2, nm)
        pct = key in ("bg", "gexp", "glo", "ghi", "gin")
        for c, colno in (("C", 3), ("D", 4), ("E", 5)):
            if c in fs:
                put(ws, r, colno, fs[c], NF[1] if pct else NF[0])
            else:
                put(ws, r, colno, None, fill=SFILL)
        if not pct:
            put(ws, r, 6, f'=IFERROR(E{r}/1000,"")', NF[1])
        else:
            put(ws, r, 6, None, fill=SFILL)
        put(ws, r, 12, note)
        r += 1
    # ---------------- Контроль
    section("Контроль (все значения должны быть равны 0; суммы — тыс. долл., численность — чел.)",
            ["№", "Проверка", "Офиц.", "Ряд. и серж. сост.", "t + 1", "t", "t − 1", "", "", "Офиц., t", "Ряд. и серж. сост., t",
             "Что означает ошибка"])
    k0 = r
    L = lambda c: f"SUM({c}{R['L0']}:{c}{R['L1']})"  # noqa: E731
    KROWS = [
        ("К1", "Σ строк M-1 + возмещаемые + корректировка − итог раздела I как напечатано (этап 6, проверка 1)",
         {c: f"={L(c)}+{c}{R['reimb']}+{c}{R['undist']}-{c}{R['t1p']}" for c in "EF"},
         "пропущена или неверно введена строка M-1, итоговая строка или знак"),
        ("К2", "Стр. 21 (итог раздела I + строки 300) − итог счёта с начислениями как напечатано (проверка 2)",
         {"E": f"=E{T('21')}*1000-E{R['totp']}", "F": f"=F{T('21')}*1000-F{R['totp']}"},
         "пропущена строка 300 или ошибка в итоге"),
        ("К3", "Строки M-1, не отнесённые к элементам и R (номер вне табл. 3)",
         {c: f"={L(c)}-({c}{T('13')}+{c}{T('14')}+{c}{T('15')}+{c}{T('16')})*1000" for c in "EF"},
         "в запасную строку введён номер вне групп табл. 3 — отнести строку к элементу"),
        ("К4", "Численность: офицеры + рядовой состав + курсанты − итог вида ВС (проверка 4)",
         {c: f"={c}{R['es_оф']}+{c}{R['es_рс']}+{c}{R['es_кур']}-{c}{R['es_итог']}" for c in "EFG"},
         "ошибка ввода численности (например, курсанты включены в рядовой состав)"),
        ("К5", "Возмещаемые расходы введены со знаком плюс (сумма положительных значений)",
         {c: f"=MAX(0,{c}{R['reimb']})" for c in "EF"}, "ввести со знаком минус, как напечатано"),
        ("К6", "Тождество (4): N̄·b(1 + Σk) − (стр. 13 + 20) по категориям; N̄·b(1 + Σk) + R − стр. 21 (всего)",
         {"C": f"=IFERROR(C{M('N')}*C{M('b')}*(1+C{M('Σk')})-(C{T('13')}+C{T('20')})*1000,0)",
          "D": f"=IFERROR(D{M('N')}*D{M('b')}*(1+D{M('Σk')})-(D{T('13')}+D{T('20')})*1000,0)",
          "E": f"=IFERROR(E{M('N')}*E{M('b')}*(1+E{M('Σk')})+(E{M('R')}-E{T('21')})*1000,0)",
          "F": f"=IFERROR(F{M('N')}*F{M('b')}*(1+F{M('Σk')})+(F{M('R')}-F{T('21')})*1000,0)",
          "J": f"=IFERROR(J{M('N')}*J{M('b')}*(1+J{M('Σk')})-(J{T('13')}+J{T('20')})*1000,0)",
          "K": f"=IFERROR(K{M('N')}*K{M('b')}*(1+K{M('Σk')})-(K{T('13')}+K{T('20')})*1000,0)"},
         "контроль формул книги (при правильном вводе и неизменённых формулах всегда 0; ошибки ввода ловят К1–К5)"),
        ("К7", "Разложения: Ф2 + Ф3 + Ф4 − Ф1 (формула (5)); Ф5 + … + Ф10 − Ф3 (формула (6))",
         {"E": f"=IFERROR((E{Fr('dN')}+E{Fr('dc')}+E{Fr('dR')}-E{Fr('dDD')})*1000,0)",
          "F": f"=IFERROR((SUM(E{Fr('db')}:E{Fr('dk_отч')})-E{Fr('dc')})*1000,0)"},
         "контроль формул книги (E — формула (5), F — формула (6))"),
    ]
    for no, nm, fs, note in KROWS:
        put(ws, r, 1, no)
        put(ws, r, 2, nm)
        for c, colno in (("C", 3), ("D", 4), ("E", 5), ("F", 6), ("G", 7), ("J", 10), ("K", 11)):
            if c in fs:
                put(ws, r, colno, fs[c], NF[0], fill=CFILL)
            else:
                put(ws, r, colno, None, fill=SFILL)
        put(ws, r, 12, note)
        r += 1
    put(ws, r, 1, "Итог")
    put(ws, r, 2, "Результат контроля", bold=True)
    put(ws, r, 5, f'=IF(COUNT(E{R["L0"]}:E{R["L1"]})=0,"нет данных",IF(SUMPRODUCT(ABS(C{k0}:K{r - 1}))<0.5,'
                  f'"пройден","ЕСТЬ ОШИБКИ"))', bold=True)
    R["Kres"] = r
    r += 1
    # ---------------- Перенос в табл. 10
    section("Перенос в табл. 10 (сводная таблица): столбец вида ВС; номера строк — как в табл. 10",
            ["№ табл. 10", "Показатель", "", "", "Значение", "Единица", "", "", "", "", "", "Откуда"])
    Tn = lambda n_, c="E": f"{c}{T(n_)}"  # noqa: E731
    ES_ = lambda k_, c: f"{c}{R['es_' + k_]}"  # noqa: E731
    S10 = [
        ("1", "Численность на конец t − 1 фин. г. (факт), с курсантами", f"={ES_('итог', 'G')}/1000", "тыс. чел.", 1, "Ввод 2"),
        ("2", "Численность на конец t фин. г. (оценка), с курсантами", f"={ES_('итог', 'F')}/1000", "тыс. чел.", 1, "Ввод 2"),
        ("3", "Численность на конец t + 1 фин. г. (запрос), с курсантами", f"={ES_('итог', 'E')}/1000", "тыс. чел.", 1, "Ввод 2"),
        ("3.1", "в т. ч. офицеры, t + 1", f"={ES_('оф', 'E')}/1000", "тыс. чел.", 1, "Ввод 2"),
        ("3.2", "рядовой и сержантский состав, t + 1", f"={ES_('рс', 'E')}/1000", "тыс. чел.", 1, "Ввод 2"),
        ("4", "Средняя численность t + 1 (оценка; без курсантов)", f"={Me('N')}/1000", "тыс. чел.", 1, "М1"),
        ("5", "Ассигнование (раздел I), t (закон)", f"={Tn('19', 'F')}/1000", "млрд долл.", 1, "стр. 19"),
        ("6", "то же, t + 1 (запрос)", f"={Tn('19')}/1000", "млрд долл.", 1, "стр. 19"),
        ("7", "Начисления TRICARE, t + 1", f"={Tn('20')}/1000", "млрд долл.", 1, "стр. 20"),
        ("8", "ДД с начислениями, t (закон)", f"={Tn('21', 'F')}/1000", "млрд долл.", 1, "стр. 21"),
        ("9", "ДД с начислениями, t + 1 (запрос)", f"={Tn('21')}/1000", "млрд долл.", 1, "стр. 21"),
        ("10", "Изменение ДД с начислениями, %", f"=G{T('21')}", "%", 1, "стр. 21"),
        ("11", "Базовый оклад, t + 1", f"={Tn('1')}/1000", "млрд долл.", 1, "стр. 1"),
        ("12", "Пособие на жильё (BAH), t + 1", f"={Tn('2')}/1000", "млрд долл.", 1, "стр. 2"),
        ("13", "Пособие на питание (BAS) и питание в натуральной форме, t + 1", f"=({Tn('3')}+{Tn('5')})/1000", "млрд долл.", 1,
         "стр. 3 + 5"),
        ("14", "Поощрительные и специальные выплаты, t + 1", f"=({Tn('6')}+{Tn('7')})/1000", "млрд долл.", 1, "стр. 6 + 7"),
        ("15", "Прочие и выходные пособия, t + 1", f"=({Tn('8')}+{Tn('9')})/1000", "млрд долл.", 1, "стр. 8 + 9"),
        ("16", "Пенсионный фонд, TSP, социальное страхование, t + 1", f"=({Tn('10')}+{Tn('11')}+{Tn('12')})/1000", "млрд долл.",
         1, "стр. 10 + 11 + 12"),
        ("17", "R: курсанты, переезды, прочие, возмещаемые, корректировки, t + 1", f"={Me('R')}/1000", "млрд долл.", 1, "М10"),
        ("18", "Средний базовый оклад b, t + 1", f"={Me('b')}", "тыс. долл.", 1, "М2"),
        ("19", "ДД офицеров и рядового состава на 1 чел., t + 1", f"={Tn('24')}", "тыс. долл.", 1, "стр. 24"),
        ("20", "ДД с начислениями на 1 чел., t + 1", f"={Tn('27')}", "тыс. долл.", 1, "стр. 27"),
        ("21", "Бюджетный аналог RMC на 1 офицера, t + 1", f"={Tn('25', 'C')}", "тыс. долл.", 1, "стр. 25"),
        ("22", "то же, на 1 военнослужащего рядового и сержантского состава", f"={Tn('25', 'D')}", "тыс. долл.", 1, "стр. 25"),
        ("23–24", "RMC по «Приложению» — только в столбце «МО» (вводная часть «Приложения»)", "—", "", None, "—"),
        ("25", "k_жил, t + 1", f"={Me('k_жил')}", "доля оклада", 3, "М3"),
        ("26", "k_пит, t + 1", f"={Me('k_пит')}", "доля оклада", 3, "М4"),
        ("27", "k_сп, t + 1", f"={Me('k_сп')}", "доля оклада", 3, "М5"),
        ("28", "k_проч, t + 1", f"={Me('k_проч')}", "доля оклада", 3, "М6"),
        ("29", "k_отч, t + 1", f"={Me('k_отч')}", "доля оклада", 3, "М7"),
        ("30", "Σk, t + 1", f"={Me('Σk')}", "доля оклада", 3, "М8"),
        ("31", "Σk, t", f"={Me('Σk', 'F')}", "доля оклада", 3, "М8"),
        ("32", "Рост среднего оклада b, %", f"=E{Fr('bg')}", "%", 1, "Ф11"),
        ("33", "Прирост ДД с начислениями", f"=F{Fr('dDD')}", "млрд долл.", 1, "Ф1"),
        ("34", "в т. ч. за счёт средней численности", f"=F{Fr('dN')}", "млрд долл.", 1, "Ф2"),
        ("35", "за счёт ДД на 1 чел. (без R)", f"=F{Fr('dc')}", "млрд долл.", 1, "Ф3"),
        ("36", "за счёт изменения R", f"=F{Fr('dR')}", "млрд долл.", 1, "Ф4"),
        ("37", "Начисления в пенсионный фонд, % оклада: t", f"={Me('rpa', 'F')}", "%", 1, "М13"),
        ("38", "то же: t + 1", f"={Me('rpa')}", "%", 1, "М13"),
        ("39", "Факт t − 1: обязательства (0900)", f"=G{R['o900']}/1000", "млрд долл.", 1, "Ввод 4"),
        ("40", "Факт t − 1: начисления TRICARE", f"=G{R['med']}/1000", "млрд долл.", 1, "Ввод 4"),
        ("41", "Факт t − 1: ДД с начислениями (0799 + TRICARE)", f"=(G{R['o799']}+G{R['med']})/1000", "млрд долл.", 1, "Ввод 4"),
        ("42", "Факт t − 1: File B, обязательства (D + R)", f"=G{R['fb']}/1000", "млрд долл.", 1, "Ввод 4"),
        ("43", "File B минус «Приложение» (0900)", f"=G{R['fb']}-G{R['o900']}", "млн долл.", 1, "Ввод 4"),
        ("44", "Факт t − 1: ДД с начислениями на 1 чел. (по численности на конец t − 1 без курсантов)",
         f'=IFERROR((G{R["o799"]}+G{R["med"]})*1000/({ES_("оф", "G")}+{ES_("рс", "G")}),"")', "тыс. долл.", 1, "Ввод 2, 4"),
    ]
    R["S10"] = {}
    for no, nm, f_, unit, p_, src in S10:
        R["S10"][no] = r
        put(ws, r, 1, no)
        put(ws, r, 2, nm)
        put(ws, r, 5, f_, NF[p_] if p_ is not None else None, center=(p_ is None))
        put(ws, r, 6, unit)
        put(ws, r, 12, src)
        r += 1
    return R


ws = wb.create_sheet("Шаблон")
TPL_R = template(ws)
ws.freeze_panes = "C4"
# сводная таблица (форма для заполнения) — как в ред. 1
r = ws.max_row + 3
ws.cell(row=r, column=1, value="Сводная таблица (форма для заполнения): столбцы видов ВС — из раздела «Перенос в табл. 10» "
        "копий этого листа (номера строк совпадают); резервы и НГ и МО — по расчётной таблице следующего года.").font = Font(bold=True)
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

ws = wb.create_sheet("Пример (СВ, 2027)")
EX_R = template(ws, "СВ")
ws.freeze_panes = "C4"

# ----------------------------------------------------------------------------- Адреса
ws = wb.create_sheet("Адреса")
ws["A1"] = ("Адреса показателей: документ, место, страницы выпуска на 2027 фин. г. (печатные; в скобках — страницы файла), "
            "набор данных проекта и раздел листа «Шаблон», куда вводится показатель")
ws["A1"].font = Font(bold=True, size=12)
SV = ["СВ", "ВМС", "МП", "ВВС", "КС", "СВр", "ВМСр", "МПр", "ВВСр", "СВнг", "ВВСнг"]
SVH = ["СВ", "ВМС", "МП", "ВВС", "КС", "Резерв СВ", "Резерв ВМС", "Резерв МП", "Резерв ВВС", "НГ СВ", "НГ ВВС"]
cols = ["Показатель", "Документ", "Место (таблица, строка)"] + SVH + ["Набор данных (data/milpers)", "Лист «Шаблон»"]
header(ws, 3, cols, [40, 42, 46] + [12] * len(SV) + [40, 22])


def pp(tag, k):
    a = ACC[k] if tag != "MED" else MED[k]
    t_ = "APP" if tag == "MED" else tag
    return f"{pg(t_, a)} ({pg(t_, a, printed=False)})"


def es_pages(k):
    ps = sorted(ES_PG[ACC[k]])
    if len(ps) == 1:
        return f"{ps[0][1]} ({ps[0][0]})"
    return f"{ps[0][1]}–{ps[-1][1]} ({ps[0][0]}–{ps[-1][0]})"


ADDR = [
    ("Элементы ДД регулярных сил (строки M-1 5–219), возмещаемые, корректировка, итог раздела I, начисления TRICARE "
     "(стр. 300), итог с TRICARE — запрос на 2027 фин. г.",
     "Доклад Комитета по ассигнованиям Палаты представителей H. Rept. 119-715 (Department of Defense Appropriations Act, 2027)",
     "таблицы «Military Personnel, <вид ВС>» / «Reserve Personnel …» / «National Guard Personnel …», столбец Budget Request; "
     "строки: оклад 5, 60; пенсионный фонд 10, 65; TSP 11, 66 (резервы — 94); BAH 25, 80; BAS 30, 115; поощрительные 35, 85; "
     "специальные 40, 90; пособия 45, 95; выходные 50, 100; соц. страхование 55, 105; курсанты 110; питание в натуральной "
     "форме 120, 121; переезды 125–165; прочие 170–219; TRICARE 300",
     {k: pp("K1", k) for k in SV}, "m1_elements_fy2027_request_hrpt119-715.csv", "Ввод 1, столбец E"),
    ("То же — закон на 2026 фин. г.",
     "Совместное пояснительное заявление к разд. A закона P.L. 119-75 (Joint Explanatory Statement, DoD Appropriations Act, 2026)",
     "те же таблицы, столбец Final Bill (печатные номера страниц таблиц — рукописные: 25a, 25b …)",
     {k: pp("K2", k) for k in SV}, "m1_elements_fy2026_enacted_jes.csv", "Ввод 1, столбец F"),
    ("Численность на конец года: 2025 (факт), 2026 (оценка), 2027 (запрос); офицеры, рядовой и сержантский состав, "
     "курсанты; отобранный резерв", "«Приложение к бюджету США на 2027 фин. г.», глава Department of War, раздел MILITARY PERSONNEL",
     "вводная часть, таблица YEAR-END NUMBER (Active Forces; Reserve Forces)", {k: es_pages(k) for k in SV},
     "milpers_svod_po_vidam_vs.csv (indicator ye_*)", "Ввод 2"),
    ("Численность, утверждённая законом (2025, 2026), и запрос 2027", "JES к P.L. 119-75; H. Rept. 119-715",
     "Summary of Military Personnel End Strength", {k: "JES 23 (24); H. Rept. 21 (29)" for k in SV}, "m1_end_strength_hrpt_jes.csv",
     "— (справочно)"),
    ("Утверждённая численность на конец года t (закон о полномочиях)", "P.L. 119-60, National Defense Authorization Act for FY 2026",
     "ст. 401 (регулярные силы), ст. 411 (отобранный резерв)", {}, "—", "— (справочно)"),
    ("Ассигнования с начислениями TRICARE (2026 — закон, 2027 — запрос), итоги МО", "«Приложение к бюджету США на 2027 фин. г.»",
     "вводная часть, таблица Military Personnel Totals with TRICARE Accrual Amounts", {k: "235 (1)" for k in SV},
     "appendix_fy2027_milpers_intro.csv (table = tricare)", "— (сверка итогов, проверка 3)"),
    ("Факт 2025: обязательства по программной деятельности 0001–0006, 0799, 0801, 0900; ассигнования 1100, 1200",
     "«Приложение к бюджету США на 2027 фин. г.»", "счёт «Содержание военнослужащих» вида ВС, таблица Program and Financing, столбец 2025 actual",
     {k: pp("APP", k) for k in SV}, "appendix_fy2027_milpers_lines.csv", "Ввод 4 (0799, 0900)"),
    ("Факт 2025: классы 11.6, 11.7, 12.2 (две строки), 13.0", "«Приложение к бюджету США на 2027 фин. г.»",
     "тот же счёт, таблица Object Classification (direct)", {k: pp("APP", k) for k in SV}, "appendix_fy2027_milpers_lines.csv",
     "— (справочно)"),
    ("Начисления TRICARE (факт 2025, оценка 2026, запрос 2027)", "«Приложение к бюджету США на 2027 фин. г.»",
     "счёт Medicare-Eligible Retiree Health Fund Contribution вида ВС, Program and Financing, строки 0001–0002, 0900, 1100",
     {k: f"{MED[k]}: " + pp("MED", k) for k in SV}, "appendix_fy2027_milpers_lines.csv", "Ввод 4 (0900 счёта взносов)"),
    ("Факт 2025 по данным исполнения", "USAspending.gov, File B (Account Breakdown by Program Activity & Object Class), 2025 фин. г., период 12",
     "поля federal_account_symbol, program_activity_code, object_class_code, direct_or_reimbursable, obligations_incurred (действующие TAS)",
     {k: ACC[k] for k in SV}, "fileb_fy2025_milpers_summary.csv", "Ввод 4 (File B)"),
    ("Повышение оклада: 2026 — 3,8 %; 2027 — 7/6/5 %; RMC 2027 — более 90 000 / 155 400 долл.",
     "JES к P.L. 119-75; «Приложение к бюджету США на 2027 фин. г.»; H. Rept. 119-715",
     "JES с. 23 (24 файла); «Приложение» с. 235, вводная часть; H. Rept. с. 6 (14 файла)", {},
     "m1_text_quotes_hrpt_jes.csv; appendix_fy2027_milpers_intro.csv (table = text)", "Ввод 3"),
    ("Повышение 2027 г. в среднем — 6,2 %", "CRS Insight IN12706 (14.07.2026)", "с. 2, Table 1, примечание a", {},
     "проверяется по PDF скриптом", "Ввод 3"),
    ("Шкала месячных базовых окладов", "Указ Президента № 14368 (Executive Order 14368, 90 FR 60521)", "приложение 8; с. 7–13 файла",
     {}, "—", "— (справочно)"),
    ("Средняя численность и ставки по элементам (заменяют оценку по формуле (1))", "Бюджетные обоснования видов ВС "
     "(Military Personnel Justification Books)", "разд. 3 (Average Strength), разд. 4 (элементы)", {}, "—", "— (при наличии)"),
]
r = 4
for name, doc, place, pages, ds, tpl in ADDR:
    put(ws, r, 1, name)
    put(ws, r, 2, doc)
    put(ws, r, 3, place)
    for j, k in enumerate(SV, 4):
        put(ws, r, j, pages.get(k, ""))
    put(ws, r, 4 + len(SV), ds)
    put(ws, r, 5 + len(SV), tpl)
    r += 1
ws.freeze_panes = "A4"
# формулы без сохранённых значений: Excel и LibreOffice пересчитывают книгу при открытии
wb.calculation = CalcProperties(fullCalcOnLoad=True)
wb.save(OUT_XLSX)
sys.stdout.write("\n".join(MD)[:3000] + "\n…\n")
print(f"файлы: {OUT_MD.relative_to(ROOT)}, {OUT_XLSX.relative_to(ROOT)}")
