#!/usr/bin/env python3
"""Recompute every table in DellPowerEdgeR760Thermal/spec_room_ride_through.md
(DCI-283) by a route that shares no code with the twin.

    DellPowerEdgeR760Thermal/backend/.venv/bin/python tools/room_ridethrough_tables.py           # print
    DellPowerEdgeR760Thermal/backend/.venv/bin/python tools/room_ridethrough_tables.py --check   # the document agrees
    DellPowerEdgeR760Thermal/backend/.venv/bin/python tools/room_ridethrough_tables.py --write   # rewrite its tables

Each time is produced up to four ways and printed side by side:

1. the catalog spec's printed figure, typed in below;
2. ``twinkit.roomthermal``'s exact modal solution (fixed sink or no envelope);
3. ``twinkit.roomthermal``'s explicit-Euler step at 1 s, which is what the
   twin serves, in absolute temperatures with the envelope as a slab of cells;
4. **this file's own integration**, which imports nothing from (2) or (3):
   the equations are written out again, in *rises* above the pre-event state
   rather than absolute temperatures, stepped by classical Runge-Kutta, and
   the envelope is a semi-infinite solid answered by Duhamel's integral over
   the surface flux, not a slab of cells.

Route 4 is the independent one. Where it disagrees with the twin by more
than 1 % the ``--check`` fails, and
``DellPowerEdgeR760Thermal/backend/tests/test_ridethrough.py`` runs that
check. The spec's own room (14 kW, typed in here) and the twin's guided
scenario (heat from the engine, constants read from the twin's table so the
tables follow them) are both covered.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "DellPowerEdgeR760Thermal" / "spec_room_ride_through.md"

# --- The catalog spec's room, every figure an estimate -----------------------
SPEC_P = 20 * 700.0                       # W
SPEC_CA = 1.2 * 1005.0 * (6 * 4 * 3)      # J/K
SPEC_CS = 20 * 28 * 600.0 + 120 * 500.0   # J/K
SPEC_GS = 20 * 75.0                       # W/K
SPEC_H, SPEC_AREA = 4.0, 108.0            # W/(m²·K), m²
WATER_J_M3K = 4186.0 * 1000.0             # the spec's water
SUPPLY = 22.0
LINES = (27.0, 32.0, 35.0)
#: Coil and pump approach (K) used for the node-model rows.
COIL_APPROACH, LOOP_APPROACH = 12.0, 5.0

#: (case, metal, coil m³, loop m³, what is on the UPS, the spec's printed times in s)
SPEC_ROWS = [
    ("Air only (no metal, no water)", False, 0.0, 0.0, "none", (34, 75, 103)),
    ("Air and metal, fans off", True, 0.0, 0.0, "none", (50, 240, 432)),
    ("Fans on the UPS, 50 L in the coil", True, 0.05, 0.0, "fans", (270, 594, 822)),
    ("Fans and pumps, 0.25 m³ loop", True, 0.05, 0.25, "fans-and-pumps", (594, 1308, 1818)),
    ("Fans and pumps, 0.5 m³ loop", True, 0.05, 0.5, "fans-and-pumps", (1002, 2202, 3060)),
    ("Fans and pumps, 1.0 m³ loop", True, 0.05, 1.0, "fans-and-pumps", (1812, 3990, 5544)),
]


# --- Route 4: the equations again, in rises ----------------------------------

class Case:
    """A room in rises above its pre-event state. ``a``, ``s``, ``c``, ``l``
    are the rises of air, metal, coil water and loop water.

    Before the event the coil carries ``P`` out of the air and the pumps
    carry it on to the chiller, so in rises those steady flows cancel and
    what is left is the heat the stopped plant no longer removes, entering
    at the node it used to be removed from:

        none            Ca a' = P − Gs(a−s) − q_env
        fans            Ca a' =   − Gs(a−s) − q_env − Gw(a−c);  Cc c' = Gw(a−c) + P
        fans-and-pumps  as fans, with  Cc c' = Gw(a−c) − Gp(c−l);  Cl l' = Gp(c−l) + P − Q_ch
    """

    def __init__(self, p, ca, cs, gs, cc, cl, gw, gp, on_ups, h, area):
        self.p, self.ca, self.cs, self.gs = p, ca, cs, gs
        self.cc, self.cl, self.gw, self.gp = cc, cl, gw, gp
        self.fans = on_ups != "none" and cc > 0
        self.pumps = self.fans and on_ups == "fans-and-pumps" and cl > 0
        self.h, self.area = h, area

    def rates(self, y, q_env, chiller=0.0):
        a, s, c, l = y
        to_metal = self.gs * (a - s) if self.cs > 0 else 0.0
        da = -to_metal - q_env
        dc = dl = 0.0
        if self.fans:
            to_coil = self.gw * (a - c)
            da -= to_coil
            dc = to_coil
            if self.pumps:
                to_loop = self.gp * (c - l)
                dc -= to_loop
                dl = (to_loop + self.p - chiller) / self.cl
            else:
                dc += self.p
            dc /= self.cc
        else:
            da += self.p
        return (da / self.ca, to_metal / self.cs if self.cs > 0 else 0.0, dc, dl)


def rk4_times(case: Case, rises, envelope: str, dt: float = 0.25,
              max_s: float = 6 * 3600.0):
    """Times to each rise of the air by classical Runge-Kutta; the envelope
    is nothing or a fixed sink (``q = h·A·a``)."""
    g = case.h * case.area if envelope == "fixed" else 0.0

    def f(y):
        return case.rates(y, g * y[0])

    y = (0.0, 0.0, 0.0, 0.0)
    t, out, i = 0.0, [None] * len(rises), 0
    while i < len(rises) and t < max_s:
        k1 = f(y)
        k2 = f(tuple(v + 0.5 * dt * k for v, k in zip(y, k1)))
        k3 = f(tuple(v + 0.5 * dt * k for v, k in zip(y, k2)))
        k4 = f(tuple(v + dt * k for v, k in zip(y, k3)))
        nxt = tuple(v + dt * (p + 2 * q + 2 * r + w) / 6.0
                    for v, p, q, r, w in zip(y, k1, k2, k3, k4))
        while i < len(rises) and nxt[0] >= rises[i]:
            out[i] = t + dt * (rises[i] - y[0]) / (nxt[0] - y[0])
            i += 1
        y, t = nxt, t + dt
    return out


def duhamel_times(case: Case, rises, k, rho, c, dt: float = 1.0,
                  max_s: float = 3600.0):
    """Times to each rise with the envelope a semi-infinite solid behind a
    film. Its surface rise under a flux history q(τ) is Duhamel's integral

        θ(t) = 1/(e√π) ∫ q(τ) / √(t−τ) dτ,   e = √(kρc)

    taken with the flux constant over each step, which integrates exactly
    to ``2/(e√π) Σ q_j (√(t−t_j) − √(t−t_{j+1}))``."""
    e = math.sqrt(k * rho * c)
    coef = 2.0 / (e * math.sqrt(math.pi))
    flux: list[float] = []          # W/m² over each past step
    y = (0.0, 0.0, 0.0, 0.0)
    t, out, i, n = 0.0, [None] * len(rises), 0, 0
    roots = [0.0]
    while i < len(rises) and t < max_s:
        # Surface rise now from every past step.
        while len(roots) <= n:
            roots.append(math.sqrt(len(roots) * dt))
        theta = coef * sum(q * (roots[n - j] - roots[n - j - 1])
                           for j, q in enumerate(flux))
        q_now = case.h * (y[0] - theta)
        rate = case.rates(y, q_now * case.area)
        nxt = tuple(v + dt * r for v, r in zip(y, rate))
        while i < len(rises) and nxt[0] >= rises[i]:
            out[i] = t + dt * (rises[i] - y[0]) / (nxt[0] - y[0])
            i += 1
        flux.append(q_now)
        y, t, n = nxt, t + dt, n + 1
    return out


def duhamel_check() -> float:
    """The kernel against the textbook constant-flux answer
    ``2 q √(t/π) / e``: the largest relative error over an hour."""
    k, rho, c, q, dt = 1.4, 2300.0, 880.0, 40.0, 1.0
    e = math.sqrt(k * rho * c)
    worst = 0.0
    for n in (60, 600, 3600):
        theta = 2.0 / (e * math.sqrt(math.pi)) * sum(
            q * (math.sqrt((n - j) * dt) - math.sqrt((n - j - 1) * dt)) for j in range(n))
        exact = 2.0 * q * math.sqrt(n * dt / math.pi) / e
        worst = max(worst, abs(theta / exact - 1.0))
    return worst


def restart_peak(case: Case, restart_s: float, capacity_w: float, ramp_s: float,
                 k, rho, c, dt: float = 1.0) -> float:
    """Largest rise of the air through one restart, semi-infinite envelope.
    At the restart the fans and pumps are back and the chiller returns to
    ``capacity_w`` on a first-order ramp, taking no more than brings the
    loop back to where it started."""
    e = math.sqrt(k * rho * c)
    coef = 2.0 / (e * math.sqrt(math.pi))
    back = Case(case.p, case.ca, case.cs, case.gs, case.cc, case.cl, case.gw,
                case.gp, "fans-and-pumps", case.h, case.area)
    flux: list[float] = []
    roots = [0.0]
    y = (0.0, 0.0, 0.0, 0.0)
    peak, n = 0.0, 0
    steps = int((restart_s + 20 * ramp_s) / dt)
    for n in range(steps):
        t = n * dt
        while len(roots) <= n:
            roots.append(math.sqrt(len(roots) * dt))
        theta = coef * sum(q * (roots[n - j] - roots[n - j - 1])
                           for j, q in enumerate(flux))
        q_now = case.h * (y[0] - theta)
        if t >= restart_s:
            _, _, cw, l = y
            avail = capacity_w * (1.0 - math.exp(-(t - restart_s) / ramp_s))
            want = back.gp * (cw - l) + back.p + back.cl * l / dt
            chiller = max(0.0, min(avail, want))
            # With the plant back, in rises: the coil carries P + Gw(a−c)
            # out of the air again, so the air's own +P is cancelled.
            rate = back.rates(y, q_now * case.area, chiller)
        else:
            rate = case.rates(y, q_now * case.area)
        y = tuple(v + dt * r for v, r in zip(y, rate))
        flux.append(q_now)
        peak = max(peak, y[0])
    return peak


# --- Routes 2 and 3, and the twin: imported only to be compared --------------

def _twin():
    sys.path[:0] = [str(REPO / "DellPowerEdgeR760Thermal" / "backend"), str(REPO)]
    from twinkit import roomthermal as rt  # noqa: E402
    return rt


def spec_case(metal, coil_m3, loop_m3, on_ups, p=SPEC_P) -> Case:
    return Case(p, SPEC_CA, SPEC_CS if metal else 0.0, SPEC_GS if metal else 0.0,
                coil_m3 * WATER_J_M3K, loop_m3 * WATER_J_M3K,
                p / COIL_APPROACH, p / LOOP_APPROACH, on_ups, SPEC_H, SPEC_AREA)


def _fmt(s) -> str:
    if s is None:
        return "never"
    return f"{s:.0f} s" if s < 120 else f"{s / 60:.1f} min"


def table_fixed():
    """The spec's table: fixed-sink envelope, 14 kW."""
    rt = _twin()
    rises = [c - SUPPLY for c in LINES]
    rows, worst = [], 0.0
    for name, metal, coil, loop, on_ups, printed in SPEC_ROWS:
        own = rk4_times(spec_case(metal, coil, loop, on_ups), rises, "fixed")
        room = rt.Room(SPEC_CA, SPEC_CS if metal else 0.0, SPEC_GS if metal else 0.0,
                       coil * WATER_J_M3K, loop * WATER_J_M3K,
                       SPEC_P / COIL_APPROACH, SPEC_P / LOOP_APPROACH,
                       rt.Envelope("fixed", SPEC_AREA, SPEC_H))
        plant = rt.Plant(on_ups != "none", on_ups == "fans-and-pumps", 0.0)
        for line, rise, spec_s, mine in zip(LINES, rises, printed, own):
            exact = rt.time_to(rise, room, plant, SPEC_P)
            euler = rt.march(room, rt.steady(room, SUPPLY, SPEC_P), SPEC_P, plant,
                             1.0, SUPPLY + rise, 6 * 3600.0)
            worst = max(worst, abs(mine / exact - 1.0), abs(euler / exact - 1.0))
            rows.append(f"| {name} | {line:.0f} °C | {_fmt(spec_s)} | {_fmt(exact)} "
                        f"| {_fmt(euler)} | {_fmt(mine)} |")
    head = ["| Case | Line | Spec prints | Exact (modal) | Euler 1 s | This file (RK4, rises) |",
            "|---|---|---|---|---|---|"]
    return "\n".join(head + rows), worst


def table_slab():
    """The same room behind 150 mm of concrete: the twin's slab of cells
    against this file's semi-infinite solid."""
    rt = _twin()
    k, rho, c = 1.4, 2300.0, 880.0
    rises = [x - SUPPLY for x in LINES]
    rows, worst = [], 0.0
    for name, metal, coil, loop, on_ups, _ in SPEC_ROWS[:4]:
        dt = 1.0 if on_ups != "fans-and-pumps" else 4.0
        own = duhamel_times(spec_case(metal, coil, loop, on_ups), rises, k, rho, c,
                            dt=dt, max_s=3 * 3600.0)
        room = rt.Room(SPEC_CA, SPEC_CS if metal else 0.0, SPEC_GS if metal else 0.0,
                       coil * WATER_J_M3K, loop * WATER_J_M3K,
                       SPEC_P / COIL_APPROACH, SPEC_P / LOOP_APPROACH,
                       rt.Envelope("slab", SPEC_AREA, SPEC_H, k, rho, c, 0.15, 30))
        plant = rt.Plant(on_ups != "none", on_ups == "fans-and-pumps", 0.0)
        for line, rise, mine in zip(LINES, rises, own):
            cells = rt.march(room, rt.steady(room, SUPPLY, SPEC_P), SPEC_P, plant,
                             1.0, SUPPLY + rise, 3 * 3600.0)
            worst = max(worst, abs(mine / cells - 1.0))
            rows.append(f"| {name} | {line:.0f} °C | {_fmt(cells)} | {_fmt(mine)} |")
    head = ["| Case | Line | Twin (30 cells, Euler 1 s) | This file (semi-infinite, Duhamel) |",
            "|---|---|---|---|"]
    return "\n".join(head + rows), worst


def _guided():
    """The twin's guided scenario and what its route answers."""
    _twin()
    from app import ridethrough  # noqa: E402
    from app.constants import value as C  # noqa: E402
    from app.room_constants import ROOM_CONSTANTS  # noqa: E402
    from app.presets import GUIDED_SCENARIOS  # noqa: E402

    scenario = next(g.scenario for g in GUIDED_SCENARIOS if g.id == "cooling-stops")
    return scenario, ridethrough.compute(scenario), ROOM_CONSTANTS, C


def guided_case(answer, room_constants, C, on_ups, loop_m3=None) -> tuple[Case, tuple]:
    """The guided scenario's room rebuilt here from the twin's constants
    table and the row heat its engine reported."""
    R = {k: v.value for k, v in room_constants.items()}
    s = answer["settings"]
    n = answer["row_servers"]
    p = answer["row_heat_w"]
    water = 4193.9 * 1000.0         # J/(m³·K): water at 10 °C, 999.7 kg/m³ × 4.1952 kJ/(kg·K)
    racks = math.ceil(n / 20)
    loop = s.loop_water_m3 if loop_m3 is None else loop_m3
    case = Case(
        p, C("air_density_sl") * C("air_cp") * s.volume_m3,
        (n * R["room_server_metal_kj_per_k"] + racks * R["room_rack_kj_per_k"]) * 1000.0,
        n * R["room_server_coupling_w_per_k"],
        s.coil_water_l / 1000.0 * water, loop * water,
        p / R["room_coil_approach_k"], p / R["room_loop_approach_k"],
        on_ups, R["room_film_w_m2k"], s.envelope_m2)
    return case, (R["room_concrete_k"], R["room_concrete_rho"], R["room_concrete_c"])


def table_guided():
    """The guided scenario's unbroken times: the twin's route against this
    file's semi-infinite room at the same heat."""
    _, answer, room_constants, C = _guided()
    temps = [l.temp_c for l in answer["lines"][:3]]
    rises = [t - answer["supply_c"] for t in temps]
    rows, worst = [], 0.0
    for v in answer["variants"]:
        case, wall = guided_case(answer, room_constants, C, v.on_ups)
        dt = 1.0 if v.on_ups != "fans-and-pumps" else 4.0
        own = duhamel_times(case, rises, *wall, dt=dt, max_s=3 * 3600.0)
        for line, cross, mine in zip(temps, v.unbroken, own):
            worst = max(worst, abs(mine / cross.after_s - 1.0))
            rows.append(f"| {v.on_ups} | {line:.0f} °C | {_fmt(cross.after_s)} | {_fmt(mine)} |")
    head = [f"Row heat {answer['row_heat_w'] / 1000:.2f} kW "
            f"({answer['row_servers']} × {answer['server_heat_w']:.1f} W).", "",
            "| On the UPS | Line | Twin's route | This file |", "|---|---|---|---|"]
    return "\n".join(head + rows), worst


def own_min_loop(answer, room_constants, C, limit_c: float) -> float:
    """Smallest loop, to 0.01 m³, that keeps the air under ``limit_c``
    through the guided scenario's restart, by this file's integration."""
    R = {k: v.value for k, v in room_constants.items()}
    rise = limit_c - answer["supply_c"]
    restart = answer["settings"].restart_after_s

    def holds(m3: float) -> bool:
        on = "fans-and-pumps" if m3 > 0 else "fans"
        case, wall = guided_case(answer, room_constants, C, on, m3)
        return restart_peak(case, restart, R["room_chiller_capacity_ratio"] * case.p,
                            R["room_chiller_ramp_s"], *wall, dt=2.0) < rise

    m3 = 0.01
    while not holds(m3):
        m3 = round(m3 + 0.01, 2)
        if m3 > 5:
            raise SystemExit("no loop up to 5 m³ holds the line")
    return m3


def table_loop():
    _, answer, room_constants, C = _guided()
    limit = answer["lines"][0].temp_c
    mine = own_min_loop(answer, room_constants, C, limit)
    theirs = answer["min_loop_m3"]
    text = "\n".join([
        "| | Smallest loop holding the air under "
        f"{limit:.0f} °C through a {answer['settings'].restart_after_s / 60:.0f}-minute restart |",
        "|---|---|",
        "| Spec prints (one lump, restart instant) | about 0.26 m³ |",
        f"| Twin's route | {theirs:.2f} m³ |",
        f"| This file | {mine:.2f} m³ |",
    ])
    return text, abs(mine - theirs)


def own_event_air(case: Case, wall, heat: list[float], stop: int, restart: int | None,
                  capacity_w: float, ramp_s: float, dt: float = 1.0) -> list[float]:
    """The air's rise at each second of a run whose heat changes tick by
    tick (the engine's row watts), stopped at ``stop`` and restarted at
    ``restart``. Same rises and semi-infinite wall as above; the heat over
    its value at the stop enters at the air node whatever is running,
    because the steady flows the rises cancel were set by that value."""
    e = math.sqrt(wall[0] * wall[1] * wall[2])
    coef = 2.0 / (e * math.sqrt(math.pi))
    back = Case(case.p, case.ca, case.cs, case.gs, case.cc, case.cl, case.gw,
                case.gp, "fans-and-pumps", case.h, case.area)
    flux: list[float] = []
    roots = [0.0]
    y = (0.0, 0.0, 0.0, 0.0)
    out = [0.0] * len(heat)
    for i in range(stop, len(heat)):
        out[i] = y[0]
        n = i - stop
        while len(roots) <= n:
            roots.append(math.sqrt(len(roots) * dt))
        theta = coef * sum(q * (roots[n - j] - roots[n - j - 1])
                           for j, q in enumerate(flux))
        q_now = case.h * (y[0] - theta)
        if restart is not None and i >= restart:
            _, _, cw, l = y
            avail = capacity_w * (1.0 - math.exp(-(i - restart) / ramp_s))
            want = back.gp * (cw - l) + back.p + back.cl * l / dt
            rate = back.rates(y, q_now * case.area, max(0.0, min(avail, want)))
        else:
            rate = case.rates(y, q_now * case.area)
        rate = (rate[0] + (heat[i] - case.p) / case.ca,) + tuple(rate[1:])
        y = tuple(v + dt * r for v, r in zip(y, rate))
        flux.append(q_now)
    return out


def _first_at(series: list[float], level: float, start: int):
    for i in range(max(start, 1), len(series)):
        if series[i] >= level > series[i - 1]:
            return (i - 1 - start) + (level - series[i - 1]) / (series[i] - series[i - 1])
    return None


def table_events():
    """The engine's own cooling-stop / cooling-start events (the ride-out
    lab's outage, 120 s to 720 s): the room the engine ticks against this
    file's room driven by the row heat the engine reported, tick by tick."""
    _, answer, room_constants, C = _guided()
    from app.engine import simulate  # noqa: E402
    from app.models import Environment, RoomSettings, SimEvent  # noqa: E402
    R = {k: v.value for k, v in room_constants.items()}
    base = answer["scenario"]
    events = [SimEvent(at_s=120, action="cooling-stop"),
              SimEvent(at_s=720, action="cooling-start")]
    rows, worst = [], 0.0
    for on_ups, loop in (("none", 0.5), ("fans", 0.5), ("fans-and-pumps", 0.5),
                         ("fans-and-pumps", 0.12), ("fans-and-pumps", 0.11)):
        sc = base.model_copy(update={
            "environment": Environment(room=RoomSettings(on_ups=on_ups, loop_water_m3=loop)),
            "events": events})
        trace, _, _ = simulate(sc)
        n = sc.environment.row_servers
        heat = [s.ac_power_w * n for s in trace]
        twin = [s.room_air_c for s in trace]
        supply = trace[0].room_air_c
        ans = dict(answer, row_heat_w=heat[120])
        case, wall = guided_case(ans, room_constants, C, on_ups, loop)
        own = [supply + r for r in own_event_air(
            case, wall, heat, 120, 720, R["room_chiller_capacity_ratio"] * heat[120],
            R["room_chiller_ramp_s"])]
        worst = max(worst, max(abs(a - b) for a, b in zip(twin, own)))
        t27 = (_first_at(twin, 27.0, 120), _first_at(own, 27.0, 120))
        rows.append(f"| {on_ups} | {loop} m³ | {max(twin):.2f} °C | {max(own):.2f} °C "
                    f"| {_fmt(t27[0])} | {_fmt(t27[1])} |")
    head = ["| On the UPS | Loop | Engine's peak | This file's peak "
            "| Engine: 27 °C after | This file: 27 °C after |",
            "|---|---|---|---|---|---|"]
    return "\n".join(head + rows), worst


TABLES = {"fixed": table_fixed, "slab": table_slab, "guided": table_guided,
          "loop": table_loop, "events": table_events}
#: Largest disagreement allowed between the twin and this file: relative for
#: the three tables of times, m³ for the loop, K of room air for the events.
LIMITS = {"fixed": 0.01, "slab": 0.01, "guided": 0.01, "loop": 0.0101, "events": 0.1}


def compute() -> dict[str, tuple[str, float]]:
    return {name: fn() for name, fn in TABLES.items()}


def problems(results: dict[str, tuple[str, float]] | None = None,
             doc: str | None = None) -> list[str]:
    """What ``--check`` reports: a route that disagrees, a Duhamel kernel
    that is off, or a table in the document that is not what is computed."""
    results = results or compute()
    out = []
    kernel = duhamel_check()
    if kernel > 1e-9:
        out.append(f"Duhamel kernel is {kernel:.2e} off the constant-flux solution")
    for name, (_, worst) in results.items():
        if worst > LIMITS[name]:
            out.append(f"table {name}: routes disagree by {worst:.4f} (limit {LIMITS[name]})")
    text = DOC.read_text() if doc is None else doc
    for name, (table, _) in results.items():
        m = re.search(rf"<!-- table:{name} -->\n(.*?)\n<!-- /table -->", text, re.S)
        if not m:
            out.append(f"table {name}: no marker in {DOC.name}")
        elif m.group(1).strip() != table.strip():
            out.append(f"table {name}: {DOC.name} is out of date (run --write)")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    results = compute()
    if args.write:
        text = DOC.read_text()
        for name, (table, _) in results.items():
            text, n = re.subn(rf"(<!-- table:{name} -->\n).*?(\n<!-- /table -->)",
                              lambda m, t=table: m.group(1) + t + m.group(2), text, flags=re.S)
            if n != 1:
                print(f"table {name}: no marker in {DOC}", file=sys.stderr)
                return 1
        DOC.write_text(text)
    if args.check or args.write:
        found = problems(results)
        for line in found:
            print(line, file=sys.stderr)
        return 1 if found else 0
    for name, (table, worst) in results.items():
        print(f"## {name} (largest disagreement {worst:.4f})\n{table}\n")
    print(f"Duhamel kernel vs constant flux: {duhamel_check():.2e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
