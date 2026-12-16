"""Общие данные тестов книги docs/methodology/svodnaya_tablica_gs_po_vidam_vs_v1.1.xlsx (табл. 3 методики «по видам ВС»,
ред. 1.1).

Исходные данные для заполнения листа «Шаблон» берутся из наборов data/ и сырой выгрузки File B независимо от расчётного
скрипта tools/po_vidam_vs.py (своё чтение и суммирование); из таблицы по счетам po_vidam_vs_fy2025_v1.1_scheta.csv берутся
только признаки счёта (вид ВС, «в т. ч.», статья, охват формой OP-8, наименование) — классификация, а не числа. Ожидаемые
значения — расчётная таблица data/reconciliation/po_vidam_vs_fy2025_v1.1.csv и табл. 3 в md. Пересчёт книги — LibreOffice
без интерфейса (профиль во временном каталоге).
"""
import csv
import os
import re
import shutil
import subprocess
import tempfile
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "docs/methodology/svodnaya_tablica_gs_po_vidam_vs_v1.1.xlsx"
CALC = ROOT / "data/reconciliation/po_vidam_vs_fy2025_v1.1.csv"
SCH = ROOT / "data/reconciliation/po_vidam_vs_fy2025_v1.1_scheta.csv"
MD = ROOT / "data/reconciliation/svodnaya_tablica_gs_vs_fy2025_v1.1.md"
SHEET, TPL = "2025 фин. г.", "Шаблон"
SERV = ["СВ", "ВМС", "МП", "ВВС", "КС", "ОМО", "МО"]
CLS = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
D = Decimal


def rd(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def r1(x):
    """Арифметическое округление до 0,1 (как civcalc.r)."""
    return D(str(x)).quantize(D("0.1"), rounding=ROUND_HALF_UP)


_X = None


def expected():
    """Точные значения расчётной таблицы ред. 1.1: {id: Decimal}."""
    global _X
    if _X is None:
        _X = {}
        for x in rd(CALC):
            if x["значение_точно"] not in ("", None):
                _X[x["id"]] = D(x["значение_точно"])
    return _X


def md_table():
    """Табл. 3 из md: {номер строки: [7 ячеек как напечатаны]}."""
    out = {}
    for ln in MD.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 9 and c[0] and c[0] != "№" and not c[0].startswith(":"):
            out[c[0]] = c[2:]
    return out


def md_num(s):
    s = s.replace(" ", "").replace(" ", "").replace(",", ".").replace("−", "-")
    try:
        return D(s)
    except Exception:
        return s


# ----------------------------------------------------------------------------- независимая загрузка исходных данных
def accounts():
    """Признаки счетов (классификация) — из таблицы по счетам."""
    return [{k: x[k] for k in ("счёт", "наименование", "вид_ВС", "в_т_ч", "статья", "форма_OP8")} for x in rd(SCH)]


def appendix(accs):
    """«Приложение к бюджету на 2027 фин. г.»: численность (1001, 2001, 3001), классы 11.1–13.0 (у фондов — прямые и
    возмездные, у прочих счетов — прямые), строка 99.0 возмездных — 2025–2027; строка 99.9 — 2025; печатная страница."""
    fund = {a["счёт"] for a in accs if a["статья"] == "Фонд"}
    out = defaultdict(lambda: defaultdict(int))
    page = {}
    for x in rd(ROOT / "data/appendix/appendix_fy2027_civilian_by_account.csv"):
        a, y, ln, b = x["account_code"], x["year"], x["line"], x["block"]
        tr, sf = x["id_code"].split("-")[2], x["id_code"].split("-")[-1]
        if tr != "0" or sf != "051":
            continue
        v = int(x["value"])
        if ln in ("1001", "2001", "3001"):
            out[a][(ln, y)] += v
            page.setdefault(a, x["printed_page"])
        elif ln in CLS and (b == "direct" or (b == "reimbursable" and a in fund)):
            out[a][("cls", y)] += v
            page.setdefault(a, x["printed_page"])
        elif ln == "99.0" and b == "reimbursable":
            out[a][("r99", y)] += v
    a999 = {}
    for x in rd(ROOT / "data/appendix/appendix_fy2027_oc_emp_all_lines.csv"):
        if x["line"] == "99.9" and x["year"] == "2025" and x["id_code"].split("-")[2] == "0":
            a999[x["account_code"]] = a999.get(x["account_code"], 0) + int(x["value"])
    return out, a999, page


def fileb_raw_path():
    man = rd(ROOT / "data/usaspending/fileb_raw_manifest.csv")
    f = next(x["file"] for x in man if "fy2025_dod_097" in x["file"] and x["file"].endswith(".csv"))
    return ROOT / f


def fileb():
    """Сырая выгрузка File B, 2025 фин. г.: по единице (счёт; 097-4930 — подсчёт), млн долл. Множество J по строкам:
    подфункция 051, без строк с кодом передающего ведомства 069 (счета «Содержания военнослужащих», 097-0041 и 097-8335
    в перечне счетов нет). Истекшие счета — не X и окончание доступности < 2025. «Все классы» — все строки единицы
    (действующие счета) — для сверки 5."""
    out = defaultdict(lambda: defaultdict(lambda: D(0)))
    with open(fileb_raw_path(), encoding="utf-8", newline="") as f:
        for x in csv.DictReader(f):
            fa, sb = x["federal_account_symbol"], x["sub_account_code"]
            u = f"{fa}.{sb}" if fa == "097-4930" else fa
            obl = D(x["obligations_incurred"] or 0) / D(10 ** 6)
            end = x["ending_period_of_availability"]
            cur = x["availability_type_code"] == "X" or (end != "" and int(end) >= 2025)
            if cur:
                out[u]["all_cur"] += obl
            oc = x["object_class_code"]
            if oc not in CLS or x["budget_subfunction"] != "Department of Defense-Military" \
                    or x["allocation_transfer_agency_identifier_code"] == "069":
                continue
            out[u]["fb"] += obl
            if x["direct_or_reimbursable_funding_source"] == "D":
                out[u]["fbD"] += obl
            if not cur:
                out[u]["fbE"] += obl
            if oc in ("11.1", "11.3"):
                out[u]["fb113"] += obl
            elif oc == "11.5":
                out[u]["fb115"] += obl
            elif oc == "12.1":
                out[u]["fb121"] += obl
    return out


def raises():
    """Повышение окладов гражданских служащих с 1 января, %: docs/knowledge_base_v1.2.md, табл. 8.1."""
    txt = (ROOT / "docs/knowledge_base_v1.2.md").read_text(encoding="utf-8").replace("\xa0", " ")
    lines = txt.splitlines()
    hi = next(i for i, ln in enumerate(lines) if ln.startswith("| Год |") and "2017" in ln)
    years = [re.sub(r"[^\d]", "", c) for c in lines[hi].strip().strip("|").split("|")][1:]
    row = next(ln for ln in lines[hi:hi + 12] if ln.startswith("| Гражданские служащие |"))
    vals = [re.sub(r"[^\d,]", "", c).replace(",", ".") for c in row.strip().strip("|").split("|")][1:]
    return {int(y): float(v) for y, v in zip(years, vals)}


def service_inputs():
    """Ввод 1: обзорный том (с. 86 файла), военнослужащие («Приложение», с. 235), сводная форма OP-8 МО (с. 127 файла),
    контрольный итог File B («Методика определения ассигнований», вариант Р)."""
    ovw_map = {"Army": "СВ", "Navy": "ВМС", "Air Force": "ВВС", "Defense-Wide": "ОМО", "DoD": "МО"}
    ovw = {ovw_map[x["org"]]: int(x["c_fte"]) for x in rd(ROOT / "data/op8/fte_by_component_fy2025.csv")
           if x["dimension"] == "service" and x["year"] == "2025"}
    mil = {x["вид_ВС"]: int(x["значение"]) for x in rd(ROOT / "data/milpers/voennosl_po_vidam_vs_fy2025.csv")
           if x["год"] == "2025"}
    op8 = {x["row"]: x for x in rd(ROOT / "data/op8/dod_summary_fy2025.csv") if x["org"] == "DoD" and x["year"] == "2025"
           and x["funding"] == "T"}
    o = {"op8_T1c": int(op8["T1"]["c_fte"]), "op8_T2c": int(op8["T2"]["c_fte"]), "op8_T3a": int(op8["T3"]["a_begin"]),
         "op8_T3b": int(op8["T3"]["b_end"]), "op8_T1d": int(op8["T1"]["d_basic"]), "op8_T3c": int(op8["T3"]["c_fte"]),
         "op8_T3k": int(op8["T3"]["k_comp_benefits"]), "op8_T4c": int(op8["T4"]["c_fte"])}
    ctl = next(D(x["итого_11_1_13_0"]) for x in rd(ROOT / "data/reconciliation/fileb_distribution_fy2025_v1.1.csv")
               if x["id"] == "Р.TOTAL.DR")
    return ovw, mil, o, ctl


# ----------------------------------------------------------------------------- книга
def locate(ws):
    """Раскладка листа года по содержимому: ключи столбца A, номера строк табл. 3, контроль, заголовок ввода 2."""
    loc = {"key": {}, "t3": {}, "ctl": {}, "acc_cols": {}}
    in_t3 = False
    for r in range(1, ws.max_row + 1):
        a, b = ws.cell(r, 1).value, ws.cell(r, 2).value
        if isinstance(a, str) and a.startswith(("п:", "в1:", "σ:")):
            loc["key"][a] = r
        elif a == "№" and b == "Показатель":
            in_t3 = True
        elif a == "№" and b == "Проверка":
            in_t3 = False
        elif in_t3 and isinstance(a, str) and re.fullmatch(r"\d+(\.\d+)?", a):
            loc["t3"][a] = r
        elif isinstance(a, str) and re.fullmatch(r"К\d+", a):
            loc["ctl"][a] = r
        elif b == "Итог контроля (ошибки ввода)":
            loc["res"] = r
        elif isinstance(a, str) and a.startswith("Счёт (097-4930"):
            loc["acc_h"] = r
            for c in range(1, ws.max_column + 1):
                h = ws.cell(r, c).value
                if h:
                    loc["acc_cols"][h] = c
    loc["acc0"] = loc["acc_h"] + 1
    return loc


ACC_HDR = {  # ключ ввода 2 → заголовок столбца книги
    "acc": "Счёт (097-4930 — по подсчёту)", "name": "Наименование", "svc": "Вид ВС (СВ, ВМС, ВВС, ОМО)", "sub": "в т. ч. (МП, КС)",
    "art": "Статья", "op8": "Форма OP-8", "pg": "С. «Приложения»", "n1_0": "1001, t", "n2_0": "2001, t", "n3_0": "3001, t",
    "cl_0": "Классы 11.1–13.0, t, млн долл.¹", "r99_0": "99.0 возмездных, t", "n1_1": "1001, t + 1", "n2_1": "2001, t + 1",
    "n3_1": "3001, t + 1", "cl_1": "Классы, t + 1¹", "r99_1": "99.0 возм., t + 1", "n1_2": "1001, t + 2", "n2_2": "2001, t + 2",
    "n3_2": "3001, t + 2", "cl_2": "Классы, t + 2¹", "r99_2": "99.0 возм., t + 2", "a999": "99.9, t (все классы)",
    "fb": "File B: классы 11.1–13.0, D + R, млн долл.", "fbD": "в т. ч. прямые (D)", "fbE": "в т. ч. истекшие счета",
    "fb113": "11.1 + 11.3", "fb115": "11.5", "fb121": "12.1", "fbAll": "File B: все классы, действующие счета",
    "c": "Стоимость содержания, тыс. долл. (сверка 4)", "s4": "Сверка 4", "d5": "Сверка 5: File B − 99.9, млн долл.",
    "s5": "Сверка 5"}


def fill_template(ws, data=None):
    """Заполнить лист «Шаблон» исходными данными 2025 фин. г. (независимая загрузка); возвращает (loc, data)."""
    loc = locate(ws)
    if data is None:
        accs = accounts()
        app, a999, page = appendix(accs)
        fb = fileb()
        ovw, mil, op8, ctl = service_inputs()
        g = raises()
        data = dict(accs=accs, app=app, a999=a999, page=page, fb=fb, ovw=ovw, mil=mil, op8=op8, ctl=ctl, g=g)
    accs, app, a999, page, fb = data["accs"], data["app"], data["a999"], data["page"], data["fb"]
    K = loc["key"]
    ws.cell(K["п:t"], 4).value = 2025
    for k, y in (("g0", 2025), ("g1", 2026), ("g2", 2027)):
        ws.cell(K["п:" + k], 4).value = data["g"][y]
    col = {s: 4 + i for i, s in enumerate(SERV)}
    for s, v in data["ovw"].items():
        ws.cell(K["в1:ovw"], col[s]).value = v
    for s, v in data["mil"].items():
        ws.cell(K["в1:mil"], col[s]).value = v
    for k, v in data["op8"].items():
        ws.cell(K["в1:" + k], col["МО"]).value = v
    ws.cell(K["в1:ctlF"], col["МО"]).value = float(data["ctl"])
    # E2 (раздел 6, п. 2): оборотный фонд ВМС — N2001_t × классы_{t+1} / N2001_{t+1} / (1 + g_{t+1}) − классы_t
    nw = app["097-4930.002"]
    gfy1 = 0.25 * data["g"][2025] / 100 + 0.75 * data["g"][2026] / 100
    ws.cell(K["в1:E2"], col["ВМС"]).value = nw[("2001", "2025")] * nw[("cls", "2026")] / nw[("2001", "2026")] / (1 + gfy1) \
        - nw[("cls", "2025")]
    C = {k: loc["acc_cols"][h] for k, h in ACC_HDR.items()}
    for i, a in enumerate(accs):
        r = loc["acc0"] + i
        u = a["счёт"]
        ap, f = app.get(u, {}), fb.get(u, {})
        vals = {"acc": u, "name": a["наименование"], "svc": a["вид_ВС"], "sub": a["в_т_ч"] or None, "art": a["статья"],
                "op8": a["форма_OP8"], "pg": page.get(u), "a999": a999.get(u)}
        for j, y in enumerate(("2025", "2026", "2027")):
            vals[f"n1_{j}"] = ap.get(("1001", y), 0)
            vals[f"n2_{j}"] = ap.get(("2001", y), 0)
            vals[f"n3_{j}"] = ap.get(("3001", y), 0)
            vals[f"cl_{j}"] = ap.get(("cls", y), 0)
            vals[f"r99_{j}"] = ap.get(("r99", y), 0)
        for k in ("fb", "fbD", "fbE", "fb113", "fb115", "fb121"):
            vals[k] = float(f.get(k, D(0)))
        vals["fbAll"] = float(f.get("all_cur", D(0)))
        for k, v in vals.items():
            ws.cell(r, C[k]).value = v
    return loc, data


_LOHOME = None


def recalc(srcs, outdir):
    """Пересчёт книг в LibreOffice без интерфейса (один запуск на список); возвращает пути пересчитанных копий."""
    global _LOHOME
    if _LOHOME is None:
        _LOHOME = tempfile.mkdtemp(prefix="lo_home_")
    srcs = [Path(s) for s in ([srcs] if isinstance(srcs, (str, Path)) else srcs)]
    outdir = Path(outdir)
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    env = dict(os.environ, HOME=_LOHOME)
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(outdir)] + [str(s) for s in srcs],
                   check=True, capture_output=True, env=env, timeout=900)
    outs = [outdir / s.name for s in srcs]
    for o in outs:
        if not o.exists():
            raise SystemExit(f"LibreOffice не создал {o}")
    return outs


def formula_errors(wb):
    return [(ws.title, c.coordinate, c.value) for ws in wb for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and (c.value.startswith("#") or c.value.startswith("Err:"))]
