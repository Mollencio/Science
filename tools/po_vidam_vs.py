"""Гражданские служащие МО США по видам вооружённых сил (ВС): численность (2025 фин. г. — факт, 2026 — оценка,
2027 — запрос), ассигнования на содержание (2025 фин. г. — факт по File B; 2025–2027 — по «Приложению к бюджету»),
удельные показатели. Расчётная таблица для рабочего примера и ежегодной сводной таблицы методики «по видам ВС».

Запуск (из любого каталога; существующий выходной файл не перезаписывается без PO_VIDAM_OVERWRITE=1):
    python3 -I tools/po_vidam_vs.py
Результат: data/reconciliation/po_vidam_vs_fy2025.csv (длинный формат: одна строка — один показатель).

Входные данные (только наборы data/ и сырая выгрузка File B; числа из PDF вручную не переносятся):
  sources/usaspending/raw/fy2025_dod_097/…_1.csv — сырая выгрузка File B МО, 2025 фин. г., период 12 (SHA-256 сверяется
      с data/usaspending/fileb_raw_manifest.csv; каталог в .gitignore — получение: data/usaspending/README.md). Нужна для
      правил множества J по строкам (budget_subfunction, allocation_transfer_agency_identifier_code), разбивки на
      действующие / истекшие TAS и кассовых расходов по классам;
  data/usaspending/fileb_dod_fy2025_classes_by_account_subaccount.csv — классы 11.1–13.0 по счёту × подсчёту (адреса строк;
      контроль: расчёт по сырой выгрузке должен совпасть с ним по каждому подсчёту до 1e-8 млн долл.);
  data/reconciliation/fileb_distribution_fy2025_v1.1.csv — итоги варианта Р (контроль воспроизведения) и состав статей;
  data/reconciliation/fileb_excluded_accounts_fy2025_v1.1.csv — исключённые счета варианта Р (контроль состава);
  data/reconciliation/fileb_expired_tas_fy2025.csv — итоги по истекшим TAS (контроль);
  data/appendix/appendix_fy2027_civilian_by_account.csv — «Приложение к бюджету правительства США на 2027 фин. г.»:
      классы 11.1–13.0 (прямые / возмездные), строки 99.0, 1001, 2001, 3001; data/appendix/appendix_fy2027_accounts.csv;
  data/op8/fte_by_component_fy2025.csv — обзорный том, численность по видам ВС (с косвенным наймом), с. 86 файла;
  data/op8/dod_summary_fy2025.csv — сводная форма OP-8 МО (T1, T3), с. 127 файла;
  data/reconciliation/appendix_vs_op8_fy2025_oc_v1.2.csv — оценки E1 (O6.1) и E2 (O6.2) прежней сверки (контроль);
  docs/knowledge_base_v1.2.md — подразд. 3.4, остатки «обзорный том минус Приложение» по видам ВС (только сравнение).

Отнесение к виду ВС (по организации): код ведомства в символе счёта (agency_identifier_code; в «Приложении» — первые
три цифры account_code): 021 — СВ, 017 — ВМС, 057 — ВВС, 097 — общеминистерские организации (ОМО), прочие (011) — ПР;
исключение — оборотный фонд МО 097-4930: принадлежность по подсчёту (sub_account_code; в «Приложении» — 097-4930.00x):
.001 Army → СВ, .002 Navy → ВМС, .003 Air Force → ВВС, .004 Defense Commissary Agency и .005 Defense-Wide → ОМО.
Прочие фонды 097 (4555, 4931, 4932, 4950) → ОМО. Других подсчетов по видам ВС у счетов 097 в выгрузке нет (проверяется).
Морская пехота (МП) — счета, в названии которых есть «Marine Corps», кроме общих «Navy and Marine Corps» (017-0730, 017-0735,
017-1205, 017-1508 — в ВМС, МП не выделяется); Космические силы (КС) — счета с «Space Force» в названии (057-3021 «Space
Procurement, Air Force» к КС не относится). МП входит в ВМС, КС — в ВВС; МО = СВ + ВМС + ВВС + ОМО + ПР.
Справочно — вариант «строго по коду ведомства» (все подсчета 097-4930 — ОМО), раздел К.

Множество счетов J — вариант Р (docs/methodology/metodika_finansirovaniya_v2.md, разд. 4): 1) budget_subfunction =
«Department of Defense-Military» (подфункция 051); 2) без 22 счетов «Содержания военнослужащих» и взносов в фонд
Medicare-Eligible Retiree Health; 3) без 097-0041 и 097-8335; 4) без строк с allocation_transfer_agency_identifier_code = 069.
Классы K = 11.1, 11.3, 11.5, 11.8, 12.1, 13.0. Статьи бюджета — как в tools/reconcile_fileb.py (ART_ACCOUNTS; проверяется
по столбцу «счета» и итогам fileb_distribution_fy2025_v1.1.csv). В «Приложении» те же правила: код подфункции 051 в коде
идентификации, без счетов «Содержания военнослужащих» (их класс 13.0 — выплаты бывшим военнослужащим), только таблицы
с кодом передачи 0 (законодательные предложения — код 4 — классов 11–13 и численности не имеют; проверяется).

Разделы: А — численность; Б — ассигнования, факт 2025 (File B); В — план по «Приложению» (2025–2027), формула (3)
методики v2 (оценка E1) и поправка E2 оборотного фонда ВМС; Г — удельные показатели 2025; Д — ошибка ВМС по «Содержанию
военнослужащих»; С — счета (адреса строк для перечней); К — контроль; АН — аномалии.

Единицы: суммы — млн долл. (точно — Decimal, 8 знаков; «Приложение» — целые млн долл.); численность — чел. (среднегодовая
численность, FTE); стоимость содержания — тыс. долл. на 1 чел.; доли и изменения — %. Для текста — civcalc.r()
(арифметическое округление): млрд долл. (≥ 1000 млн) или млн долл. с одним знаком; тыс. чел. с одним знаком (< 1000 — чел.);
% с одним знаком. Статус года: 2025 — факт; 2026 — оценка (2026 est.); 2027 — запрос (2027 est. «Приложения» — бюджетный
запрос).
"""
import csv
import hashlib
import importlib.util
import os
import re
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)
r = civcalc.r
D = Decimal
Z = D(0)
MLN = D(1000000)

F_SUB = "data/usaspending/fileb_dod_fy2025_classes_by_account_subaccount.csv"
F_MAN = "data/usaspending/fileb_raw_manifest.csv"
F_DIST = "data/reconciliation/fileb_distribution_fy2025_v1.1.csv"
F_EXCL = "data/reconciliation/fileb_excluded_accounts_fy2025_v1.1.csv"
F_EXP = "data/reconciliation/fileb_expired_tas_fy2025.csv"
F_APP = "data/appendix/appendix_fy2027_civilian_by_account.csv"
F_APPACC = "data/appendix/appendix_fy2027_accounts.csv"
F_CMP = "data/op8/fte_by_component_fy2025.csv"
F_OP8 = "data/op8/dod_summary_fy2025.csv"
F_REC = "data/reconciliation/appendix_vs_op8_fy2025_oc_v1.2.csv"
F_KB = "docs/knowledge_base_v1.2.md"
OUT = "data/reconciliation/po_vidam_vs_fy2025.csv"

CLS = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
CLS5 = ("11.1", "11.3", "11.5", "12.1", "13.0")
YEARS = ("2025", "2026", "2027")
YSTAT = {"2025": "факт", "2026": "оценка", "2027": "запрос"}
SUBF_051 = "Department of Defense-Military"
G = {"2026": D(str(civcalc.fiscal_year_raise(1.0, 2.0))) / 100,      # 1,25 % (повышение окладов в 2026 фин. г.)
     "2027": D(str(civcalc.fiscal_year_raise(0.0, 1.0))) / 100}      # 0,25 %

DOC_FB = "USAspending.gov, File B, 2025 фин. г., период 12 (выгрузка 03.12.2026)"
DOC_APP = "«Приложение к бюджету правительства США на 2027 фин. г.», глава Department of War"
DOC_OVW = "обзорный том «БП и МТО» на 2027 фин. г. (Operation and Maintenance Overview)"

# ----------------------------------------------------------------------------- виды ВС
SVC = ["СВ", "ВМС", "МП", "ВВС", "КС", "ОМО", "ПР", "МО"]
TOP = ["СВ", "ВМС", "ВВС", "ОМО", "ПР"]                      # сумма = МО
TOP_REF = ["СВ", "ВМС", "ВВС", "ОМО"]                       # ссылки «сумма строк» (ПР = 0, строка Б6.ПР)
SVC_LABEL = {"СВ": "СВ (021, с оборотным фондом 097-4930.001)", "ВМС": "ВМС (017, с оборотным фондом 097-4930.002; включая МП)",
             "МП": "в т. ч. МП (счета Marine Corps)", "ВВС": "ВВС (057, с оборотным фондом 097-4930.003; включая КС)",
             "КС": "в т. ч. КС (счета Space Force)", "ОМО": "ОМО (097, кроме 097-4930.001–.003)",
             "ПР": "прочие коды ведомств (011)", "МО": "МО всего"}
OP8_ORG = {"СВ": "Army", "ВМС": "Navy", "ВВС": "Air Force", "ОМО": "Defense-Wide", "МО": "DoD"}
FUND_SUB_SVC = {"001": "СВ", "002": "ВМС", "003": "ВВС", "004": "ОМО", "005": "ОМО", "000": "ОМО"}
CODE_SVC = {"021": "СВ", "017": "ВМС", "057": "ВВС", "097": "ОМО"}
SHARED_NMC = {"017-0730", "017-0735", "017-1205", "017-1508"}


def top_svc(unit):
    """unit: '021-2020' или '097-4930.001'."""
    if unit.startswith("097-4930"):
        return FUND_SUB_SVC[unit.split(".")[1] if "." in unit else "000"]
    return CODE_SVC.get(unit[:3], "ПР")


def code_svc(unit):
    """Вариант «строго по коду ведомства» (раздел К)."""
    return CODE_SVC.get(unit[:3], "ПР")


# ----------------------------------------------------------------------------- статьи бюджета (= tools/reconcile_fileb.py)
ART_ACCOUNTS = {
    "OM_ACT": ["021-2020", "017-1804", "017-1106", "057-3400", "057-3410", "097-0100", "097-0104", "021-2099"],
    "OM_RES": ["021-2080", "017-1806", "017-1107", "057-3740", "021-2065", "057-3840"],
    "RDTE": ["021-2040", "017-1319", "057-3600", "057-3620", "097-0400", "097-0460", "097-0402", "097-0403", "097-3007"],
    "DHP": ["097-0130", "097-0146"],   # 097-0146 (Private Sector Care Program) — только в «Приложении» 2027 г.; классов и FTE нет
    "MILCON": ["017-1205", "017-1235", "021-2050", "021-2085", "021-2086", "057-3300", "057-3730", "057-3830",
               "097-0500", "097-0510", "097-0512", "097-0516", "097-0803", "097-0804", "097-5193"],
    "FH": ["017-0730", "017-0735", "021-0720", "021-0725", "057-0740", "057-0745", "097-0765", "097-0834", "097-0836"],
    "FUNDS": ["097-4930", "097-4931", "097-4932", "097-4950", "097-4555", "017-4557"],
}
MILPERS = ["021-2010", "021-2060", "021-2070", "017-1453", "017-1405", "017-1105", "017-1108", "057-3500", "057-3510",
           "057-3700", "057-3850", "017-1000", "017-1001", "017-1002", "017-1003", "021-1004", "021-1005", "021-1006",
           "057-1007", "057-1008", "057-1009", "057-1010"]
STEP3 = ["097-0041", "097-8335"]
ART_OF = {a: k for k, v in ART_ACCOUNTS.items() for a in v}
GRP = ["OM_ACT", "OM_RES", "RDTE", "DHP", "MILCON", "FH", "OTHER", "FUNDS"]
GRP_LABEL = {"OM_ACT": "«БП и МТО» регулярных сил и ОМО", "OM_RES": "«БП и МТО» резервов и Национальной гвардии",
             "RDTE": "«НИОКР»", "DHP": "«Программа здравоохранения МО»", "MILCON": "«Строительство военных объектов»",
             "FH": "«Жилищное обеспечение»", "MCFH": "строительство и жилищное обеспечение (MILCON + FH)",
             "OTHER": "прочие («Закупки ВВТ», Генеральный инспектор, фонд развития кадров закупок и др.)",
             "FUNDS": "оборотные и управленческие фонды", "NOFUNDS": "итого без фондов", "ALL": "всего (с фондами)"}


def art(unit):
    return ART_OF.get(unit.split(".")[0], "OTHER")


# ============================================================================= утилиты
def p(path):
    return ROOT / path


def read_csv(path):
    out = []
    with open(p(path), encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        for row in rd:
            row["_line"] = rd.line_num
            out.append(row)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def exact(v, places=8):
    if v is None:
        return ""
    v = D(v)
    if v == v.to_integral_value():
        return str(int(v))
    return format(v.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP), "f")


def t_money(v):
    v = D(v)
    return f"{r(v / 1000, 1)} млрд долл." if abs(v) >= 1000 else f"{r(v, 1)} млн долл."


def t_fte(v):
    v = D(v)
    return f"{r(v / 1000, 1)} тыс. чел." if abs(v) >= 1000 else f"{r(v, 0)} чел."


def t_pct(v):
    return f"{r(v, 1)} %"


def t_rate(v):
    return f"{r(v, 1)} тыс. долл."


TXT = {"млн долл.": t_money, "чел.": t_fte, "%": t_pct, "тыс. долл. на 1 чел.": t_rate, "п. п.": lambda v: f"{r(v, 1)} п. п.",
       "долл. на 1 чел.": lambda v: f"{r(D(v) / 1000, 1)} тыс. долл.", "строк": lambda v: str(v), "счетов": lambda v: str(v)}
PLACES = {"млн долл.": 8, "чел.": 0, "%": 6, "тыс. долл. на 1 чел.": 6, "п. п.": 6, "долл. на 1 чел.": 0, "строк": 0, "счетов": 0}

ROWS = []
IDS = set()


def add(rid, section, ind, svc, year, value, unit, formula, source, accounts="", note="", ystat=None):
    # ПР (011): все счета вне подфункции 051 — в таблицу только итоги (А2.ПР.<год>.T, Б1.ПР.*, Б6.ПР)
    if svc == "ПР" and not rid.startswith(("А2.ПР.", "Б1.ПР.", "Б6.")):
        return
    assert rid not in IDS, rid
    IDS.add(rid)
    ROWS.append({
        "id": rid, "раздел": section, "показатель": ind, "вид_ВС": SVC_LABEL.get(svc, svc), "год": year,
        "статус_года": ystat if ystat is not None else YSTAT.get(year, ""),
        "значение_точно": exact(value, PLACES.get(unit, 8)) if value is not None else "",
        "единица": unit, "для_текста": TXT[unit](value) if value is not None else "нет данных",
        "формула": formula, "источник": source, "счета": accounts, "примечание": note,
    })


def pct(a, b):
    return (D(a) / D(b) * 100) if b else None


def chg(a1, a0):
    return (D(a1) / D(a0) - 1) * 100 if a0 else None


# ============================================================================= 1. File B: сырая выгрузка и множество J
MAN = {x["file"]: x for x in read_csv(F_MAN)}
RAW = next(f for f in MAN if "fy2025_dod_097" in f and f.endswith(".csv"))
if not p(RAW).exists():
    sys.exit(f"Нет сырого файла {RAW} (каталог в .gitignore). Получение — data/usaspending/README.md, раздел «Как получено».")
if sha256(p(RAW)) != MAN[RAW]["sha256"]:
    sys.exit(f"SHA-256 {RAW} не совпадает с {F_MAN}")
RAW_SHORT = f"{RAW} (SHA-256 {MAN[RAW]['sha256'][:12]}…)"


def new_acc():
    return {fs: {c: {"obl": Z, "out": Z, "obl_cur": Z, "obl_exp": Z, "out_cur": Z, "out_exp": Z} for c in CLS} for fs in ("D", "R")}


FB = defaultdict(new_acc)          # единица (счёт или 097-4930.00x) → включённые в J
FB_SUBKEY = defaultdict(new_acc)   # (счёт, подсчёт) → включённые в J (для сверки с набором по подсчетам)
EXC = defaultdict(new_acc)         # (единица, шаг) → исключённые
NAMES = defaultdict(set)
FUNC = {}
SUBS_097 = defaultdict(set)
n_raw = n_cls = 0
with open(p(RAW), encoding="utf-8", newline="") as f:
    rd = csv.DictReader(f)
    for x in rd:
        n_raw += 1
        fa, sb = x["federal_account_symbol"], x["sub_account_code"]
        NAMES[fa].add(x["federal_account_name"])
        fn = (x["budget_function"], x["budget_subfunction"])
        assert FUNC.setdefault(fa, fn) == fn, (fa, fn)
        if fa.startswith("097-") and sb != "000":
            SUBS_097[fa].add(sb)
        oc = x["object_class_code"]
        if oc not in CLS:
            continue
        n_cls += 1
        fs = x["direct_or_reimbursable_funding_source"]
        assert fs in ("D", "R"), (rd.line_num, fs)
        assert x["agency_identifier_code"] == fa[:3] and x["main_account_code"] == fa[4:], (rd.line_num, fa)
        unit = f"{fa}.{sb}" if fa == "097-4930" else fa
        if x["budget_subfunction"] != SUBF_051:
            step = "Ш1"
        elif fa in MILPERS:
            step = "Ш2"
        elif fa in STEP3:
            step = "Ш3"
        elif x["allocation_transfer_agency_identifier_code"] == "069":
            step = "Ш4"
        else:
            step = None
        atype, end = x["availability_type_code"], x["ending_period_of_availability"]
        cur = atype == "X" or (end != "" and int(end) >= 2025)
        assert atype == "X" or end != "", rd.line_num
        obl = D(x["obligations_incurred"] or 0) / MLN
        out = D(x["gross_outlay_amount_FYB_to_period_end"] or 0) / MLN
        targets = [FB[unit], FB_SUBKEY[(fa, sb)]] if step is None else [EXC[(unit, step)]]
        for t in targets:
            cell = t[fs][oc]
            cell["obl"] += obl
            cell["out"] += out
            cell["obl_cur" if cur else "obl_exp"] += obl
            cell["out_cur" if cur else "out_exp"] += out

# подсчета счетов 097 по видам ВС: только 097-4930 (001–005, 000) и подсчета 005 Министерства транспорта
assert {a: s for a, s in SUBS_097.items()} == {"097-4930": {"001", "002", "003", "004", "005"},
                                               "097-0512": {"005"}, "097-0516": {"005"}}, dict(SUBS_097)

# --- сверка с набором по подсчетам (правило 4 по ATA = правило «отчитывается Министерство транспорта» в reconcile_fileb.py)
SUB = [x for x in read_csv(F_SUB) if x["row_type"] == "account_subaccount"]
SUB_LINE = {(x["federal_account_symbol"], x["sub_account_code"]): x["_line"] for x in SUB}
SUB_ROW = {(x["federal_account_symbol"], x["sub_account_code"]): x for x in SUB}
for (fa, sb), x in SUB_ROW.items():
    rep = x["reporting_agency_names"]
    in_j = (FUNC[fa][1] == SUBF_051 and fa not in MILPERS and fa not in STEP3 and rep != "Department of Transportation")
    for fs in ("D", "R"):
        for c in CLS:
            v = D(x[f"oc{c.replace('.', '_')}_{fs}"])
            got = FB_SUBKEY[(fa, sb)][fs][c]["obl"] if (fa, sb) in FB_SUBKEY else Z
            if in_j:
                assert abs(v - got) < D("1e-8"), (fa, sb, fs, c, v, got)
            else:
                assert got == 0, (fa, sb, fs, c, got)

# --- МП и КС по названиям счетов
ALLNAMES = {a: " | ".join(sorted(n)) for a, n in NAMES.items()}
USMC_ALL = sorted(a for a, n in ALLNAMES.items() if "Marine Corps" in n and "Navy and Marine Corps" not in n)
USSF_ALL = sorted(a for a, n in ALLNAMES.items() if "Space Force" in n)
assert sorted(a for a, n in ALLNAMES.items() if "Navy and Marine Corps" in n) == sorted(SHARED_NMC)
USMC = set(USMC_ALL)
USSF = set(USSF_ALL)


def svc_member(unit, s):
    base = unit.split(".")[0]
    if s == "МО":
        return True
    if s == "МП":
        return base in USMC
    if s == "КС":
        return base in USSF
    return top_svc(unit) == s


def agg(units, fs_list=("D", "R"), field="obl", classes=CLS, src=FB):
    return sum((src[u][fs][c][field] for u in units for fs in fs_list for c in classes), Z)


UNITS = sorted(FB)
FUND_UNITS = [u for u in UNITS if art(u) == "FUNDS"]


def units_of(s, scope="ALL", grp=None):
    us = [u for u in UNITS if svc_member(u, s)]
    if scope == "FUNDS":
        us = [u for u in us if art(u) == "FUNDS"]
    elif scope == "NOFUNDS":
        us = [u for u in us if art(u) != "FUNDS"]
    if grp == "MCFH":
        us = [u for u in us if art(u) in ("MILCON", "FH")]
    elif grp:
        us = [u for u in us if art(u) == grp]
    return us


def sub_lines(units):
    ls = []
    for u in units:
        fa, sb = (u.split(".") + [None])[:2]
        for (a, s), ln in SUB_LINE.items():
            if a == fa and (sb is None or s == sb) and (a, s) in FB_SUBKEY:
                ls.append(ln)
    return sorted(set(ls))


def fb_src(units):
    ls = sub_lines(units)
    return f"{F_SUB}, строки {', '.join(map(str, ls))}" if ls else f"{F_SUB} (строк с классами 11.1–13.0 нет)"


def fb_list(units, fs_list=("D", "R"), field="obl"):
    vals = [(u, agg([u], fs_list, field)) for u in units]
    vals = [(u, v) for u, v in vals if v != 0]
    vals.sort(key=lambda z: -abs(z[1]))
    return "; ".join(f"{u} ({r(v, 1)})" for u, v in vals)


# ============================================================================= 2. Воспроизведение варианта Р
DIST = {x["id"]: x for x in read_csv(F_DIST)}
S = "К. Контроль: воспроизведение варианта Р и состава статей"
TOT_DR = agg(UNITS)
TOT_D = agg(UNITS, ("D",))
TOT_R = agg(UNITS, ("R",))
TOT_F = agg(FUND_UNITS)
TOT_NF = TOT_DR - TOT_F
CHECK = [("К.Р.TOTAL.DR", "всего (с фондами), D + R", TOT_DR, "Р.TOTAL.DR", "122894.6"),
         ("К.Р.FUNDS.DR", "оборотные и управленческие фонды, D + R", TOT_F, "Р.FUNDS.DR", "27755.0"),
         ("К.Р.NOFUNDS.DR", "без фондов, D + R", TOT_NF, "Р.NOFUNDS.DR", "95139.6"),
         ("К.Р.TOTAL.D", "всего, прямое (D)", TOT_D, "Р.TOTAL.D", "85719.4"),
         ("К.Р.TOTAL.R", "всего, возмездное (R)", TOT_R, "Р.TOTAL.R", "37175.2")]
REPRO_OK = True
for rid, ind, v, did, expected in CHECK:
    dv = D(DIST[did]["итого_11_1_13_0"])
    ok = (v.quantize(D("1e-8")) == dv) and (v.quantize(D("0.1"), rounding=ROUND_HALF_UP) == D(expected))
    REPRO_OK &= ok
    add(rid, S, f"вариант Р, {ind}: расчёт по сырой выгрузке", "МО", "2025", v, "млн долл.",
        "Σ obligations_incurred строк классов 11.1–13.0 множества J (4 шага) / 10^6",
        f"{RAW_SHORT}; контроль — {F_DIST}, строка {DIST[did]['_line']} ({did} = {DIST[did]['итого_11_1_13_0']})",
        note=("совпадает до 1e-8 млн долл." if ok else f"РАСХОЖДЕНИЕ: {exact(v - dv)}") + f"; ожидалось {expected}")
if not REPRO_OK:
    sys.exit("Итог варианта Р не воспроизведён — см. строки К.Р.* (расчёт остановлен по условию задания)")

# состав статей: Р.<статья>.DR из fileb_distribution — те же суммы
for k in ("OM_ACT", "OM_RES", "RDTE", "DHP", "MILCON", "FH", "OTHER", "FUNDS"):
    v = agg([u for u in UNITS if art(u) == k])
    dv = D(DIST[f"Р.{k}.DR"]["итого_11_1_13_0"])
    assert v.quantize(D("1e-8")) == dv, (k, v, dv)
    accs_dist = re.findall(r"(\d{3}-\d{4}(?:\.\d{3})?) \(", DIST[f"Р.{k}.DR"]["счета"])
    for a in accs_dist:
        assert (k == "FUNDS") if a.startswith("097-4930") else (art(a) == k), (k, a)
for rid, fs in (("К.Р.D", "D"), ("К.Р.R", "R")):
    for k in ("OM_ACT", "OM_RES", "RDTE", "DHP", "MILCON", "FH", "OTHER", "FUNDS"):
        v = agg([u for u in UNITS if art(u) == k], (fs,))
        assert v.quantize(D("1e-8")) == D(DIST[f"Р.{k}.{fs}"]["итого_11_1_13_0"]), (k, fs)
add("К.Р.статьи", S, "суммы по 8 статьям (D, R, D + R) = строки Р.<статья>.* распределения; счета столбца «счета» — в той же статье",
    "МО", "2025", 24, "строк", "сравнение 24 значений (8 статей × D, R, D + R) до 1e-8 млн долл.",
    f"{F_DIST}, строки Р.OM_ACT … Р.FUNDS (D, R, DR)", note="совпадают все 24")

# исключённые единицы = таблица исключённых счетов варианта Р
EXCL = read_csv(F_EXCL)
excl_set = {(x["счёт"], x["подсчёт"]) for x in EXCL if x["исключается_в_варианте_Р"] == "да"}
my_excl = set()
for (fa, sb), x in SUB_ROW.items():
    if not (FUNC[fa][1] == SUBF_051 and fa not in MILPERS and fa not in STEP3 and x["reporting_agency_names"] != "Department of Transportation"):
        my_excl.add((fa, sb))
assert my_excl == excl_set, (my_excl ^ excl_set)
add("К.Р.искл", S, "исключённые единицы (счёт × подсчёт) = таблица исключённых счетов варианта Р", "МО", "2025", len(my_excl), "счетов",
    "правила 1–4 по набору подсчетов против столбца «исключается_в_варианте_Р» = «да»", F_EXCL, note="состав совпадает")

# истекшие TAS — контроль по fileb_expired_tas_fy2025.csv
EXPF = {x["id"]: x for x in read_csv(F_EXP)}
for rid, field, fs in (("Б.J.DR.exp.obl", "obl_exp", ("D", "R")), ("Б.J.DR.cur.obl", "obl_cur", ("D", "R")),
                       ("Б.J.D.exp.obl", "obl_exp", ("D",)), ("Б.J.R.exp.obl", "obl_exp", ("R",)),
                       ("Б.J.DR.exp.out", "out_exp", ("D", "R")), ("Б.J.DR.all.out", "out", ("D", "R"))):
    v = agg(UNITS, fs, field)
    assert v.quantize(D("1e-8")) == D(EXPF[rid]["значение_точно"]), (rid, v, EXPF[rid]["значение_точно"])
add("К.ист", S, "обязательства по действующим / истекшим TAS и кассовые расходы по J совпадают с fileb_expired_tas_fy2025.csv",
    "МО", "2025", 6, "строк", "сравнение 6 итогов до 1e-8 млн долл.",
    f"{F_EXP}, строки " + ", ".join(str(EXPF[k]["_line"]) for k in ("Б.J.DR.exp.obl", "Б.J.DR.cur.obl", "Б.J.D.exp.obl",
                                                                     "Б.J.R.exp.obl", "Б.J.DR.exp.out", "Б.J.DR.all.out")),
    note="совпадают все 6")

# ============================================================================= 3. «Приложение к бюджету»
APPROWS = read_csv(F_APP)
APP = defaultdict(dict)       # (год, счёт) → {(блок, строка): (значение, строка csv, стр. файла, печ. стр.)}
APP_TITLE = {}
for x in APPROWS:
    idc = x["id_code"].split("-")
    tc = idc[-3]
    if tc != "0":
        assert not (x["line"] in CLS + ("1001", "2001", "3001") and D(x["value"]) != 0), x
        continue
    APP[(x["year"], x["account_code"])][(x["block"], x["line"])] = (D(x["value"]), x["_line"], x["page"], x["printed_page"])
    APP_TITLE[x["account_code"]] = (x["account_title"], idc[-1])
APP_ACCS = sorted({a for (_, a) in APP})


def av(a, block, line, y):
    v = APP[(y, a)].get((block, line))
    return v[0] if v else Z


def a_in_j(a):
    """Счёт «Приложения» входит в J: подфункция 051 и не «Содержание военнослужащих» / 097-0041 / 097-8335."""
    return APP_TITLE[a][1] == "051" and a.split(".")[0] not in MILPERS and a not in STEP3


def app_ref(accs, y, keys):
    parts = []
    for a in accs:
        refs = [APP[(y, a)].get(k) for k in keys]
        refs = [v for v in refs if v]
        if not refs:
            continue
        ls = ", ".join(str(v[1]) for v in refs)
        pg = sorted({(int(v[2]), int(v[3])) for v in refs})
        parts.append(f"{a}: стр. {ls} (с. " + "; ".join(f"{a1}/{b1}" for a1, b1 in pg) + ")")
    return f"{F_APP} [{DOC_APP}; с. файла / печ.], год {y}: " + "; ".join(parts) if parts else f"{F_APP}: значений нет"


def fte(a, y, lines=("1001", "2001", "3001")):
    blk = {"1001": "direct", "2001": "reimbursable", "3001": "allocation"}
    return sum((av(a, blk[l], l, y) for l in lines), Z)


FTE_KEYS = {"1001": ("direct", "1001"), "2001": ("reimbursable", "2001"), "3001": ("allocation", "3001")}


def app_units_of(s, grp=None, scope="ALL"):
    us = [a for a in APP_ACCS if a_in_j(a) and svc_member(a, s)]
    if scope == "FUNDS":
        us = [a for a in us if art(a) == "FUNDS"]
    elif scope == "NOFUNDS":
        us = [a for a in us if art(a) != "FUNDS"]
    if grp == "MCFH":
        us = [a for a in us if art(a) in ("MILCON", "FH")]
    elif grp:
        us = [a for a in us if art(a) == grp]
    return us


# FTE у исключаемых счетов «Приложения» нет
for (y, a), d in APP.items():
    if not a_in_j(a):
        assert all(d.get(FTE_KEYS[l], (Z,))[0] == 0 for l in FTE_KEYS), (y, a)

# ============================================================================= А. ЧИСЛЕННОСТЬ
CMP = {(x["dimension"], x["org"]): x for x in read_csv(F_CMP)}
S = "А1. Численность по обзорному тому (с косвенным наймом)"
A1 = {}
for s in SVC:
    if s in OP8_ORG:
        x = CMP[("service", OP8_ORG[s])]
        A1[s] = D(x["c_fte"])
        add(f"А1.{s}", S, "среднегодовая численность гражданского персонала (прямой и косвенный найм), T5", s, "2025", A1[s], "чел.",
            "значение таблицы численности по видам ВС", f"{F_CMP}, строка {x['_line']} (dimension=service, org={OP8_ORG[s]}) "
            f"[{DOC_OVW}, с. {x['file_page']} файла]")
    else:
        add(f"А1.{s}", S, "среднегодовая численность гражданского персонала (прямой и косвенный найм), T5", s, "2025", None, "чел.",
            "—", f"{F_CMP}: вида нет", note="в таблице обзорного тома (с. 86) только СВ, ВМС, ВВС, ОМО; МП и КС не выделены")
assert sum(A1[s] for s in ("СВ", "ВМС", "ВВС", "ОМО")) == A1["МО"]

S = "А2. Численность по «Приложению к бюджету» (прямой найм; 3001 — распределительный счёт)"
A2 = defaultdict(dict)
for s in SVC:
    for y in YEARS:
        accs = app_units_of(s)
        for l in ("1001", "2001", "3001"):
            v = sum((fte(a, y, (l,)) for a in accs), Z)
            A2[(s, y)][l] = v
        A2[(s, y)]["T12"] = A2[(s, y)]["1001"] + A2[(s, y)]["2001"]
        A2[(s, y)]["T"] = A2[(s, y)]["T12"] + A2[(s, y)]["3001"]
        for g in GRP + ["MCFH"]:
            A2[(s, y)][g] = sum((fte(a, y) for a in app_units_of(s, g)), Z)
        A2[(s, y)]["NOFUNDS"] = A2[(s, y)]["T"] - A2[(s, y)]["FUNDS"]
# сумма видов ВС = МО
for y in YEARS:
    for k in ("1001", "2001", "3001", "T", "FUNDS"):
        assert sum(A2[(s, y)][k] for s in TOP) == A2[("МО", y)][k], (y, k)
    assert sum(A2[("МО", y)][g] for g in GRP) == A2[("МО", y)]["T"]


def fte_list(accs, y, lines):
    vals = [(a, sum((fte(a, y, (l,)) for l in lines), Z)) for a in accs]
    vals = [(a, v) for a, v in vals if v]
    vals.sort(key=lambda z: -z[1])
    return "; ".join(f"{a} ({r(v, 0)})" for a, v in vals)


for s in SVC:
    if s == "ПР":   # в «Приложении» счетов с кодом 011 нет: одна строка итога (контроль суммы видов ВС)
        for y in YEARS:
            add(f"А2.ПР.{y}.T", S, "итого 1001 + 2001 + 3001", s, y, A2[(s, y)]["T"], "чел.", "Σ по счетам с кодом ведомства 011",
                f"{F_APP}: счетов 011 нет", note="0 — в главе Department of War «Приложения» счетов 011 нет")
        continue
    for y in YEARS:
        accs = app_units_of(s)
        for l, ind in (("1001", "строка 1001 — прямое финансирование"), ("2001", "строка 2001 — возмездное финансирование"),
                       ("3001", "строка 3001 — распределительный счёт (Allocation Account)")):
            if s == "МО":
                src = "сумма строк " + ", ".join(f"А2.{t}.{y}.{l}" for t in TOP_REF)
            else:
                src = app_ref(accs, y, [FTE_KEYS[l]])
            add(f"А2.{s}.{y}.{l}", S, ind, s, y, A2[(s, y)][l], "чел.", f"Σ строки {l} по счетам вида ВС", src,
                fte_list(accs, y, (l,)))
        add(f"А2.{s}.{y}.T12", S, "1001 + 2001 (прямой найм: граждане США и иностранные граждане)", s, y, A2[(s, y)]["T12"], "чел.",
            f"А2.{s}.{y}.1001 + А2.{s}.{y}.2001", f"строки А2.{s}.{y}.1001, А2.{s}.{y}.2001")
        add(f"А2.{s}.{y}.T", S, "итого 1001 + 2001 + 3001", s, y, A2[(s, y)]["T"], "чел.",
            f"А2.{s}.{y}.T12 + А2.{s}.{y}.3001", f"строки А2.{s}.{y}.T12, А2.{s}.{y}.3001")
        for g in GRP + ["MCFH"]:
            gaccs = app_units_of(s, g)
            add(f"А2.{s}.{y}.{g}", S, f"итого 1001 + 2001 + 3001: {GRP_LABEL[g]}", s, y, A2[(s, y)][g], "чел.",
                "Σ (1001 + 2001 + 3001) по счетам статьи" + (" (MILCON + FH)" if g == "MCFH" else ""),
                ("сумма строк " + ", ".join(f"А2.{t}.{y}.{g}" for t in TOP_REF)) if s == "МО" else
                app_ref(gaccs, y, list(FTE_KEYS.values())), fte_list(gaccs, y, ("1001", "2001", "3001")),
                note=("в т. ч. оборотные фонды" if g == "FUNDS" else ""))
        add(f"А2.{s}.{y}.NOFUNDS", S, "итого 1001 + 2001 + 3001 без оборотных и управленческих фондов", s, y,
            A2[(s, y)]["NOFUNDS"], "чел.", f"А2.{s}.{y}.T − А2.{s}.{y}.FUNDS", f"строки А2.{s}.{y}.T, А2.{s}.{y}.FUNDS")

S = "А3. Обзорный том минус «Приложение» (2025): оценка косвенного найма по видам ВС"
KB_TEXT = (p(F_KB)).read_text(encoding="utf-8").replace("\xa0", " ").splitlines()
KB_PAT = "Остатки по видам ВС (СВ — 9673, ВМС — 12 149, ВВС — 3784, общеминистерские организации — 2803 чел.; всего 28 409"
KB_LINE = next(i for i, s_ in enumerate(KB_TEXT, start=1) if KB_PAT in s_)
KB = {"СВ": D(9673), "ВМС": D(12149), "ВВС": D(3784), "ОМО": D(2803), "МО": D(28409)}
A3 = {}
for s in ("СВ", "ВМС", "ВВС", "ОМО", "МО"):
    A3[s] = A1[s] - A2[(s, "2025")]["T12"]
    add(f"А3.{s}", S, "обзорный том (с косвенным наймом) − (1001 + 2001) «Приложения»: неявный косвенный найм", s, "2025", A3[s],
        "чел.", f"А1.{s} − А2.{s}.2025.T12", f"строки А1.{s}, А2.{s}.2025.T12")
    add(f"А3.{s}.KB", S, "то же по сводке знаний v1.2 (подразд. 3.4)", s, "2025", KB[s], "чел.", "значение из текста",
        f"{F_KB}, строка {KB_LINE}")
    add(f"А3.{s}.d", S, "расчёт минус сводка знаний", s, "2025", A3[s] - KB[s], "чел.", f"А3.{s} − А3.{s}.KB",
        f"строки А3.{s}, А3.{s}.KB", note="совпадает" if A3[s] == KB[s] else "РАСХОЖДЕНИЕ")
    add(f"А3.{s}.pct", S, "неявный косвенный найм, % от численности обзорного тома", s, "2025", pct(A3[s], A1[s]), "%",
        f"А3.{s} / А1.{s} × 100", f"строки А3.{s}, А1.{s}")
    add(f"А3.{s}.d3001", S, "обзорный том − (1001 + 2001 + 3001) «Приложения»", s, "2025", A1[s] - A2[(s, "2025")]["T"], "чел.",
        f"А1.{s} − А2.{s}.2025.T", f"строки А1.{s}, А2.{s}.2025.T",
        note="3001 (3868, только 097-0100) в форму OP-8 не входит" if s in ("ОМО", "МО") else "")
T4 = {x["row"]: x for x in read_csv(F_OP8) if x["funding"] == "T"}
add("А3.МО.T4", S, "косвенный найм по форме OP-8 (T4) для сравнения с А3.МО", "МО", "2025", D(T4["T4"]["c_fte"]), "чел.",
    "значение формы", f"{F_OP8}, строка {T4['T4']['_line']} (T4, c_fte) [{DOC_OVW}, с. 127 файла]",
    note=f"А3.МО − T4 = {A3['МО'] - D(T4['T4']['c_fte'])} чел. (остаток прямого найма T3 − (1001 + 2001))")

S = "А4. Доли видов ВС в численности МО"
for s in SVC:
    if s == "МО":
        continue
    if s in A1:
        add(f"А4.{s}.ОТ", S, "доля в численности МО по обзорному тому (с косвенным наймом)", s, "2025", pct(A1[s], A1["МО"]), "%",
            f"А1.{s} / А1.МО × 100", f"строки А1.{s}, А1.МО")
    for y in YEARS:
        add(f"А4.{s}.{y}.T", S, "доля в численности МО по «Приложению» (1001 + 2001 + 3001)", s, y,
            pct(A2[(s, y)]["T"], A2[("МО", y)]["T"]), "%", f"А2.{s}.{y}.T / А2.МО.{y}.T × 100", f"строки А2.{s}.{y}.T, А2.МО.{y}.T")
        add(f"А4.{s}.{y}.T12", S, "доля в численности МО по «Приложению» (1001 + 2001, прямой найм)", s, y,
            pct(A2[(s, y)]["T12"], A2[("МО", y)]["T12"]), "%", f"А2.{s}.{y}.T12 / А2.МО.{y}.T12 × 100",
            f"строки А2.{s}.{y}.T12, А2.МО.{y}.T12")
for y in YEARS:
    sm = sum(pct(A2[(s, y)]["T"], A2[("МО", y)]["T"]) for s in TOP)
    add(f"А4.сумма.{y}", S, "сумма долей СВ, ВМС, ВВС, ОМО, ПР (контроль = 100)", "МО", y, sm, "%", "Σ А4.<вид>.<год>.T",
        "строки А4.*", note="контроль")
sm = sum(pct(A1[s], A1["МО"]) for s in ("СВ", "ВМС", "ВВС", "ОМО"))
add("А4.сумма.ОТ", S, "сумма долей по обзорному тому (контроль = 100)", "МО", "2025", sm, "%", "Σ А4.<вид>.ОТ", "строки А4.*.ОТ",
    note="контроль")

S = "А5. Изменение численности по «Приложению», %"
for s in SVC:
    for y1, y0 in (("2026", "2025"), ("2027", "2026")):
        add(f"А5.{s}.{y1}_{y0}", S, f"изменение 1001 + 2001 + 3001, {y1} к {y0}", s, f"{y1}/{y0}",
            chg(A2[(s, y1)]["T"], A2[(s, y0)]["T"]), "%", f"(А2.{s}.{y1}.T / А2.{s}.{y0}.T − 1) × 100",
            f"строки А2.{s}.{y1}.T, А2.{s}.{y0}.T", ystat=f"{YSTAT[y1]} к {YSTAT[y0]}")
        add(f"А5.{s}.{y1}_{y0}.abs", S, f"изменение 1001 + 2001 + 3001, {y1} − {y0}", s, f"{y1}/{y0}",
            A2[(s, y1)]["T"] - A2[(s, y0)]["T"], "чел.", f"А2.{s}.{y1}.T − А2.{s}.{y0}.T",
            f"строки А2.{s}.{y1}.T, А2.{s}.{y0}.T", ystat=f"{YSTAT[y1]} к {YSTAT[y0]}")

# ============================================================================= Б. АССИГНОВАНИЯ, ФАКТ 2025 (File B)
S = "Б1. Обязательства по классам 11.1–13.0 (File B, вариант Р)"
FSL = {"D": ("D",), "R": ("R",), "DR": ("D", "R")}
FSN = {"D": "прямые (D)", "R": "возмездные (R)", "DR": "D + R"}
SCN = {"ALL": "всего (с фондами)", "FUNDS": "в т. ч. оборотные и управленческие фонды", "NOFUNDS": "без фондов"}
B1 = {}
for s in SVC:
    for sc in ("ALL", "FUNDS", "NOFUNDS"):
        us = units_of(s, sc)
        for fs in ("DR", "D", "R"):
            v = agg(us, FSL[fs])
            B1[(s, sc, fs)] = v
            src = ("сумма строк " + ", ".join(f"Б1.{t}.{sc}.{fs}" for t in TOP_REF)) if s == "МО" else fb_src(us)
            add(f"Б1.{s}.{sc}.{fs}", S, f"обязательства, классы 11.1–13.0, {SCN[sc]}, {FSN[fs]}", s, "2025", v, "млн долл.",
                "Σ oc<класс>_<D/R> по единицам вида ВС (счёт; 097-4930 — подсчёт)", src + f"; правила J — {RAW_SHORT}",
                fb_list(us, FSL[fs]))
# контроль Б6
S6 = "Б6. Контроль: сумма видов ВС = итог МО"
for sc in ("ALL", "FUNDS", "NOFUNDS"):
    for fs in ("DR", "D", "R"):
        sm = sum(B1[(t, sc, fs)] for t in TOP)
        assert sm == B1[("МО", sc, fs)]
        add(f"Б6.{sc}.{fs}", S6, f"Σ видов ВС − МО: {SCN[sc]}, {FSN[fs]}", "МО", "2025", sm - B1[("МО", sc, fs)], "млн долл.",
            "Σ Б1.<СВ, ВМС, ВВС, ОМО, ПР> − Б1.МО", "строки Б1.*", note="0 — сходится")
assert B1[("МО", "ALL", "DR")].quantize(D("1e-8")) == D(DIST["Р.TOTAL.DR"]["итого_11_1_13_0"])
add("Б6.ПР", S6, "прочие коды (011) в J", "ПР", "2025", B1[("ПР", "ALL", "DR")], "млн долл.", "Σ по счетам 011 в J",
    fb_src(units_of("ПР")), note="все счета 011 вне подфункции 051 (шаг 1); в J ничего не остаётся")
add("Б6.МП_КС", S6, "МП и КС входят в ВМС и ВВС (контроль: МП ≤ ВМС, КС ≤ ВВС)", "МО", "2025",
    B1[("МП", "ALL", "DR")] + B1[("КС", "ALL", "DR")], "млн долл.", "Б1.МП.ALL.DR + Б1.КС.ALL.DR", "строки Б1.МП.*, Б1.КС.*")

S = "Б2. Обязательства по статьям бюджета (File B, вариант Р)"
B2 = {}
for s in SVC:
    for g in GRP + ["MCFH"]:
        us = units_of(s, "ALL", g)
        for fs in ("DR", "D", "R"):
            v = agg(us, FSL[fs])
            B2[(s, g, fs)] = v
            add(f"Б2.{s}.{g}.{fs}", S, f"{GRP_LABEL[g]}, {FSN[fs]}", s, "2025", v, "млн долл.", "Σ по счетам статьи вида ВС",
                ("сумма строк " + ", ".join(f"Б2.{t}.{g}.{fs}" for t in TOP_REF)) if s == "МО" else fb_src(us), fb_list(us, FSL[fs]))
    assert sum(B2[(s, g, "DR")] for g in GRP) == B1[(s, "ALL", "DR")]

S = "Б3. Обязательства по классам (File B, вариант Р), D + R"
for s in SVC:
    for sc in ("ALL", "NOFUNDS"):
        us = units_of(s, sc)
        for c in CLS:
            v = agg(us, ("D", "R"), classes=(c,))
            add(f"Б3.{s}.{c}.{sc}", S, f"класс {c}, {SCN[sc]}", s, "2025", v, "млн долл.", f"Σ oc{c.replace('.', '_')}_D + _R",
                ("сумма строк " + ", ".join(f"Б3.{t}.{c}.{sc}" for t in TOP_REF)) if s == "МО" else fb_src(us))
            add(f"Б3.{s}.{c}.{sc}.доля", S, f"доля класса {c} в обязательствах вида ВС, {SCN[sc]}", s, "2025",
                pct(v, B1[(s, sc, "DR")]), "%", f"Б3.{s}.{c}.{sc} / Б1.{s}.{sc}.DR × 100", f"строки Б3.{s}.{c}.{sc}, Б1.{s}.{sc}.DR")

S = "Б4. Доли (File B, вариант Р, D + R)"
for s in SVC:
    if s == "МО":
        continue
    for sc in ("ALL", "NOFUNDS", "FUNDS"):
        add(f"Б4.{s}.{sc}", S, f"доля вида ВС в МО: {SCN[sc]}", s, "2025", pct(B1[(s, sc, "DR")], B1[("МО", sc, "DR")]), "%",
            f"Б1.{s}.{sc}.DR / Б1.МО.{sc}.DR × 100", f"строки Б1.{s}.{sc}.DR, Б1.МО.{sc}.DR")
    add(f"Б4.{s}.фонды_в_виде", S, "доля фондов в обязательствах вида ВС (с фондами)", s, "2025",
        pct(B1[(s, "FUNDS", "DR")], B1[(s, "ALL", "DR")]), "%", f"Б1.{s}.FUNDS.DR / Б1.{s}.ALL.DR × 100",
        f"строки Б1.{s}.FUNDS.DR, Б1.{s}.ALL.DR")
for sc in ("ALL", "NOFUNDS", "FUNDS"):
    sm = sum(pct(B1[(t, sc, "DR")], B1[("МО", sc, "DR")]) for t in TOP)
    add(f"Б4.сумма.{sc}", S, f"сумма долей видов ВС (контроль = 100): {SCN[sc]}", "МО", "2025", sm, "%", "Σ Б4.<вид>." + sc,
        "строки Б4.*", note="контроль")
for s in SVC:
    base = B1[(s, "NOFUNDS", "DR")]
    sm = Z
    for g in [g for g in GRP if g != "FUNDS"] + ["MCFH"]:
        v = pct(B2[(s, g, "DR")], base) if base else None
        if g != "MCFH" and v is not None:
            sm += v
        add(f"Б4.{s}.{g}.доля", S, f"доля статьи в обязательствах вида ВС без фондов: {GRP_LABEL[g]}", s, "2025", v, "%",
            f"Б2.{s}.{g}.DR / Б1.{s}.NOFUNDS.DR × 100", f"строки Б2.{s}.{g}.DR, Б1.{s}.NOFUNDS.DR")
    add(f"Б4.{s}.статьи.сумма", S, "сумма долей статей вида ВС без фондов (контроль = 100; MCFH не суммируется)", s, "2025",
        sm if base else None, "%", "Σ Б4.<вид>.<статья>.доля", "строки Б4.<вид>.*.доля", note="контроль")
    add(f"Б4.{s}.D.доля", S, "доля прямых обязательств (D) в обязательствах вида ВС с фондами", s, "2025",
        pct(B1[(s, "ALL", "D")], B1[(s, "ALL", "DR")]), "%", f"Б1.{s}.ALL.D / Б1.{s}.ALL.DR × 100",
        f"строки Б1.{s}.ALL.D, Б1.{s}.ALL.DR")

S = "Б5. Действующие и истекшие TAS (File B, вариант Р, D + R)"
for s in SVC:
    for sc in ("ALL", "NOFUNDS"):
        us = units_of(s, sc)
        cur, exp = agg(us, ("D", "R"), "obl_cur"), agg(us, ("D", "R"), "obl_exp")
        assert (cur + exp - B1[(s, sc, "DR")]).copy_abs() < D("1e-8")
        add(f"Б5.{s}.{sc}.cur", S, f"обязательства только по действующим TAS, {SCN[sc]}", s, "2025", cur, "млн долл.",
            "Σ строк с availability_type_code = X или ending_period_of_availability ≥ 2025",
            f"{RAW_SHORT}, поля availability_type_code, ending_period_of_availability; счета — Б1.{s}.{sc}.DR",
            fb_list(us, ("D", "R"), "obl_cur"))
        add(f"Б5.{s}.{sc}.exp", S, f"обязательства по истекшим TAS (уточнения прошлых лет), {SCN[sc]}", s, "2025", exp, "млн долл.",
            "Σ строк с ending_period_of_availability < 2025 (не X)", f"{RAW_SHORT}", fb_list(us, ("D", "R"), "obl_exp"))
        add(f"Б5.{s}.{sc}.доля_ист", S, f"доля истекших TAS, {SCN[sc]}", s, "2025", pct(exp, B1[(s, sc, "DR")]), "%",
            f"Б5.{s}.{sc}.exp / Б1.{s}.{sc}.DR × 100", f"строки Б5.{s}.{sc}.exp, Б1.{s}.{sc}.DR")
    out_ = agg(units_of(s), ("D", "R"), "out")
    add(f"Б5.{s}.out", S, "справочно: кассовые расходы по классам 11.1–13.0, всего (с фондами)", s, "2025", out_, "млн долл.",
        "Σ gross_outlay_amount_FYB_to_period_end", RAW_SHORT)
    add(f"Б5.{s}.out_obl", S, "справочно: кассовые расходы / обязательства, классы 11.1–13.0", s, "2025",
        pct(out_, B1[(s, "ALL", "DR")]), "%", f"Б5.{s}.out / Б1.{s}.ALL.DR × 100", f"строки Б5.{s}.out, Б1.{s}.ALL.DR")

# ============================================================================= В. ПЛАН ПО «ПРИЛОЖЕНИЮ» (2025–2027)
OP8 = {(x["funding"], x["row"]): x for x in read_csv(F_OP8)}
T3k, T3c = D(OP8[("T", "T3")]["k_comp_benefits"]), D(OP8[("T", "T3")]["c_fte"])
RATE_T3 = T3k / T3c / 1000          # млн долл. на 1 чел. (k — тыс. долл.)
RATE_T3_Y = {"2025": RATE_T3, "2026": RATE_T3 * (1 + G["2026"]), "2027": RATE_T3 * (1 + G["2026"]) * (1 + G["2027"])}


def acls(a, block, y, classes=CLS):
    return sum((av(a, block, c, y) for c in classes), Z)


S = "В2. Оценка возмездной оплаты счетов, финансируемых ассигнованиями (формула (3) методики v2, E1), по счетам"
E1 = defaultdict(lambda: Z)          # (счёт, год) → E1 (6 классов)
E1_5 = defaultdict(lambda: Z)        # то же без 11.8 (для сверки с O6.1)
E1T3 = defaultdict(lambda: Z)        # счета без прямых классов / 1001 — по ставке T3
NOT_APPL = []
for y in YEARS:
    for a in APP_ACCS:
        if not a_in_j(a) or art(a) == "FUNDS":
            continue
        n1, n2 = fte(a, y, ("1001",)), fte(a, y, ("2001",))
        ad, ad5 = acls(a, "direct", y), acls(a, "direct", y, CLS5)
        lim = av(a, "reimbursable", "99.0", y)
        if n2 == 0:
            continue
        s = top_svc(a)
        if n1 > 0 and ad > 0:
            e = n2 * ad / n1
            assert e <= lim, (a, y, e, lim)
            E1[(a, y)], E1_5[(a, y)] = e, n2 * ad5 / n1
            add(f"В2.{a}.{y}", S, "Â^R = N^R · A^D / N^D (оплата служащих строки 2001 по ставке прямых классов счёта)", s, y, e,
                "млн долл.", f"{exact(n2)} × {exact(ad)} / {exact(n1)}; ставка {r(ad / n1 * 1000, 1)} тыс. долл.; "
                f"ограничение Â^R ≤ строка 99.0 возмездных ({exact(lim)}) — выполнено",
                app_ref([a], y, [("direct", c) for c in CLS] + [FTE_KEYS["1001"], FTE_KEYS["2001"], ("reimbursable", "99.0")]), a)
        else:
            e = n2 * RATE_T3_Y[y]
            assert e <= lim, (a, y, e, lim)
            E1T3[(a, y)] = e
            NOT_APPL.append((a, y, n1, n2, ad))
            add(f"В2.{a}.{y}.T3", S, "формула (3) неприменима (нет прямых классов или строки 1001): N^R × ставка T3 формы OP-8 "
                "(2026–2027 — с повышением окладов 1,25 % и 0,25 %)", s, y, e, "млн долл.",
                f"{exact(n2)} × {exact(RATE_T3_Y[y], 6)} млн долл. (T3: k / c = {exact(T3k)} / {exact(T3c)} тыс. долл.)",
                app_ref([a], y, [FTE_KEYS["2001"], ("reimbursable", "99.0")]) + f"; {F_OP8}, строка {OP8[('T', 'T3')]['_line']}", a,
                note="оценка; как в прежней сверке (O6.1, допущение 5)")

# контроль: E1 2025 без 11.8 + 021-2050 по T3 = O6.1 прежней сверки
REC = {x["id"]: x for x in read_csv(F_REC)}
e1_old = sum((v for (a, y), v in E1_5.items() if y == "2025"), Z) + sum((v for (a, y), v in E1T3.items() if y == "2025"), Z)
assert abs(e1_old - D(REC["O6.1"]["A_значение"])) < D("0.001"), (e1_old, REC["O6.1"]["A_значение"])

# E2: оборотный фонд ВМС, 2025 (ошибка «Приложения»: прямые обязательства 13 718 млн долл. — класс 25.4)
NW = "097-4930.002"


def fund_cls(a, y, classes=CLS):
    return acls(a, "direct", y, classes) + acls(a, "reimbursable", y, classes)


f25, f26 = fte(NW, "2025", ("2001",)), fte(NW, "2026", ("2001",))
E2 = f25 * fund_cls(NW, "2026") / f26 / (1 + G["2026"]) - fund_cls(NW, "2025")
E2_5 = f25 * fund_cls(NW, "2026", CLS5) / f26 / (1 + G["2026"]) - fund_cls(NW, "2025", CLS5)
assert abs(E2_5 - D(REC["O6.2"]["A_значение"])) < D("0.001"), (E2_5, REC["O6.2"]["A_значение"])

S = "В1. План по «Приложению» по видам ВС: прямые классы + оценка E1 + классы фондов"
V = {}
for s in SVC:
    for y in YEARS:
        accs = app_units_of(s)
        nf = [a for a in accs if art(a) != "FUNDS"]
        fu = [a for a in accs if art(a) == "FUNDS"]
        ad = sum((acls(a, "direct", y) for a in nf), Z)
        e1 = sum((E1[(a, y)] for a in nf), Z)
        e1t3 = sum((E1T3[(a, y)] for a in nf), Z)
        fd = sum((fund_cls(a, y) for a in fu), Z)
        n_nf2001 = sum((fte(a, y, ("2001",)) for a in nf), Z)
        tot = ad + e1 + e1t3 + fd
        V[(s, y)] = {"AD": ad, "E1": e1, "E1T3": e1t3, "FUND": fd, "TOT": tot}
        mo = s == "МО"

        def src_(k, accs_, keys):
            return ("сумма строк " + ", ".join(f"В1.{t}.{y}.{k}" for t in TOP_REF)) if mo else app_ref(accs_, y, keys)

        add(f"В1.{s}.{y}.AD", S, "прямые обязательства по классам 11.1–13.0 счетов, финансируемых ассигнованиями (A^D)", s, y, ad,
            "млн долл.", "Σ строк 11.1, 11.3, 11.5, 11.8, 12.1, 13.0 блока прямых обязательств; без «Содержания военнослужащих»",
            src_("AD", nf, [("direct", c) for c in CLS]),
            "; ".join(f"{a} ({r(acls(a, 'direct', y), 0)})" for a in sorted(nf, key=lambda a: -acls(a, "direct", y)) if acls(a, "direct", y)))
        add(f"В1.{s}.{y}.E1", S, "оценка возмездной оплаты счетов, финансируемых ассигнованиями, формула (3) (E1)", s, y, e1,
            "млн долл.", "Σ В2.<счёт>.<год>", src_("E1", nf, [FTE_KEYS["2001"]]),
            "; ".join(f"{a} ({r(E1[(a, y)], 1)})" for a in sorted(nf, key=lambda a: -E1[(a, y)]) if E1[(a, y)]),
            note=f"строка 2001 счетов, финансируемых ассигнованиями: {exact(n_nf2001)} чел.")
        add(f"В1.{s}.{y}.E1T3", S, "то же по ставке T3 OP-8 для счетов без прямых классов (021-2050)", s, y, e1t3, "млн долл.",
            "Σ В2.<счёт>.<год>.T3", src_("E1T3", nf, [FTE_KEYS["2001"]]),
            "; ".join(f"{a} ({r(E1T3[(a, y)], 1)})" for a in nf if E1T3[(a, y)]), note="оценка" if e1t3 else "")
        add(f"В1.{s}.{y}.FUND", S, "классы 11.1–13.0 оборотных и управленческих фондов (прямые + возмездные)", s, y, fd,
            "млн долл.", "Σ строк классов блоков direct и reimbursable фондов", src_("FUND", fu, [(b, c) for b in ("direct", "reimbursable") for c in CLS]),
            "; ".join(f"{a} ({r(fund_cls(a, y), 0)})" for a in fu if fund_cls(a, y)),
            note=("оборотный фонд ВМС 2025 — занижен (ошибка «Приложения», см. В1.*.2025.E2)" if (y == "2025" and s in ("ВМС", "МО")) else ""))
        add(f"В1.{s}.{y}.TOT", S, "итого план по классам 11.1–13.0 (A^D + E1 + E1(T3) + фонды)", s, y, tot, "млн долл.",
            f"В1.{s}.{y}.AD + .E1 + .E1T3 + .FUND", f"строки В1.{s}.{y}.AD, .E1, .E1T3, .FUND",
            note=("с ошибкой оборотного фонда ВМС; исправленное — В1.*.2025.TOT_E2" if (y == "2025" and s in ("ВМС", "МО")) else ""))
        add(f"В1.{s}.{y}.TOT_NF", S, "итого без фондов (A^D + E1 + E1(T3))", s, y, tot - fd, "млн долл.",
            f"В1.{s}.{y}.TOT − В1.{s}.{y}.FUND", f"строки В1.{s}.{y}.TOT, .FUND")
    for k in ("AD", "E1", "E1T3", "FUND", "TOT"):
        pass
for y in YEARS:
    for k in ("AD", "E1", "E1T3", "FUND", "TOT"):
        assert abs(sum(V[(t, y)][k] for t in TOP) - V[("МО", y)][k]) < D("1e-9"), (y, k)
for s in ("ВМС", "МО"):
    add(f"В1.{s}.2025.E2", S, "поправка E2: занижение классов 11.1–13.0 оборотного фонда ВМС в 2025 фин. г. (ошибка «Приложения»)",
        s, "2025", E2, "млн долл.",
        f"N2025 × (классы 2026 / N2026) / (1 + 1,25 %) − классы 2025 = {exact(f25)} × {exact(fund_cls(NW, '2026'))} / {exact(f26)} / "
        f"1,0125 − {exact(fund_cls(NW, '2025'))} (6 классов; без 11.8 — {exact(E2_5, 3)} = O6.2)",
        app_ref([NW], "2025", [("reimbursable", c) for c in CLS] + [FTE_KEYS["2001"], ("direct", "99.0")]) + "; "
        + app_ref([NW], "2026", [("reimbursable", c) for c in CLS] + [FTE_KEYS["2001"]]) + f"; {F_REC}, строка {REC['O6.2']['_line']}",
        NW, note="оценка; прямые обязательства фонда 2025 (13 718 млн долл.) отнесены к классу 25.4; диапазон O6.2 — 2,4–4,3 млрд долл.")
    add(f"В1.{s}.2025.TOT_E2", S, "итого план 2025 с поправкой E2", s, "2025", V[(s, "2025")]["TOT"] + E2, "млн долл.",
        f"В1.{s}.2025.TOT + В1.{s}.2025.E2", f"строки В1.{s}.2025.TOT, В1.{s}.2025.E2", note="оценка")
add("В1.МО.2025.E1_O6.1", S, "контроль: E1 2025 без класса 11.8 (+ 021-2050 по ставке T3) = O6.1 прежней сверки", "МО", "2025", e1_old,
    "млн долл.", "Σ N^R · A^D(5 классов) / N^D + 437 × ставка T3", f"{F_REC}, строка {REC['O6.1']['_line']} (O6.1 = {REC['O6.1']['A_значение']})",
    note="совпадает до 0,001")

S = "В3. План против факта, 2025: «Приложение» (действующие счета) против File B только по действующим TAS"
for s in SVC:
    if s in ("ПР",):
        continue
    plan = V[(s, "2025")]["TOT"] + (E2 if s in ("ВМС", "МО") else Z)
    fact = agg(units_of(s), ("D", "R"), "obl_cur")
    add(f"В3.{s}", S, "В1 (2025, с E2 у ВМС) − Б5 (действующие TAS, с фондами)", s, "2025", plan - fact, "млн долл.",
        f"В1.{s}.2025.TOT{'_E2' if s in ('ВМС', 'МО') else ''} − Б5.{s}.ALL.cur",
        f"строки В1.{s}.2025.TOT{'_E2' if s in ('ВМС', 'МО') else ''}, Б5.{s}.ALL.cur")
    add(f"В3.{s}.pct", S, "то же, % от File B", s, "2025", pct(plan - fact, fact), "%", f"В3.{s} / Б5.{s}.ALL.cur × 100",
        f"строки В3.{s}, Б5.{s}.ALL.cur")

S = "В4. Изменение плана по «Приложению», %"
for s in SVC:
    if s == "ПР":
        continue
    for y1, y0 in (("2026", "2025"), ("2027", "2026")):
        add(f"В4.{s}.{y1}_{y0}", S, f"изменение итога плана (В1.TOT), {y1} к {y0}", s, f"{y1}/{y0}",
            chg(V[(s, y1)]["TOT"], V[(s, y0)]["TOT"]), "%", f"(В1.{s}.{y1}.TOT / В1.{s}.{y0}.TOT − 1) × 100",
            f"строки В1.{s}.{y1}.TOT, В1.{s}.{y0}.TOT", ystat=f"{YSTAT[y1]} к {YSTAT[y0]}",
            note="2025 — с ошибкой оборотного фонда ВМС (без E2)" if (y0 == "2025" and s in ("ВМС", "МО")) else "")
        if y0 == "2025" and s in ("ВМС", "МО"):
            add(f"В4.{s}.{y1}_{y0}.E2", S, f"то же к 2025 с поправкой E2", s, f"{y1}/{y0}",
                chg(V[(s, y1)]["TOT"], V[(s, y0)]["TOT"] + E2), "%", f"(В1.{s}.{y1}.TOT / В1.{s}.2025.TOT_E2 − 1) × 100",
                f"строки В1.{s}.{y1}.TOT, В1.{s}.2025.TOT_E2", ystat=f"{YSTAT[y1]} к {YSTAT[y0]}", note="оценка")

# ============================================================================= Г. УДЕЛЬНЫЕ ПОКАЗАТЕЛИ 2025
S0 = "Г0. Ориентиры сводной формы OP-8 МО, 2025 (факт)"
T1 = OP8[("T", "T1")]
T3 = OP8[("T", "T3")]
for rid, ind, v, unit, col, row in (
        ("Г0.T1.o", "средний оклад o (T1, граждане США прямого найма)", D(T1["l_basic_per_fte"]), "долл. на 1 чел.", "l_basic_per_fte", T1),
        ("Г0.T1.n", "стоимость содержания n (T1)", D(T1["n_cb_per_fte"]), "долл. на 1 чел.", "n_cb_per_fte", T1),
        ("Г0.T3.n", "стоимость содержания n (T3, весь прямой найм)", D(T3["n_cb_per_fte"]), "долл. на 1 чел.", "n_cb_per_fte", T3),
        ("Г0.T1.p", "социальные выплаты, % окладов, p = j / d (T1)", D(T1["p_pct_ben"]), "%", "p_pct_ben", T1),
        ("Г0.T1.o_пер", "переменные выплаты, % окладов, o = h / d (T1)", D(T1["o_pct_var"]), "%", "o_pct_var", T1),
        ("Г0.T3.p", "социальные выплаты, % окладов (T3)", D(T3["p_pct_ben"]), "%", "p_pct_ben", T3),
        ("Г0.T3.o_пер", "переменные выплаты, % окладов (T3)", D(T3["o_pct_var"]), "%", "o_pct_var", T3)):
    add(rid, S0, ind, "МО", "2025", v, unit, "значение формы", f"{F_OP8}, строка {row['_line']} ({row['row']}, {col}) [{DOC_OVW}, с. 127 файла]")
N_T3 = D(T3["n_cb_per_fte"]) / 1000

S = "Г1. Удельные показатели по видам ВС, 2025: File B (D + R) / численность «Приложения» (1001 + 2001)"
DECA, RDTA = "097-4930.004", "021-2040"


def unit_metrics(us_fb, us_app):
    num = agg(us_fb)
    den = sum((fte(a, "2025", ("1001", "2001")) for a in us_app), Z)
    basic = agg(us_fb, classes=("11.1", "11.3"))
    var = agg(us_fb, classes=("11.5",))
    ben = agg(us_fb, classes=("12.1",))
    return num, den, basic, var, ben


VARIANTS = [(s, s, None) for s in SVC if s != "ПР"] + [("ОМО", "ОМО без DeCA", DECA), ("СВ", "СВ без 021-2040", RDTA),
                                                       ("МО", "МО без DeCA и 021-2040", (DECA, RDTA))]
for s, label, drop in VARIANTS:
    dropset = set(drop) if isinstance(drop, tuple) else ({drop} if drop else set())
    tag = s if not drop else (s + ".без_" + "_".join(sorted(x.replace("097-4930.004", "DeCA").replace("021-2040", "2040") for x in dropset)))
    for sc in ("ALL", "NOFUNDS"):
        if sc == "NOFUNDS" and (s in ("МП", "КС") or dropset == {DECA}):
            continue      # фондов нет / исключённая единица — фонд: «без фондов» совпадает с уже рассчитанной строкой
        us_fb = [u for u in units_of(s, sc) if u not in dropset]
        us_app = [a for a in app_units_of(s, scope=sc) if a not in dropset]
        num, den, basic, var, ben = unit_metrics(us_fb, us_app)
        if den == 0:
            continue
        c = num / den * 1000
        ref_fb = f"Б1.{s}.{sc}.DR" + (" минус " + ", ".join(sorted(dropset)) if dropset else "")
        ref_app = f"А2.{s}.2025.T12" + (" (без фондов)" if sc == "NOFUNDS" else "") + (" минус " + ", ".join(sorted(dropset)) if dropset else "")
        add(f"Г1.{tag}.{sc}.c", S, f"стоимость содержания 1 чел.: {label}, {SCN[sc]}", s, "2025", c, "тыс. долл. на 1 чел.",
            "Σ классов 11.1–13.0 (D + R) / Σ (1001 + 2001) × 1000; 3001 (097-0100) в знаменатель не входит",
            f"{ref_fb}; {ref_app}; числитель {exact(num)} млн долл., знаменатель {exact(den)} чел.",
            note=("без 097-4930.004 (DeCA: классы в прямых, FTE в 2001)" if DECA in dropset else "")
            + ("; " if len(dropset) == 2 else "") + ("без 021-2040 (НИОКР СВ: аномалия A05)" if RDTA in dropset else ""))
        add(f"Г1.{tag}.{sc}.c_vs_T3", S, f"отклонение от n (T3) формы OP-8: {label}, {SCN[sc]}", s, "2025",
            (c / N_T3 - 1) * 100, "%", f"(Г1.{tag}.{sc}.c / Г0.T3.n × 1000 − 1) × 100", f"строки Г1.{tag}.{sc}.c, Г0.T3.n")
        add(f"Г1.{tag}.{sc}.o", S, f"оклады (11.1 + 11.3) на 1 чел.: {label}, {SCN[sc]}", s, "2025", basic / den * 1000,
            "тыс. долл. на 1 чел.", "Σ (11.1 + 11.3) (D + R) / Σ (1001 + 2001) × 1000", f"{ref_fb} (классы 11.1, 11.3); {ref_app}",
            note="аналог o формы OP-8 (Г0.T1.o)")
        add(f"Г1.{tag}.{sc}.k_соц", S, f"12.1 / (11.1 + 11.3), аналог k_соц: {label}, {SCN[sc]}", s, "2025", ben / basic * 100, "%",
            "Σ 12.1 / Σ (11.1 + 11.3) × 100 (D + R)", f"{ref_fb} (классы 11.1, 11.3, 12.1)", note="сравнить с Г0.T1.p")
        add(f"Г1.{tag}.{sc}.k_пер", S, f"11.5 / (11.1 + 11.3), аналог k_пер: {label}, {SCN[sc]}", s, "2025", var / basic * 100, "%",
            "Σ 11.5 / Σ (11.1 + 11.3) × 100 (D + R)", f"{ref_fb} (классы 11.1, 11.3, 11.5)", note="сравнить с Г0.T1.o_пер")
for s in ("ОМО", "МО"):
    for sc in ("ALL", "NOFUNDS"):
        num = agg(units_of(s, sc))
        den = sum((fte(a, "2025") for a in app_units_of(s, scope=sc)), Z)
        add(f"Г1.{s}.{sc}.c_3001", S, f"справочно: стоимость содержания 1 чел. с 3001 (097-0100) в знаменателе, {SCN[sc]}", s, "2025",
            num / den * 1000, "тыс. долл. на 1 чел.", "Σ классов 11.1–13.0 (D + R) / Σ (1001 + 2001 + 3001) × 1000",
            f"Б1.{s}.{sc}.DR; А2.{s}.2025.T" + (" (без фондов)" if sc == "NOFUNDS" else "") + f"; знаменатель {exact(den)} чел.",
            note="основной вариант — Г1.<вид>.<охват>.c (без 3001: у распределительного счёта нет классов)")
# по фондам видов ВС и отдельным счетам (для пояснения различий)
for a in ("097-4930.001", "097-4930.002", "097-4930.003", "097-4930.004", "097-4930.005", "097-4931", "097-4932", "097-4950",
          "097-4555", "021-2040", "097-0100", "057-3410", "057-3620"):
    num = agg([a])
    den = fte(a, "2025", ("1001", "2001"))
    add(f"Г2.{a}", "Г2. Стоимость содержания 1 чел. по отдельным единицам, смещающим средние", "стоимость содержания 1 чел.",
        top_svc(a), "2025", num / den * 1000, "тыс. долл. на 1 чел.", "классы 11.1–13.0 (D + R) / (1001 + 2001) × 1000",
        f"{fb_src([a])}; {app_ref([a], '2025', [FTE_KEYS['1001'], FTE_KEYS['2001']])}", a,
        note=f"числитель {exact(num)} млн долл., знаменатель {exact(den)} чел.")

# ============================================================================= Ф. ФОНДЫ ПО ВИДАМ ВС
S = "Ф. Оборотные и управленческие фонды по видам ВС: численность (2001/1001) и классы 11.1–13.0 «Приложения», File B 2025"
FUND_APP = [a for a in APP_ACCS if a_in_j(a) and art(a) == "FUNDS"]
for a in FUND_APP:
    s = top_svc(a)
    for y in YEARS:
        add(f"Ф.{a}.{y}.FTE", S, "численность фонда (1001 + 2001)", s, y, fte(a, y, ("1001", "2001")), "чел.", "Σ строк 1001, 2001",
            app_ref([a], y, [FTE_KEYS["1001"], FTE_KEYS["2001"]]), a,
            note=f"1001 {exact(fte(a, y, ('1001',)))}; 2001 {exact(fte(a, y, ('2001',)))}")
        add(f"Ф.{a}.{y}.APP", S, "классы 11.1–13.0 фонда («Приложение», прямые + возмездные)", s, y, fund_cls(a, y), "млн долл.",
            "Σ строк классов блоков direct и reimbursable", app_ref([a], y, [(b, c) for b in ("direct", "reimbursable") for c in CLS]), a,
            note=f"прямые {exact(acls(a, 'direct', y))}; возмездные {exact(acls(a, 'reimbursable', y))}"
                 + ("; занижено (ошибка «Приложения», В1.ВМС.2025.E2)" if (a == NW and y == "2025") else ""))
    if a in FB:
        add(f"Ф.{a}.FB", S, "классы 11.1–13.0 фонда (File B, D + R)", s, "2025", agg([a]), "млн долл.", "Σ D + R", fb_src([a]), a,
            note=f"D {exact(agg([a], ('D',)))}; R {exact(agg([a], ('R',)))}")
        add(f"Ф.{a}.FB_APP", S, "File B − «Приложение» (2025)", s, "2025", agg([a]) - fund_cls(a, "2025"), "млн долл.",
            f"Ф.{a}.FB − Ф.{a}.2025.APP", f"строки Ф.{a}.FB, Ф.{a}.2025.APP")
for s in ("СВ", "ВМС", "ВВС", "ОМО", "МО"):
    for y in YEARS:
        add(f"Ф.{s}.{y}.FTE", S, "численность фондов вида ВС (1001 + 2001)", s, y, A2[(s, y)]["FUNDS"], "чел.", f"= А2.{s}.{y}.FUNDS",
            f"строка А2.{s}.{y}.FUNDS", fte_list([a for a in FUND_APP if svc_member(a, s)], y, ("1001", "2001")))

# ============================================================================= Д. «СОДЕРЖАНИЕ ВОЕННОСЛУЖАЩИХ» ВМС
S = "Д. Ошибка ВМС по «Содержанию военнослужащих» (класс 11.1 в кассовых расходах) и исключения у кода 017"
navy_mil = sorted(u for (u, st) in EXC if st == "Ш2" and u.startswith("017-"))
assert not any(u in MILPERS for u in UNITS)
for field, nm in (("obl", "обязательства"), ("out", "кассовые расходы")):
    for fs in ("D", "R"):
        v = sum((EXC[(u, "Ш2")][fs][c][field] for u in navy_mil for c in CLS), Z)
        add(f"Д.017.Ш2.{field}.{fs}", S, f"{nm}, классы 11.1–13.0, счета «Содержания военнослужащих» ВМС и МП, {FSN[fs]}", "ВМС", "2025",
            v, "млн долл.", "Σ по исключённым шагом 2 счетам 017", RAW_SHORT,
            "; ".join(f"{u} ({r(sum((EXC[(u, 'Ш2')][fs][c][field] for c in CLS), Z), 1)})" for u in navy_mil
                      if sum((EXC[(u, 'Ш2')][fs][c][field] for c in CLS), Z)), note="исключено правилом J (шаг 2)")
    for c in CLS:
        v = sum((EXC[(u, "Ш2")][fs_][c][field] for u in navy_mil for fs_ in ("D", "R")), Z)
        if v:
            add(f"Д.017.Ш2.{field}.{c}", S, f"{nm}, класс {c} (D + R), счета «Содержания военнослужащих» ВМС и МП", "ВМС", "2025", v,
                "млн долл.", "Σ по исключённым шагом 2 счетам 017", RAW_SHORT)
v1453 = sum((EXC[("017-1453", "Ш2")][fs]["11.1"]["out"] for fs in ("D", "R")), Z)
add("Д.017-1453.out.11.1", S, "кассовые расходы по классу 11.1, счёт 017-1453 Military Personnel, Navy (D + R)", "ВМС", "2025", v1453,
    "млн долл.", "Σ gross_outlay_amount_FYB_to_period_end", RAW_SHORT, "017-1453",
    note="денежное довольствие, выплаченное по классу 11.1 (ошибка классификации ВМС с 2024 фин. г.); в J не входит")
for st, nm in (("Ш1", "вне подфункции 051 (шаг 1)"), ("Ш4", "передача Министерству транспорта (шаг 4)")):
    us = sorted(u for (u, st_) in EXC if st_ == st and u.startswith("017-"))
    for field, fn in (("obl", "обязательства"), ("out", "кассовые расходы")):
        v = sum((EXC[(u, st)][fs][c][field] for u in us for fs in ("D", "R") for c in CLS), Z)
        add(f"Д.017.{st}.{field}", S, f"{fn}, классы 11.1–13.0, исключено у 017: {nm}", "ВМС", "2025", v, "млн долл.",
            "Σ по исключённым строкам 017", RAW_SHORT, ", ".join(us) if us else "—")
tot_out_exc = sum((EXC[(u, st)][fs][c]["out"] for (u, st) in EXC if u.startswith("017-") for fs in ("D", "R") for c in CLS), Z)
tot_obl_exc = sum((EXC[(u, st)][fs][c]["obl"] for (u, st) in EXC if u.startswith("017-") for fs in ("D", "R") for c in CLS), Z)
add("Д.017.всего.out", S, "кассовые расходы по классам 11.1–13.0, исключённые у кода 017 (все шаги)", "ВМС", "2025", tot_out_exc,
    "млн долл.", "Σ Д.017.Ш*.out", "строки Д.017.*")
add("Д.017.всего.obl", S, "обязательства по классам 11.1–13.0, исключённые у кода 017 (все шаги)", "ВМС", "2025", tot_obl_exc,
    "млн долл.", "Σ Д.017.Ш*.obl", "строки Д.017.*")
navy_out_j = agg(units_of("ВМС"), ("D", "R"), "out")
add("Д.ВМС.out_J", S, "кассовые расходы по классам 11.1–13.0 ВМС в J (для сравнения)", "ВМС", "2025", navy_out_j, "млн долл.",
    "= Б5.ВМС.out", "строка Б5.ВМС.out")
add("Д.ВМС.out_если_не_искл", S, "кассовые расходы ВМС, если бы счета «Содержания военнослужащих» не исключались, % к J", "ВМС", "2025",
    pct(navy_out_j + sum((EXC[(u, "Ш2")][fs][c]["out"] for u in navy_mil for fs in ("D", "R") for c in CLS), Z), navy_out_j), "%",
    "(Д.ВМС.out_J + Σ Д.017.Ш2.out.D/R) / Д.ВМС.out_J × 100", "строки Д.*")

# ============================================================================= С. СЧЕТА (адреса для перечней)
S = "С. Счета: вид ВС, статья, обязательства File B 2025 (D + R) и численность «Приложения»"
ALL_UNITS = sorted(set(UNITS) | {a for a in APP_ACCS if a_in_j(a)})
for u in ALL_UNITS:
    s = top_svc(u)
    flag = " (МП)" if u.split(".")[0] in USMC else (" (КС)" if u.split(".")[0] in USSF else "")
    shared = " — общий счёт ВМС и МП, МП не выделяется" if u in SHARED_NMC else ""
    g = art(u)
    fbv = agg([u]) if u in FB else Z
    ftes = {y: fte(u, y) if (y, u) in APP else Z for y in YEARS}
    if fbv == 0 and not any(ftes.values()) and not any(acls(u, "direct", y) + acls(u, "reimbursable", y) for y in YEARS if (y, u) in APP):
        continue
    if u.startswith("097-4930"):
        nm = SUB_ROW.get(("097-4930", u.split(".")[1]), {}).get("federal_account_name", "")
    else:
        nm = ALLNAMES.get(u, "")
    if not nm and u in APP_TITLE:
        nm = APP_TITLE[u][0]
    add(f"С.{u}.FB", S, f"обязательства 11.1–13.0 (D + R): {nm}{flag}", s, "2025", fbv, "млн долл.", "Σ D + R по классам",
        fb_src([u]) if u in FB else "в File B (J) нет строк классов 11.1–13.0", u,
        note=f"статья: {GRP_LABEL[g]}{shared}; D {exact(agg([u], ('D',)) if u in FB else Z)}, R {exact(agg([u], ('R',)) if u in FB else Z)}")
    for y in YEARS:
        if (y, u) not in APP:
            continue
        v = ftes[y]
        add(f"С.{u}.FTE.{y}", S, f"численность 1001 + 2001 + 3001: {nm}{flag}", s, y, v, "чел.", "Σ строк",
            app_ref([u], y, list(FTE_KEYS.values())), u,
            note=f"1001 {exact(fte(u, y, ('1001',)))}; 2001 {exact(fte(u, y, ('2001',)))}; 3001 {exact(fte(u, y, ('3001',)))}; "
                 f"классы прямые {exact(acls(u, 'direct', y))}, возмездные {exact(acls(u, 'reimbursable', y))} млн долл.")

# ============================================================================= К. ВАРИАНТ «СТРОГО ПО КОДУ ВЕДОМСТВА»
S = "К2. Справочно: вариант «строго по коду ведомства» (все подсчета 097-4930 — ОМО)"
for s in ("СВ", "ВМС", "ВВС", "ОМО"):
    us = [u for u in UNITS if code_svc(u) == s]
    aa = [a for a in APP_ACCS if a_in_j(a) and code_svc(a) == s]
    v = agg(us)
    n = sum((fte(a, "2025") for a in aa), Z)
    add(f"К2.{s}.Б1", S, "обязательства 11.1–13.0 (D + R), 2025, по коду ведомства", s, "2025", v, "млн долл.",
        "Σ по единицам с кодом ведомства", fb_src(us), note=f"разница с Б1.{s}.ALL.DR: {exact(v - B1[(s, 'ALL', 'DR')])}")
    add(f"К2.{s}.А2", S, "численность 1001 + 2001 + 3001, 2025, по коду ведомства", s, "2025", n, "чел.",
        "Σ по счетам с кодом ведомства", f"{F_APP}", note=f"разница с А2.{s}.2025.T: {exact(n - A2[(s, '2025')]['T'])}")

# ============================================================================= АН. АНОМАЛИИ
S = "АН. Аномалии: численность без классов и классы без численности"
for y in YEARS:
    for a in APP_ACCS:
        if not a_in_j(a):
            continue
        n12 = fte(a, y, ("1001", "2001"))
        cl = acls(a, "direct", y) + acls(a, "reimbursable", y)
        if art(a) != "FUNDS":
            cl_d = acls(a, "direct", y)
            if n12 > 0 and cl_d == 0:
                add(f"АН.{a}.{y}.fte_без_классов", S, "«Приложение»: численность 1001/2001 есть, прямых классов 11.1–13.0 нет", top_svc(a), y,
                    n12, "чел.", "1001 + 2001 при Σ прямых классов = 0", app_ref([a], y, [FTE_KEYS["1001"], FTE_KEYS["2001"]]), a)
            if cl_d != 0 and n12 == 0 and fte(a, y, ("3001",)) == 0:
                add(f"АН.{a}.{y}.классы_без_fte", S, "«Приложение»: прямые классы 11.1–13.0 есть, численности нет", top_svc(a), y,
                    cl_d, "млн долл.", "Σ прямых классов при 1001 + 2001 = 0", app_ref([a], y, [("direct", c) for c in CLS]), a)
        else:
            if n12 > 0 and cl == 0:
                add(f"АН.{a}.{y}.fte_без_классов", S, "«Приложение»: фонд с численностью без классов", top_svc(a), y, n12, "чел.",
                    "1001 + 2001 при Σ классов = 0", app_ref([a], y, [FTE_KEYS["1001"], FTE_KEYS["2001"]]), a)
for u in UNITS:
    v = agg([u])
    n = fte(u, "2025") if ("2025", u) in APP else Z
    if v != 0 and n == 0:
        add(f"АН.{u}.FB_без_fte", S, "File B: обязательства 11.1–13.0 в J есть, численности в «Приложении» 2025 нет", top_svc(u), "2025",
            v, "млн долл.", "Σ D + R", fb_src([u]), u, note=f"статья: {GRP_LABEL[art(u)]}")
for a in APP_ACCS:
    if a_in_j(a) and fte(a, "2025") > 0 and (a not in FB or agg([a]) == 0):
        add(f"АН.{a}.fte_без_FB", S, "«Приложение» 2025: численность есть, обязательств 11.1–13.0 в File B (J) нет", top_svc(a), "2025",
            fte(a, "2025"), "чел.", "1001 + 2001 + 3001", app_ref([a], "2025", list(FTE_KEYS.values())), a)
add("АН.057-3021", S, "057-3021 «Space Procurement, Air Force» к КС не отнесён (в названии нет «Space Force»)", "ВВС", "2025",
    agg(["057-3021"]) if "057-3021" in FB else Z, "млн долл.", "Σ D + R", fb_src(["057-3021"]) if "057-3021" in FB else F_SUB, "057-3021")
add("АН.МП_счета", S, "счета МП (по названию, все в выгрузке, включая исключённые)", "МП", "2025", len(USMC_ALL), "счетов", "по названию",
    RAW_SHORT, ", ".join(USMC_ALL), note="в J: " + ", ".join(sorted(a for a in USMC if a in FB)))
add("АН.КС_счета", S, "счета КС (по названию, все в выгрузке, включая исключённые)", "КС", "2025", len(USSF_ALL), "счетов", "по названию",
    RAW_SHORT, ", ".join(USSF_ALL), note="в J: " + ", ".join(sorted(a for a in USSF if a in FB)))
add("АН.общие_ВМС_МП", S, "общие счета ВМС и МП (Navy and Marine Corps) — в ВМС, МП не выделяется", "ВМС", "2025",
    agg([a for a in SHARED_NMC if a in FB]), "млн долл.", "Σ D + R", fb_src([a for a in SHARED_NMC if a in FB]),
    fb_list([a for a in SHARED_NMC if a in FB]),
    note="FTE «Приложения» 2025: " + fte_list([a for a in SHARED_NMC if ("2025", a) in APP], "2025", ("1001", "2001", "3001")))

# ============================================================================= запись
COLS = ["id", "раздел", "показатель", "вид_ВС", "год", "статус_года", "значение_точно", "единица", "для_текста", "формула",
        "источник", "счета", "примечание"]
out = p(OUT)
if out.exists() and os.environ.get("PO_VIDAM_OVERWRITE") != "1":
    sys.exit(f"{OUT} существует; для перезаписи задайте PO_VIDAM_OVERWRITE=1")
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(ROWS)
print(f"{OUT}: {len(ROWS)} строк")
print(f"сырая выгрузка: {n_raw} строк, классов 11.1–13.0: {n_cls}")
print("вариант Р:", r(TOT_DR, 1), "всего;", r(TOT_F, 1), "фонды;", r(TOT_NF, 1), "без фондов; D", r(TOT_D, 1), "; R", r(TOT_R, 1))
