"""File B (USAspending.gov), 2025 фин. г., период 12: обязательства по действующим и истекшим счетам Казначейства (TAS).

Запуск (сырая выгрузка загружена из сети — только с ключом -I, путь передаётся аргументом):
  python3 -I tools/fileb_expired_tas.py \
      sources/usaspending/raw/fy2025_dod_097/FY2025P01-P12_All_TAS_AccountBreakdownByPA-OC_2026-12-03_H17M55S58_1.csv
Результат: data/reconciliation/fileb_expired_tas_fy2025.csv (длинный формат: одна строка — один показатель).

Исходные данные
  1) сырая выгрузка File B МО за 2025 фин. г. (26 968 строк данных; SHA-256 сверяется с data/usaspending/fileb_raw_manifest.csv);
  2) data/appendix/appendix_fy2027_oc_emp_all_lines.csv — «Приложение к бюджету на 2027 фин. г.», таблица Object
     Classification, строка 99.9 «Total new obligations, unexpired accounts», столбец «2025 actual» (year = 2025), млн долл.;
     оборотный фонд 097-4930 — по подсчетам 097-4930.001…005 (в File B — sub_account_code 001…005);
  3) data/reconciliation/fileb_distribution_fy2025_v1.1.csv — контрольные суммы (строки Р.TOTAL.DR, Р.NOFUNDS.DR) и состав
     счетов статей бюджета (столбец «счета» строк Р.*.DR);
  4) data/op8/dod_summary_fy2025.csv — сводная форма OP-8 МО, 2025 фин. г. (факт), funding = T: T5 k, T3 k, BFP.

Признак TAS для 2025 фин. г.: действующий (unexpired), если availability_type_code = X (бессрочные средства) или
ending_period_of_availability ≥ 2025; иначе — истекший (expired). Скрипт проверяет правило на данных (раздел П0): у строк с типом
не X период доступности заполнен, у строк X пуст; начало ≤ конец; начало не позже 2025; период в поле TAS совпадает с полями.

Множество J (вариант Р): budget_subfunction = «Department of Defense-Military», кроме 22 счетов «Содержания военнослужащих»,
097-0041, 097-8335 и строк с allocation_transfer_agency_identifier_code = 069 (Министерство транспорта); классы 11.1, 11.3,
11.5, 11.8, 12.1, 13.0. Фонды: 097-4930 (подсчета 001–005), 097-4931, 097-4932, 097-4950, 097-4555.

Разделы: П0 — проверка признака; А — счета с обязательствами по всем классам > 500 млн долл. против строки 99.9;
Б — классы 11.1–13.0 по J (всего / действующие / истекшие; счета ассигнований и фонды; D, R; кассовые расходы; 10 счетов);
В — истекшие TAS по статьям бюджета; Г — сопоставление с формой OP-8.
Суммы — Decimal, млн долл. (точно, 8 знаков); % = A / B × 100; разница = A − B. Для текста — civcalc.r() (арифметическое
округление, один знак после запятой). Год: File B и «Приложение» (2025 actual) — факт 2025 фин. г.; форма OP-8 — факт 2025.
"""
import argparse
import csv
import hashlib
import importlib.util
import re
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("civcalc", ROOT / "tools" / "civcalc.py")
civcalc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(civcalc)
r = civcalc.r
D = Decimal
Z = D(0)
MLN = D(1000000)

F_APP = "data/appendix/appendix_fy2027_oc_emp_all_lines.csv"
F_APPACC = "data/appendix/appendix_fy2027_accounts.csv"
F_DIST = "data/reconciliation/fileb_distribution_fy2025_v1.1.csv"
F_OP8 = "data/op8/dod_summary_fy2025.csv"
F_MAN = "data/usaspending/fileb_raw_manifest.csv"
OUT = "data/reconciliation/fileb_expired_tas_fy2025.csv"

FY = 2025
CLS = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
CLS_NO118 = ("11.1", "11.3", "11.5", "12.1", "13.0")
SUBF_051 = "Department of Defense-Military"
MILPERS = ["017-1000", "017-1001", "017-1002", "017-1003", "017-1105", "017-1108", "017-1405", "017-1453", "021-1004",
           "021-1005", "021-1006", "021-2010", "021-2060", "021-2070", "057-1007", "057-1008", "057-1009", "057-1010",
           "057-3500", "057-3510", "057-3700", "057-3850"]
assert len(MILPERS) == 22
EXCL_EXTRA = ["097-0041", "097-8335"]
ATA_EXCL = "069"
FUNDS = ["097-4930", "097-4931", "097-4932", "097-4950", "097-4555"]
THRESH = D(500)                       # млн долл., все классы, File B (действующие + истекшие TAS)
TOL = (D("0.1"), D("1"))              # %, |отклонение| ≤ допуска
ST_LAB = {"cur": "действующие TAS", "exp": "истекшие TAS", "all": "все TAS"}
FS_LAB = {"D": "прямое (D)", "R": "возмездное (R)", "DR": "D + R"}
YS = "2025 фин. г. — факт"
DOC_FB = "USAspending.gov, File B, 2025 фин. г., период 12 (выгрузка 03.12.2026)"
DOC_APP = "«Приложение к бюджету правительства США на 2027 фин. г.», глава Department of War, Object Classification, 2025 actual"
DOC_OP8 = "сводная форма OP-8 МО, «Обзор статьи „БП и МТО войск“» на 2027 фин. г., 2025 фин. г. (факт), с. 127 файла"


def q(v, places=8):
    return format(v.quantize(D(1).scaleb(-places)), "f") if v is not None else ""


def pct(a, b):
    return (a - b) / b * 100 if b else None


def share(a, b):
    return a / b * 100 if b else None


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def status_of(x):
    """Признак TAS для 2025 фин. г.: 'cur' — действующий, 'exp' — истекший."""
    if x["availability_type_code"] == "X":
        return "cur"
    return "cur" if int(x["ending_period_of_availability"]) >= FY else "exp"


def unit_of(fa, sub):
    return f"{fa}.{sub}" if fa == "097-4930" else fa


def lines_txt(lines):
    if not lines:
        return "строк 0"
    lines = sorted(lines)
    if len(lines) <= 12:
        return f"строк {len(lines)}: " + ", ".join(map(str, lines))
    return f"строк {len(lines)} (стр. {lines[0]}–{lines[-1]})"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("raw", help="сырая выгрузка File B МО, 2025 фин. г. (CSV)")
    ap.add_argument("--out", default=str(ROOT / OUT))
    a = ap.parse_args()
    RAW = rel(a.raw)
    RAW_SHORT = "сырая выгрузка File B МО (" + Path(a.raw).name + ")"

    # ------------------------------------------------------------------ контроль файла по манифесту
    h = hashlib.sha256()
    with open(a.raw, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    man = {Path(x["file"]).name: x for x in csv.DictReader(open(ROOT / F_MAN, encoding="utf-8", newline=""))}
    m = man.get(Path(a.raw).name)
    assert m and m["sha256"] == h.hexdigest(), "SHA-256 выгрузки не совпадает с манифестом"

    # ------------------------------------------------------------------ чтение выгрузки
    rows = []
    chk = defaultdict(int)
    chk_lines = defaultdict(list)
    with open(a.raw, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        for x in rd:
            t, b, e = x["availability_type_code"], x["beginning_period_of_availability"], x["ending_period_of_availability"]
            tas = x["treasury_account_symbol"]
            chk["rows"] += 1
            if t == "X":
                chk["X"] += 1
                if b or e:
                    chk["X_with_period"] += 1
                    chk_lines["X_with_period"].append(rd.line_num)
                if "-X-" not in tas:
                    chk["tas_mismatch"] += 1
                    chk_lines["tas_mismatch"].append(rd.line_num)
            else:
                if t:
                    chk["type_other"] += 1
                    chk_lines["type_other"].append(rd.line_num)
                if not b or not e:
                    chk["nonX_empty_period"] += 1
                    chk_lines["nonX_empty_period"].append(rd.line_num)
                    continue
                if int(b) > int(e):
                    chk["beg_gt_end"] += 1
                    chk_lines["beg_gt_end"].append(rd.line_num)
                if int(b) > FY:
                    chk["beg_gt_fy"] += 1
                    chk_lines["beg_gt_fy"].append(rd.line_num)
                if f"-{b}/{e}-" not in tas and not (b == e and f"-{e}-" in tas):
                    chk["tas_mismatch"] += 1
                    chk_lines["tas_mismatch"].append(rd.line_num)
            st = status_of(x)
            fa, sub = x["federal_account_symbol"], x["sub_account_code"]
            oc, fs = x["object_class_code"], x["direct_or_reimbursable_funding_source"]
            ata = x["allocation_transfer_agency_identifier_code"]
            obl = D(x["obligations_incurred"] or 0)
            out = D(x["gross_outlay_amount_FYB_to_period_end"] or 0)
            in_j = (x["budget_subfunction"] == SUBF_051 and fa not in MILPERS and fa not in EXCL_EXTRA and ata != ATA_EXCL
                    and oc in CLS)
            rows.append({"line": rd.line_num, "fa": fa, "sub": sub, "unit": unit_of(fa, sub), "tas": tas, "st": st,
                         "end": e, "oc": oc, "fs": fs, "ata": ata, "obl": obl, "out": out, "j": in_j,
                         "fund": fa in FUNDS, "name": x["federal_account_name"], "subf": x["budget_subfunction"]})
    assert chk["rows"] == len(rows) == int(m["data_rows"]) == 26968, chk["rows"]
    # правило применимо ко всем строкам: у строк не X период заполнен, у строк X — пуст, TAS согласован с полями
    for k in ("X_with_period", "type_other", "nonX_empty_period", "beg_gt_end", "beg_gt_fy", "tas_mismatch"):
        assert chk[k] == 0, (k, chk_lines[k][:10])
    # строки J без признака D/R (не должно быть)
    assert all(x["fs"] in ("D", "R") for x in rows if x["j"])
    # 017-4557 (фонд, не включённый в перечень) — классы 11.1–13.0 нулевые по любому признаку
    for st in ("cur", "exp"):
        assert sum((x["obl"] for x in rows if x["fa"] == "017-4557" and x["oc"] in CLS and x["st"] == st), Z) == 0

    OUTR = []

    def add(rid, section, ind, obj, value, unit, src, formula="", status=YS, note="", places=None):
        if value is None:
            exact, txt, bln = "", "", ""
        elif unit == "млн долл.":
            exact, txt, bln = q(value, places or 8), r(value, 1), r(value / 1000, 1)
        elif unit == "%":
            exact, txt, bln = q(value, places or 6), r(value, 1), ""
        else:
            exact, txt, bln = str(value), r(value, 0), ""
        OUTR.append({"id": rid, "раздел": section, "показатель": ind, "счёт_или_разрез": obj, "статус_года": status,
                     "формула": formula, "значение_точно": exact, "для_текста": txt, "единица": unit,
                     "для_текста_млрд_долл": bln, "источник": src, "примечание": note})

    def summ(pred, field="obl"):
        sel = [x for x in rows if pred(x)]
        return sum((x[field] for x in sel), Z) / MLN, [x["line"] for x in sel]

    # ------------------------------------------------------------------ П0. Проверка признака
    S = "П0. Признак «действующий / истекший» TAS"
    rule = ("действующий, если availability_type_code = X или ending_period_of_availability ≥ 2025; иначе истекший")
    add("П0.1", S, "строк данных в выгрузке", "все строки", chk["rows"], "строк", f"{RAW}; SHA-256 {h.hexdigest()} = {F_MAN}")
    add("П0.2", S, "строк с availability_type_code = X (бессрочные), период доступности пуст", "все строки", chk["X"], "строк",
        f"{RAW}, поля availability_type_code, beginning/ending_period_of_availability", note="из них с заполненным периодом — 0")
    add("П0.3", S, "строк с пустым availability_type_code и заполненными началом и концом периода", "все строки",
        chk["rows"] - chk["X"], "строк", f"{RAW}, те же поля",
        note="других значений availability_type_code нет; строк не X с пустым периодом — 0; начало > конца — 0; "
             "начало позже 2025 — 0; период в treasury_account_symbol совпадает с полями во всех строках")
    for st in ("cur", "exp"):
        v, ln = summ(lambda x, st=st: x["st"] == st)
        add(f"П0.4.{st}", S, f"обязательства, все классы и счета выгрузки: {ST_LAB[st]}", "все строки", v, "млн долл.",
            f"{RAW}: {rule}; столбец obligations_incurred; {lines_txt(ln)}", "Σ obligations_incurred / 10^6")
        add(f"П0.5.{st}", S, f"строк: {ST_LAB[st]}", "все строки", len(ln), "строк", f"{RAW}: {rule}")
    ends = defaultdict(lambda: [0, Z])
    for x in rows:
        k = "X" if not x["end"] else x["end"]
        ends[k][0] += 1
        ends[k][1] += x["obl"]
    for k in sorted(ends, key=lambda s: (s == "X", s)):
        add(f"П0.6.{k}", S, f"обязательства, все классы: ending_period_of_availability = {k}", "все строки",
            ends[k][1] / MLN, "млн долл.", f"{RAW}, поле ending_period_of_availability = {k}",
            "Σ obligations_incurred / 10^6", note=f"строк {ends[k][0]}; признак — {'действующий' if k == 'X' or int(k) >= FY else 'истекший'}")

    # ------------------------------------------------------------------ А. Счета > 500 млн долл. против строки 99.9
    S = "А. Счета с обязательствами File B по всем классам > 500 млн долл.: действующие TAS против строки 99.9 «Приложения»"
    app_rows = list(csv.DictReader(open(ROOT / F_APP, encoding="utf-8", newline="")))
    APP = defaultdict(list)
    APP99 = {}                         # строки 99.0 (direct / reimbursable), 2025 actual — для расшифровки отклонений
    for i, x in enumerate(app_rows, start=2):
        if x["line"] == "99.9" and x["schedule"] == "Object Classification" and x["year"] == "2025":
            assert x["line_title"] == "Total new obligations, unexpired accounts" and x["column_header"] == "2025 actual"
            APP[x["account_code"]].append((i, x))
        if x["line"] == "99.0" and x["schedule"] == "Object Classification" and x["year"] == "2025" \
                and x["id_code"].split("-")[-3] == "0":
            APP99[(x["account_code"], x["block"])] = (i, D(x["value"]))
    APPACC = defaultdict(list)         # перечень таблиц Program and Financing главы
    for i, x in enumerate(csv.DictReader(open(ROOT / F_APPACC, encoding="utf-8", newline="")), start=2):
        APPACC[x["account_code"]].append((i, x))
    U = defaultdict(lambda: {"cur": Z, "exp": Z, "lines": [], "name": "", "ata": Z, "subf": "", "curD": Z, "curR": Z})
    for x in rows:
        u = U[x["unit"]]
        u[x["st"]] += x["obl"]
        if x["st"] == "cur" and x["fs"] in ("D", "R"):
            u["cur" + x["fs"]] += x["obl"]
        u["lines"].append(x["line"])
        u["name"] = x["name"]
        u["subf"] = x["subf"]
        if x["ata"]:
            u["ata"] += x["obl"]
    big = sorted((k for k, u in U.items() if (u["cur"] + u["exp"]) / MLN > THRESH),
                 key=lambda k: -(U[k]["cur"] + U[k]["exp"]))
    cnt = {(c, t): 0 for c in ("cur", "all") for t in TOL}
    n_cmp, no_app = 0, []
    devs = []
    for k in big:
        u = U[k]
        cur, exp = u["cur"] / MLN, u["exp"] / MLN
        tot = cur + exp
        fa, _, sub = k.partition(".")
        flt = f"federal_account_symbol = {fa}" + (f", sub_account_code = {sub}" if sub else "")
        src = f"{RAW}: {flt}; все классы и признаки D/R; столбец obligations_incurred; {lines_txt(u['lines'])}"
        note_ata = (f"в т. ч. строки с allocation_transfer_agency_identifier_code (передача средств): {r(u['ata'] / MLN, 1)} млн долл."
                    if u["ata"] else "")
        obj = f"{k} {u['name']}"
        add(f"А.{k}.cur", S, "обязательства File B, все классы, действующие TAS", obj, cur, "млн долл.",
            src + "; " + rule, "Σ obligations_incurred (действующие TAS) / 10^6", note=note_ata)
        add(f"А.{k}.exp", S, "обязательства File B, все классы, истекшие TAS", obj, exp, "млн долл.",
            src + "; ending_period_of_availability ≤ 2024", "Σ obligations_incurred (истекшие TAS) / 10^6")
        add(f"А.{k}.all", S, "обязательства File B, все классы, все TAS", obj, tot, "млн долл.", src, "А.cur + А.exp",
            note=f"подфункция: {u['subf']}")
        cands = [c for c in APP.get(k, []) if c[1]["id_code"].split("-")[-3] == "0"] if APP.get(k) else []
        dup = len(APP.get(k, [])) > 1
        if not cands:
            no_app.append(k)
            pf = [c for c in APPACC.get(k, []) if c[1]["transmittal_code"] == "0"]
            if pf:
                ln_pf, px = pf[0]
                why = (f"счёт есть в перечне таблиц Program and Financing ({F_APPACC}, строка {ln_pf}: с. {px['pf_page']} файла / "
                       f"{px['pf_printed_page']} печ.), но has_object_classification = {px['has_object_classification']} — "
                       "таблицы Object Classification в «Приложении» нет")
            else:
                why = (f"счёта нет в перечне 186 таблиц Program and Financing главы Department of War ({F_APPACC})")
            add(f"А.{k}.app", S, "строка 99.9 «Приложения», 2025 actual", obj, None, "млн долл.", f"{F_APP}; {F_APPACC}",
                note=why + "; сравнение невозможно")
            continue
        assert len(cands) == 1, k
        ln, ax = cands[0]
        app = D(ax["value"])
        n_cmp += 1
        asrc = (f"{F_APP}, строка {ln} (account_code {ax['account_code']}, id_code {ax['id_code']}, line 99.9, 2025 actual); "
                f"{ax['file']}, с. {ax['page']} файла / {ax['printed_page']} печ.")
        add(f"А.{k}.app", S, "строка 99.9 «Total new obligations, unexpired accounts», 2025 actual", obj, app, "млн долл.", asrc,
            "значение «Приложения» (млн долл., целые)",
            note=("в наборе также строка законодательного предложения (id_code …-4-…, 0) — не используется" if dup else "")
            + ("; " + ax["note"] if ax["note"] else ""))
        d_cur, p_cur, p_all = cur - app, pct(cur, app), pct(tot, app)
        add(f"А.{k}.d_cur", S, "отклонение: действующие TAS − 99.9", obj, d_cur, "млн долл.",
            f"строки А.{k}.cur, А.{k}.app", "А.cur − А.app")
        add(f"А.{k}.p_cur", S, "отклонение: (действующие TAS − 99.9) / 99.9", obj, p_cur, "%",
            f"строки А.{k}.cur, А.{k}.app", "(А.cur − А.app) / А.app × 100")
        add(f"А.{k}.p_all", S, "отклонение: (все TAS − 99.9) / 99.9", obj, p_all, "%",
            f"строки А.{k}.all, А.{k}.app", "(А.all − А.app) / А.app × 100")
        devs.append((k, d_cur, p_cur, p_all, exp))
        if p_cur is not None and abs(p_cur) > TOL[0]:
            parts = []
            for fs, blk in (("D", "direct"), ("R", "reimbursable")):
                ap99 = APP99.get((k, blk))
                parts.append(f"{fs}: File B {r(u['cur' + fs] / MLN, 1)} против 99.0 {blk} "
                             + (f"{r(ap99[1], 0)} (строка {ap99[0]})" if ap99 else "— нет строки"))
            row_p = next(z for z in OUTR if z["id"] == f"А.{k}.p_cur")
            row_p["примечание"] = ("|отклонение| > 0,1 %; расшифровка по признаку, действующие TAS, млн долл.: " + "; ".join(parts)
                                   + "; округление «Приложения» до 1 млн долл. — до ±0,5 млн долл.")
        for t in TOL:
            if p_cur is not None and abs(p_cur) <= t:
                cnt[("cur", t)] += 1
            if p_all is not None and abs(p_all) <= t:
                cnt[("all", t)] += 1
    S2 = "А.И. Итог по счетам раздела А"
    add("А.И.n", S2, "счетов (подсчетов 097-4930) с обязательствами File B по всем классам > 500 млн долл.", "все счета выгрузки",
        len(big), "счетов", f"строки А.*.all", note="097-4930 — по подсчетам 001–005")
    add("А.И.n_cmp", S2, "из них со строкой 99.9 в «Приложении» (сравниваемые)", "все счета выгрузки", n_cmp, "счетов",
        f"строки А.*.app; {F_APP}")
    add("А.И.n_noapp", S2, "из них без строки 99.9 в наборе «Приложения»", "все счета выгрузки", len(no_app), "счетов",
        f"строки А.*.app", note="; ".join(f"{k} {U[k]['name']} ({r((U[k]['cur'] + U[k]['exp']) / MLN, 1)})" for k in no_app))
    for c, lab in (("cur", "действующие TAS − 99.9"), ("all", "все TAS − 99.9")):
        for t in TOL:
            add(f"А.И.{c}.{t}", S2, f"счетов с |{lab}| ≤ {r(t, 1)} % от 99.9", f"из {n_cmp} сравниваемых", cnt[(c, t)],
                "счетов", f"строки А.*.p_{c}", f"|А.p_{c}| ≤ {r(t, 1)} %")
    s_cur = sum((d[1] for d in devs), Z)
    add("А.И.d_cur", S2, "сумма отклонений «действующие TAS − 99.9» по сравниваемым счетам", f"{n_cmp} счетов", s_cur,
        "млн долл.", "строки А.*.d_cur", "Σ А.d_cur")
    worst = sorted(devs, key=lambda d: -abs(d[2]))[:5]
    add("А.И.worst", S2, "наибольшие |отклонения| «действующие TAS − 99.9», %", "5 счетов", None, "%", "строки А.*.p_cur",
        note="; ".join(f"{d[0]}: {r(d[2], 1)} % ({r(d[1], 1)} млн долл.)" for d in worst))

    # ------------------------------------------------------------------ Б. Классы 11.1–13.0 по множеству J
    S = "Б. Классы 11.1–13.0 по множеству J (вариант Р)"
    jdef = ("множество J (вариант Р): budget_subfunction = Department of Defense-Military, кроме 22 счетов «Содержания "
            "военнослужащих», 097-0041, 097-8335 и строк с allocation_transfer_agency_identifier_code = 069; "
            "object_class_code ∈ {11.1, 11.3, 11.5, 11.8, 12.1, 13.0}")
    dist = {x["id"]: x for x in csv.DictReader(open(ROOT / F_DIST, encoding="utf-8", newline=""))}
    dist_line = {x_id: i for i, x_id in enumerate(dist, start=2)}
    CTRL_T, CTRL_NF = D(dist["Р.TOTAL.DR"]["итого_11_1_13_0"]), D(dist["Р.NOFUNDS.DR"]["итого_11_1_13_0"])
    GRP = {"J": ("все счета J (с фондами)", lambda x: True), "NF": ("счета ассигнований (без фондов)", lambda x: not x["fund"]),
           "F": ("оборотные и управленческие фонды", lambda x: x["fund"])}
    FS = {"D": lambda x: x["fs"] == "D", "R": lambda x: x["fs"] == "R", "DR": lambda x: True}
    ST = {"cur": lambda x: x["st"] == "cur", "exp": lambda x: x["st"] == "exp", "all": lambda x: True}
    B = {}
    for g, (glab, gp) in GRP.items():
        for fs, fp in FS.items():
            for st, sp in ST.items():
                for fld, flab in (("obl", "обязательства"), ("out", "кассовые расходы")):
                    v, ln = summ(lambda x: x["j"] and gp(x) and fp(x) and sp(x), fld)
                    B[(g, fs, st, fld)] = v
                    col = "obligations_incurred" if fld == "obl" else "gross_outlay_amount_FYB_to_period_end"
                    add(f"Б.{g}.{fs}.{st}.{fld}", S, f"{flab}, классы 11.1–13.0, {ST_LAB[st]}", f"{glab}; {FS_LAB[fs]}", v,
                        "млн долл.", f"{RAW}: {jdef}; {'фонды: ' + ', '.join(FUNDS) + '; ' if g != 'J' else ''}"
                        f"{'direct_or_reimbursable_funding_source = ' + fs + '; ' if fs != 'DR' else ''}"
                        f"{rule if st != 'all' else 'все TAS'}; столбец {col}; {lines_txt(ln)}",
                        f"Σ {col} / 10^6")
                # сумма действующих + истекших = всего
            for fld in ("obl", "out"):
                assert B[(g, fs, "cur", fld)] + B[(g, fs, "exp", fld)] == B[(g, fs, "all", fld)]
            for fld, flab in (("obl", "обязательств"), ("out", "кассовых расходов")):
                add(f"Б.{g}.{fs}.share_exp.{fld}", S, f"доля истекших TAS в итоге {flab}, классы 11.1–13.0",
                    f"{glab}; {FS_LAB[fs]}", share(B[(g, fs, "exp", fld)], B[(g, fs, "all", fld)]), "%",
                    f"строки Б.{g}.{fs}.exp.{fld}, Б.{g}.{fs}.all.{fld}", "истекшие / все × 100")
    for st in ("cur", "exp", "all"):
        for fld in ("obl", "out"):
            assert B[("J", "D", st, fld)] + B[("J", "R", st, fld)] == B[("J", "DR", st, fld)]
            assert B[("NF", "DR", st, fld)] + B[("F", "DR", st, fld)] == B[("J", "DR", st, fld)]
    # контрольные суммы (точно, до цента)
    assert B[("J", "DR", "all", "obl")] == CTRL_T, (B[("J", "DR", "all", "obl")], CTRL_T)
    assert B[("NF", "DR", "all", "obl")] == CTRL_NF, (B[("NF", "DR", "all", "obl")], CTRL_NF)
    for g, did in (("J", "TOTAL"), ("NF", "NOFUNDS")):
        for fs in ("D", "R"):
            assert B[(g, fs, "all", "obl")] == D(dist[f"Р.{did}.{fs}"]["итого_11_1_13_0"]), (g, fs)
    assert B[("F", "DR", "all", "obl")] == D(dist["Р.FUNDS.DR"]["итого_11_1_13_0"])
    add("Б.К.1", S, "контроль: все TAS, J с фондами, D + R — против строки Р.TOTAL.DR", "все счета J", B[("J", "DR", "all", "obl")] - CTRL_T,
        "млн долл.", f"строка Б.J.DR.all.obl; {F_DIST}, строка {dist_line['Р.TOTAL.DR']} (Р.TOTAL.DR, итого_11_1_13_0 = {dist['Р.TOTAL.DR']['итого_11_1_13_0']})",
        "Б − контроль", note="совпадает до цента")
    add("Б.К.2", S, "контроль: все TAS, без фондов, D + R — против строки Р.NOFUNDS.DR", "счета ассигнований",
        B[("NF", "DR", "all", "obl")] - CTRL_NF, "млн долл.",
        f"строка Б.NF.DR.all.obl; {F_DIST}, строка {dist_line['Р.NOFUNDS.DR']} (Р.NOFUNDS.DR, итого_11_1_13_0 = {dist['Р.NOFUNDS.DR']['итого_11_1_13_0']})",
        "Б − контроль", note="совпадает до цента")
    # по классам (справочно): истекшие TAS, J, D + R
    for c in CLS:
        v, ln = summ(lambda x, c=c: x["j"] and x["oc"] == c and x["st"] == "exp")
        va, _ = summ(lambda x, c=c: x["j"] and x["oc"] == c)
        add(f"Б.cls.{c}.exp", S, f"обязательства, класс {c}, истекшие TAS", "все счета J; D + R", v, "млн долл.",
            f"{RAW}: {jdef}; object_class_code = {c}; ending_period_of_availability ≤ 2024; {lines_txt(ln)}",
            "Σ obligations_incurred / 10^6", note=f"все TAS: {r(va, 1)} млн долл.; доля истекших {r(share(v, va), 1)} %")
    # 10 счетов с наибольшими обязательствами по истекшим TAS
    JU = defaultdict(lambda: {"cur": Z, "exp": Z, "lines": [], "name": ""})
    for x in rows:
        if x["j"]:
            u = JU[x["unit"]]
            u[x["st"]] += x["obl"]
            u["name"] = x["name"]
            if x["st"] == "exp":
                u["lines"].append(x["line"])
    top = sorted(JU, key=lambda k: -JU[k]["exp"])[:10]
    for i, k in enumerate(top, 1):
        u = JU[k]
        fa, _, sub = k.partition(".")
        e, t = u["exp"] / MLN, (u["cur"] + u["exp"]) / MLN
        add(f"Б.top.{i:02d}", S, f"{i}-е место по обязательствам по истекшим TAS, классы 11.1–13.0", f"{k} {u['name']}", e,
            "млн долл.", f"{RAW}: {jdef}; federal_account_symbol = {fa}{', sub_account_code = ' + sub if sub else ''}; "
            f"ending_period_of_availability ≤ 2024; {lines_txt(u['lines'])}", "Σ obligations_incurred / 10^6",
            note=f"все TAS {r(t, 1)} млн долл.; доля истекших {r(share(e, t), 1)} %")
    neg = sorted(((k, JU[k]["exp"] / MLN) for k in JU if JU[k]["exp"] < 0), key=lambda z: z[1])
    add("Б.neg", S, "счета J с отрицательными обязательствами по истекшим TAS (классы 11.1–13.0)", "все счета J", len(neg), "счетов",
        f"{RAW}: {jdef}; ending_period_of_availability ≤ 2024", note="; ".join(f"{k} ({r(v, 1)})" for k, v in neg[:12]))

    # ------------------------------------------------------------------ В. По статьям бюджета
    S = "В. Классы 11.1–13.0 по истекшим TAS: по статьям бюджета (вариант Р, D + R)"
    ARTS = [("OM", "«БП и МТО войск», всего"), ("OM_ACT", "«БП и МТО войск»: регулярные силы и общеминистерские организации"),
            ("OM_RES", "«БП и МТО войск»: резервные компоненты и Национальная гвардия"), ("RDTE", "«НИОКР»"),
            ("DHP", "«Программа здравоохранения МО»"), ("MILCON", "«Строительство военных объектов»"),
            ("FH", "«Жилищное обеспечение»"), ("OTHER", "«Закупки ВВТ» и прочие программы"),
            ("NOFUNDS", "итого без оборотных и управленческих фондов"), ("FUNDS", "«Оборотные и управленческие фонды»"),
            ("TOTAL", "всего (с фондами)")]
    rx = re.compile(r"(\d{3}-\d{4}(?:\.\d{3})?) \(")
    assigned = set()
    for key, lab in ARTS:
        did = f"Р.{key}.DR"
        accs = rx.findall(dist[did]["счета"])
        assert accs and len(accs) == len(set(accs)), did
        if key not in ("OM", "NOFUNDS", "TOTAL"):
            assert not (set(accs) & assigned), did
            assigned |= set(accs)
        vals = {}
        for st in ("cur", "exp", "all"):
            vals[st], ln = summ(lambda x, st=st, A=set(accs): x["j"] and x["unit"] in A and ST[st](x))
            vals[st + "_ln"] = ln
        assert vals["cur"] + vals["exp"] == vals["all"]
        assert vals["all"] == D(dist[did]["итого_11_1_13_0"]), (did, vals["all"], dist[did]["итого_11_1_13_0"])
        dsrc = f"{F_DIST}, строка {dist_line[did]} ({did}), столбец «счета» — {len(accs)} счетов"
        add(f"В.{key}.all", S, "классы 11.1–13.0, все TAS (контроль: = итого_11_1_13_0 строки " + did + ")", lab, vals["all"],
            "млн долл.", f"{RAW}: {jdef}; счета — {dsrc}; {lines_txt(vals['all_ln'])}", "Σ obligations_incurred / 10^6",
            note="совпадает с файлом распределения до цента")
        add(f"В.{key}.cur", S, "классы 11.1–13.0, действующие TAS", lab, vals["cur"], "млн долл.",
            f"{RAW}: {jdef}; счета — {dsrc}; {rule}; {lines_txt(vals['cur_ln'])}", "Σ obligations_incurred / 10^6")
        add(f"В.{key}.exp", S, "классы 11.1–13.0, истекшие TAS", lab, vals["exp"], "млн долл.",
            f"{RAW}: {jdef}; счета — {dsrc}; ending_period_of_availability ≤ 2024; {lines_txt(vals['exp_ln'])}",
            "Σ obligations_incurred / 10^6")
        add(f"В.{key}.share_exp", S, "доля истекших TAS в классах 11.1–13.0 статьи", lab, share(vals["exp"], vals["all"]), "%",
            f"строки В.{key}.exp, В.{key}.all", "В.exp / В.all × 100")
    # все счета J с классами 11.1–13.0 отнесены к статьям
    j_units = {x["unit"] for x in rows if x["j"]}
    rest = j_units - assigned
    rest_v = {k: (sum((x["obl"] for x in rows if x["j"] and x["unit"] == k and x["st"] == "exp"), Z) / MLN,
                  sum((x["obl"] for x in rows if x["j"] and x["unit"] == k), Z) / MLN) for k in rest}
    add("В.rest", S, "счета J со строками классов 11.1–13.0, не названные в столбце «счета» статей", "все счета J", len(rest), "счетов",
        f"{F_DIST}, строки Р.*.DR, столбец «счета»; {RAW}",
        note=("; ".join(f"{k}: истекшие {r(v[0], 2)}, всего {r(v[1], 2)} млн долл." for k, v in sorted(rest_v.items()))
              or "нет"))
    assert all(v[0] == 0 and v[1] == 0 for v in rest_v.values())

    # ------------------------------------------------------------------ Г. Сопоставление с формой OP-8
    S = "Г. Классы 11.1–13.0 по J, действующие TAS, против формы OP-8 (funding = T)"
    op8 = list(csv.DictReader(open(ROOT / F_OP8, encoding="utf-8", newline="")))
    OP = {(x["funding"], x["row"]): (i, x) for i, x in enumerate(op8, start=2) if x["year"] == "2025"}
    t5_ln, t5 = OP[("T", "T5")]
    t3_ln, t3 = OP[("T", "T3")]
    bf_ln, bf = OP[("T", "BFP")]
    T5 = D(t5["k_comp_benefits"]) / 1000
    T3 = D(t3["k_comp_benefits"]) / 1000
    BFP = D(bf["k_comp_benefits"]) / 1000
    assert (t5["k_comp_benefits"], t3["k_comp_benefits"], bf["k_comp_benefits"]) == ("118833748", "117808184", "60811")
    op_src = lambda ln, row: f"{F_OP8}, строка {ln} (funding T, {row}, столбец k_comp_benefits, тыс. долл.); {DOC_OP8}"
    jc, jc_ln = summ(lambda x: x["j"] and x["st"] == "cur")
    jc118, jc118_ln = summ(lambda x: x["j"] and x["st"] == "cur" and x["oc"] != "11.8")
    assert jc == B[("J", "DR", "cur", "obl")]
    add("Г.1.fb", S, "File B: классы 11.1–13.0 по J, действующие TAS, D + R", "все счета J (с фондами)", jc, "млн долл.",
        f"строка Б.J.DR.cur.obl; {lines_txt(jc_ln)}", "Σ obligations_incurred / 10^6")
    add("Г.1.op8", S, "форма OP-8: T5 «Total Civilian Personnel Costs», k", "МО, всего", T5, "млн долл.", op_src(t5_ln, "T5"),
        "k / 1000")
    add("Г.1.d", S, "разница: File B (действующие TAS) − T5", "", jc - T5, "млн долл.", "строки Г.1.fb, Г.1.op8", "Г.1.fb − Г.1.op8")
    add("Г.1.p", S, "разница в % от T5", "", pct(jc, T5), "%", "строки Г.1.fb, Г.1.op8", "(Г.1.fb − Г.1.op8) / Г.1.op8 × 100")
    add("Г.2.fb", S, "File B: классы 11.1, 11.3, 11.5, 12.1, 13.0 по J (без 11.8), действующие TAS, D + R", "все счета J (с фондами)",
        jc118, "млн долл.", f"{RAW}: {jdef}, кроме object_class_code = 11.8; {rule}; {lines_txt(jc118_ln)}",
        "Σ obligations_incurred / 10^6")
    add("Г.2.op8", S, "форма OP-8: T3 «Total Direct Hire» k + BFP «Benefits for Former Personnel (O.C. 13)»", "МО, всего", T3 + BFP,
        "млн долл.", op_src(t3_ln, "T3") + "; " + op_src(bf_ln, "BFP"), "(T3 k + BFP) / 1000",
        note=f"T3 k = {r(T3, 3)}; BFP = {r(BFP, 3)} млн долл.")
    add("Г.2.d", S, "разница: File B без 11.8 (действующие TAS) − (T3 + BFP)", "", jc118 - (T3 + BFP), "млн долл.",
        "строки Г.2.fb, Г.2.op8", "Г.2.fb − Г.2.op8")
    add("Г.2.p", S, "разница в % от T3 + BFP", "", pct(jc118, T3 + BFP), "%", "строки Г.2.fb, Г.2.op8",
        "(Г.2.fb − Г.2.op8) / Г.2.op8 × 100")
    # справочно: те же сравнения по всем TAS
    ja = B[("J", "DR", "all", "obl")]
    ja118, _ = summ(lambda x: x["j"] and x["oc"] != "11.8")
    add("Г.3.p", S, "справочно: File B по всем TAS − T5, % от T5", "все счета J (с фондами)", pct(ja, T5), "%",
        "строки Б.J.DR.all.obl, Г.1.op8", "(Б.J.DR.all.obl − T5) / T5 × 100", note=f"разница {r(ja - T5, 1)} млн долл.")
    add("Г.4.p", S, "справочно: File B без 11.8 по всем TAS − (T3 + BFP), % от T3 + BFP", "все счета J (с фондами)",
        pct(ja118, T3 + BFP), "%", f"{RAW}: {jdef}, кроме 11.8; все TAS; строка Г.2.op8", "(A − (T3 + BFP)) / (T3 + BFP) × 100",
        note=f"File B без 11.8, все TAS: {r(ja118, 1)} млн долл.; разница {r(ja118 - (T3 + BFP), 1)} млн долл.")

    # ------------------------------------------------------------------ запись
    cols = ["id", "раздел", "показатель", "счёт_или_разрез", "статус_года", "формула", "значение_точно", "для_текста", "единица",
            "для_текста_млрд_долл", "источник", "примечание"]
    ids = [x["id"] for x in OUTR]
    assert len(ids) == len(set(ids))
    for x in OUTR:
        if RAW in x["источник"]:
            x["источник"] += f" [{DOC_FB}]"
        if F_APP in x["источник"]:
            x["источник"] += f" [{DOC_APP}]"
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(OUTR)
    print(f"{rel(a.out)}: {len(OUTR)} строк")
    for rid in ("А.И.n", "А.И.n_cmp", "А.И.n_noapp", "А.И.cur.0.1", "А.И.cur.1", "А.И.all.0.1", "А.И.all.1",
                "Б.J.DR.all.obl", "Б.J.DR.cur.obl", "Б.J.DR.exp.obl", "Б.J.DR.share_exp.obl", "Г.1.p", "Г.2.p"):
        x = next(z for z in OUTR if z["id"] == rid)
        print(rid, x["значение_точно"], x["для_текста"], x["единица"])


if __name__ == "__main__":
    main()
