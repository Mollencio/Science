"""Checks and indicators for Exhibit OP-8 «Civilian Personnel Costs» datasets.

Usage:
    python3 -I tools/op8_check.py identities data/op8/dod_summary_fy2025.csv
    python3 -I tools/op8_check.py indicators data/op8/dod_summary_fy2025.csv [--org DoD]
    python3 -I tools/op8_check.py components data/op8/fte_by_component_fy2025.csv --total DoD [--col c_fte]
    python3 -I tools/op8_check.py rollup COMPONENTS.csv SUMMARY.csv --summary-org DoD [--tol 0.5]

identities  — column formulas inside each row (h = e+f+g, i = d+h, k = i+j, l = d/c, m = i/c,
              n = k/c, o = h/d, p = j/d), row totals (T1 = ΣT1a–T1f, T3 = T1+T2,
              T5 = T3+T4(+BFP)), funding (T = D + R).
indicators  — headcount, costs, rates, structure for the text of a study (Russian format).
components  — sum of component rows (e.g. services) equals the total row (FTE by dimension).
rollup      — bottom-up verification: sum of component OP-8 exhibits vs the summary exhibit,
              by row and column, with relative tolerance in %.
Units: c — persons; d–k — thousand dollars; l–n — dollars; o, p — % of basic pay.
"""
import argparse
import csv
import sys
from collections import defaultdict

MONEY = ["d_basic", "e_overtime", "f_holiday", "g_other_oc11", "h_variables", "i_comp_oc11", "j_benefits", "k_comp_benefits"]
HEAD = ["a_begin", "b_end", "c_fte"]
ADD = HEAD + MONEY


def num(x):
    x = (x or "").strip().replace(" ", "").replace(" ", "")
    if x in ("", "-", "—"):
        return None
    return float(x.replace(",", "."))


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        for k in list(r):
            if k[:2] in ("a_", "b_", "c_", "d_", "e_", "f_", "g_", "h_", "i_", "j_", "k_", "l_", "m_", "n_", "o_", "p_"):
                r[k] = num(r[k])
    return rows


def fmt(x, p=1):
    from decimal import Decimal, ROUND_HALF_UP
    s = str(Decimal(str(x)).quantize(Decimal(1).scaleb(-p), rounding=ROUND_HALF_UP))
    ip, _, fp = s.partition(".")
    neg = ip.startswith("-")
    ip = ip.lstrip("-")
    if int(ip) >= 10000:
        ip = f"{int(ip):,}".replace(",", " ")
    return ("−" if neg else "") + ip + ("," + fp if fp else "")


class Report:
    def __init__(self):
        self.ok, self.bad, self.skip = 0, [], 0

    def check(self, label, got, exp, tol):
        if got is None or exp is None:
            self.skip += 1
            return
        if abs(got - exp) <= tol:
            self.ok += 1
        else:
            self.bad.append(f"{label}: в форме {got:g}, по формуле {exp:g} (разница {got - exp:+g})")

    def show(self, title):
        print(f"{title}: выполнено {self.ok}, нарушено {len(self.bad)}, пропущено (нет данных) {self.skip}")
        for b in self.bad:
            print("  !!", b)
        return not self.bad


def group(rows):
    g = defaultdict(dict)
    for r in rows:
        g[(r.get("org"), r.get("year"), r.get("funding", "T"))][r["row"]] = r
    return g


def cmd_identities(path):
    rows = load(path)
    rep = Report()
    for r in rows:
        lab = f"{r['org']} {r['year']} {r.get('funding', 'T')} {r['row']}"
        g = lambda k: r.get(k)
        s = lambda *ks: None if any(g(k) is None for k in ks) else sum(g(k) for k in ks)
        rep.check(lab + " h=e+f+g", g("h_variables"), s("e_overtime", "f_holiday", "g_other_oc11"), 2)
        rep.check(lab + " i=d+h", g("i_comp_oc11"), s("d_basic", "h_variables"), 2)
        rep.check(lab + " k=i+j", g("k_comp_benefits"), s("i_comp_oc11", "j_benefits"), 2)
        c = g("c_fte")
        if c:
            for col, src in (("l_basic_per_fte", "d_basic"), ("m_comp_per_fte", "i_comp_oc11"), ("n_cb_per_fte", "k_comp_benefits")):
                if g(src) is not None:
                    rep.check(lab + f" {col[0]}={src[0]}/c", g(col), round(g(src) * 1000 / c), 1)
        d = g("d_basic")
        if d:
            if g("h_variables") is not None:
                rep.check(lab + " o=h/d", g("o_pct_var"), round(g("h_variables") / d * 100, 1), 0.051)
            if g("j_benefits") is not None:
                rep.check(lab + " p=j/d", g("p_pct_ben"), round(g("j_benefits") / d * 100, 1), 0.051)
    for (org, year, fund), rr in group(rows).items():
        lab = f"{org} {year} {fund}"
        subs = [rr[k] for k in ("T1a", "T1b", "T1c", "T1d", "T1e", "T1f") if k in rr]
        for col in ADD:
            if "T1" in rr and len(subs) == 6 and all(x.get(col) is not None for x in subs):
                rep.check(f"{lab} T1=ΣT1a–f [{col}]", rr["T1"].get(col), sum(x[col] for x in subs), 2)
            if all(k in rr for k in ("T1", "T2", "T3")) and all(rr[k].get(col) is not None for k in ("T1", "T2")):
                rep.check(f"{lab} T3=T1+T2 [{col}]", rr["T3"].get(col), rr["T1"][col] + rr["T2"][col], 2)
        if all(k in rr for k in ("T3", "T4", "T5")):
            for col in ("c_fte", "k_comp_benefits"):
                parts = [rr["T3"].get(col), rr["T4"].get(col)]
                if col == "k_comp_benefits" and "BFP" in rr:
                    parts.append(rr["BFP"].get(col))
                if all(p is not None for p in parts):
                    rep.check(f"{lab} T5=T3+T4{'+BFP' if len(parts) == 3 else ''} [{col}]", rr["T5"].get(col), sum(parts), 2)
    g = group(rows)
    for (org, year, fund), rr in g.items():
        if fund != "T":
            continue
        dd, rr_ = g.get((org, year, "D"), {}), g.get((org, year, "R"), {})
        for row in rr:
            if row in dd and row in rr_:
                for col in ADD:
                    a, b = dd[row].get(col), rr_[row].get(col)
                    if a is not None and b is not None:
                        rep.check(f"{org} {year} {row} T=D+R [{col}]", rr[row].get(col), a + b, 2)
    return rep.show("Тождества формы OP-8")


def cmd_indicators(path, org):
    rows = [r for r in load(path) if r["org"] == org]
    T = {r["row"]: r for r in rows if r.get("funding", "T") == "T"}
    D = {r["row"]: r for r in rows if r.get("funding") == "D"}
    R = {r["row"]: r for r in rows if r.get("funding") == "R"}
    t1, t3 = T["T1"], T["T3"]
    print(f"Показатели сводной формы OP-8: {org}, {t1['year']} фин. г. ({t1['status']}), {t1['edition']}, с. {t1['file_page']}")
    print(f"Прямой найм: на начало года {fmt(t3['a_begin'] / 1000)} тыс., на конец года {fmt(t3['b_end'] / 1000)} тыс., "
          f"среднегодовая {fmt(t3['c_fte'] / 1000)} тыс. чел. (изменение за год {fmt((t3['b_end'] / t3['a_begin'] - 1) * 100)} %)")
    print(f"  граждане США {fmt(t1['c_fte'] / 1000)} тыс.; иностранные граждане {fmt(T['T2']['c_fte'] / 1000)} тыс.")
    if "T4" in T and T["T4"].get("c_fte"):
        t4 = T["T4"]
        print(f"Косвенный найм: {fmt(t4['c_fte'] / 1000)} тыс. чел., {fmt(t4['k_comp_benefits'] / 1000)} млн долл., "
              f"{fmt(t4['k_comp_benefits'] / t4['c_fte'])} тыс. долл. на 1 чел.")
    print(f"Расходы, граждане США: оклады {fmt(t1['d_basic'] / 1e6)}, переменные {fmt(t1['h_variables'] / 1e6)}, "
          f"социальные {fmt(t1['j_benefits'] / 1e6)}, всего {fmt(t1['k_comp_benefits'] / 1e6)} млрд долл.")
    print(f"  ставки: оклад {fmt(t1['d_basic'] / t1['c_fte'])} тыс. долл.; k_пер = {fmt(t1['h_variables'] / t1['d_basic'], 3)}; "
          f"k_соц = {fmt(t1['j_benefits'] / t1['d_basic'], 3)}; стоимость содержания {fmt(t1['k_comp_benefits'] / t1['c_fte'])} тыс. долл.")
    print(f"Прямой найм всего: {fmt(t3['k_comp_benefits'] / 1e6)} млрд долл.")
    if "T5" in T and T["T5"].get("k_comp_benefits"):
        print(f"Итог формы (с косвенным наймом и выплатами бывшим служащим): {fmt(T['T5']['k_comp_benefits'] / 1e6)} млрд долл., "
              f"{fmt(T['T5']['c_fte'] / 1000)} тыс. чел.")
    if "T1" in D and "T1" in R:
        d, r = D["T1"]["k_comp_benefits"], R["T1"]["k_comp_benefits"]
        print(f"Финансирование граждан США: прямое {fmt(d / 1e6)} млрд ({fmt(d / (d + r) * 100)} %), возмездное {fmt(r / 1e6)} млрд ({fmt(r / (d + r) * 100)} %)")
    subs = [T[k] for k in ("T1a", "T1b", "T1c", "T1d", "T1e", "T1f") if k in T]
    if subs:
        print("Системы оплаты (численность; доля; оклад; стоимость содержания на 1 чел.):")
        for s in subs:
            print(f"  {s['row']} {s['row_name']}: {fmt(s['c_fte'], 0)} чел.; {fmt(s['c_fte'] / t1['c_fte'] * 100)} %; "
                  f"{fmt(s['d_basic'] / s['c_fte'])}; {fmt(s['k_comp_benefits'] / s['c_fte'])} тыс. долл.")


def cmd_components(path, total, col):
    rows = load(path)
    rep = Report()
    dims = defaultdict(list)
    for r in rows:
        dims[r.get("dimension", "")].append(r)
    for dim, rr in dims.items():
        tot = [r for r in rr if r["org"] == total]
        parts = [r for r in rr if r["org"] != total]
        if tot and parts:
            s = sum(r[col] for r in parts if r.get(col) is not None)
            rep.check(f"{dim}: Σ компонентов = {total}", s, tot[0][col], 0.5)
            print(f"{dim}: Σ = {fmt(s, 0)}; итог {total} = {fmt(tot[0][col], 0)}")
    return rep.show("Сумма компонентов")


def cmd_rollup(comp_path, sum_path, summary_org, tol):
    comps, summ = load(comp_path), load(sum_path)
    S = {(r["year"], r.get("funding", "T"), r["row"]): r for r in summ if r["org"] == summary_org}
    agg = defaultdict(lambda: defaultdict(float))
    seen = defaultdict(set)
    for r in comps:
        key = (r["year"], r.get("funding", "T"), r["row"])
        for col in ADD:
            if r.get(col) is not None:
                agg[key][col] += r[col]
                seen[key].add(r["org"])
    print(f"Восходящая проверка: Σ форм OP-8 организаций против сводной формы {summary_org} (допуск {tol} %)")
    bad = 0
    for key, cols in sorted(agg.items()):
        if key not in S:
            continue
        for col, v in cols.items():
            ref = S[key].get(col)
            if not ref:
                continue
            dev = (v - ref) / ref * 100
            flag = "" if abs(dev) <= tol else "  !! вне допуска"
            bad += bool(flag)
            print(f"  {key[0]} {key[1]} {key[2]} {col}: Σ = {fmt(v, 0)}; сводная = {fmt(ref, 0)}; отклонение {fmt(dev, 2)} %{flag} [организаций: {len(seen[key])}]")
    print("Вне допуска:", bad)
    return bad == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("identities"); a.add_argument("csv")
    b = sp.add_parser("indicators"); b.add_argument("csv"); b.add_argument("--org", default="DoD")
    c = sp.add_parser("components"); c.add_argument("csv"); c.add_argument("--total", default="DoD"); c.add_argument("--col", default="c_fte")
    d = sp.add_parser("rollup"); d.add_argument("components"); d.add_argument("summary"); d.add_argument("--summary-org", default="DoD"); d.add_argument("--tol", type=float, default=0.5)
    x = ap.parse_args()
    if x.cmd == "identities":
        ok = cmd_identities(x.csv)
    elif x.cmd == "indicators":
        cmd_indicators(x.csv, x.org); ok = True
    elif x.cmd == "components":
        ok = cmd_components(x.csv, x.total, x.col)
    else:
        ok = cmd_rollup(x.components, x.summary, x.summary_org, x.tol)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
