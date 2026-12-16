#!/usr/bin/env python3
"""Денежное довольствие (ДД) военнослужащих США по видам вооружённых сил (ВС): расчётная таблица, редакция 1.1.

Теоретическая основа — docs/methodology/teoriya_dd_voennosluzhashchikh_v1.md (разд. 1.2, 3.1–3.5): элементы ДД по
строкам формы M-1, модель d_s = b_s (1 + k_жил + k_пит + k_сп + k_проч + k_отч), факторное разложение
ΔДД = (N̄1 − N̄0)·d0 + N̄1·(d1 − d0).

Редакция 1.1 (замечания рецензента; все id редакции 1 сохранены с прежними значениями, показатели новой модели —
под новыми id с меткой «м11»):
  * начисления TRICARE — нормативная сумма на 1 чел. (10 U.S.C. § 1115(b)), а не доля оклада: τ = T / N̄;
    k_отч_м11 = k_пф + k_tsp + k_сс (без TRICARE); d = b(1 + Σk_м11) + τ (то же число, что d ред. 1);
  * нераспределённая корректировка Конгресса K — отдельное слагаемое: ДД = N̄·d + R_м11 + K;
    факторы ΔДД = (N̄1 − N̄0)·d0 + N̄1·(d1 − d0) + ΔR_м11 + ΔK;
    Δd = Δb·(1 + Σk0_м11) + b1·Σ Δk_i + Δτ; вклад оклада N̄1(1 + Σk0)Δb = N̄1(1 + Σk0)·b0·g_ож (ставки) + остаток (состав);
  * разд. Н — нормативные проверки (τ, соц. страхование 7,65 %, пенсионный фонд, TSP ≤ 5 %, BAS офицеров);
  * разд. И — мост от ассигнований к обязательствам (Program and Financing «Приложения», 2025–2026) и рост запроса
    2027 г. к оценке обязательств 2026 г.;
  * разд. Б — средняя численность по табл. 5-2 «Аналитических перспектив» против формулы (1);
  * разд. Ж — категории отобранного резерва (обучаемые, в подготовке, на постоянной службе) и ДД на 1 чел. по категориям;
  * разд. Е — счёт 097-0041 (Concurrent Receipt Accrual Payments to the Military Retirement Fund), 2025.

Запуск:  python3 -I tools/dd_po_vidam_vs.py   (PDF не нужны; сначала — tools/dd_nabory_v11.py, если наборов нет)
Результат: data/milpers/dd_po_vidam_vs_v1.1.csv (длинный формат: одна строка — один показатель; столбцы как в
data/reconciliation/po_vidam_vs_fy2025.csv + «компонент»). Редакция 1 (data/milpers/dd_po_vidam_vs.csv) не
перезаписывается; она воспроизводится скриптом коммита 57f7970.

Входные данные (только наборы data/milpers; числа из PDF вручную не переносятся):
  m1_elements_fy2027_request_hrpt119-715.csv — строки M-1 доклада H. Rept. 119-715, столбец Budget Request
      (запрос на 2027 фин. г.), с. 31–46 файла; столбец Committee Recommended — только итоги (справочно);
  m1_elements_fy2026_enacted_jes.csv — строки M-1 совместного пояснительного заявления (JES) к P.L. 119-75, разд. A,
      столбец Final Bill (закон на 2026 фин. г.), с. 27–52 файла;
  m1_elements_po_vidam_vs.csv — свод элементов (только контроль: пересчёт должен совпасть);
  m1_end_strength_hrpt_jes.csv — численность на конец года из докладов (утверждённая, запрос);
  m1_text_quotes_hrpt_jes.csv — повышение ДД с 1 января 2026 г. (3,8 %) и итоги раздела I в тексте докладов;
  milpers_svod_po_vidam_vs.csv — «Приложение к бюджету США на 2027 фин. г.»: численность на конец года
      (2025 факт, 2026 оценка, 2027 запрос; офицеры, рядовой и сержантский состав, курсанты), таблица вводной части
      с начислениями TRICARE;
  appendix_fy2027_milpers_lines.csv — «Приложение»: строки Program and Financing и Object Classification 23 счетов;
  appendix_fy2027_milpers_intro.csv — «Приложение», вводная часть: итоги таблицы TRICARE, повышение 7/6/5 %, RMC;
  fileb_fy2025_milpers_summary.csv — USAspending.gov, File B, 2025 фин. г. (обязательства по счетам, программной
      деятельности, классам); sverka_fileb_vs_appendix_fy2025.csv — прежняя сверка (только контроль).
  povyshenie_oklada_fy2026_2027.csv — повышение оклада: 3,8 % (JES, с. 23), 7/6/5 % («Приложение», с. 235),
      6,2 % в среднем (CRS IN12706, с. 2) — набор строится tools/dd_nabory_v11.py;
  ap_fy2027_t5-2_military_fte.csv — «Аналитические перспективы», табл. 5-2 (среднегодовая численность военнослужащих).

Методика (кратко):
  * Элементы регулярных сил: офицеры — строки 5–55 (подстатья 1), рядовой и сержантский состав — 60–105
    (подстатья 2) и 115–121 (подстатья 4); BAS рядового состава — стр. 115, питание в натуральной форме —
    стр. 120 и 121 (подстатья 4 без BAS). R = курсанты (110) + переезды (подстатья 5) + прочие (подстатья 6) +
    возмещаемые (Less Reimbursables) + нераспределённая корректировка. Итог раздела I — ассигнование счёта;
    начисления TRICARE — строки 300 (вне раздела I); ДД с начислениями = итог раздела I + TRICARE.
  * Средняя численность (оценка): N̄_t = (ES_{t−1} + ES_t)/2 по «Приложению» (2026: факт 2025 и оценка 2026;
    2027: оценка 2026 и запрос 2027), отдельно офицеры и рядовой состав; курсанты в знаменатель не входят.
  * На 1 чел.: офицеры — подстатья 1 / N̄_оф; рядовой состав — подстатьи 2 и 4 / N̄_рс; всего — / (N̄_оф + N̄_рс).
  * Коэффициенты: b = оклад / N̄; k_жил = BAH / оклад; k_пит = (BAS + питание в натуральной форме) / оклад;
    k_сп = (поощрительные + специальные) / оклад; k_проч = (прочие пособия + выходные) / оклад;
    k_отч = (пенсионный фонд + TSP + соц. страхование + TRICARE) / оклад. Проверка: N̄·b(1 + Σk) + R = ДД
    с начислениями — точно (дроби Fraction).
  * Факторный анализ (основной вариант — ДД с начислениями без R, т. к. R не зависит от численности):
    ΔДД = (N̄1 − N̄0)·d0 + N̄1·(d1 − d0) + ΔR; Δd = Δb·(1 + K0) + b1·ΣΔk_i. Вариант с R — справочно.
  * Ожидаемый рост ставки оклада в 2027 фин. г. (3 месяца по ставкам 2026 г.): civcalc.fiscal_year_raise(6,2; 3,8).

Единицы: суммы M-1 — тыс. долл. (как напечатано, целые); «Приложение» — млн долл. (целые); File B — млн долл.
(8 знаков); численность — чел.; на 1 чел. — тыс. долл.; доли и изменения — %; коэффициенты — доли оклада.
Для текста — civcalc.r() (арифметическое округление): итоги — млрд долл. с 1 знаком; элементы — млн долл. с 1 знаком;
на 1 чел. — тыс. долл. с 1 знаком; доли — % с 1 знаком; коэффициенты — 3 знака; численность — тыс. чел. с 1 знаком.
Статус года: 2025 — факт; 2026 — закон (суммы) / оценка («Приложение», численность); 2027 — запрос.
"""
import csv
import importlib.util
import re
import sys
from decimal import Decimal, getcontext
from fractions import Fraction
from pathlib import Path

getcontext().prec = 50
ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)
r = civcalc.r
D = Decimal

F_K1 = "data/milpers/m1_elements_fy2027_request_hrpt119-715.csv"
F_K2 = "data/milpers/m1_elements_fy2026_enacted_jes.csv"
F_AGG = "data/milpers/m1_elements_po_vidam_vs.csv"
F_ESC = "data/milpers/m1_end_strength_hrpt_jes.csv"
F_QT = "data/milpers/m1_text_quotes_hrpt_jes.csv"
F_SVOD = "data/milpers/milpers_svod_po_vidam_vs.csv"
F_LINES = "data/milpers/appendix_fy2027_milpers_lines.csv"
F_INTRO = "data/milpers/appendix_fy2027_milpers_intro.csv"
F_FB = "data/milpers/fileb_fy2025_milpers_summary.csv"
F_FBSV = "data/milpers/sverka_fileb_vs_appendix_fy2025.csv"
F_RAISE = "data/milpers/povyshenie_oklada_fy2026_2027.csv"
F_AP52 = "data/milpers/ap_fy2027_t5-2_military_fte.csv"
OUT = "data/milpers/dd_po_vidam_vs_v1.1.csv"
DOC_AP = "«Аналитические перспективы» к бюджету США на 2027 фин. г., гл. 5, табл. 5-2"

DOC_K1 = "H. Rept. 119-715, столбец Budget Request"
DOC_K1R = "H. Rept. 119-715, столбец Committee Recommended"
DOC_K2 = "JES к P.L. 119-75 (разд. A), столбец Final Bill"
DOC_APP = "«Приложение к бюджету США на 2027 фин. г.»"
DOC_FB = "USAspending.gov, File B, 2025 фин. г., период 12"

YEARS = ("2026", "2027")
YSTAT = {"2025": "факт", "2026": "закон", "2027": "запрос"}
ESSTAT = {"2025": "факт", "2026": "оценка", "2027": "запрос"}
NSTAT = {"2026": "оценка (ES: факт 2025 и оценка 2026)", "2027": "оценка (ES: оценка 2026 и запрос 2027)"}
PPSTAT = {"2026": "закон; численность — оценка", "2027": "запрос; численность — оценка"}
CHSTAT = "запрос 2027 к закону 2026"

# ----------------------------------------------------------------------------- счета и группы
REG = [("СВ", "021-2010", "021-1004"), ("ВМС", "017-1453", "017-1000"), ("МП", "017-1105", "017-1001"),
       ("ВВС", "057-3500", "057-1007"), ("КС", "057-3510", "057-1010")]
RES = [("СВр", "СВ", "резерв", "021-2070", "021-1005"), ("ВМСр", "ВМС", "резерв", "017-1405", "017-1002"),
       ("МПр", "МП", "резерв", "017-1108", "017-1003"), ("ВВСр", "ВВС", "резерв", "057-3700", "057-1008"),
       ("СВнг", "СВ", "Национальная гвардия", "021-2060", "021-1006"),
       ("ВВСнг", "ВВС", "Национальная гвардия", "057-3850", "057-1009")]
REG_ACC = {s: a for s, a, m in REG}
REG_MED = {s: m for s, a, m in REG}
RES_ACC = {k: a for k, s, c, a, m in RES}
RES_MED = {k: m for k, s, c, a, m in RES}
RES_SVC = {k: (s, c) for k, s, c, a, m in RES}

G_REG = {"СВ": ["СВ"], "ВМС": ["ВМС"], "МП": ["МП"], "МинВМС": ["ВМС", "МП"], "ВВС": ["ВВС"], "КС": ["КС"],
         "МинВВС": ["ВВС", "КС"], "РЕГ": ["СВ", "ВМС", "МП", "ВВС", "КС"]}
VID = {"СВ": "СВ", "ВМС": "ВМС (без МП)", "МП": "МП", "МинВМС": "министерство ВМС (ВМС + МП)",
       "ВВС": "ВВС (без КС)", "КС": "КС", "МинВВС": "министерство ВВС (ВВС + КС)",
       "РЕГ": "МО: регулярные силы (5 видов ВС)"}
G_RES = {"СВр": ["СВр"], "СВнг": ["СВнг"], "СВ.РНГ": ["СВр", "СВнг"], "ВМСр": ["ВМСр"], "МПр": ["МПр"],
         "МинВМС.Р": ["ВМСр", "МПр"], "ВВСр": ["ВВСр"], "ВВСнг": ["ВВСнг"], "ВВС.РНГ": ["ВВСр", "ВВСнг"],
         "РЕЗ": ["СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"]}
VID_RES = {"СВр": ("СВ", "резерв"), "СВнг": ("СВ", "Национальная гвардия"), "СВ.РНГ": ("СВ", "резерв + НГ"),
           "ВМСр": ("ВМС (без МП)", "резерв"), "МПр": ("МП", "резерв"),
           "МинВМС.Р": ("министерство ВМС (ВМС + МП)", "резерв"), "ВВСр": ("ВВС", "резерв"),
           "ВВСнг": ("ВВС", "Национальная гвардия"), "ВВС.РНГ": ("ВВС", "резерв + НГ"),
           "РЕЗ": ("МО: резервы и НГ (6 счетов)", "резервы и НГ")}
# МО по всем компонентам: (регулярные группы, резервные счета)
G_ALL = {"МО": (["СВ", "ВМС", "МП", "ВВС", "КС"], ["СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"]),
         "МинСВ.все": (["СВ"], ["СВр", "СВнг"]), "МинВМС.все": (["ВМС", "МП"], ["ВМСр", "МПр"]),
         "МинВВС.все": (["ВВС", "КС"], ["ВВСр", "ВВСнг"]), "ВМС.все": (["ВМС"], ["ВМСр"]),
         "МП.все": (["МП"], ["МПр"]), "ВВС.все": (["ВВС"], ["ВВСр", "ВВСнг"]), "КС.все": (["КС"], [])}
VID_ALL = {"МО": "МО всего", "МинСВ.все": "министерство СВ (СВ: регулярные, резерв, НГ)",
           "МинВМС.все": "министерство ВМС (ВМС и МП: регулярные и резервы)",
           "МинВВС.все": "министерство ВВС (ВВС и КС: регулярные, резерв, НГ)",
           "ВМС.все": "ВМС без МП (регулярные + резерв)", "МП.все": "МП (регулярные + резерв)",
           "ВВС.все": "ВВС без КС (регулярные, резерв, НГ)", "КС.все": "КС (только регулярные)"}

# ----------------------------------------------------------------------------- элементы ДД (регулярные силы)
# код, название, строки офицеров (подстатья 1), строки рядового и сержантского состава (подстатьи 2 и 4), элемент агрегата
ELEM = [
    ("basic", "базовый оклад (Basic Pay)", [5], [60], "basic_pay"),
    ("rpa", "отчисления в пенсионный фонд (Retired Pay Accrual)", [10], [65], "retired_pay_accrual"),
    ("tsp", "встречные взносы в Сберегательный план (TSP)", [11], [66], "tsp"),
    ("bah", "пособие на жильё (BAH)", [25], [80], "bah"),
    ("bas", "пособие на питание (BAS)", [30], [115], "bas"),
    ("sik", "питание в натуральной форме и доп. пособие на питание семьям (Subsistence-in-Kind, FSSA)", [],
     [120, 121], "subsistence_in_kind"),
    ("inc", "поощрительные выплаты (Incentive Pays)", [35], [85], "incentive_pays"),
    ("spec", "специальные выплаты (Special Pays)", [40], [90], "special_pays"),
    ("allow", "прочие пособия (Allowances)", [45], [95], "allowances"),
    ("sep", "выходные пособия (Separation Pay)", [50], [100], "separation_pay"),
    ("sst", "взносы на социальное страхование (Social Security Tax)", [55], [105], "social_security_tax"),
]
EN = {e[0]: e[1] for e in ELEM}
RITEMS = [("cadets", "курсанты военных академий (подстатья 3, стр. 110)"),
          ("pcs", "переезды к новому месту службы (подстатья 5)"),
          ("other", "прочие расходы на военнослужащих (подстатья 6)"),
          ("reimb", "за вычетом возмещаемых расходов (Less Reimbursables)"),
          ("undist", "нераспределённая корректировка (Undistributed Adjustment)")]
RN = dict(RITEMS)
SUBT = {"dd": "ДД офицеров и рядового состава (подстатьи 1, 2, 4)",
        "rmc": "бюджетный аналог RMC (оклад + BAH + BAS)",
        "tricare": "начисления TRICARE (строки 300)",
        "noR": "ДД с начислениями без R (подстатьи 1, 2, 4 + TRICARE)",
        "R": "R: курсанты, переезды, прочие, возмещаемые, корректировки",
        "sum_m1": "сумма строк M-1 (до вычета возмещаемых и корректировок)",
        "title1": "итог счёта — ассигнование (раздел I, Total, Title I)",
        "total": "ДД с начислениями (итог раздела I + TRICARE)",
        "grp_пит": "группа k_пит: BAS + питание в натуральной форме",
        "grp_сп": "группа k_сп: поощрительные + специальные выплаты",
        "grp_проч": "группа k_проч: прочие пособия + выходные пособия",
        "grp_отч": "группа k_отч без TRICARE: пенсионный фонд + TSP + соц. страхование"}
GRP = {"grp_пит": ["bas", "sik"], "grp_сп": ["inc", "spec"], "grp_проч": ["allow", "sep"], "grp_отч": ["rpa", "tsp", "sst"]}
CATN = {"оф": "офицеры", "рс": "рядовой и сержантский состав", "всего": "всего", "кур": "курсанты"}
KN = [("k_жил", "k_жил = BAH / оклад", ["bah"]),
      ("k_пит", "k_пит = (BAS + питание в натуральной форме) / оклад", ["bas", "sik"]),
      ("k_сп", "k_сп = (поощрительные + специальные) / оклад", ["inc", "spec"]),
      ("k_проч", "k_проч = (прочие пособия + выходные) / оклад", ["allow", "sep"]),
      ("k_отч", "k_отч = (пенсионный фонд + TSP + соц. страхование + TRICARE) / оклад", ["rpa", "tsp", "sst", "tricare"])]
# модель ред. 1.1: TRICARE — норматив на 1 чел. (τ), k_отч — только пенсионный фонд, TSP, соц. страхование
KN11 = KN[:4] + [("k_пф", "k_пф = отчисления в пенсионный фонд / оклад", ["rpa"]),
                 ("k_tsp", "k_tsp = встречные взносы в TSP / оклад", ["tsp"]),
                 ("k_сс", "k_сс = взносы на социальное страхование / оклад", ["sst"])]
KNORM, KSTRUCT = ("k_пф", "k_tsp", "k_сс"), ("k_жил", "k_пит", "k_сп", "k_проч")
NOTE_M1 = "модель ред. 1 (значение сохранено); в ред. 1.1 — "

RAZ = {
    "А": "А. Элементы ДД регулярных сил по строкам M-1: 2026 (закон, JES), 2027 (запрос, H. Rept. 119-715)",
    "Б": "Б. Численность на конец года и средняя численность (оценка)",
    "В": "В. ДД на одного военнослужащего; бюджетный аналог RMC",
    "Г": "Г. Коэффициенты модели d = b(1 + Σk) и проверка тождества; ред. 1.1: d = b(1 + Σk_м11) + τ, ДД = N̄·d + R_м11 + K",
    "Д": "Д. Факторный анализ 2026 → 2027; рост среднего оклада; отчисления в пенсионный фонд; модель ред. 1.1 (м11)",
    "Е": "Е. Факт 2025 фин. г.: «Приложение к бюджету» и File B; сверка",
    "Ж": "Ж. Резервы и Национальная гвардия",
    "З": "З. Итог по МО и сверка с вводной частью «Приложения»",
    "Н": "Н. Нормативные проверки (ред. 1.1): τ, соц. страхование, пенсионный фонд, TSP, BAS офицеров",
    "И": "И. Мост от ассигнований к обязательствам (Program and Financing «Приложения», 2025–2026; ред. 1.1)",
    "К": "К. Контроль",
    "АН": "АН. Особенности и несоответствия источников",
}

ROWS, IDS = [], set()
CHECKS = []  # (id, ok)


def read(path):
    with open(ROOT / path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dec(x):
    if isinstance(x, Fraction):
        return D(x.numerator) / D(x.denominator)
    if isinstance(x, (int, Decimal)):
        return D(x)
    return D(str(x))


QUANT = {"%": 6, "п. п.": 6, "тыс. долл. на 1 чел.": 6, "коэффициент (доля оклада)": 6, "чел.": 1,
         "млн долл.": 8, "тыс. долл.": 3, "тыс. долл. на 1 чел. (разность)": 6}


def fmt_exact(v, unit):
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        return v
    v = dec(v)
    if v == v.to_integral_value():
        return str(int(v))
    q = QUANT.get(unit, 6)
    return str(v.quantize(D(1).scaleb(-q)))


def add(id_, raz, pok, vid, komp, god, stat, val, unit, text, formula, src, accts="", note=""):
    if id_ in IDS:
        raise SystemExit(f"повтор id: {id_}")
    IDS.add(id_)
    ROWS.append({"id": id_, "раздел": RAZ[raz], "показатель": pok, "вид_ВС": vid, "компонент": komp, "год": god,
                 "статус_года": stat, "значение_точно": fmt_exact(val, unit), "единица": unit, "для_текста": text,
                 "формула": formula, "источник": src, "счета": accts, "примечание": note})


def check(id_, pok, ok, diff, unit, formula, src, note="", god="", vid="—", komp="—", known=""):
    """known — номер строки АН: расхождение первоисточников, известное и объяснённое (не ошибка расчёта)."""
    CHECKS.append((id_, bool(ok), known))
    text = "выполнено" if ok else (f"расхождение источников (см. {known})" if known else "НЕ ВЫПОЛНЕНО")
    add(id_, "К", pok, vid, komp, god, "контроль", diff, unit, text, formula, src, note=note)


# ----------------------------------------------------------------------------- форматирование для текста
def rr(x, p=1):
    """civcalc.r() без «−0,0» у величин, округляющихся до нуля."""
    s_ = r(x, p)
    return s_[1:] if s_.startswith("−") and not re.search(r"[1-9]", s_) else s_


def t_bln(v_th):
    return rr(dec(v_th) / 1000000, 1) + " млрд долл."


def t_mln(v_th):
    return rr(dec(v_th) / 1000, 1) + " млн долл."


def t_auto(v_th):
    return t_bln(v_th) if abs(dec(v_th)) >= 1000000 else t_mln(v_th)


def t_mln_app(v_mln, total=False):  # «Приложение»: целые млн долл.; итоги — млрд долл. с 1 знаком
    v = dec(v_mln)
    return (rr(v / 1000, 1) + " млрд долл.") if total else (rr(v, 0) + " млн долл.")


def t_mln_fb(v_mln, total=False):  # File B: элементы — млн долл. с 1 знаком; итоги — млрд долл.
    v = dec(v_mln)
    return (rr(v / 1000, 1) + " млрд долл.") if total else (rr(v, 1) + " млн долл.")


def t_pp(v):
    return rr(dec(v), 1) + " тыс. долл."


def t_pct(v, sign=False):
    s = rr(dec(v), 1) + " %"
    return ("+" + s) if (sign and dec(v) > 0 and not s.startswith("0,0")) else s


def t_k(v):
    return rr(dec(v), 3)


def t_pers(v):
    v = dec(v)
    return (r(v / 1000, 1) + " тыс. чел.") if abs(v) >= 1000 else (r(v, 0) + " чел.")


def pct_ch(v1, v0):
    if v0 in (0, None) or v1 is None:
        return None
    return (dec(v1) / dec(v0) - 1) * 100


# ----------------------------------------------------------------------------- загрузка M-1
def load_m1(path, column):
    acc = {}
    for x in read(path):
        if x["столбец"] != column:
            continue
        a = acc.setdefault(x["код_счёта"], {"svc": x["вид_ВС"], "comp": x["компонент"], "name": x["счёт"],
                                            "lines": {}, "hc": {}, "meta": {}})
        v = int(x["значение_тыс_долл"])
        pg = (x["стр_файла"], x["стр_печатная"])
        t = x["тип_строки"]
        if t == "m1_line":
            ln = int(x["строка_M1"])
            if ln in a["lines"]:
                raise SystemExit(f"повтор строки M-1 {ln} в {x['код_счёта']}")
            a["lines"][ln] = {"v": v, "title": x["название"], "ba": x["подстатья"][:3], "pg": pg}
        elif t == "health_care_contribution":
            ttl = x["название"].upper()
            key = "оф" if "OFFICER" in ttl else ("рс" if "ENLISTED" in ttl else "рез")
            a["hc"][key] = {"v": v, "pg": pg, "title": x["название"]}
        elif t in ("less_reimbursables", "undistributed_adjustment", "total_title_I", "total_account"):
            a["meta"][t] = {"v": v, "pg": pg, "title": x["название"]}
    return acc


M1 = {"2027": load_m1(F_K1, "Budget Request"), "2026": load_m1(F_K2, "Final Bill")}
M1REC = load_m1(F_K1, "Committee Recommended")
M1FILE = {"2027": F_K1, "2026": F_K2}
M1DOC = {"2027": DOC_K1, "2026": DOC_K2}


def pages_of(a, lines):
    ps = sorted({a["lines"][l]["pg"] for l in lines if l in a["lines"]}, key=lambda p: int(p[0]))
    return ps


def m1src(y, acct, lines=None, what=None):
    a = M1[y][acct]
    if lines is not None:
        ps = pages_of(a, lines)
        ln = "+".join(str(l) for l in lines if l in a["lines"])
        what = f"строки M-1 {ln}" if ln else "строк нет"
    else:
        ps = [what[1]]
        what = what[0]
    pgs = ", ".join(f"{p[0]}" for p in ps)
    pps = ", ".join(f"{p[1]}" for p in ps)
    return f"{M1FILE[y]}: {M1DOC[y]}, {a['name']} ({acct}), с. {pgs} файла ({pps} печ.), {what}"


def reg_values(y, s):
    """Значения элементов и итогов счёта регулярных сил s за год y (тыс. долл.) и адреса."""
    acct = REG_ACC[s]
    a = M1[y][acct]
    L = a["lines"]
    V, S = {}, {}
    covered = set()
    for e, name, lo, le, _ in ELEM:
        for cat, lines in (("оф", lo), ("рс", le)):
            present = [l for l in lines if l in L]
            covered.update(present)
            V[(e, cat)] = sum(L[l]["v"] for l in present)
            S[(e, cat)] = m1src(y, acct, lines) if lines else ""
        V[(e, "всего")] = V[(e, "оф")] + V[(e, "рс")]
        S[(e, "всего")] = m1src(y, acct, lo + le)
    core = {l for l, x in L.items() if x["ba"] in ("BA1", "BA2", "BA4")}
    if core != covered:
        raise SystemExit(f"{acct} {y}: строки подстатей 1, 2, 4 не покрыты элементами: {sorted(core ^ covered)}")
    for code, ba in (("cadets", "BA3"), ("pcs", "BA5"), ("other", "BA6")):
        lines = sorted(l for l, x in L.items() if x["ba"] == ba)
        V[(code, "всего")] = sum(L[l]["v"] for l in lines)
        S[(code, "всего")] = m1src(y, acct, lines) if lines else f"{M1FILE[y]}: {M1DOC[y]}, {acct}: строк {ba} нет"
    for code, key in (("reimb", "less_reimbursables"), ("undist", "undistributed_adjustment"),
                      ("title1", "total_title_I"), ("total", "total_account")):
        m = a["meta"][key]
        V[(code, "всего")] = m["v"]
        S[(code, "всего")] = m1src(y, acct, what=(f"строка «{m['title']}»", m["pg"]))
    for cat in ("оф", "рс"):
        h = a["hc"][cat]
        V[("tricare", cat)] = h["v"]
        S[("tricare", cat)] = m1src(y, acct, what=(f"строка 300 «{h['title']}»", h["pg"]))
    V[("tricare", "всего")] = V[("tricare", "оф")] + V[("tricare", "рс")]
    S[("tricare", "всего")] = S[("tricare", "оф")] + "; " + S[("tricare", "рс")].split(", с. ")[-1]
    V[("sum_m1", "всего")] = sum(x["v"] for x in L.values())
    S[("sum_m1", "всего")] = m1src(y, acct, sorted(L))
    return V, S


def derive(V):
    """Промежуточные итоги (одинаково для счёта и группы)."""
    for cat in ("оф", "рс", "всего"):
        V[("dd", cat)] = sum(V[(e[0], cat)] for e in ELEM)
        V[("rmc", cat)] = V[("basic", cat)] + V[("bah", cat)] + V[("bas", cat)]
        V[("noR", cat)] = V[("dd", cat)] + V[("tricare", cat)]
        for gc, parts in GRP.items():
            V[(gc, cat)] = sum(V.get((p_, cat), 0) for p_ in parts)
    V[("R", "всего")] = sum(V[(c, "всего")] for c, _ in RITEMS)
    return V


VAL, SRC = {}, {}
for y in YEARS:
    for s, acct, _ in REG:
        v, src = reg_values(y, s)
        VAL[(y, s)], SRC[(y, s)] = derive(v), src
    for g, members in G_REG.items():
        if len(members) == 1:
            continue
        keys = [k for k in VAL[(y, members[0])] if k[0] not in ("dd", "rmc", "noR", "R") and k[0] not in GRP]
        VAL[(y, g)] = derive({k: sum(VAL[(y, m)][k] for m in members) for k in keys})

# ----------------------------------------------------------------------------- «Приложение»: численность и строки
SVOD = read(F_SVOD)
ES, ESSRC = {}, {}
CAD_IND = ("ye_military_academy_cadets", "ye_naval_academy_midshipmen", "ye_air_force_academy_cadets")
for x in SVOD:
    ind = x["indicator"]
    if not ind.startswith("ye_"):
        continue
    acct = x["milpers_account"]
    cat = {"ye_officers": "оф", "ye_enlisted": "рс", "ye_total": "итог"}.get(ind, "кур" if ind in CAD_IND else ind[3:])
    ES[(acct, x["year"], cat)] = int(x["value"])
    ESSRC[(acct, x["year"], cat)] = (f"{F_SVOD}: {DOC_APP}, {x['address']}, с. {x['page']} файла "
                                     f"({x['printed_page']} печ.)")
for s, acct, _ in REG:
    for y in ("2025", "2026", "2027"):
        ES.setdefault((acct, y, "кур"), 0)

LINES = read(F_LINES)
APP = {}
for x in LINES:
    if x["schedule"] == "Appropriations language":
        continue
    key = (x["account_code"], x["schedule"][:2], x["block"], x["line"], x["year"])
    APP.setdefault(key, []).append(x)


def app(acct, sched, line, year, block=None):
    """Значение «Приложения» (млн долл.) — сумма повторяющихся строк (12.2) — и адрес; None, если строки нет."""
    cands = [k for k in APP if k[0] == acct and k[1] == sched and k[3] == line and k[4] == year
             and (block is None or k[2] == block)]
    if not cands:
        return None, ""
    rows = [x for k in cands for x in APP[k]]
    v = sum(int(x["value"]) for x in rows)
    x0 = rows[0]
    sch = "Program and Financing" if sched == "Pr" else f"Object Classification ({x0['block']})"
    rep = f", {len(rows)} строки (сумма)" if len(rows) > 1 else ""
    return v, (f"{F_LINES}: {DOC_APP}, счёт {acct}, {sch}, строка {line}{rep}, столбец «{x0['column_header']}», "
               f"с. {x0['page']} файла ({x0['printed_page']} печ.)")


INTRO = read(F_INTRO)
SVOD_IDX = {(x["milpers_account"], x["indicator"], x["year"]): x for x in SVOD}


def svod_val(acct, ind, year):
    x = SVOD_IDX.get((acct, ind, year))
    if x is None:
        return None, ""
    return int(x["value"]), (f"{F_SVOD}: {DOC_APP}, {x['address']}, с. {x['page']} файла ({x['printed_page']} печ.)")


# средняя численность по счетам регулярных сил
NBAR, NSRC = {}, {}
for s, acct, _ in REG:
    for y, y0 in (("2026", "2025"), ("2027", "2026")):
        for cat in ("оф", "рс", "кур"):
            NBAR[(y, s, cat)] = Fraction(ES[(acct, y0, cat)] + ES[(acct, y, cat)], 2)
        NBAR[(y, s, "всего")] = NBAR[(y, s, "оф")] + NBAR[(y, s, "рс")]
for g, members in G_REG.items():
    if len(members) > 1:
        for y in YEARS:
            for cat in ("оф", "рс", "кур", "всего"):
                NBAR[(y, g, cat)] = sum(NBAR[(y, m, cat)] for m in members)


def es_g(g, y, cat):
    return sum(ES[(REG_ACC[m], y, cat)] for m in G_REG[g])


def gaccts(g):
    return ", ".join(f"{REG_ACC[m]} / {REG_MED[m]}" for m in G_REG[g])


def gref(g, tmpl):
    return " + ".join(tmpl.format(s=m) for m in G_REG[g])


# ============================================================================= А. Элементы ДД регулярных сил
CATS_E = {"sik": ("рс", "всего")}
for g in G_REG:
    single = len(G_REG[g]) == 1
    for y in YEARS:
        V = VAL[(y, g)]
        t1 = V[("title1", "всего")]
        tot = V[("total", "всего")]
        for e, name, lo, le, _ in ELEM:
            for cat in CATS_E.get(e, ("оф", "рс", "всего")):
                lines = lo if cat == "оф" else (le if cat == "рс" else lo + le)
                src = SRC[(y, g)][(e, cat)] if single else gref(g, f"А.{{s}}.{y}.{e}.{cat}")
                form = f"Σ строк M-1 {'+'.join(map(str, lines))}" if single else "сумма видов ВС"
                add(f"А.{g}.{y}.{e}.{cat}", "А", f"{name}: {CATN[cat]}", VID[g], "регулярные", y, YSTAT[y], V[(e, cat)],
                    "тыс. долл.", t_mln(V[(e, cat)]), form, src, gaccts(g))
            add(f"А.{g}.{y}.{e}.всего.доля", "А", f"{name}: доля в итоге счёта (раздел I)", VID[g], "регулярные", y,
                YSTAT[y], dec(V[(e, "всего")]) / t1 * 100, "%", t_pct(dec(V[(e, "всего")]) / t1 * 100),
                f"А.{g}.{y}.{e}.всего / А.{g}.{y}.title1.всего × 100", f"строки А.{g}.{y}.{e}.всего, А.{g}.{y}.title1.всего",
                gaccts(g))
            add(f"А.{g}.{y}.{e}.всего.доля_полн", "А", f"{name}: доля в ДД с начислениями", VID[g], "регулярные", y,
                YSTAT[y], dec(V[(e, "всего")]) / tot * 100, "%", t_pct(dec(V[(e, "всего")]) / tot * 100),
                f"А.{g}.{y}.{e}.всего / А.{g}.{y}.total.всего × 100", f"строки А.{g}.{y}.{e}.всего, А.{g}.{y}.total.всего",
                gaccts(g))
        for code, name in RITEMS:
            src = SRC[(y, g)][(code, "всего")] if single else gref(g, f"А.{{s}}.{y}.{code}.всего")
            add(f"А.{g}.{y}.{code}.всего", "А", name, VID[g], "регулярные", y, YSTAT[y], V[(code, "всего")], "тыс. долл.",
                t_mln(V[(code, "всего")]) if V[(code, "всего")] != 0 else "—",
                "как напечатано" if code in ("reimb", "undist") and single else
                ("Σ строк подстатьи" if single else "сумма видов ВС"), src, gaccts(g),
                "в 2027 г. (запрос) нераспределённой корректировки нет (прочерк)" if code == "undist" and y == "2027" else "")
            add(f"А.{g}.{y}.{code}.всего.доля", "А", f"{name}: доля в итоге счёта (раздел I)", VID[g], "регулярные", y,
                YSTAT[y], dec(V[(code, "всего")]) / t1 * 100, "%", t_pct(dec(V[(code, "всего")]) / t1 * 100),
                f"А.{g}.{y}.{code}.всего / А.{g}.{y}.title1.всего × 100", f"строки А.{g}.{y}.{code}.всего", gaccts(g))
        # промежуточные итоги
        for code in ("dd", "rmc", "noR", "tricare", *GRP):
            for cat in ("оф", "рс", "всего"):
                if code in GRP:
                    form = " + ".join(f"А.{g}.{y}.{p_}.{cat}" for p_ in GRP[code] if (p_, cat) in V and not (p_ == "sik" and cat == "оф"))
                    src = f"строки А.{g}.{y}.<{', '.join(GRP[code])}>.{cat}"
                elif code == "tricare":
                    src = SRC[(y, g)][("tricare", cat)] if single else gref(g, f"А.{{s}}.{y}.tricare.{cat}")
                    form = "строка 300 (Health Care Contribution)" if cat != "всего" else "Σ строк 300 (офицеры + рядовой состав)"
                elif code == "dd":
                    form = {"оф": "Σ элементов подстатьи 1 (строки 5–55)", "рс": "Σ элементов подстатей 2 и 4 (строки 60–105, 115–121)",
                            "всего": "Σ 11 элементов (подстатьи 1, 2, 4)"}[cat]
                    src = f"строки А.{g}.{y}.<элемент>.{cat}"
                elif code == "rmc":
                    form = f"А.{g}.{y}.basic.{cat} + bah.{cat} + bas.{cat}"
                    src = f"строки А.{g}.{y}.basic/bah/bas.{cat}"
                else:
                    form = f"А.{g}.{y}.dd.{cat} + А.{g}.{y}.tricare.{cat}"
                    src = f"строки А.{g}.{y}.dd.{cat}, А.{g}.{y}.tricare.{cat}"
                v = V[(code, cat)]
                add(f"А.{g}.{y}.{code}.{cat}", "А", f"{SUBT[code]}: {CATN[cat]}", VID[g], "регулярные", y, YSTAT[y], v,
                    "тыс. долл.", t_auto(v) if code in ("dd", "noR") else t_mln(v), form, src, gaccts(g))
            add(f"А.{g}.{y}.{code}.всего.доля", "А", f"{SUBT[code]}: доля в итоге счёта (раздел I)", VID[g], "регулярные",
                y, YSTAT[y], dec(V[(code, "всего")]) / t1 * 100, "%", t_pct(dec(V[(code, "всего")]) / t1 * 100),
                f"А.{g}.{y}.{code}.всего / А.{g}.{y}.title1.всего × 100", f"строки А.{g}.{y}.{code}.всего", gaccts(g),
                "доля сверх итога раздела I (TRICARE — вне раздела I)" if code in ("tricare", "noR") else "")
        for code in ("R", "sum_m1", "title1", "total"):
            v = V[(code, "всего")]
            if code == "R":
                form, src = (f"А.{g}.{y}.cadets + pcs + other + reimb + undist", f"строки А.{g}.{y}.<cadets…undist>.всего")
            elif single:
                form = {"sum_m1": "Σ всех строк M-1 счёта (кроме 300)", "title1": "как напечатано (Total, Title I)",
                        "total": "как напечатано (Total, Military Personnel …)"}[code]
                src = SRC[(y, g)][(code, "всего")]
            else:
                form, src = "сумма видов ВС", gref(g, f"А.{{s}}.{y}.{code}.всего")
            add(f"А.{g}.{y}.{code}.всего", "А", SUBT[code], VID[g], "регулярные", y, YSTAT[y], v, "тыс. долл.",
                t_mln(v) if code == "R" else t_bln(v), form, src, gaccts(g))
            if code in ("R", "sum_m1", "title1", "total"):
                add(f"А.{g}.{y}.{code}.всего.доля", "А", f"{SUBT[code]}: в процентах итога счёта (раздел I)", VID[g],
                    "регулярные", y, YSTAT[y], dec(v) / t1 * 100, "%", t_pct(dec(v) / t1 * 100),
                    f"А.{g}.{y}.{code}.всего / А.{g}.{y}.title1.всего × 100", f"строки А.{g}.{y}.{code}.всего", gaccts(g))
    # изменение 2027 / 2026
    V0, V1 = VAL[("2026", g)], VAL[("2027", g)]
    keys = [(e[0], c) for e in ELEM for c in CATS_E.get(e[0], ("оф", "рс", "всего"))] + \
           [(c, "всего") for c, _ in RITEMS] + [(c, cat) for c in ("dd", "rmc", "noR", "tricare", *GRP) for cat in ("оф", "рс", "всего")] + \
           [(c, "всего") for c in ("R", "sum_m1", "title1", "total")]
    for k in keys:
        name = EN.get(k[0]) or RN.get(k[0]) or SUBT[k[0]]
        pc = pct_ch(V1[k], V0[k])
        add(f"А.{g}.изм.{k[0]}.{k[1]}", "А", f"{name}: {CATN[k[1]]}, изменение 2027 к 2026", VID[g], "регулярные",
            "2026–2027", CHSTAT, pc, "%", t_pct(pc, True) if pc is not None else "—",
            f"(А.{g}.2027.{k[0]}.{k[1]} / А.{g}.2026.{k[0]}.{k[1]} − 1) × 100", f"строки А.{g}.2027/2026.{k[0]}.{k[1]}",
            gaccts(g), "" if pc is not None else "база 2026 г. равна 0")
        if k[1] == "всего":
            dv = V1[k] - V0[k]
            add(f"А.{g}.Δ.{k[0]}.всего", "А", f"{name}: абсолютное изменение 2027 к 2026", VID[g], "регулярные",
                "2026–2027", CHSTAT, dv, "тыс. долл.", t_auto(dv), f"А.{g}.2027.{k[0]}.всего − А.{g}.2026.{k[0]}.всего",
                f"строки А.{g}.2027/2026.{k[0]}.всего", gaccts(g))

# ============================================================================= Б. Численность
ESC = read(F_ESC)
ESC_IDX = {}
for x in ESC:
    if x["таблица"].startswith("Overall"):
        continue
    ESC_IDX[(x["документ"][:4], x["строка"], x["столбец"])] = x
EN_SVC = {"СВ": "Army", "ВМС": "Navy", "МП": "Marine Corps", "ВВС": "Air Force", "КС": "Space Force",
          "СВр": "Army Reserve", "ВМСр": "Navy Reserve", "МПр": "Marine Corps Reserve", "ВВСр": "Air Force Reserve",
          "СВнг": "Army National Guard", "ВВСнг": "Air National Guard"}


def esc(doc, key, col):
    x = ESC_IDX[(doc, EN_SVC[key], col)]
    return int(x["значение_чел"]), (f"{F_ESC}: {x['документ']}, табл. {x['таблица']}, строка «{x['строка']}», "
                                    f"столбец «{x['столбец']}», с. {x['стр_файла']} файла ({x['стр_печатная']} печ.)")


for g in G_REG:
    single = len(G_REG[g]) == 1
    acct = REG_ACC.get(g)
    for y in ("2025", "2026", "2027"):
        for cat in ("оф", "рс", "кур", "итог"):
            v = es_g(g, y, cat)
            if g == "КС" and cat == "кур" or g == "МП" and cat == "кур":
                continue
            nm = {"оф": "офицеры", "рс": "рядовой и сержантский состав", "кур": "курсанты военных академий",
                  "итог": "итог вида ВС (с курсантами)"}[cat]
            add(f"Б.{g}.ES.{y}.{cat}", "Б", f"численность на конец года (End Strength): {nm}", VID[g], "регулярные", y,
                ESSTAT[y], v, "чел.", t_pers(v), "значение таблицы" if single else "сумма видов ВС",
                ESSRC[(acct, y, cat)] if single else gref(g, f"Б.{{s}}.ES.{y}.{cat}"), gaccts(g),
                "сноска «Приложения»: столбец 2026 — прогнозная численность (projected end strength)" if y == "2026" else "")
    for y in YEARS:
        y0 = str(int(y) - 1)
        for cat in ("оф", "рс", "кур", "всего"):
            if g in ("КС", "МП") and cat == "кур":
                continue
            v = NBAR[(y, g, cat)]
            nm = {"оф": "офицеры", "рс": "рядовой и сержантский состав", "кур": "курсанты (в знаменатель не входят)",
                  "всего": "офицеры и рядовой состав (без курсантов)"}[cat]
            form = (f"(Б.{g}.ES.{y0}.{cat} + Б.{g}.ES.{y}.{cat}) / 2" if cat != "всего"
                    else f"Б.{g}.N.{y}.оф + Б.{g}.N.{y}.рс")
            add(f"Б.{g}.N.{y}.{cat}", "Б", f"средняя численность за год (оценка): {nm}", VID[g], "регулярные", y, NSTAT[y],
                v, "чел.", t_pers(v), form, f"строки Б.{g}.ES.{y0}/{y}", gaccts(g),
                "средней численности за год (Average Strength) в источниках нет; оценка по численности на конец "
                "соседних лет («Приложение», с. 235)")
        pc = pct_ch(NBAR[("2027", g, "всего")], NBAR[("2026", g, "всего")])
    add(f"Б.{g}.N.изм.всего", "Б", "средняя численность (без курсантов): изменение 2027 к 2026", VID[g], "регулярные",
        "2026–2027", "оценка", pc, "%", t_pct(pc, True), f"(Б.{g}.N.2027.всего / Б.{g}.N.2026.всего − 1) × 100",
        f"строки Б.{g}.N.2027/2026.всего", gaccts(g))
    # численность в докладах Конгресса против «Приложения»
    for y, doc, col, st in (("2025", "JES ", "Fiscal year 2025 Authorized", "утверждено законом (P.L. 118-159)"),
                            ("2026", "JES ", "Fiscal year 2026 Final Bill", "закон (Final Bill) = утверждено P.L. 119-60"),
                            ("2027", "H. R", "Fiscal year 2027 Budget Request", "запрос")):
        if single:
            vc, srcc = esc(doc, g, col)
        else:
            vc, srcc = sum(esc(doc, m, col)[0] for m in G_REG[g]), gref(g, f"Б.{{s}}.ESк.{y}")
        va = es_g(g, y, "итог")
        add(f"Б.{g}.ESк.{y}", "Б", f"численность на конец года в докладе Конгресса ({'JES' if doc == 'JES ' else 'H. Rept. 119-715'})",
            VID[g], "регулярные", y, st, vc, "чел.", t_pers(vc), "значение таблицы" if single else "сумма видов ВС",
            srcc, gaccts(g))
        dlt = va - vc
        add(f"Б.{g}.ESразн.{y}", "Б", f"«Приложение» ({ESSTAT[y]}) минус доклад Конгресса ({st})", VID[g], "регулярные",
            y, f"«Приложение» ({ESSTAT[y]}) к докладу ({st})", dlt, "чел.", ("+" if dlt > 0 else "") + r(dlt, 0) + " чел.",
            f"Б.{g}.ES.{y}.итог − Б.{g}.ESк.{y}", f"строки Б.{g}.ES.{y}.итог, Б.{g}.ESк.{y}", gaccts(g),
            "совпадает" if dlt == 0 else
            ("2025: утверждённая законом численность против фактической; итог «Приложения» включает курсантов"
             if y == "2025" else "2026: оценка «Приложения» против утверждённой законом (Final Bill); итог «Приложения» "
             "включает курсантов"))
        pc = dec(dlt) / vc * 100
        add(f"Б.{g}.ESразн.{y}.pct", "Б", "то же, % от численности доклада", VID[g], "регулярные", y,
            f"«Приложение» ({ESSTAT[y]}) к докладу ({st})", pc, "%", t_pct(pc, True), f"Б.{g}.ESразн.{y} / Б.{g}.ESк.{y} × 100",
            f"строки Б.{g}.ESразн.{y}, Б.{g}.ESк.{y}", gaccts(g))
    # справочно: средняя численность 2026 по утверждённой законом численности (итог с курсантами)
    vc26 = sum(esc("JES ", m, "Fiscal year 2026 Final Bill")[0] for m in G_REG[g])
    n_alt = Fraction(es_g(g, "2025", "итог") + vc26, 2)
    add(f"Б.{g}.Nalt.2026.итог", "Б", "справочно: средняя численность 2026 по ES 2025 (факт) и ES 2026 (утверждено "
        "законом), с курсантами", VID[g], "регулярные", "2026", "оценка (справочно)", n_alt, "чел.", t_pers(n_alt),
        f"(Б.{g}.ES.2025.итог + Б.{g}.ESк.2026) / 2", f"строки Б.{g}.ES.2025.итог, Б.{g}.ESк.2026", gaccts(g),
        "для оценки чувствительности ДД на 1 чел. в 2026 г. к выбору численности; по категориям в докладах нет")
    n_main = NBAR[("2026", g, "всего")] + NBAR[("2026", g, "кур")]
    pc = (dec(n_main) / dec(n_alt) - 1) * 100
    add(f"Б.{g}.Nalt.2026.pct", "Б", "справочно: средняя численность 2026 (основная, с курсантами) против варианта по "
        "утверждённой численности", VID[g], "регулярные", "2026", "оценка (справочно)", pc, "%", t_pct(pc, True),
        f"((Б.{g}.N.2026.всего + Б.{g}.N.2026.кур) / Б.{g}.Nalt.2026.итог − 1) × 100", f"строки Б.{g}.N.2026, Б.{g}.Nalt.2026",
        gaccts(g))

# --- ред. 1.1: средняя численность с курсантами и табл. 5-2 «Аналитических перспектив»
for g in G_REG:
    for y in YEARS:
        v = NBAR[(y, g, "всего")] + NBAR[(y, g, "кур")]
        add(f"Б.{g}.Nкур.{y}", "Б", "средняя численность за год (оценка, формула (1)): офицеры, рядовой состав и курсанты",
            VID[g], "регулярные", y, NSTAT[y], v, "чел.", t_pers(v), f"Б.{g}.N.{y}.всего + Б.{g}.N.{y}.кур"
            if g not in ("МП", "КС") else f"Б.{g}.N.{y}.всего (курсантов нет)", f"строки Б.{g}.N.{y}.*", gaccts(g),
            "для сопоставления с табл. 5-2 «Аналитических перспектив» (курсанты военных академий входят в численность "
            "регулярных сил)")
AP52 = {}
for x in read(F_AP52):
    if x["показатель"].startswith("Department of War") and x["год"]:
        AP52[x["год"]] = (int(x["значение_чел"]), f"{F_AP52}: {DOC_AP}, строка «{x['строка']}», {x['год']} "
                                                  f"({x['статус']}), ячейка {x['лист']}!{x['ячейка']} файла {x['файл']}",
                          x["примечание"])
for y in ("2025", "2026", "2027"):
    v, src, nt = AP52[y]
    add(f"Б.МО.AP52.{y}", "Б", "среднегодовая численность военнослужащих МО (Full-Time Equivalents), табл. 5-2 "
        "«Аналитических перспектив»", "МО: военнослужащие", "регулярные и активированные резервисты", y,
        {"2025": "факт", "2026": "оценка", "2027": "оценка (запрос)"}[y], v, "чел.", t_pers(v), "значение таблицы", src, "",
        "охват: включены активированные военнослужащие НГ и резервов на действительной службе; не включён постоянный "
        "состав резервов (AGR), оплачиваемый из ассигнований резервов — " + nt.split(": ", 1)[-1])
    if y in YEARS:
        ours = NBAR[(y, "РЕГ", "всего")] + NBAR[(y, "РЕГ", "кур")]
        dv = v - ours
        add(f"Б.МО.AP52.{y}.разн", "Б", "табл. 5-2 «Аналитических перспектив» минус Σ средней численности по формуле (1) "
            "(пять видов ВС, с курсантами)", "МО: военнослужащие", "регулярные", y, NSTAT[y], dv, "чел.",
            ("+" if dv > 0 else "") + t_pers(dv), f"Б.МО.AP52.{y} − Б.РЕГ.Nкур.{y}", f"строки Б.МО.AP52.{y}, Б.РЕГ.Nкур.{y}",
            gaccts("РЕГ"), "разница — активированные резервисты (входят в табл. 5-2) и различие среднегодовой численности "
            "(FTE) и полусуммы численности на конец лет")
        pc = (dec(v) / dec(ours) - 1) * 100
        add(f"Б.МО.AP52.{y}.pct", "Б", "то же, % от средней численности по формуле (1)", "МО: военнослужащие", "регулярные",
            y, NSTAT[y], pc, "%", t_pct(pc, True), f"(Б.МО.AP52.{y} / Б.РЕГ.Nкур.{y} − 1) × 100",
            f"строки Б.МО.AP52.{y}, Б.РЕГ.Nкур.{y}", gaccts("РЕГ"))
pc = pct_ch(AP52["2027"][0], AP52["2026"][0])
add("Б.МО.AP52.изм", "Б", "среднегодовая численность военнослужащих МО (табл. 5-2): изменение 2027 к 2026",
    "МО: военнослужащие", "регулярные и активированные резервисты", "2026–2027", "оценка", pc, "%", t_pct(pc, True),
    "(Б.МО.AP52.2027 / Б.МО.AP52.2026 − 1) × 100", "строки Б.МО.AP52.*", "")

# ============================================================================= В. На одного военнослужащего
RMC_APP = {}
for x in INTRO:
    if x["table"] == "text" and x["group"] in ("rmc_enlisted_avg", "rmc_officers_avg"):
        RMC_APP[x["group"]] = (D(x["value"]) / 1000, f"{F_INTRO}: {DOC_APP}, вводная часть, с. {x['page']} файла "
                                                     f"({x['printed_page']} печ.), {x['note'][:60]}…")
PP = {}
for g in G_REG:
    for y in YEARS:
        V = VAL[(y, g)]
        for e, name, lo, le, _ in ELEM:
            for cat in CATS_E.get(e, ("оф", "рс", "всего")):
                v = dec(V[(e, cat)]) / dec(NBAR[(y, g, cat)])
                PP[(y, g, e, cat)] = v
                add(f"В.{g}.{y}.{e}.{cat}.на1", "В", f"{name} на 1 чел.: {CATN[cat]}", VID[g], "регулярные", y, PPSTAT[y],
                    v, "тыс. долл. на 1 чел.", t_pp(v), f"А.{g}.{y}.{e}.{cat} / Б.{g}.N.{y}.{cat}",
                    f"строки А.{g}.{y}.{e}.{cat}, Б.{g}.N.{y}.{cat}", gaccts(g))
        for code in ("dd", "rmc", "tricare", "noR"):
            for cat in ("оф", "рс", "всего"):
                v = dec(V[(code, cat)]) / dec(NBAR[(y, g, cat)])
                PP[(y, g, code, cat)] = v
                add(f"В.{g}.{y}.{code}.{cat}.на1", "В", f"{SUBT[code]} на 1 чел.: {CATN[cat]}", VID[g], "регулярные", y,
                    PPSTAT[y], v, "тыс. долл. на 1 чел.", t_pp(v), f"А.{g}.{y}.{code}.{cat} / Б.{g}.N.{y}.{cat}",
                    f"строки А.{g}.{y}.{code}.{cat}, Б.{g}.N.{y}.{cat}", gaccts(g),
                    "в RMC бюджета нет налоговой выгоды и стоимости предоставленного жилья; BAH и BAS — только у "
                    "получающих денежные пособия" if code == "rmc" else "")
        for code in ("R", "title1", "total"):
            v = dec(V[(code, "всего")]) / dec(NBAR[(y, g, "всего")])
            PP[(y, g, code, "всего")] = v
            add(f"В.{g}.{y}.{code}.всего.на1", "В", f"{SUBT[code]} на 1 чел. (без курсантов в знаменателе)", VID[g],
                "регулярные", y, PPSTAT[y], v, "тыс. долл. на 1 чел.", t_pp(v),
                f"А.{g}.{y}.{code}.всего / Б.{g}.N.{y}.всего", f"строки А.{g}.{y}.{code}.всего, Б.{g}.N.{y}.всего",
                gaccts(g), "полный ДД с начислениями TRICARE" if code == "total" else "")
        # вариант RMC рядового состава с питанием в натуральной форме
        v = (dec(V[("rmc", "рс")]) + V[("sik", "рс")]) / dec(NBAR[(y, g, "рс")])
        PP[(y, g, "rmc_sik", "рс")] = v
        add(f"В.{g}.{y}.rmc_sik.рс.на1", "В", "справочно: оклад + BAH + BAS + питание в натуральной форме на 1 чел.: "
            "рядовой и сержантский состав", VID[g], "регулярные", y, PPSTAT[y], v, "тыс. долл. на 1 чел.", t_pp(v),
            f"(А.{g}.{y}.rmc.рс + А.{g}.{y}.sik.рс) / Б.{g}.N.{y}.рс", f"строки А.{g}.{y}.rmc.рс, sik.рс, Б.{g}.N.{y}.рс",
            gaccts(g), "RMC включает «пособие на питание (food)»; питание в натуральной форме — стоимость пайка тех, кто BAS "
            "не получает")
    for k in [(e[0], c) for e in ELEM for c in CATS_E.get(e[0], ("оф", "рс", "всего"))] + \
             [(c, cat) for c in ("dd", "rmc", "tricare", "noR") for cat in ("оф", "рс", "всего")] + \
             [(c, "всего") for c in ("R", "title1", "total")]:
        pc = pct_ch(PP[("2027", g) + k], PP[("2026", g) + k])
        name = EN.get(k[0]) or SUBT[k[0]]
        add(f"В.{g}.изм.{k[0]}.{k[1]}.на1", "В", f"{name} на 1 чел.: {CATN[k[1]]}, изменение 2027 к 2026", VID[g],
            "регулярные", "2026–2027", CHSTAT, pc, "%", t_pct(pc, True) if pc is not None else "—",
            f"(В.{g}.2027.{k[0]}.{k[1]}.на1 / В.{g}.2026.{k[0]}.{k[1]}.на1 − 1) × 100",
            f"строки В.{g}.2027/2026.{k[0]}.{k[1]}.на1", gaccts(g))
    # сопоставление с RMC «Приложения» (2027)
    for cat, key in (("оф", "rmc_officers_avg"), ("рс", "rmc_enlisted_avg")):
        ref, rsrc = RMC_APP[key]
        v = PP[("2027", g, "rmc", cat)]
        add(f"В.{g}.2027.rmc.{cat}.App", "В", f"RMC в 2027 фин. г. по «Приложению» («более …»): {CATN[cat]}", VID[g],
            "регулярные", "2027", "запрос", ref, "тыс. долл. на 1 чел.", "более " + t_pp(ref), "значение текста", rsrc, "",
            "средний по МО; в RMC — оклад, BAH или стоимость предоставленного жилья, BAS и налоговая выгода (цитата)")
        d_ = v - ref
        add(f"В.{g}.2027.rmc.{cat}.разн", "В", f"бюджетный аналог RMC минус RMC «Приложения»: {CATN[cat]}", VID[g],
            "регулярные", "2027", "запрос", d_, "тыс. долл. на 1 чел.", t_pp(d_),
            f"В.{g}.2027.rmc.{cat}.на1 − В.{g}.2027.rmc.{cat}.App", f"строки В.{g}.2027.rmc.{cat}.на1, .App", gaccts(g),
            "расхождение: (1) BAH в бюджете — только у получающих денежное пособие (не проживающих в служебном жилье), "
            "а RMC включает стоимость предоставленного жилья (value of in-kind housing), которая в статью «Содержание "
            "военнослужащих» не входит; (2) налоговая выгода (related tax savings) — не расход бюджета; (3) знаменатель — "
            "оценка средней численности по численности на конец года; (4) в сумме за фин. г. октябрь–декабрь 2026 г. "
            "оплачиваются по ставкам 2026 г., а RMC «Приложения» приведено «с учётом этого повышения» (With this increase); "
            "(5) BAS не получают военнослужащие на питании в натуральной форме — стоимость пайка в строке 120 (см. "
            "В.*.rmc_sik.рс.на1)")
        pc = v / ref * 100
        add(f"В.{g}.2027.rmc.{cat}.pct", "В", f"бюджетный аналог RMC в процентах RMC «Приложения»: {CATN[cat]}", VID[g],
            "регулярные", "2027", "запрос", pc, "%", t_pct(pc), f"В.{g}.2027.rmc.{cat}.на1 / В.{g}.2027.rmc.{cat}.App × 100",
            f"строки В.{g}.2027.rmc.{cat}.на1, .App", gaccts(g))

# ============================================================================= Г. Коэффициенты модели
KV = {}
for g in G_REG:
    for y in YEARS:
        V = VAL[(y, g)]
        for cat in ("оф", "рс", "всего"):
            N = NBAR[(y, g, cat)]
            basic = Fraction(V[("basic", cat)])
            b = basic / N
            KV[(y, g, "b", cat)] = b
            add(f"Г.{g}.{y}.b.{cat}", "Г", f"средний базовый оклад b: {CATN[cat]}", VID[g], "регулярные", y, PPSTAT[y], b,
                "тыс. долл. на 1 чел.", t_pp(dec(b)), f"А.{g}.{y}.basic.{cat} / Б.{g}.N.{y}.{cat}",
                f"строки А.{g}.{y}.basic.{cat}, Б.{g}.N.{y}.{cat}", gaccts(g))
            ksum = Fraction(0)
            for kc, kname, parts in KN:
                num = sum(Fraction(V[(p, cat)]) for p in parts if (p, cat) in V)
                k = num / basic
                KV[(y, g, kc, cat)] = k
                ksum += k
                add(f"Г.{g}.{y}.{kc}.{cat}", "Г", f"{kname}: {CATN[cat]}", VID[g], "регулярные", y, YSTAT[y], k,
                    "коэффициент (доля оклада)", t_k(dec(k)),
                    f"({' + '.join(f'А.{g}.{y}.{p}.{cat}' for p in parts if (p, cat) in V)}) / А.{g}.{y}.basic.{cat}",
                    f"строки А.{g}.{y}.<…>.{cat}", gaccts(g))
            KV[(y, g, "Σk", cat)] = ksum
            add(f"Г.{g}.{y}.Σk.{cat}", "Г", f"Σk — сумма коэффициентов: {CATN[cat]}", VID[g], "регулярные", y, YSTAT[y],
                ksum, "коэффициент (доля оклада)", t_k(dec(ksum)), "k_жил + k_пит + k_сп + k_проч + k_отч",
                f"строки Г.{g}.{y}.k_*.{cat}", gaccts(g))
            d = b * (1 + ksum)
            KV[(y, g, "d", cat)] = d
            add(f"Г.{g}.{y}.d.{cat}", "Г", f"d = b(1 + Σk) — ДД с начислениями без R на 1 чел.: {CATN[cat]}", VID[g],
                "регулярные", y, PPSTAT[y], d, "тыс. долл. на 1 чел.", t_pp(dec(d)), "b × (1 + Σk)",
                f"строки Г.{g}.{y}.b.{cat}, Г.{g}.{y}.Σk.{cat}", gaccts(g))
            diff = N * b * (1 + ksum) - Fraction(V[("noR", cat)])
            check(f"К.модель.{g}.{y}.{cat}", f"N̄·b(1 + Σk) = подстатьи 1, 2, 4 + TRICARE: {VID[g]}, {CATN[cat]}, {y}",
                  diff == 0, dec(diff), "тыс. долл.", "Б.N × Г.b × (1 + Г.Σk) − А.noR (дроби, точно)",
                  f"строки Г.{g}.{y}.*.{cat}", god=y, vid=VID[g], komp="регулярные")
        R = Fraction(V[("R", "всего")])
        N = NBAR[(y, g, "всего")]
        KV[(y, g, "R", "всего")] = R
        add(f"Г.{g}.{y}.R", "Г", "R — расходы, не зависящие напрямую от численности (курсанты, переезды, прочие, "
            "возмещаемые, корректировки)", VID[g], "регулярные", y, YSTAT[y], R, "тыс. долл.", t_mln(dec(R)),
            f"А.{g}.{y}.R.всего", f"строка А.{g}.{y}.R.всего", gaccts(g))
        dfull = KV[(y, g, "d", "всего")] + R / N
        KV[(y, g, "dfull", "всего")] = dfull
        add(f"Г.{g}.{y}.dfull", "Г", "ДД с начислениями на 1 чел. = b(1 + Σk) + R / N̄", VID[g], "регулярные", y,
            PPSTAT[y], dfull, "тыс. долл. на 1 чел.", t_pp(dec(dfull)), "Г.d.всего + Г.R / Б.N.всего",
            f"строки Г.{g}.{y}.d.всего, Г.{g}.{y}.R, Б.{g}.N.{y}.всего", gaccts(g))
        diff = N * KV[(y, g, "b", "всего")] * (1 + KV[(y, g, "Σk", "всего")]) + R - Fraction(V[("total", "всего")])
        check(f"К.модель.{g}.{y}.полн", f"N̄·b(1 + Σk) + R = ДД с начислениями (итог раздела I + TRICARE): {VID[g]}, {y}",
              diff == 0, dec(diff), "тыс. долл.", "Б.N × Г.b × (1 + Г.Σk) + Г.R − А.total (дроби, точно)",
              f"строки Г.{g}.{y}.*, А.{g}.{y}.total.всего", god=y, vid=VID[g], komp="регулярные")
        # --- модель ред. 1.1: d = b(1 + Σk_м11) + τ; ДД = N̄·d + R_м11 + K
        for cat in ("оф", "рс", "всего"):
            N = NBAR[(y, g, cat)]
            basic = Fraction(V[("basic", cat)])
            b = KV[(y, g, "b", cat)]
            for kc, kname, parts in KN11[4:]:
                k = Fraction(V[(parts[0], cat)]) / basic
                KV[(y, g, kc, cat)] = k
                add(f"Г.{g}.{y}.{kc}.{cat}", "Г", f"{kname}: {CATN[cat]} (ред. 1.1)", VID[g], "регулярные", y, YSTAT[y], k,
                    "коэффициент (доля оклада)", t_k(dec(k)), f"А.{g}.{y}.{parts[0]}.{cat} / А.{g}.{y}.basic.{cat}",
                    f"строки А.{g}.{y}.{parts[0]}.{cat}, А.{g}.{y}.basic.{cat}", gaccts(g))
            ko = sum(KV[(y, g, kc, cat)] for kc in KNORM)
            KV[(y, g, "k_отч_м11", cat)] = ko
            add(f"Г.{g}.{y}.k_отч_м11.{cat}", "Г", f"k_отч без TRICARE = k_пф + k_tsp + k_сс: {CATN[cat]} (ред. 1.1)", VID[g],
                "регулярные", y, YSTAT[y], ko, "коэффициент (доля оклада)", t_k(dec(ko)),
                f"Г.{g}.{y}.k_пф.{cat} + k_tsp.{cat} + k_сс.{cat} = (rpa + tsp + sst) / basic",
                f"строки Г.{g}.{y}.k_пф/k_tsp/k_сс.{cat}", gaccts(g),
                "отчисления государства-работодателя, пропорциональные окладу (нормативы — доли оклада)")
            ks = sum(KV[(y, g, kc, cat)] for kc in KSTRUCT) + ko
            KV[(y, g, "Σk_м11", cat)] = ks
            add(f"Г.{g}.{y}.Σk_м11.{cat}", "Г", f"Σk без TRICARE: {CATN[cat]} (ред. 1.1)", VID[g], "регулярные", y,
                YSTAT[y], ks, "коэффициент (доля оклада)", t_k(dec(ks)), "k_жил + k_пит + k_сп + k_проч + k_отч_м11",
                f"строки Г.{g}.{y}.k_*.{cat}", gaccts(g))
            tau = Fraction(V[("tricare", cat)]) / N
            KV[(y, g, "τ", cat)] = tau
            add(f"Г.{g}.{y}.τ.{cat}", "Г", f"τ — начисления TRICARE на 1 чел. (норматив на 1 чел., 10 U.S.C. § 1115(b)): "
                f"{CATN[cat]} (ред. 1.1)", VID[g], "регулярные", y, PPSTAT[y], tau, "тыс. долл. на 1 чел.", t_pp(dec(tau)),
                f"А.{g}.{y}.tricare.{cat} / Б.{g}.N.{y}.{cat}", f"строки А.{g}.{y}.tricare.{cat}, Б.{g}.N.{y}.{cat}", gaccts(g),
                "то же значение, что В.*.tricare.*.на1; в модели ред. 1.1 — отдельное слагаемое d, не доля оклада")
            d11 = b * (1 + ks) + tau
            check(f"К.модель11.{g}.{y}.{cat}", f"ред. 1.1: b(1 + Σk_м11) + τ = d и N̄·d = подстатьи 1, 2, 4 + TRICARE: "
                  f"{VID[g]}, {CATN[cat]}, {y}", d11 == KV[(y, g, "d", cat)] and N * d11 == Fraction(V[("noR", cat)]),
                  dec(N * d11 - Fraction(V[("noR", cat)])), "тыс. долл.",
                  "Б.N × (Г.b × (1 + Г.Σk_м11) + Г.τ) − А.noR (дроби, точно); то же d, что в ред. 1",
                  f"строки Г.{g}.{y}.*.{cat}", god=y, vid=VID[g], komp="регулярные")
        Kc = Fraction(V[("undist", "всего")])
        R11 = Fraction(V[("R", "всего")]) - Kc
        KV[(y, g, "R_м11", "всего")], KV[(y, g, "K", "всего")] = R11, Kc
        add(f"Г.{g}.{y}.R_м11", "Г", "R без корректировок Конгресса: курсанты, переезды, прочие, возмещаемые (ред. 1.1)",
            VID[g], "регулярные", y, YSTAT[y], R11, "тыс. долл.", t_mln(dec(R11)),
            f"А.{g}.{y}.cadets + pcs + other + reimb (= Г.{g}.{y}.R − Г.{g}.{y}.K)", f"строки А.{g}.{y}.<cadets…reimb>.всего",
            gaccts(g))
        add(f"Г.{g}.{y}.K", "Г", "K — нераспределённые корректировки Конгресса (Undistributed Adjustment), отдельное "
            "слагаемое (ред. 1.1)", VID[g], "регулярные", y, YSTAT[y], Kc, "тыс. долл.", t_mln(dec(Kc)) if Kc else "—",
            f"А.{g}.{y}.undist.всего", f"строка А.{g}.{y}.undist.всего", gaccts(g),
            "сокращение (увеличение) Конгресса без распределения по строкам M-1; в запросе (2027) — нет" if y == "2027"
            else "сокращение (увеличение) Конгресса без распределения по строкам M-1")
        N = NBAR[(y, g, "всего")]
        diff = N * KV[(y, g, "d", "всего")] + R11 + Kc - Fraction(V[("total", "всего")])
        check(f"К.модель11.{g}.{y}.полн", f"ред. 1.1: N̄·d + R_м11 + K = ДД с начислениями: {VID[g]}, {y}", diff == 0,
              dec(diff), "тыс. долл.", "Б.N × Г.d + Г.R_м11 + Г.K − А.total (дроби, точно)",
              f"строки Г.{g}.{y}.*, А.{g}.{y}.total.всего", god=y, vid=VID[g], komp="регулярные")
    for kc in ("k_пф", "k_tsp", "k_сс", "k_отч_м11", "Σk_м11"):
        for cat in ("оф", "рс", "всего"):
            dk = dec(KV[("2027", g, kc, cat)] - KV[("2026", g, kc, cat)])
            add(f"Г.{g}.изм.{kc}.{cat}", "Г", f"{kc}: {CATN[cat]}, изменение 2027 к 2026 (в долях оклада; ред. 1.1)",
                VID[g], "регулярные", "2026–2027", CHSTAT, dk, "коэффициент (доля оклада)", ("+" if dk > 0 else "") + t_k(dk),
                f"Г.{g}.2027.{kc}.{cat} − Г.{g}.2026.{kc}.{cat}", f"строки Г.{g}.2027/2026.{kc}.{cat}", gaccts(g))
    for cat in ("оф", "рс", "всего"):
        t0, t1_ = KV[("2026", g, "τ", cat)], KV[("2027", g, "τ", cat)]
        pc = (dec(t1_) / dec(t0) - 1) * 100
        add(f"Г.{g}.изм.τ.{cat}", "Г", f"τ: {CATN[cat]}, изменение 2027 к 2026 (ред. 1.1)", VID[g], "регулярные",
            "2026–2027", CHSTAT, pc, "%", t_pct(pc, True), f"(Г.{g}.2027.τ.{cat} / Г.{g}.2026.τ.{cat} − 1) × 100",
            f"строки Г.{g}.2027/2026.τ.{cat}", gaccts(g))
    for kc in ("b", "k_жил", "k_пит", "k_сп", "k_проч", "k_отч", "Σk", "d"):
        for cat in ("оф", "рс", "всего"):
            v0, v1 = KV[("2026", g, kc, cat)], KV[("2027", g, kc, cat)]
            if kc in ("b", "d"):
                pc = (dec(v1) / dec(v0) - 1) * 100
                add(f"Г.{g}.изм.{kc}.{cat}", "Г", f"{kc}: {CATN[cat]}, изменение 2027 к 2026", VID[g], "регулярные",
                    "2026–2027", CHSTAT, pc, "%", t_pct(pc, True), f"(Г.{g}.2027.{kc}.{cat} / Г.{g}.2026.{kc}.{cat} − 1) × 100",
                    f"строки Г.{g}.2027/2026.{kc}.{cat}", gaccts(g))
            else:
                dk = dec(v1 - v0)
                add(f"Г.{g}.изм.{kc}.{cat}", "Г", f"{kc}: {CATN[cat]}, изменение 2027 к 2026 (в долях оклада)", VID[g],
                    "регулярные", "2026–2027", CHSTAT, dk, "коэффициент (доля оклада)", ("+" if dk > 0 else "") + t_k(dk),
                    f"Г.{g}.2027.{kc}.{cat} − Г.{g}.2026.{kc}.{cat}", f"строки Г.{g}.2027/2026.{kc}.{cat}", gaccts(g))

# ============================================================================= Д. Факторный анализ
QT = read(F_QT)
# повышение оклада — набор povyshenie_oklada_fy2026_2027.csv (tools/dd_nabory_v11.py); PDF не нужен
RAISE = {x["id"]: x for x in read(F_RAISE)}


def raise_src(x):
    return (f"{F_RAISE} (id {x['id']}): {x['документ']}, {x['файл']}, с. {x['стр_файла']} файла "
            f"({x['стр_печатная']} печ.): «{x['цитата'][:160]}{'…' if len(x['цитата']) > 160 else ''}»")


raise26 = (D(RAISE["повыш.2026.все"]["значение_pct"]), raise_src(RAISE["повыш.2026.все"]))
raise27 = {"pay_raise_" + k: (D(RAISE["повыш.2027." + k]["значение_pct"]), raise_src(RAISE["повыш.2027." + k]))
           for k in ("E5_below", "E6_O3", "O4_above")}
avg27 = D(RAISE["повыш.2027.средн"]["значение_pct"])
crs_src = raise_src(RAISE["повыш.2027.средн"])
crs_note = f"извлечено из текстового слоя PDF ({RAISE['повыш.2027.средн']['как_извлечено']}); {RAISE['повыш.2027.средн']['примечание']}"

g_exp = D(str(civcalc.fiscal_year_raise(float(avg27), float(raise26[0]))))
add("Д.повыш.2026", "Д", "повышение базового оклада с 1 января 2026 г. (все военнослужащие)", "все виды ВС", "регулярные",
    "2026", "закон", raise26[0], "%", t_pct(raise26[0]), "значение текста", raise26[1])
for key, nm in (("pay_raise_E5_below", "E-5 и ниже"), ("pay_raise_E6_O3", "E-6 — O-3"), ("pay_raise_O4_above", "O-4 и выше")):
    add(f"Д.повыш.2027.{key[9:]}", "Д", f"повышение базового оклада с 1 января 2027 г. (запрос): {nm}", "все виды ВС",
        "регулярные", "2027", "запрос", raise27[key][0], "%", t_pct(raise27[key][0]), "значение текста", raise27[key][1])
add("Д.повыш.2027.средн", "Д", "повышение базового оклада с 1 января 2027 г. (запрос), в среднем по МО", "все виды ВС",
    "регулярные", "2027", "запрос", avg27, "%", t_pct(avg27), "значение текста", crs_src, "", crs_note)
add("Д.ожид.2027", "Д", "ожидаемый рост ставок оклада в 2027 фин. г. (1/4 повышения 2026 г. + 3/4 повышения 2027 г.)",
    "все виды ВС", "регулярные", "2027", "запрос", g_exp, "%", t_pct(g_exp),
    "civcalc.fiscal_year_raise(Д.повыш.2027.средн, Д.повыш.2026) = 0,25 · 3,8 + 0,75 · 6,2",
    "строки Д.повыш.2026, Д.повыш.2027.средн", "",
    "фин. г. 2027 = октябрь–декабрь 2026 г. (ставки 2026 г.) + январь–сентябрь 2027 г. (ставки 2027 г.)")
BOUNDS = {"оф": (D(str(civcalc.fiscal_year_raise(5.0, float(raise26[0])))), D(str(civcalc.fiscal_year_raise(6.0, float(raise26[0]))))),
          "рс": (D(str(civcalc.fiscal_year_raise(6.0, float(raise26[0])))), D(str(civcalc.fiscal_year_raise(7.0, float(raise26[0])))))}
for cat, (lo, hi) in BOUNDS.items():
    add(f"Д.ожид.2027.{cat}.мин", "Д", f"ожидаемый рост ставок оклада в 2027 фин. г.: {CATN[cat]}, нижняя граница",
        "все виды ВС", "регулярные", "2027", "запрос", lo, "%", t_pct(lo),
        "0,25 · 3,8 + 0,75 · " + ("5 (O-4 и выше)" if cat == "оф" else "6 (E-6 и выше)"), "строки Д.повыш.*")
    add(f"Д.ожид.2027.{cat}.макс", "Д", f"ожидаемый рост ставок оклада в 2027 фин. г.: {CATN[cat]}, верхняя граница",
        "все виды ВС", "регулярные", "2027", "запрос", hi, "%", t_pct(hi),
        "0,25 · 3,8 + 0,75 · " + ("6 (O-1 — O-3)" if cat == "оф" else "7 (E-5 и ниже)"), "строки Д.повыш.*",
        "", "уоррент-офицеры (W-1 — W-5) учтены в строках офицеров; их повышение по запросу — 6 % или 5 % по разряду не "
        "указано, граница — по O-разрядам" if cat == "оф" else "")

for g in G_REG:
    V0, V1 = VAL[("2026", g)], VAL[("2027", g)]
    N0, N1 = NBAR[("2026", g, "всего")], NBAR[("2027", g, "всего")]
    # основной вариант — без R
    A0, A1 = Fraction(V0[("noR", "всего")]), Fraction(V1[("noR", "всего")])
    d0, d1 = A0 / N0, A1 / N1
    dA_N, dA_c = (N1 - N0) * d0, N1 * (d1 - d0)
    dR = Fraction(V1[("R", "всего")] - V0[("R", "всего")])
    dT = Fraction(V1[("total", "всего")] - V0[("total", "всего")])
    acc = gaccts(g)
    items = [("dДД", "прирост ДД с начислениями (итог раздела I + TRICARE)", dT, "А.2027.total − А.2026.total"),
             ("dA", "прирост ДД с начислениями без R", A1 - A0, "А.2027.noR − А.2026.noR"),
             ("dA_N", "в т. ч. за счёт средней численности: (N̄1 − N̄0)·d0", dA_N, "(Б.N.2027 − Б.N.2026) × Г.2026.d.всего"),
             ("dA_c", "в т. ч. за счёт ДД на 1 чел.: N̄1·(d1 − d0)", dA_c, "Б.N.2027 × (Г.2027.d.всего − Г.2026.d.всего)"),
             ("dR", "изменение R (курсанты, переезды, прочие, возмещаемые, корректировки)", dR, "А.2027.R − А.2026.R")]
    for code, nm, v, form in items:
        add(f"Д.{g}.безR.{code}", "Д", f"факторный анализ (вариант без R): {nm}", VID[g], "регулярные", "2026–2027", CHSTAT,
            v, "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(v)), form.replace("А.", f"А.{g}.").replace("Б.N", f"Б.{g}.N")
            .replace("Г.", f"Г.{g}."), f"строки А.{g}, Б.{g}.N, Г.{g}", acc,
            "основной вариант: R не зависит напрямую от численности (разд. 3.5 теоретического обоснования)"
            if code == "dA_N" else "")
        if code != "dДД":
            sh = dec(v) / dec(dT) * 100
            add(f"Д.{g}.безR.{code}.доля", "Д", f"{nm}: доля в приросте ДД с начислениями", VID[g], "регулярные",
                "2026–2027", CHSTAT, sh, "%", t_pct(sh), f"Д.{g}.безR.{code} / Д.{g}.безR.dДД × 100",
                f"строки Д.{g}.безR.{code}, Д.{g}.безR.dДД", acc)
    pc = dec(dT) / V0[("total", "всего")] * 100
    add(f"Д.{g}.безR.dДД.pct", "Д", "прирост ДД с начислениями, %", VID[g], "регулярные", "2026–2027", CHSTAT, pc, "%",
        t_pct(pc, True), f"Д.{g}.безR.dДД / А.{g}.2026.total.всего × 100", f"строки Д.{g}.безR.dДД, А.{g}.2026.total.всего", acc)
    check(f"К.фактор.{g}", f"ΔA_N + ΔA_c + ΔR = ΔДД с начислениями: {VID[g]}", dA_N + dA_c + dR == dT,
          dec(dA_N + dA_c + dR - dT), "тыс. долл.", "Д.безR.dA_N + dA_c + dR − dДД (дроби, точно)", f"строки Д.{g}.безR.*",
          god="2026–2027", vid=VID[g], komp="регулярные")
    # вариант с R
    B0, B1 = Fraction(V0[("total", "всего")]), Fraction(V1[("total", "всего")])
    e0, e1 = B0 / N0, B1 / N1
    for code, nm, v in (("dA_N", "за счёт средней численности: (N̄1 − N̄0)·d0, d — полный ДД с начислениями на 1 чел.",
                         (N1 - N0) * e0),
                        ("dA_c", "за счёт полного ДД с начислениями на 1 чел.: N̄1·(d1 − d0)", N1 * (e1 - e0))):
        add(f"Д.{g}.сR.{code}", "Д", f"факторный анализ (вариант с R, справочно): {nm}", VID[g], "регулярные",
            "2026–2027", CHSTAT, v, "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(v)),
            f"d = А.{g}.total / Б.{g}.N.всего", f"строки А.{g}.20xx.total.всего, Б.{g}.N.20xx.всего", acc,
            "R отнесено на численность — завышает вклад численности при росте переездов и т. п." if code == "dA_N" else "")
        sh = dec(v) / dec(dT) * 100
        add(f"Д.{g}.сR.{code}.доля", "Д", f"вариант с R: {nm.split(':')[0]} — доля в приросте", VID[g], "регулярные",
            "2026–2027", CHSTAT, sh, "%", t_pct(sh), f"Д.{g}.сR.{code} / Д.{g}.безR.dДД × 100", f"строки Д.{g}.сR.{code}", acc)
    check(f"К.фактор.{g}.сR", f"вариант с R: ΔA_N + ΔA_c = ΔДД с начислениями: {VID[g]}",
          (N1 - N0) * e0 + N1 * (e1 - e0) == dT, dec((N1 - N0) * e0 + N1 * (e1 - e0) - dT), "тыс. долл.",
          "Д.сR.dA_N + Д.сR.dA_c − Д.безR.dДД (точно)", f"строки Д.{g}.сR.*", god="2026–2027", vid=VID[g], komp="регулярные")
    # разложение Δd
    b0, b1 = KV[("2026", g, "b", "всего")], KV[("2027", g, "b", "всего")]
    K0 = KV[("2026", g, "Σk", "всего")]
    contrib = [("b", "рост среднего оклада: Δb·(1 + Σk0)", (b1 - b0) * (1 + K0))]
    for kc, kname, _ in KN:
        contrib.append((kc, f"изменение {kc}: b1·Δ{kc}", b1 * (KV[("2027", g, kc, "всего")] - KV[("2026", g, kc, "всего")])))
    tot_c = Fraction(0)
    for code, nm, v in contrib:
        tot_c += v
        add(f"Д.{g}.Δd.{code}", "Д", f"разложение Δd (на 1 чел.): {nm}", VID[g], "регулярные", "2026–2027", CHSTAT, v,
            "тыс. долл. на 1 чел.", ("+" if v > 0 else "") + t_pp(dec(v)),
            "(Г.2027.b − Г.2026.b) × (1 + Г.2026.Σk)" if code == "b" else f"Г.2027.b × (Г.2027.{code} − Г.2026.{code})",
            f"строки Г.{g}.2026/2027.*.всего", acc)
        add(f"Д.{g}.ΔA.{code}", "Д", f"вклад в прирост ДД (N̄1 × Δd_i): {nm}", VID[g], "регулярные", "2026–2027",
            CHSTAT, N1 * v, "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(N1 * v)), f"Б.{g}.N.2027.всего × Д.{g}.Δd.{code}",
            f"строки Д.{g}.Δd.{code}, Б.{g}.N.2027.всего", acc)
    check(f"К.Δd.{g}", f"Σ вкладов оклада и коэффициентов = d1 − d0: {VID[g]}", tot_c == d1 - d0, dec(tot_c - (d1 - d0)),
          "тыс. долл. на 1 чел. (разность)", "Σ Д.Δd.* − (Г.2027.d − Г.2026.d) (точно)", f"строки Д.{g}.Δd.*",
          god="2026–2027", vid=VID[g], komp="регулярные")
    # --- модель ред. 1.1: четыре фактора ΔДД = ΔA_N + ΔA_c + ΔR_м11 + ΔK
    dR11 = KV[("2027", g, "R_м11", "всего")] - KV[("2026", g, "R_м11", "всего")]
    dK = KV[("2027", g, "K", "всего")] - KV[("2026", g, "K", "всего")]
    for code, nm, v, form in (
            ("dДД", "прирост ДД с начислениями (итог раздела I + TRICARE)", dT, f"А.{g}.2027.total − А.{g}.2026.total"),
            ("dA_N", "за счёт средней численности: (N̄1 − N̄0)·d0", dA_N, f"(Б.{g}.N.2027 − Б.{g}.N.2026) × Г.{g}.2026.d.всего"),
            ("dA_c", "за счёт ДД на 1 чел.: N̄1·(d1 − d0)", dA_c, f"Б.{g}.N.2027 × (Г.{g}.2027.d.всего − Г.{g}.2026.d.всего)"),
            ("dR", "за счёт R без корректировок Конгресса: ΔR_м11", dR11, f"Г.{g}.2027.R_м11 − Г.{g}.2026.R_м11"),
            ("dK", "за счёт нераспределённых корректировок Конгресса: ΔK", dK, f"Г.{g}.2027.K − Г.{g}.2026.K")):
        add(f"Д.{g}.м11.{code}", "Д", f"факторный анализ, формула (5) ред. 1.1 (четыре слагаемых): {nm}", VID[g],
            "регулярные", "2026–2027", CHSTAT, v, "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(v)), form,
            f"строки А.{g}, Б.{g}.N, Г.{g}", acc,
            "K 2026 — сокращение Конгресса, в запросе 2027 г. его нет: ΔK = −K 2026" if code == "dK" else "")
        if code != "dДД":
            sh = dec(v) / dec(dT) * 100
            add(f"Д.{g}.м11.{code}.доля", "Д", f"ред. 1.1: {nm.split(':')[0]} — доля в приросте ДД с начислениями", VID[g],
                "регулярные", "2026–2027", CHSTAT, sh, "%", t_pct(sh), f"Д.{g}.м11.{code} / Д.{g}.м11.dДД × 100",
                f"строки Д.{g}.м11.{code}, Д.{g}.м11.dДД", acc)
    check(f"К.фактор11.{g}", f"ред. 1.1: ΔA_N + ΔA_c + ΔR_м11 + ΔK = ΔДД с начислениями: {VID[g]}",
          dA_N + dA_c + dR11 + dK == dT, dec(dA_N + dA_c + dR11 + dK - dT), "тыс. долл.",
          "Д.м11.dA_N + dA_c + dR + dK − dДД (дроби, точно)", f"строки Д.{g}.м11.*", god="2026–2027", vid=VID[g],
          komp="регулярные")
    # --- формула (6) ред. 1.1: Δd = Δb(1 + Σk0_м11) + b1·Σ Δk_i + Δτ
    K011 = KV[("2026", g, "Σk_м11", "всего")]
    c11 = [("b", "рост среднего оклада: Δb·(1 + Σk0_м11)", (b1 - b0) * (1 + K011),
            "(Г.2027.b − Г.2026.b) × (1 + Г.2026.Σk_м11)")]
    for kc, kname, _ in KN11:
        c11.append((kc, f"изменение {kc}: b1·Δ{kc}", b1 * (KV[("2027", g, kc, "всего")] - KV[("2026", g, kc, "всего")]),
                    f"Г.2027.b × (Г.2027.{kc} − Г.2026.{kc})"))
    c11.append(("τ", "изменение начислений TRICARE на 1 чел.: Δτ", KV[("2027", g, "τ", "всего")] - KV[("2026", g, "τ", "всего")],
                "Г.2027.τ − Г.2026.τ"))
    cd = {code: v for code, _, v, _ in c11}
    c11 += [("норм", "нормативные отчисления (пенсионный фонд, TSP, соц. страхование): b1·Σ Δk_норм",
             sum(cd[k] for k in KNORM), "Σ Д.м11.Δd.k_пф, k_tsp, k_сс"),
            ("структ", "структурные выплаты (жильё, питание, специальные, прочие): b1·Σ Δk_структ",
             sum(cd[k] for k in KSTRUCT), "Σ Д.м11.Δd.k_жил, k_пит, k_сп, k_проч")]
    for code, nm, v, form in c11:
        sub = code in ("норм", "структ")
        add(f"Д.{g}.м11.Δd.{code}", "Д", f"разложение Δd, формула (6) ред. 1.1 (на 1 чел.): {nm}" + (" — подытог" if sub else ""),
            VID[g], "регулярные", "2026–2027", CHSTAT, v, "тыс. долл. на 1 чел.", ("+" if v > 0 else "") + t_pp(dec(v)),
            form.replace("Г.", f"Г.{g}.").replace("Д.м11", f"Д.{g}.м11"), f"строки Г.{g}.2026/2027.*.всего", acc,
            "подытог: не суммировать с составляющими" if sub else "")
        add(f"Д.{g}.м11.ΔA.{code}", "Д", f"вклад в прирост ДД (N̄1 × Δd_i), ред. 1.1: {nm}" + (" — подытог" if sub else ""),
            VID[g], "регулярные", "2026–2027", CHSTAT, N1 * v, "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(N1 * v)),
            f"Б.{g}.N.2027.всего × Д.{g}.м11.Δd.{code}", f"строки Д.{g}.м11.Δd.{code}, Б.{g}.N.2027.всего", acc,
            "подытог: не суммировать с составляющими" if sub else "")
    tot11 = sum(v for code, _, v, _ in c11 if code not in ("норм", "структ"))
    check(f"К.Δd11.{g}", f"ред. 1.1: вклад оклада + Σ b1·Δk_i (7 коэффициентов) + Δτ = d1 − d0: {VID[g]}",
          tot11 == d1 - d0, dec(tot11 - (d1 - d0)), "тыс. долл. на 1 чел. (разность)",
          "Σ Д.м11.Δd.* (без подытогов) − (Г.2027.d − Г.2026.d) (точно)", f"строки Д.{g}.м11.Δd.*", god="2026–2027",
          vid=VID[g], komp="регулярные")
    # --- формула (8): N̄1(1 + Σk0)(b1 − b0) = N̄1(1 + Σk0)·b0·g_ож (ставки) + остаток (состав и погрешность)
    vb = N1 * cd["b"]
    vst = N1 * (1 + K011) * b0 * Fraction(g_exp) / 100
    for code, nm, v, form, note in (
            ("ставки", "вклад повышения ставок оклада: N̄1(1 + Σk0)·b0·g_ож", vst,
             f"Б.{g}.N.2027 × (1 + Г.{g}.2026.Σk_м11.всего) × Г.{g}.2026.b.всего × Д.ожид.2027 / 100",
             "g_ож = 0,25 · 3,8 + 0,75 · 6,2 = 5,6 % (формула (7))"),
            ("состав", "остаток: изменение состава по званиям и выслуге, погрешность оценки численности", vb - vst,
             f"Д.{g}.м11.ΔA.b − Д.{g}.м11.ΔA.b.ставки",
             "включает долю младших разрядов (повышение 7 %), продвижение по службе и выслугу, различие численности "
             "закона 2026 г. и оценки «Приложения»")):
        add(f"Д.{g}.м11.ΔA.b.{code}", "Д", f"формула (8): {nm}", VID[g], "регулярные", "2026–2027", CHSTAT, v,
            "тыс. долл.", ("+" if v > 0 else "") + t_auto(dec(v)), form, f"строки Д.{g}.м11.ΔA.b, Б.{g}.N, Г.{g}, Д.ожид.2027",
            acc, note)
        sh = dec(v) / dec(vb) * 100
        add(f"Д.{g}.м11.ΔA.b.{code}.доля", "Д", f"формула (8): {nm.split(':')[0]} — доля во вкладе оклада", VID[g],
            "регулярные", "2026–2027", CHSTAT, sh, "%", t_pct(sh), f"Д.{g}.м11.ΔA.b.{code} / Д.{g}.м11.ΔA.b × 100",
            f"строки Д.{g}.м11.ΔA.b.*", acc)
    # рост среднего оклада против повышения
    for cat in ("оф", "рс", "всего"):
        bb0, bb1 = KV[("2026", g, "b", cat)], KV[("2027", g, "b", cat)]
        pc = (dec(bb1) / dec(bb0) - 1) * 100
        add(f"Д.{g}.b_рост.{cat}", "Д", f"рост среднего оклада b: {CATN[cat]}", VID[g], "регулярные", "2026–2027", CHSTAT,
            pc, "%", t_pct(pc, True), f"Г.{g}.изм.b.{cat}", f"строка Г.{g}.изм.b.{cat}", acc)
        ref = g_exp if cat == "всего" else None
        if ref is not None:
            dpp = pc - ref
            add(f"Д.{g}.b_рост.{cat}.откл", "Д", "рост среднего оклада минус ожидаемый рост ставок (5,6 %)", VID[g],
                "регулярные", "2026–2027", CHSTAT, dpp, "п. п.", ("+" if dpp > 0 else "") + r(dpp, 1) + " п. п.",
                f"Д.{g}.b_рост.всего − Д.ожид.2027", f"строки Д.{g}.b_рост.всего, Д.ожид.2027", acc,
                "отклонение включает изменение состава по званиям и выслуге, долю младших разрядов (повышение 7 %), "
                "погрешность оценки средней численности и различие численности, заложенной в закон 2026 г. и в оценку "
                "«Приложения» (см. Б.*.ESразн.2026)")
        else:
            lo, hi = BOUNDS[cat]
            within = lo <= pc <= hi
            add(f"Д.{g}.b_рост.{cat}.в_границах", "Д", f"рост среднего оклада {CATN[cat]} в границах ожидаемого "
                f"({r(lo, 2)}–{r(hi, 2)} %)", VID[g], "регулярные", "2026–2027", CHSTAT, 1 if within else 0, "признак",
                "да" if within else "нет", f"Д.ожид.2027.{cat}.мин ≤ Д.{g}.b_рост.{cat} ≤ Д.ожид.2027.{cat}.макс",
                f"строки Д.{g}.b_рост.{cat}, Д.ожид.2027.{cat}.*", acc)
        pc = pct_ch(V1[("basic", cat)], V0[("basic", cat)])
        add(f"Д.{g}.фонд_оклада.{cat}", "Д", f"рост фонда базового оклада: {CATN[cat]}", VID[g], "регулярные", "2026–2027",
            CHSTAT, pc, "%", t_pct(pc, True), f"А.{g}.изм.basic.{cat}", f"строка А.{g}.изм.basic.{cat}", acc)
    # отчисления в пенсионный фонд
    for y in YEARS:
        V = VAL[(y, g)]
        for cat in ("оф", "рс", "всего"):
            v = dec(V[("rpa", cat)]) / V[("basic", cat)] * 100
            add(f"Д.{g}.rpa_pct.{y}.{cat}", "Д", f"отчисления в пенсионный фонд в процентах оклада: {CATN[cat]}", VID[g],
                "регулярные", y, YSTAT[y], v, "%", t_pct(v), f"А.{g}.{y}.rpa.{cat} / А.{g}.{y}.basic.{cat} × 100",
                f"строки А.{g}.{y}.rpa.{cat}, А.{g}.{y}.basic.{cat}", acc)
    for cat in ("оф", "рс", "всего"):
        dpp = dec(VAL[("2027", g)][("rpa", cat)]) / VAL[("2027", g)][("basic", cat)] * 100 - \
            dec(VAL[("2026", g)][("rpa", cat)]) / VAL[("2026", g)][("basic", cat)] * 100
        add(f"Д.{g}.rpa_pct.изм.{cat}", "Д", f"отчисления в пенсионный фонд в процентах оклада: {CATN[cat]}, изменение",
            VID[g], "регулярные", "2026–2027", CHSTAT, dpp, "п. п.", ("+" if dpp > 0 else "") + r(dpp, 1) + " п. п.",
            f"Д.{g}.rpa_pct.2027.{cat} − Д.{g}.rpa_pct.2026.{cat}", f"строки Д.{g}.rpa_pct.*.{cat}", acc)

# ============================================================================= Н. Нормативные проверки (ред. 1.1)
SVC5 = ["СВ", "ВМС", "МП", "ВВС", "КС"]
SST_NORM, SST_TOL, RPA_TOL, TSP_MAX, TAU_TOL = D("7.65"), D("0.1"), D("0.2"), D("5"), D("5")
for y in YEARS:
    # τ — единый норматив на 1 чел. (single level dollar amount, 10 U.S.C. § 1115(b)(1), (c)(1)); разброс по видам ВС
    for scope, svcs, nm in (("4", ["СВ", "ВМС", "МП", "ВВС"], "СВ, ВМС, МП, ВВС (без КС)"), ("КС", ["КС"], "КС"),
                            ("5", SVC5, "пять видов ВС")):
        vals = {(s, c): dec(KV[(y, s, "τ", c)]) for s in svcs for c in ("оф", "рс")}
        lo_k, hi_k = min(vals, key=vals.get), max(vals, key=vals.get)
        lo, hi = vals[lo_k], vals[hi_k]
        for code, v, unit, txt, form in (
                ("мин", lo, "тыс. долл. на 1 чел.", t_pp(lo), f"min Г.<вид ВС>.{y}.τ.<оф, рс> = Г.{lo_k[0]}.{y}.τ.{lo_k[1]}"),
                ("макс", hi, "тыс. долл. на 1 чел.", t_pp(hi), f"max Г.<вид ВС>.{y}.τ.<оф, рс> = Г.{hi_k[0]}.{y}.τ.{hi_k[1]}"),
                ("разброс_pct", (hi / lo - 1) * 100, "%", t_pct((hi / lo - 1) * 100), f"(Н.τ.{scope}.{y}.макс / Н.τ.{scope}.{y}.мин − 1) × 100")):
            add(f"Н.τ.{scope}.{y}.{code}", "Н", f"τ (начисления TRICARE на 1 чел.), {nm}, офицеры и рядовой состав: "
                f"{ {'мин': 'минимум', 'макс': 'максимум', 'разброс_pct': 'разброс (макс / мин − 1)'}[code] }", "все виды ВС",
                "регулярные", y, PPSTAT[y], v, unit, txt, form, f"строки Г.<вид ВС>.{y}.τ.оф/рс", "",
                "τ — единый норматив на 1 чел. (single level dollar amount; 10 U.S.C. § 1115(b)(1), (c)(1); отдельный "
                "норматив для вида ВС допускается); разброс — погрешность оценки средней численности по формуле (1) и "
                "различие численности, заложенной в суммы, и численности «Приложения»" if code == "разброс_pct" else "")
        if scope == "5":
            spread = (hi / lo - 1) * 100
            check(f"К.Н.τ.{y}", f"τ одинаково по видам ВС и категориям (разброс ≤ {r(TAU_TOL, 0)} %), {y}", spread <= TAU_TOL,
                  spread, "%", f"Н.τ.5.{y}.разброс_pct ≤ {r(TAU_TOL, 0)}", f"строки Н.τ.5.{y}.*", god=y, vid="все виды ВС",
                  komp="регулярные", note="допуск 5 % — допущение (погрешность средней численности по формуле (1))")
    # отчисления в пенсионный фонд: одинаковый процент оклада (норматив Правления актуариев) по видам ВС и категориям
    vals = {(s, c): dec(VAL[(y, s)][("rpa", c)]) / VAL[(y, s)][("basic", c)] * 100 for s in SVC5 for c in ("оф", "рс")}
    lo_k, hi_k = min(vals, key=vals.get), max(vals, key=vals.get)
    for code, v, form in (("мин", vals[lo_k], f"min Д.<вид ВС>.rpa_pct.{y}.<оф, рс> = Д.{lo_k[0]}.rpa_pct.{y}.{lo_k[1]}"),
                          ("макс", vals[hi_k], f"max Д.<вид ВС>.rpa_pct.{y}.<оф, рс> = Д.{hi_k[0]}.rpa_pct.{y}.{hi_k[1]}")):
        add(f"Н.пф.{y}.{code}", "Н", f"отчисления в пенсионный фонд, % оклада, пять видов ВС, офицеры и рядовой состав: "
            f"{'минимум' if code == 'мин' else 'максимум'}", "все виды ВС", "регулярные", y, YSTAT[y], v, "%", t_pct(v), form,
            f"строки Д.<вид ВС>.rpa_pct.{y}.*", "")
    spr = vals[hi_k] - vals[lo_k]
    vx = [v for k, v in vals.items() if k != ("ВМС", "рс")]
    spr_x = max(vx) - min(vx)
    add(f"Н.пф.{y}.разброс_без_ВМС_рс", "Н", "отчисления в пенсионный фонд, % оклада: разброс без рядового состава ВМС",
        "все виды ВС", "регулярные", y, YSTAT[y], spr_x, "п. п.", r(spr_x, 2) + " п. п.",
        "max − min по видам ВС и категориям, кроме Д.ВМС.rpa_pct.*.рс", f"строки Д.<вид ВС>.rpa_pct.{y}.*", "",
        "у рядового состава ВМС в 2027 г. отношения пенсионного фонда и соц. страхования к окладу ниже нормативов на одну и "
        "ту же величину (около 1,2 %), см. АН.11")
    add(f"Н.пф.{y}.разброс", "Н", "отчисления в пенсионный фонд, % оклада: разброс (макс − мин)", "все виды ВС", "регулярные",
        y, YSTAT[y], spr, "п. п.", r(spr, 2) + " п. п.", f"Н.пф.{y}.макс − Н.пф.{y}.мин", f"строки Н.пф.{y}.*", "",
        "норматив — единый процент базового оклада (single level percentage of basic pay) для регулярных сил "
        "(10 U.S.C. § 1465(b)(1)(A), (c)(1)(A))")
    check(f"К.Н.пф.{y}", f"отчисления в пенсионный фонд/оклад одинаковы по видам ВС и категориям (±{r(RPA_TOL, 1)} п. п.), {y}",
          spr <= RPA_TOL, spr, "п. п.", f"Н.пф.{y}.разброс ≤ {r(RPA_TOL, 1)}", f"строки Н.пф.{y}.*", god=y, vid="все виды ВС",
          komp="регулярные", known="АН.11" if spr > RPA_TOL and spr_x <= RPA_TOL else "",
          note=f"без рядового состава ВМС — {r(spr_x, 2)} п. п." if spr > RPA_TOL else "")
    for g in SVC5 + ["РЕГ"]:
        V = VAL[(y, g)]
        dev_max = D(0)
        for cat in ("оф", "рс", "всего"):
            v = dec(V[("sst", cat)]) / V[("basic", cat)] * 100
            dev_max = max(dev_max, abs(v - SST_NORM))
            add(f"Н.{g}.{y}.сс_pct.{cat}", "Н", f"взносы на социальное страхование, % оклада: {CATN[cat]}", VID[g], "регулярные",
                y, YSTAT[y], v, "%", r(v, 2) + " %", f"А.{g}.{y}.sst.{cat} / А.{g}.{y}.basic.{cat} × 100",
                f"строки А.{g}.{y}.sst.{cat}, А.{g}.{y}.basic.{cat}", gaccts(g),
                "норматив — 7,65 % (6,2 % OASDI до предельной базы + 1,45 % Medicare; 26 U.S.C. § 3111(a), (b)); база — базовый "
                "оклад (26 U.S.C. § 3121(i)(2))"
                if cat == "всего" else "")
            v = dec(V[("tsp", cat)]) / V[("basic", cat)] * 100
            add(f"Н.{g}.{y}.tsp_pct.{cat}", "Н", f"встречные взносы в TSP, % оклада: {CATN[cat]}", VID[g], "регулярные", y,
                YSTAT[y], v, "%", r(v, 2) + " %", f"А.{g}.{y}.tsp.{cat} / А.{g}.{y}.basic.{cat} × 100",
                f"строки А.{g}.{y}.tsp.{cat}, А.{g}.{y}.basic.{cat}", gaccts(g),
                "максимум — 5 % оклада (5 U.S.C. § 8440e(e)(2): автоматические 1 % и встречные взносы по § 8432(c))"
                if cat == "всего" else "")
        check(f"К.Н.сс.{g}.{y}", f"взносы на социальное страхование/оклад = 7,65 % ±{r(SST_TOL, 1)} п. п. (оф, рс, всего): {VID[g]}, {y}",
              dev_max <= SST_TOL, dev_max, "п. п.", "max |Н.сс_pct − 7,65|", f"строки Н.{g}.{y}.сс_pct.*", god=y, vid=VID[g],
              komp="регулярные")
        tmax = max(dec(V[("tsp", c)]) / V[("basic", c)] * 100 for c in ("оф", "рс", "всего"))
        check(f"К.Н.tsp.{g}.{y}", f"встречные взносы в TSP/оклад ≤ 5 % (оф, рс, всего): {VID[g]}, {y}", tmax <= TSP_MAX,
              tmax, "%", "max Н.tsp_pct", f"строки Н.{g}.{y}.tsp_pct.*", god=y, vid=VID[g], komp="регулярные")
        # BAS офицеров в месяц (только значение)
        v = dec(V[("bas", "оф")]) * 1000 / (dec(NBAR[(y, g, "оф")]) * 12)
        add(f"Н.{g}.{y}.bas_оф_мес", "Н", "пособие на питание (BAS) офицеров в месяц, подразумеваемое: стр. 30 / (N̄ офицеров × 12)",
            VID[g], "регулярные", y, PPSTAT[y], v, "долл. в месяц", r(v, 2) + " долл.",
            f"А.{g}.{y}.bas.оф × 1000 / (Б.{g}.N.{y}.оф × 12)", f"строки А.{g}.{y}.bas.оф, Б.{g}.N.{y}.оф", gaccts(g),
            "справочно: ставка BAS офицеров едина (37 U.S.C. § 402); отличие подразумеваемой величины — погрешность "
            "средней численности и офицеры, не получающие BAS")

# АН.11: рядовой состав ВМС, 2027 — оклад больше базы отчислений
_V = VAL[("2027", "ВМС")]
_oth = [dec(VAL[("2027", s_)][("rpa", c_)]) / VAL[("2027", s_)][("basic", c_)] * 100 for s_ in SVC5 for c_ in ("оф", "рс")
        if (s_, c_) != ("ВМС", "рс")]
AN11 = {"rpa": dec(_V[("rpa", "рс")]) / _V[("basic", "рс")] * 100, "sst": dec(_V[("sst", "рс")]) / _V[("basic", "рс")] * 100,
        "rpa_lo": min(_oth), "rpa_hi": max(_oth)}
AN11["gap_rpa"] = (sum(_oth) / len(_oth) / AN11["rpa"] - 1) * 100
AN11["gap_sst"] = (SST_NORM / AN11["sst"] - 1) * 100
AN11["excess"] = dec(_V[("basic", "рс")]) - dec(_V[("sst", "рс")]) / SST_NORM * 100

# ============================================================================= Е. Факт 2025: «Приложение» и File B
FB = read(F_FB)
FBA = {}
for x in FB:
    if x["table"] == "A_account_total":
        FBA[(x["account_codes"], x["funding"], x["tas_status"])] = (D(x["obligations_mln"]), x)
FBPA, FBCL = {}, {}
for x in FB:
    if x["table"] == "C_service_pa" and x["tas_status"] == "current":
        FBPA[(x["account_codes"], x["dim_code"], x["funding"])] = D(x["obligations_mln"])
    if x["table"] == "B_service_class" and x["tas_status"] == "current":
        FBCL[(x["account_codes"], x["dim_code"], x["funding"])] = D(x["obligations_mln"])


def fbsrc(acct, what):
    return f"{F_FB}: {DOC_FB}, {what}, счёт {acct}, действующие TAS (current)"


ACC25 = [(s, REG_ACC[s], REG_MED[s], VID[s], "регулярные") for s, _, _ in REG] + \
        [(k, RES_ACC[k], RES_MED[k], *VID_RES[k]) for k, *_ in RES]
PA_CODES = ["0001", "0002", "0003", "0004", "0005", "0006"]
PA_NAME = {"0001": "оклады и надбавки офицеров", "0002": "оклады и надбавки рядового и сержантского состава",
           "0003": "курсанты", "0004": "питание рядового состава", "0005": "переезды", "0006": "прочие расходы"}
E = {}  # (key, item) -> Decimal (млн долл.)
for key, acct, med, vid, komp in ACC25:
    reg = komp == "регулярные"
    aa = f"{acct} / {med}"
    pf = {}
    for c in PA_CODES:
        v, src = app(acct, "Pr", c, "2025", "direct")
        if v is None:
            continue
        pf[c] = v
        nm = PA_NAME[c] if reg else "подготовка и обеспечение резервных компонентов"
        add(f"Е.{key}.2025.App.{c}", "Е", f"прямые обязательства по программной деятельности {c} ({nm})", vid, komp, "2025",
            "факт", v, "млн долл.", t_mln_app(v), "значение таблицы", src, aa)
        E[(key, c)] = D(v)
        fbv = FBPA.get((acct, c, "D"), D(0))
        E[(key, "fb" + c)] = fbv
        add(f"Е.{key}.2025.FB.{c}", "Е", f"File B: прямые обязательства по программной деятельности {c}", vid, komp, "2025",
            "факт", fbv, "млн долл.", t_mln_fb(fbv), "Σ obligations_incurred (D, действующие TAS)",
            fbsrc(acct, f"таблица C_service_pa, код {c}, D"), aa)
        add(f"Е.{key}.2025.разн.{c}", "Е", f"File B минус «Приложение»: программная деятельность {c}", vid, komp, "2025",
            "факт", fbv - v, "млн долл.", r(fbv - v, 1) + " млн долл.", f"Е.{key}.2025.FB.{c} − Е.{key}.2025.App.{c}",
            f"строки Е.{key}.2025.FB/App.{c}", aa, "допуск округления «Приложения» — 0,5 млн долл.")
    for line, nm in (("0799", "прямые обязательства, всего (0799)"), ("0801", "возмездные обязательства (0801)"),
                     ("0900", "обязательства, всего (0900)"), ("1100", "ассигнование (1100)"),
                     ("1200", "обязательное ассигнование (1200)")):
        v, src = app(acct, "Pr", line, "2025")
        note = ""
        if v is None and line == "0799":
            v = sum(pf.values())
            src, note = f"строки Е.{key}.2025.App.0001…", "строки 0799 нет — сумма программной деятельности"
        if v is None and line == "0801":
            v, src, note = 0, f"{F_LINES}: счёт {acct}, 2025 — строки 0801 нет", "возмездных обязательств нет"
        E[(key, line)] = D(v)
        add(f"Е.{key}.2025.App.{line}", "Е", nm, vid, komp, "2025", "факт", v, "млн долл.",
            t_mln_app(v, line in ("0799", "0900", "1100")),
            "значение таблицы" if not note else "Σ строк", src, aa, note)
    tri, tsrc = app(med, "Pr", "0900", "2025")
    tri1100, _ = app(med, "Pr", "1100", "2025")
    E[(key, "tricare")] = D(tri)
    add(f"Е.{key}.2025.App.tricare", "Е", "начисления TRICARE (обязательства счёта Medicare, 0900)", vid, komp, "2025",
        "факт", tri, "млн долл.", t_mln_app(tri), "значение таблицы", tsrc, aa)
    check(f"К.Е.{key}.tricare0900=1100", f"счёт Medicare {med}: 0900 = 1100, 2025", tri == tri1100, tri - tri1100,
          "млн долл.", "0900 − 1100", tsrc, god="2025", vid=vid, komp=komp)
    for code, nm, v, form in (
            ("dd_obl", "ДД с начислениями (все обязательства 0900 + TRICARE)", E[(key, "0900")] + tri, "App.0900 + App.tricare"),
            ("dd_dir", "ДД с начислениями (прямые обязательства 0799 + TRICARE) — сопоставимо с ассигнованием 2026–2027",
             E[(key, "0799")] + tri, "App.0799 + App.tricare"),
            ("dd_appr", "справочно: ассигнование 1100 + TRICARE", E[(key, "1100")] + tri, "App.1100 + App.tricare")):
        E[(key, code)] = v
        add(f"Е.{key}.2025.App.{code}", "Е", nm, vid, komp, "2025", "факт", v, "млн долл.", t_mln_app(v, True),
            form.replace("App.", f"Е.{key}.2025.App."), f"строки Е.{key}.2025.App.*", aa)
    for cl in ("11.6", "11.7", "12.2", "13.0"):
        v, src = app(acct, "Ob", cl, "2025", "direct")
        if v is None:
            v, src = 0, f"{F_LINES}: счёт {acct}, 2025 — строки {cl} нет"
        E[(key, "oc" + cl)] = D(v)
        add(f"Е.{key}.2025.App.oc{cl}", "Е", f"прямые обязательства по классу {cl}", vid, komp, "2025", "факт", v,
            "млн долл.", t_mln_app(v), "значение таблицы" if cl != "12.2" else "сумма двух строк 12.2", src, aa)
        sh = D(v) / E[(key, "0799")] * 100
        add(f"Е.{key}.2025.App.oc{cl}.доля", "Е", f"класс {cl}: доля в прямых обязательствах", vid, komp, "2025", "факт", sh,
            "%", t_pct(sh), f"Е.{key}.2025.App.oc{cl} / Е.{key}.2025.App.0799 × 100", f"строки Е.{key}.2025.App.*", aa)
        fbv = FBCL.get((acct, cl, "D"), D(0))
        E[(key, "fboc" + cl)] = fbv
        add(f"Е.{key}.2025.FB.oc{cl}", "Е", f"File B: прямые обязательства по классу {cl}", vid, komp, "2025", "факт", fbv,
            "млн долл.", t_mln_fb(fbv), "Σ obligations_incurred (D, действующие TAS)",
            fbsrc(acct, f"таблица B_service_class, класс {cl}, D"), aa,
            "справочно: распределение по классам в File B и «Приложении» не совпадает (README, п. 10–11)")
    # File B итоги
    for code, fund, nm, appk in (("0900", "D+R", "обязательства, всего", "0900"), ("0799", "D", "прямые обязательства", "0799"),
                                 ("0801", "R", "возмездные обязательства", "0801")):
        fbv = FBA.get((acct, fund, "current"), (D(0), None))[0]
        E[(key, "fb" + code)] = fbv
        add(f"Е.{key}.2025.FB.{code}", "Е", f"File B: {nm} ({fund})", vid, komp, "2025", "факт", fbv, "млн долл.",
            t_mln_fb(fbv, code != "0801"), "Σ obligations_incurred", fbsrc(acct, f"таблица A_account_total, {fund}"), aa)
        dlt = fbv - E[(key, appk)]
        ok = abs(dlt) <= D("0.5") or (E[(key, appk)] != 0 and abs(dlt / E[(key, appk)]) <= D("0.001"))
        add(f"Е.{key}.2025.разн.{code}", "Е", f"File B минус «Приложение»: {nm}", vid, komp, "2025", "факт", dlt,
            "млн долл.", r(dlt, 1) + " млн долл.", f"Е.{key}.2025.FB.{code} − Е.{key}.2025.App.{appk}",
            f"строки Е.{key}.2025.FB/App.{code}", aa, "в пределах округления" if ok else "за пределами 0,5 млн долл. и 0,1 %")
        if code == "0900":
            check(f"К.Е.{key}.FB0900", f"File B (D + R, действующие TAS) = «Приложение» 0900 (±0,5 млн или ±0,1 %): {acct}",
                  ok, dlt, "млн долл.", "Е.FB.0900 − Е.App.0900", f"строки Е.{key}.2025.*", god="2025", vid=vid, komp=komp)
    fbt = FBA.get((med, "D+R", "current"))[0]
    E[(key, "fbtricare")] = fbt
    add(f"Е.{key}.2025.FB.tricare", "Е", "File B: начисления TRICARE (счёт Medicare, D + R)", vid, komp, "2025", "факт", fbt,
        "млн долл.", t_mln_fb(fbt), "Σ obligations_incurred", fbsrc(med, "таблица A_account_total, D+R"), aa)
    dlt = fbt - D(tri)
    okt = abs(dlt) <= D("0.5")
    add(f"Е.{key}.2025.разн.tricare", "Е", "File B минус «Приложение»: начисления TRICARE", vid, komp, "2025", "факт", dlt,
        "млн долл.", r(dlt, 1) + " млн долл.", f"Е.{key}.2025.FB.tricare − Е.{key}.2025.App.tricare",
        f"строки Е.{key}.2025.FB/App.tricare", aa, "в пределах округления" if okt else "за пределами округления")
    check(f"К.Е.{key}.FBtricare", f"File B = «Приложение»: начисления TRICARE ({med}), ±0,5 млн долл.", okt, dlt, "млн долл.",
          "Е.FB.tricare − Е.App.tricare", f"строки Е.{key}.2025.*", god="2025", vid=vid, komp=komp)
    v = E[(key, "fb0900")] + fbt
    E[(key, "fbdd_obl")] = v
    add(f"Е.{key}.2025.FB.dd_obl", "Е", "File B: ДД с начислениями (все обязательства + TRICARE)", vid, komp, "2025", "факт",
        v, "млн долл.", t_mln_fb(v, True), f"Е.{key}.2025.FB.0900 + Е.{key}.2025.FB.tricare", f"строки Е.{key}.2025.FB.*", aa)
    # на 1 военнослужащего (приближение по численности на конец 2025 г.)
    note_pp = ("приближение: численность на конец 2025 фин. г. (средней численности и численности на конец 2024 г. в "
               "выпуске нет)")
    if reg:
        eo, ee = ES[(acct, "2025", "оф")], ES[(acct, "2025", "рс")]
        for code, nm, num, den, form in (
                ("оф", "оклады и надбавки офицеров (0001) на 1 офицера", E[(key, "0001")], eo, "Е.App.0001 / Б.ES.2025.оф"),
                ("рс", "оклады, надбавки и питание рядового состава (0002 + 0004) на 1 чел.",
                 E[(key, "0002")] + E.get((key, "0004"), D(0)), ee, "(Е.App.0002 + Е.App.0004) / Б.ES.2025.рс"),
                ("dd", "ДД офицеров и рядового состава (0001 + 0002 + 0004) на 1 чел.",
                 E[(key, "0001")] + E[(key, "0002")] + E.get((key, "0004"), D(0)), eo + ee,
                 "(Е.App.0001 + 0002 + 0004) / (Б.ES.2025.оф + Б.ES.2025.рс)"),
                ("full", "ДД с начислениями (0799 + TRICARE) на 1 чел.", E[(key, "dd_dir")], eo + ee,
                 "Е.App.dd_dir / (Б.ES.2025.оф + Б.ES.2025.рс)")):
            v = num * 1000 / den
            add(f"Е.{key}.2025.на1.{code}", "Е", nm, vid, komp, "2025", "факт; численность на конец года (приближение)", v,
                "тыс. долл. на 1 чел.", t_pp(v), form.replace("Е.App", f"Е.{key}.2025.App").replace("Б.ES", f"Б.{key}.ES"),
                f"строки Е.{key}.2025.App.*, Б.{key}.ES.2025.*", aa, note_pp)
    else:
        es_t = ES[(acct, "2025", "итог")]
        add(f"Б.{key}.ES.2025.итог", "Б", "численность отобранного резерва на конец года (Selected Reserve)", vid, komp, "2025",
            "факт", es_t, "чел.", t_pers(es_t), "значение таблицы", ESSRC[(acct, "2025", "итог")], aa)
        v = E[(key, "dd_dir")] * 1000 / es_t
        add(f"Е.{key}.2025.на1.full", "Е", "ДД с начислениями (прямые обязательства + TRICARE) на 1 военнослужащего "
            "отобранного резерва", vid, komp, "2025", "факт; численность на конец года", v, "тыс. долл. на 1 чел.", t_pp(v),
            f"Е.{key}.2025.App.dd_dir / Б.{key}.ES.2025.итог", f"строки Е.{key}.2025.App.dd_dir, Б.{key}.ES.2025.итог", aa,
            note_pp)

# группы 2025
TOT_ITEMS = ("0900", "0799", "1100", "dd_obl", "dd_dir", "fb0900", "fbdd_obl")
E_GROUPS = {"МинВМС": ["ВМС", "МП"], "МинВВС": ["ВВС", "КС"], "РЕГ": ["СВ", "ВМС", "МП", "ВВС", "КС"],
            "СВ.РНГ": ["СВр", "СВнг"], "ВВС.РНГ": ["ВВСр", "ВВСнг"], "МинВМС.Р": ["ВМСр", "МПр"],
            "РЕЗ": ["СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"],
            "МО": ["СВ", "ВМС", "МП", "ВВС", "КС", "СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"]}
E_VID = {"МинВМС": (VID["МинВМС"], "регулярные"), "МинВВС": (VID["МинВВС"], "регулярные"), "РЕГ": (VID["РЕГ"], "регулярные"),
         "СВ.РНГ": VID_RES["СВ.РНГ"], "ВВС.РНГ": VID_RES["ВВС.РНГ"], "МинВМС.Р": VID_RES["МинВМС.Р"], "РЕЗ": VID_RES["РЕЗ"],
         "МО": ("МО всего", "все компоненты")}
for gk, members in E_GROUPS.items():
    vid, komp = E_VID[gk]
    for item, nm, unit_app in (("0900", "обязательства, всего (0900)", True), ("0799", "прямые обязательства (0799)", True),
                               ("0801", "возмездные обязательства (0801)", True), ("1100", "ассигнование (1100)", True),
                               ("tricare", "начисления TRICARE", True), ("dd_obl", "ДД с начислениями (0900 + TRICARE)", True),
                               ("dd_dir", "ДД с начислениями (0799 + TRICARE)", True),
                               ("oc11.6", "класс 11.6", True), ("oc11.7", "класс 11.7", True), ("oc12.2", "класс 12.2", True),
                               ("oc13.0", "класс 13.0", True),
                               ("fb0900", "File B: обязательства, всего (D + R)", False),
                               ("fbtricare", "File B: начисления TRICARE", False),
                               ("fbdd_obl", "File B: ДД с начислениями (все обязательства + TRICARE)", False)):
        v = sum(E[(m, item)] for m in members)
        E[(gk, item)] = v
        pref = "App." if unit_app else "FB."
        it = item[2:] if item.startswith("fb") else item
        add(f"Е.{gk}.2025.{pref}{it}", "Е", nm, vid, komp, "2025", "факт", v, "млн долл.",
            t_mln_app(v, item in TOT_ITEMS) if unit_app else t_mln_fb(v, item in TOT_ITEMS), "сумма счетов",
            " + ".join(f"Е.{m}.2025.{pref}{it}" for m in members), "")
    dlt = E[(gk, "fb0900")] - E[(gk, "0900")]
    add(f"Е.{gk}.2025.разн.0900", "Е", "File B минус «Приложение»: обязательства, всего", vid, komp, "2025", "факт", dlt,
        "млн долл.", r(dlt, 2) + " млн долл.", f"Е.{gk}.2025.FB.0900 − Е.{gk}.2025.App.0900", f"строки Е.{gk}.2025.*", "")
    if gk in ("МинВМС", "МинВВС", "РЕГ"):
        eo = sum(ES[(REG_ACC[m], "2025", "оф")] for m in members)
        ee = sum(ES[(REG_ACC[m], "2025", "рс")] for m in members)
        num = sum(E[(m, "0001")] + E[(m, "0002")] + E.get((m, "0004"), D(0)) for m in members)
        for code, nm, nn, den in (("dd", "ДД офицеров и рядового состава (0001 + 0002 + 0004) на 1 чел.", num, eo + ee),
                                  ("full", "ДД с начислениями (0799 + TRICARE) на 1 чел.", E[(gk, "dd_dir")], eo + ee)):
            v = nn * 1000 / den
            add(f"Е.{gk}.2025.на1.{code}", "Е", nm, vid, komp, "2025", "факт; численность на конец года (приближение)", v,
                "тыс. долл. на 1 чел.", t_pp(v), "сумма числителей / сумма численности (оф + рс) на конец 2025 г.",
                f"строки Е.<вид ВС>.2025.App.*, Б.<вид ВС>.ES.2025.*", "", "приближение по численности на конец года")
    elif gk in G_RES:
        es_t = sum(ES[(RES_ACC[m], "2025", "итог")] for m in members)
        v = E[(gk, "dd_dir")] * 1000 / es_t
        add(f"Е.{gk}.2025.на1.full", "Е", "ДД с начислениями (прямые обязательства + TRICARE) на 1 военнослужащего "
            "отобранного резерва", vid, komp, "2025", "факт; численность на конец года", v, "тыс. долл. на 1 чел.", t_pp(v),
            f"Е.{gk}.2025.App.dd_dir / Σ ES 2025", " + ".join(f"Б.{m}.ES.2025.итог" for m in members), "",
            "приближение по численности на конец года")

# --- ред. 1.1: счёт 097-0041 — выплаты в Военный пенсионный фонд за одновременное получение пенсии и пособия
for line, nm, note in (("0900", "обязательства, всего (0900)", "в ДД военнослужащих не входит: обязательное ассигнование — "
                        "взнос в Военный пенсионный фонд на покрытие одновременного получения пенсии и пособия по "
                        "инвалидности (10 U.S.C. §§ 1413a, 1414; взнос — § 1466(b)(2)(D))"),
                       ("1200", "обязательное ассигнование (1200)", ""),
                       ("1230", "ассигнования, недоступные для использования (1230)", "")):
    v, src = app("097-0041", "Pr", line, "2025")
    E[("0041", line)] = D(v)
    add(f"Е.0041.2025.{line}", "Е", f"счёт 097-0041 «Выплаты в Военный пенсионный фонд за одновременное получение пенсии "
        f"и пособия» (Concurrent Receipt Accrual Payments to the Military Retirement Fund): {nm}", "МО", "справочно", "2025",
        "факт", v, "млн долл.", t_mln_app(v, line != "1230"), "значение таблицы", src, "097-0041", note)
dlt = E[("0041", "1200")] + E[("0041", "1230")] - E[("0041", "0900")]
check("К.Е.0041.2025", "счёт 097-0041, 2025: 1200 + 1230 = 0900 (ресурсы = обязательства)", dlt == 0, dlt, "млн долл.",
      "Е.0041.1200 + Е.0041.1230 − Е.0041.0900", "строки Е.0041.2025.*", god="2025", vid="МО", komp="справочно")

# контроль: File B 0900 = прежняя сверка
SV = {(x["account_code"], x["level"]): x for x in read(F_FBSV) if x["level"] == "1_total"}
for key, acct, med, vid, komp in ACC25:
    for a_, k_ in ((acct, "fb0900"), (med, "fbtricare")):
        x = SV.get((a_, "1_total"))
        ok = x is not None and D(x["fileb_mln"]) == E[(key, k_)]
        check(f"К.Е.{key}.{a_}.sverka", f"File B {a_}: значение = прежней сверке (sverka_fileb_vs_appendix_fy2025.csv, 1_total)",
              ok, (E[(key, k_)] - D(x["fileb_mln"])) if x else "", "млн долл.", "совпадение до 1e-8",
              f"{F_FBSV}, account_code = {a_}, level = 1_total", god="2025", vid=vid, komp=komp)

# ============================================================================= Ж. Резервы и Национальная гвардия
RV = {}
for y in YEARS:
    for k, *_ in RES:
        acct = RES_ACC[k]
        a = M1[y][acct]
        d = {("L", l): x["v"] for l, x in a["lines"].items()}
        d[("undist",)] = a["meta"]["undistributed_adjustment"]["v"]
        d[("title1",)] = a["meta"]["total_title_I"]["v"]
        d[("total",)] = a["meta"]["total_account"]["v"]
        d[("tricare",)] = a["hc"]["рез"]["v"]
        RV[(y, k)] = d
    for gk, members in G_RES.items():
        if len(members) > 1:
            keys = set().union(*(RV[(y, m)].keys() for m in members))
            RV[(y, gk)] = {kk: sum(RV[(y, m)].get(kk, 0) for m in members) for kk in keys}
LTITLE = {}
for k, *_ in RES:
    for l, x in M1["2027"][RES_ACC[k]]["lines"].items():
        LTITLE.setdefault(l, set()).add(x["title"])
    for l, x in M1["2026"][RES_ACC[k]]["lines"].items():
        LTITLE.setdefault(l, set()).add(x["title"])
for l, ts in LTITLE.items():
    norm = {re.sub(r"[^A-Z]", "", t.upper()) for t in ts}
    if len(norm) > 1:
        raise SystemExit(f"резервы: строка {l} — разные названия {ts}")
LNAME_RU = {10: "Pay Group A (сборы 15 дней и тренировки 24/48)", 20: "Pay Group B (замещение военнослужащих регулярных сил)",
            30: "Pay Group F (начальная подготовка новобранцев)", 40: "Pay Group P (новобранцы до начальной подготовки)",
            60: "мобилизационная подготовка", 70: "школьное обучение", 80: "специальная подготовка",
            90: "административное обеспечение и сопровождение (Administration and Support)",
            94: "встречные взносы в Сберегательный план (TSP)", 95: "курсы командиров взводов (Platoon Leader Class, МП)",
            100: "льготы на образование (Education Benefits)", 120: "стипендии медицинского профиля (Health Profession Scholarship)",
            130: "прочие программы (административное обеспечение)"}
ES_R = {}
for gk, members in G_RES.items():
    for y in ("2025", "2026", "2027"):
        ES_R[(y, gk)] = sum(ES[(RES_ACC[m], y, "итог")] for m in members)
for gk, members in G_RES.items():
    vid, komp = VID_RES[gk]
    single = len(members) == 1
    aa = ", ".join(f"{RES_ACC[m]} / {RES_MED[m]}" for m in members)
    add(f"Ж.{gk}.ES.2025", "Ж", "численность отобранного резерва на конец года (Selected Reserve, «Приложение»)", vid, komp,
        "2025", "факт", ES_R[("2025", gk)], "чел.", t_pers(ES_R[("2025", gk)]), "значение таблицы" if single else "сумма счетов",
        ESSRC[(RES_ACC[gk], "2025", "итог")] if single else " + ".join(f"Ж.{m}.ES.2025" for m in members), aa)
    for y in YEARS:
        d = RV[(y, gk)]
        t1 = d[("title1",)]
        for l in sorted(kk[1] for kk in d if kk[0] == "L"):
            v = d[("L", l)]
            src = m1src(y, RES_ACC[gk], [l]) if single else " + ".join(f"Ж.{m}.{y}.L{l}" for m in members)
            add(f"Ж.{gk}.{y}.L{l}", "Ж", f"строка M-1 {l}: {LNAME_RU.get(l, '')}", vid, komp, y, YSTAT[y], v, "тыс. долл.",
                t_mln(v), "значение таблицы" if single else "сумма счетов", src, aa)
            sh = dec(v) / t1 * 100
            add(f"Ж.{gk}.{y}.L{l}.доля", "Ж", f"строка M-1 {l}: доля в итоге счёта", vid, komp, y, YSTAT[y], sh, "%",
                t_pct(sh), f"Ж.{gk}.{y}.L{l} / Ж.{gk}.{y}.title1 × 100", f"строки Ж.{gk}.{y}.L{l}, .title1", aa)
        for code, nm in (("undist", "нераспределённая корректировка"), ("title1", "итог счёта — ассигнование (раздел I)"),
                         ("tricare", "начисления TRICARE (строка 300, Reserve Component)"),
                         ("total", "ДД с начислениями (итог раздела I + TRICARE)")):
            v = d[(code,)]
            if single:
                a = M1[y][RES_ACC[gk]]
                mm = a["hc"]["рез"] if code == "tricare" else a["meta"][{"undist": "undistributed_adjustment",
                                                                         "title1": "total_title_I", "total": "total_account"}[code]]
                src = m1src(y, RES_ACC[gk], what=(f"строка «{mm['title']}»", mm["pg"]))
            else:
                src = " + ".join(f"Ж.{m}.{y}.{code}" for m in members)
            add(f"Ж.{gk}.{y}.{code}", "Ж", nm, vid, komp, y, YSTAT[y], v, "тыс. долл.",
                t_auto(v) if code in ("title1", "total") else (t_mln(v) if v else "—"),
                "как напечатано" if single else "сумма счетов", src, aa)
        es_y = ES_R[(y, gk)]
        add(f"Ж.{gk}.ES.{y}", "Ж", "численность отобранного резерва на конец года (Selected Reserve, «Приложение»)", vid, komp,
            y, ESSTAT[y], es_y, "чел.", t_pers(es_y), "значение таблицы" if single else "сумма счетов",
            ESSRC[(RES_ACC[gk], y, "итог")] if single else " + ".join(f"Ж.{m}.ES.{y}" for m in members), aa)
        nbar = Fraction(ES_R[(str(int(y) - 1), gk)] + es_y, 2)
        add(f"Ж.{gk}.N.{y}", "Ж", "справочно: средняя численность отобранного резерва (оценка по ES)", vid, komp, y, NSTAT[y],
            nbar, "чел.", t_pers(nbar), f"(ES {int(y) - 1} + ES {y}) / 2", f"строки Ж.{gk}.ES.*", aa)
        for code, nm in (("title1", "ассигнование (раздел I)"), ("total", "ДД с начислениями")):
            v = dec(d[(code,)]) / es_y
            add(f"Ж.{gk}.{y}.{code}.на1", "Ж", f"{nm} на 1 военнослужащего отобранного резерва (по численности на конец "
                "года)", vid, komp, y, PPSTAT[y].replace("оценка", ESSTAT[y]), v, "тыс. долл. на 1 чел.", t_pp(v),
                f"Ж.{gk}.{y}.{code} / Ж.{gk}.ES.{y}", f"строки Ж.{gk}.{y}.{code}, Ж.{gk}.ES.{y}", aa,
                "численность на конец года включает военнослужащих на постоянной действительной службе (full-time active "
                "duty), их ДД — в строке 90")
            v2 = dec(d[(code,)]) / dec(nbar)
            add(f"Ж.{gk}.{y}.{code}.на1N", "Ж", f"справочно: {nm} на 1 военнослужащего (по средней численности, оценка)",
                vid, komp, y, PPSTAT[y], v2, "тыс. долл. на 1 чел.", t_pp(v2), f"Ж.{gk}.{y}.{code} / Ж.{gk}.N.{y}",
                f"строки Ж.{gk}.{y}.{code}, Ж.{gk}.N.{y}", aa)
        v = dec(d.get(("L", 94), 0)) / es_y * 1000
        add(f"Ж.{gk}.{y}.tsp.на1", "Ж", "взносы в TSP (строка 94) на 1 военнослужащего отобранного резерва", vid, komp, y,
            PPSTAT[y].replace("оценка", ESSTAT[y]), v, "долл. на 1 чел.", r(v, 0) + " долл.",
            f"Ж.{gk}.{y}.L94 / Ж.{gk}.ES.{y} × 1000", f"строки Ж.{gk}.{y}.L94, Ж.{gk}.ES.{y}", aa)
    d0, d1 = RV[("2026", gk)], RV[("2027", gk)]
    for kk in sorted(set(d0) | set(d1), key=lambda z: (z[0] != "L", z[1] if len(z) > 1 else 0, z[0])):
        v0, v1 = d0.get(kk, 0), d1.get(kk, 0)
        code = f"L{kk[1]}" if kk[0] == "L" else kk[0]
        pc = pct_ch(v1, v0)
        add(f"Ж.{gk}.изм.{code}", "Ж", f"{code}: изменение 2027 к 2026", vid, komp, "2026–2027", CHSTAT, pc, "%",
            t_pct(pc, True) if pc is not None else "—", f"(Ж.{gk}.2027.{code} / Ж.{gk}.2026.{code} − 1) × 100",
            f"строки Ж.{gk}.2027/2026.{code}", aa, "" if pc is not None else "база 2026 г. равна 0")
    dv = d1[("total",)] - d0[("total",)]
    add(f"Ж.{gk}.Δ.total", "Ж", "ДД с начислениями: абсолютное изменение 2027 к 2026", vid, komp, "2026–2027", CHSTAT, dv,
        "тыс. долл.", ("+" if dv > 0 else "") + t_auto(dv), f"Ж.{gk}.2027.total − Ж.{gk}.2026.total", f"строки Ж.{gk}.*.total", aa)
    pc = pct_ch(ES_R[("2027", gk)], ES_R[("2026", gk)])
    add(f"Ж.{gk}.изм.ES", "Ж", "численность отобранного резерва: изменение 2027 к 2026", vid, komp, "2026–2027",
        "запрос 2027 к оценке 2026", pc, "%", t_pct(pc, True), f"(Ж.{gk}.ES.2027 / Ж.{gk}.ES.2026 − 1) × 100",
        f"строки Ж.{gk}.ES.*", aa)
    # численность в докладах Конгресса
    if single:
        for y, doc, col, st in (("2026", "JES ", "Fiscal year 2026 Final Bill", "закон (Final Bill)"),
                                ("2027", "H. R", "Fiscal year 2027 Budget Request", "запрос")):
            vc, srcc = esc(doc, gk, col)
            dlt = ES_R[(y, gk)] - vc
            add(f"Ж.{gk}.ESразн.{y}", "Ж", f"«Приложение» ({ESSTAT[y]}) минус доклад Конгресса ({st}): численность "
                "отобранного резерва", vid, komp, y, f"«Приложение» ({ESSTAT[y]}) к докладу ({st})", dlt, "чел.", ("+" if dlt > 0 else "") + r(dlt, 0) + " чел.",
                f"Ж.{gk}.ES.{y} − численность доклада", srcc, aa, "совпадает" if dlt == 0 else "")
    for y in YEARS:
        dlt = RV[(y, gk)][("title1",)] + RV[(y, gk)][("tricare",)] - RV[(y, gk)][("total",)]
        check(f"К.Ж.{gk}.{y}.total", f"итог раздела I + TRICARE = итог с TRICARE: {vid}, {komp}, {y}", dlt == 0, dlt,
              "тыс. долл.", "Ж.title1 + Ж.tricare − Ж.total", f"строки Ж.{gk}.{y}.*", god=y, vid=vid, komp=komp)
        sl = sum(v for kk, v in RV[(y, gk)].items() if kk[0] == "L") + RV[(y, gk)][("undist",)] - RV[(y, gk)][("title1",)]
        check(f"К.Ж.{gk}.{y}.title1", f"Σ строк M-1 + корректировка = итог раздела I: {vid}, {komp}, {y}", sl == 0, sl,
              "тыс. долл.", "Σ Ж.L* + Ж.undist − Ж.title1", f"строки Ж.{gk}.{y}.*", god=y, vid=vid, komp=komp)

# --- ред. 1.1: категории отобранного резерва («Приложение», вводная часть, Reserve Forces, с. 235–236)
RES_EN = {"Army Reserve": "СВр", "Navy Reserve": "ВМСр", "Marine Corps Reserve": "МПр", "Air Force Reserve": "ВВСр",
          "Army National Guard": "СВнг", "Air National Guard": "ВВСнг", "Defense total": "МО"}
CAT_R = {"Trained inactive duty": "обуч", "Training pipeline": "подг", "Full-time active duty": "пост"}
CAT_RN = {"обуч": "обученный состав вне действительной службы (Trained inactive duty)",
          "подг": "в процессе начальной подготовки (Training pipeline)",
          "пост": "на постоянной действительной службе (Full-time active duty)"}
CAT_LINES = {"обуч": [10, 20, 60, 70, 80], "подг": [30, 40], "пост": [90]}
ESR, ESRS = {}, {}
AN12 = []
for x in INTRO:
    if x["table"] != "reserve_year_end":
        continue
    key = RES_EN[x["group"]]
    cat = CAT_R.get(x["row_label"], "итог" if x["level"] == "0" else None)
    if cat is None:
        raise SystemExit(f"резервы: неизвестная категория {x['row_label']}")
    ESR[(key, x["year"], cat)] = int(x["value"])
    ESRS[(key, x["year"], cat)] = (f"{F_INTRO}: {DOC_APP}, вводная часть, таблица Reserve Forces, «{x['group']}» — "
                                   f"«{x['row_label']}», {x['year']}, с. {x['page']} файла ({x['printed_page']} печ.)")
for k, *_ in RES:
    for y in ("2025", "2026", "2027"):
        dlt = sum(ESR[(k, y, c)] for c in CAT_R.values()) - ES[(RES_ACC[k], y, "итог")]
        check(f"К.Ж.{k}.{y}.ES_кат", f"Σ трёх категорий отобранного резерва = численность счёта (свод «Приложения»): "
              f"{VID_RES[k][0]}, {VID_RES[k][1]}, {y}", dlt == 0 and ESR[(k, y, "итог")] == ES[(RES_ACC[k], y, "итог")],
              dlt, "чел.", "Σ Ж.ES.<обуч, подг, пост> − Ж.ES (свод)", ESRS[(k, y, "итог")], god=y, vid=VID_RES[k][0],
              komp=VID_RES[k][1])
for y in ("2025", "2026", "2027"):
    for c in CAT_R.values():
        dlt = sum(ESR[(k, y, c)] for k, *_ in RES) - ESR[("МО", y, c)]
        # опечатка строки Defense total признаётся, если итог Defense total = Σ категорий шести счетов
        typo = dlt != 0 and sum(ESR[(k, y, cc)] for k, *_ in RES for cc in CAT_R.values()) == ESR[("МО", y, "итог")]
        check(f"К.Ж.МО.{y}.ES.{c}", f"Σ шести счетов = Defense total: {CAT_RN[c]}, {y}", dlt == 0, dlt, "чел.",
              "Σ Ж.<счёт>.ES.<кат> − Defense total", ESRS[("МО", y, c)], god=y, vid="МО всего", komp="резервы и НГ",
              known="АН.12" if typo else "",
              note=(f"напечатано {ESR[('МО', y, c)]}; Σ шести счетов — {ESR[('МО', y, c)] + dlt}; итог Defense total "
                    f"{ESR[('МО', y, 'итог')]} = Σ категорий шести счетов — в расчёте используется Σ счетов") if typo else "")
        if typo:
            AN12.append((y, c, ESR[("МО", y, c)], ESR[("МО", y, c)] + dlt, ESRS[("МО", y, c)]))
NBR = {}
for gk, members in G_RES.items():
    vid, komp = VID_RES[gk]
    single = len(members) == 1
    aa = ", ".join(f"{RES_ACC[m]} / {RES_MED[m]}" for m in members)
    for y in ("2025", "2026", "2027"):
        for c in CAT_R.values():
            v = sum(ESR[(m, y, c)] for m in members)
            ESR[(gk, y, c)] = v
            add(f"Ж.{gk}.ES.{y}.{c}", "Ж", f"численность на конец года: {CAT_RN[c]}", vid, komp, y, ESSTAT[y], v, "чел.",
                t_pers(v), "значение таблицы" if single else "сумма счетов",
                ESRS[(gk, y, c)] if single else " + ".join(f"Ж.{m}.ES.{y}.{c}" for m in members), aa)
    for y in YEARS:
        y0 = str(int(y) - 1)
        d = RV[(y, gk)]
        for c in CAT_R.values():
            nb = Fraction(ESR[(gk, y0, c)] + ESR[(gk, y, c)], 2)
            NBR[(y, gk, c)] = nb
            add(f"Ж.{gk}.N.{y}.{c}", "Ж", f"средняя численность (оценка, формула (1)): {CAT_RN[c]}", vid, komp, y, NSTAT[y],
                nb, "чел.", t_pers(nb), f"(Ж.{gk}.ES.{y0}.{c} + Ж.{gk}.ES.{y}.{c}) / 2", f"строки Ж.{gk}.ES.*.{c}", aa)
        for c, lines in CAT_LINES.items():
            num = sum(d.get(("L", l), 0) for l in lines)
            v = dec(num) / dec(NBR[(y, gk, c)])
            add(f"Ж.{gk}.{y}.{c}.на1", "Ж", f"строки M-1 {', '.join(map(str, lines))} на 1 чел. категории «{CAT_RN[c]}»",
                vid, komp, y, PPSTAT[y], v, "тыс. долл. на 1 чел.", t_pp(v),
                f"({' + '.join(f'Ж.{gk}.{y}.L{l}' for l in lines)}) / Ж.{gk}.N.{y}.{c}",
                f"строки Ж.{gk}.{y}.L*, Ж.{gk}.N.{y}.{c}", aa,
                {"пост": "стр. 90 (Administration and Support) — ДД военнослужащих на постоянной действительной службе, "
                         "обеспечивающих резерв (AGR), и прочие расходы на обеспечение; отношение — верхняя оценка",
                 "обуч": "сборы и тренировки (Pay Group A), замещение (Pay Group B), мобилизационная и специальная "
                         "подготовка, обучение в учебных заведениях",
                 "подг": "Pay Group F (начальная подготовка) и Pay Group P (до начальной подготовки)"}[c])
        v = dec(d.get(("L", 10), 0)) / dec(NBR[(y, gk, "обуч")])
        add(f"Ж.{gk}.{y}.L10.на1обуч", "Ж", "строка M-1 10 (Pay Group A: сборы и тренировки) на 1 чел. обученного состава",
            vid, komp, y, PPSTAT[y], v, "тыс. долл. на 1 чел.", t_pp(v), f"Ж.{gk}.{y}.L10 / Ж.{gk}.N.{y}.обуч",
            f"строки Ж.{gk}.{y}.L10, Ж.{gk}.N.{y}.обуч", aa)
        nbar = Fraction(ES_R[(y0, gk)] + ES_R[(y, gk)], 2)
        v = dec(d.get(("L", 94), 0)) / dec(nbar) * 1000
        add(f"Ж.{gk}.{y}.tsp.на1N", "Ж", "взносы в TSP (строка 94) на 1 военнослужащего отобранного резерва (по средней "
            "численности)", vid, komp, y, PPSTAT[y], v, "долл. на 1 чел.", r(v, 0) + " долл.",
            f"Ж.{gk}.{y}.L94 / Ж.{gk}.N.{y} × 1000", f"строки Ж.{gk}.{y}.L94, Ж.{gk}.N.{y}", aa)
        tau = dec(d[("tricare",)]) / dec(nbar)
        add(f"Ж.{gk}.{y}.τ", "Ж", "начисления TRICARE на 1 военнослужащего отобранного резерва (по средней численности)",
            vid, komp, y, PPSTAT[y], tau, "тыс. долл. на 1 чел.", t_pp(tau), f"Ж.{gk}.{y}.tricare / Ж.{gk}.N.{y}",
            f"строки Ж.{gk}.{y}.tricare, Ж.{gk}.N.{y}", aa,
            "смешанная величина: постоянный состав — по нормативу регулярных сил, остальные — по нормативу отобранного "
            "резерва (10 U.S.C. § 1115(b)(1), (b)(2))")
        for c in CAT_R.values():
            sh = dec(NBR[(y, gk, c)]) / dec(nbar) * 100
            add(f"Ж.{gk}.N.{y}.{c}.доля", "Ж", f"доля категории в средней численности отобранного резерва: {CAT_RN[c]}",
                vid, komp, y, NSTAT[y], sh, "%", t_pct(sh), f"Ж.{gk}.N.{y}.{c} / Ж.{gk}.N.{y} × 100",
                f"строки Ж.{gk}.N.{y}.*", aa)

# ============================================================================= З. Итог по МО
INTRO_TOT = {}
for x in INTRO:
    if x["table"] == "tricare" and x["group"] == "Total":
        INTRO_TOT[(x["row_label"], x["year"])] = (int(x["value"]), f"{F_INTRO}: {DOC_APP}, вводная часть, таблица "
                                                                  f"Military Personnel Totals with TRICARE Accrual Amounts, "
                                                                  f"строка «{x['row_label']}», с. {x['page']} файла "
                                                                  f"({x['printed_page']} печ.)")
for gk, (regs, ress) in G_ALL.items():
    vid = VID_ALL[gk]
    for y in YEARS:
        t1 = sum(VAL[(y, s)][("title1", "всего")] for s in regs) + sum(RV[(y, k)][("title1",)] for k in ress)
        tr = sum(VAL[(y, s)][("tricare", "всего")] for s in regs) + sum(RV[(y, k)][("tricare",)] for k in ress)
        tt = sum(VAL[(y, s)][("total", "всего")] for s in regs) + sum(RV[(y, k)][("total",)] for k in ress)
        srcs = [f"А.{s}.{y}" for s in regs] + [f"Ж.{k}.{y}" for k in ress]
        for code, nm, v in (("title1", "ассигнования (раздел I)", t1), ("tricare", "начисления TRICARE", tr),
                            ("total", "ДД с начислениями (раздел I + TRICARE)", tt)):
            add(f"З.{gk}.{y}.{code}", "З", nm, vid, "все компоненты", y, YSTAT[y], v, "тыс. долл.", t_bln(v), "сумма счетов",
                " + ".join(f"{x_}.{code}" for x_ in srcs), "")
        if gk == "МО":
            rg = sum(VAL[(y, s)][("total", "всего")] for s in regs)
            sh = dec(rg) / tt * 100
            add(f"З.МО.{y}.доля_рег", "З", "доля регулярных сил в ДД с начислениями МО", vid, "все компоненты", y, YSTAT[y], sh,
                "%", t_pct(sh), f"А.РЕГ.{y}.total.всего / З.МО.{y}.total × 100", f"строки А.РЕГ.{y}.total.всего, З.МО.{y}.total", "")
            check(f"К.З.{y}.total", f"МО: раздел I + TRICARE = ДД с начислениями, {y}", t1 + tr == tt, t1 + tr - tt,
                  "тыс. долл.", "З.title1 + З.tricare − З.total", f"строки З.МО.{y}.*", god=y, vid=vid, komp="все компоненты")
    pc = pct_ch(*(sum(VAL[(y, s)][("total", "всего")] for s in regs) + sum(RV[(y, k)][("total",)] for k in ress)
                  for y in ("2027", "2026")))
    add(f"З.{gk}.изм.total", "З", "ДД с начислениями: изменение 2027 к 2026", vid, "все компоненты", "2026–2027", CHSTAT, pc,
        "%", t_pct(pc, True), f"(З.{gk}.2027.total / З.{gk}.2026.total − 1) × 100", f"строки З.{gk}.*.total", "")
    dv = sum(VAL[("2027", s_)][("total", "всего")] - VAL[("2026", s_)][("total", "всего")] for s_ in regs) + \
        sum(RV[("2027", k)][("total",)] - RV[("2026", k)][("total",)] for k in ress)
    add(f"З.{gk}.Δ.total", "З", "ДД с начислениями: абсолютное изменение 2027 к 2026", vid, "все компоненты", "2026–2027",
        CHSTAT, dv, "тыс. долл.", ("+" if dv > 0 else "") + t_auto(dv), f"З.{gk}.2027.total − З.{gk}.2026.total",
        f"строки З.{gk}.*.total", "")
    if gk == "МО":
        for y in ("2025", "2026", "2027"):
            v = es_g("РЕГ", y, "итог") + ES_R[(y, "РЕЗ")]
            add(f"З.МО.ES.{y}", "З", "численность военнослужащих на конец года: регулярные силы (с курсантами) + отобранный "
                "резерв", vid, "все компоненты", y, ESSTAT[y], v, "чел.", t_pers(v), f"Б.РЕГ.ES.{y}.итог + Ж.РЕЗ.ES.{y}",
                f"строки Б.РЕГ.ES.{y}.итог, Ж.РЕЗ.ES.{y}", "")
# сверка с вводной частью «Приложения»
for y in YEARS:
    for code, label in (("title1", "Total, Appropriated Military Personnel Accounts"),
                        ("tricare", "Total, Permanent, Indefinite Authority"), ("total", "Total, Military Personnel")):
        va, srca = INTRO_TOT[(label, y)]
        add(f"З.App.{y}.{code}", "З", f"«Приложение», вводная часть: {label}", "МО всего", "все компоненты", y,
            "закон («Приложение», 2026 Appropriation Enacted)" if y == "2026" else "запрос", va, "млн долл.",
            t_mln_app(va, code != "tricare"),
            "значение таблицы", srca, "")
        vm = next(x for x in ROWS if x["id"] == f"З.МО.{y}.{code}")
        dlt = D(vm["значение_точно"]) - va * 1000
        add(f"З.разн.{y}.{code}", "З", f"доклад Конгресса минус «Приложение»: {label}", "МО всего", "все компоненты", y,
            f"{YSTAT[y]} к «Приложению»", dlt, "тыс. долл.", r(dlt / 1000, 1) + " млн долл.",
            f"З.МО.{y}.{code} − З.App.{y}.{code} × 1000", f"строки З.МО.{y}.{code}, З.App.{y}.{code}", "",
            "в пределах округления «Приложения» до млн долл." if abs(dlt) < 1000 else
            "расхождение — в начислениях TRICARE за 2026 г. (строки 300 JES против вводной части «Приложения»), см. З.разн.2026.tricare.<счёт>")
# TRICARE 2026: JES против «Приложения» по счетам
sum_d_intro = 0
sum_d_acc = 0
for key, acct, med, vid, komp in ACC25:
    y = "2026"
    jes = VAL[(y, key)][("tricare", "всего")] if komp == "регулярные" else RV[(y, key)][("tricare",)]
    vi, si = svod_val(acct, "intro_tricare_accrual", y)
    vacc, sacc = app(med, "Pr", "1100", y)
    d1_ = jes - vi * 1000
    d2_ = jes - vacc * 1000
    sum_d_intro += d1_
    sum_d_acc += d2_
    add(f"З.разн.2026.tricare.{key}", "З", f"начисления TRICARE 2026: JES (строки 300) минус вводная часть «Приложения»",
        vid, komp, "2026", "закон к «Приложению»", d1_, "тыс. долл.", r(d1_ / 1000, 1) + " млн долл.",
        f"А/Ж.{key}.2026.tricare − вводная часть × 1000", f"{si}; JES — строки А/Ж.{key}.2026.tricare", f"{acct} / {med}",
        "совпадает" if d1_ == 0 else ("JES: строки 300 округлены до млн долл.; " + ("" if abs(d1_) < 1000 else "расхождение больше округления")))
    add(f"З.разн.2026.tricare.{key}.счёт", "З", "то же против строки 1100 счёта Medicare", vid, komp, "2026",
        "закон к «Приложению» (2026 est.)", d2_, "тыс. долл.", r(d2_ / 1000, 1) + " млн долл.",
        f"JES − Приложение 1100 × 1000", sacc, f"{acct} / {med}", "")
add("З.разн.2026.tricare.Σвводн", "З", "Σ расхождений TRICARE 2026 по 11 счетам (JES − вводная часть)", "МО всего",
    "все компоненты", "2026", "закон к «Приложению»", sum_d_intro, "тыс. долл.", r(sum_d_intro / 1000, 1) + " млн долл.",
    "Σ З.разн.2026.tricare.<счёт>", "строки З.разн.2026.tricare.*", "",
    "объясняет разницу итогов 193 280 322 тыс. (JES) и 193 270 млн долл. («Приложение»)")
add("З.разн.2026.tricare.Σсчёт", "З", "Σ расхождений TRICARE 2026 по 11 счетам (JES − строка 1100 счетов Medicare)",
    "МО всего", "все компоненты", "2026", "закон к «Приложению» (2026 est.)", sum_d_acc, "тыс. долл.",
    r(sum_d_acc / 1000, 1) + " млн долл.", "Σ З.разн.2026.tricare.<счёт>.счёт", "строки З.разн.2026.tricare.*.счёт", "",
    "в счёте 021-1004 строка 1100 = 3552, во вводной части — 3551")
check("К.З.2026.tricare_объясн", "разница итогов МО 2026 (JES − «Приложение») = Σ расхождений TRICARE по счетам "
      "(JES − вводная часть) с точностью до округления итога «Приложения»",
      abs(D(next(x for x in ROWS if x["id"] == "З.разн.2026.total")["значение_точно"]) - sum_d_intro) < 1000,
      D(next(x for x in ROWS if x["id"] == "З.разн.2026.total")["значение_точно"]) - sum_d_intro, "тыс. долл.",
      "З.разн.2026.total − З.разн.2026.tricare.Σвводн", "строки З.разн.2026.*", god="2026", vid="МО всего",
      komp="все компоненты")
# тексты докладов
for x in QT:
    m = re.search(r"\$([\d,]+),000", x["цитата"])
    if not m:
        continue
    v = int(m.group(1).replace(",", ""))
    if x["документ"].startswith("JES"):
        own = int(next(z for z in ROWS if z["id"] == "З.МО.2026.total")["значение_точно"])
        check("К.З.2026.текст", "итог раздела I с TRICARE в тексте JES (с. 22) = сумме 11 счетов (Final Bill)", own == v,
              own - v, "тыс. долл.", "З.МО.2026.total − текст", f"{F_QT}: {x['документ']}, с. {x['стр_файла']} файла",
              god="2026", vid="МО всего", komp="все компоненты")
    else:
        rec = sum(a["meta"]["total_account"]["v"] for a in M1REC.values())
        add("З.МО.2027.total.рек", "З", "справочно: ДД с начислениями — рекомендация Комитета по ассигнованиям Палаты "
            "представителей", "МО всего", "все компоненты", "2027", "рекомендация комитета", rec, "тыс. долл.", t_bln(rec),
            "Σ итогов 11 счетов (Committee Recommended)", f"{F_K1}: {DOC_K1R}, строки TOTAL …", "",
            "нераспределённые сокращения всех 11 счетов; в расчётах используется запрос (Budget Request)")
        check("К.З.2027.текст", "итог раздела I с TRICARE в тексте H. Rept. 119-715 (с. 14) = Σ Committee Recommended",
              rec == v, rec - v, "тыс. долл.", "З.МО.2027.total.рек − текст", f"{F_QT}: {x['документ']}, с. {x['стр_файла']} файла",
              god="2027", vid="МО всего", komp="все компоненты")
        dd_ = rec - int(next(z for z in ROWS if z["id"] == "З.МО.2027.total")["значение_точно"])
        add("З.МО.2027.рек_разн", "З", "справочно: рекомендация комитета минус запрос", "МО всего", "все компоненты", "2027",
            "рекомендация комитета к запросу", dd_, "тыс. долл.", t_auto(dd_), "З.МО.2027.total.рек − З.МО.2027.total",
            "строки З.МО.2027.*", "")

# ============================================================================= И. Мост от ассигнований к обязательствам
BR_LINES = [("1000", "неиспользованный остаток на начало года (1000)"),
            ("1020", "корректировка остатка на начало года (1020)"),
            ("1070", "неиспользованный остаток, всего (1070)"),
            ("1100", "ассигнование, дискреционное (1100)"),
            ("1120", "передано другим счетам (1120)"),
            ("1121", "получено от других счетов (1121)"),
            ("1160", "дискреционное ассигнование, всего (1160)"),
            ("1200", "обязательное ассигнование (1200)"),
            ("1750", "полномочия за счёт поступлений (возмещений), дискреционные (1750)"),
            ("1800", "полномочия за счёт поступлений (возмещений), обязательные (1800)"),
            ("1930", "бюджетные ресурсы, всего (1930)"),
            ("1940", "истекающий неиспользованный остаток (1940)"),
            ("1941", "неиспользованный остаток на конец года (1941)"),
            ("0799", "прямые обязательства (0799; у резервов и НГ — 0001)"),
            ("0801", "возмездные обязательства (0801)"),
            ("0900", "обязательства, всего (0900)")]
BR_DER = [("пер", "переводы между счетами, нетто (1120 + 1121)", ("1120", "1121"), ()),
          ("ост", "использование остатков прошлых лет: остаток на начало (1070) минус на конец года (1941)", ("1070",), ("1941",)),
          ("возм", "возмещения: полномочия (1750 + 1800) минус возмездные обязательства (0801)", ("1750", "1800"), ("0801",)),
          ("мост", "прямые обязательства минус ассигнование (0799 − 1100)", ("0799",), ("1100",))]
BR_STAT = {"2025": "факт", "2026": "оценка («Приложение», 2026 est.)"}
BR = {}
ACC_BR = [(key, acct, med, vid, komp) for key, acct, med, vid, komp in ACC25]
for key, acct, med, vid, komp in ACC_BR:
    reg = komp == "регулярные"
    aa = f"{acct} / {med}"
    for y in ("2025", "2026"):
        for line, nm in BR_LINES:
            ln = line if (line != "0799" or reg) else "0001"
            v, src = app(acct, "Pr", ln, y)
            note = ""
            if v is None and line == "1750":  # подытог не печатается, если строка одна
                parts = [app(acct, "Pr", l_, y) for l_ in ("1700", "1701")]
                if any(p_[0] is not None for p_ in parts):
                    v = sum(p_[0] or 0 for p_ in parts)
                    src = "; ".join(p_[1] for p_ in parts if p_[0] is not None)
                    note = "подытога 1750 нет — сумма строк 1700 и 1701"
            if v is None:
                v, src, note = 0, f"{F_LINES}: счёт {acct}, {y} — строки {ln} нет", "строки нет (0)"
            if line == "0799" and not reg:
                note = "у счетов резервов и НГ одна программная деятельность 0001 — прямые обязательства"
            BR[(key, y, line)] = v
            add(f"И.{key}.{y}.{line}", "И", nm, vid, komp, y, BR_STAT[y], v, "млн долл.", t_mln_app(v), "значение таблицы",
                src, aa, note)
        x = {ln: BR[(key, y, ln)] for ln, _ in BR_LINES}
        for code, nm, plus, minus in BR_DER:
            v = sum(x[p_] for p_ in plus) - sum(x[m_] for m_ in minus)
            BR[(key, y, code)] = v
            add(f"И.{key}.{y}.{code}", "И", nm, vid, komp, y, BR_STAT[y], v, "млн долл.", t_mln_app(v),
                " + ".join(f"И.{key}.{y}.{p_}" for p_ in plus) + "".join(f" − И.{key}.{y}.{m_}" for m_ in minus),
                f"строки И.{key}.{y}.*", aa)
        # тождества Program and Financing
        for cid, nm, dlt, form in (
                ("1160", "1160 = 1100 + 1120 + 1121", x["1160"] - x["1100"] - x["1120"] - x["1121"], "1160 − 1100 − 1120 − 1121"),
                ("1930", "1930 = 1070 + 1160 + 1200 + 1750 + 1800",
                 x["1930"] - x["1070"] - x["1160"] - x["1200"] - x["1750"] - x["1800"], "1930 − 1070 − 1160 − 1200 − 1750 − 1800"),
                ("0900", "0900 = 1930 + 1940 − 1941 (1940 печатается со знаком минус)", x["0900"] - x["1930"] - x["1940"] + x["1941"],
                 "0900 − 1930 − 1940 + 1941"),
                ("0799", "0900 = 0799 (0001) + 0801", x["0900"] - x["0799"] - x["0801"], "0900 − 0799 − 0801"),
                ("мост", "0799 − 1100 = переводы + обязательное ассигнование + остатки + истекающий остаток + возмещения",
                 BR[(key, y, "мост")] - BR[(key, y, "пер")] - x["1200"] - BR[(key, y, "ост")] - x["1940"] - BR[(key, y, "возм")],
                 "И.мост − И.пер − И.1200 − И.ост − И.1940 − И.возм")):
            check(f"К.И.{key}.{y}.{cid}", f"Program and Financing: {nm}: {acct}, {y}", dlt == 0, dlt, "млн долл.", form,
                  f"строки И.{key}.{y}.*", god=y, vid=vid, komp=komp)
    tri26, tsrc26 = app(med, "Pr", "0900", "2026")
    BR[(key, "2026", "tricare")] = tri26
    add(f"И.{key}.2026.tricare", "И", "начисления TRICARE (обязательства счёта Medicare, 0900)", vid, komp, "2026",
        BR_STAT["2026"], tri26, "млн долл.", t_mln_app(tri26), "значение таблицы", tsrc26, aa)
    BR[(key, "2025", "tricare")] = int(E[(key, "tricare")])
BR_G = {"РЕГ": (["СВ", "ВМС", "МП", "ВВС", "КС"], VID["РЕГ"], "регулярные"),
        "РЕЗ": (["СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"], *VID_RES["РЕЗ"]),
        "МО": (["СВ", "ВМС", "МП", "ВВС", "КС", "СВр", "СВнг", "ВМСр", "МПр", "ВВСр", "ВВСнг"], "МО всего", "все компоненты")}
for gk, (members, vid, komp) in BR_G.items():
    for y in ("2025", "2026"):
        for line, nm in BR_LINES + [(c, n) for c, n, _, _ in BR_DER] + [("tricare", "начисления TRICARE (обязательства "
                                                                          "счетов Medicare, 0900)")]:
            v = sum(BR[(m, y, line)] for m in members)
            BR[(gk, y, line)] = v
            if line == "tricare" and y == "2025":
                continue
            add(f"И.{gk}.{y}.{line}", "И", nm, vid, komp, y, BR_STAT[y], v, "млн долл.",
                t_mln_app(v, abs(v) >= 1000), "сумма счетов", " + ".join(f"И.{m}.{y}.{line}" for m in members), "")
BR_G2 = dict(BR_G)
for s_ in ("СВ", "ВМС", "МП", "ВВС", "КС"):
    BR_G2[s_] = ([s_], VID[s_], "регулярные")
for gk, (members, vid, komp) in BR_G2.items():
    # ДД с начислениями: оценка обязательств 2026 и запрос 2027
    o26 = BR[(gk, "2026", "0799")] + BR[(gk, "2026", "tricare")]
    a26 = BR[(gk, "2026", "1100")] + BR[(gk, "2026", "tricare")]
    if gk in G_REG:
        q27, q26 = VAL[("2027", gk)][("total", "всего")], VAL[("2026", gk)][("total", "всего")]
        qsrc = f"строки А.{gk}.2027.total.всего, А.{gk}.2026.total.всего"
    elif gk == "РЕЗ":
        q27, q26 = RV[("2027", "РЕЗ")][("total",)], RV[("2026", "РЕЗ")][("total",)]
        qsrc = "строки Ж.РЕЗ.2027.total, Ж.РЕЗ.2026.total"
    else:
        q27 = int(next(z for z in ROWS if z["id"] == "З.МО.2027.total")["значение_точно"])
        q26 = int(next(z for z in ROWS if z["id"] == "З.МО.2026.total")["значение_точно"])
        qsrc = "строки З.МО.2027.total, З.МО.2026.total"
    for code, nm, v, st, form, src in (
            ("2026.обяз_ДД", "ДД с начислениями по оценке обязательств 2026 г.: прямые обязательства + TRICARE", D(o26),
             BR_STAT["2026"], f"И.{gk}.2026.0799 + И.{gk}.2026.tricare", f"строки И.{gk}.2026.*"),
            ("2026.ассигн_ДД", "ДД с начислениями по ассигнованию 2026 г. («Приложение»): 1100 + TRICARE", D(a26),
             BR_STAT["2026"], f"И.{gk}.2026.1100 + И.{gk}.2026.tricare", f"строки И.{gk}.2026.*"),
            ("2026.закон_ДД", "ДД с начислениями по закону 2026 г. (JES: раздел I + TRICARE)", dec(q26) / 1000, "закон",
             "итог раздела I + TRICARE по JES / 1000", qsrc),
            ("2027.запрос_ДД", "ДД с начислениями по запросу 2027 г. (раздел I + TRICARE)", dec(q27) / 1000, "запрос",
             "итог раздела I + TRICARE по H. Rept. 119-715 (Budget Request) / 1000", qsrc)):
        add(f"И.{gk}.{code}", "И", nm, vid, komp, code[:4], st, v, "млн долл.", rr(v / 1000, 1) + " млрд долл.", form, src, "")
    for code, nm, base, bnm in (("рост_к_обяз", "рост запроса 2027 г. к оценке обязательств 2026 г. (ДД с начислениями)",
                                 D(o26), "2026.обяз_ДД"),
                                ("рост_к_закону", "рост запроса 2027 г. к закону 2026 г. (ДД с начислениями)", dec(q26) / 1000,
                                 "2026.закон_ДД")):
        pc = (dec(q27) / 1000 / base - 1) * 100
        add(f"И.{gk}.{code}", "И", nm, vid, komp, "2026–2027", "запрос 2027 к " + ("оценке обязательств 2026" if bnm.endswith(
            "обяз_ДД") else "закону 2026"), pc, "%", t_pct(pc, True), f"(И.{gk}.2027.запрос_ДД / И.{gk}.{bnm} − 1) × 100",
            f"строки И.{gk}.2027.запрос_ДД, И.{gk}.{bnm}", "",
            "обязательства 2026 г. включают использование остатков обязательного ассигнования 2025 г. (строка 1200 "
            "«Приложения»), поэтому рост к обязательствам меньше роста к закону" if code == "рост_к_обяз" else "")
    dv = D(o26) - dec(q26) / 1000
    add(f"И.{gk}.2026.обяз_минус_закон", "И", "оценка обязательств 2026 г. минус закон 2026 г. (ДД с начислениями)", vid, komp,
        "2026", "оценка к закону", dv, "млн долл.", ("+" if dv > 0 else "") + r(dv, 0) + " млн долл.",
        f"И.{gk}.2026.обяз_ДД − И.{gk}.2026.закон_ДД", f"строки И.{gk}.2026.*", "",
        "в основном — остатки обязательного ассигнования 2025 г., используемые в 2026 г. (И.*.2026.ост)")

# ============================================================================= К. Контроль (элементы M-1)
AGG = read(F_AGG)
AGGMAP = {e[4]: e[0] for e in ELEM}
AGGMAP.update({"cadets": "cadets", "pcs": "pcs", "other": "other", "total_title_I": "title1", "tricare_accrual": "tricare",
               "total_with_tricare": "total", "less_reimbursables": "reimb", "undistributed": "undist"})
CATMAP = {"офицеры": "оф", "рядовой и сержантский состав": "рс", "всего": "всего"}
n_ok = n_all = 0
bad = []
for x in AGG:
    if x["компонент"] != "регулярные" or x["статус"] not in ("запрос", "закон (Final Bill)"):
        continue
    if x["год"] == "2026" and x["статус"] != "закон (Final Bill)":
        continue
    e = AGGMAP.get(x["код_элемента"])
    if e is None:
        continue
    g = "РЕГ" if x["вид_ВС"].startswith("всего") else x["вид_ВС"]
    cat = CATMAP[x["категория"]]
    if (e, cat) not in VAL[(x["год"], g)]:
        continue
    n_all += 1
    if VAL[(x["год"], g)][(e, cat)] == int(x["значение_тыс_долл"]):
        n_ok += 1
    else:
        bad.append((x["год"], g, e, cat))
check("К.агрегат", f"пересчёт элементов = свод m1_elements_po_vidam_vs.csv ({n_ok} из {n_all} значений)", not bad and n_all > 0,
      len(bad), "значений", "сравнение целых тыс. долл.", F_AGG, "; ".join(map(str, bad[:5])))
for y in YEARS:
    for s, acct, med in REG:
        V = VAL[(y, s)]
        dlt = V[("sum_m1", "всего")] + V[("reimb", "всего")] + V[("undist", "всего")] - V[("title1", "всего")]
        check(f"К.А.{s}.{y}.title1", f"Σ строк M-1 + возмещаемые + корректировка = итог раздела I: {s}, {y}", dlt == 0, dlt,
              "тыс. долл.", "А.sum_m1 + А.reimb + А.undist − А.title1", f"строки А.{s}.{y}.*", god=y, vid=VID[s], komp="регулярные")
        dlt = V[("dd", "всего")] + V[("R", "всего")] - V[("title1", "всего")]
        check(f"К.А.{s}.{y}.состав", f"элементы (подстатьи 1, 2, 4) + R = итог раздела I: {s}, {y}", dlt == 0, dlt, "тыс. долл.",
              "А.dd + А.R − А.title1", f"строки А.{s}.{y}.*", god=y, vid=VID[s], komp="регулярные")
        dlt = V[("title1", "всего")] + V[("tricare", "всего")] - V[("total", "всего")]
        check(f"К.А.{s}.{y}.total", f"итог раздела I + TRICARE = итог с TRICARE (как напечатано): {s}, {y}", dlt == 0, dlt,
              "тыс. долл.", "А.title1 + А.tricare − А.total", f"строки А.{s}.{y}.*", god=y, vid=VID[s], komp="регулярные")
        sh = sum(dec(V[(e[0], "всего")]) for e in ELEM) + sum(dec(V[(c, "всего")]) for c, _ in RITEMS)
        sh = sh / V[("title1", "всего")] * 100 - 100
        check(f"К.А.{s}.{y}.доли", f"Σ долей элементов и R в итоге счёта = 100 %: {s}, {y}", abs(sh) < D("1e-20"), sh, "%",
              "Σ А.*.доля − 100", f"строки А.{s}.{y}.*.доля", god=y, vid=VID[s], komp="регулярные")
        v1100, s1100 = app(acct, "Pr", "1100", y)
        dlt = V[("title1", "всего")] - v1100 * 1000
        check(f"К.А.{s}.{y}.1100", f"итог раздела I = «Приложение», строка 1100 ({y} est.), ±500 тыс. долл.: {s}",
              abs(dlt) <= 500, dlt, "тыс. долл.", "А.title1 − 1100 × 1000", s1100, god=y, vid=VID[s], komp="регулярные")
        vm, sm = app(med, "Pr", "1100", y)
        dlt = V[("tricare", "всего")] - vm * 1000
        check(f"К.А.{s}.{y}.tricare", f"TRICARE (строки 300) = «Приложение», счёт {med}, строка 1100, ±500 тыс. долл.: {s}, {y}",
              abs(dlt) <= 500, dlt, "тыс. долл.", "А.tricare − 1100 × 1000", sm,
              "строки 300 JES за 2026 г. отличаются от «Приложения» (README, «Сверка»)"
              if abs(dlt) > 500 else "", god=y, vid=VID[s], komp="регулярные", known="АН.02" if y == "2026" else "")
    for k, *_ in RES:
        v1100, s1100 = app(RES_ACC[k], "Pr", "1100", y)
        dlt = RV[(y, k)][("title1",)] - v1100 * 1000
        check(f"К.Ж.{k}.{y}.1100", f"итог раздела I = «Приложение», строка 1100, ±500 тыс. долл.: {RES_ACC[k]}, {y}",
              abs(dlt) <= 500, dlt, "тыс. долл.", "Ж.title1 − 1100 × 1000", s1100, god=y, vid=VID_RES[k][0], komp=VID_RES[k][1])
        vm, sm = app(RES_MED[k], "Pr", "1100", y)
        dlt = RV[(y, k)][("tricare",)] - vm * 1000
        check(f"К.Ж.{k}.{y}.tricare", f"TRICARE (строка 300) = «Приложение», счёт {RES_MED[k]}, строка 1100, ±500 тыс. "
              f"долл.: {y}", abs(dlt) <= 500, dlt, "тыс. долл.", "Ж.tricare − 1100 × 1000", sm, god=y, vid=VID_RES[k][0],
              komp=VID_RES[k][1], known="АН.02" if y == "2026" else "")
    for s, acct, med in REG:
        for yy in (y, "2025") if y == "2026" else (y,):
            dlt = ES[(acct, yy, "оф")] + ES[(acct, yy, "рс")] + ES[(acct, yy, "кур")] - ES[(acct, yy, "итог")]
            check(f"К.Б.{s}.{yy}.ES", f"«Приложение»: офицеры + рядовой состав + курсанты = итог вида ВС: {s}, {yy}", dlt == 0, dlt,
                  "чел.", "ES.оф + ES.рс + ES.кур − ES.итог", ESSRC[(acct, yy, "итог")], god=yy, vid=VID[s], komp="регулярные")
for y in YEARS:
    for g, members in G_REG.items():
        if len(members) > 1:
            dlt = VAL[(y, g)][("total", "всего")] - sum(VAL[(y, m)][("total", "всего")] for m in members)
            check(f"К.группа.{g}.{y}", f"группа {VID[g]} = сумма видов ВС (ДД с начислениями), {y}", dlt == 0, dlt, "тыс. долл.",
                  "А.группа.total − Σ А.вид.total", f"строки А.{g}.{y}.total.всего", god=y, vid=VID[g], komp="регулярные")

# ============================================================================= АН. Особенности и несоответствия
AN = [
    ("АН.01", "«Приложение», 2027: строка 0004 СВ = 1992 млн долл. = сумме на переезды в тексте ассигнования; у ВМС, МП, "
              "ВВС, КС строка 0004 — прочерк; питание рядового состава за 2027 г. в программной деятельности отдельно не "
              "показано (включено в 0002)", "data/milpers/README.md, «Особенности…», п. 4; строки Е не используют 2027 г.", ""),
    ("АН.02", "начисления TRICARE 2026: строки 300 JES (округлены до млн долл.) отличаются от «Приложения» у 6 счетов; "
              "итог 12 850 млн против 12 840 млн; поэтому ДД с начислениями МО 2026 = 193 280,3 млн (JES) против 193 270 "
              "(«Приложение»)", "строки З.разн.2026.*", sum_d_intro),
    ("АН.03", "СВ, 2026: начисления TRICARE во вводной части «Приложения» — 3551, в счёте 021-1004 (1100, 0900) — 3552 млн долл.",
     "строки З.разн.2026.tricare.СВ, .счёт", ""),
    ("АН.04", "численность на конец 2026 г. в «Приложении» (оценка, «projected end strength») выше утверждённой законом "
              "(Final Bill JES = утверждено P.L. 119-60) у всех видов ВС; суммы JES 2026 г. рассчитаны на численность "
              "запроса — ДД на 1 чел. в 2026 г. по средней численности «Приложения» занижен, рост 2027/2026 — завышен",
     "строки Б.*.ESразн.2026, Б.*.Nalt.2026", ""),
    ("АН.05", "отчисления в пенсионный фонд в 2027 г. снижаются при росте оклада у всех пяти видов ВС (процент от оклада — "
              "Д.*.rpa_pct); доля в итоге раздела I по пяти видам ВС — с 12,1 до 10,3 %", "строки Д.*.rpa_pct.*, А.РЕГ.20xx.rpa.всего.доля", ""),
    ("АН.06", "у МП и КС нет строки 110 (курсанты); у КС нет строк 120–121 (питание в натуральной форме); строки 121 "
              "(доп. пособие на питание семьям) есть только у ВМС и МП; строка 195 ВМС (Education Benefits) — только в 2026 г.",
     "строки А.*", ""),
    ("АН.07", "«Приложение», вводная часть: в итоге численности регулярных сил вида ВС учтены курсанты военных академий "
              "(СВ, ВМС, ВВС); средняя численность в методике — без курсантов", "строки Б.*.ES.*", ""),
    ("АН.08", "JES (К2), КС, столбец Budget Request: итог с TRICARE 1 577 151 ≠ 1 496 608 + 81 000; в расчётах используется "
              "столбец Final Bill (сходится)", "data/milpers/README.md, раздел M-1, «Особенности…», п. 1", ""),
    ("АН.09", "File B, 2025: распределение по классам 11.6/11.7/12.2 не совпадает с «Приложением» (у СВ класс 11.6 не "
              "используется; ВМС — кассовые расходы на ДД в классе 11.1); итоги счетов совпадают", "строки Е.*.FB.oc*", ""),
    ("АН.10", "средней численности за год (Average Strength) нет ни в «Приложении», ни в докладах Конгресса; численность на "
              "конец 2024 г. в выпуске «Приложения» на 2027 фин. г. отсутствует — ДД на 1 чел. в 2025 г. рассчитан по "
              "численности на конец года (приближение)", "строки Е.*.2025.на1.*", ""),
    ("АН.11", f"H. Rept. 119-715, ВМС, запрос 2027: у рядового состава отношение отчислений в пенсионный фонд (стр. 65) к "
              f"окладу (стр. 60) — {r(AN11['rpa'], 2)} % против {r(AN11['rpa_lo'], 2)}–{r(AN11['rpa_hi'], 2)} % у других "
              f"видов ВС и категорий, отношение взносов на соц. страхование (стр. 105) к окладу — {r(AN11['sst'], 2)} % "
              f"против 7,65 %; оба отношения ниже норматива на {r(AN11['gap_rpa'], 1)} и {r(AN11['gap_sst'], 1)} % — "
              f"оклад стр. 60 больше базы взносов на соц. страхование (стр. 105 / 7,65 %) на {r(AN11['excess'] / 1000, 1)} млн "
              "долл. (особенность запроса; в 2026 г. отношения в норме)",
     "строки Н.пф.2027.*, Н.ВМС.2027.сс_pct.рс, Д.ВМС.rpa_pct.2027.рс", AN11["excess"]),
] + [(f"АН.12", "; ".join(f"«Приложение», вводная часть, Reserve Forces, Defense total, {CAT_RN[c]}, {y}: напечатано "
                          f"{r(pr, 0)}, сумма шести счетов — {r(sm, 0)} (итог Defense total равен сумме категорий шести "
                          f"счетов; в расчёте — сумма счетов)" for y, c, pr, sm, _ in AN12),
      "; ".join(f"{z[4]}; строки К.Ж.МО.{z[0]}.ES.{z[1]}" for z in AN12), "") for _ in AN12[:1]]
for id_, text, src, val in AN:
    add(id_, "АН", text, "—", "—", "", "", val if val != "" else "", "тыс. долл." if val != "" else "",
        (r(dec(val) / 1000, 1) + " млн долл.") if val != "" else "", "", src)

# ============================================================================= пометки показателей ред. 1, изменённых моделью ред. 1.1
for x in ROWS:
    p_ = x["id"].split(".")
    nt = ""
    if p_[0] == "Г" and len(p_) == 5 and p_[3] in ("k_отч", "Σk"):
        y_ = p_[2]
        nt = (NOTE_M1 + (f"Г.{p_[1]}.{y_}.k_отч_м11.{p_[4]}" if p_[3] == "k_отч" else f"Г.{p_[1]}.{y_}.Σk_м11.{p_[4]}") +
              " (без TRICARE) и τ — Г.{0}.{1}.τ.{2}".format(p_[1], "<год>" if y_ == "изм" else y_, p_[4]))
    elif p_[0] == "Г" and len(p_) == 5 and p_[3] == "d" and p_[2] != "изм":
        nt = f"в ред. 1.1 d = b(1 + Σk_м11) + τ — значение то же (К.модель11.{p_[1]}.{p_[2]}.{p_[4]})"
    elif p_[0] == "Г" and len(p_) == 4 and p_[3] == "R":
        nt = NOTE_M1 + f"Г.{p_[1]}.{p_[2]}.R_м11 (без корректировок Конгресса) и Г.{p_[1]}.{p_[2]}.K"
    elif p_[0] == "Д" and len(p_) >= 4 and p_[2] in ("Δd", "ΔA"):
        nt = NOTE_M1 + f"Д.{p_[1]}.м11.{p_[2]}.* (k_отч без TRICARE, Δτ отдельно)"
    elif p_[0] == "Д" and len(p_) >= 4 and p_[2] == "безR" and p_[3] == "dR":
        nt = NOTE_M1 + f"Д.{p_[1]}.м11.dR (без корректировок Конгресса) и Д.{p_[1]}.м11.dK"
    if nt:
        x["примечание"] = (x["примечание"] + "; " if x["примечание"] else "") + nt

# ============================================================================= запись
COLS =["id", "раздел", "показатель", "вид_ВС", "компонент", "год", "статус_года", "значение_точно", "единица",
        "для_текста", "формула", "источник", "счета", "примечание"]
with open(ROOT / OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(ROWS)
n_bad = [c for c in CHECKS if not c[1] and not c[2]]
n_known = [c for c in CHECKS if not c[1] and c[2]]
print(f"строк: {len(ROWS)}; проверок: {len(CHECKS)}, выполнено: {len(CHECKS) - len(n_bad) - len(n_known)}, "
      f"расхождения источников (объяснены): {len(n_known)}, не выполнено: {len(n_bad)} -> {OUT}")
for c in n_known:
    print("  расхождение источников:", c[0])
for c in n_bad:
    x = next(z for z in ROWS if z["id"] == c[0])
    print("  НЕ ВЫПОЛНЕНО:", c[0], x["показатель"][:90], x["значение_точно"], x["примечание"][:80])
