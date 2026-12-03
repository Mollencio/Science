# Формы OP-8 «Расходы на гражданский персонал» (Civilian Personnel Costs)

| Файл | Содержание | Источник |
|:--|:--|:--|
| `dod_summary_fy2025.csv` | сводная форма OP-8 по МО, 2025 фин. г. (факт): строки T1, T1a–T1f, T2, T3 — все столбцы a–p; T4, выплаты бывшим служащим (O.C. 13), T5 — итоги; T1 — прямое (D) и возмездное (R) финансирование | Operation and Maintenance Overview, FY 2027 Budget Estimates, с. 127 файла (с. 122 тома); значения перенесены со снимков страниц формы, проверены тождествами `tools/op8_check.py` |
| `fte_by_component_fy2025.csv` | среднегодовая численность гражданского персонала МО, 2025 фин. г., по видам ВС, категориям ассигнований и видам найма | там же, раздел Civilian Personnel, таблица DoD Civilians by Organization, Type of Hire, and Appropriation, с. 86 |

Единицы: численность — чел.; суммы (d–k) — тыс. долл.; средние на 1 FTE (l–n) — долл.;
o, p — % оклада. Столбцы: a — на начало года; b — на конец года; c — FTEs; d — оклады;
e — сверхурочные; f — праздничные; g — прочие выплаты класса 11; h = e + f + g; i = d + h;
j — социальные выплаты (классы 12, 13); k = i + j; l = d / c; m = i / c; n = k / c;
o = h / d; p = j / d.

Пробелы в строках T4, BFP, T5 — значения, не перенесённые в проект; их извлекает
агент `data-extractor` при следующем обращении к документу. Формы OP-8 видов ВС и
организаций добавляются сюда файлами `components_fy<год>.csv` в том же формате
(столбец `org`: Army / OMA, Navy / OMN, Air Force / OMAF, Defense-Wide / DLA и т. д.).

Шаблон для форм организаций — `components_template.csv` (столбцы как у сводной формы плюс
`service` — Army / Navy / Air Force / Defense-Wide, `appropriation` — OMA, OMAR, OMNG, OMN,
OMMC, OMNR, OMMCR, OMAF, OMSF, OMAFR, OMANG, OMDW, DHP, WCF и т. п.). Файлы по видам ВС:
`components_fy2025_<service>.csv`; объединение и сверка со сводной формой —
`tools/op8_check.py rollup`.

