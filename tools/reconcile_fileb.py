"""Сверка данных об исполнении бюджета USAspending.gov (File B) за 2025 фин. г. с «Приложением к бюджету
правительства США на 2027 фин. г.» и сводной формой OP-8; распределение средств на содержание гражданских
служащих МО США по статьям бюджета. Редакция v1.1 (по акту верификатора от 03.12.2026).

Таблицы редакции v1 (файлы без суффикса версии) воспроизводятся скриптом из коммита 19322f7 и не изменяются.
Изменения v1.1: допуск A1.14 — ±5 %; подписи A3.3.* (USSGL 4901 + 4981); число строк в источниках A3.1/A3.2/A3.4 —
по перечисленным классам; коды A1.6–A1.8, B4.4, B8.4; новые строки A1.15 (неистёкшие и истёкшие TAS), A2.9–A2.11
(динамика с поправкой на оценки (а)/(б)), A4.2 (границы занижения E1), B6.other.net (нетто-обязательства прочих
счетов «Содержания военнослужащих»); столбец «основание_допуска» (методика / введён сверкой / по аналогии);
в таблице исключённых счетов — столбцы «в_подфункции_051» и «правило_варианта_Р»; уточнены пояснения без источника
(помечены как предположения).

Запуск (из любого каталога; существующие выходные файлы не перезаписываются без FILEB_RECON_OVERWRITE=1):
    python3 -I tools/reconcile_fileb.py

Задача A — счёт 021-2040 «НИОКР» СВ: File B (классы 11.1–13.0, прямое D и возмездное R финансирование) против
  «Приложения к бюджету» (прямые классы, строка 99.0, численность 1001/2001) и оценки E1 (формула (3) методики
  финансирования); стоимость содержания одного служащего; динамика 2024–2026 фин. гг.; аномалия A05; разложение
  причин выхода за диапазон 120–185 тыс. долл.; сравнение с другими счетами «НИОКР».
Задача B — все счета МО: классы 11.1–13.0 по статьям бюджета × D/R; исключаемые счета; доли; сверка с формой OP-8,
  с прямыми классами Приложения, с оценками E1 по счетам, по оборотному фонду ВМС (A01), структура выплат;
  «Содержание военнослужащих» ВМС (обязательства против кассовых расходов по классу 11.1).

Входные данные (только наборы data/ и сырые выгрузки; числа из PDF вручную не переносятся):
  data/usaspending/fileb_021-2040_fy2024-2026.csv       — строки File B по 021-2040 (обязательства, кассовые расходы)
  data/usaspending/fileb_021-2040_summary.csv           — итоги 021-2040 по группам классов и признаку D/R
  data/usaspending/fileb_dod_fy2025_classes_by_account.csv, …_subaccount.csv — классы 11.1–13.0 по счетам МО
  data/usaspending/fileb_raw_manifest.csv               — SHA-256 сырых файлов (проверяется)
  sources/usaspending/raw/fy2025_dod_097/…_1.csv        — сырая выгрузка МО (функция бюджета, программная
                                                          деятельность, сальдо неоплаченных обязательств,
                                                          классы 11.6/11.7/12.2 счетов военнослужащих);
                                                          каталог в .gitignore — получение: data/usaspending/README.md
  data/appendix/appendix_fy2027_civilian_by_account.csv — «Приложение к бюджету»: классы, 99.0, 1001/2001
  data/op8/dod_summary_fy2025.csv, data/op8/fte_by_component_fy2025.csv — сводная форма OP-8 и численность
  data/reconciliation/appendix_vs_op8_fy2025_oc_v1.2.csv — прежняя сверка (E1 = O6.1, E2 = O6.2; проверка)
  docs/knowledge_base_v1.1.md                           — табл. 6.2 (только проверка воспроизведения)
Результат (редакция v1.1):
  data/reconciliation/fileb_rdte_army_fy2024-2026_v1.1.csv   — задача A
  data/reconciliation/fileb_distribution_fy2025_v1.1.csv     — статьи × D/R × классы, доли (варианты К и Р)
  data/reconciliation/fileb_vs_appendix_op8_fy2025_v1.1.csv  — сверки с кодами расхождений и допусками
  data/reconciliation/fileb_excluded_accounts_fy2025_v1.1.csv — исключаемые счета и основания

Единицы: суммы — млн долл. (точное значение — Decimal без округления, 8 знаков, как в наборах File B); численность —
чел. (среднегодовая численность); стоимость содержания — тыс. долл. на одного служащего; доли — %. Разница = A − B;
% = (A − B) / B × 100. Значения «для текста» — арифметическое округление civcalc.r(): млрд долл. и тыс. чел. с одним
знаком, % с одним знаком.
Варианты множества счетов J (формула (1) методики):
  К — как в табл. 6.2 docs/knowledge_base_v1.1.md (воспроизведение): все счета выгрузки, кроме «Содержания
      военнослужащих», пяти счетов пенсионного и медицинского обеспечения военнослужащих (097-0040, 097-0041,
      097-0850, 097-5472, 097-8097) и фонда образовательных льгот 097-8098. База знаний документирует только
      исключение «Содержания военнослужащих» (стр. 181); остальной состав восстановлен подбором по сумме табл. 6.2;
  Р — рекомендуемый: счета подфункции 051 «Министерство обороны — военные программы» (Department of
      Defense-Military; поле budget_subfunction File B). Пять счетов вне 051 исключаются самим правилом: 097-0040 и
      097-0850 (подфункция 054), 097-5472 (551), 097-8097 (602), 097-8098 (702), а также 15 прочих счетов (ФУНКЦ).
      Внутри 051 явно исключаются «Содержание военнослужащих», 097-0041 (платежи в пенсионный фонд военнослужащих;
      классы 11.1–13.0 = 0), фонд выплат за добровольное увольнение военнослужащих 097-8335 и подсчета счетов МО,
      по которым отчитывается Министерство транспорта (Department of Transportation; передача средств другому
      ведомству). В таблице исключённых счетов код основания (ВОЕН, ПЕНС, ОБР) показывает содержание счёта, а
      столбец «правило_варианта_Р» — каким правилом счёт исключается в варианте Р.
Коды расхождений — табл. 4.2 docs/methodology/metodika_op8_v1.md: О, П, В, Ф, М, Ош; код Ош? (вероятная ошибка,
требует подтверждения бюджетным обоснованием) введён в прежней сверке (data/reconciliation/
zapiska_sverka_appendix_op8_v1.2.md); «—» — причина не установлена или разницы нет.
Основание допуска (столбец «основание_допуска»): «методика» — допуск установлен методикой финансирования
(docs/methodology/metodika_finansirovaniya_v1.md, табл. 4) или методикой OP-8 (диапазон 120–185 тыс. долл., табл. 6.1);
«введён сверкой» — принят расчётчиком в этой сверке (допущение); «по аналогии» — допуск методики, перенесённый на
сопоставимую сверку, для которой методика его не устанавливает.
"""
import csv
import glob
import hashlib
import importlib.util
import os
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

VERSION = "v1.1"
F_ROWS = "data/usaspending/fileb_021-2040_fy2024-2026.csv"
F_SUM = "data/usaspending/fileb_021-2040_summary.csv"
F_ACC = "data/usaspending/fileb_dod_fy2025_classes_by_account.csv"
F_SUB = "data/usaspending/fileb_dod_fy2025_classes_by_account_subaccount.csv"
F_MAN = "data/usaspending/fileb_raw_manifest.csv"
F_APP = "data/appendix/appendix_fy2027_civilian_by_account.csv"
F_OP8 = "data/op8/dod_summary_fy2025.csv"
F_CMP = "data/op8/fte_by_component_fy2025.csv"
F_REC = "data/reconciliation/appendix_vs_op8_fy2025_oc_v1.2.csv"
F_KB = "docs/knowledge_base_v1.1.md"
OUT = "data/reconciliation"
OUT_A = f"{OUT}/fileb_rdte_army_fy2024-2026_{VERSION}.csv"
OUT_DIST = f"{OUT}/fileb_distribution_fy2025_{VERSION}.csv"
OUT_VS = f"{OUT}/fileb_vs_appendix_op8_fy2025_{VERSION}.csv"
OUT_EXCL = f"{OUT}/fileb_excluded_accounts_fy2025_{VERSION}.csv"

CLS = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
CLS_NO118 = ("11.1", "11.3", "11.5", "12.1", "13.0")
MLN = D(1000000)
G_FY2026 = D(str(civcalc.fiscal_year_raise(1.0, 2.0))) / 100   # 1,25 % (как в tools/reconcile_appendix_op8.py)
G_FY2027 = D(str(civcalc.fiscal_year_raise(0.0, 1.0))) / 100   # 0,25 %
RATE_LO, RATE_HI = D(120), D(185)                               # тыс. долл. (методика OP-8, табл. 6.1)

DOC_APP = "«Приложение к бюджету правительства США на 2027 фин. г.», глава «Министерство войны» (Department of War)"
DOC_OVW = "«Обзор статьи „БП и МТО войск“» на 2027 фин. г., сводная форма OP-8 МО, 2025 фин. г. (факт), с. 127 файла"
DOC_FB = "USAspending.gov, File B, 2025 фин. г., период 12 (выгрузка 03.12.2026)"

# ----------------------------------------------------------------------------- статьи бюджета (отнесение счетов)
ART_ACCOUNTS = {
    # регулярные силы и общеминистерские организации: 6 основных счетов «БП и МТО» + 097-0104 и 021-2099 —
    # набор, воспроизводящий строку табл. 6.2 (67 559,0); 097-0107 (Генеральный инспектор) в табл. 6.2 — в «прочих»
    "OM_ACT": ["021-2020", "017-1804", "017-1106", "057-3400", "057-3410", "097-0100", "097-0104", "021-2099"],
    "OM_RES": ["021-2080", "017-1806", "017-1107", "057-3740", "021-2065", "057-3840"],
    "RDTE": ["021-2040", "017-1319", "057-3600", "057-3620", "097-0400", "097-0460", "097-0402", "097-0403", "097-3007"],
    "DHP": ["097-0130"],
    "MILCON": ["017-1205", "017-1235", "021-2050", "021-2085", "021-2086", "057-3300", "057-3730", "057-3830",
               "097-0500", "097-0510", "097-0512", "097-0516", "097-0803", "097-0804", "097-5193"],
    "FH": ["017-0730", "017-0735", "021-0720", "021-0725", "057-0740", "057-0745", "097-0765", "097-0834", "097-0836"],
    "FUNDS": ["097-4930", "097-4931", "097-4932", "097-4950", "097-4555", "017-4557"],
    "MILPERS": ["021-2010", "021-2060", "021-2070", "017-1453", "017-1405", "017-1105", "017-1108", "057-3500",
                "057-3510", "057-3700", "057-3850", "017-1000", "017-1001", "017-1002", "017-1003", "021-1004",
                "021-1005", "021-1006", "057-1007", "057-1008", "057-1009", "057-1010"],
    "RET": ["097-0040", "097-8097", "097-0850", "097-5472", "097-0041"],
    "EDU": ["097-8098"],
}
ART_OF = {a: k for k, v in ART_ACCOUNTS.items() for a in v}
ART_LABEL = {
    "OM": "«БП и МТО войск», всего",
    "OM_ACT": "«БП и МТО войск»: регулярные силы и общеминистерские организации",
    "OM_RES": "«БП и МТО войск»: резервные компоненты и Национальная гвардия",
    "RDTE": "«НИОКР»",
    "DHP": "«Программа здравоохранения МО»",
    "MILCON": "«Строительство военных объектов»",
    "FH": "«Жилищное обеспечение»",
    "OTHER": "«Закупки ВВТ» и прочие программы",
    "NOFUNDS": "Итого без оборотных и управленческих фондов (распределение по статьям)",
    "FUNDS": "«Оборотные и управленческие фонды»",
    "TOTAL": "Всего (с оборотными и управленческими фондами)",
    "MILPERS": "Справочно: «Содержание военнослужащих» (исключается)",
    "RET": "Справочно: фонды пенсионного и медицинского обеспечения военнослужащих (исключаются)",
    "EDU": "Справочно: фонд образовательных льгот военнослужащих 097-8098 (исключается)",
    "PX": "Справочно: прочие счета и строки, исключаемые только в варианте Р",
}
FUND_SUB_LABEL = {
    "001": "оборотный фонд СВ (097-4930.001)", "002": "оборотный фонд ВМС (097-4930.002)",
    "003": "оборотный фонд ВВС (097-4930.003)", "004": "оборотный фонд, Агентство продовольственных магазинов (097-4930.004)",
    "005": "оборотный фонд общеминистерских организаций (097-4930.005)", "000": "097-4930.000 (без подсчёта)",
}
# Ожидаемые значения табл. 6.2 базы знаний: (ключ, подпись строки в файле, значение, доля с фондами, доля без фондов)
KB62 = [
    ("OM", "| «БП и МТО войск», всего |", D("75854.9"), D("61.7"), D("79.7")),
    ("OM_ACT", "| регулярные силы и общеминистерские организации |", D("67559.0"), D("55.0"), D("71.0")),
    ("OM_RES", "| резервные компоненты и национальная гвардия |", D("8295.9"), D("6.7"), D("8.7")),
    ("FUNDS", "| «Оборотные и управленческие фонды» |", D("27755.0"), D("22.6"), None),
    ("RDTE", "| «НИОКР» | 10", D("10351.2"), D("8.4"), D("10.9")),
    ("DHP", "| «Программа здравоохранения МО» | 76", D("7618.7"), D("6.2"), D("8.0")),
    ("MILCON", "| «Строительство военных объектов» | 5", D("595.4"), D("0.5"), D("0.6")),
    ("FH", "| «Жилищное обеспечение» | 2", D("271.5"), D("0.2"), D("0.3")),
    ("OTHER", "| «Закупки ВВТ» и прочие программы |", D("499.5"), D("0.4"), D("0.5")),
    ("TOTAL", "| **Всего** | **122 946,1**", D("122946.1"), D("100"), D("100")),
]
KB62_NOFUNDS = D("95191.1")
KB_CLASSES = {"11.1": (D("81255.4"), D("66.1")), "11.3": (D("2339.2"), D("1.9")), "11.5": (D("5624.9"), D("4.6")),
              "11.8": (D("258.4"), D("0.2")), "12.1": (D("33403.2"), D("27.2")), "13.0": (D("65"), D("0.1"))}
KB_CLASSES_NOFUNDS = {"11.1": D("66.4"), "12.1": D("27.1")}


# ============================================================================= утилиты
def p(path):
    return ROOT / path


def read_csv(path):
    """Строки CSV с номером физической строки файла (заголовок — строка 1)."""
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


def q(v, places):
    if v is None:
        return ""
    return format(D(v).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP), "f")


def pct(a, b):
    return None if (b is None or b == 0 or a is None) else (D(a) - D(b)) / D(b) * 100


def share(a, b):
    return None if not b else D(a) / D(b) * 100


def t_bln(v):
    return "" if v is None else f"{r(D(v) / 1000, 1)} млрд долл."


def t_mln(v):
    return "" if v is None else f"{r(v, 1)} млн долл."


def t_pct(v):
    return "" if v is None else f"{r(v, 1)} %"


def t_rate(v):
    return "" if v is None else f"{r(v, 1)} тыс. долл."


def t_fte(v):
    return "" if v is None else f"{r(D(v) / 1000, 1)} тыс. чел."


def t_n(v):
    return "" if v is None else f"{r(v, 0)} чел."


def t_ratio(v):
    return "" if v is None else r(v, 2)


FMT = {"bln": (t_bln, 8), "mln": (t_mln, 8), "pct": (t_pct, 4), "rate": (t_rate, 3), "fte": (t_fte, 0),
       "n": (t_n, 0), "ratio": (t_ratio, 4)}


# ============================================================================= загрузка и проверка данных
MAN = {x["file"]: x for x in read_csv(F_MAN)}
RAW_DOD = next(f for f in MAN if "fy2025_dod_097" in f and f.endswith(".csv"))
if not p(RAW_DOD).exists():
    sys.exit(f"Нет сырого файла {RAW_DOD} (каталог в .gitignore). Получение — data/usaspending/README.md, раздел «Как получено».")
if sha256(p(RAW_DOD)) != MAN[RAW_DOD]["sha256"]:
    sys.exit(f"SHA-256 {RAW_DOD} не совпадает с {F_MAN}")
RAW_SHORT = f"{RAW_DOD} (SHA-256 {MAN[RAW_DOD]['sha256'][:12]}…)"

ACC = [x for x in read_csv(F_ACC)]
ACC_TOTAL = next(x for x in ACC if x["row_type"] == "total")
ACC = {x["federal_account_symbol"]: x for x in ACC if x["row_type"] == "account"}
SUB = [x for x in read_csv(F_SUB) if x["row_type"] == "account_subaccount"]
SUMROWS = read_csv(F_SUM)
ROWS = read_csv(F_ROWS)
APP = read_csv(F_APP)
OP8 = {(x["funding"], x["row"]): x for x in read_csv(F_OP8)}
CMP = {(x["dimension"], x["org"]): x for x in read_csv(F_CMP)}
REC = {x["id"]: x for x in read_csv(F_REC)}
KB_LINES = [s.replace("\xa0", " ") for s in (p(F_KB)).read_text(encoding="utf-8").splitlines()]   # неразрывные пробелы → пробел


def cval(row, c, fs):
    return D(row[f"oc{c.replace('.', '_')}_{fs}"])


# контроль: сумма подсчётов = счёт; сумма счетов = контрольная строка
for a, row in ACC.items():
    subs = [s for s in SUB if s["federal_account_symbol"] == a]
    for c in CLS:
        for fs in ("D", "R"):
            assert sum(cval(s, c, fs) for s in subs) == cval(row, c, fs), (a, c, fs)
for col in ("oc11_13_D", "oc11_13_R", "all_classes_total"):
    assert sum(D(x[col]) for x in ACC.values()) == D(ACC_TOTAL[col]), col

# --- сырая выгрузка МО: функция бюджета; детализация для диагностики
FUNC = {}                      # счёт → (функция, подфункция)
RAW = []                       # строки классов 11.1–13.0 и счетов военнослужащих (с номером строки)
RAW_KEEP_ACC = {"017-1453", "017-1405", "097-4930", "021-2040", "017-1319", "057-3600", "057-3620", "097-0400"}
MILP_ACC = set(ART_ACCOUNTS["MILPERS"])
with open(p(RAW_DOD), encoding="utf-8", newline="") as f:
    rd = csv.DictReader(f)
    for x in rd:
        fa = x["federal_account_symbol"]
        fn = (x["budget_function"], x["budget_subfunction"])
        assert FUNC.setdefault(fa, fn) == fn, (fa, fn)
        if fa in RAW_KEEP_ACC or fa in MILP_ACC or x["object_class_code"] in CLS:
            RAW.append({
                "line": rd.line_num, "fa": fa, "sub": x["sub_account_code"], "tas": x["treasury_account_symbol"],
                "pa": x["program_activity_code"], "pan": x["program_activity_name"], "oc": x["object_class_code"],
                "fs": x["direct_or_reimbursable_funding_source"], "rep": x["reporting_agency_name"],
                "obl": D(x["obligations_incurred"] or 0), "out": D(x["gross_outlay_amount_FYB_to_period_end"] or 0),
                "dlv_unpaid": D(x["obligations_delivered_orders_unpaid_total"] or 0),
                "u4901": D(x["USSGL490100_delivered_orders_obligations_unpaid"] or 0),
                "undlv_unpaid": D(x["obligations_undelivered_orders_unpaid_total"] or 0),
            })
SUBF_051 = "Department of Defense-Military"


def raw_sum(pred, field="obl"):
    rows = [x for x in RAW if pred(x)]
    return sum((x[field] for x in rows), Z) / MLN, rows


def raw_lines(rows, k=4, field="out"):
    top = sorted(rows, key=lambda x: -abs(x[field]))[:k]
    return "; ".join(f"стр. {x['line']} ({x['tas']}, {x['pan'][:34]}, {x['oc']} {x['fs']}: обяз. {r(x['obl'] / MLN, 1)}, "
                     f"касс. {r(x['out'] / MLN, 1)})" for x in top)


# --- «Приложение к бюджету»
OCA = defaultdict(dict)        # (год, счёт) → {(блок, строка): (значение, строка csv, стр. файла, печ. стр.)}
for x in APP:
    if x["id_code"].split("-")[2] != "0":
        continue
    OCA[(x["year"], x["account_code"])][(x["block"], x["line"])] = (D(x["value"]), x["_line"], x["page"], x["printed_page"])
APP_GROUP = {x["account_code"]: x["group"] for x in APP}


def av(acc, block, line, year="2025"):
    v = OCA[(year, acc)].get((block, line))
    return v[0] if v else Z


def asrc(acc, items, year="2025"):
    """Адрес значений Приложения: страница файла / печатная, строки набора."""
    got = [OCA[(year, acc)].get(k) for k in items]
    got = [g for g in got if g]
    if not got:
        return f"{DOC_APP}; {F_APP}: счёт {acc}, {year} — строк нет (прочерк/нет блока)"
    pages = sorted({(g[2], g[3]) for g in got})
    lines = sorted({g[1] for g in got})
    pg = ", ".join(f"с. {a} файла / {b} печ." for a, b in pages)
    return f"{DOC_APP}, {pg}; {F_APP}, строки {', '.join(map(str, lines))} (счёт {acc}, {year})"


def acls(acc, block="direct", classes=CLS, year="2025"):
    return sum((av(acc, block, c, year) for c in classes), Z)


def op8(funding, row, col):
    return D(OP8[(funding, row)][col])


def op8src(funding, row, col):
    return f"{DOC_OVW}; {F_OP8}, строка {OP8[(funding, row)]['_line']} (funding={funding}, row={row}), столбец {col}"


def kb_line(label):
    for i, s in enumerate(KB_LINES, start=1):
        if s.startswith(label):
            return i, s
    raise SystemExit(f"Не найдена строка табл. 6.2: {label}")


def kb_src(i):
    return f"{F_KB}, строка {i} (табл. 6.2)"


def recsrc(rid):
    return f"{F_REC}, строка {REC[rid]['_line']} (id {rid})"


# ============================================================================= строки выходных таблиц
COLS = ["id", "раздел", "разрез", "показатель", "формула", "год_статус", "A_значение", "A_единица", "A_источник",
        "B_значение", "B_единица", "B_источник", "разница_A_минус_B", "разница_проц", "допуск", "основание_допуска", "статус", "код",
        "пояснение", "A_для_текста", "B_для_текста", "разница_для_текста"]
UNIT = {"bln": "млн долл.", "mln": "млн долл.", "pct": "%", "rate": "тыс. долл. на одного служащего", "fte": "чел.",
        "n": "чел.", "ratio": "отношение"}


def add(rows, rid, section, cut, ind, formula, ystat, a, a_src, b=None, b_src="—", fmt="bln", tol=None, code="",
        expl="", status=None, b_fmt=None):
    """tol: None (справочно); ('pct', x) — |%| ≤ x; ('pp', x) — |A − B| ≤ x п. п.; ('range', lo, hi) — A в диапазоне;
    ('abs', x[, подпись]) — |A − B| ≤ x (воспроизведение; подпись по умолчанию — «округление значения базы знаний»)."""
    b_fmt = b_fmt or fmt
    tf, places = FMT[fmt]
    tfb, places_b = FMT[b_fmt]
    diff = None if (a is None or b is None) else D(a) - D(b)
    dp = pct(a, b) if (b is not None and fmt not in ("pct", "ratio")) else None
    tol_txt = "—"
    if tol is None:
        st = status or "справочно"
    elif tol[0] == "pct":
        tol_txt = f"±{r(tol[1], 0)} %"
        st = status or ("в допуске" if abs(dp) <= tol[1] else "вне допуска")
    elif tol[0] == "pp":
        tol_txt = f"±{r(tol[1], 1)} п. п."
        st = status or ("в допуске" if abs(diff) <= tol[1] else "вне допуска")
    elif tol[0] == "range":
        tol_txt = f"{r(tol[1], 0)}–{r(tol[2], 0)} тыс. долл."
        st = status or ("в диапазоне" if tol[1] <= D(a) <= tol[2] else ("выше диапазона" if D(a) > tol[2] else "ниже диапазона"))
    elif tol[0] == "abs":
        tol_txt = f"±{q(tol[1], 2)} ({tol[2] if len(tol) > 2 else 'округление значения базы знаний'})"
        st = status or ("воспроизводится" if abs(diff) <= tol[1] else "не воспроизводится")
    if diff is None:
        dtxt = ""
    elif fmt in ("pct",):
        dtxt = f"{r(diff, 1)} п. п."
    elif fmt == "ratio":
        dtxt = r(diff, 2)
    else:
        dtxt = tf(diff) + ("" if dp is None else f" ({r(dp, 1)} % от B)")
    rows.append({
        "id": rid, "раздел": section, "разрез": cut, "показатель": ind, "формула": formula, "год_статус": ystat,
        "A_значение": q(a, places), "A_единица": UNIT[fmt], "A_источник": a_src,
        "B_значение": q(b, places_b) if b is not None else "", "B_единица": UNIT[b_fmt] if b is not None else "",
        "B_источник": b_src, "разница_A_минус_B": q(diff, places) if diff is not None else "",
        "разница_проц": q(dp, 4) if dp is not None else "", "допуск": tol_txt, "статус": st, "код": code,
        "пояснение": expl, "A_для_текста": tf(a) if a is not None else "", "B_для_текста": tfb(b) if b is not None else "",
        "разница_для_текста": dtxt,
    })
    return rows[-1]


def write(path, cols, rows):
    full = p(path)
    if full.exists() and not os.environ.get("FILEB_RECON_OVERWRITE"):
        sys.exit(f"{path} уже существует; FILEB_RECON_OVERWRITE=1 — пересоздать (правило проекта: старое не трогать)")
    with open(full, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for x in rows:
            w.writerow({k: str(x.get(k, "")).replace("долл..", "долл.") for k in cols})


# ============================================================================= общие величины
T3k, T5k = op8("T", "T3", "k_comp_benefits") / 1000, op8("T", "T5", "k_comp_benefits") / 1000
T1Dk, T1Rk = op8("D", "T1", "k_comp_benefits") / 1000, op8("R", "T1", "k_comp_benefits") / 1000
BFPk, T4k = op8("T", "BFP", "k_comp_benefits") / 1000, op8("T", "T4", "k_comp_benefits") / 1000
T3c = op8("T", "T3", "c_fte")
P_T3 = op8("T", "T3", "j_benefits") / op8("T", "T3", "d_basic") * 100
O_T3 = op8("T", "T3", "h_variables") / op8("T", "T3", "d_basic") * 100
P_T1 = op8("T", "T1", "j_benefits") / op8("T", "T1", "d_basic") * 100
O_T1 = op8("T", "T1", "h_variables") / op8("T", "T1", "d_basic") * 100
N_T3 = op8("T", "T3", "k_comp_benefits") / T3c          # тыс. долл. на одного служащего

# --- оценка E1 по счетам (формула (3) методики; та же логика, что в tools/reconcile_appendix_op8.py)
MILP_APP = {a for (y, a) in OCA if APP_GROUP.get(a) == "Military Personnel"}
FUND_APP = {a for (y, a) in OCA if APP_GROUP.get(a) == "Revolving and Management Funds"}
NONREV_R = sorted(a for (y, a) in OCA if y == "2025" and a not in MILP_APP and a not in FUND_APP
                  and av(a, "reimbursable", "2001") > 0)
E1 = {}
for a in NONREV_R:
    f1, f2 = av(a, "direct", "1001"), av(a, "reimbursable", "2001")
    if f1 and acls(a, "direct", CLS_NO118):
        E1[a] = f2 * acls(a, "direct", CLS_NO118) / f1
    else:                      # нет прямых классов («Строительство военных объектов» СВ): средняя ставка T3 формы OP-8
        E1[a] = f2 * N_T3 / 1000
E1_TOT = sum(E1.values(), Z)
assert abs(E1_TOT - D(REC["O6.1"]["A_значение"])) < D("0.0005"), (E1_TOT, REC["O6.1"]["A_значение"])
assert len(NONREV_R) == 15, NONREV_R

# --- оценка E2 (оборотный фонд ВМС; формула прежней сверки) — для проверки трактовки A01
NW = "097-4930.002"
f25, f26, f27 = (av(NW, "reimbursable", "2001", y) for y in ("2025", "2026", "2027"))
nw25 = acls(NW, "reimbursable", CLS_NO118, "2025")
E2 = sum((f25 * av(NW, "reimbursable", c, "2026") / f26 / (1 + G_FY2026) - av(NW, "reimbursable", c, "2025")
          for c in CLS_NO118), Z)
E2_LO = f25 * N_T3 / 1000 - nw25
E2_HI = f25 * acls(NW, "reimbursable", CLS_NO118, "2027") / f27 / (1 + G_FY2026) / (1 + G_FY2027) - nw25
assert abs(E2 - D(REC["O6.2"]["A_значение"])) < D("0.0005"), (E2, REC["O6.2"]["A_значение"])

# ============================================================================= ЗАДАЧА A: 021-2040
A_ROWS = []
ACC_A = "021-2040"
SUMIDX = {(x["fiscal_year"], x["class_group"], x["funding_source"]): x for x in SUMROWS}


def fb_sum(fy, grp, fs, field="obligations_incurred_mln"):
    x = SUMIDX[(fy, grp, fs)]
    return D(x[field]), f"{F_SUM}, строка {x['_line']} (фин. г. {fy}, {grp}, {fs or 'без признака'}, {field})"


def fb_sum_src(fy, grp, fss, field="obligations_incurred_mln"):
    return f"{F_SUM}, строки " + ", ".join(str(SUMIDX[(fy, grp, fs)]["_line"]) for fs in fss) + \
        f" (фин. г. {fy}, {grp}, {'+'.join(fss)}, {field})"


YS = {"2024": "2024 фин. г. — факт", "2025": "2025 фин. г. — факт", "2026": "2026 фин. г. — факт (File B; данные на 16.11.2026 могут уточняться)"}
S = "A1. 2025 фин. г.: File B против «Приложения к бюджету»"
n1001, n2001 = av(ACC_A, "direct", "1001"), av(ACC_A, "reimbursable", "2001")
add(A_ROWS, "A1.1", S, "021-2040", "строка 1001 «Приложения» (прямое финансирование) — проверка значения задания",
    "значение набора", "2025 фин. г. — факт", n1001, asrc(ACC_A, [("direct", "1001")]), D(3961), "задание координатора: 1001 = 3961",
    "n", ("abs", D(0)), "—", "Подтверждено набором.", status="подтверждено" if n1001 == 3961 else "не подтверждено")
add(A_ROWS, "A1.2", S, "021-2040", "строка 2001 «Приложения» (возмездное финансирование) — проверка значения задания",
    "значение набора", "2025 фин. г. — факт", n2001, asrc(ACC_A, [("reimbursable", "2001")]), D(14423), "задание координатора: 2001 = 14 423",
    "n", ("abs", D(0)), "—", "Подтверждено набором.", status="подтверждено" if n2001 == 14423 else "не подтверждено")
fbD = {c: fb_sum("2025", c, "D") for c in CLS}
fbR = {c: fb_sum("2025", c, "R") for c in CLS}
for i, c in enumerate(CLS, start=1):
    a, src = fbD[c]
    b = av(ACC_A, "direct", c)
    add(A_ROWS, f"A1.3.{i}", S, "021-2040, прямое финансирование", f"класс {c}: File B (D) против прямых обязательств «Приложения»",
        "Σ obligations_incurred по строкам класса, D", "2025 фин. г. — факт", a, src, b,
        asrc(ACC_A, [("direct", c)]) if OCA[("2025", ACC_A)].get(("direct", c)) else f"{DOC_APP}: класса {c} у 021-2040 нет (0)",
        "mln", None, "", "")
D_A, D_A_src = fb_sum("2025", "11.1–13.0", "D")
R_A, R_A_src = fb_sum("2025", "11.1–13.0", "R")
T_A, T_A_src = fb_sum("2025", "11.1–13.0", "D+R+не указано")
APP_D_A = acls(ACC_A)
add(A_ROWS, "A1.4", S, "021-2040, прямое финансирование", "классы 11.1–13.0: File B (D) против прямых классов «Приложения»",
    "Σ_k A_k^D (File B) против Σ_k A_k^D (Приложение)", "2025 фин. г. — факт", D_A, D_A_src, APP_D_A,
    asrc(ACC_A, [("direct", c) for c in CLS]), "mln", ("pct", 3), "Ош?/Ф",
    "Вне допуска (+135 %). Итоги прямых обязательств всех классов совпадают (A1.7), различается распределение по классам: "
    "в File B к классу 11.1 по научно-техническим программам (0001–0003) отнесено 690,8 млн долл. обязательств, которые не "
    "ведут себя как оплата труда (кассовые расходы — 25 %, класс 12.1 — 7 % окладов; A3.1–A3.3). Ош? — подтверждается "
    "бюджетным обоснованием «НИОКР» СВ или отчётностью SF-133.")
add(A_ROWS, "A1.5", S, "021-2040, возмездное финансирование", "классы 11.1–13.0: File B (R) против оценки E1",
    "E1 = N^R · A^D / N^D (формула (3)) против Σ_k A_k^R (File B)", "2025 фин. г. — факт (E1 — оценка по факту)", R_A, R_A_src,
    E1[ACC_A], recsrc("O6.1") + f"; пересчёт: 2001 × классы direct (без 11.8) / 1001 = {n2001} × {acls(ACC_A, 'direct', CLS_NO118)} / {n1001}",
    "mln", ("pct", 10), "Ф/М",
    "File B на 17,5 % больше E1: возмездная оплата на одного служащего по File B — 206,1 тыс. долл. против 175,5 по прямым "
    "классам Приложения (допущение E1 о равенстве ставок не подтверждается). Допуск ±10 % принят расчётчиком (для оценки E1 "
    "в методике не установлен).")
R99_A = av(ACC_A, "reimbursable", "99.0")
Rall_A, Rall_src = fb_sum("2025", "все классы", "R")
Dall_A, Dall_src = fb_sum("2025", "все классы", "D")
Tall_A, Tall_src = fb_sum("2025", "все классы", "D+R+не указано")
add(A_ROWS, "A1.6", S, "021-2040, возмездное финансирование", "все классы R (File B) против строки 99.0 «Возмездные обязательства»",
    "Σ всех классов R против строки 99.0", "2025 фин. г. — факт", Rall_A, Rall_src, R99_A, asrc(ACC_A, [("reimbursable", "99.0")]),
    "mln", ("pct", 3), "М", "Итоги совпадают в пределах 0,7 %: File B включает и истёкшие TAS, строки 99.0 и 99.9 «Приложения» — только "
    "неистёкшие счета (unexpired accounts); по неистёкшим TAS File B совпадает со строками «Приложения» (A1.15).")
add(A_ROWS, "A1.7", S, "021-2040, прямое финансирование", "все классы D (File B) против строки 99.0 «Прямые обязательства»",
    "Σ всех классов D против строки 99.0", "2025 фин. г. — факт", Dall_A, Dall_src, av(ACC_A, "direct", "99.0"),
    asrc(ACC_A, [("direct", "99.0")]), "mln", ("pct", 3), "М", "Итоги совпадают; разница — истёкшие TAS (A1.15). Расхождение классов 11.1–13.0 "
    "(A1.4) — в распределении обязательств по классам, а не в их объёме.")
add(A_ROWS, "A1.8", S, "021-2040, всего", "все классы D+R (File B) против строки 99.9 «Новые обязательства, всего»",
    "Σ всех классов против строки 99.9", "2025 фин. г. — факт", Tall_A, Tall_src, av(ACC_A, "total", "99.9"),
    asrc(ACC_A, [("total", "99.9")]), "mln", ("pct", 3), "М", "Двойного счёта по счетам Казначейства (TAS) разных лет нет; разница — истёкшие TAS (A1.15).")
# неистёкшие и истёкшие TAS (п. 10 акта): строка 99.9 — Total new obligations, unexpired accounts («Приложение», с. 65 / 299 печ.)
unexp = defaultdict(lambda: Z)
for x in ROWS:
    if x["fiscal_year"] != "2025" or x["federal_account_symbol"] != ACC_A:
        continue
    ue = x["availability_type_code"] == "X" or (x["ending_period_of_availability"] and int(x["ending_period_of_availability"]) >= 2025)
    fs = x["direct_or_reimbursable_funding_source"]
    v = D(x["obligations_incurred"]) / MLN
    unexp[(fs, ue, "all")] += v
    if x["object_class_code"] in CLS:
        unexp[(fs, ue, "cls")] += v
assert abs(unexp[("D", True, "all")] + unexp[("D", False, "all")] - Dall_A) < D("0.000001")
assert abs(unexp[("R", True, "all")] + unexp[("R", False, "all")] - Rall_A) < D("0.000001")
UNEXP_SRC = (f"{F_ROWS}: фин. г. 2025, счёт 021-2040, все классы; неистёкшие TAS — ending_period_of_availability ≥ 2025 "
             "или availability_type_code = X (бессрочные)")
add(A_ROWS, "A1.15.D", S, "021-2040, прямое финансирование, неистёкшие TAS", "все классы D (File B, неистёкшие TAS) против строки 99.0 «Прямые обязательства»",
    "Σ всех классов D (неистёкшие TAS) против строки 99.0", "2025 фин. г. — факт", unexp[("D", True, "all")], UNEXP_SRC,
    av(ACC_A, "direct", "99.0"), asrc(ACC_A, [("direct", "99.0")]), "mln", ("pct", 3), "О", "Совпадает с точностью до округления «Приложения» (млн долл.).")
add(A_ROWS, "A1.15.R", S, "021-2040, возмездное финансирование, неистёкшие TAS", "все классы R (File B, неистёкшие TAS) против строки 99.0 «Возмездные обязательства»",
    "Σ всех классов R (неистёкшие TAS) против строки 99.0", "2025 фин. г. — факт", unexp[("R", True, "all")], UNEXP_SRC,
    R99_A, asrc(ACC_A, [("reimbursable", "99.0")]), "mln", ("pct", 3), "О", "Совпадает с точностью до округления «Приложения».")
add(A_ROWS, "A1.15.T", S, "021-2040, всего, неистёкшие TAS",
    "все классы D + R (File B, неистёкшие TAS) против строки 99.9 «Новые обязательства, всего, неистёкшие счета» (Total new obligations, unexpired accounts)",
    "Σ всех классов (неистёкшие TAS) против строки 99.9", "2025 фин. г. — факт", unexp[("D", True, "all")] + unexp[("R", True, "all")], UNEXP_SRC,
    av(ACC_A, "total", "99.9"), asrc(ACC_A, [("total", "99.9")]), "mln", ("pct", 3), "О",
    "Строка 99.9 охватывает только неистёкшие счета; остаток A1.8 — истёкшие TAS (A1.15.exp).")
add(A_ROWS, "A1.15.exp", S, "021-2040, истёкшие TAS", "все классы D + R, истёкшие TAS (File B)", "Σ всех классов (истёкшие TAS)",
    "2025 фин. г. — факт", unexp[("D", False, "all")] + unexp[("R", False, "all")], UNEXP_SRC.replace("неистёкшие TAS —", "истёкшие TAS — прочие; неистёкшие —"),
    fmt="mln", code="М",
    expl=f"D {t_mln(unexp[('D', False, 'all')])}, R {t_mln(unexp[('R', False, 'all')])}. Классы 11.1–13.0 почти целиком — в неистёкших TAS: "
         f"D {t_mln(unexp[('D', True, 'cls')])} из {t_mln(unexp[('D', True, 'cls')] + unexp[('D', False, 'cls')])}, "
         f"R {t_mln(unexp[('R', True, 'cls')])} из {t_mln(unexp[('R', True, 'cls')] + unexp[('R', False, 'cls')])}.")
add(A_ROWS, "A1.9", S, "021-2040, возмездное финансирование", "доля классов 11.1–13.0 в возмездных обязательствах: File B против E1 / 99.0",
    "Σ_k A_k^R / Σ всех классов R; E1 / A^99.0", "2025 фин. г. — факт", share(R_A, Rall_A), R_A_src + "; " + Rall_src,
    share(E1[ACC_A], R99_A), recsrc("O6.1") + "; " + asrc(ACC_A, [("reimbursable", "99.0")]), "pct", None, "Ф", "")
rateD, rateR, rateT = D_A / n1001 * 1000, R_A / n2001 * 1000, T_A / (n1001 + n2001) * 1000
rate_app = APP_D_A / n1001 * 1000
ftesrc = asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")])
add(A_ROWS, "A1.10", S, "021-2040, прямое финансирование", "стоимость содержания одного служащего по File B (D / 1001)",
    "c^D = A^D / N^D", "2025 фин. г. — факт", rateD, D_A_src + "; " + ftesrc, fmt="rate", tol=("range", RATE_LO, RATE_HI),
    code="Ош?/Ф", expl="Нереалистично высокая (413 тыс. долл.): классы D File B и численность 1001 Приложения не соответствуют друг другу.")
add(A_ROWS, "A1.11", S, "021-2040, возмездное финансирование", "стоимость содержания одного служащего по File B (R / 2001)",
    "c^R = A^R / N^R", "2025 фин. г. — факт", rateR, R_A_src + "; " + ftesrc, fmt="rate", tol=("range", RATE_LO, RATE_HI),
    code="М", expl="Выше диапазона на 21 тыс. долл.; структура выплат R нормальна (A3.6).")
add(A_ROWS, "A1.12", S, "021-2040, всего", "стоимость содержания одного служащего по File B ((D + R) / (1001 + 2001))",
    "c = (A^D + A^R) / (N^D + N^R)", "2025 фин. г. — факт", rateT, T_A_src + "; " + ftesrc, fmt="rate",
    tol=("range", RATE_LO, RATE_HI), code="Ош?/М",
    expl="Выше диапазона; разложение причин — раздел A3. Наиболее устойчивая оценка — по сумме D + R (разделение D/R в File B ненадёжно).")
add(A_ROWS, "A1.13", S, "021-2040, прямое финансирование", "стоимость содержания по прямым классам «Приложения» (= ставка E1)",
    "A^D(Прил.) / N^D", "2025 фин. г. — факт", rate_app, asrc(ACC_A, [("direct", c) for c in CLS] + [("direct", "1001")]),
    fmt="rate", tol=("range", RATE_LO, RATE_HI), code="—", expl="Совпадает с O3.rate.RDTE-A прежней сверки (175,5).")
add(A_ROWS, "A1.14", S, "021-2040, всего", "классы 11.1–13.0 File B (D + R) против прямых классов «Приложения» + E1",
    "A^D + A^R (File B) против A^D(Прил.) + E1", "2025 фин. г. — факт", T_A, T_A_src, APP_D_A + E1[ACC_A],
    asrc(ACC_A, [("direct", c) for c in CLS]) + "; " + recsrc("O6.1"), "mln", ("pct", 5), "Ош?/М",
    "File B больше на 1,4 млрд долл. (42,9 %): 0,52–0,57 млрд — по оценкам (а) и (б) обязательства класса 11.1, не являющиеся "
    "оплатой труда (A3.4); остальное (0,8–0,9 млрд, A4.2) — более высокая стоимость содержания служащих «НИОКР», чем "
    "предполагает E1 (A3.9, A3.10).")

# --- A2. Динамика
S = "A2. Динамика 2024–2026 фин. гг.: File B против численности «Приложения»; аномалия A05"
dyn = {}
for fy in ("2024", "2025", "2026"):
    for fs, lab in (("D", "прямое"), ("R", "возмездное"), ("D+R+не указано", "всего")):
        v, src = fb_sum(fy, "11.1–13.0", fs)
        dyn[(fy, fs)] = v
        add(A_ROWS, f"A2.1.{fy}.{fs[0] if fs != 'D+R+не указано' else 'T'}", S, f"021-2040, {lab}",
            f"классы 11.1–13.0, File B ({fs if fs != 'D+R+не указано' else 'D + R'})", "Σ obligations_incurred", YS[fy], v, src, fmt="bln")
for fy in ("2025", "2026", "2027"):
    st = {"2025": "2025 фин. г. — факт", "2026": "2026 фин. г. — оценка", "2027": "2027 фин. г. — запрос"}[fy]
    for blk, line in (("direct", "1001"), ("reimbursable", "2001")):
        add(A_ROWS, f"A2.2.{fy}.{line}", S, "021-2040", f"строка {line} «Приложения»", "значение набора", st,
            av(ACC_A, blk, line, fy), asrc(ACC_A, [(blk, line)], fy), fmt="n")
    add(A_ROWS, f"A2.3.{fy}", S, "021-2040, прямое финансирование", "прямые классы 11.1–13.0 «Приложения»", "Σ_k A_k^D", st,
        acls(ACC_A, "direct", CLS, fy), asrc(ACC_A, [("direct", c) for c in CLS], fy), fmt="bln")


def ch(a, b):
    return (D(b) / D(a) - 1) * 100


for fs, lab in (("D", "прямое"), ("R", "возмездное"), ("D+R+не указано", "всего")):
    add(A_ROWS, f"A2.4.{fs[0] if fs != 'D+R+не указано' else 'T'}", S, f"021-2040, {lab}",
        "изменение классов 11.1–13.0 File B, 2026 к 2025 фин. г., % — против изменения численности «Приложения»",
        "A_2026 / A_2025 − 1; N_2026 / N_2025 − 1", "2026 фин. г. (File B — факт; Приложение — оценка) к 2025 (факт)",
        ch(dyn[("2025", fs)], dyn[("2026", fs)]), fb_sum_src("2025", "11.1–13.0", [fs]) + "; " + fb_sum_src("2026", "11.1–13.0", [fs]),
        ch(*(av(ACC_A, "direct", "1001", y) for y in ("2025", "2026"))) if fs == "D" else
        ch(*(av(ACC_A, "reimbursable", "2001", y) for y in ("2025", "2026"))) if fs == "R" else
        ch(*(av(ACC_A, "direct", "1001", y) + av(ACC_A, "reimbursable", "2001", y) for y in ("2025", "2026"))),
        asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")], "2026") + "; " + ftesrc, "pct", None, "В/Ф",
        {"D": "Приложение: прямая численность +42,7 %; File B: прямые классы −21,0 % без поправки. В 2025 фин. г. прямые классы "
              "включают 0,52–0,57 млрд долл. обязательств, не являющихся оплатой труда (A3.4); с поправкой прямые классы растут на "
              "15,8–21,5 % (A2.9). Разделение D/R за 2026 фин. г. ненадёжно (A3.1.2026.*, A3.2.2026.*).",
         "R": "Приложение: возмездная численность −40,2 %; File B: возмездные классы −4,2 % — возмездная оплата почти не изменилась.",
         "D+R+не указано": "Численность всего −22,4 %, классы File B −10,2 %."}[fs])
for fy, nD, nR in (("2025", av(ACC_A, "direct", "1001", "2025"), av(ACC_A, "reimbursable", "2001", "2025")),
                   ("2026", av(ACC_A, "direct", "1001", "2026"), av(ACC_A, "reimbursable", "2001", "2026"))):
    add(A_ROWS, f"A2.5.{fy}", S, "021-2040", "доля прямого финансирования: в классах 11.1–13.0 File B против доли 1001 в 1001 + 2001",
        "A^D / (A^D + A^R); N^D / (N^D + N^R)", YS[fy] + ("; Приложение — оценка" if fy == "2026" else ""),
        share(dyn[(fy, "D")], dyn[(fy, "D+R+не указано")]), fb_sum_src(fy, "11.1–13.0", ["D", "D+R+не указано"]),
        share(nD, nD + nR), asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")], fy), "pct", None, "Ф",
        "Без поправки доля D в File B снижается (35,5 → 31,2 %); с поправкой на оценки (а)/(б) она растёт с 27,3 / 26,4 до 31,2 % "
        "(A2.10) — в ту же сторону, что доля 1001 в Приложении (21,5 → 39,6 %), но гораздо слабее." if fy == "2026" else "")
r26 = dyn[("2026", "D+R+не указано")] / (av(ACC_A, "direct", "1001", "2026") + av(ACC_A, "reimbursable", "2001", "2026")) * 1000
add(A_ROWS, "A2.6", S, "021-2040, всего", "стоимость содержания одного служащего: File B 2026 (факт) / численность 2026 (оценка)",
    "(A^D + A^R)_2026 / (N^D + N^R)_2026", "2026 фин. г.: File B — факт, численность — оценка", r26,
    fb_sum_src("2026", "11.1–13.0", ["D+R+не указано"]) + "; " + asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")], "2026"),
    fmt="rate", tol=("range", RATE_LO, RATE_HI), code="В",
    expl="Смешаны факт и оценка (код В); рост ставки при снижении численности на 22,4 % означает, что оценка численности 2026 фин. г. "
         "занижена либо её снижение в File B не отражено.")
add(A_ROWS, "A2.7", S, "021-2040, прямое финансирование", "File B (D) 2026 (факт) против прямых классов «Приложения» 2026 (оценка)",
    "Σ_k A_k^D", "2026 фин. г.: File B — факт, Приложение — оценка", dyn[("2026", "D")], fb_sum_src("2026", "11.1–13.0", ["D"]),
    acls(ACC_A, "direct", CLS, "2026"), asrc(ACC_A, [("direct", c) for c in CLS], "2026"), "mln", ("pct", 3), "В",
    "Разные статусы (факт против оценки) — сравнение справочное; аномалия научно-технических программ в 2026 фин. г. исчезла (A3.1).")
S_A2 = S

# --- A3. Причины выхода за диапазон
S = "A3. Разложение причин: стоимость содержания по File B выше 185 тыс. долл."
ST_PA = ("0001", "0002", "0003")
PARK = {"5ZC3NLJ9681": "0001", "5ZC3NLJ9682": "0002", "5ZC3NLJ9683": "0003", "5ZC3NLJ9684": "0004",
        "5ZC3NLJ9685": "0005", "5ZC3NLJ9686": "0006", "5ZC3NLJ9687": "0007", "5ZC3NLJ968K": "0020",
        "5ZC3NLJ96VJ": "0801", "5TA3EX5R0GW": "0008"}     # соответствие PARK 2026 фин. г. прежним кодам (по наименованиям)


def grp_of(x):
    pa = x["program_activity_code"] or PARK.get(x["program_activity_reporting_key"], "?")
    if x["direct_or_reimbursable_funding_source"] == "R":
        return "R"
    return "ST" if pa in ST_PA else "DO"


GL = {"ST": "прямое, научно-технические программы 0001–0003 (фундаментальные, прикладные исследования, перспективные технологии)",
      "DO": "прямое, прочие программы (0004–0030, в т. ч. 0006 «обеспечение НИОКР»)", "R": "возмездное (0801)"}
agg = defaultdict(lambda: [Z, Z, 0, []])
for x in ROWS:
    if x["federal_account_symbol"] != ACC_A or x["object_class_code"] not in CLS:
        continue
    for c in (x["object_class_code"], "all"):
        k = (x["fiscal_year"], grp_of(x), c)
        a = agg[k]
        a[0] += D(x["obligations_incurred"]) / MLN
        a[1] += D(x["gross_outlay_amount"]) / MLN
        a[2] += 1
        a[3].append(x["source_line"])


def rsrc(fy, g, cls_txt):
    n = sum(agg[(fy, g, c)][2] for c in cls_txt.split(", "))     # строки только перечисленных классов (п. 27 акта)
    return (f"{F_ROWS}: фин. г. {fy}, счёт 021-2040, {GL[g]}, классы {cls_txt}; столбцы obligations_incurred, "
            f"gross_outlay_amount; строк набора — {n} (адрес каждой — столбцы source_file, source_line)")


for fy in ("2024", "2025", "2026"):
    for g in ("ST", "DO", "R"):
        o, out = agg[(fy, g, "11.1")][0], agg[(fy, g, "11.1")][1]
        add(A_ROWS, f"A3.1.{fy}.{g}", S, f"021-2040: {GL[g]}", "класс 11.1: кассовые расходы / обязательства",
            "Σ gross_outlay / Σ obligations_incurred", YS[fy], out / o if o else None, rsrc(fy, g, "11.1"), fmt="ratio",
            code="Ош?" if (g == "ST" and fy in ("2024", "2025")) else "",
            expl=f"обязательства {r(o, 1)}, кассовые расходы {r(out, 1)} млн долл." +
                 (" У оплаты труда кассовые расходы года близки к обязательствам (≈ 1); 0,24–0,25 — признак того, что "
                  "это не начисленная оплата труда." if g == "ST" and fy != "2026" else ""))
        b = agg[(fy, g, "11.1")][0] + agg[(fy, g, "11.3")][0]
        add(A_ROWS, f"A3.2.{fy}.{g}", S, f"021-2040: {GL[g]}", "отношение 12.1 / (11.1 + 11.3), % — против p формы OP-8 (T3)",
            "A_12.1 / (A_11.1 + A_11.3)", YS[fy], share(agg[(fy, g, "12.1")][0], b), rsrc(fy, g, "11.1, 11.3, 12.1"),
            P_T3, op8src("T", "T3", "j_benefits / d_basic"), "pct", ("pp", 2) if g != "ST" else ("pp", 2),
            "Ош?" if g == "ST" and fy != "2026" else "")
# исполненные неоплаченные обязательства, всего (USSGL 4901 + 4981), на конец 2025 фин. г. — сырая выгрузка МО (п. 2 акта)
A33_LAB = "класс 11.1: исполненные неоплаченные обязательства, всего (USSGL 4901 + 4981), на конец 2025 фин. г."
nw11R, nw11R_rows = raw_sum(lambda x: x["fa"] == "097-4930" and x["sub"] == "002" and x["oc"] == "11.1" and x["fs"] == "R", "dlv_unpaid")
nw12R, nw12R_rows = raw_sum(lambda x: x["fa"] == "097-4930" and x["sub"] == "002" and x["oc"] == "12.1" and x["fs"] == "R", "dlv_unpaid")
for g, pred in (("ST", lambda x: x["fs"] == "D" and x["pa"] in ST_PA),
                ("DO", lambda x: x["fs"] == "D" and x["pa"] not in ST_PA), ("R", lambda x: x["fs"] == "R")):
    v, rr = raw_sum(lambda x: x["fa"] == ACC_A and x["oc"] == "11.1" and pred(x), "dlv_unpaid")
    v49, _ = raw_sum(lambda x: x["fa"] == ACC_A and x["oc"] == "11.1" and pred(x), "u4901")
    o11 = agg[("2025", g, "11.1")][0]
    add(A_ROWS, f"A3.3.{g}", S, f"021-2040: {GL[g]}", A33_LAB,
        "Σ obligations_delivered_orders_unpaid_total", "2025 фин. г. — факт (сальдо на 30.09.2025, все TAS)", v,
        f"{RAW_SHORT}: federal_account_symbol=021-2040, object_class_code=11.1, {GL[g]}; строк — {len(rr)}; "
        f"крупнейшие: {raw_lines(rr, 3, 'dlv_unpaid')}", fmt="mln", code="Ош?" if g == "ST" else "",
        expl=f"В т. ч. USSGL 4901 (USSGL490100_delivered_orders_obligations_unpaid) — {t_mln(v49)}. " + {
            "ST": f"Положительное сальдо в {r(v / o11, 1)} раза больше годовых обязательств класса 11.1 этих программ: по-видимому, "
                  "обязательства по классу 11.1 накапливаются на научно-технических программах, а платежи проводятся по другим "
                  "программам и по возмездному финансированию (предположение).",
            "DO": "Отрицательное сальдо — по-видимому, платежи без обязательств на тех же строках (предположение).",
            "R": "Отрицательное сальдо — по-видимому, возмездные платежи сверх обязательств по тем же строкам (предположение)."}[g])
v_net, rr = raw_sum(lambda x: x["fa"] == ACC_A and x["oc"] == "11.1", "dlv_unpaid")
v_net49, _ = raw_sum(lambda x: x["fa"] == ACC_A and x["oc"] == "11.1", "u4901")
add(A_ROWS, "A3.3.T", S, "021-2040: всего", A33_LAB.replace("класс 11.1:", "класс 11.1, всего:"),
    "Σ по A3.3.ST, A3.3.DO, A3.3.R", "2025 фин. г. — факт (сальдо)", v_net, f"{RAW_SHORT}: 021-2040, класс 11.1, строк — {len(rr)}",
    fmt="mln", code="Ош?",
    expl=f"В т. ч. USSGL 4901 — {t_mln(v_net49)}. Нетто-сальдо близко к разнице обязательств и кассовых расходов по классам "
         "11.1–13.0 (A3.8). Признак слабый: сальдо по классам в File B ненадёжно и у других счетов — у оборотного фонда ВМС "
         f"(097-4930.002) по классу 11.1 R — {t_mln(nw11R)}, по классу 12.1 R — {t_mln(nw12R)} "
         f"(сырой файл, строки {', '.join(str(x['line']) for x in sorted(nw11R_rows + nw12R_rows, key=lambda x: -abs(x['dlv_unpaid']))[:2])}). "
         "Нормативного источника о допустимом остатке начисленной оплаты труда в проекте нет.")
st11 = agg[("2025", "ST", "11.1")]
st113 = agg[("2025", "ST", "11.1")][0] + agg[("2025", "ST", "11.3")][0]
st121 = agg[("2025", "ST", "12.1")][0]
EXC_A = st11[0] - st11[1]
EXC_B = st113 - st121 / (P_T3 / 100)
add(A_ROWS, "A3.4.a", S, "021-2040: прямое, программы 0001–0003", "оценка обязательств класса 11.1, не являющихся оплатой труда — (а) по кассовым расходам",
    "Δ_а = A_11.1 − O_11.1 (обязательства − кассовые расходы)", "2025 фин. г. — оценка по факту", EXC_A, rsrc("2025", "ST", "11.1"),
    fmt="mln", code="Ош?", status="оценка",
    expl="Допущение: кассовые расходы по классу 11.1 этих программ отражают фактически выплаченную оплату труда.")
add(A_ROWS, "A3.4.b", S, "021-2040: прямое, программы 0001–0003", "то же — (б) по классу 12.1 и столбцу p формы OP-8",
    "Δ_б = (A_11.1 + A_11.3) − A_12.1 / p_T3", "2025 фин. г. — оценка по факту", EXC_B,
    rsrc("2025", "ST", "11.1, 11.3, 12.1") + "; " + op8src("T", "T3", "j_benefits / d_basic"), fmt="mln", code="Ош?", status="оценка",
    expl="Допущение: класс 12.1 этих программ верен, а отношение социальных выплат к окладу равно среднему по МО (p = 40,3 %).")
for k, exc in (("a", EXC_A), ("b", EXC_B)):
    add(A_ROWS, f"A3.5.{k}", S, "021-2040, всего", f"стоимость содержания одного служащего после исключения оценки ({'а' if k == 'a' else 'б'})",
        "(A^D + A^R − Δ) / (N^D + N^R)", "2025 фин. г. — оценка по факту", (T_A - exc) / (n1001 + n2001) * 1000,
        f"A1.12; A3.4.{k}", fmt="rate", tol=("range", RATE_LO, RATE_HI), code="М", status=None,
        expl="И после поправки выше диапазона — на уровне других счетов «НИОКР» (A3.9).")
out_T = D(ACC[ACC_A]["outlay11_13_D"]) + D(ACC[ACC_A]["outlay11_13_R"])
add(A_ROWS, "A3.5.c", S, "021-2040, всего", "стоимость содержания одного служащего по кассовым расходам классов 11.1–13.0",
    "(O^D + O^R) / (N^D + N^R)", "2025 фин. г. — факт", out_T / (n1001 + n2001) * 1000,
    f"{F_ACC}, строка {ACC[ACC_A]['_line']} (outlay11_13_D + outlay11_13_R); " + ftesrc, fmt="rate", tol=("range", RATE_LO, RATE_HI),
    code="М", expl="Кассовые расходы не содержат накоплений по научно-техническим программам; ставка — нижняя граница по File B.")
# --- A2 (продолжение): аномалия A05 с поправкой на оценки (а)/(б) — п. 4 акта; строки вставляются после A2.7
A2X = []
D25, D26 = dyn[("2025", "D")], dyn[("2026", "D")]
T25, T26 = dyn[("2025", "D+R+не указано")], dyn[("2026", "D+R+не указано")]
n25 = av(ACC_A, "direct", "1001", "2025") + av(ACC_A, "reimbursable", "2001", "2025")
n26 = av(ACC_A, "direct", "1001", "2026") + av(ACC_A, "reimbursable", "2001", "2026")
fte_src26 = asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")], "2026") + "; " + ftesrc
for k, exc in (("a", EXC_A), ("b", EXC_B)):
    kk = "а" if k == "a" else "б"
    add(A2X, f"A2.9.{k}", S_A2, "021-2040, прямое финансирование",
        f"изменение прямых классов 11.1–13.0 File B, 2026 к 2025 фин. г., с поправкой ({kk}), % — против изменения строки 1001",
        f"A^D_2026 / (A^D_2025 − Δ_{kk}) − 1", "2026 фин. г. (File B — факт; Приложение — оценка) к 2025 (факт)",
        ch(D25 - exc, D26), fb_sum_src("2025", "11.1–13.0", ["D"]) + "; " + fb_sum_src("2026", "11.1–13.0", ["D"]) + f"; A3.4.{k}",
        ch(*(av(ACC_A, "direct", "1001", y) for y in ("2025", "2026"))), fte_src26, "pct", None, "В/Ф",
        f"Прямые классы 2025 фин. г. без оценки ({kk}) — {t_mln(D25 - exc)}.")
    add(A2X, f"A2.10.{k}", S_A2, "021-2040",
        f"доля прямого финансирования в классах 11.1–13.0 File B 2025 фин. г. с поправкой ({kk}) — против доли 1001 в 1001 + 2001",
        f"(A^D − Δ_{kk}) / (A^D + A^R − Δ_{kk}); N^D / (N^D + N^R)", "2025 фин. г. — факт",
        share(D25 - exc, T25 - exc), fb_sum_src("2025", "11.1–13.0", ["D", "D+R+не указано"]) + f"; A3.4.{k}",
        share(av(ACC_A, "direct", "1001", "2025"), n25), asrc(ACC_A, [("direct", "1001"), ("reimbursable", "2001")]), "pct", None, "Ф",
        f"В 2026 фин. г. доля D по File B — {t_pct(share(D26, T26))} (A2.5.2026): с поправкой доля растёт.")
    add(A2X, f"A2.11.{k}", S_A2, "021-2040, всего",
        f"изменение классов 11.1–13.0 File B (D + R), 2026 к 2025 фин. г., с поправкой ({kk}), % — против изменения численности 1001 + 2001",
        f"(A^D + A^R)_2026 / ((A^D + A^R)_2025 − Δ_{kk}) − 1", "2026 фин. г. (File B — факт; Приложение — оценка) к 2025 (факт)",
        ch(T25 - exc, T26), fb_sum_src("2025", "11.1–13.0", ["D+R+не указано"]) + "; " + fb_sum_src("2026", "11.1–13.0", ["D+R+не указано"]) + f"; A3.4.{k}",
        ch(n25, n26), fte_src26, "pct", None, "В/Ф", "")
add(A2X, "A2.8", S_A2, "021-2040", "аномалия A05 (перераспределение 2001 → 1001 в 2026 фин. г.) по File B",
    "сравнение A2.4.R и A2.9–A2.11", "2026 фин. г.", None, "A2.4.R, A2.9–A2.11", fmt="pct", code="Ф/Ош?", status="не подтверждается File B",
    expl="По Приложению (оценка 2026 фин. г.) возмездная численность сокращается на 5,8 тыс. чел., прямая растёт на 1,7 тыс. чел.; при "
         "ставке File B 206,1 тыс. долл. (A1.11) возмездные классы сократились бы примерно на 1,2 млрд долл. Фактически они "
         "сократились на 0,1 млрд долл. (−4,2 % против −40,2 % по численности; A2.4.R). Сумма D + R с поправкой на оценки (а)/(б) "
         "растёт на 1,3–2,6 % при сокращении численности на 22,4 % (A2.11). Прямые классы с поправкой растут на 15,8–21,5 % (A2.9), "
         "доля D — с 27,3 / 26,4 до 31,2 % (A2.10): в ту же сторону, что в Приложении, но гораздо слабее. Разделение D/R в File B за "
         "2026 фин. г. ненадёжно (A3.1.2026.R, A3.2.2026.R, A3.1.2026.DO, A3.2.2026.DO). Вероятнее, численность 2001/1001 "
         "2026 фин. г. в Приложении — оценочная и неверно разделена (предположение); проверить по таблице численности СВ обзорного "
         "тома на 2028 фин. г. (факт 2026 фин. г.) и бюджетному обоснованию «НИОКР» СВ.")
A2X = [x for x in A2X if x["id"] == "A2.8"] + [x for x in A2X if x["id"] != "A2.8"]
_i = next(i for i, x in enumerate(A_ROWS) if x["id"] == "A2.7") + 1
A_ROWS[_i:_i] = A2X

# TAS разных периодов доступности
tas = defaultdict(lambda: [Z, Z])
for x in ROWS:
    if x["fiscal_year"] == "2025" and x["object_class_code"] in CLS:
        per = x["period_of_availability"]
        key = (x["direct_or_reimbursable_funding_source"], per if per in ("2024/2025", "2025/2026") else "прочие")
        tas[key][0] += D(x["obligations_incurred"]) / MLN
        tas[key][1] += D(x["gross_outlay_amount"]) / MLN
for (fs, per), (o, out) in sorted(tas.items()):
    add(A_ROWS, f"A3.6.{fs}.{per.replace('/', '-')}", S, f"021-2040, {'прямое' if fs == 'D' else 'возмездное'}, TAS {per}",
        "классы 11.1–13.0: обязательства (A) и кассовые расходы (B) по периоду доступности TAS", "Σ obligations_incurred; Σ gross_outlay",
        "2025 фин. г. — факт", o, f"{F_ROWS}: фин. г. 2025, period_of_availability={per}, признак {fs}, классы 11.1–13.0",
        out, "тот же отбор, gross_outlay_amount", "mln", None, "М",
        "TAS 2024/2025 — второй год двухлетних средств, 2025/2026 — первый; оба законно дают обязательства 2025 фин. г. "
        "Возмездные: обязательства — в основном по TAS 2024/2025, платежи — по TAS 2025/2026 (перекрёстно), в сумме ≈ равны. "
        "Итог всех классов File B = строке 99.9 (+0,7 %, A1.8), поэтому двойного счёта по TAS нет; фактор не объясняет превышение.")
for fy in ("2024", "2025", "2026"):
    for fs in ("D", "R"):
        v, src = fb_sum(fy, "справочно: 00.0 Unknown", fs)
        add(A_ROWS, f"A3.7.{fy}.{fs}", S, f"021-2040, {'прямое' if fs == 'D' else 'возмездное'}",
            "класс 00.0 «Неизвестно» (Unknown), обязательства", "Σ obligations_incurred", YS[fy], v, src, fmt="mln", code="М",
            expl="Класс вне 11.1–13.0; в 2025 фин. г. D +0,6, R +173,2 млн долл. Если часть R — оплата труда, превышение только "
                 "возрастёт; объяснением избытка не является." if (fy, fs) == ("2025", "R") else "")
for fy in ("2024", "2025", "2026"):
    o = agg[(fy, "ST", "all")][0] + agg[(fy, "DO", "all")][0] + agg[(fy, "R", "all")][0]
    out = agg[(fy, "ST", "all")][1] + agg[(fy, "DO", "all")][1] + agg[(fy, "R", "all")][1]
    add(A_ROWS, f"A3.8.{fy}", S, "021-2040, всего", "классы 11.1–13.0: кассовые расходы / обязательства",
        "Σ O / Σ A", YS[fy], out / o, f"{F_ROWS}: фин. г. {fy}, классы 11.1–13.0, D + R", fmt="ratio", code="Ош?",
        expl=f"обязательства {r(o, 1)}, кассовые расходы {r(out, 1)} млн долл.; разница {r(o - out, 1)}.")
for fs in ("D", "R", "T"):
    if fs == "T":
        b11 = fbD["11.1"][0] + fbD["11.3"][0] + fbR["11.1"][0] + fbR["11.3"][0]
        s12 = fbD["12.1"][0] + fbR["12.1"][0]
        s115 = fbD["11.5"][0] + fbR["11.5"][0]
        src = fb_sum_src("2025", "11.1", ["D", "R"]) + "; классы 11.3, 11.5, 12.1 — те же столбцы"
    else:
        dd = fbD if fs == "D" else fbR
        b11, s12, s115 = dd["11.1"][0] + dd["11.3"][0], dd["12.1"][0], dd["11.5"][0]
        src = f"{F_SUM}: фин. г. 2025, классы 11.1, 11.3, 11.5, 12.1, признак {fs}"
    lab = {"D": "прямое", "R": "возмездное", "T": "всего"}[fs]
    add(A_ROWS, f"A3.9.p.{fs}", S, f"021-2040, {lab}", "отношение 12.1 / (11.1 + 11.3), % — против p формы OP-8",
        "A_12.1 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(s12, b11), src, P_T3, op8src("T", "T3", "j_benefits / d_basic"),
        "pct", ("pp", 2), "Ош?" if fs != "R" else "—",
        {"D": "Прямые социальные выплаты — 23,8 % окладов при 39,2 % в Приложении: классы 11.1 D завышены.",
         "R": "Нормальная структура (40,9 %).", "T": ""}[fs])
    add(A_ROWS, f"A3.9.o.{fs}", S, f"021-2040, {lab}", "отношение 11.5 / (11.1 + 11.3), % — против o формы OP-8",
        "A_11.5 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(s115, b11), src, O_T3, op8src("T", "T3", "h_variables / d_basic"),
        "pct", None, "М", "Переменные выплаты в «НИОКР» ниже средних по МО (меньше сверхурочных и надбавок).")
add(A_ROWS, "A3.9.p.App", S, "021-2040, прямое (Приложение)", "отношение 12.1 / (11.1 + 11.3) по прямым классам «Приложения», %",
    "A_12.1 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(av(ACC_A, "direct", "12.1"), av(ACC_A, "direct", "11.1") + av(ACC_A, "direct", "11.3")),
    asrc(ACC_A, [("direct", "11.1"), ("direct", "12.1")]), P_T3, op8src("T", "T3", "j_benefits / d_basic"), "pct", ("pp", 2), "—", "")

for row in A_ROWS:
    if row["id"].startswith(("A3.2.", "A3.9.p.")) and row["статус"] == "вне допуска" and row["код"] in ("", "—"):
        row["код"] = "—"
        row["пояснение"] = (row["пояснение"] + " " if row["пояснение"] else "") + "Вне ±2 п. п.; причина не установлена " \
            "(для 2026 фин. г. возможны уточнения данных)."

# --- сравнение счетов «НИОКР»
S = "A3.10. Сравнение со счетами «НИОКР» ВМС, ВВС, Космических сил и общеминистерских организаций"
RD = ["021-2040", "017-1319", "057-3600", "057-3620", "097-0400"]
RD_NAME = {"021-2040": "«НИОКР» СВ", "017-1319": "«НИОКР» ВМС", "057-3600": "«НИОКР» ВВС", "057-3620": "«НИОКР» Космических сил",
           "097-0400": "«НИОКР» общеминистерских организаций"}
rd_tot = defaultdict(lambda: Z)
for a in RD:
    x = ACC[a]
    assert x["federal_account_name"].startswith("Research, Development, Test"), (a, x["federal_account_name"])
    fbd, fbr = D(x["oc11_13_D"]), D(x["oc11_13_R"])
    od, orr = D(x["outlay11_13_D"]), D(x["outlay11_13_R"])
    n1, n2 = av(a, "direct", "1001"), av(a, "reimbursable", "2001")
    appd, e1 = acls(a), E1.get(a, Z)
    loc = f"{F_ACC}, строка {x['_line']} (счёт {a}: {x['federal_account_name']})"
    fte_src = asrc(a, [("direct", "1001"), ("reimbursable", "2001")])
    for kk, vv in (("fbd", fbd), ("fbr", fbr), ("od", od), ("or", orr), ("n1", n1), ("n2", n2), ("appd", appd), ("e1", e1)):
        rd_tot[kk] += vv
        if a != ACC_A:
            rd_tot["x_" + kk] += vv
    add(A_ROWS, f"A3.10.{a}.fb", S, f"{RD_NAME[a]} ({a})", "классы 11.1–13.0 File B (D + R) против прямых классов «Приложения» + E1",
        "A^D + A^R против A^D(Прил.) + E1", "2025 фин. г. — факт", fbd + fbr, loc + ", oc11_13_D + oc11_13_R", appd + e1,
        asrc(a, [("direct", c) for c in CLS]) + (f"; E1 = {q(e1, 3)} ({recsrc('O6.1')})" if e1 else "; E1 = 0 (строка 2001 — прочерк/мала)"),
        "mln", ("pct", 5), "",
        f"D: File B {r(fbd, 1)} против Приложения {r(appd, 1)}; R: File B {r(fbr, 1)} против E1 {r(e1, 1)} млн долл.")
    add(A_ROWS, f"A3.10.{a}.rate", S, f"{RD_NAME[a]} ({a})", "стоимость содержания одного служащего по File B ((D + R) / (1001 + 2001))",
        "(A^D + A^R) / (N^D + N^R)", "2025 фин. г. — факт", (fbd + fbr) / (n1 + n2) * 1000, loc + "; " + fte_src, fmt="rate",
        tol=("range", RATE_LO, RATE_HI), code="")
    add(A_ROWS, f"A3.10.{a}.out", S, f"{RD_NAME[a]} ({a})", "классы 11.1–13.0: кассовые расходы / обязательства",
        "(O^D + O^R) / (A^D + A^R)", "2025 фин. г. — факт", (od + orr) / (fbd + fbr), loc + ", outlay11_13_D + outlay11_13_R", fmt="ratio")
    v_st, rr_st = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] == "11.1" and x["fs"] == "D" and x["pa"] in ST_PA)
    o_st, _ = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] == "11.1" and x["fs"] == "D" and x["pa"] in ST_PA, "out")
    add(A_ROWS, f"A3.10.{a}.st", S, f"{RD_NAME[a]} ({a})", "класс 11.1, прямое, программы 0001–0003: кассовые расходы / обязательства",
        "O_11.1 / A_11.1", "2025 фин. г. — факт", (o_st / v_st) if v_st else None,
        f"{RAW_SHORT}: federal_account_symbol={a}, класс 11.1, D, program_activity_code 0001–0003; строк — {len(rr_st)}",
        fmt="ratio", expl=f"обязательства {r(v_st, 1)}, кассовые расходы {r(o_st, 1)} млн долл." if v_st else "строк нет")
for row in A_ROWS:
    if row["id"].startswith("A3.10.") and row["id"].endswith(".fb") and row["статус"] == "вне допуска":
        row["код"] = "Ош?/М" if ACC_A in row["id"] else "Ф/М"
for lab, pre, rid in (("пять счетов «НИОКР»", "", "all"), ("четыре счёта «НИОКР» без СВ", "x_", "x")):
    tot = rd_tot[pre + "fbd"] + rd_tot[pre + "fbr"]
    n = rd_tot[pre + "n1"] + rd_tot[pre + "n2"]
    add(A_ROWS, f"A3.10.{rid}.rate", S, lab, "стоимость содержания одного служащего по File B", "Σ(A^D + A^R) / Σ(N^D + N^R)",
        "2025 фин. г. — факт", tot / n * 1000, "строки A3.10.<счёт>.rate", fmt="rate", tol=("range", RATE_LO, RATE_HI), code="М",
        expl="Служащие «НИОКР» (научные работники и инженеры лабораторий и испытательных центров), по-видимому, дороже среднего "
             "по МО (предположение; проверяется по структуре должностей). Диапазон 120–185 тыс. долл. по методике OP-8 (табл. 6.1) "
             "применяется и к «НИОКР»; ставка «НИОКР» по «Приложению» — 178,3 тыс. долл. (docs/knowledge_base_v1.1.md, примечание "
             "к табл. 6.3), ставка «НИОКР» ВВС по File B — 179,7 (A3.10.057-3600.rate): обе в диапазоне.")
    add(A_ROWS, f"A3.10.{rid}.fb", S, lab, "классы 11.1–13.0 File B (D + R) против прямых классов «Приложения» + E1",
        "Σ(A^D + A^R) против Σ(A^D(Прил.) + E1)", "2025 фин. г. — факт", tot, "строки A3.10.<счёт>.fb",
        rd_tot[pre + "appd"] + rd_tot[pre + "e1"], "строки A3.10.<счёт>.fb", "mln", ("pct", 5), "")
    add(A_ROWS, f"A3.10.{rid}.out", S, lab, "кассовые расходы / обязательства, классы 11.1–13.0", "Σ O / Σ A",
        "2025 фин. г. — факт", (rd_tot[pre + "od"] + rd_tot[pre + "or"]) / tot, "строки A3.10.<счёт>.out", fmt="ratio")
assert abs(rd_tot["fbd"] + rd_tot["fbr"] - D("10351.24932146")) < D("0.000001")
for row in A_ROWS:
    if not row["id"].startswith("A3.10."):
        continue
    if row["статус"] in ("вне допуска", "выше диапазона", "ниже диапазона") and row["код"] in ("", "—"):
        army = ACC_A in row["id"] or ".all." in row["id"]
        row["код"] = "Ош?/М" if army else ("М" if row["id"].endswith(".rate") else "Ф/М")
        if row["id"].endswith(".rate") and not row["пояснение"]:
            row["пояснение"] = "Выше диапазона, как и у других счетов «НИОКР» (A3.10.all.rate)." if not army else "См. A1.12, A3.5."

# --- A4. Вывод
S = "A4. Вывод по оценке E1 для 021-2040"
add(A_ROWS, "A4.1", S, "021-2040", "подтверждается ли E1 по File B", "A1.5, A1.14, A3, A4.2", "2025 фин. г.", R_A, R_A_src, E1[ACC_A],
    recsrc("O6.1"), "mln", ("pct", 10), "Ф/Ош?/М", status="не подтверждается",
    expl="E1 (2,5 млрд долл.) меньше возмездных классов File B (3,0 млрд) на 17,5 %. Направление: E1 занижает оплату служащих "
         "«НИОКР» СВ. Величина занижения — 0,4–0,9 млрд долл. (A4.2): нижняя граница — по возмездным классам (опирается только "
         "на R, хотя разделение D/R по счетам ненадёжно), верхняя — по сумме D + R за вычетом оценок (а)/(б) обязательств, не "
         "являющихся оплатой труда (A3.4).")
GAP_A = T_A - (APP_D_A + E1[ACC_A])
add(A_ROWS, "A4.2.lo", S, "021-2040", "занижение оплаты оценкой E1: нижняя граница (возмездные классы File B − E1)",
    "A^R (File B) − E1", "2025 фин. г. — оценка по факту", R_A - E1[ACC_A], "A1.5", fmt="mln", code="Ф/М", status="оценка")
for k, exc in (("a", EXC_A), ("b", EXC_B)):
    add(A_ROWS, f"A4.2.hi.{k}", S, "021-2040",
        f"занижение оплаты оценкой E1: верхняя граница — превышение A1.14 за вычетом оценки ({'а' if k == 'a' else 'б'})",
        "(A^D + A^R) (File B) − (A^D(Прил.) + E1) − Δ", "2025 фин. г. — оценка по факту", GAP_A - exc, f"A1.14; A3.4.{k}",
        fmt="mln", code="Ф/Ош?/М", status="оценка",
        expl=f"Превышение A1.14 — {t_mln(GAP_A)}; оценка ({'а' if k == 'a' else 'б'}) — {t_mln(exc)}.")

# ============================================================================= ЗАДАЧА B: распределение
UNITS = []                     # единицы учёта: счёт × подсчёт
for s in SUB:
    a, sb = s["federal_account_symbol"], s["sub_account_code"]
    UNITS.append({
        "fa": a, "sub": sb, "name": s["federal_account_name"], "line": s["_line"], "acc_line": ACC[a]["_line"],
        "rep": s["reporting_agency_names"], "func": FUNC.get(a, ("", "")), "art": ART_OF.get(a, "OTHER"),
        "D": {c: cval(s, c, "D") for c in CLS}, "R": {c: cval(s, c, "R") for c in CLS},
        "blank": D(s["oc11_13_blank"]), "all": D(s["all_classes_total"]),
        "outD": D(s["outlay11_13_D"]), "outR": D(s["outlay11_13_R"]),
    })
assert all(u["blank"] == 0 for u in UNITS)
for a in ACC:
    assert a in FUNC, a
P_EXTRA = {"097-8335": ("ВОЕН-ВЫПЛ", "Фонд выплат за добровольное увольнение военнослужащих (Voluntary Separation Incentive Fund): "
                                     "класс 13.0 — ежегодные выплаты бывшим военнослужащим, уволившимся добровольно после 6–20 лет "
                                     "службы (former active-duty servicemembers; «Приложение», с. 97–98 файла / 331–332 печ.), а не "
                                     "гражданским служащим; не путать с гражданской программой выплат за добровольное увольнение (VSIP)")}


def excl_reason(u, variant):
    """Возвращает (код, основание) или None, если единица входит в множество J варианта."""
    a, art = u["fa"], u["art"]
    if art == "MILPERS":
        return ("ВОЕН", "статья «Содержание военнослужащих» (Military Personnel), включая взносы в фонд медицинского обеспечения "
                        "военных пенсионеров (Medicare-Eligible Retiree Health Fund Contribution); гражданские служащие по статье "
                        "не содержатся; ВМС с 2024 фин. г. ошибочно относят к классу 11.1 денежное довольствие (B6)")
    if art == "RET":
        return ("ПЕНС", "фонды и платежи пенсионного и медицинского обеспечения военнослужащих (Military Retirement Fund, "
                        "Medicare-Eligible Retiree Health Care Fund и платежи в них): класс 13.0 — выплаты бывшим военнослужащим и "
                        "межфондовые платежи, не оплата гражданских служащих")
    if art == "EDU":
        return ("ОБР", "фонд образовательных льгот МО (Education Benefits Fund): класс 13.0 — льготы бывшим военнослужащим "
                       "(подфункция 702 «Образование ветеранов»)")
    if variant == "К":
        return None
    if u["func"][1] != SUBF_051:
        return ("ФУНКЦ", f"вне подфункции 051 «Министерство обороны — военные программы»: {u['func'][0]} / {u['func'][1]}"
                         + ("; агентство 011 «Средства, выделенные Президенту», обязательства по классам 11.1–13.0 отражает "
                            "Государственный департамент" if a.startswith("011-") else "")
                         + ("; по счёту оплачиваются служащие СВ, обслуживающие национальные военные кладбища (Salaries and Expenses, "
                            "Cemeterial Expenses, Army). Исключение — выбор охвата по правилу 051; источника о том, что форма OP-8 их "
                            "не включает, нет" if a == "021-1805" else ""))
    if a in P_EXTRA:
        return P_EXTRA[a]
    if u["rep"] == "Department of Transportation":
        return ("ПЕРЕД", "передача средств другому ведомству: по подсчёту отчитывается Министерство транспорта "
                         "(allocation transfer, код 069) — оплата служащих этого министерства")
    return None


def agg_units(units):
    out = {"D": {c: Z for c in CLS}, "R": {c: Z for c in CLS}, "outD": Z, "outR": Z}
    for u in units:
        for fs in ("D", "R"):
            for c in CLS:
                out[fs][c] += u[fs][c]
        out["outD"] += u["outD"]
        out["outR"] += u["outR"]
    out["DR"] = {c: out["D"][c] + out["R"][c] for c in CLS}
    for fs in ("D", "R", "DR"):
        out[fs + "_t"] = sum(out[fs].values(), Z)
    return out


VAR = {}
for variant in ("К", "Р"):
    inc = [u for u in UNITS if excl_reason(u, variant) is None]
    exc = [u for u in UNITS if excl_reason(u, variant) is not None]
    groups = {k: [u for u in inc if u["art"] == k] for k in ("OM_ACT", "OM_RES", "RDTE", "DHP", "MILCON", "FH", "OTHER", "FUNDS")}
    assert sum(len(v) for v in groups.values()) == len(inc)
    res = {k: agg_units(v) for k, v in groups.items()}
    res["OM"] = agg_units(groups["OM_ACT"] + groups["OM_RES"])
    nof = [u for u in inc if u["art"] != "FUNDS"]
    res["NOFUNDS"] = agg_units(nof)
    res["TOTAL"] = agg_units(inc)
    for sb in ("001", "002", "003", "004", "005", "000"):
        res["F" + sb] = agg_units([u for u in groups["FUNDS"] if u["fa"] == "097-4930" and u["sub"] == sb])
    res["FX"] = agg_units([u for u in groups["FUNDS"] if u["fa"] != "097-4930"])
    res["MILPERS"] = agg_units([u for u in exc if u["art"] == "MILPERS"])
    res["RET"] = agg_units([u for u in exc if u["art"] == "RET"])
    res["EDU"] = agg_units([u for u in exc if u["art"] == "EDU"])
    res["PX"] = agg_units([u for u in exc if u["art"] not in ("MILPERS", "RET", "EDU")])
    VAR[variant] = {"inc": inc, "exc": exc, "groups": groups, "res": res}
    # контроль полноты: включённые + исключённые = вся выгрузка
    tot_all = sum((u["D"][c] + u["R"][c] for u in UNITS for c in CLS), Z)
    tot_ie = res["TOTAL"]["DR_t"] + sum(res[k]["DR_t"] for k in ("MILPERS", "RET", "EDU", "PX"))
    assert tot_all == tot_ie == D(ACC_TOTAL["oc11_13_D"]) + D(ACC_TOTAL["oc11_13_R"]), (variant, tot_all, tot_ie)
    assert res["TOTAL"]["DR_t"] == res["NOFUNDS"]["DR_t"] + res["FUNDS"]["DR_t"]
    assert res["FUNDS"]["DR_t"] == sum(res[k]["DR_t"] for k in ("F001", "F002", "F003", "F004", "F005", "F000", "FX"))

RK, RP = VAR["К"]["res"], VAR["Р"]["res"]

# --- распределение: строки выходной таблицы
DIST_COLS = ["вариант", "id", "уровень", "статья", "финансирование", "единица", "oc11_1", "oc11_3", "oc11_5", "oc11_8", "oc12_1",
             "oc13_0", "итого_11_1_13_0", "доля_в_итоге_с_фондами_проц", "доля_в_итоге_без_фондов_проц", "доля_в_статье_проц",
             "для_текста_млрд_долл", "доля_с_фондами_для_текста", "доля_без_фондов_для_текста", "счета", "источник", "примечание"]
DIST = []
ORDER = [("OM", "статья"), ("OM_ACT", "подстатья"), ("OM_RES", "подстатья"), ("RDTE", "статья"), ("DHP", "статья"),
         ("MILCON", "статья"), ("FH", "статья"), ("OTHER", "статья"), ("NOFUNDS", "итог"), ("FUNDS", "статья"),
         ("F001", "фонд"), ("F002", "фонд"), ("F003", "фонд"), ("F004", "фонд"), ("F005", "фонд"), ("FX", "фонд"),
         ("TOTAL", "итог"), ("MILPERS", "справочно"), ("RET", "справочно"), ("EDU", "справочно"), ("PX", "справочно")]
LABEL2 = dict(ART_LABEL)
LABEL2.update({"F" + k: v for k, v in FUND_SUB_LABEL.items()})
LABEL2["FX"] = "прочие фонды (097-4931, 097-4932, 097-4950, 097-4555)"


def units_of(variant, key):
    V = VAR[variant]
    if key in V["groups"]:
        return V["groups"][key]
    if key == "OM":
        return V["groups"]["OM_ACT"] + V["groups"]["OM_RES"]
    if key == "NOFUNDS":
        return [u for u in V["inc"] if u["art"] != "FUNDS"]
    if key == "TOTAL":
        return V["inc"]
    if key.startswith("F") and key[1:] in FUND_SUB_LABEL:
        return [u for u in V["groups"]["FUNDS"] if u["fa"] == "097-4930" and u["sub"] == key[1:]]
    if key == "FX":
        return [u for u in V["groups"]["FUNDS"] if u["fa"] != "097-4930"]
    if key in ("MILPERS", "RET", "EDU"):
        return [u for u in V["exc"] if u["art"] == key]
    if key == "PX":
        return [u for u in V["exc"] if u["art"] not in ("MILPERS", "RET", "EDU")]
    raise KeyError(key)


def unit_list(units, fs="DR"):
    out = []
    for u in sorted(units, key=lambda u: -abs(sum((u["D"][c] + u["R"][c]) for c in CLS))):
        v = sum(((u["D"][c] + u["R"][c]) if fs == "DR" else u[fs][c]) for c in CLS)
        if v != 0:
            out.append(f"{u['fa']}{'.' + u['sub'] if u['fa'] == '097-4930' or u['rep'] == 'Department of Transportation' else ''} ({r(v, 1)})")
    return "; ".join(out)


FUND_KEYS = {"FUNDS", "F001", "F002", "F003", "F004", "F005", "F000", "FX"}
ART_KEYS = ("OM", "RDTE", "DHP", "MILCON", "FH", "OTHER")
for variant in ("Р", "К"):
    res = VAR[variant]["res"]
    TT, NF = res["TOTAL"]["DR_t"], res["NOFUNDS"]["DR_t"]
    assert abs(sum(share(res[k]["DR_t"], TT) for k in ART_KEYS + ("FUNDS",)) - 100) < D("1e-12")
    assert abs(sum(share(res[k]["DR_t"], NF) for k in ART_KEYS) - 100) < D("1e-12")
    assert res["OM"]["DR_t"] == res["OM_ACT"]["DR_t"] + res["OM_RES"]["DR_t"]
    for key, lvl in ORDER:
        x = res[key]
        units = units_of(variant, key)
        lines = sorted({u["line"] for u in units if any(u[f][c] for f in ("D", "R") for c in CLS)})
        src = f"{F_SUB}, строки {', '.join(map(str, lines))}" if lines else f"{F_SUB}: ненулевых строк нет"
        for fs, fl in (("DR", "D + R"), ("D", "D (прямое)"), ("R", "R (возмездное)")):
            tot = x[fs + "_t"]
            in_total = lvl not in ("справочно",)
            s_with = share(tot, TT) if in_total else None
            s_wo = share(tot, NF) if (in_total and key not in FUND_KEYS and key != "TOTAL") else None
            if key == "TOTAL" and fs != "DR":
                s_wo = None
            s_art = share(tot, x["DR_t"]) if fs != "DR" else None
            note = ""
            if key == "OM_ACT":
                note = ("6 основных счетов «БП и МТО» + 097-0104 (Апелляционный суд ВС США) + 021-2099 (фонд подготовки и "
                        "оснащения для борьбы с ИГИЛ); отнесение двух малых счетов (11,35 млн долл.) восстановлено по табл. 6.2")
            if key == "OTHER":
                note = "в т. ч. 097-0107 Генеральный инспектор МО (406,2 млн долл.) и малые счета «Закупок ВВТ», доверительные фонды"
            if key == "PX":
                note = "исключаются только в варианте Р" if variant == "Р" else "в варианте К не исключаются (пусто)"
            DIST.append({
                "вариант": variant, "id": f"{variant}.{key}.{fs}", "уровень": lvl, "статья": LABEL2[key], "финансирование": fl,
                "единица": "млн долл.", **{f"oc{c.replace('.', '_')}": q(x[fs][c], 8) for c in CLS},
                "итого_11_1_13_0": q(tot, 8), "доля_в_итоге_с_фондами_проц": q(s_with, 4) if s_with is not None else "",
                "доля_в_итоге_без_фондов_проц": q(s_wo, 4) if s_wo is not None else "",
                "доля_в_статье_проц": q(s_art, 4) if s_art is not None else "",
                "для_текста_млрд_долл": r(tot / 1000, 1), "доля_с_фондами_для_текста": t_pct(s_with) if s_with is not None else "",
                "доля_без_фондов_для_текста": t_pct(s_wo) if s_wo is not None else "", "счета": unit_list(units, fs),
                "источник": src, "примечание": note,
            })
    # доли классов
    for key in ("TOTAL", "NOFUNDS", "FUNDS"):
        x = res[key]
        for fs, fl in (("DR", "D + R"), ("D", "D (прямое)"), ("R", "R (возмездное)")):
            tot = x[fs + "_t"]
            DIST.append({
                "вариант": variant, "id": f"{variant}.{key}.{fs}.доли_классов", "уровень": "доли классов", "статья": LABEL2[key],
                "финансирование": fl, "единица": "% от итога строки",
                **{f"oc{c.replace('.', '_')}": q(share(x[fs][c], tot), 4) for c in CLS}, "итого_11_1_13_0": "100.0000",
                "для_текста_млрд_долл": "", "источник": f"строка {variant}.{key}.{fs}",
                "примечание": "доли классов: " + "; ".join(f"{c} — {t_pct(share(x[fs][c], tot))}" for c in CLS),
            })

# --- исключённые счета
EXCL_COLS = ["счёт", "подсчёт", "наименование", "агентство", "функция_бюджета", "подфункция_бюджета", "отчитывающееся_ведомство",
             "исключается_в_варианте_К", "исключается_в_варианте_Р", "код_основания", "основание", "в_подфункции_051",
             "правило_варианта_Р", "oc11_13_D", "oc11_13_R",
             "oc11_13_всего", "в_т_ч_13_0", "все_классы_всего", "для_текста", "источник"]
EXCL = []
for u in sorted(UNITS, key=lambda u: (u["fa"], u["sub"])):
    eK, eP = excl_reason(u, "К"), excl_reason(u, "Р")
    if not (eK or eP):
        continue
    e = eK or eP
    tD, tR = sum(u["D"].values(), Z), sum(u["R"].values(), Z)
    EXCL.append({
        "счёт": u["fa"], "подсчёт": u["sub"], "наименование": u["name"], "агентство": u["fa"][:3],
        "функция_бюджета": u["func"][0], "подфункция_бюджета": u["func"][1], "отчитывающееся_ведомство": u["rep"],
        "исключается_в_варианте_К": "да" if eK else "нет", "исключается_в_варианте_Р": "да" if eP else "нет",
        "код_основания": e[0], "основание": e[1], "в_подфункции_051": "да" if u["func"][1] == SUBF_051 else "нет",
        "правило_варианта_Р": ("—" if not eP else "вне подфункции 051 (исключается самим правилом)" if u["func"][1] != SUBF_051
                               else f"явное исключение внутри подфункции 051 ({eP[0]})"),
        "oc11_13_D": q(tD, 8), "oc11_13_R": q(tR, 8), "oc11_13_всего": q(tD + tR, 8),
        "в_т_ч_13_0": q(u["D"]["13.0"] + u["R"]["13.0"], 8), "все_классы_всего": q(u["all"], 8),
        "для_текста": t_mln(tD + tR) if abs(tD + tR) < 1000 else t_bln(tD + tR),
        "источник": f"{F_SUB}, строка {u['line']}; {F_ACC}, строка {u['acc_line']}; функция — {RAW_SHORT}, поля budget_function, budget_subfunction",
    })

# ============================================================================= ЗАДАЧА B: сверки
VS = []
# --- 0. Воспроизведение табл. 6.2
S = "0. Воспроизведение табл. 6.2 базы знаний (вариант К)"
TTK, NFK = RK["TOTAL"]["DR_t"], RK["NOFUNDS"]["DR_t"]
for key, label, val, s_with, s_wo in KB62:
    i, line = kb_line(label)
    assert r(val, 1) in line, (label, line)
    a = RK[key]["DR_t"]
    add(VS, f"B0.{key}", S, LABEL2[key], "сумма классов 11.1–13.0 (D + R), вариант К, против табл. 6.2", "Σ_j Σ_k A_kj",
        "2025 фин. г. — факт", a, f"{OUT_DIST}, строка К.{key}.DR", val, kb_src(i), "mln", ("abs", D("0.05")), "О",
        f"Доли: с фондами {t_pct(share(a, TTK))} (табл. 6.2 — {r(s_with, 1)} %)" +
        (f"; без фондов {t_pct(share(a, NFK))} (табл. 6.2 — {r(s_wo, 1)} %)" if s_wo is not None and key != "TOTAL" else ""))
i, _ = kb_line("| **Всего** | **122 946,1**")
add(VS, "B0.NOFUNDS", S, LABEL2["NOFUNDS"], "итого без фондов, вариант К, против табл. 6.2", "Σ_j∉фонды Σ_k A_kj",
    "2025 фин. г. — факт", NFK, f"{OUT_DIST}, строка К.NOFUNDS.DR", KB62_NOFUNDS, kb_src(i), "mln", ("abs", D("0.05")), "О", "")
i, line = kb_line("По классам (всего):")
for c in CLS:
    val, sh = KB_CLASSES[c]
    a = RK["TOTAL"]["DR"][c]
    tol = ("abs", D("0.05")) if c != "13.0" else ("pct", 10)
    add(VS, f"B0.cls.{c}", S, "Всего (с фондами), вариант К", f"класс {c} (D + R) против табл. 6.2", "Σ_j A_kj", "2025 фин. г. — факт",
        a, f"{OUT_DIST}, строка К.TOTAL.DR, столбец oc{c.replace('.', '_')}", val, kb_src(i), "mln", tol, "О",
        f"Доля класса {t_pct(share(a, TTK))} (табл. 6.2 — {r(sh, 1)} %)" + ("; в табл. 6.2 — «около 65»" if c == "13.0" else ""))
for c, sh in KB_CLASSES_NOFUNDS.items():
    a = share(RK["NOFUNDS"]["DR"][c], NFK)
    add(VS, f"B0.clsnf.{c}", S, "Итого без фондов, вариант К", f"доля класса {c} без фондов против табл. 6.2", "A_k / A_без фондов",
        "2025 фин. г. — факт", a, f"{OUT_DIST}, строка К.NOFUNDS.DR.доли_классов", sh, kb_src(i), "pct", ("pp", D("0.05")), "О", "")
add(VS, "B0.KP", S, "вариант Р против варианта К", "итог (с фондами): рекомендуемое множество счетов против табл. 6.2",
    "A_Р − A_К", "2025 фин. г. — факт", RP["TOTAL"]["DR_t"], f"{OUT_DIST}, строка Р.TOTAL.DR", TTK, f"{OUT_DIST}, строка К.TOTAL.DR",
    "mln", None, "М", "Разница — счета и строки, исключаемые только в варианте Р: " + unit_list(units_of("Р", "PX")) +
    f" (см. {OUT_EXCL}). Без фондов: {t_mln(RP['NOFUNDS']['DR_t'])} против {t_mln(NFK)}.")

# --- 1. Итог против формы OP-8
S = "1. Итог по File B против сводной формы OP-8"
TTP, NFP = RP["TOTAL"]["DR_t"], RP["NOFUNDS"]["DR_t"]
for variant, res in (("Р", RP), ("К", RK)):
    TT, NF = res["TOTAL"]["DR_t"], res["NOFUNDS"]["DR_t"]
    for nm, keys, base in (("статей с фондами", ART_KEYS + ("FUNDS",), TT), ("статей без фондов", ART_KEYS, NF),
                           ("классов (всего)", None, TT), ("классов (без фондов)", None, NF)):
        if keys:
            ex = sum((share(res[k]["DR_t"], base) for k in keys), Z)
            tx = sum((D(r(share(res[k]["DR_t"], base), 1).replace(",", ".")) for k in keys), Z)
        else:
            src_key = "TOTAL" if base == TT else "NOFUNDS"
            ex = sum((share(res[src_key]["DR"][c], base) for c in CLS), Z)
            tx = sum((D(r(share(res[src_key]["DR"][c], base), 1).replace(",", ".")) for c in CLS), Z)
        add(VS, f"B1.0.{variant}.{nm.split()[0]}{'' if 'без' not in nm else '.nf'}", S, f"вариант {variant}",
            f"сумма долей {nm} = 100 % (точно и после округления до 0,1)", "Σ d = 100", "2025 фин. г. — факт", ex,
            f"{OUT_DIST}, столбцы долей (вариант {variant})", tx, "сумма значений «для текста»", "pct", ("pp", D("0.1")), "О",
            "Точная сумма — 100 %; сумма округлённых долей указана в B." )
add(VS, "B1.1", S, "МО, вариант Р", "классы 11.1–13.0 (D + R, с фондами) против итога формы OP-8 (T5, k)", "A_СГС против k(T5)",
    "2025 фин. г. — факт", TTP, f"{OUT_DIST}, строка Р.TOTAL.DR", T5k, op8src("T", "T5", "k_comp_benefits"), "bln", ("pct", 5), "М",
    "В допуске; File B — учёт исполнения (обязательства), форма OP-8 — бюджетная оценка МО; File B включает класс 11.8 и "
    "иностранных граждан прямого найма, форма — косвенный найм (964,8 млн долл.), которого в классах 11.1–13.0, по допущению, нет.")
add(VS, "B1.1К", S, "МО, вариант К", "то же для варианта К (табл. 6.2)", "A_СГС(К) против k(T5)", "2025 фин. г. — факт", TTK,
    f"{OUT_DIST}, строка К.TOTAL.DR", T5k, op8src("T", "T5", "k_comp_benefits"), "bln", ("pct", 5), "М",
    "В базе знаний — «на 3,5 % больше»: подтверждается.")
add(VS, "B1.2", S, "МО, вариант Р", "классы 11.1–13.0 против прямого найма формы OP-8 (T3, k)", "A_СГС против k(T3)",
    "2025 фин. г. — факт", TTP, f"{OUT_DIST}, строка Р.TOTAL.DR", T3k, op8src("T", "T3", "k_comp_benefits"), "bln", ("pct", 5), "М", "")
tt118 = TTP - RP["TOTAL"]["DR"]["11.8"]
add(VS, "B1.3", S, "МО, вариант Р", "классы без 11.8 против k(T3) + выплаты бывшим служащим (BFP)", "A_СГС − A_11.8 против k(T3) + BFP",
    "2025 фин. г. — факт", tt118, f"{OUT_DIST}, строка Р.TOTAL.DR (итого − oc11_8)", T3k + BFPk,
    op8src("T", "T3", "k_comp_benefits") + " + строка BFP", "bln", ("pct", 5), "М", "Сопоставимо с O5.5/O6.3 прежней сверки.")
dT = RP["TOTAL"]["D_t"]
add(VS, "B1.4", S, "МО, вариант Р, прямое финансирование", "классы 11.1–13.0 D (с фондами) против граждан США, прямое (T1 D, k)",
    "A^D против k(T1, D)", "2025 фин. г. — факт", dT, f"{OUT_DIST}, строка Р.TOTAL.D", T1Dk, op8src("D", "T1", "k_comp_benefits"),
    "bln", ("pct", 3), "М/Ф",
    "File B D включает иностранных граждан прямого найма (форма T1 — только граждане США) и прямые классы Агентства "
    "продовольственных магазинов (911,1 млн долл., численность — в возмездной).")
rT = RP["TOTAL"]["R_t"]
add(VS, "B1.5", S, "МО, вариант Р, возмездное финансирование", "классы 11.1–13.0 R (с фондами) против граждан США, возмездное (T1 R, k)",
    "A^R против k(T1, R)", "2025 фин. г. — факт", rT, f"{OUT_DIST}, строка Р.TOTAL.R", T1Rk, op8src("R", "T1", "k_comp_benefits"),
    "bln", ("pct", 3), "М/Ф", "")
add(VS, "B1.6", S, "МО, вариант Р", "доля прямого финансирования: File B против формы OP-8 (T1)", "A^D / A_СГС; k(T1,D) / (k(T1,D) + k(T1,R))",
    "2025 фин. г. — факт", share(dT, TTP), f"{OUT_DIST}, строки Р.TOTAL.D, Р.TOTAL.DR", share(T1Dk, T1Dk + T1Rk),
    op8src("D", "T1", "k_comp_benefits") + "; " + op8src("R", "T1", "k_comp_benefits"), "pct", ("pp", 2), "М/Ф", "")

# --- 2. Прямые обязательства против Приложения
S = "2. Прямые обязательства File B против прямых классов «Приложения к бюджету»"
O14 = D(REC["O1.4"]["A_значение"])
O15 = D(REC["O1.5"]["A_значение"])
dNF = RP["NOFUNDS"]["D_t"]
dNF118 = dNF - RP["NOFUNDS"]["D"]["11.8"]
deca_d = RP["F004"]["D_t"]
deca_d118 = deca_d - RP["F004"]["D"]["11.8"]
add(VS, "B2.1", S, "МО без фондов, вариант Р", "классы 11.1–13.0 D без фондов против прямых классов Приложения (81 736)",
    "A^D(без фондов) против Σ прямых классов 11.1, 11.3, 11.5, 12.1, 13.0", "2025 фин. г. — факт", dNF, f"{OUT_DIST}, строка Р.NOFUNDS.D",
    O14, recsrc("O1.4"), "bln", ("pct", 3), "М",
    "Охваты различаются: в 81 736 входят прямые классы Агентства продовольственных магазинов (909) и нет класса 11.8; "
    "сопоставимые варианты — B2.2, B2.3.")
add(VS, "B2.2", S, "МО без фондов, вариант Р", "классы без 11.8, D без фондов, против прямых классов Приложения без Агентства продовольственных магазинов",
    "A^D − A^D_11.8 против O1.5", "2025 фин. г. — факт", dNF118, f"{OUT_DIST}, строка Р.NOFUNDS.D (итого − oc11_8)", O15, recsrc("O1.5"),
    "bln", ("pct", 3), "М", "")
add(VS, "B2.3", S, "МО, вариант Р", "классы без 11.8, D без фондов + Агентство продовольственных магазинов (D), против 81 736",
    "A^D − A^D_11.8 + A^D(097-4930.004) против O1.4", "2025 фин. г. — факт", dNF118 + deca_d118,
    f"{OUT_DIST}, строки Р.NOFUNDS.D и Р.F004.D", O14, recsrc("O1.4"), "bln", ("pct", 3), "М", "")
# по счетам
APP_TO_FB = {}
for (y, a) in list(OCA):
    if y != "2025" or a in MILP_APP or a in FUND_APP and a != "097-4930.004":
        continue
    if acls(a) == 0:
        continue
    APP_TO_FB[a] = ("097-4930", "004") if a == "097-4930.004" else (a, None)
d_rows = []
for a in sorted(APP_TO_FB, key=lambda a: -acls(a)):
    fa, sb = APP_TO_FB[a]
    us = [u for u in UNITS if u["fa"] == fa and (sb is None or u["sub"] == sb) and excl_reason(u, "Р") is None]
    v = sum((u["D"][c] for u in us for c in CLS), Z)
    b = acls(a)
    d_rows.append((a, v, b))
    add(VS, f"B2.acc.{a}", S, f"счёт {a}", "классы 11.1–13.0 D (File B) против прямых классов Приложения по счёту",
        "Σ_k A_k^D (File B) против Σ_k A_k^D (Приложение)", "2025 фин. г. — факт", v,
        f"{F_SUB}, строки {', '.join(str(u['line']) for u in us)} (oc*_D)", b, asrc(a, [("direct", c) for c in CLS]), "mln",
        ("pct", 3), "", "")
# коды и пояснения по счетам вне допуска — проставляются ниже по результату
for row in VS:
    if row["id"].startswith("B2.acc.") and row["статус"] == "вне допуска":
        a = row["id"][7:]
        row["код"] = {"021-2040": "Ош?/Ф", "057-3600": "Ф", "097-4930.004": "Ф"}.get(a, "Ф/М")
        row["пояснение"] = {
            "021-2040": "См. задачу A (fileb_rdte_army_fy2024-2026.csv, A1.4, A3).",
            "057-3600": "Разделение D/R в File B и Приложении различается (R File B меньше E1 на 42 %, B3); по сумме D + R — B3.tot.057-3600.",
            "097-0360": "В File B классов 11.1–13.0 по счёту нет; в Приложении — 22 млн долл. по классу 11.8 без численности (аномалия A07).",
            "017-1804": "File B D меньше, R больше E1 на 1,0 млрд долл.: разделение D/R различается; по сумме D + R — в допуске (B3.tot.017-1804).",
        }.get(a, "Разное разделение прямых и возмездных обязательств (Ф) либо разный учёт (М); итог D + R см. B3.")

# --- 3. Возмездные обязательства счетов, финансируемых ассигнованиями, против E1
S = "3. Возмездные обязательства счетов, финансируемых ассигнованиями: File B против оценок E1"
E1_FB = {}
for a in NONREV_R:
    us = [u for u in UNITS if u["fa"] == a and excl_reason(u, "Р") is None]
    E1_FB[a] = sum((u["R"][c] for u in us for c in CLS_NO118), Z)
fb_e1_tot = sum(E1_FB.values(), Z)
add(VS, "B3.1", S, "15 счетов с численностью 2001 (как в O6.1)", "классы 11.1–13.0 без 11.8, R (File B), против суммы оценок E1",
    "Σ_j A_j^R против Σ_j E1_j", "2025 фин. г. — факт (E1 — оценка по факту)", fb_e1_tot,
    f"{OUT_VS}, строки B3.acc.* (сумма)", E1_TOT, recsrc("O6.1"), "bln", ("pct", 10), "Ф/М",
    "File B больше суммы оценок E1: допущение E1 (ставка возмездного служащего = ставке прямого в том же счёте) в целом "
    "занижает возмездную оплату; по счетам — разнонаправленно (B3.acc.*). Допуск ±10 % принят расчётчиком.")
for a in sorted(NONREV_R, key=lambda a: -E1[a]):
    v, b = E1_FB[a], E1[a]
    us = [u for u in UNITS if u["fa"] == a and excl_reason(u, "Р") is None]
    f1, f2 = av(a, "direct", "1001"), av(a, "reimbursable", "2001")
    row = add(VS, f"B3.acc.{a}", S, f"счёт {a}", "классы без 11.8, R (File B) против оценки E1 по счёту",
              "A_j^R против E1_j = N^R_j · A^D_j / N^D_j", "2025 фин. г. — факт (E1 — оценка)", v,
              f"{F_SUB}, строки {', '.join(str(u['line']) for u in us)} (oc*_R без oc11_8_R)", b,
              asrc(a, [("direct", "1001"), ("reimbursable", "2001")] + [("direct", c) for c in CLS_NO118]) +
              ("; ставка T3 формы OP-8 (прямых классов нет)" if not (f1 and acls(a, "direct", CLS_NO118)) else ""),
              "mln", ("pct", 10), "",
              f"2001 = {f2} чел.; по File B на одного возмездного служащего — {t_rate(v / f2 * 1000)}, по E1 — {t_rate(b / f2 * 1000)}.")
    row["статус"] = "подтверждается" if row["статус"] == "в допуске" else ("File B больше E1" if v > b else "File B меньше E1")
    row["код"] = "—" if row["статус"] == "подтверждается" else "Ф/М"
# по сумме D + R: прямые классы Приложения + E1 против File B (разделение D/R в File B и Приложении различается)
dr_fb_tot = dr_app_tot = Z
for a in sorted(NONREV_R, key=lambda a: -(acls(a, "direct", CLS_NO118) + E1[a])):
    us = [u for u in UNITS if u["fa"] == a and excl_reason(u, "Р") is None]
    v = sum((u["D"][c] + u["R"][c] for u in us for c in CLS_NO118), Z)
    b = acls(a, "direct", CLS_NO118) + E1[a]
    dr_fb_tot += v
    dr_app_tot += b
    row = add(VS, f"B3.tot.{a}", S, f"счёт {a}", "классы без 11.8, D + R (File B), против прямых классов Приложения + E1",
              "A_j^D + A_j^R против A_j^D(Прил.) + E1_j", "2025 фин. г. — факт (E1 — оценка)", v,
              f"{F_SUB}, строки {', '.join(str(u['line']) for u in us)} (oc*_D + oc*_R без 11.8)", b,
              asrc(a, [("direct", c) for c in CLS_NO118]) + f"; E1 — строка B3.acc.{a}", "mln", ("pct", 5), "", "")
    row["статус"] = "подтверждается" if row["статус"] == "в допуске" else ("File B больше" if v > b else "File B меньше")
    row["код"] = "—" if row["статус"] == "подтверждается" else ("Ош?/М" if a == ACC_A else "Ф/М")
row = add(VS, "B3.1b", S, "15 счетов с численностью 2001 (как в O6.1)", "классы без 11.8, D + R (File B), против прямых классов Приложения + E1",
          "Σ_j (A_j^D + A_j^R) против Σ_j (A_j^D(Прил.) + E1_j)", "2025 фин. г. — факт (E1 — оценка)", dr_fb_tot,
          f"{OUT_VS}, строки B3.tot.* (сумма)", dr_app_tot, f"{OUT_VS}, строки B3.tot.* (сумма B)", "bln", ("pct", 5), "Ф/М",
          "Допуск ±5 % для суммы D + R и ±10 % для R против E1 приняты расчётчиком (в методике для оценки E1 не установлены).")
# все счета, финансируемые ассигнованиями, с возмездными классами
rNF = RP["NOFUNDS"]["R_t"]
add(VS, "B3.2", S, "все счета без фондов, вариант Р", "классы 11.1–13.0, R (File B), всего по счетам, финансируемым ассигнованиями",
    "A^R(без фондов)", "2025 фин. г. — факт", rNF, f"{OUT_DIST}, строка Р.NOFUNDS.R", fmt="bln", code="Ф",
    expl=f"Доля возмездных обязательств в распределении по статьям — {t_pct(share(rNF, NFP))} (B3.3); кроме 15 счетов O6.1 — "
         f"{t_mln(rNF - sum((E1_FB[a] for a in NONREV_R), Z) - sum((u['R']['11.8'] for u in units_of('Р', 'NOFUNDS') if u['fa'] in NONREV_R), Z))} "
         "по счетам без численности 2001 в Приложении и класс 11.8.")
add(VS, "B3.3", S, "все счета без фондов, вариант Р", "доля возмездных обязательств в распределении по статьям (без фондов)",
    "A^R(без фондов) / A(без фондов)", "2025 фин. г. — факт", share(rNF, NFP), f"{OUT_DIST}, строки Р.NOFUNDS.R, Р.NOFUNDS.DR",
    fmt="pct", code="Ф", expl="Возмездная оплата служащих счетов-исполнителей; у заказчиков эти суммы проходят по классу 25.3 "
                              "«Приобретение товаров и услуг у федеральных источников» (docs/methodology/metodika_op8_v1.md, п. 5.6; "
                              "циркуляр A-11, разд. 83), поэтому двойного счёта нет.")

# --- 4. Оборотный фонд ВМС (A01) и прочие фонды
S = "4. Оборотные фонды: File B против «Приложения к бюджету»; аномалия A01 (оборотный фонд ВМС)"
nwD, nwR = RP["F002"]["D_t"], RP["F002"]["R_t"]
nwR118 = nwR - RP["F002"]["R"]["11.8"]
nwD118 = nwD - RP["F002"]["D"]["11.8"]
add(VS, "B4.1", S, "097-4930.002", "классы 11.1–13.0 без 11.8 (D + R, File B) против возмездных классов Приложения",
    "A(File B) против Σ_k A_k^R (Приложение)", "2025 фин. г. — факт", nwD118 + nwR118, f"{OUT_DIST}, строки Р.F002.D, Р.F002.R (без oc11_8)",
    nw25, asrc(NW, [("reimbursable", c) for c in CLS_NO118]), "bln", ("pct", 3), "Ош",
    "File B на 3,8 млрд долл. больше классов Приложения: подтверждается трактовка (а) аномалии A01 — классы 11.1–13.0 фонда в "
    "Приложении за 2025 фин. г. занижены.")
add(VS, "B4.2", S, "097-4930.002", "то же против классов Приложения + оценки E2 (центральная)", "A(File B) против A^R(Прил.) + E2",
    "2025 фин. г. — факт (E2 — оценка)", nwD118 + nwR118, f"{OUT_DIST}, строки Р.F002.D, Р.F002.R (без oc11_8)", nw25 + E2,
    asrc(NW, [("reimbursable", c) for c in CLS_NO118]) + "; E2 — " + recsrc("O6.2"), "bln", ("pct", 3), "—",
    f"Совпадает с центральной оценкой E2 в пределах {r(pct(nwD118 + nwR118, nw25 + E2), 1)} %; диапазон E2 — "
    f"{t_mln(E2_LO)}…{t_mln(E2_HI)}, File B − Приложение = {t_mln(nwD118 + nwR118 - nw25)} "
    f"({'внутри' if E2_LO <= nwD118 + nwR118 - nw25 <= E2_HI else 'вне'} диапазона).")
r_fb_nw = (nwD + nwR) / f25 * 1000
add(VS, "B4.3", S, "097-4930.002", "стоимость содержания одного служащего: File B (классы с 11.8) / 2001",
    "A / N^R", "2025 фин. г. — факт", r_fb_nw, f"{OUT_DIST}, строки Р.F002.D, Р.F002.R; " + asrc(NW, [("reimbursable", "2001")]),
    acls(NW, "reimbursable", CLS, "2026") / f26 * 1000, asrc(NW, [("reimbursable", c) for c in CLS] + [("reimbursable", "2001")], "2026"),
    "rate", ("range", RATE_LO, RATE_HI), "—",
    f"B — оценка 2026 фин. г. по Приложению (172,4); факт 2025 фин. г. по Приложению — "
    f"{t_rate(acls(NW, 'reimbursable', CLS, '2025') / f25 * 1000)}.")
nwDall = D(next(s for s in SUB if s["federal_account_symbol"] == "097-4930" and s["sub_account_code"] == "002")["all_classes_D"])
nw_d_cls, rr = raw_sum(lambda x: x["fa"] == "097-4930" and x["sub"] == "002" and x["fs"] == "D" and x["oc"] in ("25.1", "26.0"))
nw_d_all_raw, rr_all = raw_sum(lambda x: x["fa"] == "097-4930" and x["sub"] == "002" and x["fs"] == "D")
nw_d_rest = defaultdict(lambda: Z)
for x in rr_all:
    if x["oc"] not in ("25.1", "26.0"):
        nw_d_rest[x["oc"]] += x["obl"] / MLN
nw_r251, rr2 = raw_sum(lambda x: x["fa"] == "097-4930" and x["sub"] == "002" and x["fs"] == "R" and x["oc"] == "25.1")
add(VS, "B4.4", S, "097-4930.002", "все прямые обязательства фонда (File B) против строки 99.0 «Прямые обязательства» (в Приложении — класс 25.4)",
    "Σ всех классов D против 99.0 direct", "2025 фин. г. — факт", nwDall,
    f"{F_SUB}, строка {next(s for s in SUB if s['federal_account_symbol'] == '097-4930' and s['sub_account_code'] == '002')['_line']} (all_classes_D)",
    av(NW, "direct", "99.0"), asrc(NW, [("direct", "99.0")]), "mln", ("pct", 3), "О",
    f"Сумма совпадает с точностью до округления; в File B она почти целиком ({t_pct(share(nw_d_cls, nwDall))}) отнесена к классам "
    f"25.1 и 26.0 ({t_mln(nw_d_cls)}; {RAW_SHORT}, строк — {len(rr)}), остальное — классы "
    f"{', '.join(f'{c} ({t_mln(v)})' for c, v in sorted(nw_d_rest.items()) if abs(v) >= D('0.05'))}; при этом возмездные "
    f"обязательства по классу 25.1 отрицательны ({t_mln(nw_r251)}). По-видимому, это переквалификация части возмездных "
    "обязательств в прямые (интерпретация), а не оплата труда. Классы 11.1–13.0 фонда (14,2 млрд) от неё не зависят.")
FUND_APP_MAP = {"F001": "097-4930.001", "F002": "097-4930.002", "F003": "097-4930.003", "F004": "097-4930.004", "F005": "097-4930.005"}
for key, a in FUND_APP_MAP.items():
    v = RP[key]["DR_t"]
    b = acls(a, "reimbursable") + acls(a, "direct")
    n2 = av(a, "reimbursable", "2001") + av(a, "direct", "1001")
    add(VS, f"B4.f.{a}", S, LABEL2[key], "классы 11.1–13.0 (D + R, File B) против классов Приложения (прямые + возмездные)",
        "A(File B) против A(Прил.)", "2025 фин. г. — факт", v, f"{OUT_DIST}, строка Р.{key}.DR", b,
        asrc(a, [("reimbursable", c) for c in CLS] + [("direct", c) for c in CLS]), "mln", ("pct", 3),
        "Ош" if a == NW else "", f"Численность 1001 + 2001 = {n2} чел.; на одного служащего по File B — {t_rate(v / n2 * 1000)}." if n2 else "")
for row in VS:
    if row["id"] == "B4.f.097-4930.003" and row["статус"] == "вне допуска":
        row["код"] = "Ош?"
        row["пояснение"] += (" Структура File B нормальна (B5.acc.097-4930.003.R), в Приложении искажена (аномалия A09); "
                             "причина разницы итогов не установлена — проверить по форме OP-8 / Fund-14 фонда.")
fx_app = sum((acls(a, "reimbursable") + acls(a, "direct") for a in ("097-4931", "097-4932", "097-4950", "097-4555")), Z)
add(VS, "B4.f.other", S, LABEL2["FX"], "классы 11.1–13.0 (File B) против классов Приложения", "A(File B) против A(Прил.)",
    "2025 фин. г. — факт", RP["FX"]["DR_t"], f"{OUT_DIST}, строка Р.FX.DR", fx_app,
    "; ".join(asrc(a, [("reimbursable", c) for c in CLS]) for a in ("097-4931", "097-4932", "097-4950", "097-4555")), "mln", ("pct", 3), "")
app_funds = sum((acls(a, "reimbursable") + acls(a, "direct") for a in FUND_APP_MAP.values()), Z) + fx_app
add(VS, "B4.5", S, "все оборотные и управленческие фонды", "классы 11.1–13.0 (File B) против классов Приложения + E2",
    "A(File B) против A(Прил.) + E2", "2025 фин. г. — факт (E2 — оценка)", RP["FUNDS"]["DR_t"], f"{OUT_DIST}, строка Р.FUNDS.DR",
    app_funds + E2, "строки B4.f.* (B) + " + recsrc("O6.2"), "bln", ("pct", 3), "М", f"Без E2 классы Приложения — {t_mln(app_funds)}.")
add(VS, "B4.6", S, "все оборотные и управленческие фонды", "стоимость содержания одного служащего: File B / численность категории обзорного тома",
    "A / N(категория «Оборотные фонды МО»)", "2025 фин. г. — факт", RP["FUNDS"]["DR_t"] / D(CMP[("appropriation", "Defense Working Capital Fund")]["c_fte"]) * 1000,
    f"{OUT_DIST}, строка Р.FUNDS.DR; {F_CMP}, строка {CMP[('appropriation', 'Defense Working Capital Fund')]['_line']}",
    fmt="rate", tol=("range", RATE_LO, RATE_HI), code="М", expl="Численность категории включает косвенный найм (код М).")

# --- 5. Структура выплат
S = "5. Структура выплат: отношения классов против столбцов p и o формы OP-8"
for key, lab in (("TOTAL", "всего с фондами"), ("NOFUNDS", "без фондов")):
    for fs, fl in (("DR", "D + R"), ("D", "D"), ("R", "R")):
        x = RP[key][fs]
        b = x["11.1"] + x["11.3"]
        add(VS, f"B5.p.{key}.{fs}", S, f"МО, {lab}, {fl}, вариант Р", "12.1 / (11.1 + 11.3), % — против p = j / d (T3)",
            "A_12.1 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(x["12.1"], b), f"{OUT_DIST}, строка Р.{key}.{fs}",
            P_T3, op8src("T", "T3", "j_benefits / d_basic"), "pct", ("pp", 2), "", "")
        add(VS, f"B5.o.{key}.{fs}", S, f"МО, {lab}, {fl}, вариант Р", "11.5 / (11.1 + 11.3), % — против o = h / d (T3)",
            "A_11.5 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(x["11.5"], b), f"{OUT_DIST}, строка Р.{key}.{fs}",
            O_T3, op8src("T", "T3", "h_variables / d_basic"), "pct", None, "М", "")
for row in VS:
    if row["id"].startswith("B5.p.") and row["статус"] == "вне допуска":
        row["код"] = "Ош?/М"
        row["пояснение"] = ("Вне ±2 п. п.: у счетов 017-1804, 057-3600, 017-1319 возмездные социальные выплаты — 5–13 % окладов "
                            "(B5.acc.*.R): по-видимому, социальные выплаты возмездных служащих отражены в прямых обязательствах; "
                            "по сумме D + R структура в допуске.")
    if row["id"].startswith("B5.o."):
        row["пояснение"] = ("Справочно: часть счетов ВВС не выделяет 11.5 (аномалия A10); в оборотном фонде ВВС 11.5 завышен (A09).")
for u in sorted(units_of("Р", "TOTAL"), key=lambda u: (u["fa"], u["sub"])):
    for fs in ("D", "R"):
        b = u[fs]["11.1"] + u[fs]["11.3"]
        if abs(b) < 100:
            continue
        uid = u["fa"] + ("." + u["sub"] if u["fa"] == "097-4930" else "")
        row = add(VS, f"B5.acc.{uid}.{fs}", S, f"счёт {uid}, признак {fs}", "12.1 / (11.1 + 11.3), % — против p (T3)",
                  "A_12.1 / (A_11.1 + A_11.3)", "2025 фин. г. — факт", share(u[fs]["12.1"], b),
                  f"{F_SUB}, строка {u['line']} (oc11_1_{fs}, oc11_3_{fs}, oc12_1_{fs})", P_T3,
                  op8src("T", "T3", "j_benefits / d_basic"), "pct", ("pp", 5), "",
                  f"11.5 / (11.1 + 11.3) = {t_pct(share(u[fs]['11.5'], b))}; 11.1 + 11.3 = {t_mln(b)}.")
        if row["статус"] == "вне допуска":
            row["код"] = "Ош?/М"
add(VS, "B5.T1", S, "форма OP-8, граждане США (T1)", "p и o по строке T1 (справочно)", "j / d; h / d", "2025 фин. г. — факт",
    P_T1, op8src("T", "T1", "j_benefits / d_basic"), O_T1, op8src("T", "T1", "h_variables / d_basic"), "pct", None, "", "A — p (T1), B — o (T1).")
add(VS, "B5.13", S, "МО, вариант Р", "класс 13.0 (D + R) против строки «выплаты бывшим служащим» формы OP-8", "A_13.0 против BFP",
    "2025 фин. г. — факт", RP["TOTAL"]["DR"]["13.0"], f"{OUT_DIST}, строка Р.TOTAL.DR, oc13_0", BFPk, op8src("T", "BFP", "k_comp_benefits"),
    "mln", ("pct", 10), "М", "В варианте К класс 13.0 включает 097-8335 (15,7 млн долл., бывшие военнослужащие).")
add(VS, "B5.118", S, "МО, вариант Р", "класс 11.8 (D + R) — в форме OP-8 отдельно не выделяется", "A_11.8", "2025 фин. г. — факт",
    RP["TOTAL"]["DR"]["11.8"], f"{OUT_DIST}, строка Р.TOTAL.DR, oc11_8", fmt="mln", code="М")

# --- 6. «Содержание военнослужащих» ВМС
S = "6. «Содержание военнослужащих» ВМС: класс 11.1 в обязательствах и кассовых расходах"
for a, nm in (("017-1453", "«Содержание военнослужащих» ВМС (Military Personnel, Navy)"),
              ("017-1405", "«Содержание военнослужащих» резерва ВМС (Reserve Personnel, Navy)")):
    for fs in ("D", "R"):
        o, rr = raw_sum(lambda x, a=a, fs=fs: x["fa"] == a and x["oc"] == "11.1" and x["fs"] == fs)
        out, _ = raw_sum(lambda x, a=a, fs=fs: x["fa"] == a and x["oc"] == "11.1" and x["fs"] == fs, "out")
        if not rr:
            continue
        add(VS, f"B6.{a}.11.1.{fs}", S, f"{nm}, {a}, признак {fs}", "класс 11.1: обязательства (A) против кассовых расходов (B)",
            "Σ obligations_incurred; Σ gross_outlay_amount_FYB_to_period_end", "2025 фин. г. — факт", o,
            f"{RAW_SHORT}: federal_account_symbol={a}, object_class_code=11.1, D/R={fs}; строк — {len(rr)}; крупнейшие: {raw_lines(rr, 4)}",
            out, "тот же отбор, gross_outlay_amount_FYB_to_period_end", "mln", None, "Ош",
            "Ошибка классификации проявляется в кассовых расходах: денежное довольствие военнослужащих выплачено по классу 11.1, "
            "а обязательства отражены по классам 11.6, 11.7, 12.2 (B6.*.mil)." if fs == "D" else
            "Возмездные обязательства и кассовые расходы равны; при методике по обязательствам вклад в 11.1 — нетто "
            f"{t_mln(o)} (D + R вместе — B6.{a}.net).")
    mil_o, rr = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] in ("11.6", "11.7", "12.2") and x["fs"] == "D")
    mil_out, _ = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] in ("11.6", "11.7", "12.2") and x["fs"] == "D", "out")
    add(VS, f"B6.{a}.mil", S, f"{nm}, {a}, признак D", "классы военнослужащих 11.6 + 11.7 + 12.2: обязательства (A) против кассовых расходов (B)",
        "Σ obligations_incurred; Σ gross_outlay", "2025 фин. г. — факт", mil_o,
        f"{RAW_SHORT}: federal_account_symbol={a}, классы 11.6, 11.7, 12.2, D; строк — {len(rr)}; крупнейшие: {raw_lines(rr, 4, 'obl')}",
        mil_out, "тот же отбор", "mln", None, "Ош", "")
    net, rr = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] in CLS)
    add(VS, f"B6.{a}.net", S, f"{nm}, {a}", "классы 11.1–13.0 (D + R), обязательства — вклад в A_СГС, если счёт не исключать",
        "Σ_k A_k", "2025 фин. г. — факт", net, f"{F_ACC}, строка {ACC[a]['_line']} (oc11_13_D + oc11_13_R)", fmt="mln", code="М",
        expl="Мал: исключение статьи «Содержание военнослужащих» при расчёте по обязательствам 2025 фин. г. меняет итог "
             "незначительно; оно необходимо для кассовых расходов и для лет, когда ошибка затрагивает обязательства.")
o1, _ = raw_sum(lambda x: x["fa"] in ("017-1453", "017-1405") and x["oc"] == "11.1" and x["fs"] == "D", "out")
add(VS, "B6.sum", S, "017-1453 + 017-1405, признак D", "кассовые расходы по классу 11.1 — против диапазона методики 35,8–38,8 млрд долл.",
    "Σ gross_outlay (11.1, D)", "2025 фин. г. — факт", o1, "B6.017-1453.11.1.D + B6.017-1405.11.1.D", fmt="bln", code="Ош",
    expl="В пределах диапазона методики; формулировку методики («относят к классу 11.1 денежное довольствие») для 2025 фин. г. "
         "следует уточнить: «в кассовых расходах»; обязательства по классу 11.1 — нетто около нуля.")
other_mil = []
for a in ART_ACCOUNTS["MILPERS"]:
    if a in ("017-1453", "017-1405") or a not in ACC:
        continue
    o, _ = raw_sum(lambda x, a=a: x["fa"] == a and x["oc"] == "11.1", "out")
    other_mil.append((a, o))
mx = max(other_mil, key=lambda z: abs(z[1]))
add(VS, "B6.other", S, "прочие счета «Содержания военнослужащих» (СВ, морская пехота, ВВС, Космические силы)",
    "кассовые расходы (не обязательства) по классу 11.1, всего", "Σ gross_outlay (11.1)", "2025 фин. г. — факт", sum((o for _, o in other_mil), Z),
    f"{RAW_SHORT}: счета {', '.join(a for a, _ in other_mil)}, класс 11.1", fmt="mln", code="—",
    expl=f"Ошибка в кассовых расходах — только у ВМС; наибольшее значение у прочих — {mx[0]} ({t_mln(mx[1])}). Нетто-обязательства "
         "классов 11.1–13.0 этих счетов — B6.other.net.")
other_net = [(a, D(ACC[a]["oc11_13_D"]) + D(ACC[a]["oc11_13_R"])) for a in ART_ACCOUNTS["MILPERS"]
             if a in ACC and a not in ("017-1453", "017-1405")]
add(VS, "B6.other.net", S, "прочие счета «Содержания военнослужащих» (СВ, морская пехота, ВВС, Космические силы)",
    "классы 11.1–13.0 (D + R), нетто-обязательства, всего", "Σ_k A_k", "2025 фин. г. — факт", sum((v for _, v in other_net), Z),
    f"{F_ACC}, строки {', '.join(str(ACC[a]['_line']) for a, _ in other_net)} (oc11_13_D + oc11_13_R)", fmt="mln", code="М",
    expl="По счетам — от " + t_mln(min(v for _, v in other_net)) + " до " + t_mln(max(v for _, v in other_net)) + "; ненулевые: " +
         "; ".join(f"{a} ({t_mln(v)})" for a, v in sorted(other_net, key=lambda z: -abs(z[1])) if abs(v) >= D("0.05")) +
         ". Вместе с B6.017-1453.net и B6.017-1405.net — нетто статьи «Содержание военнослужащих» (Р.MILPERS.DR).")

# --- 7. Стоимость содержания по статьям (справочно)
S = "7. Стоимость содержания одного служащего по статьям: File B / численность категорий обзорного тома"
CAT = {"OM_ACT": ["O&M Active & Defense-Wide"], "OM_RES": ["O&M Reserve", "O&M National Guard"], "RDTE": ["Research, Test & Evaluation"],
       "DHP": ["Defense Health Program"], "MILCON": ["Military Construction"], "FH": ["Family Housing"],
       "FUNDS": ["Defense Working Capital Fund"]}
for key, cats in CAT.items():
    n = sum((D(CMP[("appropriation", c)]["c_fte"]) for c in cats), Z)
    add(VS, f"B7.{key}", S, LABEL2[key], "классы 11.1–13.0 (File B, вариант Р) / среднегодовая численность категории",
        "A_s / N_s", "2025 фин. г. — факт", RP[key]["DR_t"] / n * 1000,
        f"{OUT_DIST}, строка Р.{key}.DR; {F_CMP}, строки {', '.join(str(CMP[('appropriation', c)]['_line']) for c in cats)}",
        fmt="rate", tol=("range", RATE_LO, RATE_HI), code="М",
        expl={"MILCON": "Предположение: численность категории (0,7 тыс. чел.) не покрывает всех служащих, оплачиваемых по 021-2050 "
                        f"(возмездные классы {t_mln(sum((u['R'][c] for u in units_of('Р', 'MILCON') if u['fa'] == '021-2050' for c in CLS), Z))}; "
                        f"строка 2001 «Приложения» по счёту — {t_n(av('021-2050', 'reimbursable', '2001'))}, {asrc('021-2050', [('reimbursable', '2001')])}); "
                        "требует бюджетного обоснования «Строительства военных объектов» СВ.",
              "FH": "Ниже диапазона. Предположение: в категории высока доля рабочих (Federal Wage System) и косвенного найма, который "
                    "входит в численность категории (код М); источника о составе категории в проекте нет.",
              "RDTE": "Выше диапазона — см. задачу A (A3.10)."}.get(key, "Численность категории включает косвенный найм (код М)."))

# --- 8. Итоговая сверка с Приложением + E1 + E2 (O6.x)
S = "8. Итоговая сверка: File B против «Приложения к бюджету» + оценок E1, E2 (прежняя таблица O6.x)"
O55, O63 = D(REC["O5.5"]["A_значение"]), D(REC["O6.3"]["A_значение"])
add(VS, "B8.1", S, "МО, вариант Р", "классы без 11.8 (File B) против классов Приложения + E1 + E2 (O6.3)",
    "A_СГС − A_11.8 против O6.3", "2025 фин. г. — факт", tt118, f"{OUT_DIST}, строка Р.TOTAL.DR (итого − oc11_8)", O63, recsrc("O6.3"),
    "bln", ("pct", 3), "Ф/М", "Разложение разницы — B8.2–B8.4. Допуск ±3 % принят по аналогии; при ±5 % разница была бы в допуске.")
fb_d_cmp = dNF118 + deca_d118
add(VS, "B8.2", S, "прямое направление (без фондов + Агентство продовольственных магазинов)", "вклад в разницу B8.1",
    "(A^D − A^D_11.8)(File B) − O1.4", "2025 фин. г. — факт", fb_d_cmp - O14, "B2.3", fmt="mln", code="Ф/М")
add(VS, "B8.3", S, "возмездное направление счетов, финансируемых ассигнованиями", "вклад в разницу B8.1",
    "A^R(без фондов, без 11.8)(File B) − E1", "2025 фин. г. — факт", (rNF - RP["NOFUNDS"]["R"]["11.8"]) - E1_TOT, "B3.1, B3.2", fmt="mln", code="Ф/М",
    expl="Главная составляющая: допущение E1 занижает возмездную оплату (в т. ч. «НИОКР» СВ +0,4 млрд, «БП и МТО» ВМС и СВ).")
funds118 = RP["FUNDS"]["DR_t"] - RP["FUNDS"]["DR"]["11.8"] - deca_d118
app_funds118 = sum((acls(a, "reimbursable", CLS_NO118) for a in list(FUND_APP_MAP.values()) + ["097-4931", "097-4932", "097-4950", "097-4555"]), Z)
add(VS, "B8.4", S, "оборотные и управленческие фонды (без класса 11.8 и без прямых классов Агентства продовольственных магазинов)", "вклад в разницу B8.1",
    "A(фонды, без 11.8)(File B) − (A^R(Прил.) + E2)", "2025 фин. г. — факт", funds118 - (app_funds118 + E2), "B4.1–B4.5", fmt="mln",
    code="М", expl="Охват отличается от B4.5 (там — все классы 11.1–13.0 фондов, включая 11.8 и прямые классы Агентства "
                   "продовольственных магазинов). После поправки E2 фонды по File B и Приложению близки.")
chk = (fb_d_cmp - O14) + ((rNF - RP["NOFUNDS"]["R"]["11.8"]) - E1_TOT) + (funds118 - (app_funds118 + E2))
add(VS, "B8.5", S, "контроль", "B8.2 + B8.3 + B8.4 против разницы B8.1", "сумма вкладов", "2025 фин. г.", chk, "B8.2–B8.4",
    tt118 - O63, "B8.1", "mln", ("abs", D("1.0"), "округление значения O6.3 прежней таблицы"), "О",
    "Арифметический контроль (тождество по построению: O6.3 = прямые классы + классы фондов + E1 + E2); остаток — округление "
    "значения O6.3 в прежней таблице до 0,001 млн долл.",
    status=None)

# --- 9. Кассовые расходы против обязательств (чувствительность)
S = "9. Кассовые расходы против обязательств по классам 11.1–13.0 (чувствительность итога)"
by_fa = defaultdict(lambda: [Z, Z, set()])
for u in units_of("Р", "TOTAL"):
    x = by_fa[u["fa"]]
    x[0] += sum((u["D"][c] + u["R"][c] for c in CLS), Z)
    x[1] += u["outD"] + u["outR"]
    x[2].add(u["line"])
SERV = {"021": "СВ, без оборотного фонда СВ", "017": "ВМС и морская пехота, без оборотного фонда ВМС",
        "057": "ВВС и Космические силы, без оборотного фонда ВВС",
        "097": "общеминистерские организации и все оборотные и управленческие фонды, в т. ч. фонды видов ВС"}
funds_in_097 = sum((u["D"][c] + u["R"][c] for u in units_of("Р", "FUNDS") if u["fa"].startswith("097-") for c in CLS), Z)
serv_tot = defaultdict(lambda: [Z, Z])
for a, (o, g, lines) in sorted(by_fa.items()):
    serv_tot[a[:3]][0] += o
    serv_tot[a[:3]][1] += g
    if abs(o) < 100:
        continue
    add(VS, f"B9.acc.{a}", S, f"счёт {a}", "кассовые расходы / обязательства, классы 11.1–13.0 (D + R)", "Σ O / Σ A",
        "2025 фин. г. — факт", g / o, f"{F_SUB}, строки {', '.join(map(str, sorted(lines)))} (outlay11_13_D + outlay11_13_R; oc11_13_D + oc11_13_R)",
        fmt="ratio", code="", expl=f"обязательства {t_mln(o)}, кассовые расходы {t_mln(g)}, разница {t_mln(o - g)}.")
for ag, (o, g) in sorted(serv_tot.items()):
    add(VS, f"B9.serv.{ag}", S, f"счета с кодом агентства {ag} ({SERV[ag]}), вариант Р", "кассовые расходы / обязательства, классы 11.1–13.0",
        "Σ O / Σ A", "2025 фин. г. — факт", g / o, f"строки B9.acc.{ag}-* и малые счета ({F_SUB})", fmt="ratio",
        code="Ош?" if ag == "021" else "",
        expl=f"обязательства {t_mln(o)}, кассовые расходы {t_mln(g)}, разница {t_mln(o - g)}." +
             (f" В т. ч. оборотные и управленческие фонды — {t_mln(funds_in_097)} обязательств." if ag == "097" else "") +
             (" У счетов СВ (кроме строительства) кассовые расходы на 5–16 % меньше обязательств, у прочих видов ВС — близки к ним; "
              "превышение File B над прямыми классами Приложения + E1 у счетов СВ сопоставимо с этим разрывом (B3.tot.*). "
              "Вероятно, часть обязательств СВ по классам оплаты труда не является начисленной оплатой (как у 021-2040, задача A); "
              "требует подтверждения отчётностью SF-133 / бюджетными обоснованиями СВ." if ag == "021" else ""))
army_gap = serv_tot["021"][0] - serv_tot["021"][1]
out_tot = sum((g for o, g in serv_tot.values()), Z)
add(VS, "B9.1", S, "МО, вариант Р", "кассовые расходы по классам 11.1–13.0 (с фондами) против итога формы OP-8 (T5, k)",
    "Σ O против k(T5)", "2025 фин. г. — факт", out_tot, "строки B9.serv.* (сумма кассовых расходов)", T5k,
    op8src("T", "T5", "k_comp_benefits"), "bln", ("pct", 5), "М",
    "Справочная оценка «по кассовым расходам»: включает выплаты по обязательствам прошлого года и не включает последний "
    "расчётный период текущего (взаимно погашаются при стабильной численности).")
add(VS, "B9.2", S, "МО, вариант Р", "итог по обязательствам за вычетом разрыва «обязательства − кассовые расходы» счетов СВ",
    "A_СГС − Σ_СВ (A − O) против k(T5)", "2025 фин. г. — оценка по факту", TTP - army_gap,
    f"{OUT_DIST}, строка Р.TOTAL.DR; B9.serv.021", T5k, op8src("T", "T5", "k_comp_benefits"), "bln", ("pct", 5), "М",
    f"Разрыв по счетам СВ — {t_mln(army_gap)}. Допущение: обязательства СВ по классам 11.1–13.0 сверх кассовых расходов — не оплата труда.",
    status="оценка")

# ============================================================================= основание допусков (п. 6 акта верификатора)
M_APP = "методика: File B против «Приложения» по прямым классам счёта (±3 %)"
M_OP8 = "методика: итог File B против формы OP-8 (±5 %)"
M_P = "методика: отношение 12.1 / (11.1 + 11.3) против p (±2 п. п.)"
M_RNG = "методика OP-8, табл. 6.1 (диапазон 120–185 тыс. долл.)"
AN_ACC = "по аналогии с допуском методики для сверки счёта с «Приложением» (±3 %); для этой сверки методика допуска не устанавливает"
AN_T1 = "по аналогии с допуском методики для прямых классов «Приложения» против T1 D (±3 %)"
NEW = "введён сверкой (допущение расчётчика)"
TOL_RULES = [
    (lambda i: i in ("A1.1", "A1.2"), "введён сверкой: проверка значения задания (точное совпадение)"),
    (lambda i: i in ("A1.4", "A2.7") or i.startswith("B2."), M_APP),
    (lambda i: i in ("A1.5", "A4.1", "B3.1") or i.startswith("B3.acc."), NEW + "; для оценки E1 методика допуска не устанавливает"),
    (lambda i: i in ("A1.6", "A1.7", "A1.8") or i.startswith("A1.15."), AN_ACC),
    (lambda i: i in ("A1.14", "B3.1b") or i.startswith("B3.tot.") or (i.startswith("A3.10.") and i.endswith(".fb")),
     NEW + " (D + R против «прямые классы „Приложения“ + E1»)"),
    (lambda i: i.startswith(("A3.2.", "A3.9.p.", "B5.p.")), M_P),
    (lambda i: i.startswith("B0.cls.13.0"), NEW + " (класс 13.0 в табл. 6.2 дан как «около 65»)"),
    (lambda i: i.startswith("B0."), "введён сверкой: округление значений табл. 6.2 базы знаний"),
    (lambda i: i.startswith("B1.0."), "введён сверкой: округление долей до 0,1"),
    (lambda i: i in ("B1.1", "B1.1К", "B1.2", "B1.3", "B9.1", "B9.2"), M_OP8),
    (lambda i: i in ("B1.4", "B1.5"), AN_T1),
    (lambda i: i == "B1.6", NEW),
    (lambda i: i.startswith("B4."), AN_ACC),
    (lambda i: i.startswith("B5.acc."), NEW + " (по счёту — шире, чем ±2 п. п. для МО в целом)"),
    (lambda i: i == "B5.13", NEW),
    (lambda i: i == "B8.1", AN_ACC + "; при ±5 % разница (+4,95 %) была бы в допуске"),
    (lambda i: i == "B8.5", "введён сверкой: арифметический контроль"),
]


def tol_origin(row):
    if row["допуск"] == "—":
        return "—"
    if "тыс. долл." in row["допуск"]:
        return M_RNG
    for pred, txt in TOL_RULES:
        if pred(row["id"]):
            return txt
    raise SystemExit(f"Нет основания допуска для строки {row['id']} ({row['допуск']})")


for row in A_ROWS + VS:
    row["основание_допуска"] = tol_origin(row)

# ============================================================================= запись
A_COLS = COLS
write(OUT_A, A_COLS, A_ROWS)
write(OUT_DIST, DIST_COLS, DIST)
write(OUT_VS, COLS, VS)
write(OUT_EXCL, EXCL_COLS, EXCL)

print("Задача A (021-2040):")
print(f"  File B 2025: D {r(D_A, 1)}, R {r(R_A, 1)}, всего {r(T_A, 1)} млн долл.; Приложение D {r(APP_D_A, 0)}, E1 {r(E1[ACC_A], 1)}")
print(f"  ставка: D {r(rateD, 1)}, R {r(rateR, 1)}, всего {r(rateT, 1)} тыс. долл.; Приложение {r(rate_app, 1)}")
print(f"  избыток 11.1 научно-технических программ: (а) {r(EXC_A, 1)}, (б) {r(EXC_B, 1)} млн долл.")
for variant in ("К", "Р"):
    res = VAR[variant]["res"]
    print(f"Вариант {variant}: всего {r(res['TOTAL']['DR_t'], 1)}; без фондов {r(res['NOFUNDS']['DR_t'], 1)}; фонды {r(res['FUNDS']['DR_t'], 1)}")
    for k in ("OM", "OM_ACT", "OM_RES", "RDTE", "DHP", "MILCON", "FH", "OTHER"):
        print(f"   {ART_LABEL[k][:60]:60s} {r(res[k]['DR_t'], 1):>10s}  {r(share(res[k]['DR_t'], res['TOTAL']['DR_t']), 1):>5s} %  "
              f"{r(share(res[k]['DR_t'], res['NOFUNDS']['DR_t']), 1):>5s} %")
print(f"E1: {r(E1_TOT, 1)} против File B R (15 счетов, без 11.8) {r(fb_e1_tot, 1)}; E2 {r(E2, 1)} [{r(E2_LO, 1)}; {r(E2_HI, 1)}]")
print(f"Оборотный фонд ВМС: File B {r(nwD118 + nwR118, 1)} против Приложения {r(nw25, 0)} (+E2 = {r(nw25 + E2, 1)})")
st = defaultdict(int)
for row in VS + A_ROWS:
    st[row["статус"]] += 1
print("Статусы:", dict(st))
print("Записано:", OUT_A, OUT_DIST, OUT_VS, OUT_EXCL)
