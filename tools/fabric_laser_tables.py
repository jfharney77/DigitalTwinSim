#!/usr/bin/env python3
"""DCI-348, second implementation: the laser-wear tables, from scratch.

Imports nothing from ``twinkit`` or from any backend. Where the shared module
``twinkit/laserlife.py`` uses closed forms and an orthogonal-polynomial fit,
this file solves the same questions another way: bisection on the wear law,
a finite difference for the slope, 3 x 3 normal equations for the quadratic
fit. The two seeded simulations of the catalog spec live here (seeds 3480 and
348); the tests feed the series generated here to both implementations.

    python3 tools/fabric_laser_tables.py            # every table
    python3 tools/fabric_laser_tables.py --quick    # identities only

Every input is an estimate unless ``PhysicsFabric/spec_laserlife.md`` names a
source for it. The fleets are synthetic; none of the percentages is an
industry failure rate.
"""

from __future__ import annotations

import math
import random
import sys

BOLTZMANN_J_PER_K = 1.380649e-23
ELECTRON_VOLT_J = 1.602176634e-19
DAYS_PER_YEAR = 365.25


# --- Identities ---------------------------------------------------------------

def arrhenius(temp_c: float, ref_c: float = 50.0, ea_ev: float = 0.40) -> float:
    ea_j = ea_ev * ELECTRON_VOLT_J
    rate = lambda c: math.exp(-ea_j / (BOLTZMANN_J_PER_K * (c + 273.15)))
    return rate(temp_c) / rate(ref_c)


def light_db(t_over_ts: float, h: float, m: float) -> float:
    """Light lost at time t (in units of the ceiling time) with the current
    pinned at 1 + h."""
    need = 1.0 + h * t_over_ts ** m
    have = 1.0 + h
    return 10.0 * math.log10(need / have) if need > have else 0.0


def ratio_to_loss(loss_db: float = 1.0, h: float = 0.5, m: float = 0.5) -> float:
    """Bisection: the multiple of the ceiling time at which loss_db is gone."""
    lo, hi = 1.0, 2.0
    while light_db(hi, h, m) < loss_db:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if light_db(mid, h, m) < loss_db:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def slope_after_ceiling(ts_days: float, h: float = 0.5, m: float = 0.5, k: float = 2.0) -> float:
    """Electrical dB per day just after the ceiling, by forward difference."""
    eps = 1e-7
    return -k * (light_db(1.0 + eps, h, m) - light_db(1.0, h, m)) / (eps * ts_days)


def mean_slope_first_db(ts_days: float, h: float = 0.5, m: float = 0.5, k: float = 2.0) -> float:
    """Electrical dB per day averaged over the first optical dB."""
    return -k * 1.0 / ((ratio_to_loss(1.0, h, m) - 1.0) * ts_days)


def swap_p_star(gpus: int = 1024, lost_min: float = 25.0, usd_per_gpu_h: float = 2.5,
                emergency: float = 150.0, labour: float = 150.0, module: float = 1200.0,
                life_share: float = 0.05) -> tuple[float, float]:
    job = gpus * lost_min / 60.0 * usd_per_gpu_h
    return job, (labour + module * life_share) / (job + emergency)


def lognormal_cdf(x: float, median: float, sd: float) -> float:
    return 0.5 * math.erfc(-math.log(x / median) / (sd * math.sqrt(2.0)))


# --- The quadratic fit, by normal equations -------------------------------------

def solve3(a: list[list[float]], b: list[float]) -> list[float]:
    m = [row[:] + [rhs] for row, rhs in zip(a, b)]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        for r in range(3):
            if r != col:
                f = m[r][col] / m[col][col]
                for c in range(col, 4):
                    m[r][c] -= f * m[col][c]
    return [m[i][3] / m[i][i] for i in range(3)]


def window_z(ys: list[float]) -> float:
    """gamma / se(gamma) for y = a + b x + g x^2, x = 0..n-1, by solving the
    normal equations and inverting for the variance of g."""
    n = len(ys)
    base = ys[0]
    y = [v - base for v in ys]           # conditioning only; g is unchanged
    xs = [float(i) for i in range(n)]
    s = [sum(x ** p for x in xs) for p in range(5)]
    xtx = [[s[0], s[1], s[2]], [s[1], s[2], s[3]], [s[2], s[3], s[4]]]
    xty = [sum(v for v in y), sum(x * v for x, v in zip(xs, y)), sum(x * x * v for x, v in zip(xs, y))]
    a, b, g = solve3(xtx, xty)
    rss = sum((v - a - b * x - g * x * x) ** 2 for x, v in zip(xs, y))
    var_g = solve3(xtx, [0.0, 0.0, 1.0])[2]       # (X'X)^-1 [2][2]
    se = math.sqrt(rss / (n - 3) * var_g)
    return g / se if se > 0.0 else math.inf


def z_series(ys: list[float], window: int) -> list[float]:
    return [window_z(ys[j:j + window]) for j in range(len(ys) - window + 1)]


def scan(zs: list[float], z: float, k: int) -> tuple[list[int], int]:
    """Indices at which a run of k consecutive values above z completes
    (each run counted once), and how many such runs."""
    hits: list[int] = []
    run = 0
    for i, v in enumerate(zs):
        run = run + 1 if v > z else 0
        if run == k:
            hits.append(i)
    return hits, len(hits)


# --- Simulation one: the rapid-degradation detector (seed 3480) -------------------

RAPID_SEED = 3480
RECORD_DAYS = 365
CEILING_MEDIAN_Y = 20.0
HEADROOM = 0.5
FAIL_AT = 0.3


def rapid_lanes(seed: int = RAPID_SEED, defective: int = 400, healthy: int = 400,
                days: int = RECORD_DAYS) -> list[dict]:
    """Lane parameters and one standard-normal draw per day. The same draws
    are scaled by sigma for every row of the table, so rows differ only in
    what the row varies."""
    rng = random.Random(seed)
    a = HEADROOM / math.sqrt(CEILING_MEDIAN_Y * DAYS_PER_YEAR)   # per sqrt(day)
    lanes = []
    for i in range(defective + healthy):
        bad = i < defective
        onset = rng.uniform(60.0, 200.0) if bad else None
        ttf = rng.lognormvariate(math.log(60.0), 0.5) if bad else None
        noise = [rng.gauss(0.0, 1.0) for _ in range(days)]
        lanes.append({"id": i, "defective": bad, "onset": onset, "ttf": ttf,
                      "fail_day": onset + ttf if bad else None, "a": a, "noise": noise})
    return lanes


def rapid_series(lane: dict, sigma: float) -> list[float]:
    """Corrected bias over its starting value, one reading a day, ending at
    the last day before the laser fails."""
    out = []
    for d, e in enumerate(lane["noise"]):
        if lane["defective"] and d >= lane["fail_day"]:
            break
        y = 1.0 + lane["a"] * math.sqrt(d)
        if lane["defective"] and d > lane["onset"]:
            tau = lane["ttf"] / math.sqrt(FAIL_AT)
            y += ((d - lane["onset"]) / tau) ** 2
        out.append(y + sigma * e)
    return out


def percentile(values: list[float], q: float) -> float:
    s = sorted(values)
    if not s:
        return float("nan")
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def score(lanes: list[dict], zs_by_lane: list[list[float]], window: int, z: float, k: int) -> dict:
    """Catch counts from the z-series. A defective lane is caught when a run
    completes at or after its onset and before it fails; the warning is the
    failure day minus that day. A run that completes before the onset is an
    early alarm (noise, not the defect) and is counted apart. Lanes whose
    failure falls after the record are not scored."""
    caught = missed = early = unscored = 0
    warnings: list[float] = []
    alarms = 0
    for lane, zs in zip(lanes, zs_by_lane):
        hits, n = scan(zs, z, k)
        days = [h + window - 1 for h in hits]
        if not lane["defective"]:
            alarms += n
            continue
        if lane["fail_day"] >= RECORD_DAYS:
            unscored += 1
            continue
        early += sum(1 for d in days if d < lane["onset"])
        after = [d for d in days if d >= lane["onset"]]
        if after:
            caught += 1
            warnings.append(lane["fail_day"] - after[0])
        else:
            missed += 1
    healthy = sum(1 for lane in lanes if not lane["defective"])
    lane_years = healthy * RECORD_DAYS / DAYS_PER_YEAR
    return {
        "window": window, "z": z, "k": k,
        "caught": caught, "missed": missed, "unscored": unscored, "early": early,
        "p10": percentile(warnings, 0.10), "p50": percentile(warnings, 0.50),
        "p90": percentile(warnings, 0.90),
        "false_alarms": alarms,
        "false_per_1000_lane_years": 1000.0 * alarms / lane_years,
    }


RAPID_ROWS = ((21, 4.0, 1, 0.005), (28, 4.0, 3, 0.005), (28, 5.0, 3, 0.005),
              (28, 4.0, 3, 0.02), (28, 5.0, 3, 0.02))


def rapid_table(lanes: list[dict] | None = None) -> list[dict]:
    lanes = lanes if lanes is not None else rapid_lanes()
    cache: dict[tuple[int, float], list[list[float]]] = {}
    rows = []
    for window, z, k, sigma in RAPID_ROWS:
        key = (window, sigma)
        if key not in cache:
            cache[key] = [z_series(rapid_series(lane, sigma), window) for lane in lanes]
        row = score(lanes, cache[key], window, z, k)
        row["sigma"] = sigma
        rows.append(row)
    return rows


# --- Simulation two: fleet wear-out to the ceiling (seed 348) --------------------

FLEET_SEED = 348
FLEET_LANES = 8192
FLEET_LOG_SD = 0.8
HOT_SHARE = 0.25
COOL_C, HOT_C = 55.0, 65.0
SUDDEN_PER_YEAR = 0.005
HORIZON_DAYS = 30.0


def fleet(seed: int = FLEET_SEED, lanes: int = FLEET_LANES, median_y: float = CEILING_MEDIAN_Y,
          log_sd: float = FLEET_LOG_SD) -> list[dict]:
    """Each lane's ceiling time in days at its own port temperature."""
    rng = random.Random(seed)
    out = []
    for i in range(lanes):
        hot = rng.random() < HOT_SHARE
        life_ref = rng.lognormvariate(math.log(median_y), log_sd)
        ts = life_ref * DAYS_PER_YEAR / arrhenius(HOT_C if hot else COOL_C)
        out.append({"id": i, "hot": hot, "ts_days": ts, "seed": rng.getrandbits(32)})
    return out


def fleet_counts(lanes: list[dict], age_y: float) -> dict:
    age = age_y * DAYS_PER_YEAR
    past = [lane for lane in lanes if lane["ts_days"] <= age]
    soon = [lane for lane in lanes if age < lane["ts_days"] <= age + HORIZON_DAYS]
    return {
        "age_y": age_y, "past": len(past), "past_pct": 100.0 * len(past) / len(lanes),
        "soon": len(soon), "soon_hot": sum(1 for lane in soon if lane["hot"]),
        "past_hot": sum(1 for lane in past if lane["hot"]),
        "sudden_30d": len(lanes) * SUDDEN_PER_YEAR * HORIZON_DAYS / DAYS_PER_YEAR,
    }


def fleet_expected(age_y: float, median_y: float = CEILING_MEDIAN_Y, log_sd: float = FLEET_LOG_SD,
                   lanes: int = FLEET_LANES) -> dict:
    """The same counts from the lognormal's own distribution function."""
    cool = lognormal_cdf(age_y * arrhenius(COOL_C), median_y, log_sd)
    hot = lognormal_cdf(age_y * arrhenius(HOT_C), median_y, log_sd)
    frac = (1.0 - HOT_SHARE) * cool + HOT_SHARE * hot
    return {"past": lanes * frac, "hot_share": HOT_SHARE * hot / frac if frac > 0.0 else 0.0}


def history(lane: dict, age_y: float, history_days: int, sigma: float) -> tuple[list[float], list[float]]:
    """Days since install and the relative rise read on each of the last
    ``history_days`` days, for a lane still under its ceiling."""
    rng = random.Random(lane["seed"])
    age = age_y * DAYS_PER_YEAR
    ts = [age - history_days + 1 + j for j in range(history_days)]
    ds = [HEADROOM * math.sqrt(t / lane["ts_days"]) + sigma * rng.gauss(0.0, 1.0) for t in ts]
    return ts, ds


def p_reach(ts: list[float], ds: list[float], at_day: float, h: float = HEADROOM) -> float:
    """P(rise >= h at at_day) from a square-root fit through the install
    baseline: A = sum(sqrt(t) d) / sum(t), its error from the residuals."""
    sx = sum(ts)                                   # sum of (sqrt t)^2
    a = sum(math.sqrt(t) * d for t, d in zip(ts, ds)) / sx
    rss = sum((d - a * math.sqrt(t)) ** 2 for t, d in zip(ts, ds))
    se = math.sqrt(rss / (len(ts) - 1) / sx)
    x = math.sqrt(at_day)
    return 0.5 * math.erfc(-(a * x - h) / (se * x) / math.sqrt(2.0))


def candidates(lanes: list[dict], age_y: float) -> list[dict]:
    """Lanes under the ceiling whose rise is within 10 % of it. For the rest
    the flag is out of reach: 30 more days adds under 3 % to sqrt(t) at these
    ages, and the fit's error is a small fraction of a percent."""
    age = age_y * DAYS_PER_YEAR
    return [lane for lane in lanes if age < lane["ts_days"] < age / 0.81]


FLEET_ROWS = ((3.0, 90, 0.005), (3.0, 90, 0.02), (4.0, 180, 0.005), (4.0, 180, 0.02))
P_STARS = (0.05, 0.3)


def fleet_flags(lanes: list[dict], age_y: float, history_days: int, sigma: float,
                p_star: float) -> dict:
    age = age_y * DAYS_PER_YEAR
    flag = tp = fp = 0
    truly = sum(1 for lane in lanes if age < lane["ts_days"] <= age + HORIZON_DAYS)
    for lane in candidates(lanes, age_y):
        ts, ds = history(lane, age_y, history_days, sigma)
        if p_reach(ts, ds, age + HORIZON_DAYS) > p_star:
            flag += 1
            if lane["ts_days"] <= age + HORIZON_DAYS:
                tp += 1
            else:
                fp += 1
    return {"age_y": age_y, "history": history_days, "sigma": sigma, "p_star": p_star,
            "flag": flag, "tp": tp, "fp": fp, "missed": truly - tp}


def fleet_flag_table(lanes: list[dict] | None = None) -> list[dict]:
    lanes = lanes if lanes is not None else fleet()
    return [fleet_flags(lanes, age, hist, sigma, p) for age, hist, sigma in FLEET_ROWS for p in P_STARS]


# --- Printing ------------------------------------------------------------------

def main(argv: list[str]) -> int:
    print("Acceleration factor at T_ref = 50 C, Ea = 0.40 eV")
    print("  " + "  ".join(f"{t} C {arrhenius(t):.2f}" for t in (40, 50, 55, 60, 65, 70)))
    print(f"  65 C against 55 C: {arrhenius(65) / arrhenius(55):.3f}")
    print("\nTime to lose 1 dB of light, as a multiple of the ceiling time (h = 0.5)")
    for m in (0.5, 1.0):
        r = ratio_to_loss(1.0, 0.5, m)
        print(f"  m = {m}: {r:.4f} t_s, {r - 1:.4f} t_s after the ceiling; "
              f"margin slope at a 5-year ceiling {slope_after_ceiling(5 * DAYS_PER_YEAR, 0.5, m):.6f} dB/day, "
              f"mean over the first optical dB {mean_slope_first_db(5 * DAYS_PER_YEAR, 0.5, m):.6f}")
    job, p = swap_p_star()
    print(f"\nSwap rule: job loss ${job:,.0f}, p* = {p:.4f}")
    if "--quick" in argv:
        return 0

    lanes = fleet()
    print(f"\nFleet wear-out, {FLEET_LANES} lanes, seed {FLEET_SEED} (estimates)")
    for age in (1.5, 3.0, 4.0):
        c, e = fleet_counts(lanes, age), fleet_expected(age)
        print(f"  {age} y: past ceiling {c['past']} ({c['past_pct']:.2f} %, expected {e['past']:.0f}), "
              f"next 30 d {c['soon']} (hot {c['soon_hot']}), hot share of past {c['past_hot']}/{c['past']} "
              f"(expected {e['hot_share']:.2f}), sudden next 30 d {c['sudden_30d']:.2f}")
    for row in fleet_flag_table(lanes):
        print(f"  {row['age_y']} y, {row['history']} d, sigma {row['sigma']:.3f}, p* {row['p_star']}: "
              f"flag {row['flag']}, TP {row['tp']}, FP {row['fp']}, missed {row['missed']}")
    e = fleet_expected(4.0, median_y=47.5, log_sd=0.4)
    print(f"  on the one DFB life test read (median 47.5 y at 50 C, log-sd 0.4): "
          f"{e['past']:.3f} lanes past the ceiling at 4 y")

    print(f"\nRapid-degradation detector, 400 + 400 lanes, seed {RAPID_SEED} (estimates)")
    for row in rapid_table():
        print(f"  {row['window']} d, z {row['z']}, K {row['k']}, sigma {row['sigma']:.3f}: "
              f"caught {row['caught']}, missed {row['missed']}, not scored {row['unscored']}, "
              f"early {row['early']}, warning p10/p50/p90 {row['p10']:.0f}/{row['p50']:.0f}/{row['p90']:.0f} d, "
              f"false alarms {row['false_alarms']} ({row['false_per_1000_lane_years']:.1f} per 1,000 lane-years)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
