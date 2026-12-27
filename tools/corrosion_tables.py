#!/usr/bin/env python3
"""Recompute the DCI-288 tables without importing ``twinkit.corrosion``.

    python3 tools/corrosion_tables.py            # the tables, as markdown
    python3 tools/corrosion_tables.py --sweep    # and which guess each answer leans on

A second implementation on purpose, with its own method at each step:

* vapour pressure from the Magnus form written with base-10 logarithms, and
  the dew point by regula falsi on that curve instead of the closed inverse;
* the lognormal through ``statistics.NormalDist`` (its own CDF and inverse)
  instead of ``math.erf`` and a bisection;
* the Arrhenius term in kelvin differences, ``exp(Ea dT / (k T1 T2))``;
* the wet-dust step as ``(1 + tanh) / 2`` instead of a logistic.

``twinkit/tests/test_corrosion.py`` holds the two to each other.

Every constant of the rate law and the calibration is an estimate (see
``PhysicsXR/spec_corrosion.md``). The years are illustrative; the ratios are
the result.
"""

from __future__ import annotations

import math
import sys
from statistics import NormalDist

A_HPA, B, C_C = 6.112, 17.62, 243.12        # Magnus, Sonntag's set
K_EV = 8.617333e-5
N_COPPER, N_SILVER = 3.0, 1.0               # humidity exponents (estimates)
BETA, H_D, W, EA = 10.0, 60.0, 3.0, 0.3     # step height, place, width; eV
SIGMA, CAL_LOSS, CAL_YEARS = 0.8, 0.001, 5.0
G1 = {"copper": 300.0, "silver": 200.0}
STD = NormalDist()


def p_sat(t):
    return A_HPA * 10.0 ** (B * t / (C_C + t) / math.log(10.0))


def dew_point(t, rh):
    target = p_sat(t) * rh / 100.0
    a, b = -80.0, t
    fa, fb = p_sat(a) - target, p_sat(b) - target
    for _ in range(200):
        c = (a * fb - b * fa) / (fb - fa)
        fc = p_sat(c) - target
        if abs(fc) < 1e-13:
            return c
        if fc * fb > 0:
            b, fb, fa = c, fc, fa * 0.5
        else:
            a, fa, fb = c, fc, fb * 0.5
    return c


def board_rh(t_in, rh_in, t_board):
    return rh_in * p_sat(t_in) / p_sat(t_board)


def g(t, rh, n=N_COPPER, beta=BETA, h_d=H_D, w=W, ea=EA):
    rh = min(100.0, max(0.0, rh))
    step = 1.0 + beta * 0.5 * (1.0 + math.tanh((rh - h_d) / (2.0 * w)))
    t1, t2 = 298.15, t + 273.15
    return (rh / 50.0) ** n * step * math.exp(ea * (t2 - t1) / (K_EV * t1 * t2))


def off_over_on(t_in, rh_in, rise, **law):
    """How many times faster a board corrodes switched off than running
    with its air warmed by ``rise`` kelvin."""
    return g(t_in, rh_in, **law) / g(t_in + rise, board_rh(t_in, rh_in, t_in + rise), **law)


def median_at_limit(sigma=SIGMA):
    return CAL_YEARS / math.exp(sigma * STD.inv_cdf(CAL_LOSS))


def life(rate, metal="silver", sigma=SIGMA):
    """(median years, % lost in five years, years to 1 %)."""
    median = median_at_limit(sigma) * G1[metal] / rate
    lost = STD.cdf(math.log(5.0 / median) / sigma)
    return median, 100.0 * lost, median * math.exp(sigma * STD.inv_cdf(0.01))


def duty(on_ratio, u):
    return u * on_ratio + (1.0 - u)


def humidity_rows():
    return [(t, rh, [board_rh(t, rh, t + r) for r in (0, 5, 10, 15)])
            for t, rh in ((30, 80), (35, 60), (15, 90), (25, 50))]


def lifetime_rows():
    return [(label, rate, *life(rate)) for label, rate in (
        ("G1 limit", 200), ("G2 limit", 1000), ("G3 limit", 2000),
        ("G3 with an 80 % filter", 400), ("GX", 4000))]


def ratio_rows():
    """Off against running at 30 °C and 80 %, by rise and metal."""
    return [(rise, off_over_on(30, 80, rise, n=N_COPPER), off_over_on(30, 80, rise, n=N_SILVER))
            for rise in (5, 10, 15)]


def sweep():
    """The off-over-on ratio at 30 °C, 80 %, 10 K with one guess moved at a
    time, copper's law."""
    base = dict(n=N_COPPER, beta=BETA, h_d=H_D, w=W, ea=EA)
    out = []
    for name, lo, hi in (("n", 1.0, 4.0), ("beta", 3.0, 30.0), ("h_d", 50.0, 70.0),
                         ("w", 1.5, 6.0), ("ea", 0.15, 0.8)):
        row = [name, lo, hi]
        for value in (lo, hi):
            law = dict(base)
            law[name] = value
            row.append(off_over_on(30, 80, 10, **law))
        out.append(row)
    return out


def five_year_loss(t_in, rh_in, board_rise, u, rates):
    """% of boards lost in five years by either metal, taken as independent,
    for a server powered a share ``u`` of the time whose board air runs
    ``board_rise`` kelvin over the inlet while powered."""
    survive = 1.0
    for metal, n in (("copper", N_COPPER), ("silver", N_SILVER)):
        on = 1.0 / off_over_on(t_in, rh_in, board_rise, n=n)
        rate = rates[metal] * duty(on, u)
        if rate > 0:
            survive *= 1.0 - life(rate, metal)[1] / 100.0
    return 100.0 * (1.0 - survive)


def break_even_fraction(t_in, rh_in, board_rise, rates, loss_pct=0.5):
    """The smallest powered share of time that keeps the five-year loss at
    ``loss_pct``, by golden-section narrowing (the loss falls with u).
    DCI-288's lab, cold spare or running spare, turns on this number."""
    lo, hi = 0.0, 1.0
    if five_year_loss(t_in, rh_in, board_rise, 1.0, rates) > loss_pct:
        return None
    if five_year_loss(t_in, rh_in, board_rise, 0.0, rates) <= loss_pct:
        return 0.0
    r = (math.sqrt(5.0) - 1.0) / 2.0
    while hi - lo > 1e-9:
        mid = hi - r * (hi - lo)
        if five_year_loss(t_in, rh_in, board_rise, mid, rates) > loss_pct:
            lo = mid
        else:
            hi = mid
    return hi


def main(argv):
    print("\nBoard humidity from the inlet (no estimate but the rise)\n")
    print("| Inlet | Off | 5 K | 10 K | 15 K |\n|---|---|---|---|---|")
    for t, rh, row in humidity_rows():
        print(f"| {t} °C, {rh} % | " + " | ".join(f"{x:.1f} %" for x in row) + " |")
    print("\nOff against running, 30 °C and 80 % at the inlet\n")
    print("| Rise | Copper (n = 3, the item's law) | Silver (n = 1) |\n|---|---|---|")
    for rise, cu, ag in ratio_rows():
        print(f"| {rise} K | {cu:.1f} x | {ag:.1f} x |")
    print(f"\nDuty cycle at 10 K, copper: off half the time ages "
          f"{duty(1 / off_over_on(30, 80, 10), 0.5) * off_over_on(30, 80, 10):.1f} x "
          "faster than always on")
    print("\nSilver lifetimes at the coupon's own conditions (illustrative)\n")
    print("| Site | Rate, Å/month | Median life | Lost in 5 years | Time to 1 % |\n|---|---|---|---|---|")
    for label, rate, median, lost, to_one in lifetime_rows():
        print(f"| {label} | {rate} | {median:.1f} y | {lost:.2f} % | {to_one:.2f} y |")
    if "--sweep" in argv:
        print("\nOff-over-on at 30 °C, 80 %, 10 K (copper's law, 36.7 x at the "
              "stated guesses) with one guess moved\n")
        print("| Constant | Low | High | Ratio at low | Ratio at high |\n|---|---|---|---|---|")
        for name, lo, hi, r_lo, r_hi in sweep():
            print(f"| {name} | {lo:g} | {hi:g} | {r_lo:.1f} x | {r_hi:.1f} x |")
        print("\nFive-year loss at the G2 limit by sigma\n")
        print("| sigma | Median, y | Lost in 5 years |\n|---|---|---|")
        for sigma in (0.5, 0.65, 0.8, 1.0, 1.2):
            median, lost, _ = life(1000, sigma=sigma)
            print(f"| {sigma} | {median:.1f} | {lost:.1f} % |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
