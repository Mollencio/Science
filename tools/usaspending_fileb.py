"""Extract USAspending.gov File B (Account Breakdown by Program Activity & Object Class) datasets.

Usage (from the repository root; raw files are untrusted downloads, run with -I):
    python3 -I tools/usaspending_fileb.py account --account 021-2040 \
        --park-ref sources/usaspending/raw/reference/federal_accounts_021-2040_program_activities_fy2026.json \
        --snapshot 2024=sources/usaspending/raw/reference/federal_accounts_4508_fiscal_year_snapshot_2024.json \
        --rows-out data/usaspending/fileb_021-2040_fy2024-2026.csv \
        --summary-out data/usaspending/fileb_021-2040_summary.csv  RAW.csv [RAW.csv ...]
    python3 -I tools/usaspending_fileb.py by-account \
        --out data/usaspending/fileb_dod_fy2025_classes_by_account.csv \
        --sub-out data/usaspending/fileb_dod_fy2025_classes_by_account_subaccount.csv  RAW.csv
    python3 -I tools/usaspending_fileb.py manifest --out data/usaspending/fileb_raw_manifest.csv FILE [FILE ...]

Input: CSV files from POST /api/v2/download/accounts/ (account_level = treasury_account,
submission_types = object_class_program_activity), one row = one File B record of a Treasury
Account Symbol (TAS) x program activity (code/name or reporting key PARK) x object class x
direct/reimbursable flag x disaster emergency fund code (DEFC). Amounts are fiscal-year-to-date
as of the end of the submission period (P12 = full fiscal year).

account     - every row of one federal account (rows file, amounts exactly as in the source) and
              sums by fiscal year x object class group (11.1, 11.3, 11.5, 11.8, 12.1, 13.0,
              their sum, other classes, all classes, memo 00.0) x funding flag (D, R, blank, all).
by-account  - per federal account (and per federal account x sub-account): classes 11.1-13.0 by
              D and R, totals of all classes by D / R / blank; amounts in million dollars
              (exact decimal division, no rounding).
manifest    - file name, size, SHA-256, data rows of the raw files.

Nothing is rounded: dollar amounts are summed with decimal.Decimal; million-dollar columns are
the exact quotient (value / 1 000 000). Object classes summed as civilian personnel: 11.1, 11.3,
11.5, 11.8, 12.1, 13.0 (OMB Circular A-11, section 83); classes 11.6, 11.7, 12.2 (military
personnel) and 00.0 (Unknown) fall into "other classes".
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import sys
from decimal import Decimal

CIV = ("11.1", "11.3", "11.5", "11.8", "12.1", "13.0")
FUND = ("D", "R", "")
FUND_LABEL = {"D": "прямое", "R": "возмездное", "": "не указано", "ALL": "всего"}
MLN = Decimal(1000000)
CENT = Decimal("0.01")
OUTLAY_COL = "gross_outlay_amount_FYB_to_period_end"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FNAME_DATE = re.compile(r"_(\d{4}-\d{2}-\d{2})_H\d{2}M\d{2}S")
SUBPER = re.compile(r"^FY(\d{4})P(\d{2})$")


def rel(path):
    p = os.path.abspath(path)
    return os.path.relpath(p, REPO) if p.startswith(REPO + os.sep) else p


def dec(x):
    x = (x or "").strip()
    return Decimal(x) if x else Decimal(0)


def exact(v, q):
    """Fix the number of decimals without rounding (raises if digits would be lost)."""
    r = v.quantize(q)
    if r != v:
        raise ValueError(f"value {v} has more decimals than {q}")
    return format(r, "f")


def fmt(v):
    return exact(v, CENT)


def mln(v):
    return exact(v / MLN, Decimal("1E-8"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_of(path):
    d = os.path.dirname(os.path.abspath(path))
    z = sorted(f for f in os.listdir(d) if f.lower().endswith(".zip"))
    return rel(os.path.join(d, z[0])) if len(z) == 1 else ""


def read_rows(path):
    """Yield (physical line number of the record end, row dict). Header is line 1."""
    with open(path, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        for row in rd:
            yield rd.line_num, row


def fy_period(row, path):
    m = SUBPER.match(row["submission_period"])
    if not m:
        sys.exit(f"{path}: unexpected submission_period {row['submission_period']!r}")
    return int(m.group(1)), int(m.group(2))


def availability(row):
    if row["availability_type_code"] == "X":
        return "X"
    b, e = row["beginning_period_of_availability"], row["ending_period_of_availability"]
    return f"{b}/{e}" if b or e else ""


def row_key(r):
    return (r["treasury_account_symbol"], r["program_activity_code"], r["program_activity_name"],
            r["program_activity_reporting_key"], r["object_class_code"],
            r["direct_or_reimbursable_funding_source"], r["disaster_emergency_fund_code"])


# ---------------------------------------------------------------- account
ROW_COLS = [
    "fiscal_year", "period", "submission_period", "federal_account_symbol", "federal_account_name",
    "treasury_account_symbol", "allocation_transfer_agency_identifier_code", "agency_identifier_code",
    "main_account_code", "sub_account_code", "beginning_period_of_availability",
    "ending_period_of_availability", "availability_type_code", "period_of_availability",
    "program_activity_code", "program_activity_name", "program_activity_reporting_key",
    "program_activity_name_park_ref", "object_class_code", "object_class_name",
    "direct_or_reimbursable_funding_source", "funding_label", "disaster_emergency_fund_code",
    "obligations_incurred", "gross_outlay_amount", "deobligations_or_recoveries_or_refunds_from_prior_year",
    "unit", "reporting_agency_name", "last_modified_date", "source_file", "source_line", "source_zip",
    "download_date", "note",
]
SUM_COLS = [
    "fiscal_year", "period", "submission_period", "federal_account_symbol", "class_group",
    "funding_source", "funding_label", "n_rows", "obligations_incurred_usd", "obligations_incurred_mln",
    "gross_outlay_amount_mln", "unit_mln", "source_file", "download_date", "note",
]
GROUPS = list(CIV) + ["11.1–13.0", "прочие классы", "все классы", "справочно: 00.0 Unknown"]


def group_of(oc):
    return oc if oc in CIV else "прочие классы"


def load_park(path):
    if not path:
        return {}
    d = json.load(open(path, encoding="utf-8"))
    return {r["code"]: r["name"] for r in d.get("results", []) if r.get("type") == "PARK"}


def cmd_account(a):
    park = load_park(a.park_ref)
    snaps = {}
    for s in a.snapshot or []:
        fy, p = s.split("=", 1)
        snaps[int(fy)] = json.load(open(p, encoding="utf-8"))["results"]
    out_rows = []
    sums = collections.defaultdict(lambda: [0, Decimal(0), Decimal(0)])  # n, obl, outlay
    meta = {}
    keys = collections.Counter()
    for path in a.raw:
        dl = FNAME_DATE.search(os.path.basename(path))
        dl = dl.group(1) if dl else ""
        zf = zip_of(path)
        for line, r in read_rows(path):
            if r["federal_account_symbol"] != a.account:
                continue
            fy, per = fy_period(r, path)
            meta[fy] = (per, r["submission_period"], rel(path), dl)
            obl, out = dec(r["obligations_incurred"]), dec(r[OUTLAY_COL])
            fs = r["direct_or_reimbursable_funding_source"]
            oc = r["object_class_code"]
            notes = []
            parkname = ""
            if r["program_activity_reporting_key"]:
                parkname = park.get(r["program_activity_reporting_key"], "")
                if not r["program_activity_code"]:
                    notes.append("код программной деятельности не указан, только ключ PARK; наименование PARK — из справочника API")
            if fs == "":
                notes.append("признак D/R не указан")
            if oc in ("00.0", "000", "") or r["object_class_name"].lower().startswith("unknown"):
                notes.append("класс 00.0 Unknown")
            if obl < 0:
                notes.append("obligations_incurred < 0")
            keys[(fy,) + row_key(r)] += 1
            out_rows.append({
                "fiscal_year": fy, "period": per, "submission_period": r["submission_period"],
                "federal_account_symbol": r["federal_account_symbol"],
                "federal_account_name": r["federal_account_name"],
                "treasury_account_symbol": r["treasury_account_symbol"],
                "allocation_transfer_agency_identifier_code": r["allocation_transfer_agency_identifier_code"],
                "agency_identifier_code": r["agency_identifier_code"],
                "main_account_code": r["main_account_code"], "sub_account_code": r["sub_account_code"],
                "beginning_period_of_availability": r["beginning_period_of_availability"],
                "ending_period_of_availability": r["ending_period_of_availability"],
                "availability_type_code": r["availability_type_code"],
                "period_of_availability": availability(r),
                "program_activity_code": r["program_activity_code"],
                "program_activity_name": r["program_activity_name"],
                "program_activity_reporting_key": r["program_activity_reporting_key"],
                "program_activity_name_park_ref": parkname,
                "object_class_code": oc, "object_class_name": r["object_class_name"],
                "direct_or_reimbursable_funding_source": fs, "funding_label": FUND_LABEL[fs],
                "disaster_emergency_fund_code": r["disaster_emergency_fund_code"],
                "obligations_incurred": r["obligations_incurred"], "gross_outlay_amount": r[OUTLAY_COL],
                "deobligations_or_recoveries_or_refunds_from_prior_year": r["deobligations_or_recoveries_or_refunds_from_prior_year"],
                "unit": "долл.", "reporting_agency_name": r["reporting_agency_name"],
                "last_modified_date": r["last_modified_date"], "source_file": rel(path), "source_line": line,
                "source_zip": zf, "download_date": dl, "note": "; ".join(notes),
            })
            for g in {group_of(oc), "все классы"} | ({"11.1–13.0"} if oc in CIV else set()) | (
                    {"справочно: 00.0 Unknown"} if oc == "00.0" else set()):
                for f in (fs, "ALL"):
                    s = sums[(fy, g, f)]
                    s[0] += 1
                    s[1] += obl
                    s[2] += out
    with open(a.rows_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ROW_COLS)
        w.writeheader()
        w.writerows(out_rows)
    with open(a.summary_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SUM_COLS)
        w.writeheader()
        for fy in sorted(meta):
            per, sp, src, dl = meta[fy]
            for g in GROUPS:
                for fs in ("D", "R", "", "ALL"):
                    n, obl, out = sums.get((fy, g, fs), [0, Decimal(0), Decimal(0)])
                    note = ""
                    if g == "прочие классы":
                        note = "все классы, кроме 11.1, 11.3, 11.5, 11.8, 12.1, 13.0 (в т. ч. 00.0 Unknown, 11.6, 11.7, 12.2, 92.0)"
                    elif g == "справочно: 00.0 Unknown":
                        note = "входит в «прочие классы»"
                    elif g == "11.1–13.0":
                        note = "сумма классов 11.1, 11.3, 11.5, 11.8, 12.1, 13.0"
                    elif n == 0:
                        note = "строк с этим классом и признаком нет"
                    w.writerow({
                        "fiscal_year": fy, "period": per, "submission_period": sp,
                        "federal_account_symbol": a.account, "class_group": g,
                        "funding_source": "D+R+не указано" if fs == "ALL" else fs,
                        "funding_label": FUND_LABEL[fs], "n_rows": n,
                        "obligations_incurred_usd": fmt(obl), "obligations_incurred_mln": mln(obl),
                        "gross_outlay_amount_mln": mln(out), "unit_mln": "млн долл.",
                        "source_file": src, "download_date": dl, "note": note,
                    })
    # ---- checks
    print(f"rows written: {len(out_rows)} -> {a.rows_out}")
    for fy in sorted(meta):
        tot = sums[(fy, "все классы", "ALL")]
        parts = sum(sums[(fy, g, "ALL")][1] for g in list(CIV) + ["прочие классы"])
        byf = sum(sums[(fy, "все классы", fs)][1] for fs in FUND)
        civ = {fs: sums[(fy, "11.1–13.0", fs)][1] for fs in FUND}
        print(f"FY{fy}: rows {tot[0]}; obligations all classes {fmt(tot[1])} USD "
              f"(classes sum {fmt(parts)}, D+R+blank {fmt(byf)}); outlays {fmt(tot[2])}")
        print(f"   11.1-13.0: D {fmt(civ['D'])}  R {fmt(civ['R'])}  blank {fmt(civ[''])}")
        if fy in snaps:
            so, sl = Decimal(str(snaps[fy]["obligated"])), Decimal(str(snaps[fy]["outlay"]))
            print(f"   snapshot (federal account profile): obligated {fmt(so)} diff {fmt(tot[1] - so)}; "
                  f"outlay {fmt(sl)} diff {fmt(tot[2] - sl)}")
    dups = {k: v for k, v in keys.items() if v > 1}
    print(f"repeated keys (TAS, PA code, PA name, PARK, OC, D/R, DEFC) within a year: {len(dups)}")


# ---------------------------------------------------------------- by-account
BA_FIRST = ["row_type", "fiscal_year", "period", "federal_account_symbol", "sub_account_code",
            "federal_account_name", "agency_identifier_code", "n_tas", "n_rows"]
BA_CIV = [f"oc{c.replace('.', '_')}_{fs}" for fs in ("D", "R") for c in CIV]
BA_REST = ["oc11_13_D", "oc11_13_R", "oc11_13_blank", "all_classes_D", "all_classes_R", "all_classes_blank",
           "all_classes_total", "oc00_0_D", "oc00_0_R", "outlay11_13_D", "outlay11_13_R",
           "unit", "reporting_agency_names", "source_file", "download_date", "note"]


def cmd_by_account(a):
    path = a.raw
    dl = FNAME_DATE.search(os.path.basename(path))
    dl = dl.group(1) if dl else ""
    acc = {1: collections.defaultdict(lambda: collections.defaultdict(Decimal)),
           2: collections.defaultdict(lambda: collections.defaultdict(Decimal))}
    info = {1: {}, 2: {}}
    keys = collections.Counter()
    tas_fa = {}
    fyp = None
    for line, r in read_rows(path):
        fy, per = fy_period(r, path)
        if fyp and fyp != (fy, per):
            sys.exit(f"{path}: mixed submission periods")
        fyp = (fy, per)
        fa = r["federal_account_symbol"]
        tas_fa[r["treasury_account_symbol"]] = (fa, r["sub_account_code"])
        obl, out = dec(r["obligations_incurred"]), dec(r[OUTLAY_COL])
        fs = r["direct_or_reimbursable_funding_source"]
        oc = r["object_class_code"]
        keys[row_key(r)] += 1
        for lvl, k in ((1, (fa, "")), (2, (fa, r["sub_account_code"]))):
            d = acc[lvl][k]
            inf = info[lvl].setdefault(k, {"name": set(), "aid": set(), "tas": set(), "n": 0, "rep": set(),
                                           "blank_n": 0})
            inf["name"].add(r["federal_account_name"] if lvl == 1 else r["treasury_account_name"])
            inf["aid"].add(r["agency_identifier_code"])
            inf["tas"].add(r["treasury_account_symbol"])
            inf["rep"].add(r["reporting_agency_name"])
            inf["n"] += 1
            fl = fs if fs else "blank"
            d[f"all_classes_{fl}"] += obl
            d["all_classes_total"] += obl
            if fs == "":
                inf["blank_n"] += 1
            if oc in CIV:
                if fs in ("D", "R"):
                    d[f"oc{oc.replace('.', '_')}_{fs}"] += obl
                    d[f"outlay11_13_{fs}"] += out
                d[f"oc11_13_{fl}"] += obl
            if oc == "00.0" and fs in ("D", "R"):
                d[f"oc00_0_{fs}"] += obl
    # rows sharing a key: count per federal account (and sub-account) via TAS
    dup_fa = {1: collections.Counter(), 2: collections.Counter()}
    for k, v in keys.items():
        if v > 1:
            fa, sub = tas_fa[k[0]]
            dup_fa[1][(fa, "")] += v
            dup_fa[2][(fa, sub)] += v
    money = BA_CIV + [c for c in BA_REST[:11]]
    for lvl, out_path in ((1, a.out), (2, a.sub_out)):
        if not out_path:
            continue
        rows = []
        tot = collections.defaultdict(Decimal)
        for k in sorted(acc[lvl]):
            d, inf = acc[lvl][k], info[lvl][k]
            notes = []
            neg = [c for c in BA_CIV if d[c] < 0]
            if neg:
                notes.append("отрицательная сумма: " + ", ".join(c[2:].replace("_", ".", 1).replace("_", " ") for c in neg))
            if inf["blank_n"]:
                notes.append(f"строк без признака D/R: {inf['blank_n']} (обязательства {mln(d['all_classes_blank'])} млн долл.)")
            for fs in ("D", "R"):
                o, ob = d[f"outlay11_13_{fs}"], d[f"oc11_13_{fs}"]
                if abs(o - ob) > Decimal(100) * MLN and abs(o - ob) > abs(ob) / 2:
                    notes.append(f"кассовые расходы по классам 11.1–13.0 ({fs}) {mln(o)} млн долл. при обязательствах {mln(ob)} млн долл.")
            rep = sorted(inf["rep"])
            if rep != ["Department of Defense"]:
                notes.append("отчитывающееся ведомство: " + "; ".join(rep))
            if dup_fa[lvl].get(k):
                notes.append(f"строк с повторяющимся ключом (TAS, программная деятельность, класс, D/R, DEFC): {dup_fa[lvl][k]}")
            row = {"row_type": "account" if lvl == 1 else "account_subaccount", "fiscal_year": fyp[0],
                   "period": fyp[1], "federal_account_symbol": k[0], "sub_account_code": k[1],
                   "federal_account_name": " | ".join(sorted(inf["name"])),
                   "agency_identifier_code": " ".join(sorted(inf["aid"])), "n_tas": len(inf["tas"]),
                   "n_rows": inf["n"], "unit": "млн долл.", "reporting_agency_names": "; ".join(rep),
                   "source_file": rel(path), "download_date": dl, "note": "; ".join(notes)}
            for c in money:
                row[c] = mln(d[c])
                tot[c] += d[c]
            rows.append(row)
        total = {"row_type": "total", "fiscal_year": fyp[0], "period": fyp[1],
                 "federal_account_symbol": "ИТОГО по всем счетам выгрузки", "sub_account_code": "",
                 "federal_account_name": "", "agency_identifier_code": "",
                 "n_tas": len({t for inf in info[lvl].values() for t in inf["tas"]}),
                 "n_rows": sum(inf["n"] for inf in info[lvl].values()), "unit": "млн долл.",
                 "reporting_agency_names": "", "source_file": rel(path), "download_date": dl,
                 "note": "контрольная строка: сумма строк row_type = account" + ("" if lvl == 1 else "_subaccount")}
        for c in money:
            total[c] = mln(tot[c])
        rows.append(total)
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=BA_FIRST + BA_CIV + BA_REST)
            w.writeheader()
            w.writerows(rows)
        print(f"level {lvl}: {len(rows) - 1} rows + total -> {out_path}")
        print(f"   all classes total {mln(tot['all_classes_total'])} mln; D {mln(tot['all_classes_D'])} "
              f"R {mln(tot['all_classes_R'])} blank {mln(tot['all_classes_blank'])}")
        print(f"   11.1-13.0 D {mln(tot['oc11_13_D'])}  R {mln(tot['oc11_13_R'])}  blank {mln(tot['oc11_13_blank'])}")
        chk = sum((tot[c] for c in BA_CIV), Decimal(0)) + tot["oc11_13_blank"]
        print(f"   check: sum of class columns {mln(chk)} = oc11_13_D+R+blank "
              f"{mln(tot['oc11_13_D'] + tot['oc11_13_R'] + tot['oc11_13_blank'])}")
    print(f"repeated keys: {sum(1 for v in keys.values() if v > 1)} keys, {sum(v for v in keys.values() if v > 1)} rows")


# ---------------------------------------------------------------- manifest
def cmd_manifest(a):
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "bytes", "sha256", "data_rows"])
        for p in a.files:
            n = ""
            if p.lower().endswith(".csv"):
                n = sum(1 for _ in read_rows(p))
            w.writerow([rel(p), os.path.getsize(p), sha256(p), n])
            print(rel(p), os.path.getsize(p), sha256(p), n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("account")
    p.add_argument("--account", required=True, help="federal account symbol, e.g. 021-2040")
    p.add_argument("--park-ref", help="JSON of /api/v2/federal_accounts/<code>/program_activities/")
    p.add_argument("--snapshot", action="append", help="FY=path to /api/v2/federal_accounts/<id>/fiscal_year_snapshot/<FY>/ JSON")
    p.add_argument("--rows-out", required=True)
    p.add_argument("--summary-out", required=True)
    p.add_argument("raw", nargs="+")
    p.set_defaults(func=cmd_account)
    p = sp.add_parser("by-account")
    p.add_argument("--out", required=True)
    p.add_argument("--sub-out")
    p.add_argument("raw")
    p.set_defaults(func=cmd_by_account)
    p = sp.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("files", nargs="+")
    p.set_defaults(func=cmd_manifest)
    a = ap.parse_args()
    for attr in ("rows_out", "summary_out", "out", "sub_out"):
        v = getattr(a, attr, None)
        if v and os.path.exists(v) and not os.environ.get("FILEB_OVERWRITE"):
            sys.exit(f"{v} exists; set FILEB_OVERWRITE=1 to regenerate (project rule: do not overwrite old versions)")
    a.func(a)


if __name__ == "__main__":
    main()
