# Реестр первоисточников

Страницы указаны по файлам выпусков на 2027 фин. г. (страница файла PDF; печатная —
в скобках, если отличается). Файлы не хранятся в репозитории, если крупнее 50 МБ —
скачиваются по URL (см. `sources/README.md`).

| № | Документ | URL | Что содержит | Ключевые места |
|:--:|:--|:--|:--|:--|
| 1 | Operation and Maintenance Overview, FY 2027 Budget Estimates (обзорный том, выпуски на 2019–2027 фин. гг.) | https://comptroller.war.gov/Budget-Materials/ | раздел Civilian Personnel; сводные формы OP-8 по МО (факт, оценка, запрос); раздел Reserve Forces | с. 85–90 — численность по видам ВС, видам найма и категориям ассигнований (с. 86 — таблица DoD Civilians by Organization, Type of Hire, and Appropriation); с. 127–129 (122–124) — OP-8 за 2025/2026/2027 фин. гг. (строки T1–T5, столбцы a–p); с. 18–25 — Reserve Forces (ассигнования, Civilian Personnel, Technicians) |
| 2 | National Defense Budget Estimates for FY 2027 | https://comptroller.war.gov/Budget-Materials/ | табл. 5-1 (CPI-W), 5-2 (повышение 2027 г.), 5-12 (повышения с 1945 г.), 5-13 (дефляторы оплаты гражданского персонала), 6-1 (TOA по разделам), 6-2 (TOA по категориям: Military Pay, Retired Pay Accrual), 6-14 (Total Civilian Pay), 7-5 (численность) | 6-1: с. 88–95 (TOA 2025 фин. г. — 887 131 млн долл.); 7-5: с. 290 (2025 фин. г.: военнослужащие 1390, гражданский персонал 804, всего 2194 тыс.); примечания о сопоставимости рядов — с. 300 |
| 3 | OMB Circular No. A-11 (2025) | https://www.whitehouse.gov/wp-content/uploads/2025/08/a11.pdf | разд. 83 — классы расходов (Exhibit 83A), разд. 85 — FTE (85.2), оплачиваемые часы (85.5: 2088 ч), Average Strength (85.9) | |
| 4 | Budget of the U.S. Government, FY 2027, Appendix — Department of War | https://www.govinfo.gov/content/pkg/BUDGET-2027-APP/pdf/BUDGET-2027-APP-2-19.pdf (гранула главы; локально `sources/omb/BUDGET-2027-APP-2-19_Department_of_War.pdf`, 108 с., SHA-256 678d2faa…9815) | по каждому счёту: Object Classification (факт 2025, оценка 2026, запрос 2027), Employment Summary (строки 1001, 2001, 3001); извлечено в `data/appendix/` | печатная страница = страница файла + 234; оборотные фонды — с. 90–97 файла (324–331); «БП и МТО» резервных компонентов — с. 23–28 (257–262); «БП и МТО» СВ — с. 14 (248) |
| 5 | Historical Tables, FY 2027, Table 16.1 | https://www.whitehouse.gov/omb/information-resources/budget/historical-tables/ | среднегодовая численность гражданских служащих исполнительной власти, столбец Department of Defense, 1981–2027 фин. гг. | файл hist16z1 (xlsx) |
| 6 | USAspending.gov — Account Breakdown by Program Activity & Object Class (File B), агентство 097 | https://www.usaspending.gov/download_center/custom_account_data | обязательства и кассовые расходы по счетам, программной деятельности, классам; признак прямого/возмездного финансирования | выгрузка FY2025 P01–P12 (21.10.2026); столбец obligations_incurred |
| 7 | FY 2027 Budget Estimates: O&M Army Vol. I; O&M Air Force Vol. I; O&M Defense-Wide Vol. I–II; Defense Health Program; Working Capital Funds (Army, Air Force, Defense-Wide, DeCA); Revolving Funds | comptroller.war.gov; asafm.army.mil; saffm.hq.af.mil | формы OP-8, OP-32, OP-5, PB-31R/D/Q, Fund-2, Fund-14 | книга оборотного фонда ВМС — не получена (сайт отклонял загрузку) |
| 8 | United States Code: T.5 §§ 3523, 5301, 5303, 5304, 5332, 5343, 8423, 8906, 9902; T.10 §§ 129a, 2208, 10216; T.31 § 1102; T.32 § 709 | https://uscode.house.gov/; https://www.govinfo.gov/app/collection/uscode | правовая база | T.32 § 709 — USCODE-2023-title32-chap7-sec709.pdf (govinfo) |
| 9 | DoD 7000.14-R, FMR Vol. 2A | https://comptroller.war.gov/FMR/ | формы бюджетных обоснований (OP-8 и др.) | |
| 10 | Отчёты GAO о гражданском персонале МО (1995–2026): GAO/GGD-95-54, GAO/NSIAD-96-46, GAO/NSIAD-96-143BR, GAO/GGD-96-62, GAO/T-GGD-96-124, GAO/NSIAD-97-151, GAO/NSIAD-98-100, GAO/NSIAD-99-87, GAO-03-472, GAO-03-1046, GAO-05-785, GAO-12-319, GAO-13-470, GAO-14-177R, GAO-15-10, GAO-26-108100 | https://www.gao.gov/; https://files.gao.gov/ | причины изменений численности (сокращения 1990-х гг., BRAC, VSIP, A-76, замещение подрядчиков, секвестр, 2025 г.) | хронология фактов H01–H56 с цитатами составлялась в проекте (утрачена при пересоздании среды — восстанавливать по отчётам) |
| 11 | Executive Order 14210 (90 FR 9669); Presidential Memoranda «Hiring Freeze» (82 FR 8493; FR Doc. 2025-01905); OMB M-17-22 | https://www.govinfo.gov/app/collection/fr | меры 2017 и 2025 гг. | |
| 12 | Alternative Plans for Pay Increases: DCPD-202400737 (30.08.2024); H. Doc. 119-87 (2025); H. Doc. 119-189 (26.08.2026); EO 14113, 14132, 14368 (Adjustments of Certain Rates of Pay) | https://www.govinfo.gov/ | повышение окладов 2025 (1,7 + 0,3 %), 2026 (1,0 %), 2027 (0 %) | |
| 13 | United Nations Report on Military Expenditures, USA, FY 2015; Defence Expenditure of NATO Countries (2014–2025) | https://milex-reporting.unoda.org/en/states/USA/2015; https://www.nato.int/ | строки «Гражданский персонал» (ООН 1.4; НАТО 1.2) | |
| 14 | P.L. 119-75 (Consolidated Appropriations Act, 2026), P.L. 119-60 (NDAA FY 2026), P.L. 119-37 (Continuing Appropriations…, 2026) | https://www.govinfo.gov/app/collection/plaw | разделы бюджета МО; численность военнослужащих на конец года (ст. 401); приостановка сокращений штатов | |

## Доступность из облачной среды и адреса книг на 2027 фин. г. (проверено 03.12.2026)

Сайты МО и видов ВС блокируют автоматическую загрузку на стороне сайта (защита Akamai /
брандмауэр), обходить её нельзя — книги скачиваются автором в браузере и загружаются в сеанс.

| Сайт | Состояние | Книги и адреса |
|:--|:--|:--|
| comptroller.war.gov | 403 Access Denied (Akamai) | O&M Overview; O&M Defense-Wide Vol. I, Vol. II (Data Book — формы OP-8 агентств); Defense Health Program Vol. I; Defense-Wide Working Capital Fund — раздел Budget Materials, FY 2027 |
| asafm.army.mil | 403 Access Denied | O&M Army Vol. I; O&M Army Reserve Vol. I; O&M Army National Guard Vol. I; Army Working Capital Fund |
| secnav.navy.mil | брандмауэр «Request Rejected» (ответ 200 с HTML-заглушкой) | https://www.secnav.navy.mil/fmc/fmb/Documents/27pres/OMN_Book.pdf; .../27pres/OMN_Vol2_Book.pdf (Data Book, вероятно с OP-8); .../27pres/OMNR_Book.pdf; по образцу прежних лет — .../27pres/OMMC_Book.pdf, .../27pres/OMMCR_Book.pdf, .../27pres/NWCF_Book.pdf; страница выпуска https://www.secnav.navy.mil/fmc/fmb/Pages/Fiscal-Year-2027.aspx |
| af.mil | 403 Access Denied (Akamai) | https://www.af.mil/Portals/1/documents/Secretariat%20of%20the%20AF/SAF-FM/Budget%20-%202027/Budget%20docs/FY27%20Air%20Force%20%20Working%20Capital%20Fund.pdf (каталог Budget - 2027/Budget docs) |
| saffm.hq.af.mil | ошибка TLS / 503 | книги O&M Air Force Vol. I, O&M Space Force Vol. I, O&M Air Force Reserve, O&M Air National Guard — имена файлов на 2027 фин. г. не найдены; образец прошлого выпуска: https://www.saffm.hq.af.mil/Portals/84/documents/FY26/FY26%20Space%20Force%20Operations%20and%20Maintenance%20Vol%20I.pdf |
| govinfo.gov, whitehouse.gov | доступны | «Приложение к бюджету», «Исторические таблицы», циркуляр A-11 |
| api.usaspending.gov | доступен | File B, данные об исполнении бюджета |
