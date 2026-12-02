"""Calculations of the methodological approach (headcount and appropriations for DoD civilians).

Import:   from civcalc import r, fte, shares, cost_per_person, factor_analysis, real_index, forecast
CLI demo: python3 -I tools/civcalc.py demo   (reproduces the 2017–2025 factor analysis, OP-8 data)

All money inputs in the same unit (e.g. thousand dollars, as in Exhibit OP-8); results keep it.
Rounding for the text: r(x, p) — arithmetic (half up), Russian format with comma and spaces.
"""
from decimal import Decimal, ROUND_HALF_UP
import sys


def r(x, p=1, group_from=10000):
    """Arithmetic rounding to p decimals, Russian format: 1 234,5; 4-digit numbers without space."""
    q = Decimal(1).scaleb(-p)
    s = str(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))
    ip, _, fp = s.partition(".")
    neg = ip.startswith("-")
    ip = ip.lstrip("-")
    if abs(int(ip)) >= group_from:
        ip = f"{int(ip):,}".replace(",", " ")
    return ("−" if neg else "") + ip + ("," + fp if fp else "")


def fte(paid_hours, hours_in_year=2088):
    """Average annual headcount (FTE) = hours paid at the regular schedule / compensable hours of the year."""
    return paid_hours / hours_in_year


def shares(parts):
    """Shares of each part in the total, %: dict name -> value -> dict name -> share."""
    total = sum(parts.values())
    return {k: v / total * 100 for k, v in parts.items()}


def cost_per_person(basic, variables, benefits, fte_n):
    """Average basic pay o, coefficients k_var, k_ben and full cost c = o (1 + k_var + k_ben) per FTE."""
    o = basic / fte_n
    k_var, k_ben = variables / basic, benefits / basic
    return {"o": o, "k_var": k_var, "k_ben": k_ben, "c": o * (1 + k_var + k_ben)}


def factor_analysis(n0, c0, n1, c1):
    """ΔA = (N1 − N0)·c0 + N1·(c1 − c0): contribution of headcount and of cost per person."""
    a0, a1 = n0 * c0, n1 * c1
    d_n, d_c = (n1 - n0) * c0, n1 * (c1 - c0)
    d = a1 - a0
    return {"A0": a0, "A1": a1, "dA": d, "dA_pct": d / a0 * 100, "dA_N": d_n, "dA_c": d_c,
            "share_N": d_n / d * 100, "share_c": d_c / d * 100}


def real_index(a0, a1, p0, p1):
    """Real growth, %: (A1/A0) / (P1/P0) − 1, P — price index (CPI-W or civilian pay deflator)."""
    return ((a1 / a0) / (p1 / p0) - 1) * 100


def fiscal_year_raise(raise_cy, raise_prev_cy):
    """Pay raise effective in a fiscal year: 1/4 of the previous calendar-year raise (Oct–Dec)
    plus 3/4 of the current one (Jan–Sep), in % (approximation used in budget exhibits OP-32)."""
    return 0.25 * raise_prev_cy + 0.75 * raise_cy


def forecast(n_next, c_now, raise_fy_pct, delta_k=0.0):
    """A_{t+1} = N_{t+1} · c_t · (1 + g) · (1 + Δk)."""
    return n_next * c_now * (1 + raise_fy_pct / 100) * (1 + delta_k)


def demo():
    # Exhibit OP-8, DoD summary, line T1 (U.S. Direct Hire), thousand dollars / persons
    y2017 = dict(basic=55588852, variables=3714906, benefits=20096008, fte_n=712288)
    y2025 = dict(basic=79250720, variables=5800879, benefits=32031617, fte_n=753478)
    c17, c25 = cost_per_person(**y2017), cost_per_person(**y2025)
    fa = factor_analysis(y2017["fte_n"], c17["c"], y2025["fte_n"], c25["c"])
    print("2017: o =", r(c17["o"]), "c =", r(c17["c"]), "тыс. долл.")
    print("2025: o =", r(c25["o"]), "k_пер =", r(c25["k_var"], 3), "k_соц =", r(c25["k_ben"], 3), "c =", r(c25["c"]), "тыс. долл.")
    print("A: ", r(fa["A0"] / 1e6), "→", r(fa["A1"] / 1e6), "млрд долл.; прирост", r(fa["dA"] / 1e6), "(", r(fa["dA_pct"]), "%)")
    print("за счёт численности:", r(fa["dA_N"] / 1e6), "(", r(fa["share_N"]), "%); за счёт стоимости:", r(fa["dA_c"] / 1e6), "(", r(fa["share_c"]), "%)")
    print("реальный рост (CPI-W 72,40 → 95,37):", r(real_index(fa["A0"], fa["A1"], 72.40, 95.37)), "%")
    print("повышение в 2026 фин. г. (1,0 % с янв. 2026, 2,0 % в 2025):", r(fiscal_year_raise(1.0, 2.0), 2), "%")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        demo()
    else:
        print(__doc__)
