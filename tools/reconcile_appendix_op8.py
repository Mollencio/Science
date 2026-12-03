"""Сверка «Приложения к бюджету правительства США на 2027 фин. г.» (по счетам) со сводной формой
OP-8 МО и таблицей численности обзорного тома: 2025 фин. г. (факт).

Запуск (из корня репозитория или из любого каталога):
    python3 -I tools/reconcile_appendix_op8.py

Входные данные (только наборы data/, числа из PDF вручную не переносятся):
  data/appendix/appendix_fy2027_civilian_by_account.csv  — строки 1001/2001/3001, классы 11.1–13.0,
                                                           99.0, 99.9 по счетам (A)
  data/appendix/appendix_fy2027_accounts.csv             — перечень таблиц, признак Employment Summary
  data/appendix/appendix_fy2027_oc_emp_all_lines.csv     — все строки Object Classification (для аномалии A01)
  data/op8/dod_summary_fy2025.csv                        — сводная форма OP-8 МО, 2025 фин. г. (B)
  data/op8/fte_by_component_fy2025.csv                   — численность по видам ВС, категориям
                                                           ассигнований и видам найма (B)
Результат (пересоздаётся при каждом запуске):
  data/reconciliation/appendix_vs_op8_fy2025_fte.csv     — сверка среднегодовой численности (FTE)
  data/reconciliation/appendix_vs_op8_fy2025_oc.csv      — сверка предметных статей 11.1–13.0
  data/reconciliation/anomalies_appendix_fy2027.csv      — аномалии классификации в Приложении

Единицы: численность — чел. (FTE); суммы — млн долл. (OP-8 пересчитывается из тыс. долл. делением
на 1000 без округления); разница = A − B; % = (A − B) / B × 100.
Коды расхождений — по методике (docs/methodology/metodika_op8_v1.md, табл. 4.2):
О — округление; П — покрытие; В — выпуск/год; Ф — финансирование (прямое/возмездное);
М — методическое (разный показатель/охват); Ош — ошибка источника; «—» — совпадение или в допуске.
Допуски — табл. 4.1 и 6.1 методики.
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

F_APP = "data/appendix/appendix_fy2027_civilian_by_account.csv"
F_ACC = "data/appendix/appendix_fy2027_accounts.csv"
F_ALL = "data/appendix/appendix_fy2027_oc_emp_all_lines.csv"
F_OP8 = "data/op8/dod_summary_fy2025.csv"
F_CMP = "data/op8/fte_by_component_fy2025.csv"
OUT = ROOT / "data" / "reconciliation"

DOC_APP = "Приложение к бюджету правительства США на 2027 фин. г., глава Department of War"
DOC_OVW = "Обзор статьи «БП и МТО войск» на 2027 фин. г. (FY2027 O&M Overview)"
YEAR = "2025"
CLASSES = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
CLS_OP8 = ("11.1", "11.3", "11.5", "12.1", "13.0")          # без 11.8 (методика, п. 3.4)
# Повышение окладов гражданских служащих: 2025 г. — 2,0 %, 2026 г. — 1,0 % (docs/knowledge_base.md,
# табл. 8.1 по табл. 5-12 «Национальных оценок оборонного бюджета»); в 2026 фин. г. действует
# 1/4 повышения 2025 г. и 3/4 повышения 2026 г.; в 2027 фин. г. — 1/4 от 1,0 % и 3/4 от 0,0 %.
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
    "097-0130": ("DHP/COMP", "«Программа здравоохранения МО» (с 2027 фин. г. — Combat and Operational Medicine Program, тот же код)", "DHP", "Defense-Wide"),
    "097-0146": ("PSC", "Private Sector Care Program (новый счёт 2027 фин. г., преемник части «Программы здравоохранения МО»)", "DHP", "Defense-Wide"),
    "021-2040": ("RDTE-A", "«НИОКР» СВ", "RDTE", "Army"),
    "017-1319": ("RDTE-N", "«НИОКР» ВМС", "RDTE", "Navy"),
    "057-3600": ("RDTE-AF", "«НИОКР» ВВС", "RDTE", "Air Force"),
    "057-3620": ("RDTE-SF", "«НИОКР» Космических сил", "RDTE", "Air Force"),
    "097-0400": ("RDTE-DW", "«НИОКР» общеминистерских организаций", "RDTE", "Defense-Wide"),
    "097-3007": ("GDA", "фонд Golden Dome for America", "RDTE", "Defense-Wide"),
    "021-2050": ("MC-A", "«Строительство военных объектов» СВ", "MILCON", "Army"),
    "097-0516": ("BRAC", "счёт BRAC МО (Base Closure Account)", "MILCON", "Defense-Wide"),
    "021-0725": ("FH-A", "«Жилищное обеспечение» СВ (эксплуатация)", "FH", "Army"),
    "017-0735": ("FH-N", "«Жилищное обеспечение» ВМС и морской пехоты (эксплуатация)", "FH", "Navy"),
    "057-0745": ("FH-AF", "«Жилищное обеспечение» ВВС (эксплуатация)", "FH", "Air Force"),
    "097-0390": ("CHEM", "уничтожение химических веществ и боеприпасов", "PROC", "Defense-Wide"),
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
    ("DHP", "«Программа здравоохранения МО» и преемники", "Defense Health Program"),
    ("RDTE", "«НИОКР»", "Research, Test & Evaluation"),
    ("MILCON", "«Строительство военных объектов»", "Military Construction"),
    ("FH", "«Жилищное обеспечение»", "Family Housing"),
    ("PROC", "«Закупки ВВТ»", "Procurement"),
    ("DWCF", "«Оборотные фонды МО» (9 фондов раздела «Оборотные и управленческие фонды»)", "Defense Working Capital Fund"),
    ("DAWDF", "фонд развития кадров закупок МО", "Defense Acquisition Workforce Development Fund"),
]
SERVICES = [("Army", "СВ", "021"), ("Navy", "ВМС", "017"), ("Air Force", "ВВС", "057"), ("Defense-Wide", "общеминистерские организации", "097")]


def load_csv(path):
    with open(ROOT / path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------------------- загрузка данных
APP_ROWS = load_csv(F_APP)
ALL_ROWS = load_csv(F_ALL)
ACC_ROWS = load_csv(F_ACC)
OP8_ROWS = load_csv(F_OP8)
CMP_ROWS = load_csv(F_CMP)

TITLE, GROUP, PAGE = {}, {}, {}
EMP = defaultdict(lambda: defaultdict(dict))   # EMP[year][acc][line] = (value, page, printed_page)
OC = defaultdict(lambda: defaultdict(dict))    # OC[year][acc][(block, line)] = (value, page, printed_page)
for x in APP_ROWS:
    transmittal = x["id_code"].split("-")[2]
    if transmittal != "0":
        # законодательные предложения: классов 11–13 и Employment Summary нет (data/appendix/README.md, п. 11)
        assert x["schedule"] != "Employment Summary" and not (x["line"] in CLASSES and int(x["value"])), x
        continue
    a = x["account_code"]
    TITLE[a], GROUP[a] = x["account_title"], x["group"]
    v = (int(x["value"]), int(x["page"]), int(x["printed_page"]))
    if x["schedule"] == "Employment Summary":
        EMP[x["year"]][a][x["line"]] = v
    else:
        OC[x["year"]][a][(x["block"], x["line"])] = v
        PAGE.setdefault((a, "oc"), (v[1], v[2]))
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
            f"and Appropriation, с. {CMP_PAGE}; {F_CMP}: dimension={dim}, org={org}")


def emp(a, line, year=YEAR):
    v = EMP[year].get(a, {}).get(line)
    return v[0] if v else 0


def ocv(a, block, line, year=YEAR):
    v = OC[year].get(a, {}).get((block, line))
    return v[0] if v else 0


def es_page(a, year=YEAR):
    ls = EMP[year].get(a, {})
    pages = sorted({(v[1], v[2]) for v in ls.values()})
    return "; ".join(f"с. {p} файла / {pp} печ." for p, pp in pages)


def oc_page(a, year=YEAR):
    ls = OC[year].get(a, {})
    pages = sorted({(v[1], v[2]) for v in ls.values()})
    return "; ".join(f"с. {p} файла / {pp} печ." for p, pp in pages)


def app_src(accs, what, kind="es"):
    parts = []
    for a in accs:
        pg = es_page(a) if kind == "es" else oc_page(a)
        parts.append(f"{a} [{pg}]" if pg else f"{a} [нет таблицы]")
    return f"{DOC_APP}; {F_APP}: year=2025 (2025 actual), {what}; счета: " + ", ".join(parts)


# --- проверка полноты отнесения счетов -----------------------------------------------------------
for a in set(EMP[YEAR]) | set(OC[YEAR]):
    has_fte = any(v[0] for v in EMP[YEAR][a].values())
    has_cls = any(ocv(a, b, c) for b in ("direct", "reimbursable", "allocation") for c in CLASSES)
    if (has_fte or has_cls) and a not in ACCOUNTS and GROUP[a] != "Military Personnel":
        sys.exit(f"Счёт {a} ({TITLE[a]}) с численностью/классами 11–13 не отнесён к категории — дополните ACCOUNTS")
for a in ACCOUNTS:
    assert a in TITLE, f"счёт {a} отсутствует в наборе"
MILPERS = sorted(a for a in TITLE if GROUP[a] == "Military Personnel")
AGENCIES = sorted({a[:3] for a in EMP[YEAR]})
assert set(AGENCIES) <= {"021", "017", "057", "097"}, AGENCIES


# ----------------------------------------------------------------------------- оформление строк
def t_fte(v):
    if v is None:
        return ""
    return f"{r(v / 1000, 1)} тыс. чел." if abs(v) >= 1000 else f"{r(v, 0)} чел."


def t_mln(v):
    if v is None:
        return ""
    return f"{r(v / 1000, 1)} млрд долл." if abs(v) >= 100 else f"{r(v, 0)} млн долл."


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


TOL = {
    "tot": (0.1, "±0,1 % (сумма организаций = итог МО; табл. 6.1)"),
    "cat": (2.0, "±2 % (по статьям: c против 1001+2001; табл. 4.1 «≤ 1–2 %»)"),
    "dirk": (3.0, "±3 % (k прямого финансирования против классов 11.1–13.0; табл. 4.1)"),
    "totk": (5.0, "±5 % (итог формы против классов 11.1–13.0 по счетам; табл. 6.1, по аналогии с USAspending)"),
    "rate": (None, "120–185 тыс. долл. на 1 FTE (табл. 6.1)"),
    "none": (None, "—"),
}

FTE_ROWS, OC_ROWS = [], []


def add(rows, rid, section, cut, ind, a, a_unit, a_src, b, b_unit, b_src, tol, code, expl, fmt, status=None):
    diff = pct = None
    if a is not None and b is not None:
        diff = a - b
        pct = diff / b * 100 if b and fmt != "pct" else None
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
    f = {"fte": t_fte, "mln": t_mln, "rate": t_rate, "pct": t_pct}[fmt]
    rows.append({
        "id": rid, "раздел": section, "разрез": cut, "показатель": ind,
        "A_значение": num(a), "A_единица": a_unit, "A_источник": a_src,
        "B_значение": num(b), "B_единица": b_unit, "B_источник": b_src,
        "разница_A_минус_B": num(diff), "разница_проц": "" if pct is None else f"{pct:.3f}",
        "допуск": tdesc, "статус": status, "код": code, "пояснение": expl,
        "A_для_текста": f(a), "B_для_текста": f(b),
        "разница_для_текста": "" if diff is None else (
            (f"{r(diff, 1)} п. п." if fmt == "pct" else f(diff))
            + ("" if pct is None else f" ({r(pct, 3 if abs(pct) < 0.01 else 2 if abs(pct) < 0.1 else 1)} %)")),
    })


# ============================================================================= 1. ЧИСЛЕННОСТЬ
def fsum(accs, lines=("1001", "2001", "3001")):
    return sum(emp(a, l) for a in accs for l in lines)


ES_ACCS = sorted(a for a in EMP[YEAR] if any(v[0] for v in EMP[YEAR][a].values()))
F1001, F2001, F3001 = fsum(ES_ACCS, ("1001",)), fsum(ES_ACCS, ("2001",)), fsum(ES_ACCS, ("3001",))
F12 = F1001 + F2001
FALL = F12 + F3001
T1c, T2c, T3c, T4c, T5c = (op8("T", x, "c_fte") for x in ("T1", "T2", "T3", "T4", "T5"))
U = "чел. (FTE)"
SRC_ALL12 = app_src(ES_ACCS, "строки 1001+2001 (все счета с Employment Summary)")
SRC_ALL = app_src(ES_ACCS, "строки 1001+2001+3001 (все счета с Employment Summary)")

S = "1. Итоги МО"
TOT_NOTE = (f"Допуск ±0,1 % относится к итогу МО (T5): остаток {int(T3c) - F12} чел. = "
            f"{r(abs(int(T3c) - F12) / T5c * 100, 3)} % от T5 (тот же остаток, что в F1.3).")
add(FTE_ROWS, "F1.1", S, "МО в целом", "Приложение 1001+2001+3001 против итога формы OP-8 (T5, с косвенным наймом)",
    FALL, U, SRC_ALL, T5c, U, op8_src("T", "T5", "c_fte"), "tot", "М",
    "Разный охват: в Приложении нет работников косвенного найма (T4), но есть строка 3001 (численность счёта-распределения "
    "«БП и МТО» общеминистерских организаций). Разложение: −T4 + 3001 + остаток = "
    f"−{int(T4c)} + {F3001} + ({r(F12 - int(T3c), 0)}) = {r(FALL - int(T5c), 0)}.", "fte")
add(FTE_ROWS, "F1.2", S, "МО в целом", "Приложение 1001+2001+3001 против прямого найма OP-8 (T3)",
    FALL, U, SRC_ALL, T3c, U, op8_src("T", "T3", "c_fte"), "tot", "М",
    f"Разница почти равна строке 3001 ({F3001}): численность счёта-распределения в форму OP-8 не входит.", "fte")
add(FTE_ROWS, "F1.3", S, "МО в целом", "Приложение 1001+2001 против прямого найма OP-8 (T3 = T1 + T2) — основная пара",
    F12, U, SRC_ALL12, T3c, U, op8_src("T", "T3", "c_fte"), "tot", "—",
    "Строки 1001+2001 Приложения = прямой найм (граждане США и иностранные граждане прямого найма). Остаток "
    f"{r(F12 - int(T3c), 0)} чел. в пределах допуска; по имеющимся данным его счёт не локализуется "
    "(нужны таблицы численности по видам ВС обзорного тома).", "fte")
add(FTE_ROWS, "F1.4", S, "проверка гипотезы", "Гипотеза «1001+2001 = граждане США (T1)»",
    F12, U, SRC_ALL12, T1c, U, op8_src("T", "T1", "c_fte"), "tot", "М",
    f"Отклонена: превышение {F12 - int(T1c)} ≈ T2 = {int(T2c)} (иностранные граждане прямого найма, разница "
    f"{r(F12 - int(T1c) - int(T2c), 0)}) — значит, 1001+2001 включают иностранных граждан прямого найма.", "fte")
add(FTE_ROWS, "F1.5", S, "проверка гипотезы", "Гипотеза «1001+2001 = граждане США + косвенный найм (T1 + T4)»",
    F12, U, SRC_ALL12, T1c + T4c, U, op8_src("T", "T1", "c_fte") + " + row=T4", "tot", "М",
    "Отклонена (−1,3 %); совпадает только вариант T3 (строка F1.3).", "fte")
add(FTE_ROWS, "F1.6", S, "МО в целом", "Неявный косвенный найм: T5 − (1001+2001) против T4",
    T5c - F12, U, op8_src("T", "T5", "c_fte") + " минус " + F_APP + " (1001+2001)", T4c, U, op8_src("T", "T4", "c_fte"),
    "tot", "—", "Остаток T5 после вычета прямого найма по Приложению равен косвенному найму T4 с точностью до тех же "
    f"{int(T3c) - F12} чел. {TOT_NOTE}", "fte", status="в допуске")
add(FTE_ROWS, "F1.7", S, "МО в целом", "Строка 1001 (прямое финансирование) против c формы OP-8, направление Direct",
    F1001, U, app_src(ES_ACCS, "строка 1001"), None, U,
    f"{F_OP8}: для funding=D есть только k (T1); c_fte прямого финансирования не извлечён", "none", "П",
    "Не сверено: в наборе сводной формы нет численности по направлениям D/R (страницы формы для прямого и возмездного "
    "финансирования не перенесены). Нужна экстракция страниц D и R сводной формы OP-8.", "fte")
add(FTE_ROWS, "F1.8", S, "МО в целом", "Строка 2001 (возмездное финансирование) против c формы OP-8, направление Reimbursable",
    F2001, U, app_src(ES_ACCS, "строка 2001"), None, U,
    f"{F_OP8}: для funding=R есть только k (T1); c_fte не извлечён", "none", "П",
    "Не сверено (см. F1.7). В Приложении 2001 = 2001 оборотных фондов "
    f"({fsum([a for a in ES_ACCS if ACCOUNTS.get(a, ('', '', ''))[2] in ('DWCF', 'DWCF_X')], ('2001',))}) + 2001 "
    f"счетов, финансируемых ассигнованиями ({fsum([a for a in ES_ACCS if ACCOUNTS.get(a, ('', '', ''))[2] not in ('DWCF', 'DWCF_X')], ('2001',))}).", "fte")
add(FTE_ROWS, "F1.9", S, "МО в целом", "Строка 3001 (счёт-распределение) против формы OP-8",
    F3001, U, app_src(["097-0100"], "строка 3001"), 0, U, "форма OP-8 строки для счетов-распределений не содержит", "none", "М",
    "Численность счёта-распределения входит в ряд OMB, но не в форму OP-8 (подтверждается F1.2–F1.3). Значение 3868 "
    "одинаково в 2025 (факт), 2026 (оценка) и 2027 (запрос) — см. аномалию A03.", "fte", status="справочно")
d_share_fte = F1001 / F12 * 100
d_share_k = op8("D", "T1", "k_comp_benefits") / (op8("D", "T1", "k_comp_benefits") + op8("R", "T1", "k_comp_benefits")) * 100
add(FTE_ROWS, "F1.10", S, "структура финансирования", "Доля 1001 в 1001+2001 (FTE) против доли прямого финансирования в k (T1) формы OP-8, %",
    d_share_fte, "%", app_src(ES_ACCS, "1001 / (1001+2001)"), d_share_k, "%",
    op8_src("D", "T1", "k_comp_benefits") + " / (D + R)", "none", "М",
    "Справочно: разные показатели (доля численности против доли расходов). С переносом численности Агентства продовольственных "
    f"магазинов (11 523, строка 2001) в прямое финансирование доля 1001 — {r((F1001 + emp('097-4930.004', '2001')) / F12 * 100, 1)} %.", "pct",
    status="справочно")

# --- 2. Виды ВС ---------------------------------------------------------------------------------
S = "2. Виды ВС"
for code, name in (("021", "СВ (021)"), ("017", "ВМС (017)"), ("057", "ВВС (057)"), ("097", "оборонные ведомства (097), включая оборотные фонды 097-4930.001–.005")):
    accs = [a for a in ES_ACCS if a.startswith(code)]
    for line in ("1001", "2001", "3001"):
        v = fsum(accs, (line,))
        if line == "3001" and not v:
            continue
        add(FTE_ROWS, f"F2.{code}.{line}", S, f"код агентства {name}", f"строка {line}", v, U, app_src(accs, f"строка {line}"),
            None, U, "в обзорном томе виды ВС — по организациям (оборотные фонды видов ВС — у видов ВС); сравнение — F2.5–F2.9",
            "none", "—", "Свод по коду агентства в коде счёта; оборотные фонды видов ВС имеют код 097-4930.00x.", "fte",
            status="справочно")
    add(FTE_ROWS, f"F2.{code}.T", S, f"код агентства {name}", "1001+2001+3001", fsum(accs), U, app_src(accs, "1001+2001+3001"),
        None, U, "—", "none", "—", "Сумма по коду агентства.", "fte", status="справочно")
IH_SERV = {}
for org, name, code in SERVICES:
    accs = [a for a in ES_ACCS if ACCOUNTS.get(a, (None, None, None, None))[3] == org]
    v12 = fsum(accs, ("1001", "2001"))
    b = CMP[("service", org)]
    IH_SERV[org] = b - v12
    add(FTE_ROWS, f"F2.{org}", S, f"вид ВС (по организации): {name}",
        "1001+2001 (оборотный фонд вида ВС отнесён к виду ВС) против численности вида ВС в обзорном томе (с косвенным наймом)",
        v12, U, app_src(accs, "1001+2001"), b, U, cmp_src("service", org), "cat", "М",
        f"В обзорном томе численность вида ВС включает косвенный найм; неявный косвенный найм = {b - v12} чел. "
        "Разбивка T4 по видам ВС в наборе отсутствует — проверить по таблице численности вида ВС обзорного тома.", "fte")
    if org == "Defense-Wide":
        add(FTE_ROWS, "F2.Defense-Wide+3001", S, f"вид ВС (по организации): {name}", "1001+2001+3001 против численности в обзорном томе",
            v12 + F3001, U, app_src(accs, "1001+2001+3001"), b, U, cmp_src("service", org), "cat", "М",
            "С учётом 3001 Приложение превышает обзорный том — ещё одно указание, что 3001 в обзорный том не входит.", "fte")
add(FTE_ROWS, "F2.IH", S, "Σ видов ВС", "Σ неявного косвенного найма по видам ВС против T4",
    sum(IH_SERV.values()), U, cmp_src("service", "Army/Navy/Air Force/Defense-Wide") + " минус 1001+2001 Приложения", T4c, U,
    op8_src("T", "T4", "c_fte"), "tot", "—",
    "По видам ВС: " + "; ".join(f"{n} — {IH_SERV[o]}" for o, n, _ in SERVICES) + " (оценка разбивки косвенного найма, требует проверки). "
    + TOT_NOTE, "fte", status="в допуске")

# --- 3. Категории ассигнований -------------------------------------------------------------------
S = "3. Категории ассигнований"
IH_CAT = {}
for key, cname, ovw in CATEGORIES:
    keys = (key, "DWCF_X") if key == "DWCF" else (key,)
    accs = [a for a in sorted(ACCOUNTS, key=lambda z: (ACCOUNTS[z][3], z)) if ACCOUNTS[a][2] in keys]
    for a in accs:
        lines = [l for l in ("1001", "2001", "3001") if l in EMP[YEAR].get(a, {})]
        if not lines:
            add(FTE_ROWS, f"F3.{key}.{ACCOUNTS[a][0]}", S, f"{cname}: {ACCOUNTS[a][1]}", "Employment Summary",
                None, U, f"{DOC_APP}; {F_APP}: счёт {a} — раздела Employment Summary за 2025 г. нет (стр. P&F: с. {PF_PAGE[a][0]} / {PF_PAGE[a][1]} печ.)",
                None, U, "—", "none", "П", "Численность по счёту не публикуется.", "fte", status="нет данных")
            continue
        for l in lines:
            add(FTE_ROWS, f"F3.{key}.{ACCOUNTS[a][0]}.{l}", S, f"{cname}: {ACCOUNTS[a][1]}", f"строка {l} ({a})",
                emp(a, l), U, app_src([a], f"строка {l}"), None, U,
                "в наборе обзорного тома нет разбивки категории по счетам и видам ВС", "none", "—",
                "Значение счёта; сверка — на уровне категории (строка «итого» ниже) или по форме OP-8 статьи.", "fte",
                status="справочно")
    v1, v2, v3 = fsum(accs, ("1001",)), fsum(accs, ("2001",)), fsum(accs, ("3001",))
    b = CMP[("appropriation", ovw)]
    IH_CAT[key] = b - (v1 + v2)
    if key == "OM_ACT":
        code, expl = "М", ("Категория обзорного тома включает косвенный найм (основная его часть — за рубежом, «БП и МТО» регулярных сил). "
                           f"Неявный косвенный найм {b - v1 - v2} чел. Отнесение счетов Генерального инспектора и Апелляционного суда "
                           "к этой категории — допущение.")
    elif key in ("OM_RES", "OM_NG", "DAWDF", "PROC"):
        code, expl = "—", "Точное совпадение: в категории нет косвенного найма (служащие в США) — подтверждает трактовку разницы итогов."
    elif key == "DHP":
        code, expl = "М", ("В 2025 фин. г. весь персонал «Программы здравоохранения МО» учтён по счёту 097-0130 (с 2027 фин. г. — Combat and "
                           "Operational Medicine Program); у счёта-преемника 097-0146 Private Sector Care Program численности нет. "
                           f"Остаток {b - v1 - v2} чел. — вероятно, косвенный найм зарубежных медицинских учреждений (не проверено).")
    elif key == "RDTE":
        code, expl = "—", f"В допуске; остаток {b - v1 - v2} чел. не локализуется (косвенный найм или округление по счетам)."
    elif key == "MILCON":
        code, expl = "П/М", ("Employment Summary есть только у «Строительства военных объектов» СВ (2001 = 437) и счёта BRAC (1001 = 58); у счетов "
                             "ВМС, ВВС и общеминистерских организаций раздела нет. Остаток 205 чел. — косвенный найм или численность счетов "
                             "без Employment Summary; по данным не различается.")
    elif key == "FH":
        code, expl = "М/П", ("Остаток 647 чел. — вероятно, косвенный найм в зарубежных жилищных фондах; у 097-0765 и счетов строительства "
                             "жилья раздела численности нет. Не проверено.")
    elif key == "DWCF":
        code, expl = "М", ("Приняты 9 фондов раздела «Оборотные и управленческие фонды» (097-4930.001–.005, 097-4932, 097-4950, 097-4931, "
                           f"097-4555). Остаток {b - v1 - v2} чел. (1,3 %) — косвенный найм фондов (не проверено). Варианты состава — строки ниже.")
    add(FTE_ROWS, f"F3.{key}.1001", S, f"{cname}: итого", "строка 1001", v1, U, app_src(accs, "строка 1001"), None, U,
        "в обзорном томе прямое/возмездное по категориям не разделено", "none", "—", "", "fte", status="справочно")
    add(FTE_ROWS, f"F3.{key}.2001", S, f"{cname}: итого", "строка 2001", v2, U, app_src(accs, "строка 2001"), None, U,
        "в обзорном томе прямое/возмездное по категориям не разделено", "none", "—", "", "fte", status="справочно")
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
add(FTE_ROWS, "F3.SUM", S, "Σ категорий", "Σ 1001+2001 по категориям против T5; неявный косвенный найм по категориям против T4",
    sum(IH_CAT.values()), U, "T5 по категориям обзорного тома минус 1001+2001 Приложения", T4c, U, op8_src("T", "T4", "c_fte"),
    "tot", "—", "По категориям: " + "; ".join(f"{k} — {v}" for k, v in IH_CAT.items()) +
    (f". Счета с численностью вне категорий: {OTHER_ES}" if OTHER_ES else ". Счетов с численностью вне категорий нет. ") + TOT_NOTE,
    "fte", status="в допуске")

# --- 4. Виды найма ------------------------------------------------------------------------------
S = "4. Виды найма"
add(FTE_ROWS, "F4.1", S, "граждане США прямого найма (T1)", "Приложение не разделяет граждан США и иностранных граждан прямого найма",
    None, U, f"{F_APP}: строки 1001/2001 — без разбивки по гражданству", T1c, U, cmp_src("hire", "U.S. Direct Hire"),
    "none", "М", "Не сверяется по отдельности; сверка суммы T1 + T2 — F1.3.", "fte")
add(FTE_ROWS, "F4.2", S, "иностранные граждане прямого найма (T2)", "то же",
    None, U, f"{F_APP}: без разбивки", T2c, U, cmp_src("hire", "Foreign National Direct Hire"), "none", "М",
    "Входят в 1001/2001 (F1.4).", "fte")
add(FTE_ROWS, "F4.3", S, "косвенный найм (T4)", "Приложение: численность косвенного найма не показывается",
    0, U, f"{F_APP}: строк для косвенного найма нет", T4c, U, cmp_src("hire", "Foreign National Indirect Hire"), "none", "М",
    "Косвенный найм в Приложении отсутствует (F1.6).", "fte", status="справочно")

# ============================================================================= 2. КЛАССЫ РАСХОДОВ
CIV = [a for a in ACCOUNTS]                       # все гражданские (не «Содержание военнослужащих») счета
UM = "млн долл."


def cls(accs, block, classes=CLASSES, year=YEAR):
    return sum(ocv(a, block, c, year) for a in accs for c in classes)


DIR = {c: cls(CIV, "direct", (c,)) for c in CLASSES}
REI = {c: cls(CIV, "reimbursable", (c,)) for c in CLASSES}
MILP13 = cls(MILPERS, "direct", ("13.0",))
assert cls(MILPERS, "direct", ("11.1", "11.3", "11.5", "11.8", "12.1")) == 0
OCACC_D = [a for a in CIV if cls([a], "direct")]
OCACC_R = [a for a in CIV if cls([a], "reimbursable")]
SRC_D = app_src(OCACC_D, "блок direct", "oc")
SRC_R = app_src(OCACC_R, "блок reimbursable", "oc")
kD, kR = op8("D", "T1", "k_comp_benefits"), op8("R", "T1", "k_comp_benefits")
T3 = {c: op8("T", "T3", c) for c in ("d_basic", "h_variables", "i_comp_oc11", "j_benefits", "k_comp_benefits", "c_fte")}
T1 = {c: op8("T", "T1", c) for c in ("d_basic", "h_variables", "i_comp_oc11", "j_benefits", "k_comp_benefits", "c_fte")}
T2k, T4k, BFPk, T5k = op8("T", "T2", "k_comp_benefits"), op8("T", "T4", "k_comp_benefits"), op8("T", "BFP", "k_comp_benefits"), op8("T", "T5", "k_comp_benefits")
DeCA = "097-4930.004"
deca_d = cls([DeCA], "direct", CLS_OP8)

S = "1. Прямые обязательства: итог против OP-8 (Direct)"
dir_base = sum(DIR[c] for c in ("11.1", "11.3", "11.5"))
add(OC_ROWS, "O1.1", S, "МО (без «Содержания военнослужащих»)", "11.1+11.3+11.5 (прямые) против i формы OP-8, Direct",
    dir_base, UM, SRC_D, None, UM, f"{F_OP8}: для funding=D столбец i не извлечён (есть только k по T1)", "none", "П",
    "Не сверено: нужны страницы сводной формы OP-8 по прямому финансированию (столбцы d, h, i, j по T1, T2, T3).", "mln")
add(OC_ROWS, "O1.2", S, "МО (без «Содержания военнослужащих»)", "11.8 (прямые) — в форме OP-8 отдельного столбца нет",
    DIR["11.8"], UM, SRC_D, None, UM, "методика, п. 3.4: класс 11.8 в форме OP-8 не выделяется", "none", "М",
    "11.8 — часть 11.9 (вознаграждение персонала) Приложения; по методике в форму OP-8 не входит (возмещение за "
    "откомандированных). Доля 11.8 — " + r(DIR['11.8'] / sum(DIR.values()) * 100, 2) + " % прямых классов; данными "
    "сверки отнесение не различается (O1.6, O2.2). В A_СГС проекта 11.8 включается.", "mln", status="справочно")
dir_ben = DIR["12.1"] + DIR["13.0"]
add(OC_ROWS, "O1.3", S, "МО (без «Содержания военнослужащих»)", "12.1+13.0 (прямые) против j формы OP-8, Direct",
    dir_ben, UM, SRC_D, None, UM, f"{F_OP8}: для funding=D столбец j не извлечён", "none", "П", "Не сверено (см. O1.1).", "mln")
A_d = sum(DIR[c] for c in CLS_OP8)
add(OC_ROWS, "O1.4", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+12.1+13.0 (прямые, с Агентством продовольственных магазинов) против k граждан США, Direct (T1)",
    A_d, UM, SRC_D, kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "—",
    "В допуске. Приложение шире: включает иностранных граждан прямого найма и выплаты бывшим служащим (13.0) с прямым "
    f"финансированием, а также {deca_d} млн долл. Агентства продовольственных магазинов (численность — в 2001).", "mln")
add(OC_ROWS, "O1.5", S, "МО (без «Содержания военнослужащих»)",
    "то же без Агентства продовольственных магазинов против k граждан США, Direct (T1)",
    A_d - deca_d, UM, SRC_D + f"; минус {DeCA}", kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "—",
    "В допуске; вариант, если в форме OP-8 служащие агентства учтены с возмездным финансированием.", "mln")
add(OC_ROWS, "O1.6", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+11.8+12.1+13.0 (прямые, A_СГС проекта) против k граждан США, Direct (T1)",
    sum(DIR.values()), UM, SRC_D, kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "—",
    "В допуске; включение 11.8 меняет отклонение на " + r(DIR['11.8'] / kD * 100, 2) + " п. п.", "mln")
kD_hi = kD + T2k + BFPk
add(OC_ROWS, "O1.7", S, "МО (без «Содержания военнослужащих»)",
    "11.1+11.3+11.5+12.1+13.0 (прямые) против верхней границы OP-8 Direct: k(T1, D) + k(T2, всего) + выплаты бывшим служащим",
    A_d, UM, SRC_D, kD_hi, UM, op8_src("D", "T1", "k_comp_benefits") + " + " + op8_src("T", "T2", "k_comp_benefits") + " + row=BFP",
    "dirk", "—", "Верхняя граница при допущении, что все иностранные граждане прямого найма и выплаты бывшим служащим "
    "финансируются прямо; истинное значение OP-8 Direct (T3 + BFP) лежит между O1.4 и O1.7.", "mln")

# Структура (соотношения) — не зависит от неполноты охвата
S = "2. Структура выплат: Приложение против OP-8 (отношения)"
dbas = DIR["11.1"] + DIR["11.3"]
o_op8, p_op8 = T3["h_variables"] / T3["d_basic"] * 100, T3["j_benefits"] / T3["d_basic"] * 100
add(OC_ROWS, "O2.1", S, "прямые обязательства", "11.5 / (11.1+11.3), % — против o = h / d (T3, всего)",
    DIR["11.5"] / dbas * 100, "%", SRC_D, o_op8, "%", op8_src("T", "T3", "h_variables / d_basic"), "none", "М",
    "Справочно: OP-8 Direct по столбцам не извлечена, сравнение со структурой «всего». Переменные выплаты в Приложении "
    "ниже — часть счетов (НИОКР ВВС и Космических сил, жилищное обеспечение ВВС) не выделяет 11.5 (аномалия A10).", "pct", status="справочно")
add(OC_ROWS, "O2.2", S, "прямые обязательства", "(11.5+11.8) / (11.1+11.3), % — против o (T3)",
    (DIR["11.5"] + DIR["11.8"]) / dbas * 100, "%", SRC_D, o_op8, "%", op8_src("T", "T3", "h_variables / d_basic"), "none", "М",
    "Проверка отнесения 11.8 к переменным выплатам (столбец g): сдвиг на 0,2 п. п., не различимо.", "pct", status="справочно")
add(OC_ROWS, "O2.3", S, "прямые обязательства", "12.1 / (11.1+11.3), % — против p = j / d (T3)",
    DIR["12.1"] / dbas * 100, "%", SRC_D, p_op8, "%", op8_src("T", "T3", "j_benefits / d_basic"), "none", "—",
    "Структура социальных выплат совпадает с формой OP-8 в пределах 1 п. п.", "pct", status="справочно")
add(OC_ROWS, "O2.4", S, "все счета, всего", "13.0 (прямые + возмездные) против строки «выплаты бывшим служащим» (BFP)",
    DIR["13.0"] + REI["13.0"], UM, SRC_D + " | " + SRC_R, BFPk, UM, op8_src("T", "BFP", "k_comp_benefits"), "none", "М",
    f"Класс 13.0 соответствует отдельной строке BFP формы, а не столбцу j строк T1–T3. Без счетов «Содержания военнослужащих» "
    f"(13.0 = {MILP13} млн долл. — выплаты бывшим военнослужащим, исключены).", "mln", status="справочно")

# По видам ВС и группам счетов
S = "3. Прямые обязательства по видам ВС и группам счетов"
for org, name, code in SERVICES:
    accs = [a for a in CIV if ACCOUNTS[a][3] == org]
    v = cls(accs, "direct")
    add(OC_ROWS, f"O3.{org}", S, f"вид ВС (по организации): {name}", "11.1–13.0 (прямые)", v, UM, app_src([a for a in accs if cls([a], 'direct')], "блок direct", "oc"),
        None, UM, "формы OP-8 видов ВС в наборе нет", "none", "П", "Не сверено: нужны формы OP-8 статей вида ВС (Direct).", "mln")
GROUPS_ORDER = ["Operation and Maintenance", "Other", "RDT&E", "Military Construction", "Family Housing", "Procurement", "Revolving and Management Funds"]
for g in GROUPS_ORDER:
    accs = [a for a in CIV if GROUP[a] == g]
    v = cls(accs, "direct")
    add(OC_ROWS, f"O3.grp.{g}", S, f"группа счетов: {g}", "11.1–13.0 (прямые)", v, UM, app_src([a for a in accs if cls([a], 'direct')], "блок direct", "oc"),
        None, UM, "—", "none", "П", "Группа — по разделу главы Приложения (data/appendix/README.md).", "mln", status="справочно")
add(OC_ROWS, "O3.grp.MilPers", S, "группа счетов: Military Personnel (исключается)", "13.0 (прямые)", MILP13, UM,
    app_src([a for a in MILPERS if cls([a], 'direct')], "блок direct, класс 13.0", "oc"), None, UM, "—", "none", "М",
    "Выплаты бывшим военнослужащим; в расчёт гражданского персонала не включаются.", "mln", status="справочно")
# стоимость содержания на 1 FTE прямого финансирования по счетам
for a in sorted(CIV, key=lambda z: (ACCOUNTS[z][2], z)):
    f1 = emp(a, "1001")
    v = cls([a], "direct")
    if not f1 or not v:
        continue
    rate = v / f1 * 1000
    ok = 120 <= rate <= 185
    add(OC_ROWS, f"O3.rate.{ACCOUNTS[a][0]}", S, f"{ACCOUNTS[a][1]} ({a})", "классы 11.1–13.0 (прямые) / 1001, тыс. долл. на 1 FTE",
        rate, "тыс. долл.", app_src([a], "11.1–13.0 direct / 1001", "oc"), None, "тыс. долл.", TOL["rate"][1], "rate",
        "—" if ok else "М", "в диапазоне" if ok else "вне диапазона 120–185 тыс. долл.: обосновать (состав персонала, неполные ставки, "
        "структура классов) — см. аномалии", "rate", status="в допуске" if ok else "вне допуска")

# Возмездные обязательства оборотных фондов
S = "4. Возмездные обязательства оборотных фондов против OP-8 (Reimbursable)"
REV = [a for a in CIV if ACCOUNTS[a][2] in ("DWCF", "DWCF_X")]
for a in REV:
    v, f2 = cls([a], "reimbursable"), emp(a, "2001")
    add(OC_ROWS, f"O4.{ACCOUNTS[a][0]}", S, ACCOUNTS[a][1], "11.1–13.0 (возмездные) / 2001; 99.0 возмездные",
        v, UM, app_src([a], "блок reimbursable, классы 11.1–13.0", "oc"), None, UM, "формы OP-8 фондов в наборе нет", "none", "П",
        f"2001 = {f2}; на 1 FTE — {r(v / f2 * 1000, 1) if f2 and v else '—'} тыс. долл.; строка 99.0 (возмездные) = "
        f"{ocv(a, 'reimbursable', '99.0')} млн долл. (доля классов 11–13 — {r(v / ocv(a, 'reimbursable', '99.0') * 100, 1) if ocv(a, 'reimbursable', '99.0') else '—'} %)."
        + (f" Классы 11–13 агентства — в прямых обязательствах ({deca_d} млн долл.)." if a == DeCA else ""), "mln", status="справочно")
R_cls = sum(REI[c] for c in CLS_OP8)
add(OC_ROWS, "O4.1", S, "все оборотные и управленческие фонды",
    "11.1+11.3+11.5+12.1+13.0 (возмездные) против k граждан США, Reimbursable (T1)",
    R_cls, UM, SRC_R, kR, UM, op8_src("R", "T1", "k_comp_benefits"), "dirk", "Ф/Ош",
    "Вне допуска. Причины (разложение — раздел 6): (1) Ф — оплата служащих с возмездным финансированием счетов, финансируемых "
    f"ассигнованиями ({fsum([a for a in ES_ACCS if ACCOUNTS[a][2] not in ('DWCF', 'DWCF_X')], ('2001',))} FTE), в Приложении "
    "показана одной строкой 99.0 без классов; (2) Ош — оборотный фонд ВМС, 2025 г.: 13 718 млн долл. в прямых обязательствах "
    "по классу 25.4, классы 11–13 занижены (A01); (3) классы Агентства продовольственных магазинов — в прямых обязательствах (A02).", "mln")
R99 = sum(ocv(a, "reimbursable", "99.0") for a in REV)
add(OC_ROWS, "O4.2", S, "все оборотные и управленческие фонды", "строка 99.0 (возмездные обязательства, все классы) против k граждан США, Reimbursable (T1)",
    R99, UM, app_src(REV, "блок reimbursable, строка 99.0", "oc"), kR, UM, op8_src("R", "T1", "k_comp_benefits"), "none", "М",
    f"Несопоставимые показатели: 99.0 — все возмездные обязательства фондов (материалы, услуги, оборудование); доля классов "
    f"11–13 в 99.0 — {r(cls(REV, 'reimbursable') / R99 * 100, 1)} %.", "mln", status="справочно")
NONREV_R = [a for a in CIV if ACCOUNTS[a][2] not in ("DWCF", "DWCF_X") and emp(a, "2001")]
R99_nonrev = sum(ocv(a, "reimbursable", "99.0") for a in NONREV_R)
add(OC_ROWS, "O4.3", S, "счета, финансируемые ассигнованиями (с 2001 > 0)", "строка 99.0 (возмездные) — верхняя граница оплаты служащих 2001",
    R99_nonrev, UM, app_src(NONREV_R, "блок reimbursable, строка 99.0", "oc"), None, UM, "—", "none", "Ф",
    f"Служащие с возмездным финансированием этих счетов ({fsum(NONREV_R, ('2001',))} FTE) оплачиваются из 99.0 без детализации классов.",
    "mln", status="справочно")

# ============================================================================= 5. «ВСЕГО»: классы против столбцов OP-8 (T3)
S = "5. Классы (прямые + возмездные) против OP-8 всего (T3), без оценок"
TOT = {c: DIR[c] + REI[c] for c in CLASSES}
SRC_DR = SRC_D + " | " + SRC_R
pairs = [
    ("O5.1", "11.1+11.3 против d (оклады)", TOT["11.1"] + TOT["11.3"], T3["d_basic"], "d_basic"),
    ("O5.2", "11.5 против h (переменные выплаты)", TOT["11.5"], T3["h_variables"], "h_variables"),
    ("O5.3", "11.1+11.3+11.5 против i (вознаграждение, класс 11)", TOT["11.1"] + TOT["11.3"] + TOT["11.5"], T3["i_comp_oc11"], "i_comp_oc11"),
    ("O5.4", "12.1 против j (социальные выплаты)", TOT["12.1"], T3["j_benefits"], "j_benefits"),
]
for rid, ind, a, b, col in pairs:
    add(OC_ROWS, rid, S, "МО (без «Содержания военнослужащих»)", ind, a, UM, SRC_DR, b, UM, op8_src("T", "T3", col), "totk", "Ф/Ош",
        "Вне допуска из-за неполноты Приложения: возмездная оплата счетов, финансируемых ассигнованиями, не детализирована; "
        "ошибка оборотного фонда ВМС. Скорректированное сравнение — раздел 6.", "mln")
A_tot = sum(TOT[c] for c in CLS_OP8)
add(OC_ROWS, "O5.5", S, "МО (без «Содержания военнослужащих»)", "11.1+11.3+11.5+12.1+13.0 против k(T3) + выплаты бывшим служащим",
    A_tot, UM, SRC_DR, T3["k_comp_benefits"] + BFPk, UM, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "Ф/Ош",
    "Вне допуска; разложение — раздел 6.", "mln")
add(OC_ROWS, "O5.6", S, "МО (без «Содержания военнослужащих»)", "11.1–13.0 с 11.8 против итога формы T5 (с косвенным наймом)",
    sum(TOT.values()), UM, SRC_DR, T5k, UM, op8_src("T", "T5", "k_comp_benefits"), "totk", "Ф/Ош/М",
    "Вне допуска; кроме причин O5.5, T5 включает косвенный найм (964,8 млн долл.), который в классах 11–13 Приложения не "
    "отражается (допущение: оплата косвенного найма идёт по строке 0901 формы OP-32, т. е. вне классов 11–13).", "mln")
add(OC_ROWS, "O5.7", S, "МО (без «Содержания военнослужащих»)", "11.8 (прямые + возмездные)", TOT["11.8"], UM, SRC_DR, None, UM,
    "методика, п. 3.4", "none", "М", f"В том числе прямые {DIR['11.8']}, возмездные {REI['11.8']} млн долл.", "mln", status="справочно")

# ============================================================================= 6. РАЗЛОЖЕНИЕ (оценки)
S = "6. Разложение расхождения (оценка, с допущениями)"
# E1: оплата служащих 2001 счетов, финансируемых ассигнованиями, по ставке прямых классов того же счёта
n_T3 = T3["k_comp_benefits"] / T3["c_fte"] * 1000          # тыс. долл. на 1 FTE
str_T3 = {"11.1": T3["d_basic"] / T3["k_comp_benefits"], "11.3": 0.0, "11.5": T3["h_variables"] / T3["k_comp_benefits"],
          "12.1": T3["j_benefits"] / T3["k_comp_benefits"], "13.0": 0.0}
E1 = defaultdict(float)
E1_by_acc = {}
for a in NONREV_R:
    f1, f2 = emp(a, "1001"), emp(a, "2001")
    if f1 and cls([a], "direct", CLS_OP8):
        part = {c: f2 * ocv(a, "direct", c) / f1 for c in CLS_OP8}
    else:  # нет прямых классов (MilCon СВ): структура и ставка T3 формы OP-8
        part = {c: f2 * n_T3 / 1000 * str_T3[c] for c in CLS_OP8}
    for c, v in part.items():
        E1[c] += v
    E1_by_acc[a] = sum(part.values())
    assert E1_by_acc[a] <= ocv(a, "reimbursable", "99.0"), (a, E1_by_acc[a])
E1_tot = sum(E1.values())
E1_uniform = fsum(NONREV_R, ("2001",)) * n_T3 / 1000
# E2: оборотный фонд ВМС — классы 2025 г. по ставке 2026 г. на 1 FTE, приведённой к 2025 г. повышением окладов 2026 фин. г.
NW = "097-4930.002"
f25, f26, f27 = emp(NW, "2001", "2025"), emp(NW, "2001", "2026"), emp(NW, "2001", "2027")
E2 = {c: f25 * ocv(NW, "reimbursable", c, "2026") / f26 / (1 + G_FY2026) - ocv(NW, "reimbursable", c, "2025") for c in CLS_OP8}
E2_tot = sum(E2.values())
nw25 = cls([NW], "reimbursable", CLS_OP8, "2025")
E2_low = f25 * n_T3 / 1000 - nw25
E2_high = f25 * cls([NW], "reimbursable", CLS_OP8, "2027") / f27 / (1 + G_FY2026) / (1 + G_FY2027) - nw25

add(OC_ROWS, "O6.1", S, "оценка E1", "оплата служащих 2001 счетов, финансируемых ассигнованиями (по ставке прямых классов счёта)",
    E1_tot, UM, app_src(NONREV_R, "2001 × (классы direct / 1001) по счёту; для 021-2050 — ставка и структура T3 формы OP-8"), None, UM,
    "—", "none", "Ф", "Допущение: стоимость 1 FTE с возмездным финансированием равна стоимости 1 FTE с прямым финансированием того же "
    f"счёта. По счетам: " + "; ".join(f"{ACCOUNTS[a][0]} {r(v, 0)}" for a, v in sorted(E1_by_acc.items(), key=lambda z: -z[1])) +
    f". При единой ставке T3 ({r(n_T3, 1)} тыс. долл.) — {r(E1_uniform, 0)} млн долл. Каждая оценка не превышает 99.0 (возмездные) счёта.",
    "mln", status="оценка")
add(OC_ROWS, "O6.2", S, "оценка E2", "занижение классов 11–13 оборотного фонда ВМС в 2025 г.",
    E2_tot, UM, app_src([NW], "классы reimbursable 2025 и 2026; 2001 2025 и 2026", "oc"), None, UM, "—", "none", "Ош",
    f"Допущение: стоимость 1 FTE в 2025 г. = уровень 2026 г. ({r(cls([NW], 'reimbursable', CLS_OP8, '2026') / f26 * 1000, 1)} тыс. долл., классы без 11.8), "
    f"делённый на 1 + {r(G_FY2026 * 100, 2)} % (повышение окладов в 2026 фин. г.). Диапазон: {r(E2_low, 0)} (ставка T3 формы OP-8) — "
    f"{r(E2_high, 0)} млн долл. (ставка 2027 г.).", "mln", status="оценка")
A_adj = A_tot + E1_tot + E2_tot
add(OC_ROWS, "O6.3", S, "МО: всего", "классы 11.1+11.3+11.5+12.1+13.0 + E1 + E2 против k(T3) + выплаты бывшим служащим",
    A_adj, UM, "O5.5 + O6.1 + O6.2", T3["k_comp_benefits"] + BFPk, UM, op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—",
    "После учёта двух выявленных причин расхождение — в пределах допуска; остаток включает разницу учёта (Приложение — "
    "обязательства по счетам, OP-8 — данные кадрового учёта) и неточность оценок E1, E2.", "mln")
add(OC_ROWS, "O6.4", S, "МО: всего (чувствительность)", "то же при E1 по единой ставке T3 и E2 по нижней границе",
    A_tot + E1_uniform + E2_low, UM, "O5.5 + E1(ставка T3) + E2(нижняя граница)", T3["k_comp_benefits"] + BFPk, UM,
    op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—", "Нижняя оценка.", "mln")
add(OC_ROWS, "O6.5", S, "МО: всего (чувствительность)", "то же при E2 по верхней границе",
    A_tot + E1_tot + E2_high, UM, "O5.5 + E1 + E2(верхняя граница)", T3["k_comp_benefits"] + BFPk, UM,
    op8_src("T", "T3", "k_comp_benefits") + " + row=BFP", "totk", "—", "Верхняя оценка.", "mln")
# по столбцам d, h, i, j
adj = {c: TOT[c] + E1[c] + E2[c] for c in CLS_OP8}
for rid, ind, a, b, col in [
    ("O6.6", "11.1+11.3 (+E1+E2) против d", adj["11.1"] + adj["11.3"], T3["d_basic"], "d_basic"),
    ("O6.7", "11.5 (+E1+E2) против h", adj["11.5"], T3["h_variables"], "h_variables"),
    ("O6.8", "11.1+11.3+11.5 (+E1+E2) против i", adj["11.1"] + adj["11.3"] + adj["11.5"], T3["i_comp_oc11"], "i_comp_oc11"),
    ("O6.9", "12.1 (+E1+E2) против j", adj["12.1"], T3["j_benefits"], "j_benefits"),
]:
    add(OC_ROWS, rid, S, "МО: всего, по столбцам", ind, a, UM, "O5.x + E1 + E2 по классам", b, UM, op8_src("T", "T3", col), "totk",
        "—", "", "mln")
OC_ROWS[-3]["пояснение"] = ("Без оценок 11.5 Приложения на 9 % ниже h (O5.2); после E1, E2 — близко к h. Структурные отклонения "
                            "взаимно погашаются: часть счетов ВВС не выделяет 11.5 (A10), у оборотного фонда ВВС 11.5 завышены (A09).")
OC_ROWS[-3]["код"] = "М" if OC_ROWS[-3]["статус"] == "вне допуска" else "—"
# Возмездное направление
A_R_adj = R_cls + deca_d + E1_tot + E2_tot
add(OC_ROWS, "O6.10", S, "возмездное направление", "классы фондов (возмездные) + Агентство продовольственных магазинов + E1 + E2 против k граждан США, Reimbursable (T1)",
    A_R_adj, UM, "O4.1 + классы 097-4930.004 (direct) + O6.1 + O6.2", kR, UM, op8_src("R", "T1", "k_comp_benefits"), "dirk", "—",
    "После корректировок — в допуске. Приложение включает и иностранных граждан прямого найма с возмездным финансированием "
    "(в k(T1, R) их нет).", "mln")
add(OC_ROWS, "O6.10a", S, "возмездное направление (чувствительность)", "то же при E1 по единой ставке T3 и E2 по нижней границе",
    R_cls + deca_d + E1_uniform + E2_low, UM, "O4.1 + 097-4930.004 + E1(ставка T3) + E2(нижняя граница)", kR, UM,
    op8_src("R", "T1", "k_comp_benefits"), "dirk", "Ф/Ош",
    "Нижняя оценка; близость O6.10 к B отчасти случайна — точность разложения ограничена диапазоном оценки E2.", "mln")
add(OC_ROWS, "O6.10b", S, "возмездное направление (чувствительность)", "то же при E2 по верхней границе",
    R_cls + deca_d + E1_tot + E2_high, UM, "O4.1 + 097-4930.004 + E1 + E2(верхняя граница)", kR, UM,
    op8_src("R", "T1", "k_comp_benefits"), "dirk", "—", "Верхняя оценка.", "mln")
add(OC_ROWS, "O6.11", S, "прямое направление", "прямые классы без Агентства продовольственных магазинов против k граждан США, Direct (T1)",
    A_d - deca_d, UM, "O1.5", kD, UM, op8_src("D", "T1", "k_comp_benefits"), "dirk", "—",
    "Парная к O6.10 проверка: при отнесении агентства к возмездному финансированию обе стороны сходятся.", "mln")

# ============================================================================= АНОМАЛИИ
AN = []


def anomaly(aid, typ, accs, years, line, block, values, desc, evidence, effect, code, action, pages=None):
    if pages is None:
        pp = []
        for a in accs:
            ps = sorted({(v[1], v[2]) for y in ("2025", "2026", "2027") for v in list(EMP[y].get(a, {}).values()) + list(OC[y].get(a, {}).values())})
            pp += ps
        pages = sorted(set(pp))
    AN.append({
        "id": aid, "тип": typ, "счёт": "; ".join(accs), "наименование_счёта": "; ".join(TITLE[a] for a in accs),
        "годы": years, "строка_или_класс": line, "блок": block, "значения": values,
        "стр_файла": "; ".join(str(p) for p, _ in pages), "печ_стр": "; ".join(str(pp) for _, pp in pages),
        "описание": desc, "проверка_по_данным": evidence, "влияние_на_сверку": effect, "код": code, "рекомендация": action,
    })


nw = {y: (cls([NW], "reimbursable", CLASSES, y), emp(NW, "2001", y)) for y in ("2025", "2026", "2027")}
aw = {y: (cls(["097-4930.001"], "reimbursable", CLASSES, y), emp("097-4930.001", "2001", y)) for y in ("2025", "2026")}
afw = {y: (cls(["097-4930.003"], "reimbursable", CLASSES, y), emp("097-4930.003", "2001", y)) for y in ("2025", "2026")}
rt = lambda t: t[0] / t[1] * 1000
# все строки таблицы оборотного фонда ВМС (полный набор строк Object Classification)
NWL = defaultdict(float)
for x in ALL_ROWS:
    if x["account_code"] == NW and x["schedule"] == "Object Classification":
        NWL[(x["year"], x["block"], x["line"])] += int(x["value"])
other_r = {y: sum(v for (yy, b, l), v in NWL.items() if yy == y and b == "reimbursable" and l not in CLASSES + ("11.9", "99.0"))
           for y in ("2025", "2026", "2027")}
other_lines = sorted({l for (yy, b, l) in NWL if b == "reimbursable" and l not in CLASSES + ("11.9", "99.0")})
lower = sum(1 for l in other_lines if NWL[("2025", "reimbursable", l)] < NWL[("2026", "reimbursable", l)])
anomaly("A01", "неверная классификация (прямые/возмездные; класс)", [NW], "2025", "25.4; 99.0; 11.1–13.0", "direct; reimbursable",
        f"25.4 direct = 99.0 direct = {int(NWL[('2025', 'direct', '25.4')])} / {int(NWL[('2026', 'direct', '25.4')])} / {int(NWL[('2027', 'direct', '25.4')])} млн долл.; "
        f"классы 11–13 reimbursable = {nw['2025'][0]} / {nw['2026'][0]} / {nw['2027'][0]} млн долл.; 2001 = {nw['2025'][1]} / {nw['2026'][1]} / {nw['2027'][1]}; "
        f"99.9 = {int(NWL[('2025', 'total', '99.9')])} / {int(NWL[('2026', 'total', '99.9')])} / {int(NWL[('2027', 'total', '99.9')])}",
        "Все прямые обязательства фонда за 2025 г. отнесены к одной строке «Direct obligations: Operation and maintenance of "
        "facilities» (25.4), которая в 2026–2027 гг. составляет сотни млн долл.; у фонда, работающего на возмещение, это нетипично.",
        f"Классы 11–13 на 1 FTE: {r(rt(nw['2025']), 1)} тыс. долл. (2025) против {r(rt(nw['2026']), 1)} (2026) и {r(rt(nw['2027']), 1)} (2027), "
        f"+{r((rt(nw['2026']) / rt(nw['2025']) - 1) * 100, 1)} % за год; у оборотных фондов СВ и ВВС за тот же год "
        f"{r((rt(aw['2026']) / rt(aw['2025']) - 1) * 100, 1)} % и {r((rt(afw['2026']) / rt(afw['2025']) - 1) * 100, 1)} %. "
        f"Прочие возмездные классы (21.0–32.0) — {int(other_r['2025'])} (2025) против {int(other_r['2026'])} (2026), ниже в {lower} из "
        f"{len(other_lines)} строк, тогда как итог 99.9 в 2025 г. больше 2026 г. на {int(NWL[('2025', 'total', '99.9')] - NWL[('2026', 'total', '99.9')])}: "
        "13 718 содержат расходы разных классов, в том числе оплату труда.",
        f"Классы 11–13 фонда в 2025 г. занижены на ≈ {r(E2_tot, 0)} млн долл. (диапазон {r(E2_low, 0)}–{r(E2_high, 0)}), "
        "что объясняет часть расхождения возмездного направления (O4.1, O6.2).", "Ош",
        "Для факта 2025 г. брать оплату труда фонда из USAspending.gov (File B) или из бюджетных обоснований оборотного фонда ВМС "
        "(раздел «Персонал», Fund-14); в Приложении — только численность.")
anomaly("A02", "перестановка прямой/возмездной численности", [DeCA], "2025–2027", "1001; 2001; 11.1–13.0", "direct; reimbursable",
        f"2001 = {emp(DeCA, '2001')} / {emp(DeCA, '2001', '2026')} / {emp(DeCA, '2001', '2027')}; 1001 = {emp(DeCA, '1001')} / "
        f"{emp(DeCA, '1001', '2026')} / {emp(DeCA, '1001', '2027')}; классы 11–13 direct = {cls([DeCA], 'direct')} / "
        f"{cls([DeCA], 'direct', CLASSES, '2026')} / {cls([DeCA], 'direct', CLASSES, '2027')} млн долл.",
        "Численность 2025–2026 гг. показана как возмездная (2001), 2027 г. — как прямая (1001), а оплата труда во все годы — "
        "в прямых обязательствах; возмездные классы 11–13 отсутствуют.",
        f"Классы 11–13 / FTE = {r(cls([DeCA], 'direct') / emp(DeCA, '2001') * 1000, 1)} тыс. долл. (2025) — согласуется с неполными ставками "
        "агентства (11.3/11.1 = " + r(ocv(DeCA, 'direct', '11.3') / ocv(DeCA, 'direct', '11.1') * 100, 1) + " %), т. е. классы и численность "
        "относятся к одним служащим, но к разным направлениям финансирования.",
        f"Смещает сравнение прямого и возмездного направлений на {deca_d} млн долл. и {emp(DeCA, '2001')} FTE (O1.4–O1.5, O6.10–O6.11).",
        "Ф/Ош", "Сравнивать с формой OP-8 Агентства (бюджетные обоснования оборотного фонда общеминистерских организаций); в сверке "
        "показывать оба варианта.")
anomaly("A03", "постоянное значение (факт = оценка = запрос)", ["097-0100"], "2025–2027", "3001", "allocation",
        f"3001 = {emp('097-0100', '3001')} / {emp('097-0100', '3001', '2026')} / {emp('097-0100', '3001', '2027')}",
        "Численность счёта-распределения одинакова в факте 2025 г., оценке 2026 г. и запросе 2027 г.; блока Allocation Account "
        "в Object Classification нет ни у одного счёта главы — оплата этих служащих по классам не показана.",
        f"1001+2001 = T3 − {int(T3c) - F12}: без 3001 Приложение совпадает с прямым наймом формы OP-8, с 3001 — превышает на {F3001 + F12 - int(T3c)} "
        "(F1.2–F1.3); значит, 3001 в форму OP-8 не входит.", "+3868 FTE к итогу Приложения (+0,5 % к T3).", "М",
        "Исключать 3001 при сверке с формой OP-8 и при расчёте стоимости содержания на 1 FTE (классов для 3001 нет); выяснить "
        "получателя распределения по обоснованиям «БП и МТО» общеминистерских организаций.")
consts = [(a, l) for a in ES_ACCS for l in ("1001", "2001") if emp(a, l) and emp(a, l) == emp(a, l, "2026") and a != "097-0100"]
anomaly("A04", "постоянное значение (факт 2025 = оценка 2026)", [a for a, _ in consts], "2025–2026",
        "; ".join(f"{a}: {l}" for a, l in consts), "—",
        "; ".join(f"{a} {l} = {emp(a, l)} / {emp(a, l, '2026')} / {emp(a, l, '2027')}" for a, l in consts),
        "Фактическая численность 2025 г. совпадает с оценкой 2026 г. до человека — признак переноса оценки в факт (или факта в оценку).",
        "Для крупных фондов (097-4932 — 4315, 097-4950 — 1634) совпадение маловероятно; у жилищного обеспечения ВВС совпадает и "
        "класс 12.1 (18 млн долл.).", f"Итого {sum(emp(a, l) for a, l in consts)} FTE с сомнительным статусом «факт».", "Ош?",
        "Проверить по формам OP-8 / разделам «Персонал» фондов и по таблице численности вида ВС обзорного тома.")
ra = "021-2040"
ra25 = emp(ra, "1001") + emp(ra, "2001")
ra26 = emp(ra, "1001", "2026") + emp(ra, "2001", "2026")
anomaly("A05", "перераспределение прямой/возмездной численности", [ra], "2025–2026", "1001; 2001", "—",
        f"1001 = {emp(ra, '1001')} / {emp(ra, '1001', '2026')} / {emp(ra, '1001', '2027')}; 2001 = {emp(ra, '2001')} / "
        f"{emp(ra, '2001', '2026')} / {emp(ra, '2001', '2027')}",
        "Возмездная численность «НИОКР» СВ сокращается за год на " + r((1 - emp(ra, '2001', '2026') / emp(ra, '2001')) * 100, 1) +
        " %, прямая растёт на " + r((emp(ra, '1001', '2026') / emp(ra, '1001') - 1) * 100, 1) + " %; итог 1001+2001 — на "
        + r((1 - ra26 / ra25) * 100, 1) + " %.",
        f"Прямые классы на 1 FTE прямого финансирования: {r(cls([ra], 'direct') / emp(ra, '1001') * 1000, 1)} (2025) и "
        f"{r(cls([ra], 'direct', CLASSES, '2026') / emp(ra, '1001', '2026') * 1000, 1)} тыс. долл. (2026) — классы следуют за 1001, "
        "т. е. это не простая перестановка строк, а изменение отнесения финансирования (или численность 2025 г. классифицирована неверно).",
        "Не влияет на итог 1001+2001; влияет на структуру прямого/возмездного финансирования «НИОКР».", "Ф",
        "Проверить по таблице численности СВ обзорного тома; для «НИОКР» форм OP-8 нет.")
mp = [a for a in MILPERS if ocv(a, "direct", "13.0")]
anomaly("A06", "классы на счетах военнослужащих", mp, "2025–2027", "13.0", "direct",
        "; ".join(f"{a} = {ocv(a, 'direct', '13.0')} / {ocv(a, 'direct', '13.0', '2026')} / {ocv(a, 'direct', '13.0', '2027')}" for a in mp),
        "Класс 13.0 «Выплаты бывшим служащим» есть в счетах «Содержания военнослужащих» ВМС, морской пехоты, ВВС и Космических сил "
        "(раздела Employment Summary нет); у СВ (021-2010) класса 13.0 нет — классификация между видами ВС несопоставима.",
        "Классов 11.1–11.5, 11.8, 12.1 в счетах «Содержания военнослужащих» нет (проверено расчётом); с учётом арифметической проверки "
        "набора (data/appendix/README.md, проверка 1) 11.9 этих счетов = 11.6 + 11.7 (военнослужащие).", f"{MILP13} млн долл. (2025) — исключаются из гражданского персонала.", "М",
        "Исключать статью «Содержание военнослужащих» целиком (как при работе с USAspending.gov).")
anomaly("A07", "классы без численности", ["097-0360"], "2025", "11.8", "direct", f"11.8 = {ocv('097-0360', 'direct', '11.8')} (2025); 0 (2026–2027)",
        "Класс 11.8 у счёта «Закупки ВВТ» без раздела Employment Summary.", "Единственный счёт с классами 11–13 без численности (кроме "
        "«Содержания военнослужащих»).", "22 млн долл. в A_СГС; на сверку с OP-8 не влияет (11.8 вне формы).", "М",
        "Показывать в A_СГС отдельной строкой (группа «Закупки ВВТ»).")
anomaly("A08", "разрыв ряда (только оценка)", ["097-0390"], "2025–2027", "1001; 11.1; 12.1", "direct",
        f"1001 = {emp('097-0390', '1001')} / {emp('097-0390', '1001', '2026')} / {emp('097-0390', '1001', '2027')}; классы = "
        f"{cls(['097-0390'], 'direct')} / {cls(['097-0390'], 'direct', CLASSES, '2026')} / {cls(['097-0390'], 'direct', CLASSES, '2027')}",
        "Численность и классы только в оценке 2026 г.; в факте 2025 г. и запросе 2027 г. — прочерки.",
        "Согласуется с категорией Procurement обзорного тома (0 в 2025 г.).", "На 2025 г. не влияет.", "—", "Учитывать при сверке 2026 г.")
afwc = "097-4930.003"
anomaly("A09", "нетипичная структура классов", [afwc], "2025–2027", "11.1; 11.3; 11.5; 12.1", "reimbursable",
        "11.5/11.1 = " + " / ".join(r(ocv(afwc, 'reimbursable', '11.5', y) / ocv(afwc, 'reimbursable', '11.1', y) * 100, 1) + " %" for y in ("2025", "2026", "2027")) +
        "; 12.1/11.1 = " + " / ".join(r(ocv(afwc, 'reimbursable', '12.1', y) / ocv(afwc, 'reimbursable', '11.1', y) * 100, 1) + " %" for y in ("2025", "2026", "2027")),
        "У оборотного фонда ВВС нет класса 11.3, переменные выплаты — 24,2 % и социальные — 62,9 % от 11.1 (по форме OP-8 МО: "
        f"o = {r(o_op8, 1)} %, p = {r(p_op8, 1)} %); 11.1 на 1 FTE — {r(ocv(afwc, 'reimbursable', '11.1') / emp(afwc, '2001') * 1000, 1)} тыс. долл. "
        f"при среднем окладе по форме OP-8 {r(T1['d_basic'] / T1['c_fte'] * 1000, 1)} тыс. долл.",
        f"Итог классов на 1 FTE правдоподобен ({r(cls([afwc], 'reimbursable') / emp(afwc, '2001') * 1000, 1)} тыс. долл.), искажена структура: "
        "часть окладов, вероятно, отнесена к 11.5 и 12.1.", "На итог k не влияет; искажает сравнение по столбцам d, h, j.", "Ош?",
        "Проверить по форме OP-8 / Fund-14 оборотного фонда ВВС (бюджетные обоснования фонда).")
no115 = [a for a in CIV if emp(a, "1001") > 500 and ocv(a, "direct", "11.1") and not ocv(a, "direct", "11.5")]
no115_all = all(not ocv(a, "direct", c, y) for a in no115 for c in ("11.3", "11.5") for y in ("2025", "2026", "2027"))
anomaly("A10", "нет переменных выплат (11.5) при значительной численности", no115, "2025", "11.5", "direct",
        "; ".join(f"{a}: 1001 = {emp(a, '1001')}, 11.1 = {ocv(a, 'direct', '11.1')}, 11.5 — нет, 12.1/11.1 = {r(ocv(a, 'direct', '12.1') / ocv(a, 'direct', '11.1') * 100, 1)} %" for a in no115),
        "У счетов ВВС («НИОКР» ВВС и Космических сил, жилищное обеспечение ВВС) вся оплата отнесена к 11.1 (нет 11.3 и 11.5), "
        "социальные выплаты 28–37 % от 11.1.", ("Классов 11.3 и 11.5 нет во все три года — систематическая практика классификации, а не опечатка."
        if no115_all else "В 2026–2027 гг. классы 11.3/11.5 у части счетов появляются — проверить."),
        "Занижает 11.5 и завышает 11.1 в сравнении со столбцами d и h формы OP-8 (O2.1, O6.7).", "М",
        "Сравнивать с формой OP-8 по сумме i (класс 11), а не по d и h отдельно.")
anomaly("A11", "особенность формата (не ошибка)", NONREV_R, "2025–2027", "2001; 99.0", "reimbursable",
        f"2001 = {fsum(NONREV_R, ('2001',))} FTE; 99.0 (возмездные) = {R99_nonrev} млн долл.",
        "У счетов, финансируемых ассигнованиями, возмездные обязательства показаны одной строкой 99.0 без классов; оплата "
        "служащих 2001 по классам не видна.", f"Оценка их оплаты — {r(E1_tot, 0)} млн долл. (O6.1).",
        "Главная причина недостачи классов Приложения против формы OP-8 «всего» и «возмездно».", "Ф",
        "Для факта — USAspending.gov (File B), где классы даны и по возмездным обязательствам.")
cover = [a for a in ("017-1205", "057-3300", "097-0500", "097-0765") if a in TITLE]
anomaly("A12", "покрытие: нет Employment Summary", cover, "2025–2027", "—", "—",
        "; ".join(f"{a}: Employment Summary — {'есть' if HAS_ES.get(a) else 'нет'}" for a in cover),
        "У счетов «Строительства военных объектов» ВМС, ВВС, общеминистерских организаций и жилищного обеспечения "
        "общеминистерских организаций раздела численности нет.",
        f"Категории обзорного тома больше Приложения: строительство — на {IH_CAT['MILCON']}, жилищное обеспечение — на {IH_CAT['FH']} чел.",
        "Остатки категорий нельзя однозначно отнести к косвенному найму.", "П",
        "Проверить по таблицам численности видов ВС обзорного тома.",
        pages=[PF_PAGE[a] for a in cover])
odw = "097-0100"
anomaly("A13", "выброс в оценке (не 2025 г.)", [odw], "2026", "12.1", "direct",
        "12.1/(11.1+11.3) = " + " / ".join(r(ocv(odw, 'direct', '12.1', y) / (ocv(odw, 'direct', '11.1', y) + ocv(odw, 'direct', '11.3', y)) * 100, 1) + " %" for y in ("2025", "2026", "2027")),
        "Социальные выплаты «БП и МТО» общеминистерских организаций в оценке 2026 г. — 25,4 % окладов против 39,6 % (факт 2025 г.) и 39,2 % (запрос 2027 г.).",
        "Выброс только в одном году.", "На сверку 2025 г. не влияет; искажает динамику 2025–2027 гг.", "Ош?", "Учесть при анализе динамики.")

# ============================================================================= ЗАПИСЬ
OUT.mkdir(parents=True, exist_ok=True)
COLS = ["id", "раздел", "разрез", "показатель", "A_значение", "A_единица", "A_источник", "B_значение", "B_единица", "B_источник",
        "разница_A_минус_B", "разница_проц", "допуск", "статус", "код", "пояснение", "A_для_текста", "B_для_текста", "разница_для_текста"]
for name, rows in (("appendix_vs_op8_fy2025_fte.csv", FTE_ROWS), ("appendix_vs_op8_fy2025_oc.csv", OC_ROWS)):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
with open(OUT / "anomalies_appendix_fy2027.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(AN[0]))
    w.writeheader()
    w.writerows(AN)

# ============================================================================= СВОДКА В КОНСОЛЬ
print("Сверка Приложения на 2027 фин. г. и формы OP-8 МО, 2025 фин. г. (факт)")
print(f"  FTE: 1001 = {F1001}; 2001 = {F2001}; 3001 = {F3001}; всего = {FALL}")
print(f"  OP-8: T1 = {int(T1c)}; T2 = {int(T2c)}; T3 = {int(T3c)}; T4 = {int(T4c)}; T5 = {int(T5c)}")
for x in FTE_ROWS + OC_ROWS:
    if x["B_значение"] != "" and x["A_значение"] != "" and x["статус"] in ("совпадает", "в допуске", "вне допуска"):
        print(f"  {x['id']:<16} {x['статус']:<12} A = {x['A_для_текста']:<22} B = {x['B_для_текста']:<22} Δ = {x['разница_для_текста']:<28} код {x['код']}")
print(f"  E1 = {r(E1_tot, 1)} (единая ставка {r(E1_uniform, 1)}); E2 = {r(E2_tot, 1)} [{r(E2_low, 1)}; {r(E2_high, 1)}] млн долл.")
st = defaultdict(int)
for x in FTE_ROWS + OC_ROWS:
    st[x["статус"]] += 1
print("  статусы:", dict(st))
print(f"  аномалий: {len(AN)}")
print(f"Записано: {OUT.relative_to(ROOT)}/appendix_vs_op8_fy2025_fte.csv ({len(FTE_ROWS)} строк), "
      f"appendix_vs_op8_fy2025_oc.csv ({len(OC_ROWS)} строк), anomalies_appendix_fy2027.csv ({len(AN)} строк)")
