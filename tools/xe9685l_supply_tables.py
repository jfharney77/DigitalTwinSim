#!/usr/bin/env python3
"""Recompute every table in DellPowerEdgeXE9685L/spec_supply_temperature.md (DCI-383).

This is the second implementation of the supply-water model. It imports
nothing from the repo and reaches each figure by a different method from
``DellPowerEdgeXE9685L/backend/app/supply.py``:

* the die temperature is the Lambert W form of the fixed point, with W
  computed here by Halley's iteration (the backend runs Newton on the heat
  balance itself);
* the runaway supply is found by bisecting on whether a fixed point exists
  (the backend uses the closed form of Lemma 1);
* the governed clock and the full-clock limit are found by bisection on the
  clock and on the supply (the backend uses the closed forms of Lemma 3);
* a forward-Euler integration of ``C dT/dt = P(T) - (T - T_in)/R`` settles on
  the same temperatures and diverges past the runaway supply.

The twin's ``tests/test_supply.py`` runs it with ``--json`` and compares the
two figure by figure.

    python3 tools/xe9685l_supply_tables.py           # the tables, as text
    python3 tools/xe9685l_supply_tables.py --json    # the pinned numbers

Standard library only.
"""

from __future__ import annotations

import json
import math
import sys

# --- inputs -------------------------------------------------------------------

# Engine figures (DellPowerEdgeXE9685L/backend/app/engine.py).
GPU_FULL_W = 1000.0         # Dell's technical guide, read through a summary
SERVER_FLOW_LPM = 20.0      # the twin's illustrative flow
RHO_KG_L = 1.01956          # Dow, 30 % PG by volume, 40 C row
CP_J_KG_K = 3903.0          # the same row
ENGINE_LIQUID_W = 8 * 1000 + 2 * 400 + 300   # GPUs, processors, NVLink switch

# Estimates (spec_supply_temperature.md says what each rests on).
GPU_FLOW_LPM = 16.0         # of the 20, to the eight GPU plates
T_REF_C = 65.0              # the die temperature the 1,000 W is taken at
LEAK_SHARE = 0.12           # leakage's part of the 1,000 W at T_REF_C
DOUBLING_K = 20.0           # leakage doubles every 20 K
ALPHA = 2.6                 # switching power goes as clock ** ALPHA
T_MAX_C = 88.0              # the die limit the governor holds
F_MIN = 0.5                 # the lowest clock the governor may choose
R_JC = 0.020                # K/W, die to plate base
R_CONV = 0.012              # K/W, plate fins to fluid, clean
HEAT_CAPACITY_J_K = 200.0   # die, lid and plate, for the Euler check only

LAYOUTS = {
    # name: (plates on one path, L/min on that path)
    "parallel": (1, GPU_FLOW_LPM / 8),
    "series": (2, GPU_FLOW_LPM / 4),
    "series-low-flow": (2, GPU_FLOW_LPM / 8),
}


class Gpu:
    """One GPU and its plate. Everything a what-if changes is a field."""

    def __init__(self, foul=1.0, flow_lpm=2.0, leak_share=LEAK_SHARE,
                 doubling_k=DOUBLING_K, t_max=T_MAX_C, r_jc=R_JC,
                 r_conv=R_CONV, alpha=ALPHA, cap_w=None, isothermal=False):
        self.capacity = flow_lpm / 60.0 * RHO_KG_L * CP_J_KG_K     # W/K
        conv = r_conv * foul
        if isothermal:
            # A plate whose base is at one temperature: effectiveness form.
            ntu = 1.0 / (conv * self.capacity)
            self.r = r_jc + 1.0 / (self.capacity * (1.0 - math.exp(-ntu)))
        else:
            self.r = r_jc + conv + 1.0 / (2.0 * self.capacity)
        self.leak_ref = GPU_FULL_W * leak_share
        self.dyn = GPU_FULL_W - self.leak_ref
        self.k = math.log(2.0) / doubling_k
        self.t_max = t_max
        self.alpha = alpha
        self.cap_w = cap_w

    def leak(self, t):
        return self.leak_ref * math.exp(self.k * (t - T_REF_C))

    def watts(self, t, f):
        return self.dyn * f ** self.alpha + self.leak(t)


# --- Lambert W by Halley's iteration ------------------------------------------

def lambert_w(x, branch=0):
    """W(x) for -1/e <= x < 0 on branch 0 (W >= -1) or -1 (W <= -1)."""
    if x < -1.0 / math.e:
        if x > -1.0 / math.e - 1e-15:
            return -1.0
        raise ValueError("no real W")
    if x == 0.0:
        return 0.0
    p = math.sqrt(2.0 * (math.e * x + 1.0))
    if branch == 0:
        w = -1.0 + p - p * p / 3.0 if x < -0.25 else x * (1.0 - x)
    else:
        w = -1.0 - p - p * p / 3.0 if x > -0.25 else math.log(-x) - math.log(-math.log(-x))
    for _ in range(100):
        e = math.exp(w)
        f = w * e - x
        if f == 0.0:
            break
        denom = e * (w + 1.0) - (w + 2.0) * f / (2.0 * w + 2.0) if w != -1.0 else 0.0
        if denom == 0.0:
            break
        step = f / denom
        w -= step
        if abs(step) < 1e-15 * (1.0 + abs(w)):
            break
    return w


def roots(gpu, t_in, f):
    """Both steady die temperatures, or None when there is none.

    T = a + R L_ref e^{k (T - T_ref)} with a = t_in + R P_d. Put u = T - a:
    u = c e^{k u}, so -k u e^{-k u} = -k c and u = -W(-k c) / k."""
    a = t_in + gpu.r * gpu.dyn * f ** gpu.alpha
    c = gpu.r * gpu.leak_ref * math.exp(gpu.k * (a - T_REF_C))
    x = -gpu.k * c
    if x < -1.0 / math.e:
        return None
    return (a - lambert_w(x, 0) / gpu.k, a - lambert_w(x, -1) / gpu.k)


def die(gpu, t_in, f=1.0):
    r = roots(gpu, t_in, f)
    return None if r is None else r[0]


def bisect(fn, lo, hi, n=200):
    """The point where fn turns from True to False on [lo, hi]."""
    for _ in range(n):
        mid = (lo + hi) / 2.0
        if fn(mid):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def runaway_inlet(gpu, f=1.0):
    """The warmest inlet with a steady state at clock f, by bisection on
    whether one exists."""
    return bisect(lambda t: roots(gpu, t, f) is not None, -200.0, 300.0)


def ok(gpu, t_in, f):
    """Is clock f allowed: a steady die at or under the limit, and under the
    power cap if there is one."""
    t = die(gpu, t_in, f)
    if t is None or t > gpu.t_max:
        return False
    return gpu.cap_w is None or gpu.watts(t, f) <= gpu.cap_w


def governed(gpu, t_in):
    """(clock, die, watts, state) with the governor working."""
    if ok(gpu, t_in, 1.0):
        f, state = 1.0, "full"
    elif ok(gpu, t_in, F_MIN):
        f, state = bisect(lambda x: ok(gpu, t_in, x), F_MIN, 1.0), "throttled"
        # bisect returns the midpoint of the last bracket; step to the safe side
        while not ok(gpu, t_in, f):
            f = math.nextafter(f, 0.0)
    else:
        t = die(gpu, t_in, F_MIN)
        if t is None:
            return (F_MIN, None, None, "runaway")
        return (F_MIN, t, gpu.watts(t, F_MIN), "over-limit")
    t = die(gpu, t_in, f)
    return (f, t, gpu.watts(t, f), state)


def full_clock_limit(gpu):
    """The warmest inlet at which clock 1 is allowed."""
    return bisect(lambda t: ok(gpu, t, 1.0), -200.0, 300.0)


def floor_limit(gpu):
    """The warmest inlet at which the lowest clock still holds the limit."""
    return bisect(lambda t: ok(gpu, t, F_MIN), -200.0, 300.0)


def gain(gpu, t):
    return gpu.r * gpu.k * gpu.leak(t)


# --- plates in series ---------------------------------------------------------

def path(gpu, supply, plates):
    """March one path: each plate's inlet is the last one's outlet."""
    out, t_in = [], supply
    for _ in range(plates):
        f, t, w, state = governed(gpu, t_in)
        out.append((t_in, f, t, w, state))
        if w is None:
            break
        t_in = t_in + w / gpu.capacity
    return out


def path_full_clock_limit(gpu, plates):
    def all_full(supply):
        rows = path(gpu, supply, plates)
        return len(rows) == plates and all(r[4] == "full" for r in rows)
    return bisect(all_full, -200.0, 300.0)


def path_runaway(gpu, plates):
    """The warmest supply at which every plate on the path has a steady
    state at full clock with no governor."""
    def steady(supply):
        t_in = supply
        for _ in range(plates):
            t = die(gpu, t_in, 1.0)
            if t is None:
                return False
            t_in += gpu.watts(t, 1.0) / gpu.capacity
        return True
    return bisect(steady, -200.0, 300.0)


# --- forward Euler ------------------------------------------------------------

def euler(gpu, t_in, f=1.0, dt=0.05, t_end=60_000.0, start=None):
    """Integrate C dT/dt = P(T) - (T - t_in)/R from the inlet temperature.
    Returns (temperature, seconds, settled)."""
    t = t_in if start is None else start
    clock = 0.0
    while clock < t_end:
        rate = (gpu.watts(t, f) - (t - t_in) / gpu.r) / HEAT_CAPACITY_J_K
        if abs(rate) < 1e-10:
            return (t, clock, True)
        t += rate * dt
        clock += dt
        if t > 400.0:
            return (t, clock, False)
    return (t, clock, True)


# --- the tables ---------------------------------------------------------------

SUPPLIES = (25.0, 30.0, 35.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0)
FOULS = (1.0, 1.5, 2.0, 3.0)


def gpu_for(layout="parallel", **kw):
    plates, flow = LAYOUTS[layout]
    return Gpu(flow_lpm=flow, **kw), plates


def tables():
    out = {}
    clean, _ = gpu_for()
    out["capacity_w_per_k"] = clean.capacity
    out["r_eff"] = clean.r
    out["k_per_k"] = clean.k
    out["supply_for_ledger_watts"] = T_REF_C - clean.r * GPU_FULL_W

    # The flow split closes on the engine's own coolant rise.
    other = (ENGINE_LIQUID_W - 8 * GPU_FULL_W) / (
        (SERVER_FLOW_LPM - GPU_FLOW_LPM) / 60.0 * RHO_KG_L * CP_J_KG_K)
    gpu_rise = GPU_FULL_W / clean.capacity
    out["gpu_plate_rise_at_1000w"] = gpu_rise
    out["mixed_rise"] = (GPU_FLOW_LPM * gpu_rise
                         + (SERVER_FLOW_LPM - GPU_FLOW_LPM) * other) / SERVER_FLOW_LPM
    out["engine_rise"] = ENGINE_LIQUID_W / (SERVER_FLOW_LPM / 60.0 * RHO_KG_L * CP_J_KG_K)

    # Table 1: clean plate, own feed.
    rows = {}
    for s in SUPPLIES:
        f, t, w, state = governed(clean, s)
        rows[f"{s:g}"] = {
            "clock": f, "die": t, "watts": w, "state": state,
            "leak": clean.leak(t), "gain": gain(clean, t),
            "blind_die": s + clean.r * GPU_FULL_W,
        }
    out["clean"] = rows
    out["blind_limit"] = clean.t_max - clean.r * GPU_FULL_W

    # Loop gain at fixed die temperatures.
    out["gain_at"] = {f"{t:g}": gain(clean, t) for t in (65.0, 75.0, 85.0, 88.0)}

    # Table 2: fouling.
    rows = {}
    for m in FOULS:
        g, _ = gpu_for(foul=m)
        l_star = 1.0 / (g.r * g.k)
        t_star = T_REF_C + math.log(l_star / g.leak_ref) / g.k
        rows[f"{m:g}"] = {
            "r_eff": g.r, "l_star": l_star, "t_star": t_star,
            "runaway": runaway_inlet(g), "limit": full_clock_limit(g),
            "floor": floor_limit(g),
            "clock_at": {f"{s:g}": governed(g, s)[0] for s in (35.0, 40.0, 50.0, 60.0)},
        }
    out["fouling"] = rows

    # Table 3: layouts.
    rows = {}
    for name in LAYOUTS:
        g, plates = gpu_for(name)
        rows[name] = {
            "r_eff": g.r,
            "limit": path_full_clock_limit(g, plates),
            "runaway": path_runaway(g, plates),
            "at": {
                f"{s:g}": [
                    {"inlet": r[0], "clock": r[1], "die": r[2], "watts": r[3]}
                    for r in path(g, s, plates)
                ]
                for s in (30.0, 40.0, 45.0)
            },
        }
    out["layouts"] = rows

    # Table 4: a 1,000 W power cap.
    capped, _ = gpu_for(cap_w=GPU_FULL_W)
    out["cap"] = {
        "limit": full_clock_limit(capped),
        "at": {
            f"{s:g}": dict(zip(("clock", "die", "watts"), governed(capped, s)[:3]))
            for s in SUPPLIES
        },
    }

    # Table 5: sensitivities, each one change from the defaults.
    cases = {
        "base": {},
        "leak-8": {"leak_share": 0.08},
        "leak-16": {"leak_share": 0.16},
        "leak-20": {"leak_share": 0.20},
        "doubling-15": {"doubling_k": 15.0},
        "doubling-25": {"doubling_k": 25.0},
        "doubling-30": {"doubling_k": 30.0},
        "tmax-83": {"t_max": 83.0},
        "tmax-93": {"t_max": 93.0},
        "rjc-015": {"r_jc": 0.015},
        "rjc-025": {"r_jc": 0.025},
        "flow-1.5": {"flow_lpm": 1.5},
        "flow-3": {"flow_lpm": 3.0},
        "alpha-2.2": {"alpha": 2.2},
        "alpha-3": {"alpha": 3.0},
        "isothermal": {"isothermal": True},
    }
    rows = {}
    for name, kw in cases.items():
        g = Gpu(**kw)
        rows[name] = {
            "r_eff": g.r, "limit": full_clock_limit(g), "runaway": runaway_inlet(g),
            "clock_55": governed(g, 55.0)[0],
        }
    out["sensitivity"] = rows

    # Table 6: forward Euler against the fixed point.
    rows = {}
    run = runaway_inlet(clean)
    for s in (30.0, 45.0, 55.0, run - 0.5, run + 0.5, 65.0):
        t, seconds, settled = euler(clean, s)
        fp = die(clean, s)
        rows[f"{s:.4f}"] = {
            "supply": s, "euler": t if settled else None, "seconds": seconds,
            "settled": settled, "fixed_point": fp,
            "tau": None if fp is None else clean.r * HEAT_CAPACITY_J_K / (1.0 - gain(clean, fp)),
        }
    out["euler"] = rows

    # The upper root is unstable: start just above it and the die runs away,
    # start just below and it falls back to the lower one.
    lower, upper = roots(clean, 45.0, 1.0)
    out["upper_root_45"] = upper
    out["from_above_upper"] = euler(clean, 45.0, start=upper + 0.01)[2]
    out["from_below_upper"] = euler(clean, 45.0, start=upper - 0.01)[0]
    out["lower_root_45"] = lower
    return out


def show(out):
    p = print
    p(f"plate capacity rate {out['capacity_w_per_k']:.2f} W/K, R_eff {out['r_eff']:.5f} K/W, "
      f"k {out['k_per_k']:.5f} /K")
    p(f"supply at which the die is at {T_REF_C:g} C and the GPU draws the ledger's "
      f"1,000 W: {out['supply_for_ledger_watts']:.2f} C")
    p(f"plate rise at 1,000 W {out['gpu_plate_rise_at_1000w']:.3f} K; mixed "
      f"{out['mixed_rise']:.4f} K; engine {out['engine_rise']:.4f} K")
    p("\nclean plate, own feed")
    p("supply   die    watts  leak  clock  gain   blind die")
    for s, r in out["clean"].items():
        p(f"{s:>5}  {r['die']:6.2f} {r['watts']:7.1f} {r['leak']:5.0f}  {r['clock']:.4f} "
          f"{r['gain']:.4f}  {r['blind_die']:6.2f}")
    p(f"leakage-blind limit {out['blind_limit']:.2f} C")
    p("gain at die " + ", ".join(f"{t} C: {g:.4f} (x{1 / (1 - g):.3f})"
                                 for t, g in out["gain_at"].items()))
    p("\nfouling")
    p("  x    R_eff     L*     T*   runaway  limit   floor   clock at 35/40/50/60")
    for m, r in out["fouling"].items():
        clocks = " ".join(f"{v:.4f}" for v in r["clock_at"].values())
        p(f"{m:>4}  {r['r_eff']:.5f} {r['l_star']:6.1f} {r['t_star']:6.2f}  {r['runaway']:6.2f} "
          f"{r['limit']:6.2f}  {r['floor']:6.2f}  {clocks}")
    p("\nlayouts")
    for name, r in out["layouts"].items():
        p(f"{name}: R_eff {r['r_eff']:.5f}, full-clock limit {r['limit']:.2f} C, "
          f"runaway {r['runaway']:.2f} C")
        for s, plates in r["at"].items():
            cells = "; ".join(f"in {x['inlet']:.2f} die {x['die']:.2f} {x['watts']:.0f} W "
                              f"clock {x['clock']:.4f}" for x in plates)
            p(f"   supply {s}: {cells}")
    p(f"\n1,000 W cap: full-clock limit {out['cap']['limit']:.2f} C")
    for s, r in out["cap"]["at"].items():
        p(f"{s:>5}  die {r['die']:6.2f}  {r['watts']:7.1f} W  clock {r['clock']:.4f}")
    p("\nsensitivity (one change each)")
    for name, r in out["sensitivity"].items():
        p(f"{name:>12}  R_eff {r['r_eff']:.5f}  limit {r['limit']:6.2f}  "
          f"runaway {r['runaway']:6.2f}  clock at 55 C {r['clock_55']:.4f}")
    p("\nforward Euler")
    for r in out["euler"].values():
        if r["settled"]:
            p(f"supply {r['supply']:.2f}: settles at {r['euler']:.4f} C (fixed point "
              f"{r['fixed_point']:.4f}), tau {r['tau']:.1f} s")
        else:
            p(f"supply {r['supply']:.2f}: past 400 C after {r['seconds']:.0f} s, no fixed point")
    p(f"upper root at 45 C supply: {out['upper_root_45']:.2f} C; from 0.01 K above it "
      f"{'settles' if out['from_above_upper'] else 'runs away'}, from 0.01 K below it "
      f"returns to {out['from_below_upper']:.3f} C")


if __name__ == "__main__":
    result = tables()
    if "--json" in sys.argv:
        json.dump(result, sys.stdout, indent=1, sort_keys=True)
        sys.stdout.write("\n")
    else:
        show(result)
