"""Тест листа «Шаблон» книги dd_tablicy_po_vidam_vs_v1.1.xlsx (ред. 1.1).

Для каждого вида ВС регулярных сил: копия книги, ввод в жёлтые ячейки «Шаблона» из наборов data/milpers (строки M-1 по
одной, численность, повышение окладов, Program and Financing, File B), пересчёт в LibreOffice, сравнение всех разделов
(Расчёт 1–3, Контроль К1–К7 и нормативные К8–К11, Перенос в табл. 10) с расчётной таблицей dd_po_vidam_vs_v1.1.csv.
Режим --example: тот же разбор листа «Пример (СВ, 2027)» без ввода, проверка ошибок формул на всех листах и пустого
шаблона («нет данных»).

Запуск (из корня проекта):
    python3 -I tools/tests_dd_xlsx/test_v11.py                  # все виды ВС + пример + пустой шаблон
    python3 -I tools/tests_dd_xlsx/test_v11.py СВ ВМС            # выбранные виды ВС
    python3 -I tools/tests_dd_xlsx/test_v11.py --example         # только пример и пустой шаблон
    ключи: --book <книга.xlsx> (по умолчанию docs/methodology/dd_tablicy_po_vidam_vs_v1.1.xlsx); --keep <каталог> —
    сохранить заполненные и пересчитанные копии (иначе — временный каталог, удаляется).
Код возврата: 0 — расхождений нет; 1 — есть расхождения или ошибки формул.
"""
import argparse
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import load_workbook  # noqa: E402
from tdata import ACC, BOOK, MED, SERVICES, es, expected, fileb, formula_errors, m1, pf, raises, recalc  # noqa: E402

D = Decimal
m = D("0.001")
B = m * m
CODE = {"1": "basic", "2": "bah", "3": "bas", "4": "rmc", "5": "sik", "6": "inc", "7": "spec", "8": "allow", "9": "sep",
        "10": "rpa", "11": "tsp", "12": "sst", "13": "dd", "14": "cadets", "15": "pcs", "16": "other", "17": "reimb",
        "18": "undist", "19": "title1", "20": "tricare", "21": "total"}
CAT_CODES = {"basic", "bah", "bas", "rmc", "sik", "inc", "spec", "allow", "sep", "rpa", "tsp", "sst", "dd", "tricare"}
NA1 = CAT_CODES | {"title1", "total"}
SIX = ((3, "2027", "оф"), (4, "2027", "рс"), (5, "2027", "всего"), (6, "2026", "всего"), (10, "2026", "оф"),
       (11, "2026", "рс"))
COL = {"C": 3, "D": 4, "E": 5, "F": 6, "G": 7, "J": 10, "K": 11}
YC = {"C": ("2027", "оф"), "D": ("2027", "рс"), "E": ("2027", "всего"), "F": ("2026", "всего"), "J": ("2026", "оф"),
      "K": ("2026", "рс")}
IN4 = (("o799", "Строка 0799"), ("o900", "Строка 0900 — обязательства"), ("med", "Строка 0900 счёта взносов"),
       ("fb", "File B"), ("a1100", "Строка 1100"), ("a1120", "Строки 1120"), ("a1121", "Строки 1121"),
       ("a1200", "Строка 1200"), ("a1941", "Строка 1941"))
NOT_OK = "ОТКЛОНЕНИЕ — проверить документ"


def locate(ws):
    """Номера строк разделов по подписям (тест не знает внутренней раскладки генератора)."""
    loc = {"lines": {}, "spare": [], "T": {}, "M": {}, "F": {}, "K": {}, "S": {}}
    sec = None
    for r in range(1, ws.max_row + 1):
        a, b = ws.cell(r, 1).value, ws.cell(r, 2).value
        a_s = "" if a is None else str(a)
        b_s = b if isinstance(b, str) else ""
        for pfx, s_ in (("Ввод 1", "in1"), ("Ввод 2", "in2"), ("Ввод 3", "in3"), ("Ввод 4", "in4"), ("Расчёт 1", "T"),
                        ("Расчёт 2", "M"), ("Расчёт 3", "F"), ("Контроль", "K"), ("Перенос в табл. 10", "S"),
                        ("Сводная таблица (форма", None)):
            if a_s.startswith(pfx):
                sec = s_
                break
        if sec == "in1":
            if isinstance(a, (int, float)):
                loc["lines"][int(a)] = r
            elif a is None and b_s.startswith("запасная"):
                loc["spare"].append((r, ws.cell(r, 3).value))
            for key, pfx in (("reimb", "LESS REIMB"), ("undist", "UNDISTRIBUTED"), ("t1p", "TOTAL, TITLE I"),
                             ("hc_оф", "300 HEALTH CARE CONTRIBUTION—OFFICERS"),
                             ("hc_рс", "300 HEALTH CARE CONTRIBUTION—ENLISTED"), ("totp", "TOTAL, MILITARY PERSONNEL")):
                if b_s.startswith(pfx):
                    loc[key] = r
        elif sec == "in2":
            for key, pfx in (("оф", "Офицеры"), ("рс", "Рядовой"), ("кур", "Курсанты"), ("итог", "Итог вида")):
                if b_s.startswith(pfx):
                    loc["es_" + key] = r
        elif sec == "in3":
            for key, pfx in (("g_t", "g_t "), ("g_avg", "g_(t+1)"), ("of_min", "то же, офицеры: наименьший"),
                             ("of_max", "то же, офицеры: наибольший"),
                             ("rs_min", "то же, рядовой и сержантский состав: наименьший"),
                             ("rs_max", "то же, рядовой и сержантский состав: наибольший")):
                if b_s.startswith(pfx):
                    loc[key] = r
        elif sec == "in4":
            for key, pfx in IN4:
                if b_s.startswith(pfx):
                    loc[key] = r
        elif sec in ("T", "M", "F", "K", "S") and a_s and a_s not in ("№", "№ табл. 10"):
            loc[sec][a_s] = r
    return loc


def fill(ws, loc, g):
    """Ввод из наборов data/milpers (как напечатано в документах)."""
    acct = ACC[g]
    m7, m6, E = m1(acct, "2027"), m1(acct, "2026"), es(acct)
    for col, mm in ((5, m7), (6, m6)):
        for ln, v in mm["lines"].items():
            if ln not in loc["lines"]:
                raise SystemExit(f"{g}: строка M-1 {ln} не предусмотрена в шаблоне")
            ws.cell(loc["lines"][ln], col).value = v
        for key, src in (("reimb", "less_reimbursables"), ("undist", "undistributed_adjustment"), ("t1p", "total_title_I"),
                         ("hc_оф", "hc_оф"), ("hc_рс", "hc_рс"), ("totp", "total_account")):
            ws.cell(loc[key], col).value = mm.get(src)
    for yy, col in (("2027", 5), ("2026", 6), ("2025", 7)):
        for cat in ("оф", "рс", "кур", "итог"):
            v = E.get((yy, cat))
            ws.cell(loc["es_" + cat], col).value = v if v else None
    rz = raises()
    for key, id_ in (("g_t", "повыш.2026.все"), ("g_avg", "повыш.2027.средн"), ("of_min", "повыш.2027.O4_above"),
                     ("of_max", "повыш.2027.E6_O3"), ("rs_min", "повыш.2027.E6_O3"), ("rs_max", "повыш.2027.E5_below")):
        ws.cell(loc[key], 5).value = rz[id_]
    for key, cols in (("o799", "FG"), ("o900", "G"), ("med", "FG"), ("fb", "G"), ("a1100", "FG"), ("a1120", "G"),
                      ("a1121", "G"), ("a1200", "G"), ("a1941", "G")):
        for c in cols:
            y = "2026" if c == "F" else "2025"
            if key == "fb":
                v = float(fileb(acct))
            elif key == "med":
                v = pf(MED[g], "0900", y)
            else:
                v = pf(acct, {"o799": "0799", "o900": "0900"}.get(key, key[1:]), y)
            ws.cell(loc[key], COL[c]).value = v


class Cmp:
    def __init__(self, ws):
        self.ws, self.X, self.res = ws, expected(), []

    def add(self, cell, label, got, exp, ok):
        self.res.append((cell.coordinate, label, got, exp, "OK" if ok else "ОШИБКА"))

    def num(self, r, col, exp, label, tol=None):
        """exp — Decimal или id расчётной таблицы с множителем: (id, масштаб)."""
        cell = self.ws.cell(r, col)
        got = cell.value
        if isinstance(exp, tuple):
            id_, sc = exp
            if id_ not in self.X:
                self.add(cell, label, got, "нет id " + id_, False)
                return
            exp = self.X[id_] * D(sc)
        if not isinstance(got, (int, float)) or isinstance(got, bool):
            self.add(cell, label, got, float(exp), got == "—" and exp == 0)
            return
        t = tol if tol is not None else max(D("1e-6"), abs(exp) * D("1e-9"))
        self.add(cell, label, got, float(exp), abs(D(str(got)) - exp) <= t)

    def txt(self, r, col, exp, label):
        cell = self.ws.cell(r, col)
        self.add(cell, label, cell.value, exp, cell.value == exp)


def compare(ws, loc, g):
    C = Cmp(ws)
    X = C.X
    T, M, F = loc["T"], loc["M"], loc["F"]
    # ---- Расчёт 1 (табл. 4–8), строки 1–21
    for num, code in CODE.items():
        r = T[num]
        if code in CAT_CODES:
            if code != "sik":
                C.num(r, 3, (f"А.{g}.2027.{code}.оф", m), f"{num} оф t+1")
                C.num(r, 10, (f"А.{g}.2026.{code}.оф", m), f"{num} оф t")
            C.num(r, 4, (f"А.{g}.2027.{code}.рс", m), f"{num} рс t+1")
            C.num(r, 11, (f"А.{g}.2026.{code}.рс", m), f"{num} рс t")
        C.num(r, 5, (f"А.{g}.2027.{code}.всего", m), f"{num} всего t+1")
        C.num(r, 6, (f"А.{g}.2026.{code}.всего", m), f"{num} всего t")
        if code == "undist":
            C.txt(r, 7, "—", f"{num} изм (K — не определяется)")
        elif X.get(f"А.{g}.изм.{code}.всего") is not None:
            C.num(r, 7, (f"А.{g}.изм.{code}.всего", 1), f"{num} изм")
        else:
            C.txt(r, 7, "—", f"{num} изм (нет базы)")
        if X[f"А.{g}.2027.{code}.всего"] != 0:
            C.num(r, 8, (f"А.{g}.2027.{code}.всего.доля", 1), f"{num} доля")
        else:
            C.txt(r, 8, "—", f"{num} доля (нет элемента)")
        if code in NA1 and X[f"А.{g}.2027.{code}.всего"] != 0:
            C.num(r, 9, (f"В.{g}.2027.{code}.всего.на1", 1), f"{num} на 1 чел.")
    # ---- Расчёт 1, строки 22–28 (на 1 чел.)
    for num, pre, chg in (("22", "Б.{g}.N.{y}.{c}", "Б.{g}.N.изм.всего"), ("23", "Г.{g}.{y}.b.{c}", "Г.{g}.изм.b.всего"),
                          ("24", "В.{g}.{y}.dd.{c}.на1", "В.{g}.изм.dd.всего.на1"),
                          ("25", "В.{g}.{y}.rmc.{c}.на1", "В.{g}.изм.rmc.всего.на1"),
                          ("26", "Г.{g}.{y}.τ.{c}", "Г.{g}.изм.τ.всего"),
                          ("27", "В.{g}.{y}.noR.{c}.на1", "В.{g}.изм.noR.всего.на1"),
                          ("28", "В.{g}.{y}.total.{c}.на1", "В.{g}.изм.total.всего.на1")):
        sc = m if num == "22" else 1
        cols = ((5, "2027", "всего"), (6, "2026", "всего")) if num == "28" else SIX
        for col, y, c in cols:
            C.num(T[num], col, (pre.format(g=g, y=y, c=c), sc), f"{num} {y} {c}")
        C.num(T[num], 7, (chg.format(g=g), 1), f"{num} изм")
    # ---- Расчёт 2 (модель ред. 1.1)
    mrow = {k: f"М{i}" for i, k in enumerate(["N", "b", "k_жил", "k_пит", "k_сп", "k_проч", "k_пф", "k_tsp", "k_сс", "k_отч",
                                              "Σk", "τ", "d", "R", "K", "RN", "dfull", "rpa", "sst", "tspp", "bas"], 1)}
    Mr = lambda k: M[mrow[k]]  # noqa: E731
    pat = {"N": "Б.{g}.N.{y}.{c}", "b": "Г.{g}.{y}.b.{c}", "k_отч": "Г.{g}.{y}.k_отч_м11.{c}",
           "Σk": "Г.{g}.{y}.Σk_м11.{c}", "τ": "Г.{g}.{y}.τ.{c}", "d": "Г.{g}.{y}.d.{c}", "rpa": "Д.{g}.rpa_pct.{y}.{c}",
           "sst": "Н.{g}.{y}.сс_pct.{c}", "tspp": "Н.{g}.{y}.tsp_pct.{c}"}
    for kc in ("k_жил", "k_пит", "k_сп", "k_проч", "k_пф", "k_tsp", "k_сс"):
        pat[kc] = "Г.{g}.{y}." + kc + ".{c}"
    chg = {"N": "Б.{g}.N.изм.всего", "b": "Г.{g}.изм.b.всего", "k_отч": "Г.{g}.изм.k_отч_м11.всего",
           "Σk": "Г.{g}.изм.Σk_м11.всего", "τ": "Г.{g}.изм.τ.всего", "d": "Г.{g}.изм.d.всего",
           "rpa": "Д.{g}.rpa_pct.изм.всего", "dfull": "В.{g}.изм.total.всего.на1"}
    for kc in ("k_жил", "k_пит", "k_сп", "k_проч", "k_пф", "k_tsp", "k_сс"):
        chg[kc] = "Г.{g}.изм." + kc + ".всего"
    for key, p_ in pat.items():
        for col, y, c in SIX:
            C.num(Mr(key), col, (p_.format(g=g, y=y, c=c), 1), f"{key} {y} {c}")
    for col, y in ((5, "2027"), (6, "2026")):
        C.num(Mr("R"), col, (f"Г.{g}.{y}.R_м11", m), f"R {y}")
        C.num(Mr("K"), col, (f"Г.{g}.{y}.K", m), f"K {y}")
        C.num(Mr("RN"), col, (f"В.{g}.{y}.R.всего.на1", 1), f"(R + K)/N {y}")
        C.num(Mr("dfull"), col, (f"Г.{g}.{y}.dfull", 1), f"dfull {y}")
    C.num(Mr("bas"), 3, (f"Н.{g}.2027.bas_оф_мес", 1), "BAS оф t+1")
    C.num(Mr("bas"), 10, (f"Н.{g}.2026.bas_оф_мес", 1), "BAS оф t")
    for key, id_ in chg.items():
        C.num(Mr(key), 7, (id_.format(g=g), 1), f"{key} изм")
    # изменения, для которых в расчётной таблице нет отдельного id, — из точных значений
    R7, R6 = X[f"Г.{g}.2027.R_м11"], X[f"Г.{g}.2026.R_м11"]
    C.num(Mr("R"), 7, (R7 / R6 - 1) * 100, "R изм, %", tol=D("1e-6"))
    C.num(Mr("K"), 7, (X[f"Г.{g}.2027.K"] - X[f"Г.{g}.2026.K"]) * m, "K изм, млн", tol=D("1e-6"))
    C.num(Mr("RN"), 7, (X[f"В.{g}.2027.R.всего.на1"] / X[f"В.{g}.2026.R.всего.на1"] - 1) * 100, "(R + K)/N изм",
          tol=D("1e-3"))
    for key, p_ in (("sst", "Н.{g}.{y}.сс_pct.всего"), ("tspp", "Н.{g}.{y}.tsp_pct.всего")):
        C.num(Mr(key), 7, X[p_.format(g=g, y="2027")] - X[p_.format(g=g, y="2026")], f"{key} изм", tol=D("1e-5"))
    C.num(Mr("bas"), 7, (X[f"Н.{g}.2027.bas_оф_мес"] / X[f"Н.{g}.2026.bas_оф_мес"] - 1) * 100, "BAS изм", tol=D("1e-5"))
    # ---- Расчёт 3 (факторы, формулы (5)–(8))
    fid = ["м11.dДД", "м11.dA_N", "м11.dA_c", "м11.dR", "м11.dK", "м11.ΔA.b", "м11.ΔA.b.ставки", "м11.ΔA.b.состав",
           "м11.ΔA.k_жил", "м11.ΔA.k_пит", "м11.ΔA.k_сп", "м11.ΔA.k_проч", "м11.ΔA.k_пф", "м11.ΔA.k_tsp", "м11.ΔA.k_сс",
           "м11.ΔA.норм", "м11.ΔA.структ", "м11.ΔA.τ"]
    for i, id_ in enumerate(fid, 1):
        C.num(F[f"Ф{i}"], 5, (f"Д.{g}.{id_}", m), f"Ф{i} млн")
        C.num(F[f"Ф{i}"], 6, (f"Д.{g}.{id_}", B), f"Ф{i} млрд")
    for col, c in ((3, "оф"), (4, "рс"), (5, "всего")):
        C.num(F["Ф19"], col, (f"Д.{g}.b_рост.{c}", 1), f"рост b {c}")
    C.num(F["Ф20"], 5, ("Д.ожид.2027", 1), "g_ож")
    for col, c in ((3, "оф"), (4, "рс")):
        C.num(F["Ф21"], col, (f"Д.ожид.2027.{c}.мин", 1), f"граница мин {c}")
        C.num(F["Ф22"], col, (f"Д.ожид.2027.{c}.макс", 1), f"граница макс {c}")
        C.txt(F["Ф23"], col, "да" if X[f"Д.{g}.b_рост.{c}.в_границах"] == 1 else "нет", f"в границах {c}")
    C.num(F["Ф23"], 5, (f"Д.{g}.b_рост.всего.откл", 1), "отклонение от g_ож, п. п.")
    # ---- Контроль К1–К7 (все 0) и итог
    K = loc["K"]
    for no in ("К1", "К2", "К3", "К4", "К5", "К6", "К7"):
        for col in (3, 4, 5, 6, 7, 10, 11):
            v = ws.cell(K[no], col).value
            if v is not None:
                C.add(ws.cell(K[no], col), f"контроль {no}", v, 0, isinstance(v, (int, float)) and abs(v) < 1e-6)
    C.txt(K["Итог"], 5, "пройден", "результат контроля К1–К7")
    # ---- Нормативные проверки К8–К11 — ожидаемые значения из расчётной таблицы
    zero = D(0)
    exp_n = {}
    for c, (y, cat) in YC.items():
        exp_n[("К8", c)] = max(zero, abs(X[f"Н.{g}.{y}.сс_pct.{cat}"] - D("7.65")) - D("0.1"))
        exp_n[("К10", c)] = max(zero, X[f"Н.{g}.{y}.tsp_pct.{cat}"] - 5)
    for c, y in (("E", "2027"), ("F", "2026")):
        exp_n[("К9", c)] = max(zero, abs(X[f"Д.{g}.rpa_pct.{y}.оф"] - X[f"Д.{g}.rpa_pct.{y}.рс"]) - D("0.2"))
        exp_n[("К11", c)] = max(zero, abs(X[f"Г.{g}.{y}.τ.оф"] / X[f"Г.{g}.{y}.τ.рс"] - 1) * 100 - 5)
    for (no, c), e in exp_n.items():
        C.num(K[no], COL[c], e, f"норматив {no} {c}", tol=D("1e-4"))
    C.txt(K["Итог Н"], 5, "в норме" if all(e <= D("1e-9") for e in exp_n.values()) else NOT_OK, "нормативные проверки")
    # ---- Перенос в табл. 10 (новая нумерация ред. 1.1)
    S = loc["S"]
    s10 = {"1": (f"Б.{g}.ES.2025.итог", m), "2": (f"Б.{g}.ES.2026.итог", m), "3": (f"Б.{g}.ES.2027.итог", m),
           "4": (f"Б.{g}.ES.2027.оф", m), "5": (f"Б.{g}.ES.2027.рс", m), "6": (f"Б.{g}.N.2027.всего", m),
           "7": (f"Б.{g}.Nкур.2026", m), "8": (f"Б.{g}.Nкур.2027", m),
           "13": (f"А.{g}.2026.title1.всего", B), "14": (f"А.{g}.2027.title1.всего", B),
           "15": (f"А.{g}.2027.tricare.всего", B), "16": (f"А.{g}.2026.total.всего", B),
           "17": (f"А.{g}.2027.total.всего", B), "18": (f"А.{g}.изм.total.всего", 1),
           "19": (f"А.{g}.2027.basic.всего", B), "20": (f"А.{g}.2027.bah.всего", B), "21": (f"А.{g}.2027.grp_пит.всего", B),
           "22": (f"А.{g}.2027.grp_сп.всего", B), "23": (f"А.{g}.2027.grp_проч.всего", B),
           "24": (f"А.{g}.2027.grp_отч.всего", B), "25": (f"Г.{g}.2027.R_м11", B), "26": (f"Г.{g}.2026.K", B),
           "27": (f"Г.{g}.2027.b.всего", 1), "28": (f"В.{g}.2027.dd.всего.на1", 1), "29": (f"Г.{g}.2027.τ.всего", 1),
           "30": (f"В.{g}.2027.total.всего.на1", 1), "31": (f"В.{g}.2027.rmc.оф.на1", 1),
           "32": (f"В.{g}.2027.rmc.рс.на1", 1), "35": (f"Г.{g}.2027.k_жил.всего", 1), "36": (f"Г.{g}.2027.k_пит.всего", 1),
           "37": (f"Г.{g}.2027.k_сп.всего", 1), "38": (f"Г.{g}.2027.k_проч.всего", 1),
           "39": (f"Г.{g}.2027.k_отч_м11.всего", 1), "40": (f"Г.{g}.2027.Σk_м11.всего", 1),
           "41": (f"Г.{g}.2026.Σk_м11.всего", 1), "42": (f"Д.{g}.b_рост.всего", 1)}
    for no, id_ in zip(range(43, 54), ["м11.dДД", "м11.dA_N", "м11.dA_c", "м11.dR", "м11.dK", "м11.ΔA.b",
                                       "м11.ΔA.b.ставки", "м11.ΔA.b.состав", "м11.ΔA.норм", "м11.ΔA.структ", "м11.ΔA.τ"]):
        s10[str(no)] = (f"Д.{g}.{id_}", B)
    s10.update({"54": (f"Д.{g}.rpa_pct.2026.всего", 1), "55": (f"Д.{g}.rpa_pct.2027.всего", 1),
                "56": (f"Н.{g}.2027.сс_pct.всего", 1), "57": (f"Н.{g}.2027.tsp_pct.всего", 1),
                "58": (f"Г.{g}.2026.τ.всего", 1), "59": (f"Н.{g}.2027.bas_оф_мес", 1),
                "60": (f"И.{g}.2025.1100", m), "61": (f"И.{g}.2025.пер", m), "62": (f"И.{g}.2025.1200", m),
                "63": (f"И.{g}.2025.1941", m), "64": (f"И.{g}.2025.0799", m), "65": (f"И.{g}.2026.0799", m),
                "66": (f"И.{g}.2026.мост", m), "67": (f"И.{g}.рост_к_обяз", 1),
                "68": (f"Е.{g}.2025.App.0900", m), "69": (f"Е.{g}.2025.App.tricare", m),
                "70": (f"Е.{g}.2025.App.dd_dir", m), "71": (f"Е.{g}.2025.FB.0900", m),
                "72": (f"Е.{g}.2025.разн.0900", 1), "73": (f"Е.{g}.2025.на1.full", 1)})
    for no, (id_, sc) in s10.items():
        C.num(S[no], 5, (id_, sc), f"табл. 10, стр. {no}", tol=D("1e-5"))
    for no in ("9–12", "33–34", "74–75"):
        C.txt(S[no], 5, "—", f"табл. 10, стр. {no} (только «МО»)")
    missing = sorted(set(str(i) for i in range(1, 76)) - set(s10) - {str(i) for i in (9, 10, 11, 12, 33, 34, 74, 75)})
    if missing:
        C.res.append(("—", "строки табл. 10 без проверки", missing, "[]", "ОШИБКА"))
    return C.res, formula_errors(ws)


def report(tag, res, errs):
    bad = [x for x in res if x[4] != "OK"]
    print(f"== {tag}: сравнений {len(res)}, OK {len(res) - len(bad)}, расхождений {len(bad)}; ошибок формул {len(errs)}"
          + (f" {errs[:5]}" if errs else ""))
    for x in bad[:40]:
        print("   ", x)
    return not bad and not errs


def run_example(book, work):
    ok = True
    wb = load_workbook(recalc(book, work / "lo_example"), data_only=True)
    for name in wb.sheetnames:
        errs = formula_errors(wb[name])
        print(f"лист «{name}»: ошибок формул {len(errs)}" + (f" {errs[:3]}" if errs else ""))
        ok &= not errs
    ws = wb["Пример (СВ, 2027)"]
    res, errs = compare(ws, locate(ws), "СВ")
    ok &= report("Пример (СВ, 2027)", res, errs)
    ws = wb["Шаблон"]
    loc = locate(ws)
    a, b = ws.cell(loc["K"]["Итог"], 5).value, ws.cell(loc["K"]["Итог Н"], 5).value
    print(f"пустой шаблон: итог контроля = «{a}», нормативные проверки = «{b}»")
    ok &= a == "нет данных" and b == "нет данных"
    return ok


def run_service(book, g, work):
    wb = load_workbook(book)
    ws = wb["Шаблон"]
    loc = locate(ws)
    fill(ws, loc, g)
    p = work / f"test_v11_{g}.xlsx"
    wb.save(p)
    ws2 = load_workbook(recalc(p, work / f"lo_{g}"), data_only=True)["Шаблон"]
    res, errs = compare(ws2, locate(ws2), g)
    return report(g, res, errs)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("services", nargs="*", help="виды ВС (по умолчанию — все пять)")
    ap.add_argument("--book", default=str(BOOK))
    ap.add_argument("--example", action="store_true", help="только лист-пример и пустой шаблон")
    ap.add_argument("--keep", default=None, help="каталог для заполненных и пересчитанных копий")
    a = ap.parse_args()
    book = Path(a.book)
    with tempfile.TemporaryDirectory(prefix="tests_dd_xlsx_") as tmp:
        work = Path(a.keep) if a.keep else Path(tmp)
        work.mkdir(parents=True, exist_ok=True)
        ok = True
        if a.example or not a.services:
            ok &= run_example(book, work)
        if not a.example:
            for g in a.services or SERVICES:
                ok &= run_service(book, g, work)
    print("ИТОГ:", "расхождений нет" if ok else "ЕСТЬ РАСХОЖДЕНИЯ")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
