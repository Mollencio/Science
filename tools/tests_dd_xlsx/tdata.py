"""Общие данные тестов книги dd_tablicy_po_vidam_vs_v1.1.xlsx: строки M-1, численность, повышение окладов, строки
Program and Financing, File B — из наборов data/milpers (не из PDF и не из расчётной таблицы); ожидаемые значения —
из расчётной таблицы data/milpers/dd_po_vidam_vs_v1.1.csv; пересчёт книги — LibreOffice без интерфейса.

Пути строятся от расположения файла (tools/tests_dd_xlsx/ → корень проекта); временные файлы — во временном каталоге.
"""
import csv
import os
import shutil
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "docs/methodology/dd_tablicy_po_vidam_vs_v1.1.xlsx"
CALC = ROOT / "data/milpers/dd_po_vidam_vs_v1.1.csv"
MD = ROOT / "data/milpers/dd_tablicy_po_vidam_vs_v1.1.md"
ACC = {"СВ": "021-2010", "ВМС": "017-1453", "МП": "017-1105", "ВВС": "057-3500", "КС": "057-3510"}
# счета взносов в Фонд медицинского обеспечения пенсионеров (Medicare-Eligible Retiree Health Fund Contribution)
MED = {"СВ": "021-1004", "ВМС": "017-1000", "МП": "017-1001", "ВВС": "057-1007", "КС": "057-1010"}
SERVICES = list(ACC)


def rd(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def m1(acct, year):
    """Строки M-1 счёта (тыс. долл., как напечатано): {номер: значение} + итоговые и служебные строки."""
    path, col = ((ROOT / "data/milpers/m1_elements_fy2027_request_hrpt119-715.csv", "Budget Request") if year == "2027"
                 else (ROOT / "data/milpers/m1_elements_fy2026_enacted_jes.csv", "Final Bill"))
    out = {"lines": {}}
    for x in rd(path):
        if x["код_счёта"] != acct or x["столбец"] != col:
            continue
        v = int(x["значение_тыс_долл"])
        t = x["тип_строки"]
        if t == "m1_line":
            out["lines"][int(x["строка_M1"])] = v
        elif t == "health_care_contribution":
            out["hc_оф" if "OFFICER" in x["название"].upper() else "hc_рс"] = v
        elif t in ("less_reimbursables", "undistributed_adjustment", "total_title_I", "total_account"):
            out[t] = v
    return out


def es(acct):
    """Численность на конец года (чел.): {(год, категория): значение}; курсанты — сумма трёх академий."""
    out = {}
    cad = ("ye_military_academy_cadets", "ye_naval_academy_midshipmen", "ye_air_force_academy_cadets")
    for x in rd(ROOT / "data/milpers/milpers_svod_po_vidam_vs.csv"):
        if x["milpers_account"] != acct or not x["indicator"].startswith("ye_"):
            continue
        ind = x["indicator"]
        cat = {"ye_officers": "оф", "ye_enlisted": "рс", "ye_total": "итог"}.get(ind, "кур" if ind in cad else None)
        if cat == "кур":
            out[(x["year"], cat)] = out.get((x["year"], cat), 0) + int(x["value"])
        elif cat:
            out[(x["year"], cat)] = int(x["value"])
    for y in ("2025", "2026", "2027"):
        out.setdefault((y, "кур"), 0)
    return out


def raises():
    """Повышение окладов, % — набор povyshenie_oklada_fy2026_2027.csv (строится tools/dd_nabory_v11.py)."""
    return {x["id"]: float(x["значение_pct"]) for x in rd(ROOT / "data/milpers/povyshenie_oklada_fy2026_2027.csv")}


_PF = None


def pf(acct, line, year):
    """Строка Program and Financing «Приложения» (млн долл.): сумма повторяющихся строк; None — строки нет."""
    global _PF
    if _PF is None:
        _PF = {}
        for x in rd(ROOT / "data/milpers/appendix_fy2027_milpers_lines.csv"):
            if x["schedule"] == "Program and Financing":
                k = (x["account_code"], x["line"], x["year"])
                _PF[k] = _PF.get(k, 0) + int(x["value"])
    return _PF.get((acct, line, year))


def fileb(acct):
    """File B, 2025: обязательства счёта (D + R), действующие счета Казначейства, млн долл."""
    v = [Decimal(x["obligations_mln"]) for x in rd(ROOT / "data/milpers/fileb_fy2025_milpers_summary.csv")
         if x["table"] == "A_account_total" and x["account_codes"] == acct and x["funding"] == "D+R"
         and x["tas_status"] == "current"]
    assert len(v) == 1, (acct, v)
    return v[0]


_X = None


def expected():
    """Точные значения расчётной таблицы v1.1: {id: Decimal}."""
    global _X
    if _X is None:
        _X = {}
        for x in rd(CALC):
            try:
                _X[x["id"]] = Decimal(x["значение_точно"])
            except Exception:
                pass
    return _X


_LOHOME = None


def recalc(src, outdir):
    """Пересчёт книги в LibreOffice без интерфейса; возвращает путь к пересчитанной копии в outdir.

    Профиль LibreOffice — во временном каталоге (один на процесс), чтобы не трогать домашний каталог пользователя.
    """
    global _LOHOME
    if _LOHOME is None:
        _LOHOME = tempfile.mkdtemp(prefix="lo_home_")
    outdir = Path(outdir)
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    env = dict(os.environ, HOME=_LOHOME)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(outdir), str(src)],
                   check=True, capture_output=True, env=env, timeout=300)
    out = outdir / Path(src).name
    if not out.exists():
        raise SystemExit(f"LibreOffice не создал {out}")
    return out


def formula_errors(ws):
    return [(c.coordinate, c.value) for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and (c.value.startswith("#") or c.value.startswith("Err:"))]
