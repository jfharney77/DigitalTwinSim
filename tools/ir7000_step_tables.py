#!/usr/bin/env python3
"""Recompute every table in DellIR7000/spec_transient.md (DCI-248), independently.

    python3 tools/ir7000_step_tables.py            # print the tables
    python3 tools/ir7000_step_tables.py --check    # the document agrees
    python3 tools/ir7000_step_tables.py --write    # rewrite its tables
    python3 tools/ir7000_step_tables.py --json     # the numbers, for the tests

This file shares no code with ``DellIR7000/backend/app/transient.py`` and
imports nothing from the repository: standard library only. Where the backend
integrates each 10 ms step with the exact exponential of a frozen-coefficient
balance, this takes plain forward-Euler steps of 2 ms; where the backend
walks a queue of fluid parcels down the return pipe, this keeps the whole
history and bisects the pumped volume; where the backend reads
``twinkit.fluids``, this types Dow's printed 40 °C row. The twin's own
estimates are typed here once, in ``TWIN``, so a changed constant in the
backend shows up as a failed comparison in
``DellIR7000/backend/tests/test_transient.py``, which is the point.

The tables in the document sit between ``<!-- table:NAME -->`` and
``<!-- /table -->`` markers.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "DellIR7000" / "spec_transient.md"

# --- Read from a source ---------------------------------------------------------

#: Dow, DOWFROST technical data sheet, page 3, 30 % propylene glycol by
#: volume at 40 °C: kg/m³ and kJ/(kg·K).
DOW_30V_40C = (1019.56, 3.903)
J_PER_L_K = DOW_30V_40C[0] * DOW_30V_40C[1]            # 3,979.3 J/(L·K)
W_PER_LPM_K = J_PER_L_K / 60.0                         # 66.32 W per L/min per K

#: Specific heat of copper near room temperature, J/(kg·K).
COPPER_CP = 385.0

# --- The twin's own figures (typed from DellIR7000, not imported) ---------------

TWIN = {
    # The engine's three loaded steps: (W, L/min).
    "steps": ((60_000.0, 90.0), (150_000.0, 225.0), (264_000.0, 395.0)),
    # Estimates, all of them.
    "hot_litres": 40.0,
    "copper_kg": 55.0,
    "pipe_litres": 8.0,
    "pump_lag_s": 2.0,
    "flow_min": 40.0,
    "flow_max": 450.0,
    "set_point_k": 10.0,
    "limit_k": 15.0,
    "settle_band_k": 0.5,
    "ramp_s": 1.0,
    "step_at_s": 10.0,
    "duration_s": 300.0,
    "light_step_w": 75_000.0,
    "delays_s": (0.1, 0.5, 1.0, 2.0, 5.0),
}

DT = 0.002


def heat_capacity(hot_litres: float, copper_kg: float) -> float:
    return hot_litres * J_PER_L_K + copper_kg * COPPER_CP


def tuning(q0: float, f0: float, *, cap: float, pipe: float, lag: float,
           set_point: float | None = None) -> dict:
    """SIMC PI settings around one operating point, with the half rule."""
    gain = q0 / (W_PER_LPM_K * f0 * f0)                # K per L/min, magnitude
    tau = cap / (W_PER_LPM_K * f0)
    dead_pipe = 60.0 * pipe / f0
    dead = dead_pipe + lag / 2.0
    tau1 = tau + lag / 2.0
    kc = tau1 / (gain * 2.0 * dead)
    ti = min(tau1, 8.0 * dead)
    return {"q0": q0, "f0": f0, "gain": gain, "tau": tau, "deadPipe": dead_pipe,
            "dead": dead, "tau1": tau1, "kc": kc, "ti": ti,
            "rise": q0 / (W_PER_LPM_K * f0)}


def run(strategy: str, *, q0: float | None = None, q1: float | None = None,
        delay: float = 1.0, cap_scale: float = 1.0,
        pipe: float | None = None, lag: float | None = None,
        trim: bool = True, dt: float = DT, as_spec: bool = False) -> dict:
    """One load step, forward Euler. Returns the summary and a few probes.

    ``as_spec`` reruns the DCI-248 spec's scratch method: the sensor reads the
    rise ``60 V_p / F(now)`` seconds ago, a delay taken from the flow at this
    instant, instead of the fluid that has travelled ``V_p`` litres; and the
    integrator is clamped to the flow range. It exists to show where the
    spec's figures came from, and no other table uses it."""
    t = TWIN
    (qa, fa), _, (qc, fc) = t["steps"]
    q0 = qa if q0 is None else q0
    q1 = qc if q1 is None else q1
    pipe = t["pipe_litres"] if pipe is None else pipe
    lag = t["pump_lag_s"] if lag is None else lag
    cap = cap_scale * heat_capacity(t["hot_litres"], t["copper_kg"])
    sp, lim, band = t["set_point_k"], t["limit_k"], t["settle_band_k"]
    t0, ramp, dur = t["step_at_s"], t["ramp_s"], t["duration_s"]
    lo, hi = t["flow_min"], t["flow_max"]

    def heat(at: float) -> float:
        if at <= t0:
            return q0
        if at >= t0 + ramp:
            return q1
        return q0 + (q1 - q0) * (at - t0) / ramp

    kc = ti = 0.0
    if strategy == "hold":
        flow = fa
    elif strategy == "full":
        flow = fc
    else:
        flow = q0 / (W_PER_LPM_K * sp)
        point = (qc, fc) if strategy == "pi-full" else (qa, fa)
        tn = tuning(*point, cap=cap, pipe=pipe, lag=lag)
        kc, ti = tn["kc"], tn["ti"]
    flow_before = flow
    bias = flow
    x = q0 / (W_PER_LPM_K * flow)
    x_before = x

    n = int(round(dur / dt))
    vols = [0.0] * (n + 1)          # litres pumped by each instant
    rises = [x] * (n + 1)
    integ = 0.0
    held = bias                     # as_spec only: the integrator, in L/min
    peak, above = x, 0.0
    last_out = None
    heat_in = heat_out = 0.0
    vol = 0.0
    lo_i = 0
    at_dead = None
    for i in range(n):
        now = i * dt
        vols[i], rises[i] = vol, x
        # What the return sensor reads: the parcel that left `pipe` litres ago.
        want = vol - pipe
        if as_spec:
            j = i - int(60.0 * pipe / flow / dt)
            seen = rises[j] if j >= 0 else x_before
        elif want <= 0.0:
            seen = x_before
        else:
            j = bisect.bisect_right(vols, want, lo_i, i + 1) - 1
            lo_i = j
            v0, v1 = vols[j], vols[j + 1] if j + 1 <= i else vols[j]
            w = 0.0 if v1 <= v0 else (want - v0) / (v1 - v0)
            seen = rises[j] + w * ((rises[j + 1] if j + 1 <= i else rises[j]) - rises[j])
        q = heat(now)
        if strategy in ("hold", "full"):
            cmd = bias
        else:
            err = seen - sp
            base = bias
            if strategy == "feedforward":
                base = heat(now - delay) / (W_PER_LPM_K * sp)
            if as_spec and strategy != "feedforward":
                held = min(hi, max(lo, held + kc * err / ti * dt))
                base, integ = held, 0.0
            raw = base + (kc * (err + integ / ti) if (trim or strategy != "feedforward") else 0.0)
            cmd = min(hi, max(lo, raw))
            stuck = (raw > hi and err > 0.0) or (raw < lo and err < 0.0)
            if not stuck:
                integ += err * dt
        # Metrics on the state at `now`.
        if now >= t0:
            if x > peak:
                peak = x
            if x > lim:
                above += dt
            if abs(x - sp) > band:
                last_out = now
        if at_dead is None and now >= t0 + 60.0 * pipe / flow_before:
            at_dead = x
        heat_in += q * dt
        heat_out += W_PER_LPM_K * flow * x * dt
        dx = (q - W_PER_LPM_K * flow * x) / cap
        df = (cmd - flow) / lag
        vol += flow / 60.0 * dt
        x += dx * dt
        flow += df * dt
    if last_out is None:
        settle = 0.0
    elif last_out >= dur - 10.0:
        settle = None
    else:
        settle = last_out + dt - t0
    stored = cap * (x - x_before)
    return {
        "strategy": strategy, "peak": peak, "above": above, "settle": settle,
        "final": x, "finalFlow": flow, "flowBefore": flow_before,
        "pumpRatio": (flow_before / fc) ** 3,
        "headsFor": q1 / (W_PER_LPM_K * flow) if strategy in ("hold", "full") else sp,
        "riseAtDeadTime": at_dead,
        "energyResidual": (heat_in - heat_out - stored) / heat_in,
        "kc": kc, "ti": ti,
    }


def numbers() -> dict:
    t = TWIN
    cap = heat_capacity(t["hot_litres"], t["copper_kg"])
    (qa, fa), (qb, fb), (qc, fc) = t["steps"]
    lin = [tuning(q, f, cap=cap, pipe=t["pipe_litres"], lag=t["pump_lag_s"])
           for q, f in t["steps"]]
    main = [run(s) for s in ("hold", "pi-light", "pi-full", "feedforward", "full")]
    sweep = [dict(run("feedforward", delay=d), delay=d) for d in t["delays_s"]]
    light = [run(s, q1=t["light_step_w"]) for s in ("pi-light", "pi-full", "feedforward")]
    sens = []
    for label, kw in (
        ("heat capacity halved", {"cap_scale": 0.5}),
        ("heat capacity doubled", {"cap_scale": 2.0}),
        ("pipe 4 L", {"pipe": 4.0}),
        ("pipe 16 L", {"pipe": 16.0}),
        ("pump lag 0.5 s", {"lag": 0.5}),
        ("pump lag 5 s", {"lag": 5.0}),
    ):
        sens.append({"label": label, "capacity": cap * kw.get("cap_scale", 1.0),
                     "pi": run("pi-light", **kw), "piFull": run("pi-full", **kw), "ff": run("feedforward", **kw)})
    scratch = [dict(run("pi-light", as_spec=True), case="full"),
               dict(run("pi-full", as_spec=True), case="full"),
               dict(run("pi-light", q1=t["light_step_w"], as_spec=True), case="light"),
               dict(run("pi-full", q1=t["light_step_w"], as_spec=True), case="light")]
    # The two hand checks.
    tau = lin[0]["tau"]
    dead_pipe = lin[0]["deadPipe"]
    x_end = qc / (W_PER_LPM_K * fa)
    x_start = qa / (W_PER_LPM_K * fa)
    checks = {
        "capacity": cap,
        "wPerLpmK": W_PER_LPM_K,
        "holdHeadsFor": x_end,
        "deadTimeS": dead_pipe,
        "deadTimeGrowthLinear": (qc - qa) / cap * dead_pipe,
        "deadTimeGrowthExact": (x_end - x_start) * (1.0 - math.exp(-dead_pipe / tau)),
        "ffLagBound": (qc - qa) * t["pump_lag_s"] / cap,
        "ffNoTrimNoDelayPeak": run("feedforward", delay=0.0, trim=False)["peak"],
        "pumpRatioTwin": (fa / fc) ** 3,
    }
    return {"linear": lin, "main": main, "sweep": sweep, "light": light,
            "sensitivity": sens, "scratch": scratch, "checks": checks}


# --- The document's tables -------------------------------------------------------

NAMES = {
    "hold": "Flow held at the pre-step 90 L/min",
    "pi-light": "Return-temperature PI, tuned at 60 kW",
    "pi-full": "Return-temperature PI, tuned at 264 kW",
    "feedforward": "Feedforward from rack power + PI trim",
    "full": "Full flow (395 L/min) all the time",
}


#: The DCI-248 spec's own peaks, K, for the runs its method changes.
SPEC_PEAKS = {("full", "pi-light"): 18.34, ("full", "pi-full"): 16.70,
              ("light", "pi-light"): 10.76, ("light", "pi-full"): 13.24}


def _settle(v) -> str:
    return "not settled" if v is None else f"{v:.1f} s"


def tables(num: dict | None = None) -> dict[str, str]:
    num = num or numbers()
    out: dict[str, str] = {}

    rows = ["| Point | Flow, L/min | Gain, K per L/min | τ, s | Pipe dead time, s | θ, s | τ₁, s | K_c, L/min per K | τ_I, s |",
            "|---|---|---|---|---|---|---|---|---|"]
    for r in num["linear"]:
        rows.append(f"| {r['q0'] / 1000:.0f} kW | {r['f0']:.0f} | −{r['gain']:.4f} | {r['tau']:.2f} | "
                    f"{r['deadPipe']:.2f} | {r['dead']:.2f} | {r['tau1']:.2f} | {r['kc']:.1f} | {r['ti']:.2f} |")
    out["linear"] = "\n".join(rows)

    rows = ["| Strategy | Peak rise, K | Above 15 K | Within ±0.5 K of 10 K after | Pump power before the step, of full flow |",
            "|---|---|---|---|---|"]
    for r in num["main"]:
        peak = (f"{r['peak']:.2f} at 300 s, heading for {r['headsFor']:.2f}"
                if r["strategy"] == "hold" else f"{r['peak']:.2f}")
        rows.append(f"| {NAMES[r['strategy']]} | {peak} | {r['above']:.1f} s | {_settle(r['settle'])} | "
                    f"1/{1 / r['pumpRatio']:.1f} |")
    out["main"] = "\n".join(rows)

    rows = ["| Telemetry delay, s | Peak rise, K | Above 15 K | Within ±0.5 K after |", "|---|---|---|---|"]
    for r in num["sweep"]:
        rows.append(f"| {r['delay']:g} | {r['peak']:.2f} | {r['above']:.1f} s | {_settle(r['settle'])} |")
    out["sweep"] = "\n".join(rows)

    rows = ["| Strategy, 60 → 75 kW | Peak rise, K | Within ±0.5 K after |", "|---|---|---|"]
    for r in num["light"]:
        rows.append(f"| {NAMES[r['strategy']]} | {r['peak']:.2f} | {_settle(r['settle'])} |")
    out["light"] = "\n".join(rows)

    rows = ["| Varied | C, kJ/K | PI tuned at 60 kW: peak, K | above 15 K | PI tuned at 264 kW: peak, K | above 15 K | Feedforward + trim: peak, K | above 15 K |",
            "|---|---|---|---|---|---|---|---|"]
    for r in num["sensitivity"]:
        rows.append(f"| {r['label']} | {r['capacity'] / 1000:.1f} | {r['pi']['peak']:.2f} | {r['pi']['above']:.1f} s | "
                    f"{r['piFull']['peak']:.2f} | {r['piFull']['above']:.1f} s | "
                    f"{r['ff']['peak']:.2f} | {r['ff']['above']:.1f} s |")
    out["sensitivity"] = "\n".join(rows)

    plain = {("full", r["strategy"]): r for r in num["main"]}
    plain.update({("light", r["strategy"]): r for r in num["light"]})
    rows = ["| Run | Spec's figure, K | Delay from the flow now: peak, K | above 15 K | within ±0.5 K after | Plug flow, as served: peak, K |",
            "|---|---|---|---|---|---|"]
    for r in num["scratch"]:
        end = "264" if r["case"] == "full" else "75"
        rows.append(f"| {NAMES[r['strategy']]}, 60 → {end} kW | {SPEC_PEAKS[r['case'], r['strategy']]:.2f} | "
                    f"{r['peak']:.2f} | {r['above']:.1f} s | {_settle(r['settle'])} | "
                    f"{plain[r['case'], r['strategy']]['peak']:.2f} |")
    out["scratch"] = "\n".join(rows)

    c = num["checks"]
    rows = ["| Check | Value |", "|---|---|",
            f"| Heat capacity of the lump, C | {c['capacity'] / 1000:.2f} kJ/K |",
            f"| Coolant, W per L/min per K | {c['wPerLpmK']:.2f} |",
            f"| Rise the held flow heads for | {c['holdHeadsFor']:.2f} K |",
            f"| Pipe dead time at 90 L/min | {c['deadTimeS']:.2f} s |",
            f"| Growth in that dead time, straight line (ΔQ·θ/C) | {c['deadTimeGrowthLinear']:.2f} K |",
            f"| Growth in that dead time, exact | {c['deadTimeGrowthExact']:.2f} K |",
            f"| Feedforward overshoot bound, ΔQ·τ_p/C | {c['ffLagBound']:.2f} K |",
            f"| Simulated overshoot, no delay and no trim | {c['ffNoTrimNoDelayPeak'] - TWIN['set_point_k']:.2f} K |",
            f"| Pump power at 90 of 395 L/min, (90/395)³ | 1/{1 / c['pumpRatioTwin']:.1f} |"]
    out["checks"] = "\n".join(rows)
    return out


BLOCK = re.compile(r"(<!-- table:([a-z0-9-]+) -->\n)((?:(?!<!-- ).)*?)(\n?<!-- /table -->)", re.S)


def render(doc: str, tabs: dict[str, str]) -> str:
    def swap(m: re.Match) -> str:
        name = m.group(2)
        if name not in tabs:
            raise SystemExit(f"{DOC.name}: unknown table {name!r}")
        return f"{m.group(1)}{tabs[name]}\n<!-- /table -->"
    return BLOCK.sub(swap, doc)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    num = numbers()
    if args.json:
        print(json.dumps(num, indent=1))
        return 0
    tabs = tables(num)
    if args.check or args.write:
        doc = DOC.read_text(encoding="utf-8")
        new = render(doc, tabs)
        missing = sorted(set(tabs) - {m.group(2) for m in BLOCK.finditer(doc)})
        if missing:
            print(f"{DOC.name}: no table markers for {', '.join(missing)}", file=sys.stderr)
            return 1
        if args.write:
            DOC.write_text(new, encoding="utf-8")
            return 0
        if new != doc:
            print(f"{DOC.name} is stale: python3 tools/ir7000_step_tables.py --write", file=sys.stderr)
            return 1
        return 0
    for name, text in tabs.items():
        print(f"## {name}\n{text}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
