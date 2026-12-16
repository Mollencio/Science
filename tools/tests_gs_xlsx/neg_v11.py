"""Отрицательные тесты листа «Шаблон» книги svodnaya_tablica_gs_po_vidam_vs_v1.1.xlsx (ред. 1.1): заполнить шаблон
из наборов (как test_v11.py, П2), внести типовую ошибку ввода, пересчитать в LibreOffice и проверить, что сработали
ожидаемые проверки К1–К13 и итог контроля. Предупреждения (К10–К12) не меняют итог «пройден».

Запуск (из корня проекта): python3 -I tools/tests_gs_xlsx/neg_v11.py [--book <книга.xlsx>] [--keep <каталог>]
Код возврата: 0 — все случаи дали ожидаемый результат; 1 — нет.
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import load_workbook  # noqa: E402
from tdata import BOOK, TPL, fill_template, locate, recalc  # noqa: E402

H_ACC = "Счёт (097-4930 — по подсчёту)"
H_SVC = "Вид ВС (СВ, ВМС, ВВС, ОМО)"
H_SUB = "в т. ч. (МП, КС)"
H_ART = "Статья"
H_N1, H_N2 = "1001, t", "2001, t"
H_FB = "File B: классы 11.1–13.0, D + R, млн долл."
FB_COLS = ("File B: классы 11.1–13.0, D + R, млн долл.", "в т. ч. прямые (D)", "в т. ч. истекшие счета", "11.1 + 11.3", "11.5",
           "12.1", "File B: все классы, действующие счета")
ERR, OK = "ЕСТЬ ОШИБКИ", "пройден"


def row_of(ws, loc, acc):
    c = loc["acc_cols"][H_ACC]
    r = loc["acc0"]
    while ws.cell(r, c).value:
        if ws.cell(r, c).value == acc:
            return r
        r += 1
    raise KeyError(acc)


def last_row(ws, loc):
    c = loc["acc_cols"][H_ACC]
    r = loc["acc0"]
    while ws.cell(r, c).value:
        r += 1
    return r


# (название, функция правки (ws, loc), ожидаемые сработавшие проверки, итог)
def e_svc(ws, loc):
    ws.cell(row_of(ws, loc, "021-2020"), loc["acc_cols"][H_SVC]).value = "CB"        # латиница вместо «СВ»


def e_art(ws, loc):
    ws.cell(row_of(ws, loc, "021-2040"), loc["acc_cols"][H_ART]).value = "НИОКР СВ"


def e_dup(ws, loc):
    src, dst = row_of(ws, loc, "057-3400"), last_row(ws, loc)
    for c in range(1, 31):
        ws.cell(dst, c).value = ws.cell(src, c).value


def e_thousands(ws, loc):
    r = loc["acc0"]
    while ws.cell(r, loc["acc_cols"][H_ACC]).value:
        for h in FB_COLS:
            v = ws.cell(r, loc["acc_cols"][h]).value
            ws.cell(r, loc["acc_cols"][h]).value = None if v is None else v * 1000
        r += 1


def e_3001(ws, loc):
    r = row_of(ws, loc, "097-0100")
    ws.cell(r, loc["acc_cols"][H_N2]).value += ws.cell(r, loc["acc_cols"]["3001, t"]).value


def e_mp(ws, loc):
    ws.cell(row_of(ws, loc, "021-2020"), loc["acc_cols"][H_SUB]).value = "МП"


def e_ovw(ws, loc):
    ws.cell(loc["key"]["в1:ovw"], 10).value = 799000


def e_mil(ws, loc):
    ws.cell(loc["key"]["в1:mil"], 10).value += 1000


def e_mil_mp(ws, loc):
    ws.cell(loc["key"]["в1:mil"], 6).value = 600000                                 # МП больше ВМС


def e_missing(ws, loc):
    r = row_of(ws, loc, "097-0100")
    for c in range(1, 31):
        ws.cell(r, c).value = None


def e_neg(ws, loc):
    ws.cell(row_of(ws, loc, "021-2020"), loc["acc_cols"][H_N1]).value = -5


def e_frac(ws, loc):
    ws.cell(row_of(ws, loc, "021-2020"), loc["acc_cols"][H_N1]).value += 0.5


def w_range(ws, loc):
    ws.cell(loc["key"]["п:lo"], 4).value = 150                                       # предупреждение, не ошибка


CASES = [
    ("вид ВС с опечаткой (021-2020: «CB» латиницей)", e_svc, {"К1", "К2", "К8"}, ERR),
    ("код статьи с опечаткой (021-2040: «НИОКР СВ»)", e_art, {"К3"}, ERR),
    ("счёт введён дважды (057-3400)", e_dup, {"К4", "К7", "К8", "К9"}, ERR),
    ("File B введён в тыс. долл. вместо млн долл.", e_thousands, {"К9"}, ERR),
    ("строка 3001 097-0100 введена в 2001", e_3001, {"К7", "К8"}, ERR),
    ("пометка МП у счёта СВ (021-2020)", e_mp, {"К2"}, ERR),
    ("итог обзорного тома введён неверно", e_ovw, {"К5"}, ERR),
    ("итог военнослужащих (Defense total) введён неверно", e_mil, {"К6"}, ERR),
    ("военнослужащие МП больше ВМС", e_mil_mp, {"К6"}, ERR),
    ("пропущен счёт 097-0100", e_missing, {"К7", "К8", "К9"}, ERR),
    ("отрицательная численность (021-2020, 1001; косвенный найм СВ > 10 % — К8)", e_neg, {"К7", "К8", "К13"}, ERR),
    ("дробная численность (021-2020, 1001 + 0,5)", e_frac, {"К13"}, ERR),
    ("нижняя граница сверки 4 = 150 (предупреждение; К10 и К11 растут)", w_range, {"К10", "К11"}, OK),
]
ERR_K = {"К1", "К2", "К3", "К4", "К5", "К6", "К7", "К8", "К9", "К13"}
BASE_WARN = {"К10", "К11", "К12"}          # в исходных данных 2025 фин. г. предупреждения есть (см. test_v11.py, П1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--book", default=str(BOOK))
    ap.add_argument("--keep", default=None)
    a = ap.parse_args()
    work = Path(a.keep or tempfile.mkdtemp(prefix="gs_xlsx_neg_"))
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(a.book)
    _, data = fill_template(wb[TPL])
    base = src / "base.xlsx"
    wb.save(base)
    files = [base]
    for i, (name, fn, exp, res) in enumerate(CASES, 1):
        wb = load_workbook(base)
        ws = wb[TPL]
        fn(ws, locate(ws))
        f = src / f"n{i:02d}.xlsx"
        wb.save(f)
        files.append(f)
    outs = recalc(files, work / "rc")

    def fired(path):
        ws = load_workbook(path, data_only=True)[TPL]
        loc = locate(ws)
        out, val = set(), {}
        for k, r in loc["ctl"].items():
            vals = [ws.cell(r, c).value for c in (4, 5, 6)]
            val[k] = vals
            if any(isinstance(v, (int, float)) and abs(v) > 0.0005 for v in vals):
                out.add(k)
        fired.val = val
        return out, ws.cell(loc["res"], 4).value

    b_fired, b_res = fired(outs[0])
    b_val = fired.val
    bad = 0
    ok_base = b_res == OK and b_fired == BASE_WARN
    print(("ОК   " if ok_base else "СБОЙ ") + f"база (шаблон из наборов): итог «{b_res}», ненулевые: {sorted(b_fired)}")
    bad += not ok_base
    for (name, fn, exp, res), o in zip(CASES, outs[1:]):
        f, r = fired(o)
        f_err = f & ERR_K
        exp_err = exp & ERR_K
        exp_warn = exp - ERR_K
        ok = f_err == exp_err and r == res and exp_warn <= f
        grow = ""
        if res == OK:   # предупреждения: значения должны вырасти относительно базы
            up = {k: (b_val[k][0], fired.val[k][0]) for k in exp_warn}
            ok = ok and all(n > b for b, n in up.values())
            grow = f"; рост {up}"
        print(("ОК   " if ok else "СБОЙ ") + f"{name}: итог «{r}», сработали {sorted(f)}; ожидались {sorted(exp)}{grow}")
        bad += not ok
    print(f"\nкопии: {work}")
    print("ИТОГ: " + ("все случаи дали ожидаемый результат" if not bad else f"несовпадений: {bad}"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
