"""Рабочий пример методики финансирования (разд. 9.4–9.6 docs/methodology/metodika_finansirovaniya_v1.md).

Запуск: python3 -I tools/metodika_fin_primer.py  → data/reconciliation/metodika_fin_primer_fy2025.csv
Входные данные:
  - data/op8/dod_summary_fy2025.csv, строка T1 (граждане США прямого найма), Total — 2025 фин. г. (факт);
  - форма OP-8 по МО за 2017 фин. г. (выпуск обзорного тома на 2019 фин. г.), строка T1 — значения из
    tools/civcalc.py demo (там же источник);
  - численность граждан США по запросу/оценке (форма OP-8 выпуска на 2027 фин. г., с. 128–129 файла;
    docs/knowledge_base_v1.1.md, табл. 3.4 и 8.3): 2026 — 716,6 тыс., 2027 — 726,8 тыс.; ассигнования
    по форме OP-8: 2026 — 110,0, 2027 — 113,5 млрд долл.;
  - повышения окладов с 1 января: 2025 — 2,0 %, 2026 — 1,0 %, 2027 — 0,0 % (табл. 5-12 и 5-2
    «Национальных оценок оборонного бюджета на 2027 фин. г.»; база знаний, табл. 8.1);
  - CPI-W (2027 фин. г. = 100): 2017 — 72,40, 2025 — 95,37 (табл. 5-1; база знаний, табл. 5.x).
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from civcalc import r, cost_per_person, factor_analysis, real_index, fiscal_year_raise, forecast  # noqa: E402

OP8 = os.path.join(ROOT, "data", "op8", "dod_summary_fy2025.csv")
OUT = os.path.join(ROOT, "data", "reconciliation", "metodika_fin_primer_fy2025.csv")

t1 = next(x for x in csv.DictReader(open(OP8, encoding="utf-8")) if x["row"] == "T1" and x["funding"] == "T")
y2025 = dict(basic=float(t1["d_basic"]), variables=float(t1["h_variables"]), benefits=float(t1["j_benefits"]),
             fte_n=float(t1["c_fte"]))
y2017 = dict(basic=55588852, variables=3714906, benefits=20096008, fte_n=712288)  # civcalc demo, OP-8 FY2019 issue
c25, c17 = cost_per_person(**y2025), cost_per_person(**y2017)
fa = factor_analysis(y2017["fte_n"], c17["c"], y2025["fte_n"], c25["c"])
real = real_index(fa["A0"], fa["A1"], 72.40, 95.37)

g26 = fiscal_year_raise(1.0, 2.0)  # 2026 фин. г.
g27 = fiscal_year_raise(0.0, 1.0)  # 2027 фин. г.
n26, n27 = 716.6e3, 726.8e3
a26 = forecast(n26, c25["c"], g26)                     # тыс. долл.
a27 = forecast(n27, c25["c"] * (1 + g26 / 100), g27)
SRC25 = f"{os.path.relpath(OP8, ROOT)}, row=T1, funding=T (форма OP-8, с. {t1['file_page']} файла)"

rows = [
    ("P1", "средний оклад o, тыс. долл.", "d / c", c25["o"], r(c25["o"]), SRC25),
    ("P2", "k_пер", "h / d", c25["k_var"], r(c25["k_var"], 3), SRC25),
    ("P3", "k_соц", "j / d", c25["k_ben"], r(c25["k_ben"], 3), SRC25),
    ("P4", "стоимость содержания c, тыс. долл.", "o (1 + k_пер + k_соц)", c25["c"], r(c25["c"]), SRC25),
    ("P5", "ассигнования A = N c, млрд долл.", "c_fte × c", y2025["fte_n"] * c25["c"] / 1e6,
     r(y2025["fte_n"] * c25["c"] / 1e6), SRC25 + "; = столбец k"),
    ("P6", "A 2017, млрд долл.", "N0 c0", fa["A0"] / 1e6, r(fa["A0"] / 1e6), "tools/civcalc.py demo (OP-8, 2017 фин. г.)"),
    ("P7", "c 2017, тыс. долл.", "o (1 + k_пер + k_соц)", c17["c"], r(c17["c"]), "tools/civcalc.py demo"),
    ("P8", "прирост ΔA 2017–2025, млрд долл.", "A1 − A0", fa["dA"] / 1e6, r(fa["dA"] / 1e6), "формула (7)"),
    ("P9", "прирост ΔA, %", "ΔA / A0", fa["dA_pct"], r(fa["dA_pct"]), "формула (7)"),
    ("P10", "ΔA_N, млрд долл.", "(N1 − N0) c0", fa["dA_N"] / 1e6, r(fa["dA_N"] / 1e6), "формула (7)"),
    ("P11", "доля ΔA_N, %", "ΔA_N / ΔA", fa["share_N"], r(fa["share_N"]), "формула (7)"),
    ("P12", "ΔA_c, млрд долл.", "N1 (c1 − c0)", fa["dA_c"] / 1e6, r(fa["dA_c"] / 1e6), "формула (7)"),
    ("P13", "доля ΔA_c, %", "ΔA_c / ΔA", fa["share_c"], r(fa["share_c"]), "формула (7)"),
    ("P14", "прирост N 2017–2025, %", "N1 / N0 − 1", (y2025["fte_n"] / y2017["fte_n"] - 1) * 100,
     r((y2025["fte_n"] / y2017["fte_n"] - 1) * 100), "OP-8"),
    ("P15", "прирост c 2017–2025, %", "c1 / c0 − 1", (c25["c"] / c17["c"] - 1) * 100, r((c25["c"] / c17["c"] - 1) * 100), "OP-8"),
    ("P16", "реальный прирост A 2017–2025, %", "(A1/A0)/(P1/P0) − 1; CPI-W 72,40 → 95,37", real, r(real), "формула (9)"),
    ("P17", "g 2026 фин. г., %", "0,25 × 2,0 + 0,75 × 1,0", g26, r(g26, 2), "формула (10)"),
    ("P18", "g 2027 фин. г., %", "0,25 × 1,0 + 0,75 × 0,0", g27, r(g27, 2), "формула (10)"),
    ("P19", "оценка A 2026, млрд долл.", "716,6 тыс. × c_2025 × (1 + g_2026)", a26 / 1e6, r(a26 / 1e6),
     "формула (10), Δk = 0; ср. форма OP-8: 110,0"),
    ("P20", "оценка A 2027, млрд долл.", "726,8 тыс. × c_2025 × (1 + g_2026) × (1 + g_2027)", a27 / 1e6, r(a27 / 1e6),
     "формула (10), Δk = 0; ср. форма OP-8 (запрос): 113,5"),
    ("P21", "отклонение оценки 2027 от запроса, %", "P20 / 113,5 − 1", (a27 / 1e6 / 113.5 - 1) * 100,
     r((a27 / 1e6 / 113.5 - 1) * 100), "запрос — форма OP-8, база знаний, табл. 8.3"),
]
# Разложение разницы стоимости содержания: оценка по формуле (10) против формы OP-8 (оценка 2026, запрос 2027).
# Значения формы OP-8 на 2026/2027 фин. гг. — округлённые, база знаний v1.1, табл. 8.3 (o, k_пер, k_соц).
OP8_PLAN = {"2026": (105.7, 0.063, 0.389, 1 + g26 / 100), "2027": (107.4, 0.072, 0.382, (1 + g26 / 100) * (1 + g27 / 100))}
SRC_PLAN = "docs/knowledge_base_v1.1.md, табл. 8.3 (округлённые o, k_пер, k_соц формы OP-8)"
n = 22
for yr, (o_p, kp_p, ks_p, mult) in OP8_PLAN.items():
    o_e = c25["o"] * mult
    c_e, c_p = o_e * (1 + c25["k_var"] + c25["k_ben"]), o_p * (1 + kp_p + ks_p)
    parts = [("оклад", (o_e - o_p) * (1 + kp_p + ks_p)), ("переменные выплаты", o_e * (c25["k_var"] - kp_p)),
             ("социальные выплаты", o_e * (c25["k_ben"] - ks_p))]
    rows.append((f"P{n}", f"разница c: оценка {yr} против формы OP-8, тыс. долл.", "c_оц − c_OP-8", c_e - c_p, r(c_e - c_p), SRC_PLAN))
    n += 1
    for name, v in parts:
        rows.append((f"P{n}", f"  в т. ч. {name}, доля, %", "вклад / разница c", v / (c_e - c_p) * 100,
                     r(v / (c_e - c_p) * 100), "разложение по факторам: Δo(1 + k_пер,OP-8 + k_соц,OP-8) + o_оц Δk_пер + o_оц Δk_соц"))
        n += 1

# Разложение превышения прямых обязательств File B над формой OP-8 (T1 D): охват и вид финансирования
F_VS = os.path.join(ROOT, "data", "reconciliation", "fileb_vs_appendix_op8_fy2025_v1.1.csv")
VS = {x["id"]: x for x in csv.DictReader(open(F_VS, encoding="utf-8"))}
SUMM = {(x["row"], x["funding"]): x for x in csv.DictReader(open(OP8, encoding="utf-8"))}
t1d = float(SUMM[("T1", "D")]["k_comp_benefits"]) / 1e3          # млн долл.
t2 = float(SUMM[("T2", "T")]["k_comp_benefits"]) / 1e3
c118 = float(VS["B0.cls.11.8"]["A_значение"])
deca = float(VS["B2.acc.097-4930.004"]["A_значение"])
rows.append((f"P{n}", "превышение File B D над T1 D за счёт охвата (верхняя граница), п. п.",
             "(k(T2) + класс 11.8) / k(T1, D) × 100", (t2 + c118) / t1d * 100, r((t2 + c118) / t1d * 100),
             f"{os.path.relpath(OP8, ROOT)} (T2, T1 D); {os.path.relpath(F_VS, ROOT)}, B0.cls.11.8"))
n += 1
rows.append((f"P{n}", "то же за счёт прямых обязательств Агентства продовольственных магазинов, п. п.",
             "A^D(097-4930.004) / k(T1, D) × 100", deca / t1d * 100, r(deca / t1d * 100),
             f"{os.path.relpath(F_VS, ROOT)}, B2.acc.097-4930.004; {os.path.relpath(OP8, ROOT)} (T1 D)"))
n += 1

with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "показатель", "формула", "значение_точно", "значение_для_текста", "источник"])
    for row in rows:
        w.writerow([row[0], row[1], row[2], f"{row[3]:.6f}", row[4], row[5]])
for row in rows:
    print(f"{row[0]:4} {row[1]:42} {row[4]}")
print("Записано:", os.path.relpath(OUT, ROOT))
