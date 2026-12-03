"""Сверка «Приложения к бюджету правительства США на 2027 фин. г.» (по счетам) со сводной формой
OP-8 МО и таблицей численности обзорного тома: 2025 фин. г. (факт). Редакция v1.2
(таблицы v1 — скрипт из коммита 2307270, таблицы v1.1 — из коммита 0af73ca).

Запуск (из корня репозитория или из любого каталога):
    python3 -I tools/reconcile_appendix_op8.py

Входные данные (только наборы data/, числа из PDF вручную не переносятся):
  data/appendix/appendix_fy2027_civilian_by_account.csv  — строки 1001/2001/3001, классы 11.1–13.0,
                                                           99.0, 99.9 по счетам (A)
  data/appendix/appendix_fy2027_accounts.csv             — перечень таблиц, признак «Сводки численности»
  data/appendix/appendix_fy2027_oc_emp_all_lines.csv     — все строки «Классификации по предметным
                                                           статьям» (для аномалии A01)
  data/op8/dod_summary_fy2025.csv                        — сводная форма OP-8 МО, 2025 фин. г. (B)
  data/op8/fte_by_component_fy2025.csv                   — численность по видам ВС, категориям
                                                           ассигнований и видам найма (B)
  docs/knowledge_base.md (только проверка значений, раздел 7 таблицы классов; повышение окладов
                          гражданских служащих — табл. 8.1, параметры G_FY2026, G_FY2027)
Результат (пересоздаётся при каждом запуске; файлы редакции v1 не трогаются):
  data/reconciliation/appendix_vs_op8_fy2025_fte_v1.2.csv  — сверка среднегодовой численности
  data/reconciliation/appendix_vs_op8_fy2025_oc_v1.2.csv   — сверка предметных статей 11.1–13.0
  data/reconciliation/anomalies_appendix_fy2027_v1.2.csv   — аномалии классификации в Приложении

Единицы: численность — чел. (среднегодовая численность); суммы — млн долл. (OP-8 пересчитывается из
тыс. долл. делением на 1000 без округления); разница = A − B; % = (A − B) / база × 100, база — B,
если в столбце «база_проц» не указано иное.
Коды расхождений — по методике (docs/methodology/metodika_op8_v1.md, табл. 4.2): О — округление;
П — покрытие (у статьи нет формы OP-8: «НИОКР», «Строительство военных объектов», «Жилищное
обеспечение»); В — выпуск/год; Ф — финансирование (прямое/возмездное); М — методическое (разный
показатель/охват); Ош — ошибка источника; «Ош?» — вероятная ошибка (требует подтверждения бюджетным
обоснованием). Код ставится, если причина расхождения установлена или предполагается, в том числе
при нахождении в допуске; «—» — разница нулевая либо причина не установлена (для строк вне допуска это оговорено
в пояснении); пусто — сравнение не выполнялось (форма не извлечена) или строка справочная без сравнения.
Допуски и их происхождение — словарь TOL ниже.
"""
import csv
import importlib.util
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)
r = civcalc.r

VERSION = "v1.2"
F_APP = "data/appendix/appendix_fy2027_civilian_by_account.csv"
F_ACC = "data/appendix/appendix_fy2027_accounts.csv"
F_ALL = "data/appendix/appendix_fy2027_oc_emp_all_lines.csv"
F_OP8 = "data/op8/dod_summary_fy2025.csv"
F_CMP = "data/op8/fte_by_component_fy2025.csv"
F_KB = "docs/knowledge_base.md"
OUT = ROOT / "data" / "reconciliation"
OUT_FTE = f"appendix_vs_op8_fy2025_fte_{VERSION}.csv"
OUT_OC = f"appendix_vs_op8_fy2025_oc_{VERSION}.csv"
OUT_AN = f"anomalies_appendix_fy2027_{VERSION}.csv"

DOC_APP = "«Приложение к бюджету правительства США на 2027 фин. г.», глава «Министерство войны» (Department of War)"
DOC_OVW = "«Обзор статьи „БП и МТО войск“» на 2027 фин. г. (FY2027 Operation and Maintenance Overview)"
ES = "«Сводка численности» (Employment Summary)"
OCL = "«Классификация по предметным статьям» (Object Classification)"
YEAR = "2025"
CLASSES = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
CLS_OP8 = ("11.1", "11.3", "11.5", "12.1", "13.0")          # без 11.8: допущение (методика, п. 3.4: «отдельно не выделяется»)
# Повышение окладов гражданских служащих по календарным годам: 2025 г. — 2,0 %, 2026 г. — 1,0 %, 2027 г. — 0,0 %
# (docs/knowledge_base.md, табл. 8.1, по табл. 5-12 «Национальных оценок оборонного бюджета»). В фин. г. действует 1/4
# повышения предыдущего и 3/4 повышения текущего календарного года: 2026 фин. г. — 1,25 %, 2027 фин. г. — 0,25 %.
G_FY2026 = civcalc.fiscal_year_raise(1.0, 2.0) / 100        # 0,0125
G_FY2027 = civcalc.fiscal_year_raise(0.0, 1.0) / 100        # 0,0025

# --- Отнесение счетов: код → (сокращение, наименование, категория, организация (вид ВС)) ---------
ACCOUNTS = {
    "021-2020": ("OMA", "«БП и МТО» СВ", "OM_ACT", "Army"),
    "017-1804": ("OMN", "«БП и МТО» ВМС", "OM_ACT", "Navy"),
    "017-1106": ("OMMC", "«БП и МТО» морской пехоты", "OM_ACT", "Navy"),
    "057-3400": ("OMAF", "«БП и МТО» ВВС", "OM_ACT", "Air Force"),
    "057-3410": ("OMSF", "«БП и МТО» Космических сил", "OM_ACT", "Air Force"),
    "097-0100": ("OMDW", "«БП и МТО» общеминистерских организаций", "OM_ACT", "Defense-Wide"),
    "097-0107": ("OIG", "Генеральный инспектор МО (Office of the Inspector General)", "OM_ACT", "Defense-Wide"),
    "097-0104": ("USCAAF", "Апелляционный суд ВС США (U.S. Court of Appeals for the Armed Forces)", "OM_ACT", "Defense-Wide"),
    "021-2080": ("OMAR", "«БП и МТО» резерва СВ", "OM_RES", "Army"),
    "017-1806": ("OMNR", "«БП и МТО» резерва ВМС", "OM_RES", "Navy"),
    "017-1107": ("OMMCR", "«БП и МТО» резерва морской пехоты", "OM_RES", "Navy"),
    "057-3740": ("OMAFR", "«БП и МТО» резерва ВВС", "OM_RES", "Air Force"),
    "021-2065": ("OMNG", "«БП и МТО» Национальной гвардии СВ", "OM_NG", "Army"),
    "057-3840": ("OMANG", "«БП и МТО» Национальной гвардии ВВС", "OM_NG", "Air Force"),
    "097-0130": ("DHP/COMP", "«Программа здравоохранения МО» (Defense Health Program); с 2027 фин. г. счёт сохраняется как "
                 "«Программа боевой и оперативной медицины» (Combat and Operational Medicine Program)", "DHP", "Defense-Wide"),
    "097-0146": ("PSC", "«Программа медицинской помощи в частном секторе» (Private Sector Care Program) — новый счёт 2027 фин. г., "
                 "преемник части расходов «Программы здравоохранения МО»", "DHP", "Defense-Wide"),
    "021-2040": ("RDTE-A", "«НИОКР» СВ", "RDTE", "Army"),
    "017-1319": ("RDTE-N", "«НИОКР» ВМС", "RDTE", "Navy"),
    "057-3600": ("RDTE-AF", "«НИОКР» ВВС", "RDTE", "Air Force"),
    "057-3620": ("RDTE-SF", "«НИОКР» Космических сил", "RDTE", "Air Force"),
    "097-0400": ("RDTE-DW", "«НИОКР» общеминистерских организаций", "RDTE", "Defense-Wide"),
    "097-3007": ("GDA", "фонд «Золотой купол для Америки» (Golden Dome for America Fund)", "RDTE", "Defense-Wide"),
    "021-2050": ("MC-A", "«Строительство военных объектов» СВ", "MILCON", "Army"),
    "097-0516": ("BRAC", "счёт перепрофилирования и закрытия военных объектов МО (Base Realignment and Closure, BRAC)", "MILCON", "Defense-Wide"),
    "021-0725": ("FH-A", "«Жилищное обеспечение» СВ (эксплуатация)", "FH", "Army"),
    "017-0735": ("FH-N", "«Жилищное обеспечение» ВМС и морской пехоты (эксплуатация)", "FH", "Navy"),
    "057-0745": ("FH-AF", "«Жилищное обеспечение» ВВС (эксплуатация)", "FH", "Air Force"),
    "097-0390": ("CHEM", "уничтожение химических веществ и боеприпасов (Chemical Agents and Munitions Destruction)", "PROC", "Defense-Wide"),
    "097-0360": ("DPA", "закупки по закону об оборонном производстве (Defense Production Act Purchases)", "PROC", "Defense-Wide"),
    "097-4930.001": ("AWCF", "оборотный фонд СВ (097-4930.001)", "DWCF", "Army"),
    "097-4930.002": ("NWCF", "оборотный фонд ВМС (097-4930.002)", "DWCF", "Navy"),
    "097-4930.003": ("AFWCF", "оборотный фонд ВВС (097-4930.003)", "DWCF", "Air Force"),
    "097-4930.004": ("DeCA", "оборотный фонд, Агентство продовольственных магазинов (097-4930.004)", "DWCF", "Defense-Wide"),
    "097-4930.005": ("DWWCF", "оборотный фонд общеминистерских организаций (097-4930.005)", "DWCF", "Defense-Wide"),
    "097-4932": ("DCSA", "оборотный фонд Агентства контрразведки и безопасности МО (097-4932)", "DWCF_X", "Defense-Wide"),
    "097-4950": ("PRMRF", "оборотный фонд содержания комплекса Пентагона (097-4950)", "DWCF_X", "Defense-Wide"),
    "097-4931": ("BMF", "фонд содержания зданий (097-4931)", "DWCF_X", "Defense-Wide"),
    "097-4555": ("NDSTF", "фонд операций с национальным оборонным резервом (097-4555)", "DWCF_X", "Defense-Wide"),
    "097-0111": ("DAWDA", "фонд развития кадров закупок МО (097-0111)", "DAWDF", "Defense-Wide"),
}
CATEGORIES = [  # ключ, наименование, название в fte_by_component_fy2025.csv
    ("OM_ACT", "«БП и МТО» регулярных сил и общеминистерских организаций", "O&M Active & Defense-Wide"),
    ("OM_RES", "«БП и МТО» резервов", "O&M Reserve"),
    ("OM_NG", "«БП и МТО» Национальной гвардии", "O&M National Guard"),
    ("DHP", "«Программа здравоохранения МО» и счёт-преемник", "Defense Health Program"),
    ("RDTE", "«НИОКР»", "Research, Test & Evaluation"),
    ("MILCON", "«Строительство военных объектов»", "Military Construction"),
    ("FH", "«Жилищное обеспечение»", "Family Housing"),
    ("PROC", "«Закупки ВВТ»", "Procurement"),
    ("DWCF", "«Оборотные фонды МО» (9 фондов раздела «Оборотные и управленческие фонды»)", "Defense Working Capital Fund"),
    ("DAWDF", "фонд развития кадров закупок МО", "Defense Acquisition Workforce Development Fund"),
]
SERVICES = [("Army", "СВ", "021"), ("Navy", "ВМС", "017"), ("Air Force", "ВВС", "057"), ("Defense-Wide", "общеминистерские организации", "097")]
NO_OP8 = ("RDTE", "MILCON", "FH")       # статьи без форм OP-8 (методика, п. 3.5) — единственные с кодом П


def load_csv(path):
    with open(ROOT / path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------------------- загрузка данных
APP_ROWS = load_csv(F_APP)
ALL_ROWS = load_csv(F_ALL)
ACC_ROWS = load_csv(F_ACC)
OP8_ROWS = load_csv(F_OP8)
CMP_ROWS = load_csv(F_CMP)

TITLE, GROUP = {}, {}
EMP = defaultdict(lambda: defaultdict(dict))   # EMP[year][acc][line] = (value, page, printed_page)
OC = defaultdict(lambda: defaultdict(dict))    # OC[year][acc][(block, line)] = (value, page, printed_page)
for x in APP_ROWS:
    if x["id_code"].split("-")[2] != "0":
        # законодательные предложения: классов 11–13 и «Сводки численности» нет (data/appendix/README.md, п. 11)
        assert x["schedule"] != "Employment Summary" and not (x["line"] in CLASSES and int(x["value"])), x
        continue
    a = x["account_code"]
    TITLE[a], GROUP[a] = x["account_title"], x["group"]
    v = (int(x["value"]), int(x["page"]), int(x["printed_page"]))
    if x["schedule"] == "Employment Summary":
        EMP[x["year"]][a][x["line"]] = v
    else:
        OC[x["year"]][a][(x["block"], x["line"])] = v
for x in ACC_ROWS:
    if x["transmittal_code"] == "0":
        TITLE.setdefault(x["account_code"], x["account_title"])
        GROUP.setdefault(x["account_code"], x["group"])
HAS_ES = {x["account_code"]: x["has_employment_summary"] == "1" for x in ACC_ROWS if x["transmittal_code"] == "0"}
PF_PAGE = {x["account_code"]: (int(x["pf_page"]), int(x["pf_printed_page"])) for x in ACC_ROWS if x["transmittal_code"] == "0"}

OP8 = {(x["funding"], x["row"]): x for x in OP8_ROWS}
CMP = {(x["dimension"], x["org"]): int(x["c_fte"]) for x in CMP_ROWS}
OP8_PAGE = OP8[("T", "T3")]["file_page"]
CMP_PAGE = CMP_ROWS[0]["file_page"]


def op8(funding, row, col):
    """Значение сводной формы OP-8: численность — чел.; суммы — млн долл. (из тыс. долл.)."""
    v = OP8[(funding, row)][col]
    if v in ("", None):
        return None
    v = float(v)
    return v if col[:2] in ("a_", "b_", "c_") else v / 1000.0


def op8_src(funding, row, col):
    fn = {"T": "всего (Total)", "D": "прямое финансирование (Direct)", "R": "возмездное финансирование (Reimbursable)"}[funding]
    return (f"{DOC_OVW}, сводная форма OP-8 МО, 2025 фин. г. (факт), с. {OP8_PAGE} файла (с. 122 тома); "
            f"{F_OP8}: funding={funding} ({fn}), row={row}, столбец {col}")


def cmp_src(dim, org):
    return (f"{DOC_OVW}, раздел Civilian Personnel, таблица DoD Civilians by Organization, Type of Hire, "
            f"and Appropriation, с. {CMP_PAGE} файла; {F_CMP}: dimension={dim}, org={org}")


def emp(a, line, year=YEAR):
    v = EMP[year].get(a, {}).get(line)
    return v[0] if v else 0


def ocv(a, block, line, year=YEAR):
    v = OC[year].get(a, {}).get((block, line))
    return v[0] if v else 0


def pages_of(a, kind="all", years=(YEAR,)):
    """Страницы файла и печатные страницы таблиц счёта (в порядке страниц)."""
    s = set()
    for y in years:
        if kind in ("es", "all"):
            s |= {(v[1], v[2]) for v in EMP[y].get(a, {}).values()}
        if kind in ("oc", "all"):
            s |= {(v[1], v[2]) for v in OC[y].get(a, {}).values()}
    return sorted(s)


def fmt_pages(ps, i):
    """Перечень страниц одного счёта: «95–96» для подряд идущих, иначе через запятую."""
    vals = [p[i] for p in ps]
    if not vals:
        return "—"
    if len(vals) > 1 and vals == list(range(vals[0], vals[-1] + 1)):
        return f"{vals[0]}–{vals[-1]}"
    return ", ".join(str(v) for v in vals)


def app_src(accs, what, kind="es"):
    parts = []
    for a in accs:
        ps = pages_of(a, kind)
        parts.append(f"{a} [с. {fmt_pages(ps, 0)} файла / {fmt_pages(ps, 1)} печ.]" if ps else f"{a} [нет таблицы]")
    return f"{DOC_APP}; {F_APP}: year=2025 (2025 actual), {what}; счета: " + ", ".join(parts)


# --- проверка полноты отнесения счетов -----------------------------------------------------------
for a in set(EMP[YEAR]) | set(OC[YEAR]):
    has_fte = any(v[0] for v in EMP[YEAR].get(a, {}).values())
    has_cls = any(ocv(a, b, c) for b in ("direct", "reimbursable", "allocation") for c in CLASSES)
    if (has_fte or has_cls) and a not in ACCOUNTS and GROUP[a] != "Military Personnel":
        sys.exit(f"Счёт {a} ({TITLE[a]}) с численностью/классами 11–13 не отнесён к категории — дополните ACCOUNTS")
for a in ACCOUNTS:
    assert a in TITLE, f"счёт {a} отсутствует в наборе"
MILPERS = sorted(a for a in TITLE if GROUP[a] == "Military Personnel")
assert {a[:3] for a in EMP[YEAR]} <= {"021", "017", "057", "097"}


# ----------------------------------------------------------------------------- оформление строк
def t_fte(v):
    if v is None:
        return ""
    return f"{r(v / 1000, 1)} тыс. чел." if abs(v) >= 1000 else f"{r(v, 0)} чел."


def t_mln(v):
    if v is None:
        return ""
    if abs(v) >= 100:
        return f"{r(v / 1000, 1)} млрд долл."
    return f"{r(v, 0 if float(v).is_integer() else 1)} млн долл."


def t_rate(v):
    return "" if v is None else f"{r(v, 1)} тыс. долл."


def t_pct(v):
    return "" if v is None else f"{r(v, 1)} %"


def num(v, p=3):
    if v is None:
        return ""
    if isinstance(v, int) or float(v).is_integer():
        return str(int(v))
    return f"{v:.{p}f}"


def pct_txt(p):
    return r(p, 3 if abs(p) < 0.01 else 2 if abs(p) < 0.1 else 1)


TOL = {
    "tot": (0.1, "±0,1 %: в методике (табл. 6.1) — допуск для суммы организаций против итога МО по численности; к сверке "
                 "итогов Приложения и формы OP-8 применён по аналогии"),
    "cat": (2.0, "±2 % — верхняя граница «совпадение или различие ≤ 1–2 %» табл. 4.1 методики (численность по статьям "
                 "против строк 1001 и 2001)"),
    "serv": (2.0, "±2 % — по аналогии с категориями ассигнований; для видов ВС допуска в методике нет"),
    "dirk": (3.0, "±3 % — табл. 4.1 методики (k прямого финансирования против классов 11.1–13.0 Приложения)"),
    "reik": (3.0, "±3 % — табл. 4.1 методики для прямого финансирования; к возмездному направлению применён по аналогии"),
    "totk": (5.0, "±5 % — табл. 6.1 методики для сверки формы с USAspending.gov (классы 11.1–13.0); к Приложению применён по аналогии"),
    "rate": (None, "120–185 тыс. долл. на одного служащего (табл. 6.1 методики)"),
    "none": (None, "—"),
}

FTE_ROWS, OC_ROWS = [], []
NOT_EXTRACTED = "не сверено (форма не извлечена)"


def add(rows, rid, section, cut, ind, a, a_unit, a_src, b, b_unit, b_src, tol, code, expl, fmt, status=None,
        pct_base=None, pct_base_label="B"):
    diff = pct = None
    if a is not None and b is not None:
        diff = a - b
        base = b if pct_base is None else pct_base
        pct = diff / base * 100 if base and fmt != "pct" else None
    tv, tdesc = TOL[tol]
    if status is None:
        if b is None:
            status = "не сверено (нет значения B)"
        elif a is None:
            status = "не сверено (нет значения A)"
        elif diff == 0:
            status = "совпадает"
        elif tv is not None and pct is not None and abs(pct) <= tv:
            status = "в допуске"
        elif tv is None:
            status = "справочно"
        else:
            status = "вне допуска"
    sens = ""
    if tol in ("cat", "serv") and (pct is not None or (diff is not None and diff == 0)):
        sens = "совпадает" if diff == 0 else ("в допуске" if abs(pct) <= 1.0 else "вне допуска")
    f = {"fte": t_fte, "mln": t_mln, "rate": t_rate, "pct": t_pct}[fmt]
    rows.append({
        "id": rid, "раздел": section, "разрез": cut, "показатель": ind,
        "A_значение": num(a), "A_единица": a_unit, "A_источник": a_src,
        "B_значение": num(b), "B_единица": b_unit, "B_источник": b_src,
        "разница_A_минус_B": num(diff), "разница_проц": "" if pct is None else f"{pct:.3f}",
        "база_проц": "" if pct is None else pct_base_label,
        "допуск": tdesc, "статус": status, "статус_при_допуске_1_проц": sens, "код": code, "пояснение": expl,
        "A_для_текста": f(a), "B_для_текста": f(b),
        "разница_для_текста": "" if diff is None else (
            (f"{r(diff, 1)} п. п." if fmt == "pct" else f(diff)) + ("" if pct is None else f" ({pct_txt(pct)} % от {pct_base_label})")),
    })


# ============================================================================= 1. ЧИСЛЕННОСТЬ
def fsum(accs, lines=("1001", "2001", "3001")):
    return sum(emp(a, l) for a in accs for l in lines)


def is_rev(a):
    return ACCOUNTS[a][2] in ("DWCF", "DWCF_X")


ES_ACCS = sorted(a for a in EMP[YEAR] if any(v[0] for v in EMP[YEAR][a].values()))
F1001, F2001, F3001 = fsum(ES_ACCS, ("1001",)), fsum(ES_ACCS, ("2001",)), fsum(ES_ACCS, ("3001",))
F12 = F1001 + F2001
FALL = F12 + F3001
T1c, T2c, T3c, T4c, T5c = (op8("T", x, "c_fte") for x in ("T1", "T2", "T3", "T4", "T5"))
RES37 = int(T3c) - F12                                       # остаток прямого найма (37)
U = "чел. (среднегодовая численность)"
SRC_ALL12 = app_src(ES_ACCS, f"строки 1001+2001 (все счета со {ES})")
SRC_ALL = app_src(ES_ACCS, f"строки 1001+2001+3001 (все счета со {ES})")
BYCON = (f"Совпадение выполняется по построению и независимым подтверждением не является: T5 = T3 + T4 по форме, а оба "
         f"разреза обзорного тома дают {int(T5c)}, оба разреза Приложения — {F12}; остаток — тот же, что в F1.3 "
         f"({RES37} чел.). Процент — от T5.")

S = "1. Итоги МО"
add(FTE_ROWS, "F1.1", S, "МО в целом", "Приложение 1001+2001+3001 против итога формы OP-8 (T5, с косвенным наймом)",
    FALL, U, SRC_ALL, T5c, U, op8_src("T", "T5", "c_fte"), "tot", "М",
    "Разный охват: в Приложении нет работников косвенного найма (T4), но есть строка 3001 (численность счёта-распределения "
    "«БП и МТО» общеминистерских организаций). Разложение с остатком: −T4 + 3001 − остаток = "
    f"−{r(T4c, 0)} + {r(F3001, 0)} − {RES37} = {r(FALL - int(T5c), 0)}.", "fte")
add(FTE_ROWS, "F1.2", S, "МО в целом", "Приложение 1001+2001+3001 против прямого найма OP-8 (T3)",
    FALL, U, SRC_ALL, T3c, U, op8_src("T", "T3", "c_fte"), "tot", "М",
    f"Разница почти равна строке 3001 ({F3001}): численность счёта-распределения в форму OP-8 не входит (согласуется с "
    "методикой, табл. 4.1: ряд OMB включает персонал распределённых счетов).", "fte")
add(FTE_ROWS, "F1.3", S, "МО в целом", "Приложение 1001+2001 против прямого найма OP-8 (T3 = T1 + T2) — основная пара",
    F12, U, SRC_ALL12, T3c, U, op8_src("T", "T3", "c_fte"), "tot", "—",
    "Строки 1001+2001 Приложения = прямой найм (граждане США и иностранные граждане прямого найма). Остаток "
    f"{r(-RES37, 0)} чел. в пределах допуска; по имеющимся данным его счёт не локализуется "
    "(нужны таблицы численности по видам ВС обзорного тома). Единственная независимая проверка итога: остальные "
    "совпадения итогов (F1.6, F2.IH, F3.SUM) выполняются по построению.", "fte")
add(FTE_ROWS, "F1.4", S, "проверка гипотезы", "Гипотеза «1001+2001 = граждане США (T1)»",
    F12, U, SRC_ALL12, T1c, U, op8_src("T", "T1", "c_fte"), "tot", "М",
    f"Отклонена: превышение {F12 - int(T1c)} ≈ T2 = {int(T2c)} (иностранные граждане прямого найма; разница "
    f"{r(F12 - int(T1c) - int(T2c), 0)}) — значит, 1001+2001 включают иностранных граждан прямого найма.", "fte")
add(FTE_ROWS, "F1.5", S, "проверка гипотезы", "Гипотеза «1001+2001 = граждане США + косвенный найм (T1 + T4)»",
    F12, U, SRC_ALL12, T1c + T4c, U, op8_src("T", "T1", "c_fte") + " + row=T4", "tot", "М",
    "Отклонена (−1,3 %); совпадает только вариант T3 (строка F1.3).", "fte")
add(FTE_ROWS, "F1.6", S, "МО в целом", "Неявный косвенный найм: T5 − (1001+2001) против T4",
    T5c - F12, U, op8_src("T", "T5", "c_fte") + " минус " + F_APP + " (1001+2001)", T4c, U, op8_src("T", "T4", "c_fte"),
    "tot", "—", BYCON, "fte", pct_base=T5c, pct_base_label="T5")
add(FTE_ROWS, "F1.7", S, "МО в целом", "Строка 1001 (прямое финансирование) против c формы OP-8, прямое финансирование (Direct)",
    F1001, U, app_src(ES_ACCS, "строка 1001"), None, U,
    f"{F_OP8}: для funding=D есть только k (T1); численность по прямому финансированию не извлечена", "none", "",
    "Страницы сводной формы для прямого и возмездного финансирования есть в обзорном томе, но в набор не перенесены.",
    "fte", status=NOT_EXTRACTED)
add(FTE_ROWS, "F1.8", S, "МО в целом", "Строка 2001 (возмездное финансирование) против c формы OP-8, возмездное финансирование (Reimbursable)",
    F2001, U, app_src(ES_ACCS, "строка 2001"), None, U,
    f"{F_OP8}: для funding=R есть только k (T1); численность не извлечена", "none", "",
    f"См. F1.7. В Приложении 2001 = оборотные фонды ({fsum([a for a in ES_ACCS if is_rev(a)], ('2001',))}) + счета, "
    f"финансируемые ассигнованиями ({fsum([a for a in ES_ACCS if not is_rev(a)], ('2001',))}).", "fte", status=NOT_EXTRACTED)
add(FTE_ROWS, "F1.9", S, "МО в целом", "Строка 3001 (счёт-распределение, Allocation Account) против формы OP-8",
    F3001, U, app_src(["097-0100"], "строка 3001"), 0, U, "форма OP-8 строки для счетов-распределений не содержит", "none", "М",
    "Численность счёта-распределения входит в ряд OMB, но не в форму OP-8 (F1.2–F1.3). Значение 3868 одинаково в 2025 фин. г. "
    "(факт), 2026 фин. г. (оценка) и 2027 фин. г. (запрос) — аномалия A03.", "fte", status="справочно")
d_share_fte = F1001 / F12 * 100
d_share_k = op8("D", "T1", "k_comp_benefits") / (op8("D", "T1", "k_comp_benefits") + op8("R", "T1", "k_comp_benefits")) * 100
add(FTE_ROWS, "F1.10", S, "структура финансирования", "Доля 1001 в 1001+2001 против доли прямого финансирования в k (T1) формы OP-8, %",
    d_share_fte, "%", app_src(ES_ACCS, "1001 / (1001+2001)"), d_share_k, "%",
    op8_src("D", "T1", "k_comp_benefits") + " / (D + R)", "none", "М",
    "Справочно: разные показатели (доля численности против доли расходов). С переносом численности Агентства продовольственных "
    f"магазинов (11 523, строка 2001) в прямое финансирование доля 1001 — {r((F1001 + emp('097-4930.004', '2001')) / F12 * 100, 1)} %.",
    "pct", status="справочно")

# --- 2. Виды ВС ---------------------------------------------------------------------------------
S = "2. Виды ВС"
for code, name in (("021", "СВ (021)"), ("017", "ВМС (017)"), ("057", "ВВС (057)"),
                   ("097", "общеминистерские организации (097), включая оборотные фонды 097-4930.001–.005")):
    accs = [a for a in ES_ACCS if a.startswith(code)]
    for line in ("1001", "2001", "3001"):
        v = fsum(accs, (line,))
        if line == "3001" and not v:
            continue
        add(FTE_ROWS, f"F2.{code}.{line}", S, f"код агентства: {name}", f"строка {line}", v, U, app_src(accs, f"строка {line}"),
            None, U, "в обзорном томе виды ВС — по организациям (оборотные фонды видов ВС — у видов ВС); сравнение — строки F2.<вид ВС>",
            "none", "", "Свод по коду агентства в коде счёта; оборотные фонды видов ВС имеют код 097-4930.00x.", "fte",
            status="справочно")
    add(FTE_ROWS, f"F2.{code}.T", S, f"код агентства: {name}", "1001+2001+3001", fsum(accs), U, app_src(accs, "1001+2001+3001"),
        None, U, "—", "none", "", "Сумма по коду агентства.", "fte", status="справочно")
IH_SERV = {}
for org, name, code in SERVICES:
    accs = [a for a in ES_ACCS if ACCOUNTS.get(a, (None, None, None, None))[3] == org]
    v12 = fsum(accs, ("1001", "2001"))
    b = CMP[("service", org)]
    IH_SERV[org] = b - v12
    pct = (v12 - b) / b * 100
    note = ""
    if 1.0 < abs(pct) <= 2.0:
        note = " При допуске 1 % — вне допуска."
    elif 2.0 < abs(pct) <= 2.5:
        note = " Вне допуска только при выбранном допуске 2 % (для видов ВС допуска в методике нет)."
    add(FTE_ROWS, f"F2.{org}", S, f"вид ВС (по организации): {name}",
        "1001+2001 (оборотный фонд вида ВС отнесён к виду ВС) против численности вида ВС в обзорном томе (с косвенным наймом)",
        v12, U, app_src(accs, "1001+2001"), b, U, cmp_src("service", org), "serv", "М",
        f"В обзорном томе численность вида ВС включает косвенный найм; неявный косвенный найм = {b - v12} чел. "
        "Разбивка T4 по видам ВС в наборе отсутствует — проверить по таблице численности вида ВС обзорного тома." + note, "fte")
    if org == "Defense-Wide":
        add(FTE_ROWS, "F2.Defense-Wide+3001", S, f"вид ВС (по организации): {name}", "1001+2001+3001 против численности в обзорном томе",
            v12 + F3001, U, app_src(accs, "1001+2001+3001"), b, U, cmp_src("service", org), "serv", "М",
            "С учётом 3001 Приложение превышает обзорный том — согласуется с тем, что 3001 в обзорный том не входит.", "fte")
add(FTE_ROWS, "F2.IH", S, "Σ видов ВС", "Σ неявного косвенного найма по видам ВС против T4",
    sum(IH_SERV.values()), U, cmp_src("service", "Army/Navy/Air Force/Defense-Wide") + " минус 1001+2001 Приложения", T4c, U,
    op8_src("T", "T4", "c_fte"), "tot", "—",
    "По видам ВС: " + "; ".join(f"{n} — {IH_SERV[o]}" for o, n, _ in SERVICES) + " (оценка разбивки косвенного найма, требует "
    "проверки). " + BYCON, "fte", pct_base=T5c, pct_base_label="T5")

# --- 3. Категории ассигнований -------------------------------------------------------------------
S = "3. Категории ассигнований"
IH_CAT = {}
for key, cname, ovw in CATEGORIES:
    keys = (key, "DWCF_X") if key == "DWCF" else (key,)
    accs = [a for a in sorted(ACCOUNTS, key=lambda z: (ACCOUNTS[z][3], z)) if ACCOUNTS[a][2] in keys]
    for a in accs:
        lines = [l for l in ("1001", "2001", "3001") if l in EMP[YEAR].get(a, {})]
        if not lines:
            add(FTE_ROWS, f"F3.{key}.{ACCOUNTS[a][0]}", S, f"{cname}: {ACCOUNTS[a][1]}", ES,
                None, U, f"{DOC_APP}; {F_APP}: счёт {a} — раздела {ES} за 2025 фин. г. нет "
                f"(таблица Program and Financing: с. {PF_PAGE[a][0]} файла / {PF_PAGE[a][1]} печ.)",
                None, U, "—", "none", "", "Численность по счёту в Приложении не публикуется.", "fte", status="нет данных")
            continue
        for l in lines:
            add(FTE_ROWS, f"F3.{key}.{ACCOUNTS[a][0]}.{l}", S, f"{cname}: {ACCOUNTS[a][1]}", f"строка {l} ({a})",
                emp(a, l), U, app_src([a], f"строка {l}"), None, U,
                "в наборе обзорного тома нет разбивки категории по счетам и видам ВС", "none", "",
                "Значение счёта; сверка — на уровне категории (строка «итого») или по форме OP-8 статьи.", "fte",
                status="справочно")
    v1, v2, v3 = fsum(accs, ("1001",)), fsum(accs, ("2001",)), fsum(accs, ("3001",))
    b = CMP[("appropriation", ovw)]
    res = b - v1 - v2
    IH_CAT[key] = res
    if key == "OM_ACT":
        code, expl = "М", ("Категория обзорного тома включает косвенный найм (основная его часть — за рубежом). "
                           f"Неявный косвенный найм {res} чел. Отнесение счетов Генерального инспектора и Апелляционного суда ВС США "
                           "к этой категории — допущение.")
    elif key in ("OM_RES", "OM_NG"):
        code, expl = "—", ("Точное совпадение. Для резервов и Национальной гвардии (служащие в США, косвенного найма нет) — "
                           "единственное независимое подтверждение по категориям трактовки разницы итогов как косвенного найма.")
    elif key == "PROC":
        code, expl = "—", ("Совпадение (0 = 0): в 2025 фин. г. численности по «Закупкам ВВТ» нет ни в Приложении, ни в обзорном "
                           "томе (097-0390 — только оценка 2026 фин. г., A08).")
    elif key == "DAWDF":
        code, expl = "—", "Точное совпадение."

    elif key == "DHP":
        code, expl = "М", ("В 2025 фин. г. весь персонал «Программы здравоохранения МО» учтён по счёту 097-0130 (с 2027 фин. г. счёт "
                           "сохраняется как «Программа боевой и оперативной медицины» (Combat and Operational Medicine Program)); "
                           "счёт-преемник части расходов — 097-0146 «Программа медицинской помощи в частном секторе» (Private Sector "
                           f"Care Program), численности у него нет. Остаток {res} чел. — вероятно, косвенный найм зарубежных медицинских "
                           "учреждений (не проверено). При допуске 1 % — вне допуска.")
    elif key == "RDTE":
        code, expl = "—", f"В допуске; остаток {res} чел. не локализуется (косвенный найм или различие по счетам)."
    elif key in ("MILCON", "FH"):
        code = "П/М"
        expl = ("Формы OP-8 для статьи нет. " +
                ("«Сводка численности» есть только у «Строительства военных объектов» СВ (2001 = 437) и счёта BRAC (1001 = 58); "
                 "у счетов ВМС, ВВС и общеминистерских организаций раздела нет." if key == "MILCON" else
                 "У счёта 097-0765 и счетов строительства жилья раздела численности нет.") +
                f" Остаток {res} чел. — косвенный найм или численность счетов без «Сводки численности»; по данным не различается.")
    elif key == "DWCF":
        code, expl = "М", ("Приняты 9 фондов раздела «Оборотные и управленческие фонды» (097-4930.001–.005, 097-4932, 097-4950, 097-4931, "
                           f"097-4555). Остаток {res} чел. — вероятно, косвенный найм фондов (не проверено). При допуске 1 % — вне допуска. "
                           "Варианты состава — строки var5, var6.")
    add(FTE_ROWS, f"F3.{key}.1001", S, f"{cname}: итого", "строка 1001", v1, U, app_src(accs, "строка 1001"), None, U,
        "в обзорном томе прямое/возмездное по категориям не разделено", "none", "", "", "fte", status="справочно")
    add(FTE_ROWS, f"F3.{key}.2001", S, f"{cname}: итого", "строка 2001", v2, U, app_src(accs, "строка 2001"), None, U,
        "в обзорном томе прямое/возмездное по категориям не разделено", "none", "", "", "fte", status="справочно")
    if v3:
        add(FTE_ROWS, f"F3.{key}.3001", S, f"{cname}: итого", "строка 3001", v3, U, app_src(accs, "строка 3001"), 0, U,
            "в обзорный том не входит (F1.2–F1.3)", "none", "М", "Счёт-распределение, только 097-0100.", "fte", status="справочно")
    add(FTE_ROWS, f"F3.{key}.T", S, f"{cname}: итого", "1001+2001 против категории обзорного тома",
        v1 + v2, U, app_src(accs, "1001+2001"), b, U, cmp_src("appropriation", ovw), "cat", code, expl, "fte")
    if v3:
        add(FTE_ROWS, f"F3.{key}.T+3001", S, f"{cname}: итого", "1001+2001+3001 против категории обзорного тома",
            v1 + v2 + v3, U, app_src(accs, "1001+2001+3001"), b, U, cmp_src("appropriation", ovw), "cat", "М",
            "Вариант с 3001 (не рекомендуется: 3001 в обзорный том не входит).", "fte")
    if key == "DWCF":
        wcf5 = [a for a in accs if ACCOUNTS[a][2] == "DWCF"]
        add(FTE_ROWS, "F3.DWCF.var5", S, f"{cname}: вариант состава", "только 097-4930.001–.005 (2001)",
            fsum(wcf5, ("1001", "2001")), U, app_src(wcf5, "1001+2001"), b, U, cmp_src("appropriation", ovw), "cat", "М",
            "Без фонда Агентства контрразведки и безопасности МО и управленческих фондов — вне допуска; состав категории "
            "обзорного тома шире пяти субсчетов.", "fte")
        wcf6 = wcf5 + ["097-4932"]
        add(FTE_ROWS, "F3.DWCF.var6", S, f"{cname}: вариант состава", "097-4930.001–.005 + 097-4932 (2001)",
            fsum(wcf6, ("1001", "2001")), U, app_src(wcf6, "1001+2001"), b, U, cmp_src("appropriation", ovw), "cat", "М",
            "Промежуточный вариант состава.", "fte")
OTHER_ES = [a for a in ES_ACCS if a not in ACCOUNTS]
assert not OTHER_ES, OTHER_ES
add(FTE_ROWS, "F3.SUM", S, "Σ категорий", "Σ неявного косвенного найма по категориям против T4",
    sum(IH_CAT.values()), U, "T5 по категориям обзорного тома минус 1001+2001 Приложения", T4c, U, op8_src("T", "T4", "c_fte"),
    "tot", "—", "По категориям: " + "; ".join(f"{k} — {v}" for k, v in IH_CAT.items()) + ". Счетов с численностью вне "
    "категорий нет. " + BYCON, "fte", pct_base=T5c, pct_base_label="T5")

# --- 4. Виды найма ------------------------------------------------------------------------------
S = "4. Виды найма"
add(FTE_ROWS, "F4.1", S, "граждане США прямого найма (T1)", "Приложение не разделяет граждан США и иностранных граждан прямого найма",
    None, U, f"{F_APP}: строки 1001/2001 — без разбивки по гражданству", T1c, U, cmp_src("hire", "U.S. Direct Hire"),
    "none", "М", "Не сверяется по отдельности; сверка суммы T1 + T2 — F1.3.", "fte",
    status="не сверено (Приложение не разделяет по гражданству)")
add(FTE_ROWS, "F4.2", S, "иностранные граждане прямого найма (T2)", "то же",
    None, U, f"{F_APP}: без разбивки", T2c, U, cmp_src("hire", "Foreign National Direct Hire"), "none", "М",
    "Входят в 1001/2001 (F1.4).", "fte", status="не сверено (Приложение не разделяет по гражданству)")
add(FTE_ROWS, "F4.3", S, "косвенный найм (T4)", "Приложение: численность косвенного найма не показывается",
    0, U, f"{F_APP}: строк для косвенного найма нет", T4c, U, cmp_src("hire", "Foreign National Indirect Hire"), "none", "М",
    "Косвенный найм в Приложении отсутствует (F1.3–F1.5).", "fte", status="справочно")

# ============================================================================= 2. КЛАССЫ РАСХОДОВ
CIV = list(ACCOUNTS)                              # все гражданские (не «Содержание военнослужащих») счета
UM = "млн долл."


def cls(accs, block, classes=CLASSES, year=YEAR):
    return sum(ocv(a, block, c, year) for a in accs for c in classes)


DIR = {c: cls(CIV, "direct", (c,)) for c in CLASSES}
REI = {c: cls(CIV, "reimbursable", (c,)) for c in CLASSES}
MILP13 = cls(MILPERS, "direct", ("13.0",))
assert cls(MILPERS, "direct", ("11.1", "11.3", "11.5", "11.8", "12.1")) == 0
SRC_D = app_src([a for a in CIV if cls([a], "direct")], "блок direct (прямые обязательства)", "oc")
SRC_R = app_src([a for a in CIV if cls([a], "reimbursable")], "блок reimbursable (возмездные обязательства)", "oc")
kD, kR = op8("D", "T1", "k_comp_benefits"), op8("R", "T1", "k_comp_benefits")
COLS8 = ("d_basic", "h_variables", "i_comp_oc11", "j_benefits", "k_comp_benefits", "c_fte")
T3 = {c: op8("T", "T3", c) for c in COLS8}
T1 = {c: op8("T", "T1", c) for c in COLS8}
T2k, BFPk, T5k = op8("T", "T2", "k_comp_benefits"), op8("T", "BFP", "k_comp_benefits"), op8("T", "T5", "k_comp_benefits")
DeCA = "097-4930.004"
deca_d = cls([DeCA], "direct", CLS_OP8)
H118 = ("Допущение (методика, п. 3.4: класс 11.8 «в форме OP-8 отдельно не выделяется»): в расчёте принято, что 11.8 в форму "
        "не входит.")

S = "1. Прямые обязательства: итог против OP-8, прямое финансирование (Direct)"
add(OC_ROWS, "O1.1", S, "МО (без «Содержания военнослужащих»)", "11.1+11.3+11.5 (прямые) против i формы OP-8, Direct",
    sum(DIR[c] for c in ("11.1", "11.3", "11.5")), UM, SRC_D, None, UM,
    f"{F_OP8}: для funding=D столбец i не извлечён (есть только k по T1)", "none", "",
    "Страницы сводной формы по прямому финансированию (столбцы d, h, i, j по T1–T3) в набор не перенесены.", "mln", status=NOT_EXTRACTED)
add(OC_ROWS, "O1.2", S, "МО (без «Содержания военнослужащих»)", "11.8 (прямые) — в форме OP-8 отдельно не выделяется",
    DIR["11.8"], UM, SRC_D, None, UM, "методика, п. 3.4: класс 11.8 в форме OP-8 отдельно не выделяется", "none", "М",
    "11.8 — часть 11.9 (вознаграждение персонала) Приложения. " + H118 + " Доля 11.8 — "
    + r(DIR['11.8'] / sum(DIR.values()) * 100, 2) + " % прямых классов; данными сверки отнесение не различается (O1.6, O2.2). "
    "В A_СГС проекта 11.8 включается.", "mln", status="справочно")
add(OC_ROWS, "O1.3", S, "МО (без «Содержания военнослужащих»)", "12.1+13.0 (прямые) против j формы OP-8, Direct",
    DIR["12.1"] + DIR["13.0"], UM, SRC_D, None, UM, f"{F_OP8}: для funding=D столбец j не извлечён", "none", "",
    "См. O1.1.", "mln", status=NOT_EXTRACTED)
A_d = sum(DIR[c] for c in CLS_OP8)
H4 = "по допущению 4 (классы 11.1–12.1 включают оплату иностранных граждан прямого найма)"
add(OC_ROWS, "O1.4", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+12.1+13.0 (прямые, с Агентством продовольственных магазинов) против k граждан США, Direct (T1)",
    A_d, UM, SRC_D, kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "М/Ф",
    f"В допуске. Приложение шире формы: {H4} — иностранные граждане прямого найма, а также выплаты бывшим служащим (13.0) "
    f"с прямым финансированием (М); {deca_d} млн долл. Агентства продовольственных магазинов при численности в 2001 (Ф).", "mln")
add(OC_ROWS, "O1.5", S, "МО (без «Содержания военнослужащих»)",
    "то же без Агентства продовольственных магазинов против k граждан США, Direct (T1)",
    A_d - deca_d, UM, SRC_D + f"; минус {DeCA}", kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "М",
    f"В допуске; вариант, если в форме OP-8 служащие агентства учтены с возмездным финансированием. Остаток — {H4}.", "mln")
add(OC_ROWS, "O1.6", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+11.8+12.1+13.0 (прямые, A_СГС проекта) против k граждан США, Direct (T1)",
    sum(DIR.values()), UM, SRC_D, kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "М",
    "В допуске; включение 11.8 меняет отклонение на " + r(DIR['11.8'] / kD * 100, 2) + " п. п.", "mln")
kD_hi = kD + T2k + BFPk
SRC_HI = op8_src("D", "T1", "k_comp_benefits") + " + " + op8_src("T", "T2", "k_comp_benefits") + " + row=BFP"
add(OC_ROWS, "O1.7", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+12.1+13.0 (прямые, с Агентством продовольственных магазинов) против верхней границы OP-8 Direct: "
    "k(T1, D) + k(T2, всего) + выплаты бывшим служащим (BFP)",
    A_d, UM, SRC_D, kD_hi, UM, SRC_HI, "dirk", "—",
    "Верхняя граница при допущениях 4 и 2 (все иностранные граждане прямого найма и выплаты бывшим служащим финансируются "
    "прямо); истинное значение OP-8 Direct лежит между k(T1, D) и этой границей.", "mln")
add(OC_ROWS, "O1.7b", S, "МО (без «Содержания военнослужащих»)",
    "то же без Агентства продовольственных магазинов против верхней границы OP-8 Direct",
    A_d - deca_d, UM, SRC_D + f"; минус {DeCA}", kD_hi, UM, SRC_HI, "dirk", "—",
    "В допуске; парная к O1.7 оценка без агентства.", "mln")

S = "2. Структура выплат: Приложение против OP-8 (отношения)"
dbas = DIR["11.1"] + DIR["11.3"]
o_op8, p_op8 = T3["h_variables"] / T3["d_basic"] * 100, T3["j_benefits"] / T3["d_basic"] * 100
T3T = "строка T3, «всего» (Total), а не прямое финансирование: по Direct столбцы d, h, j не извлечены"
add(OC_ROWS, "O2.1", S, "прямые обязательства", "11.5 / (11.1+11.3), % — против o = h / d (T3, всего)",
    DIR["11.5"] / dbas * 100, "%", SRC_D, o_op8, "%", op8_src("T", "T3", "h_variables / d_basic"), "none", "М",
    f"Справочно; B — {T3T}. Переменные выплаты в Приложении ниже: часть счетов ВВС («НИОКР» ВВС и Космических сил, "
    "«Жилищное обеспечение» ВВС) не выделяет 11.5 (аномалия A10).", "pct", status="справочно")
add(OC_ROWS, "O2.2", S, "прямые обязательства", "(11.5+11.8) / (11.1+11.3), % — против o (T3, всего)",
    (DIR["11.5"] + DIR["11.8"]) / dbas * 100, "%", SRC_D, o_op8, "%", op8_src("T", "T3", "h_variables / d_basic"), "none", "М",
    f"Проверка гипотезы об отнесении 11.8 к прочим выплатам класса 11 (столбец g): сдвиг 0,3 п. п., не различимо. B — {T3T}.",
    "pct", status="справочно")
add(OC_ROWS, "O2.3", S, "прямые обязательства", "12.1 / (11.1+11.3), % — против p = j / d (T3, всего)",
    DIR["12.1"] / dbas * 100, "%", SRC_D, p_op8, "%", op8_src("T", "T3", "j_benefits / d_basic"), "none", "—",
    f"Структура социальных выплат совпадает с формой в пределах 0,1 п. п. B — {T3T}.", "pct", status="справочно")
add(OC_ROWS, "O2.4", S, "все счета, всего", "13.0 (прямые + возмездные) против строки «выплаты бывшим служащим» (Benefits for "
    "Former Personnel, BFP)", DIR["13.0"] + REI["13.0"], UM, SRC_D + " | " + SRC_R, BFPk, UM, op8_src("T", "BFP", "k_comp_benefits"),
    "none", "М",
    "Гипотеза (отступление от методики): класс 13.0 соответствует отдельной строке BFP формы, а столбец j строк T1–T3 — классу "
    "12.1. Методика (п. 3.4) и data/op8/README.md относят 13.0 к столбцу j (j = 12.1 + 13.0). Данные гипотезу не опровергают "
    "и не подтверждают: суммы малы (сравнение по варианту методики — O6.9b, O6.3b). Без счетов «Содержания военнослужащих» "
    f"(13.0 = {MILP13} млн долл. — выплаты бывшим военнослужащим, исключены).", "mln", status="справочно")

S = "3. Прямые обязательства по видам ВС и группам счетов"
for org, name, code in SERVICES:
    accs = [a for a in CIV if ACCOUNTS[a][3] == org]
    srcs = app_src([a for a in accs if cls([a], "direct")], "блок direct", "oc")
    add(OC_ROWS, f"O3.{org}", S, f"вид ВС (по организации): {name}", "11.1–13.0 с 11.8 (прямые)", cls(accs, "direct"), UM, srcs,
        None, UM, "формы OP-8 статей вида ВС в набор не извлечены", "none", "",
        f"Включает 11.8 ({cls(accs, 'direct', ('11.8',))} млн долл.).", "mln", status=NOT_EXTRACTED)
    add(OC_ROWS, f"O3.{org}.no118", S, f"вид ВС (по организации): {name}", "11.1+11.3+11.5+12.1+13.0 без 11.8 (прямые)",
        cls(accs, "direct", CLS_OP8), UM, srcs, None, UM, "формы OP-8 статей вида ВС в набор не извлечены", "none", "",
        "Вариант без 11.8 (сопоставимый с формой OP-8 при допущении 1).", "mln", status=NOT_EXTRACTED)
GROUPS = [("Operation and Maintenance", NOT_EXTRACTED, ""), ("Other", NOT_EXTRACTED, ""), ("RDT&E", "не сверено (форм OP-8 нет)", "П"),
          ("Military Construction", "не сверено (форм OP-8 нет)", "П"), ("Family Housing", "не сверено (форм OP-8 нет)", "П"),
          ("Procurement", "справочно", ""), ("Revolving and Management Funds", NOT_EXTRACTED, "")]
for g, st, code in GROUPS:
    accs = [a for a in CIV if GROUP[a] == g]
    add(OC_ROWS, f"O3.grp.{g}", S, f"группа счетов: {g}", "11.1–13.0 с 11.8 (прямые)", cls(accs, "direct"), UM,
        app_src([a for a in accs if cls([a], 'direct')], "блок direct", "oc"), None, UM, "—", "none", code,
        "Группа — по разделу главы Приложения (data/appendix/README.md)." +
        (" Сумма — класс 11.8 счёта 097-0360 без численности (A07)." if g == "Procurement" else ""), "mln", status=st)
add(OC_ROWS, "O3.grp.MilPers", S, "группа счетов: Military Personnel (исключается)", "13.0 (прямые)", MILP13, UM,
    app_src([a for a in MILPERS if cls([a], 'direct')], "блок direct, класс 13.0", "oc"), None, UM, "—", "none", "М",
    "Выплаты бывшим военнослужащим; в расчёт гражданского персонала не включаются.", "mln", status="справочно")
for a in sorted(CIV, key=lambda z: (ACCOUNTS[z][2], z)):
    f1, v = emp(a, "1001"), cls([a], "direct")
    if not f1 or not v:
        continue
    rate = v / f1 * 1000
    ok = 120 <= rate <= 185
    add(OC_ROWS, f"O3.rate.{ACCOUNTS[a][0]}", S, f"{ACCOUNTS[a][1]} ({a})",
        "классы 11.1–13.0 (прямые) / строка 1001, тыс. долл. на одного служащего", rate, "тыс. долл.",
        app_src([a], "11.1–13.0 direct / 1001", "oc"), None, "тыс. долл.", TOL["rate"][1], "rate",
        "—", "в диапазоне" if ok else "вне диапазона 120–185 тыс. долл.; причина не установлена — обосновать (состав "
        "персонала, неполные ставки, структура классов)", "rate", status="в допуске" if ok else "вне допуска")

S = "4. Возмездные обязательства оборотных фондов против OP-8, возмездное финансирование (Reimbursable)"
REV = [a for a in CIV if is_rev(a)]
for a in REV:
    v, f2, r99 = cls([a], "reimbursable"), emp(a, "2001"), ocv(a, "reimbursable", "99.0")
    add(OC_ROWS, f"O4.{ACCOUNTS[a][0]}", S, ACCOUNTS[a][1], "11.1–13.0 с 11.8 (возмездные); 2001; 99.0 (возмездные)",
        v, UM, app_src([a], "блок reimbursable, классы 11.1–13.0", "oc"), None, UM,
        "формы OP-8 / разделы «Персонал» фондов в набор не извлечены", "none", "",
        f"Строка 2001 = {r(f2, 0)} чел.; " + (f"на одного служащего — {r(v / f2 * 1000, 1)} тыс. долл.; " if f2 and v else
        "возмездных классов 11–13 нет; ") + f"строка 99.0 "
        f"(возмездные) = {r99} млн долл. (доля классов 11–13 — {r(v / r99 * 100, 1) if r99 else '—'} %)."
        + (f" Классы 11–13 агентства — в прямых обязательствах ({deca_d} млн долл.)." if a == DeCA else ""), "mln", status="справочно")
R_cls = sum(REI[c] for c in CLS_OP8)
N2001_APPR = fsum([a for a in ES_ACCS if not is_rev(a)], ("2001",))
add(OC_ROWS, "O4.1", S, "все оборотные и управленческие фонды",
    "11.1+11.3+11.5+12.1+13.0 (возмездные) против k граждан США, Reimbursable (T1)",
    R_cls, UM, SRC_R, kR, UM, op8_src("R", "T1", "k_comp_benefits"), "reik", "Ф/Ош?",
    "Вне допуска. Причины (раздел 6): (1) Ф — оплата служащих с возмездным финансированием счетов, финансируемых ассигнованиями "
    f"(среднегодовая численность {N2001_APPR} чел.), показана одной строкой 99.0 без классов; (2) Ош? — оборотный фонд ВМС, "
    "2025 фин. г.: все прямые обязательства (13 718 млн долл.) — строкой 25.4, классы 11–13, вероятно, занижены (A01); "
    "(3) классы Агентства продовольственных магазинов — в прямых обязательствах (A02).", "mln")
R99 = sum(ocv(a, "reimbursable", "99.0") for a in REV)
add(OC_ROWS, "O4.2", S, "все оборотные и управленческие фонды", "строка 99.0 (возмездные обязательства, все классы) против k граждан США, Reimbursable (T1)",
    R99, UM, app_src(REV, "блок reimbursable, строка 99.0", "oc"), kR, UM, op8_src("R", "T1", "k_comp_benefits"), "none", "М",
    "Несопоставимые показатели: 99.0 — все возмездные обязательства фондов (материалы, услуги, оборудование); доля классов "
    f"11–13 в 99.0 — {r(cls(REV, 'reimbursable', CLS_OP8) / R99 * 100, 1)} % ({r(cls(REV, 'reimbursable') / R99 * 100, 1)} % с классом 11.8).",
    "mln", status="справочно")
NONREV_R = [a for a in CIV if not is_rev(a) and emp(a, "2001")]
R99_nonrev = sum(ocv(a, "reimbursable", "99.0") for a in NONREV_R)
add(OC_ROWS, "O4.3", S, "счета, финансируемые ассигнованиями (строка 2001 > 0)", "строка 99.0 (возмездные) — верхняя граница оплаты служащих 2001",
    R99_nonrev, UM, app_src(NONREV_R, "блок reimbursable, строка 99.0", "oc"), None, UM, "—", "none", "Ф",
    f"Служащие с возмездным финансированием этих счетов (среднегодовая численность {fsum(NONREV_R, ('2001',))} чел.) оплачиваются "
    "из 99.0 без детализации классов.", "mln", status="справочно")

S = "5. Классы (прямые + возмездные) против OP-8 всего (T3), без оценок"
TOT = {c: DIR[c] + REI[c] for c in CLASSES}
SRC_DR = SRC_D + " | " + SRC_R
for rid, ind, a, b, col in [
    ("O5.1", "11.1+11.3 против d (оклады)", TOT["11.1"] + TOT["11.3"], T3["d_basic"], "d_basic"),
    ("O5.2", "11.5 против h (переменные выплаты)", TOT["11.5"], T3["h_variables"], "h_variables"),
    ("O5.3", "11.1+11.3+11.5 против i (вознаграждение, класс 11)", TOT["11.1"] + TOT["11.3"] + TOT["11.5"], T3["i_comp_oc11"], "i_comp_oc11"),
    ("O5.4", "12.1 против j (социальные выплаты)", TOT["12.1"], T3["j_benefits"], "j_benefits"),
]:
    add(OC_ROWS, rid, S, "МО (без «Содержания военнослужащих»)", ind, a, UM, SRC_DR, b, UM, op8_src("T", "T3", col), "totk", "Ф/Ош?",
        "Вне допуска из-за неполноты Приложения: возмездная оплата счетов, финансируемых ассигнованиями, не детализирована (Ф); "
        "вероятная ошибка оборотного фонда ВМС (Ош?, A01). Сравнение с оценками — раздел 6.", "mln")
A_tot = sum(TOT[c] for c in CLS_OP8)
B_T3BFP = T3["k_comp_benefits"] + BFPk
add(OC_ROWS, "O5.5", S, "МО (без «Содержания военнослужащих»)", "11.1+11.3+11.5+12.1+13.0 против k(T3) + выплаты бывшим служащим (BFP)",
    A_tot, UM, SRC_DR, B_T3BFP, UM, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "Ф/Ош?",
    f"Вне допуска; разложение — раздел 6. С классом 11.8 сумма — {r(sum(TOT.values()) / 1000, 1)} млрд долл. (O5.6).", "mln")
add(OC_ROWS, "O5.6", S, "МО (без «Содержания военнослужащих»)", "11.1–13.0 с 11.8 против итога формы T5 (с косвенным наймом)",
    sum(TOT.values()), UM, SRC_DR, T5k, UM, op8_src("T", "T5", "k_comp_benefits"), "totk", "Ф/Ош?/М",
    "Вне допуска; кроме причин O5.5, T5 включает косвенный найм (964,8 млн долл.), который в классах 11–13 Приложения, по "
    "допущению 3, не отражается (в форме OP-32 косвенный найм — строка 0901, вне группы оплаты труда).", "mln")
add(OC_ROWS, "O5.7", S, "МО (без «Содержания военнослужащих»)", "11.8 (прямые + возмездные)", TOT["11.8"], UM, SRC_DR, None, UM,
    "методика, п. 3.4: в форме OP-8 отдельно не выделяется", "none", "М",
    f"В том числе прямые {DIR['11.8']}, возмездные {REI['11.8']} млн долл. {H118}", "mln", status="справочно")

# ============================================================================= 6. РАЗЛОЖЕНИЕ (оценки)
S = "6. Разложение расхождения (оценка, с допущениями)"
n_T3 = T3["k_comp_benefits"] / T3["c_fte"] * 1000          # тыс. долл. на одного служащего
str_T3 = {"11.1": T3["d_basic"] / T3["k_comp_benefits"], "11.3": 0.0, "11.5": T3["h_variables"] / T3["k_comp_benefits"],
          "12.1": T3["j_benefits"] / T3["k_comp_benefits"], "13.0": 0.0}
E1 = defaultdict(float)
E1_by_acc = {}
for a in NONREV_R:
    f1, f2 = emp(a, "1001"), emp(a, "2001")
    if f1 and cls([a], "direct", CLS_OP8):
        part = {c: f2 * ocv(a, "direct", c) / f1 for c in CLS_OP8}
    else:  # нет прямых классов («Строительство военных объектов» СВ): ставка и структура T3 формы OP-8
        part = {c: f2 * n_T3 / 1000 * str_T3[c] for c in CLS_OP8}
    for c, v in part.items():
        E1[c] += v
    E1_by_acc[a] = sum(part.values())
    assert E1_by_acc[a] <= ocv(a, "reimbursable", "99.0"), (a, E1_by_acc[a])
E1_tot = sum(E1.values())
E1_uniform = fsum(NONREV_R, ("2001",)) * n_T3 / 1000
NW = "097-4930.002"
f25, f26, f27 = emp(NW, "2001", "2025"), emp(NW, "2001", "2026"), emp(NW, "2001", "2027")
E2 = {c: f25 * ocv(NW, "reimbursable", c, "2026") / f26 / (1 + G_FY2026) - ocv(NW, "reimbursable", c, "2025") for c in CLS_OP8}
E2_tot = sum(E2.values())
nw25 = cls([NW], "reimbursable", CLS_OP8, "2025")
E2_low = f25 * n_T3 / 1000 - nw25
E2_high = f25 * cls([NW], "reimbursable", CLS_OP8, "2027") / f27 / (1 + G_FY2026) / (1 + G_FY2027) - nw25
rate_nw = {y: cls([NW], "reimbursable", CLS_OP8, y) / emp(NW, "2001", y) * 1000 for y in ("2025", "2026", "2027")}
rate_nw118 = {y: cls([NW], "reimbursable", CLASSES, y) / emp(NW, "2001", y) * 1000 for y in ("2025", "2026", "2027")}
E2COND = "Условно: только при трактовке A01 как ошибки (код Ош?)."

add(OC_ROWS, "O6.1", S, "оценка E1", "оплата служащих 2001 счетов, финансируемых ассигнованиями (по ставке прямых классов счёта)",
    E1_tot, UM, app_src(NONREV_R, "2001 × (классы direct / 1001) по счёту; для 021-2050 — ставка и структура T3 формы OP-8"), None, UM,
    "—", "none", "Ф", "Допущение 5: стоимость содержания одного служащего с возмездным финансированием равна стоимости при прямом "
    "финансировании в том же счёте. По счетам: " + "; ".join(f"{ACCOUNTS[a][0]} {r(v, 0)}" for a, v in sorted(E1_by_acc.items(), key=lambda z: -z[1])) +
    f". При единой ставке T3 ({r(n_T3, 1)} тыс. долл.) — {r(E1_uniform, 0)} млн долл. Каждая оценка не превышает строки 99.0 (возмездные) счёта.",
    "mln", status="оценка")
add(OC_ROWS, "O6.2", S, "оценка E2", "возможное занижение классов 11–13 оборотного фонда ВМС в 2025 фин. г.",
    E2_tot, UM, app_src([NW], "классы reimbursable и строка 2001: 2025 фин. г. (факт), 2026 фин. г. (оценка), 2027 фин. г. (запрос)", "oc"),
    None, UM, "—", "none", "Ош?",
    f"{E2COND} Допущение 6: стоимость содержания одного служащего в 2025 фин. г. равна уровню оценки 2026 фин. г. "
    f"({r(rate_nw['2026'], 1)} тыс. долл. без 11.8; {r(rate_nw118['2026'], 1)} с 11.8), делённому на 1 + {r(G_FY2026 * 100, 2)} % "
    f"(повышение окладов в 2026 фин. г.). Факт 2025 фин. г. — {r(rate_nw['2025'], 1)} без 11.8 ({r(rate_nw118['2025'], 1)} с 11.8). "
    f"Диапазон: {r(E2_low, 0)} (средняя ставка T3 формы) — {r(E2_high, 0)} млн долл. (запрос 2027 фин. г., приведённый повышениями "
    f"2026 и 2027 фин. гг.: {r(G_FY2026 * 100, 2)} % и {r(G_FY2027 * 100, 2)} %).", "mln", status="оценка")
for rid, cut, ind, a, src, b, bsrc, tol, code, expl in [
    ("O6.3", "МО: всего", "классы 11.1+11.3+11.5+12.1+13.0 + E1 + E2 против k(T3) + BFP", A_tot + E1_tot + E2_tot,
     "O5.5 + O6.1 + O6.2", B_T3BFP, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—",
     "Остаток включает разницу учёта (Приложение — обязательства по счетам, OP-8 — данные кадрового учёта) и неточность оценок. " + E2COND),
    ("O6.3b", "МО: всего (вариант методики)", "то же против k(T3) без BFP (методика: j = 12.1 + 13.0)", A_tot + E1_tot + E2_tot,
     "O5.5 + O6.1 + O6.2", T3["k_comp_benefits"], op8_src("T", "T3", "k_comp_benefits"), "totk", "—",
     "Вариант, если класс 13.0 уже входит в столбец j (методика, п. 3.4): отклонение меняется на 0,05 п. п."),
    ("O6.3c", "МО: всего (без E2)", "классы 11.1+11.3+11.5+12.1+13.0 + E1 (без E2) против k(T3) + BFP", A_tot + E1_tot,
     "O5.5 + O6.1", B_T3BFP, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—",
     "Трактовка (б) аномалии A01 (классы оборотного фонда ВМС 2025 фин. г. верны, поправка E2 не нужна): в допуске ±5 %; "
     "остаток — разница учёта и неточность оценки E1."),
    ("O6.4", "МО: всего (чувствительность)", "то же при E1 по единой ставке T3 и E2 по нижней границе", A_tot + E1_uniform + E2_low,
     "O5.5 + E1(ставка T3) + E2(нижняя граница)", B_T3BFP, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—", "Нижняя оценка."),
    ("O6.5", "МО: всего (чувствительность)", "то же при E2 по верхней границе", A_tot + E1_tot + E2_high,
     "O5.5 + E1 + E2(верхняя граница)", B_T3BFP, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—", "Верхняя оценка."),
]:
    add(OC_ROWS, rid, S, cut, ind, a, UM, src, b, UM, bsrc, tol, code, expl, "mln")
adj = {c: TOT[c] + E1[c] + E2[c] for c in CLS_OP8}
for rid, ind, a, b, col, expl in [
    ("O6.6", "11.1+11.3 (+E1+E2) против d", adj["11.1"] + adj["11.3"], T3["d_basic"], "d_basic", ""),
    ("O6.7", "11.5 (+E1+E2) против h", adj["11.5"], T3["h_variables"], "h_variables",
     "Без оценок 11.5 Приложения на 9 % ниже h (O5.2); после E1, E2 — близко к h. Структурные отклонения взаимно погашаются: "
     "часть счетов ВВС не выделяет 11.5 (A10), у оборотного фонда ВВС доля 11.5 высокая (A09)."),
    ("O6.8", "11.1+11.3+11.5 (+E1+E2) против i", adj["11.1"] + adj["11.3"] + adj["11.5"], T3["i_comp_oc11"], "i_comp_oc11", ""),
    ("O6.9", "12.1 (+E1+E2) против j (гипотеза: j = 12.1)", adj["12.1"], T3["j_benefits"], "j_benefits", ""),
    ("O6.9b", "12.1+13.0 (+E1+E2) против j (методика: j = 12.1 + 13.0)", adj["12.1"] + adj["13.0"], T3["j_benefits"], "j_benefits",
     "Вариант методики; данные не различают варианты O6.9 и O6.9b (разница — 13.0, около 0,06 млрд долл.)."),
]:
    add(OC_ROWS, rid, S, "МО: всего, по столбцам", ind, a, UM, "O5.x + E1 + E2 по классам", b, UM, op8_src("T", "T3", col), "totk",
        "—", (expl + " " if expl else "") + E2COND, "mln")
for rid, cut, ind, a, src, code, expl in [
    ("O6.10", "возмездное направление", "классы фондов (возмездные) + Агентство продовольственных магазинов + E1 + E2 против k граждан США, Reimbursable (T1)",
     R_cls + deca_d + E1_tot + E2_tot, "O4.1 + классы 097-4930.004 (direct) + O6.1 + O6.2", "—",
     "В допуске; близость к B отчасти случайна (O6.10a, O6.10b). По допущению 4 Приложение включает и иностранных граждан прямого "
     "найма с возмездным финансированием (в k(T1, R) их нет). " + E2COND),
    ("O6.10a", "возмездное направление (чувствительность)", "то же при E1 по единой ставке T3 и E2 по нижней границе",
     R_cls + deca_d + E1_uniform + E2_low, "O4.1 + 097-4930.004 + E1(ставка T3) + E2(нижняя граница)", "—",
     "Нижняя оценка; выход за допуск — следствие неопределённости оценок E1 и E2 (причины расхождения — те же, что в O6.10)."),
    ("O6.10b", "возмездное направление (чувствительность)", "то же при E2 по верхней границе",
     R_cls + deca_d + E1_tot + E2_high, "O4.1 + 097-4930.004 + E1 + E2(верхняя граница)", "—", "Верхняя оценка."),
    ("O6.10c", "возмездное направление (без E2)", "классы фондов + Агентство продовольственных магазинов + E1 (без E2)",
     R_cls + deca_d + E1_tot, "O4.1 + 097-4930.004 + O6.1", "—",
     "Трактовка (б) аномалии A01 (классы оборотного фонда ВМС 2025 фин. г. верны): вне допуска; причина остатка данными не "
     "установлена (неточность оценки E1 либо иное). При трактовке (а) остаток объясняется поправкой E2 (O6.10)."),
]:
    add(OC_ROWS, rid, S, cut, ind, a, UM, src, kR, UM, op8_src("R", "T1", "k_comp_benefits"), "reik", code, expl, "mln")
add(OC_ROWS, "O6.11", S, "прямое направление", "прямые классы без Агентства продовольственных магазинов против k граждан США, Direct (T1)",
    A_d - deca_d, UM, "O1.5", kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "М",
    "Парная к O6.10 проверка (= O1.5): при отнесении агентства к возмездному финансированию обе стороны в допуске.", "mln")

# ============================================================================= 7. ПРОВЕРКА ЗНАЧЕНИЙ БАЗЫ ЗНАНИЙ
S = "7. Проверка значений docs/knowledge_base.md (примечание к табл. 6.3)"
OM6 = ["021-2020", "017-1804", "017-1106", "057-3400", "057-3410", "097-0100"]
num6, num6_no118 = cls(OM6, "direct"), cls(OM6, "direct", CLS_OP8)
den6, den6_3001 = fsum(OM6, ("1001",)), fsum(OM6, ("1001", "3001"))
KBSRC = f"{F_KB}, примечание к табл. 6.3 («прямые расходы на 1 служащего прямого финансирования в 2025 фин. г.»)"
SRC6 = app_src(OM6, "классы 11.1–13.0 direct и строка 1001 (3001)", "oc")
add(OC_ROWS, "K1", S, "«БП и МТО» регулярных сил (6 счетов: 021-2020, 017-1804, 017-1106, 057-3400, 057-3410, 097-0100)",
    f"классы 11.1–13.0 с 11.8 ({num6}) / 1001 ({den6}), тыс. долл.", num6 / den6 * 1000, "тыс. долл.", SRC6, 155.0, "тыс. долл.",
    KBSRC + ": 155,0", "none", "М",
    "Значение базы знаний не подтверждается: при знаменателе «строка 1001» верно 156,6 тыс. долл. (числитель — прямые классы "
    "11.1–13.0 шести счетов, 60 040 млн долл.).", "rate", status="расхождение")
add(OC_ROWS, "K2", S, "то же", f"классы 11.1–13.0 с 11.8 ({num6}) / (1001 + 3001) ({den6_3001}), тыс. долл.", num6 / den6_3001 * 1000,
    "тыс. долл.", SRC6, 155.0, "тыс. долл.", KBSRC + ": 155,0", "none", "О",
    "Значение базы знаний воспроизводится (разница — округление) только с 3001 в знаменателе; для 3001 классов в Приложении нет, поэтому такой "
    "знаменатель занижает стоимость содержания.", "rate", status="воспроизводится")
add(OC_ROWS, "K3", S, "то же", f"классы без 11.8 ({num6_no118}) / 1001 ({den6}), тыс. долл.", num6_no118 / den6 * 1000, "тыс. долл.",
    SRC6, None, "тыс. долл.", "—", "none", "", "Вариант без 11.8 (сопоставимый с формой OP-8 при допущении 1).", "rate", status="справочно")
OM8 = OM6 + ["097-0107", "097-0104"]
add(OC_ROWS, "K4", S, "то же + 097-0107, 097-0104", f"классы 11.1–13.0 с 11.8 / 1001 (8 счетов категории обзорного тома)",
    cls(OM8, "direct") / fsum(OM8, ("1001",)) * 1000, "тыс. долл.", app_src(OM8, "классы direct / 1001", "oc"), None, "тыс. долл.", "—",
    "none", "", "Вариант с Генеральным инспектором и Апелляционным судом ВС США.", "rate", status="справочно")
for rid, cut, accs, kb in [
    ("K5", "«НИОКР» (все счета группы RDT&E)", [a for a in CIV if GROUP[a] == "RDT&E"], 178.3),
    ("K6", "«Программа здравоохранения МО» (097-0130)", ["097-0130"], 140.8),
    ("K7", "резервные компоненты и Национальная гвардия (6 счетов «БП и МТО»)", [a for a in CIV if ACCOUNTS[a][2] in ("OM_RES", "OM_NG")], 125.6),
]:
    v = cls(accs, "direct") / fsum(accs, ("1001",)) * 1000
    add(OC_ROWS, rid, S, cut, "классы 11.1–13.0 с 11.8 / 1001, тыс. долл.", v, "тыс. долл.", app_src(accs, "классы direct / 1001", "oc"),
        kb, "тыс. долл.", KBSRC + f": {r(kb, 1)}", "none", "О" if r(v, 1) == r(kb, 1) else "М",
        "Подтверждается (совпадает после округления)." if r(v, 1) == r(kb, 1) else "Не подтверждается.", "rate",
        status="подтверждено" if r(v, 1) == r(kb, 1) else "расхождение")

# ============================================================================= АНОМАЛИИ
AN = []


EXTRA_RU = {
    "021-2010": "«Содержание военнослужащих» СВ", "017-1453": "«Содержание военнослужащих» ВМС",
    "017-1105": "«Содержание военнослужащих» морской пехоты", "057-3500": "«Содержание военнослужащих» ВВС",
    "057-3510": "«Содержание военнослужащих» Космических сил", "017-1205": "«Строительство военных объектов» ВМС и морской пехоты",
    "057-3300": "«Строительство военных объектов» ВВС", "097-0500": "«Строительство военных объектов» общеминистерских организаций",
    "097-0765": "«Жилищное обеспечение» общеминистерских организаций (эксплуатация)",
}


def name_ru(a):
    ru = ACCOUNTS[a][1] if a in ACCOUNTS else EXTRA_RU[a]
    en = " ".join(TITLE[a].split())
    return ru if any("a" <= ch.lower() <= "z" for ch in ru) else f"{ru} ({en})"


def anomaly(aid, typ, accs, years, line, block, values, desc, evidence, effect, code, action, pages=None):
    """Страницы — по каждому счёту в порядке перечня счетов (через «; »), внутри счёта — диапазон или перечень."""
    if pages is None:
        pages = [pages_of(a, "all", ("2025", "2026", "2027")) for a in accs]
    AN.append({
        "id": aid, "тип": typ, "счёт": "; ".join(accs), "наименование_счёта": "; ".join(name_ru(a) for a in accs),
        "годы": years, "строка_или_класс": line, "блок": block, "значения": values,
        "стр_файла": "; ".join(fmt_pages(p, 0) for p in pages), "печ_стр": "; ".join(fmt_pages(p, 1) for p in pages),
        "описание": desc, "проверка_по_данным": evidence, "влияние_на_сверку": effect, "код": code, "рекомендация": action,
    })


nw = {y: (cls([NW], "reimbursable", CLASSES, y), emp(NW, "2001", y)) for y in ("2025", "2026", "2027")}
aw = {y: (cls(["097-4930.001"], "reimbursable", CLASSES, y), emp("097-4930.001", "2001", y)) for y in ("2025", "2026")}
afw = {y: (cls(["097-4930.003"], "reimbursable", CLASSES, y), emp("097-4930.003", "2001", y)) for y in ("2025", "2026")}
rt = lambda t: t[0] / t[1] * 1000
# печатные строки таблицы оборотного фонда ВМС (полный набор строк; повторяющиеся коды 25.3 различаются seq_in_schedule)
NWP = defaultdict(dict)          # NWP[(block, line, seq)][year] = value
NWL = defaultdict(float)         # NWL[(year, block, line)] = value
for x in ALL_ROWS:
    if x["account_code"] == NW and x["schedule"] == "Object Classification" and x["id_code"].split("-")[2] == "0":
        NWP[(x["block"], x["line"], x["seq_in_schedule"])][x["year"]] = int(x["value"])
        NWL[(x["year"], x["block"], x["line"])] += int(x["value"])
other_p = [k for k in NWP if k[0] == "reimbursable" and k[1] not in CLASSES + ("11.9", "99.0")]
lower_p = sum(1 for k in other_p if NWP[k]["2025"] < NWP[k]["2026"])
codes_p = sorted({k[1] for k in other_p})
lower_c = sum(1 for c in codes_p if sum(NWP[k]["2025"] for k in other_p if k[1] == c) < sum(NWP[k]["2026"] for k in other_p if k[1] == c))
other_r = {y: sum(NWP[k][y] for k in other_p) for y in ("2025", "2026")}
anomaly("A01", "вероятная ошибка классификации (прямые/возмездные; класс)", [NW], "2025 фин. г.", "25.4; 99.0; 11.1–13.0", "direct; reimbursable",
        f"25.4 direct = 99.0 direct = {int(NWL[('2025', 'direct', '25.4')])} / {int(NWL[('2026', 'direct', '25.4')])} / {int(NWL[('2027', 'direct', '25.4')])} млн долл. "
        f"(2025 / 2026 / 2027 фин. гг.); классы 11–13 reimbursable = {nw['2025'][0]} / {nw['2026'][0]} / {nw['2027'][0]} млн долл.; "
        f"2001 = {nw['2025'][1]} / {nw['2026'][1]} / {nw['2027'][1]} чел.; 99.9 = {int(NWL[('2025', 'total', '99.9')])} / "
        f"{int(NWL[('2026', 'total', '99.9')])} / {int(NWL[('2027', 'total', '99.9')])} млн долл.",
        "Бесспорно установлено только одно: все прямые обязательства фонда за 2025 фин. г. (13 718 млн долл.) показаны одной строкой "
        "«Direct obligations: Operation and maintenance of facilities» (25.4), которая в 2026–2027 фин. гг. составляет сотни млн долл. "
        "Занижены ли классы 11–13, данными не доказано: возможны две трактовки (см. проверку).",
        f"(а) Классы 11–13 2025 фин. г. занижены: стоимость содержания одного служащего (классы с 11.8) — {r(rt(nw['2025']), 1)} тыс. долл. "
        f"(2025 фин. г., факт) против {r(rt(nw['2026']), 1)} (2026 фин. г., оценка) и {r(rt(nw['2027']), 1)} (2027 фин. г., запрос), "
        f"+{r((rt(nw['2026']) / rt(nw['2025']) - 1) * 100, 1)} % за год, у оборотных фондов СВ и ВВС "
        f"{r((rt(aw['2026']) / rt(aw['2025']) - 1) * 100, 1)} % и {r((rt(afw['2026']) / rt(afw['2025']) - 1) * 100, 1)} %; прочие "
        f"возмездные классы 2025 фин. г. ({other_r['2025']} против {other_r['2026']}) ниже по {lower_c} из {len(codes_p)} кодов "
        f"(в {lower_p} из {len(other_p)} печатных строк), хотя итог 99.9 больше на {int(NWL[('2025', 'total', '99.9')] - NWL[('2026', 'total', '99.9')])} — "
        f"13 718 содержат расходы разных классов. (б) Классы 2025 фин. г. верны: {r(rt(nw['2025']), 1)} тыс. долл. лежит в диапазоне "
        f"методики 120–185 и близко к фонду СВ ({r(rt(aw['2025']), 1)}); выбивается скорее оценка 2026 фин. г. ({r(rt(nw['2026']), 1)}).",
        f"При трактовке (а) классы занижены на ≈ {r(E2_tot, 0)} млн долл. (диапазон {r(E2_low, 0)}–{r(E2_high, 0)}; O6.2); при трактовке (б) "
        "поправки нет, сумма классов — −4,1 % к форме (O6.3c), возмездное направление — −10,4 % (O6.10c).", "Ош?",
        "Подтвердить по бюджетным обоснованиям оборотного фонда ВМС (раздел «Персонал», Fund-14, OP-8) или по USAspending.gov (File B).")
anomaly("A02", "перестановка прямой/возмездной численности", [DeCA], "2025–2027 фин. гг.", "1001; 2001; 11.1–13.0", "direct; reimbursable",
        f"2001 = {emp(DeCA, '2001')} / {emp(DeCA, '2001', '2026')} / {emp(DeCA, '2001', '2027')}; 1001 = {emp(DeCA, '1001')} / "
        f"{emp(DeCA, '1001', '2026')} / {emp(DeCA, '1001', '2027')} чел.; классы 11–13 direct = {cls([DeCA], 'direct')} / "
        f"{cls([DeCA], 'direct', CLASSES, '2026')} / {cls([DeCA], 'direct', CLASSES, '2027')} млн долл. (2025 / 2026 / 2027 фин. гг.)",
        "Численность 2025–2026 фин. гг. показана как возмездная (2001), 2027 фин. г. — как прямая (1001), а оплата труда во все годы — "
        "в прямых обязательствах; возмездных классов 11–13 нет.",
        f"Классы 11–13 на одного служащего — {r(cls([DeCA], 'direct') / emp(DeCA, '2001') * 1000, 1)} тыс. долл. (2025 фин. г.), что "
        "согласуется с долей неполных ставок агентства (11.3/11.1 = " + r(ocv(DeCA, 'direct', '11.3') / ocv(DeCA, 'direct', '11.1') * 100, 1) +
        " %): классы и численность относятся к одним служащим, но к разным направлениям финансирования.",
        f"Смещает сравнение прямого и возмездного направлений на {deca_d} млн долл. и {emp(DeCA, '2001')} чел. (O1.4–O1.5, O6.10–O6.11).",
        "Ф/Ош", "Сравнивать с формой OP-8 агентства (бюджетные обоснования оборотного фонда общеминистерских организаций); показывать оба варианта.")
anomaly("A03", "постоянное значение (факт = оценка = запрос)", ["097-0100"], "2025–2027 фин. гг.", "3001", "allocation",
        f"3001 = {emp('097-0100', '3001')} / {emp('097-0100', '3001', '2026')} / {emp('097-0100', '3001', '2027')} чел.",
        "Численность счёта-распределения одинакова в факте 2025 фин. г., оценке 2026 фин. г. и запросе 2027 фин. г.; блока "
        "«Счёт-распределение» (Allocation Account) в «Классификации по предметным статьям» нет ни у одного счёта главы — оплата этих "
        "служащих по классам не показана.",
        f"1001+2001 = T3 − {RES37}: без 3001 Приложение совпадает с прямым наймом формы OP-8, с 3001 — превышает на {F3001 - RES37} "
        "(F1.2–F1.3); значит, 3001 в форму OP-8 не входит.", "+3868 чел. к итогу Приложения (+0,5 % к T3).", "М",
        "Исключать 3001 при сверке с формой OP-8 и при расчёте стоимости содержания одного служащего (классов для 3001 нет); выяснить "
        "получателя распределения по обоснованиям «БП и МТО» общеминистерских организаций.")
consts = [(a, l) for a in ES_ACCS for l in ("1001", "2001") if emp(a, l) and emp(a, l) == emp(a, l, "2026") and a != "097-0100"]
anomaly("A04", "постоянное значение (факт 2025 фин. г. = оценка 2026 фин. г.)", [a for a, _ in consts], "2025–2026 фин. гг.",
        "; ".join(f"{a}: {l}" for a, l in consts), "—",
        "; ".join(f"{a} {l} = {emp(a, l)} / {emp(a, l, '2026')} / {emp(a, l, '2027')}" for a, l in consts) + " (2025 / 2026 / 2027 фин. гг.)",
        "Фактическая численность 2025 фин. г. совпадает с оценкой 2026 фин. г. до человека — признак переноса оценки в факт (или факта в оценку).",
        "Для крупных фондов (097-4932 — 4315, 097-4950 — 1634) совпадение маловероятно; у «Жилищного обеспечения» ВВС совпадает и "
        "класс 12.1 (18 млн долл.).", f"Итого {sum(emp(a, l) for a, l in consts)} чел. с сомнительным статусом «факт».", "Ош?",
        "Проверить по формам OP-8 / разделам «Персонал» фондов и по таблице численности вида ВС обзорного тома. Код В не "
        "присвоен: он относится к расхождению из-за сравнения разных выпусков или статусов, а здесь A и B — один выпуск и один "
        "статус; вероятный перенос оценки в факт внутри Приложения — ошибка источника.")
ra = "021-2040"
ra25 = emp(ra, "1001") + emp(ra, "2001")
ra26 = emp(ra, "1001", "2026") + emp(ra, "2001", "2026")
anomaly("A05", "перераспределение прямой/возмездной численности", [ra], "2025–2026 фин. гг.", "1001; 2001", "—",
        f"1001 = {emp(ra, '1001')} / {emp(ra, '1001', '2026')} / {emp(ra, '1001', '2027')}; 2001 = {emp(ra, '2001')} / "
        f"{emp(ra, '2001', '2026')} / {emp(ra, '2001', '2027')} чел. (2025 / 2026 / 2027 фин. гг.)",
        "Возмездная численность «НИОКР» СВ сокращается за год на " + r((1 - emp(ra, '2001', '2026') / emp(ra, '2001')) * 100, 1) +
        " %, прямая растёт на " + r((emp(ra, '1001', '2026') / emp(ra, '1001') - 1) * 100, 1) + " %; итог 1001+2001 сокращается на "
        + r((1 - ra26 / ra25) * 100, 1) + " %.",
        f"Прямые классы на одного служащего с прямым финансированием: {r(cls([ra], 'direct') / emp(ra, '1001') * 1000, 1)} (2025 фин. г.) и "
        f"{r(cls([ra], 'direct', CLASSES, '2026') / emp(ra, '1001', '2026') * 1000, 1)} тыс. долл. (2026 фин. г.) — классы следуют за 1001, "
        "т. е. это не простая перестановка строк, а изменение отнесения финансирования (или численность 2025 фин. г. классифицирована неверно).",
        "Не влияет на итог 1001+2001; влияет на структуру прямого/возмездного финансирования «НИОКР».", "Ф",
        "Проверить по таблице численности СВ обзорного тома; для «НИОКР» форм OP-8 нет.")
mp = [a for a in MILPERS if ocv(a, "direct", "13.0")]
anomaly("A06", "классы на счетах военнослужащих", mp, "2025–2027 фин. гг.", "13.0", "direct",
        "; ".join(f"{a} = {ocv(a, 'direct', '13.0')} / {ocv(a, 'direct', '13.0', '2026')} / {ocv(a, 'direct', '13.0', '2027')}" for a in mp)
        + " млн долл. (2025 / 2026 / 2027 фин. гг.)",
        "Класс 13.0 «Выплаты бывшим служащим» есть в счетах «Содержания военнослужащих» ВМС, морской пехоты, ВВС и Космических сил "
        f"(раздела {ES} нет); у СВ (021-2010) класса 13.0 нет — классификация между видами ВС несопоставима.",
        "Классов 11.1–11.5, 11.8, 12.1 в счетах «Содержания военнослужащих» нет (проверено расчётом); с учётом арифметической проверки "
        "набора (data/appendix/README.md, проверка 1) 11.9 этих счетов = 11.6 + 11.7 (военнослужащие).",
        f"{MILP13} млн долл. (2025 фин. г.) — исключаются из гражданского персонала.", "М",
        "Исключать статью «Содержание военнослужащих» целиком (как при работе с USAspending.gov).")
anomaly("A07", "классы без численности", ["097-0360"], "2025 фин. г.", "11.8", "direct",
        f"11.8 = {ocv('097-0360', 'direct', '11.8')} млн долл. (2025 фин. г.); 0 (2026–2027 фин. гг.)",
        f"Класс 11.8 у счёта «Закупки по закону об оборонном производстве» (Defense Production Act Purchases), статья «Закупки ВВТ», "
        f"без раздела {ES}.", "Единственный счёт с классами 11–13 без численности (кроме «Содержания военнослужащих»).",
        "22 млн долл. в A_СГС; на сверку с OP-8 не влияет, поскольку 11.8 в форме отдельно не выделяется и по допущению 1 в неё не входит.",
        "М", "Показывать в A_СГС отдельной строкой (группа «Закупки ВВТ»).")
anomaly("A08", "разрыв ряда (только оценка)", ["097-0390"], "2025–2027 фин. гг.", "1001; 11.1; 12.1", "direct",
        f"1001 = {emp('097-0390', '1001')} / {emp('097-0390', '1001', '2026')} / {emp('097-0390', '1001', '2027')} чел.; классы = "
        f"{cls(['097-0390'], 'direct')} / {cls(['097-0390'], 'direct', CLASSES, '2026')} / {cls(['097-0390'], 'direct', CLASSES, '2027')} млн долл.",
        "Численность и классы только в оценке 2026 фин. г.; в факте 2025 фин. г. и запросе 2027 фин. г. — прочерки.",
        "Согласуется с категорией «Закупки ВВТ» обзорного тома (0 в 2025 фин. г.).", "На 2025 фин. г. не влияет.", "—",
        "Учитывать при сверке 2026 фин. г.")
afwc = "097-4930.003"
anomaly("A09", "нетипичная структура классов", [afwc], "2025–2027 фин. гг.", "11.1; 11.3; 11.5; 12.1", "reimbursable",
        "11.5/11.1 = " + " / ".join(r(ocv(afwc, 'reimbursable', '11.5', y) / ocv(afwc, 'reimbursable', '11.1', y) * 100, 1) + " %" for y in ("2025", "2026", "2027")) +
        "; 12.1/11.1 = " + " / ".join(r(ocv(afwc, 'reimbursable', '12.1', y) / ocv(afwc, 'reimbursable', '11.1', y) * 100, 1) + " %" for y in ("2025", "2026", "2027"))
        + " (2025 / 2026 / 2027 фин. гг.)",
        "У оборотного фонда ВВС нет класса 11.3, переменные выплаты — 24,2 % и социальные — 62,9 % от 11.1 (по форме OP-8 МО, строка "
        f"T3 «всего»: o = {r(o_op8, 1)} %, p = {r(p_op8, 1)} %); 11.1 на одного служащего — "
        f"{r(ocv(afwc, 'reimbursable', '11.1') / emp(afwc, '2001') * 1000, 1)} тыс. долл. при среднем окладе по форме OP-8 "
        f"{r(T1['d_basic'] / T1['c_fte'] * 1000, 1)} тыс. долл.",
        f"Итог классов на одного служащего правдоподобен ({r(cls([afwc], 'reimbursable') / emp(afwc, '2001') * 1000, 1)} тыс. долл.), "
        "искажена структура: часть окладов, вероятно, отнесена к 11.5 и 12.1.", "На итог k не влияет; искажает сравнение по столбцам d, h, j.",
        "Ош?", "Проверить по форме OP-8 / Fund-14 оборотного фонда ВВС (бюджетные обоснования фонда).")
no115 = [a for a in CIV if emp(a, "1001") > 500 and ocv(a, "direct", "11.1") and not ocv(a, "direct", "11.5")]
no115_all = all(not ocv(a, "direct", c, y) for a in no115 for c in ("11.3", "11.5") for y in ("2025", "2026", "2027"))
anomaly("A10", "нет переменных выплат (11.5) при значительной численности", no115, "2025–2027 фин. гг.", "11.3; 11.5", "direct",
        "; ".join(f"{a}: 1001 = {emp(a, '1001')} чел., 11.1 = {ocv(a, 'direct', '11.1')} млн долл., 11.5 — нет, 12.1/11.1 = "
                  f"{r(ocv(a, 'direct', '12.1') / ocv(a, 'direct', '11.1') * 100, 1)} %" for a in no115) + " (2025 фин. г.)",
        "У счетов ВВС («НИОКР» ВВС и Космических сил, «Жилищное обеспечение» ВВС) вся оплата отнесена к 11.1 (нет 11.3 и 11.5), "
        "социальные выплаты 28–37 % от 11.1.", ("Классов 11.3 и 11.5 нет во все три года (2025–2027 фин. гг.) — систематическая практика "
        "классификации, а не опечатка." if no115_all else "В 2026–2027 фин. гг. классы 11.3/11.5 у части счетов появляются — проверить."),
        "Занижает 11.5 и завышает 11.1 в сравнении со столбцами d и h формы OP-8 (O2.1, O6.7).", "М",
        "Сравнивать с формой OP-8 по сумме i (класс 11), а не по d и h отдельно.")
anomaly("A11", "особенность формата (не ошибка)", NONREV_R, "2025–2027 фин. гг.", "2001; 99.0", "reimbursable",
        f"2001 = {fsum(NONREV_R, ('2001',))} чел.; 99.0 (возмездные) = {R99_nonrev} млн долл. (2025 фин. г.)",
        "У счетов, финансируемых ассигнованиями, возмездные обязательства показаны одной строкой 99.0 без классов; оплата "
        "служащих 2001 по классам не видна.", f"Оценка их оплаты — {r(E1_tot, 0)} млн долл. (O6.1).",
        "Главная причина недостачи классов Приложения против формы OP-8 «всего» и «возмездно».", "Ф",
        "Для факта — USAspending.gov (File B), где классы даны и по возмездным обязательствам.")
cover = [a for a in ("017-1205", "057-3300", "097-0500", "097-0765") if a in TITLE]
anomaly("A12", "покрытие: нет «Сводки численности»", cover, "2025–2027 фин. гг.", "—", "—",
        "; ".join(f"{a}: «Сводка численности» — {'есть' if HAS_ES.get(a) else 'нет'}" for a in cover),
        "У счетов «Строительства военных объектов» ВМС, ВВС, общеминистерских организаций и «Жилищного обеспечения» "
        "общеминистерских организаций раздела численности нет (страницы — таблиц Program and Financing).",
        f"Категории обзорного тома больше Приложения: строительство — на {IH_CAT['MILCON']}, жилищное обеспечение — на {IH_CAT['FH']} чел.",
        "Остатки категорий нельзя однозначно отнести к косвенному найму.", "П",
        "Проверить по таблицам численности видов ВС обзорного тома (для статей форм OP-8 нет).",
        pages=[[PF_PAGE[a]] for a in cover])
odw = "097-0100"
anomaly("A13", "выброс в оценке (не 2025 фин. г.)", [odw], "2026 фин. г.", "12.1", "direct",
        "12.1/(11.1+11.3) = " + " / ".join(r(ocv(odw, 'direct', '12.1', y) / (ocv(odw, 'direct', '11.1', y) + ocv(odw, 'direct', '11.3', y)) * 100, 1) + " %"
                                            for y in ("2025", "2026", "2027")) + " (2025 / 2026 / 2027 фин. гг.)",
        "Социальные выплаты «БП и МТО» общеминистерских организаций в оценке 2026 фин. г. — 25,4 % окладов против 39,6 % (факт "
        "2025 фин. г.) и 39,2 % (запрос 2027 фин. г.).",
        "Выброс только в одном году.", "На сверку 2025 фин. г. не влияет; искажает динамику 2025–2027 фин. гг.", "Ош?", "Учесть при анализе динамики.")

# ============================================================================= ЗАПИСЬ
OUT.mkdir(parents=True, exist_ok=True)
COLS = ["id", "раздел", "разрез", "показатель", "A_значение", "A_единица", "A_источник", "B_значение", "B_единица", "B_источник",
        "разница_A_минус_B", "разница_проц", "база_проц", "допуск", "статус", "статус_при_допуске_1_проц", "код", "пояснение",
        "A_для_текста", "B_для_текста", "разница_для_текста"]
for name, rows in ((OUT_FTE, FTE_ROWS), (OUT_OC, OC_ROWS)):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
with open(OUT / OUT_AN, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(AN[0]))
    w.writeheader()
    w.writerows(AN)

# ============================================================================= СВОДКА В КОНСОЛЬ
print(f"Сверка Приложения на 2027 фин. г. и формы OP-8 МО, 2025 фин. г. (факт), редакция {VERSION}")
print(f"  численность: 1001 = {F1001}; 2001 = {F2001}; 3001 = {F3001}; всего = {FALL}")
print(f"  OP-8: T1 = {int(T1c)}; T2 = {int(T2c)}; T3 = {int(T3c)}; T4 = {int(T4c)}; T5 = {int(T5c)}")
for x in FTE_ROWS + OC_ROWS:
    if x["B_значение"] != "" and x["A_значение"] != "" and x["статус"] not in ("справочно",):
        print(f"  {x['id']:<16} {x['статус']:<15} A = {x['A_для_текста']:<20} B = {x['B_для_текста']:<20} Δ = {x['разница_для_текста']:<34} код {x['код']}")
print(f"  E1 = {r(E1_tot, 1)} (единая ставка {r(E1_uniform, 1)}); E2 = {r(E2_tot, 1)} [{r(E2_low, 1)}; {r(E2_high, 1)}] млн долл.")
st = defaultdict(int)
for x in FTE_ROWS + OC_ROWS:
    st[x["статус"]] += 1
print("  статусы:", dict(st))
print(f"Записано: data/reconciliation/{OUT_FTE} ({len(FTE_ROWS)} строк), {OUT_OC} ({len(OC_ROWS)} строк), {OUT_AN} ({len(AN)} строк)")
