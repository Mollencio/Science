#!/usr/bin/env python3
"""Сводная (презентационная) таблица по гражданским служащим МО США по видам ВС.

Читает расчётную таблицу `data/reconciliation/po_vidam_vs_fy2025.csv` (tools/po_vidam_vs.py)
и, если есть, численность военнослужащих на конец года по видам ВС
(`data/milpers/voennosl_po_vidam_vs_fy2025.csv`: столбцы вид_ВС, год, значение, источник).
Пишет:
  - markdown-таблицу для методики: data/reconciliation/svodnaya_tablica_gs_vs_fy2025.md;
  - книгу Excel для ежегодного заполнения: docs/methodology/svodnaya_tablica_gs_po_vidam_vs.xlsx
    (листы «2025 фин. г.» — значения, «Шаблон» — пустая форма, «Адреса» — места показателей).

Запуск: python3 -I tools/svodnaya_tablica_gs_vs.py
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALC = os.path.join(ROOT, 'data/reconciliation/po_vidam_vs_fy2025.csv')
MIL = os.path.join(ROOT, 'data/milpers/voennosl_po_vidam_vs_fy2025.csv')
OUT_MD = os.path.join(ROOT, 'data/reconciliation/svodnaya_tablica_gs_vs_fy2025.md')
OUT_XLSX = os.path.join(ROOT, 'docs/methodology/svodnaya_tablica_gs_po_vidam_vs.xlsx')

SERV = ['СВ', 'ВМС', 'МП', 'ВВС', 'КС', 'ОМО', 'МО']
HEAD = ['СВ', 'ВМС', 'в т. ч. МП', 'ВВС', 'в т. ч. КС', 'ОМО', 'МО, всего']
NB = ' '

calc = {}
with open(CALC, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        v = r['значение_точно'].strip()
        calc[r['id']] = float(v) if v not in ('', 'nan') else None

mil = {}
if os.path.exists(MIL):
    with open(MIL, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['год'] == '2025' and r['значение'].strip():
                mil[r['вид_ВС']] = float(r['значение'])


def g(key):
    return calc.get(key)


def by_s(tmpl, scale=1.0, skip=()):
    out = {}
    for s in SERV:
        if s in skip:
            out[s] = None
            continue
        v = g(tmpl.format(s=s))
        out[s] = None if v is None else v * scale
    return out


def sum_s(*dicts):
    out = {}
    for s in SERV:
        vals = [d[s] for d in dicts]
        out[s] = None if all(v is None for v in vals) else sum(v or 0 for v in vals)
    return out


def share_civ():
    out = {}
    for s in SERV:
        n = g(f'А2.{s}.2025.T')
        m = mil.get(s)
        out[s] = None if (n is None or m is None) else n / (n + m) * 100
    return out


def with_mo(d):
    d = dict(d)
    d['МО'] = 100.0
    return d


K = 1e-3  # чел. -> тыс. чел.; млн -> млрд; долл. -> тыс. долл.
U_TCH, U_MLRD, U_PCT, U_TD = 'тыс. чел.', 'млрд долл.', '%', 'тыс. долл.'

# (номер, показатель, единица, источник (по табл. 2 методики), значения по видам ВС | None — заполняется по формам OP-8)
ROWS = [
    ('', '**Численность**', '', '', None),
    ('1', 'Среднегодовая численность гражданского персонала с косвенным наймом', U_TCH,
     '[1], с. 86', by_s('А1.{s}', K, skip=('МП', 'КС'))),
    ('2', 'Среднегодовая численность прямого найма', U_TCH,
     '[3], стр. 1001 + 2001 + 3001', by_s('А2.{s}.2025.T', K)),
    ('2.1', 'в т. ч. оборотные фонды', U_TCH, '[3], стр. 1001 + 2001 счетов фондов', by_s('А2.{s}.2025.FUNDS', K)),
    ('3', 'Косвенный найм (оценка: стр. 1 − стр. 1001 и 2001)', U_TCH, 'формула (2)',
     by_s('А3.{s}', K, skip=('МП', 'КС'))),
    ('4', 'Доля вида ВС в численности прямого найма МО', U_PCT, 'стр. 2', with_mo(by_s('А4.{s}.2025.T'))),
    ('5', 'Граждане США прямого найма', U_TCH, '[2], OP-8, T1, столбец c', 'OP8'),
    ('5.1', 'Иностранные граждане прямого найма', U_TCH, '[2], OP-8, T2, столбец c', 'OP8'),
    ('6', 'Прямой найм на начало года', U_TCH, '[2], OP-8, T3, столбец a', 'OP8'),
    ('6.1', 'Прямой найм на конец года', U_TCH, '[2], OP-8, T3, столбец b', 'OP8'),
    ('7', 'Военнослужащие регулярных сил на конец года', U_TCH, '[3], с. 235',
     {s: (mil[s] * K if s in mil else None) for s in SERV}),
    ('8', 'Доля гражданских служащих в личном составе', U_PCT, 'стр. 2 / (стр. 2 + стр. 7)', share_civ()),
    ('', '**Оклады и стоимость содержания одного служащего**', '', '', None),
    ('9', 'Средний оклад (граждане США)', U_TD, '[2], OP-8, T1, столбец l', 'OP8'),
    ('10', 'Оклады (классы 11.1 + 11.3) на одного служащего', U_TD, '[4] / [3]', by_s('Г1.{s}.ALL.o')),
    ('11', 'Переменные выплаты (класс 11.5) в процентах окладов', U_PCT, '[4]', by_s('Г1.{s}.ALL.k_пер')),
    ('12', 'Социальные выплаты (класс 12.1) в процентах окладов', U_PCT, '[4]', by_s('Г1.{s}.ALL.k_соц')),
    ('13', 'Стоимость содержания одного служащего', U_TD, 'формула (4)', by_s('Г1.{s}.ALL.c')),
    ('', '**Ассигнования (факт)**', '', '', None),
    ('14', 'Ассигнования, всего (классы 11.1–13.0)', U_MLRD, '[4], формула (5)', by_s('Б1.{s}.ALL.DR', K)),
    ('14.1', 'в т. ч. оборотные фонды', U_MLRD, '[4]', by_s('Б1.{s}.FUNDS.DR', K)),
    ('15', 'Без оборотных фондов', U_MLRD, '[4]', by_s('Б1.{s}.NOFUNDS.DR', K)),
    ('15.1', '«БП и МТО войск» регулярных сил', U_MLRD, '[4]', by_s('Б2.{s}.OM_ACT.DR', K)),
    ('15.2', '«БП и МТО войск» резервов и Национальной гвардии', U_MLRD, '[4]', by_s('Б2.{s}.OM_RES.DR', K)),
    ('15.3', '«НИОКР»', U_MLRD, '[4]', by_s('Б2.{s}.RDTE.DR', K)),
    ('15.4', '«Программа здравоохранения МО»', U_MLRD, '[4]', by_s('Б2.{s}.DHP.DR', K)),
    ('15.5', 'Строительство, жилищное обеспечение, прочие', U_MLRD, '[4]',
     sum_s(by_s('Б2.{s}.MCFH.DR', K), by_s('Б2.{s}.OTHER.DR', K))),
    ('16', 'Доля вида ВС в ассигнованиях МО без оборотных фондов', U_PCT, 'стр. 15', with_mo(by_s('Б4.{s}.NOFUNDS'))),
    ('17', 'Доля прямого финансирования', U_PCT, '[4]', by_s('Б4.{s}.D.доля')),
    ('', '**План («Приложение к бюджету»)**', '', '', None),
    ('18', 'Численность прямого найма: 2026 фин. г. (оценка)', U_TCH, '[3]', by_s('А2.{s}.2026.T', K)),
    ('19', 'то же, 2027 фин. г. (запрос)', U_TCH, '[3]', by_s('А2.{s}.2027.T', K)),
    ('20', 'Ассигнования: 2026 фин. г. (оценка)', U_MLRD, '[3]', by_s('В1.{s}.2026.TOT', K)),
    ('21', 'то же, 2027 фин. г. (запрос)', U_MLRD, '[3]', by_s('В1.{s}.2027.TOT', K)),
    ('', '**Динамика (со второго года заполнения)**', '', '', None),
    ('22', 'Изменение ассигнований к предыдущему году', U_PCT, 'стр. 14', 'DYN'),
    ('23', 'в т. ч. за счёт численности; за счёт стоимости содержания', U_MLRD, 'формула (6)', 'DYN'),
]

OP8_MO = {'5': '753,5', '5.1': '18,0', '6': '798,1', '6.1': '773,8', '9': '105,2'}


def fmt(v):
    if v is None:
        return '—'
    if abs(v) < 0.05 and v != 0:
        return '0,0'
    if v == 0:
        return '—'
    s = f'{v:,.1f}' if abs(v) >= 10000 else f'{v:.1f}'  # четырёхзначные числа — без разделителя
    s = s.replace(',', ' ').replace('.', ',').replace(' ', NB)
    if s.startswith('-'):
        s = '−' + s[1:]
    return s


def build_md():
    """Компактная таблица для docx: единица и источник — в названии строки."""
    lines = []
    head = '| № | Показатель | ' + ' | '.join(HEAD) + ' |'
    sep = '|:------|:-------------------------|' + '--------:|' * len(HEAD)  # ширины столбцов docx (pandoc)
    lines += [head, sep]
    for num, name, unit, src, vals in ROWS:
        if vals is None:
            lines.append(f'| | {name} | ' + ' | '.join([''] * len(HEAD)) + ' |')
            continue
        label = name + (f', {unit}' if unit else '') + (f'; {src}' if src else '')
        if vals == 'OP8':
            cells = ['Б'] * (len(SERV) - 1) + [OP8_MO.get(num, 'Б')]
        elif vals == 'DYN':
            cells = ['…'] * len(SERV)
        else:
            cells = [fmt(vals[s]) for s in SERV]
        lines.append(f'| {num} | {label} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines) + '\n'


def build_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    thin = Side(style='thin', color='999999')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hfill = PatternFill('solid', fgColor='DDE6F0')
    sfill = PatternFill('solid', fgColor='F2F2F2')

    def sheet(ws, title, year_label, with_values):
        ws.title = title
        ws['A1'] = ('Сводная таблица: численность и ассигнования на содержание гражданских служащих '
                    f'МО США по видам ВС, {year_label}')
        ws['A1'].font = Font(bold=True, size=12)
        ws['A2'] = ('Б — заполняется по формам OP-8 бюджетных обоснований видов ВС; … — со второго года; '
                    'источники [1]–[4] — по табл. 2 методики (лист «Адреса»).')
        ws['A2'].font = Font(italic=True, size=9)
        cols = ['№', 'Показатель', 'Ед.'] + HEAD + ['Источник']
        for j, c in enumerate(cols, 1):
            cell = ws.cell(row=4, column=j, value=c)
            cell.font = Font(bold=True)
            cell.fill = hfill
            cell.border = border
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        r = 5
        for num, name, unit, src, vals in ROWS:
            ws.cell(row=r, column=1, value=num)
            ws.cell(row=r, column=2, value=name.replace('**', ''))
            ws.cell(row=r, column=3, value=unit)
            ws.cell(row=r, column=len(cols), value=src)
            if vals is None:
                for j in range(1, len(cols) + 1):
                    ws.cell(row=r, column=j).fill = sfill
                ws.cell(row=r, column=2).font = Font(bold=True)
            elif with_values:
                for j, s in enumerate(SERV, 4):
                    if vals == 'OP8':
                        v = OP8_MO.get(num) if s == 'МО' else 'Б'
                    elif vals == 'DYN':
                        v = '…'
                    else:
                        v = vals[s]
                        v = None if v is None else round(v, 1)
                    c = ws.cell(row=r, column=j, value=v)
                    if isinstance(v, float):
                        c.number_format = '#,##0.0'
            for j in range(1, len(cols) + 1):
                ws.cell(row=r, column=j).border = border
                ws.cell(row=r, column=j).alignment = Alignment(wrap_text=True, vertical='center')
            r += 1
        widths = [6, 52, 11] + [11] * len(HEAD) + [26]
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
        ws.freeze_panes = 'D5'

    sheet(wb.active, '2025 фин. г.', '2025 фин. г. (факт); план — 2026 и 2027 фин. гг.', True)
    sheet(wb.create_sheet(), 'Шаблон', '____ фин. г.', False)

    ws = wb.create_sheet('Адреса')
    addr = [
        ('[1]', 'Обзор статьи «Боевая подготовка и материально-техническое обеспечение войск» '
                '(Operation and Maintenance Overview), выпуск на год t + 2',
         'раздел Civilian Personnel, таблица DoD Civilians by Organization, Type of Hire, and Appropriation '
         '(выпуск на 2027 фин. г. — с. 86 файла); сводная форма OP-8 по МО (с. 127–129 файла)'),
        ('[2]', 'Бюджетные обоснования (Justification Books) статей «БП и МТО» и оборотных фондов видов ВС',
         'форма OP-8 «Civilian Personnel Costs» каждой статьи: строки T1, T2, T3, T4; столбцы a, b, c, d, h, j, k, '
         'l, n, o, p (поиск по «Civilian Personnel Costs»)'),
        ('[3]', '«Приложение к бюджету правительства США» (Budget of the U.S. Government, Appendix), '
                'глава МО (Department of War / Defense), выпуск на год t + 2',
         'по каждому счёту вида ВС (табл. 1 методики): Employment Summary — строки 1001, 2001, 3001; '
         'Object Classification — строки 11.1–13.0; раздел Military Personnel, вводная часть — Year-end number'),
        ('[4]', 'USAspending.gov, File B «Account Breakdown by Program Activity & Object Class», год t, период 12',
         'столбцы federal_account_symbol (код ведомства = вид ВС), sub_account_code (097-4930: 001 СВ, 002 ВМС, '
         '003 ВВС), object_class_code 11.1–13.0, direct_or_reimbursable_funding_source, obligations_incurred'),
    ]
    for j, c in enumerate(['№', 'Документ', 'Место показателей'], 1):
        cell = ws.cell(row=1, column=j, value=c)
        cell.font = Font(bold=True)
        cell.fill = hfill
    for i, row in enumerate(addr, 2):
        for j, c in enumerate(row, 1):
            cell = ws.cell(row=i, column=j, value=c)
            cell.alignment = Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['A'].width = 6
    ws.column_dimensions['B'].width = 60
    ws.column_dimensions['C'].width = 90
    wb.save(OUT_XLSX)


def main():
    md = build_md()
    with open(OUT_MD, 'w', encoding='utf-8') as f:
        f.write(md)
    build_xlsx()
    sys.stdout.write(md)
    print(f'\nmilitary rows: {"есть" if mil else "нет данных"}; файлы: {OUT_MD}, {OUT_XLSX}')


if __name__ == '__main__':
    main()
