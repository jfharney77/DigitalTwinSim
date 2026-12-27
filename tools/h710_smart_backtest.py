#!/usr/bin/env python3
"""DCI-268, second implementation: the drive-health model, from scratch.

Imports nothing from ``twinkit`` or from any backend. Where
``DellPowerScaleH710/backend/app/drivehealth.py`` uses closed forms, this
file builds the chain's generator matrix and solves linear systems
(stationary mix, chance of failing before end of life), and it runs a seeded
event simulation of one chassis under each policy (seed 268).

    python3 tools/h710_smart_backtest.py              # tables and simulation
    python3 tools/h710_smart_backtest.py --quick      # tables only
    python3 tools/h710_smart_backtest.py --fit DIR    # fit rates to daily CSVs
    python3 tools/h710_smart_backtest.py --fit-zip data_Q3_2026.zip --summary OUT.json
                                         # the backtest on one Backblaze quarter

``--fit`` reads Backblaze-format daily files (date, serial_number, failure,
smart_5_raw, smart_187_raw, smart_188_raw, smart_197_raw, smart_198_raw) and
estimates the five rates from time spent in each state, checked against days
generated from the model itself (``self_test``). ``--fit-zip`` streams one
quarter's ZIP from Backblaze, day by day, and adds precision, recall and lead
time (``backtest``). It was run on 2026-12-26 on Q3 2026; the summary is
``DellPowerScaleH710/data/backblaze_2026q3_smart_fit.json``. The twin's
default answer is still the calibration below, not that fit.
"""

from __future__ import annotations

import csv
import glob
import math
import os
import random
import sys

HIT, FALSE_ALARM = 0.767, 0.042  # Backblaze, read 2026-12-19
N = 60
D = 0.20           # decommission rate, estimate
SPLIT, FASTER = 5.0, 10.0  # estimates
R_PLANNED, V_WASTED = 0.1, 0.5  # estimates


def rates(p: float) -> dict:
    """Solve the five unknowns from the fractions, the fleet rate and the
    two estimates, by stating each constraint as a residual and checking it."""
    pg = FALSE_ALARM / (SPLIT + 1)
    pf = FALSE_ALARM - pg
    ph = 1 - FALSE_ALARM
    lh = p * (1 - HIT) / ph
    lf = p * HIT / (pf + FASTER * pg)
    lg = FASTER * lf
    b = pg * (lg + D) / pf                     # G balance
    a = pf * (lf + b + D) / ph                 # F balance
    return dict(p=p, ph=ph, pf=pf, pg=pg, lh=lh, lf=lf, lg=lg, a=a, b=b)


def solve(m: list[list[float]], y: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(y)
    aug = [row[:] + [y[i]] for i, row in enumerate(m)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(aug[r][c]))
        aug[c], aug[piv] = aug[piv], aug[c]
        for r in range(n):
            if r != c:
                f = aug[r][c] / aug[c][c]
                aug[r] = [x - f * z for x, z in zip(aug[r], aug[c])]
    return [aug[i][n] / aug[i][i] for i in range(n)]


def slot_mix(k: dict, policy: str) -> list[float]:
    """Stationary share of a bay's time in H, F, G. A bay always holds a
    drive: failure, end of life and retirement all put a clean one in."""
    a, b, lf, lg = k["a"], k["b"], k["lf"], k["lg"]
    if policy == "any-flag":
        return [1.0, 0.0, 0.0]
    leave_f = lf + b + D
    if policy == "growth":
        # H -> F at a; F -> H at lf + D + b (a growing drive is retired at once).
        m = [[-a, leave_f], [1.0, 1.0]]
        h, f = solve(m, [0.0, 1.0])
        return [h, f, 0.0]
    leave_g = lg + D
    m = [[a, -leave_f, 0.0], [0.0, b, -leave_g], [1.0, 1.0, 1.0]]
    return solve(m, [0.0, 0.0, 1.0])


def absorb(k: dict) -> tuple[float, float]:
    """P(fails before end of life) from F and from G, by first-step analysis
    as a 2 x 2 linear system."""
    lf, lg, b = k["lf"], k["lg"], k["b"]
    m = [[lf + b + D, -b], [0.0, lg + D]]
    xf, xg = solve(m, [lf, lg])
    return xf, xg


def policy(k: dict, name: str) -> dict:
    h, f, g = slot_mix(k, name)
    xf, xg = absorb(k)
    unplanned = N * (h * k["lh"] + f * k["lf"] + g * k["lg"])
    if name == "wait":
        retire, good = 0.0, 0.0
    elif name == "growth":
        retire = N * f * k["b"]
        good = retire * xg
    else:
        retire = N * h * k["a"]
        good = retire * xf
    return dict(unplanned=unplanned, retire=retire, good=good, needless=retire - good)


def cost(row: dict, u: float) -> float:
    return row["unplanned"] * (1 + u) + row["good"] * (1 + R_PLANNED) + row["needless"] * (V_WASTED + R_PLANNED)


def cross(k: dict, first: str, second: str) -> float:
    """Bisect the u at which two policies cost the same."""
    g = lambda u: cost(policy(k, first), u) - cost(policy(k, second), u)
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if (g(mid) > 0) == (g(lo) > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def simulate(k: dict, name: str, years: float, seed: int) -> dict:
    """One chassis, bay by bay, event by event."""
    rng = random.Random(seed)
    count = dict(unplanned=0, retire=0, flags=0)
    time_in = [0.0, 0.0, 0.0]
    for _ in range(N):
        t, state = 0.0, 0
        while t < years:
            if state == 0:
                moves = [("fail", k["lh"]), ("flag", k["a"]), ("eol", D)]
            elif state == 1:
                moves = [("fail", k["lf"]), ("grow", k["b"]), ("eol", D)]
            else:
                moves = [("fail", k["lg"]), ("eol", D)]
            total = sum(r for _, r in moves)
            dt = rng.expovariate(total)
            time_in[state] += min(dt, years - t)
            t += dt
            if t >= years:
                break
            pick, acc = rng.random() * total, 0.0
            for what, r in moves:
                acc += r
                if pick < acc:
                    break
            if what == "fail":
                count["unplanned"] += 1
                state = 0
            elif what == "eol":
                state = 0
            elif what == "flag":
                count["flags"] += 1
                if name == "any-flag":
                    count["retire"] += 1
                    state = 0
                else:
                    state = 1
            else:  # grow
                if name == "growth":
                    count["retire"] += 1
                    state = 0
                else:
                    state = 2
    total_time = sum(time_in)
    return dict(unplanned=count["unplanned"] / years, retire=count["retire"] / years,
                mix=[x / total_time for x in time_in])


def two_more(window_h: float, p: float, speeds: list[float]) -> float:
    """Chance at least two of the other drives fail in the window, with each
    drive its own Bernoulli trial (no Poisson step)."""
    q = [1 - math.exp(-s * p / 8760 * window_h) for s in speeds]
    none = math.prod(1 - x for x in q)
    one = sum(x * math.prod(1 - y for j, y in enumerate(q) if j != i) for i, x in enumerate(q))
    return 1 - none - one


# --- fitting daily snapshots ------------------------------------------------------

FLAG_COLS = ("smart_5_raw", "smart_187_raw", "smart_188_raw", "smart_197_raw", "smart_198_raw")
GROW_COLS = ("smart_5_raw", "smart_197_raw", "smart_198_raw")
GROWTH_DAYS = 7      # growth is judged over seven days, as fit() does
HORIZON_DAYS = 30    # the spec's precision and recall horizon


def fit(days: list[dict[str, dict]]) -> dict:
    """``days`` is one dict per day: serial -> {failure, the five raw
    counters}. Returns yearly rates from time spent in each state. A drive's
    first seven days are left out: its seven-day growth is not known yet."""
    span = {"H": 0, "F": 0, "G": 0}
    fails = {"H": 0, "F": 0, "G": 0}
    hf = fg = 0
    past: dict[str, list[tuple]] = {}
    state_was: dict[str, str] = {}
    for day in days:
        for serial, row in day.items():
            vals = tuple(int(row.get(c) or 0) for c in FLAG_COLS)
            grow = tuple(int(row.get(c) or 0) for c in GROW_COLS)
            hist = past.setdefault(serial, [])
            hist.append(grow)
            if len(hist) > 8:
                hist.pop(0)
            if len(hist) < 8:
                continue  # growth over seven days is not defined yet
            if not any(vals):
                state = "H"
            elif any(now > then for now, then in zip(grow, hist[0])):
                state = "G"
            else:
                state = "F"
            before = state_was.get(serial)
            if before == "H" and state != "H":
                hf += 1
            if before == "F" and state == "G":
                fg += 1
            span[state] += 1
            if int(row.get("failure") or 0):
                fails[state] += 1
            state_was[serial] = state
    yr = lambda n, s: 365.0 * n / span[s] if span[s] else float("nan")
    return dict(lh=yr(fails["H"], "H"), lf=yr(fails["F"], "F"), lg=yr(fails["G"], "G"),
                a=yr(hf, "H"), b=yr(fg, "F"), drive_days=sum(span.values()),
                failures=sum(fails.values()))


def read_days(directory: str) -> list[dict[str, dict]]:
    out = []
    for path in sorted(glob.glob(os.path.join(directory, "*.csv"))):
        with open(path, newline="") as fh:
            out.append({row["serial_number"]: row for row in csv.DictReader(fh)})
    return out


def _num(text: str) -> int:
    # Backblaze writes raw counters as integers, occasionally as "12.0".
    return int(float(text)) if text else 0


def zip_days(path: str, min_tb: float, max_tb: float, skipped: dict):
    """Yield ``(date, {serial: row})`` from one Backblaze quarter's ZIP, one
    day at a time, without unpacking it. Keeps drives of ``min_tb`` to
    ``max_tb`` (decimal TB, from ``capacity_bytes``) that report at least one
    of the five counters; ``skipped`` counts the rest by reason."""
    import io
    import zipfile
    keep = ("failure", "model") + FLAG_COLS
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist()
                       if n.endswith(".csv") and "__MACOSX" not in n)
        for name in names:
            with z.open(name) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, newline="", encoding="utf-8"))
                day: dict[str, dict] = {}
                date = None
                for row in reader:
                    date = date or row["date"]
                    try:
                        tb = float(row["capacity_bytes"]) / 1e12
                    except ValueError:
                        tb = -1.0
                    if not min_tb - 0.5 <= tb <= max_tb + 0.5:
                        skipped["size"] = skipped.get("size", 0) + 1
                        continue
                    if not any(row[c] for c in FLAG_COLS):
                        skipped["no-counters"] = skipped.get("no-counters", 0) + 1
                        continue
                    day[row["serial_number"]] = {c: row[c] for c in keep}
            yield date, day


def backtest(days, horizon: int = HORIZON_DAYS) -> dict:
    """Everything step 2 of the spec asks of a real quarter, in one pass.

    The state rule and the rate estimates are ``fit``'s (seven-day growth,
    so a drive's first seven days are left out of the states). On top:

    * the fleet rate ``p`` over every kept drive-day;
    * the two anchors as this quarter shows them: the share of failures
      flagged on the day they failed, and the share of drive-days flagged
      among drives that did not fail in the quarter;
    * the fleet mix (pi_h, pi_f, pi_g) and the two structural estimates the
      twin uses, static flags per growing flag and lam_g / lam_f;
    * precision of F and G at a ``horizon``-day horizon (of drive-days in
      the state with ``horizon`` days of follow-up, the share whose drive
      failed within it) and recall (of failures with seven days of history,
      the share seen in the state in the ``horizon`` days before);
    * lead time from a drive's first growing day to its failure.

    A drive that leaves the data without a failure row counts as not
    failing. Returns plain numbers, ready for JSON."""
    span = {"H": 0, "F": 0, "G": 0}
    fails = {"H": 0, "F": 0, "G": 0}
    hf = fg = 0
    past: dict[str, list[tuple]] = {}
    state_was: dict[str, str] = {}
    runs: dict[str, list[list]] = {}      # serial -> [[first, last, state], ...]
    failed_on: dict[str, int] = {}
    flagged_at_failure = 0
    all_days = all_fail = 0
    op_flag_days: dict[str, int] = {}
    op_days: dict[str, int] = {}
    first_date = last_date = None
    n = -1
    for n, (date, day) in enumerate(days):
        first_date = first_date or date
        last_date = date
        for serial, row in day.items():
            vals = tuple(_num(row.get(c, "")) for c in FLAG_COLS)
            grow = tuple(_num(row.get(c, "")) for c in GROW_COLS)
            failure = _num(row.get("failure", ""))
            all_days += 1
            op_days[serial] = op_days.get(serial, 0) + 1
            if any(vals):
                op_flag_days[serial] = op_flag_days.get(serial, 0) + 1
            if failure:
                all_fail += 1
                failed_on[serial] = n
                flagged_at_failure += any(vals)
            hist = past.setdefault(serial, [])
            hist.append(grow)
            if len(hist) > GROWTH_DAYS + 1:
                hist.pop(0)
            if len(hist) < GROWTH_DAYS + 1:
                continue
            if not any(vals):
                state = "H"
            elif any(now > then for now, then in zip(grow, hist[0])):
                state = "G"
            else:
                state = "F"
            before = state_was.get(serial)
            if before == "H" and state != "H":
                hf += 1
            if before == "F" and state == "G":
                fg += 1
            span[state] += 1
            if failure:
                fails[state] += 1
            state_was[serial] = state
            r = runs.setdefault(serial, [])
            if r and r[-1][2] == state and r[-1][1] == n - 1:
                r[-1][1] = n
            else:
                r.append([n, n, state])
    last = n
    yr = lambda k, s: 365.0 * k / span[s] if span[s] else float("nan")
    total = sum(span.values())
    mix = {s: span[s] / total for s in span} if total else {}

    # Precision: drive-days in a state with `horizon` days of follow-up.
    prec = {"F": [0, 0], "G": [0, 0], "FG": [0, 0]}
    for serial, rs in runs.items():
        f = failed_on.get(serial)
        for first, end, s in rs:
            # Eligible days: follow-up to t + horizon is inside the quarter,
            # or the drive failed within the horizon.
            for key in (s, "FG") if s != "H" else ():
                lo, hi = first, end
                elig_hi = min(hi, last - horizon)
                eligible = max(0, elig_hi - lo + 1)
                hits = 0
                if f is not None:
                    a_, b_ = max(lo, f - horizon), min(hi, f)
                    hits = max(0, b_ - a_ + 1)
                    # Days that fail inside the horizon are eligible even
                    # when the quarter ends sooner.
                    extra = max(0, b_ - max(a_, elig_hi + 1) + 1) if b_ >= a_ else 0
                    eligible += extra
                prec[key][0] += hits
                prec[key][1] += eligible
    # Recall and lead time, over failures with a state history.
    rec = {"F": 0, "G": 0, "FG": 0}
    leads: list[int] = []
    counted = 0
    for serial, f in failed_on.items():
        rs = runs.get(serial)
        if not rs or rs[-1][1] < f:
            continue  # failed inside its first seven days
        counted += 1
        seen = {s for first, end, s in rs if end >= f - horizon and first <= f}
        rec["F"] += "F" in seen
        rec["G"] += "G" in seen
        rec["FG"] += bool(seen & {"F", "G"})
        first_g = next((first for first, end, s in rs if s == "G" and first <= f), None)
        if first_g is not None:
            leads.append(f - first_g)
    leads.sort()

    def q(xs: list[int], p_: float) -> float | None:
        return float(xs[min(len(xs) - 1, int(p_ * len(xs)))]) if xs else None

    survivors = [s for s in op_days if s not in failed_on]
    op_total = sum(op_days[s] for s in survivors)
    op_flag = sum(op_flag_days.get(s, 0) for s in survivors)
    fitted = dict(lh=yr(fails["H"], "H"), lf=yr(fails["F"], "F"), lg=yr(fails["G"], "G"),
                  a=yr(hf, "H"), b=yr(fg, "F"))
    return dict(
        first_day=first_date, last_day=last_date, days=last + 1,
        drives=len(op_days), drive_days=all_days, failures=all_fail,
        p=365.0 * all_fail / all_days if all_days else float("nan"),
        hit=flagged_at_failure / all_fail if all_fail else float("nan"),
        false_alarm=op_flag / op_total if op_total else float("nan"),
        state_drive_days=dict(span), state_failures=dict(fails),
        transitions=dict(h_to_flag=hf, f_to_g=fg),
        mix=dict(pi_h=mix.get("H"), pi_f=mix.get("F"), pi_g=mix.get("G")),
        static_per_growing=(mix["F"] / mix["G"]) if mix.get("G") else None,
        growing_faster=(fitted["lg"] / fitted["lf"]) if fitted["lf"] else None,
        fitted=fitted,
        horizon_days=horizon,
        precision={k: (v[0] / v[1] if v[1] else None) for k, v in prec.items()},
        precision_counts={k: v for k, v in prec.items()},
        recall={k: (v / counted if counted else None) for k, v in rec.items()},
        failures_with_history=counted,
        lead_days=dict(count=len(leads), p25=q(leads, 0.25), median=q(leads, 0.5),
                       p75=q(leads, 0.75)),
    )


def synthetic_days(k: dict, drives: int, n_days: int, seed: int) -> list[dict[str, dict]]:
    """Daily snapshots drawn from the model itself, for ``self_test``. A
    growing drive's pending-sector count rises every day."""
    rng = random.Random(seed)
    per_day = lambda r: 1 - math.exp(-r / 365.0)
    fleet = []
    for i in range(drives):
        # Start from the waiting fleet's own mix, or the first years are all clean.
        x = rng.random()
        state = 0 if x < k["ph"] else 1 if x < k["ph"] + k["pf"] else 2
        fleet.append(dict(state=state, r5=int(state > 0), r197=0, serial=f"S{i}"))
    serial = drives
    days = []
    for _ in range(n_days):
        today = {}
        for slot in fleet:
            s = slot["state"]
            lam = (k["lh"], k["lf"], k["lg"])[s]
            failed = rng.random() < per_day(lam)
            if s == 2:
                slot["r197"] += 1
            today[slot["serial"]] = dict(failure=int(failed), smart_5_raw=slot["r5"], smart_187_raw=0,
                                         smart_188_raw=0, smart_197_raw=slot["r197"], smart_198_raw=0)
            if failed or rng.random() < per_day(D):
                serial += 1
                slot.update(state=0, r5=0, r197=0, serial=f"S{serial}")
            elif s == 0 and rng.random() < per_day(k["a"]):
                slot.update(state=1, r5=1)
            elif s == 1 and rng.random() < per_day(k["b"]):
                slot.update(state=2)
        days.append(today)
    return days


def self_test(seed: int = 268, drives: int = 5000, n_days: int = 1000) -> dict:
    k = rates(0.015)
    return fit(synthetic_days(k, drives=drives, n_days=n_days, seed=seed))


def main(argv: list[str]) -> int:
    if "--fit-zip" in argv:
        import json
        path = argv[argv.index("--fit-zip") + 1]
        out = argv[argv.index("--summary") + 1] if "--summary" in argv else None
        lo, hi = 2.0, 24.0   # the H710's drive sizes, HDD_SIZES_TB
        skipped: dict = {}
        got = backtest(zip_days(path, lo, hi, skipped))
        got.update(source_file=os.path.basename(path), size_tb=[lo, hi], skipped_rows=skipped)
        k = rates(got["p"])
        got["calibrated_at_fitted_p"] = {key: k[key] for key in ("lh", "lf", "lg", "a", "b", "pf", "pg")}
        text = json.dumps(got, indent=1, sort_keys=True)
        if out:
            with open(out, "w") as fh:
                fh.write(text + "\n")
        print(text)
        return 0
    if "--fit" in argv:
        directory = argv[argv.index("--fit") + 1]
        got = fit(read_days(directory))
        print(f"{got['drive_days']:,} drive days, {got['failures']} failures")
        for key in ("lh", "lf", "lg", "a", "b"):
            print(f"  {key}: {got[key]:.4f} per year")
        return 0
    for p in (0.015, 0.0157):
        k = rates(p)
        xf, xg = absorb(k)
        print(f"\nfleet rate {p:.2%}: lh {k['lh']:.5f} lf {k['lf']:.4f} lg {k['lg']:.4f} "
              f"a {k['a']:.5f} b {k['b']:.4f}; fails before end of life: F {xf:.3f} G {xg:.3f}")
        print(f"  waiting fleet's mix by linear solve: {[round(x, 4) for x in slot_mix(k, 'wait')]}")
        for name in ("wait", "growth", "any-flag"):
            row = policy(k, name)
            line = f"  {name:9s} unplanned {row['unplanned']:.3f} retire {row['retire']:.3f} needless {row['needless']:.3f}"
            if "--quick" not in argv:
                sim = simulate(k, name, 4000.0, 268)
                line += f"   simulated {sim['unplanned']:.3f} / {sim['retire']:.3f}"
            print(line)
        print(f"  growth beats waiting above u = {cross(k, 'growth', 'wait'):.3f}; "
              f"any flag beats waiting above {cross(k, 'any-flag', 'wait'):.3f}; "
              f"any flag beats growth above {cross(k, 'any-flag', 'growth'):.3f}")
        for w in (8.0, 24e6 / 200 / 3600, 72.0):
            print(f"  window {w:5.1f} h: {two_more(w, p, [1.0] * 59):.2e} per failure; "
                  f"lot of 15 at x10 {two_more(w, p, [1.0] * 45 + [10.0] * 14):.2e}; "
                  f"whole chassis at x10 {two_more(w, p, [10.0] * 59):.2e}")
    if "--quick" not in argv:
        got = self_test()
        print(f"\nself-test of the fit on {got['drive_days']:,} synthetic drive days "
              f"({got['failures']} failures): " + ", ".join(f"{key} {got[key]:.4f}" for key in ("lh", "lf", "lg", "a", "b")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
