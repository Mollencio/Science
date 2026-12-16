#!/usr/bin/env python3
"""Наборы данных для расчёта ДД военнослужащих, ред. 1.1 (чтобы расчёт не зависел от PDF и xlsx первоисточников).

Пишет:
  data/milpers/povyshenie_oklada_fy2026_2027.csv — повышение базового оклада военнослужащих:
      с 1 января 2026 г. — 3,8 % (JES к P.L. 119-75, с. 23; цитата из набора m1_text_quotes_hrpt_jes.csv);
      с 1 января 2027 г. (запрос) — 7 / 6 / 5 % по группам разрядов («Приложение к бюджету США на 2027 фин. г.», с. 235;
      из набора appendix_fy2027_milpers_intro.csv; подтверждение — H. Rept. 119-715, с. 6);
      в среднем по ВС — 6,2 % (CRS Insight IN12706, с. 2, Table 1, примечание a; извлекается из текстового слоя PDF).
  data/milpers/ap_fy2027_t5-2_military_fte.csv — «Аналитические перспективы» к бюджету на 2027 фин. г., гл. 5,
      табл. 5-2 «Total Federal Employment» (среднегодовая численность, FTE): строки военнослужащих (Executive Branch
      Uniformed Military) за 2025 (факт), 2026 и 2027 (оценки) и текст примечания 2 (охват: активированные
      резервисты включены, постоянный состав резервов (AGR), оплачиваемый из ассигнований резервов, не включён).

Запуск: python3 -I tools/dd_nabory_v11.py  (нужны sources/milpers/CRS_IN12706_…pdf и
        sources/milpers/OMB_Analytical_Perspectives_FY2027_Ch5_Tables5-1_5-3.xlsx)
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F_QT = ROOT / "data/milpers/m1_text_quotes_hrpt_jes.csv"
F_INTRO = ROOT / "data/milpers/appendix_fy2027_milpers_intro.csv"
F_CRS = ROOT / "sources/milpers/CRS_IN12706_v1_FY2027_NDAA_Military_Basic_Pay_Raise_2026-07-14.pdf"
F_AP = ROOT / "sources/milpers/OMB_Analytical_Perspectives_FY2027_Ch5_Tables5-1_5-3.xlsx"
OUT_RAISE = ROOT / "data/milpers/povyshenie_oklada_fy2026_2027.csv"
OUT_AP = ROOT / "data/milpers/ap_fy2027_t5-2_military_fte.csv"


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------------------- повышение окладов
RAISE_COLS = ["id", "показатель", "дата_вступления", "категория", "значение_pct", "статус", "документ", "файл", "стр_файла",
              "стр_печатная", "цитата", "как_извлечено", "примечание"]
rows = []
for x in read(F_QT):
    m = re.search(r"(\d+\.\d+) percent pay raise", x["цитата"])
    if m and "2026" in x["цитата"]:
        rows.append({"id": "повыш.2026.все", "показатель": "повышение базового оклада военнослужащих",
                     "дата_вступления": "2026-01-01", "категория": "все военнослужащие", "значение_pct": m.group(1),
                     "статус": "закон (P.L. 119-75)", "документ": x["документ"],
                     "файл": "sources/milpers/JES_DivA_DoD_Appropriations_Act_2026_PL119-75.pdf",
                     "стр_файла": x["стр_файла"], "стр_печатная": x["стр_печатная"], "цитата": x["цитата"],
                     "как_извлечено": f"из набора {F_QT.relative_to(ROOT)} (OCR-текст JES), регулярное выражение «N.N percent pay raise»",
                     "примечание": "повышение запрошено в бюджете на 2026 фин. г. и профинансировано законом"})
hr = next((x for x in read(F_QT) if "effective January 1, 2027" in x["цитата"]), None)
for x in read(F_INTRO):
    if x["table"] == "text" and x["group"].startswith("pay_raise_"):
        cat = {"pay_raise_E5_below": "E-5 и ниже", "pay_raise_E6_O3": "E-6 — O-3", "pay_raise_O4_above": "O-4 и выше"}[x["group"]]
        rows.append({"id": "повыш.2027." + x["group"][10:], "показатель": "повышение базового оклада военнослужащих (запрос)",
                     "дата_вступления": "2027-01-01", "категория": cat, "значение_pct": x["value"], "статус": "запрос",
                     "документ": "«Приложение к бюджету США на 2027 фин. г.», Department of War, Military Personnel, вводная часть",
                     "файл": x["file"], "стр_файла": x["page"], "стр_печатная": x["printed_page"],
                     "цитата": x["note"].replace("цитата: ", "").strip("«»"),
                     "как_извлечено": f"из набора {F_INTRO.relative_to(ROOT)} (group = {x['group']})",
                     "примечание": ("дата 1 января 2027 г. и те же проценты — H. Rept. 119-715, с. "
                                    f"{hr['стр_печатная']} ({hr['стр_файла']} файла)" if hr else "")})
import pdfplumber  # noqa: E402

with pdfplumber.open(F_CRS) as pdf:
    found = None
    for i, pg in enumerate(pdf.pages, 1):
        t = pg.extract_text() or ""
        m = re.search(r"a\. Proposal averages\s+(\d+\.\d+)%[^\n]*", t)
        if m:
            found = (m.group(1), i, m.group(0))
            break
if found is None:
    raise SystemExit("CRS IN12706: фраза «Proposal averages …%» не найдена")
rows.append({"id": "повыш.2027.средн", "показатель": "повышение базового оклада военнослужащих (запрос), в среднем по ВС",
             "дата_вступления": "2027-01-01", "категория": "в среднем (across the force)", "значение_pct": found[0],
             "статус": "запрос", "документ": "Congressional Research Service. FY2027 NDAA: Military Basic Pay Raise Proposal "
             "(CRS Insight IN12706, 14.07.2026), Table 1, примечание a", "файл": str(F_CRS.relative_to(ROOT)),
             "стр_файла": str(found[1]), "стр_печатная": str(found[1]), "цитата": found[2],
             "как_извлечено": "текстовый слой PDF (pdfplumber), регулярное выражение «a. Proposal averages N.N%»",
             "примечание": "CRS ссылается на обзор бюджета МО (DOD Budget Overview); в «Приложении» среднее не приводится"})
with open(OUT_RAISE, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=RAISE_COLS)
    w.writeheader()
    w.writerows(rows)

# ----------------------------------------------------------------------------- «Аналитические перспективы», табл. 5-2
from openpyxl import load_workbook  # noqa: E402

wb = load_workbook(F_AP, data_only=True)
ws = wb["Table 5-2"]
hdr = {c.column: str(c.value) for c in ws[4] if c.value is not None}
stat = {c.column: str(c.value) for c in ws[5] if c.value is not None}
AP_COLS = ["строка", "показатель", "год", "статус", "значение_чел", "лист", "ячейка", "файл", "таблица", "примечание"]
out = []
in_mil = False
note2 = None
for r in range(1, ws.max_row + 1):
    a = ws.cell(r, 1).value
    if a is None:
        continue
    s = str(a).strip()
    if s.startswith("Executive Branch Uniformed Military"):
        in_mil = True
        continue
    if re.match(r"^2Includes", s):
        note2 = (r, re.sub(r"\s+", " ", s + " " + str(ws.cell(r + 1, 1).value or "")).strip())
    if in_mil:
        for col in (2, 3, 4):
            v = ws.cell(r, col).value
            if isinstance(v, (int, float)):
                out.append({"строка": s, "показатель": re.sub(r"\d+$", "", s).strip(), "год": hdr[col],
                            "статус": {"Actual": "факт", "Estimate": "оценка"}.get(stat.get(col, ""), stat.get(col, "")),
                            "значение_чел": int(v), "лист": ws.title, "ячейка": ws.cell(r, col).coordinate,
                            "файл": str(F_AP.relative_to(ROOT)), "таблица": "Table 5-2. Total Federal Employment "
                            "(As measured by Full-Time Equivalents)", "примечание": ""})
        if s.startswith("Subtotal, Uniformed Military"):
            in_mil = False
if note2 is None:
    raise SystemExit("табл. 5-2: примечание 2 не найдено")
for x in out:
    if x["показатель"].startswith("Department of War"):
        x["примечание"] = f"примечание 2 (ячейки A{note2[0]}–A{note2[0] + 1}): «{note2[1]}»"
out.append({"строка": "примечание 2", "показатель": "текст примечания 2 к строке Department of War", "год": "",
            "статус": "", "значение_чел": "", "лист": ws.title, "ячейка": f"A{note2[0]}:A{note2[0] + 1}",
            "файл": str(F_AP.relative_to(ROOT)), "таблица": "Table 5-2", "примечание": note2[1]})
with open(OUT_AP, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=AP_COLS)
    w.writeheader()
    w.writerows(out)
print(f"{OUT_RAISE.relative_to(ROOT)}: {len(rows)} строк; {OUT_AP.relative_to(ROOT)}: {len(out)} строк")
