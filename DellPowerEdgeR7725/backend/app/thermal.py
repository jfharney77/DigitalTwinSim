"""The front bays as a heat source (DCI-178), behind the memory trace.

``simulate_thermal(ambient_c)`` is the memory trace with a ``thermal`` block
on every step where the host is powered: what the 40 E3.S drives are asked to
draw at that step, and the two steady states of ``twinkit.nvme_thermal``
(raise the fans, or hold them at the processors' need and let the drives
throttle). The memory trace itself does not change, and without a scenario
the block is not served at all.

**This is a model, not a Dell statement.** Dell's R7725 thermal tables were
not read (dell.com and delltechnologies.com refused on 2026-12-11), so nothing
here says which drive and processor build Dell supports at which room
temperature. Every constant says below where it came from; most are estimates.
Pure: no IO, no clock, no randomness beyond a seeded sweep.
"""

from __future__ import annotations

from functools import lru_cache

from twinkit import nvme_thermal as nv

from .engine import simulate
from .leveling import L
from .models import (
    MemoryState,
    ScenarioInfo,
    SourceLink,
    ThermalBlock,
    ThermalConstant,
    ThermalPoint,
    ThermalSummary,
)

KIOXIA_CM7 = "https://americas.kioxia.com/en-ca/business/ssd/enterprise-ssd/cm7-r-e3s.html"
EST = "estimate"

ROW = nv.DriveRow(n=40, p_idle_w=5.0, p_max_w=20.0, t_throttle_c=75.0,
                  r0_k_per_w=1.6, q0_cfm=3.0, exponent=0.8, share=0.85)
SINKS = nv.SinkPair(p_cpu_w=500.0, tj_max_c=95.0, r0_k_per_w=0.10,
                    q0_cfm=30.0, share=0.8)
FANS = nv.Fans(q_ref_cfm=150.0, p_ref_w=180.0)

CONSTANTS = [
    ThermalConstant(name="drives in the front bays", value=ROW.n, unit="drives",
                    basis="Dell's R7725 maximum of 40 E3.S (spec sheet)"),
    ThermalConstant(name="drive power, idle", value=ROW.p_idle_w, unit="W",
                    basis="KIOXIA CM7-R E3.S product page: 5 W typical ready power"),
    ThermalConstant(name="drive power, sustained write", value=ROW.p_max_w, unit="W",
                    basis="estimate; the KIOXIA CM7-R E3.S page lists 21 to 25 W typical active power, so this is on the low side (the crossover does not depend on it)"),
    ThermalConstant(name="drive composite limit", value=ROW.t_throttle_c, unit="°C",
                    basis="estimate; the KIOXIA CM7-R E3.S page gives operating ranges topping out at 73 and 76 °C composite, no throttle threshold"),
    ThermalConstant(name="drive case-to-air resistance", value=ROW.r0_k_per_w, unit="K/W", basis=EST),
    ThermalConstant(name="per-drive airflow for that resistance", value=ROW.q0_cfm, unit="CFM", basis=EST),
    ThermalConstant(name="convection exponent", value=ROW.exponent, unit="", basis="estimate (turbulent flow; 0.5 would be laminar)"),
    ThermalConstant(name="share of the air that passes the drives", value=ROW.share, unit="", basis=EST),
    ThermalConstant(name="processor power, each", value=SINKS.p_cpu_w, unit="W",
                    basis="Dell's 500 W per-socket maximum, held at it on every powered step (worst case)"),
    ThermalConstant(name="processor junction limit", value=SINKS.tj_max_c, unit="°C", basis=EST),
    ThermalConstant(name="heat sink resistance", value=SINKS.r0_k_per_w, unit="K/W", basis=EST),
    ThermalConstant(name="per-sink airflow for that resistance", value=SINKS.q0_cfm, unit="CFM", basis=EST),
    ThermalConstant(name="share of the air through the sinks", value=SINKS.share, unit="", basis=EST),
    ThermalConstant(name="fan power at the reference airflow", value=FANS.p_ref_w, unit="W", basis=EST),
    ThermalConstant(name="reference airflow", value=FANS.q_ref_cfm, unit="CFM", basis=EST),
]

AMBIENTS = {"drives-heat-the-processors-25c": 25.0, "drives-heat-the-processors-35c": 35.0}
DEFAULT_SCENARIO = "memory-tiering"

_IDLE = L(
    novice=(
        "The drives are doing nothing, so each gives off only a little heat. "
        "The two large processors decide how hard the fans blow."
    ),
    standard=(
        "The drives sit idle, about 5 W each. The processors, held at their "
        "500 W rating, set the fan speed, and the drives' heat still arrives "
        "in their inlet air."
    ),
    expert="Drives idle (5 W). Processor-bound airflow.",
)
_READ = L(
    novice=(
        "The database is being read from all 40 drives into memory. They warm "
        "up, and the air reaching the processors is warmer for it, so the fans "
        "speed up to keep the processors cool. The drives themselves are still "
        "fine with that much air."
    ),
    standard=(
        "The database is read off 40 drives, about 15 W each (estimate). Below "
        "the crossover the processors still set the fan speed, but more of it "
        "than at idle, because the drives' heat is their inlet heat."
    ),
    expert="Sequential read, 15 W/drive: below P*, processor-bound, preheat up.",
)
_PART = L(
    novice=(
        "Some data is still moving to and from the drives, so they give off a "
        "middling amount of heat."
    ),
    standard=(
        "The drives work at about half their range, 10 W each (estimate). The "
        "processors set the fan speed."
    ),
    expert="10 W/drive, processor-bound.",
)
_WRITE = L(
    novice=(
        "The server now saves a copy of the database to all 40 drives at once. "
        "Writing is the hardest work a drive does. The drives, not the "
        "processors, now need the most air: either the fans speed up and use "
        "far more electricity, or they stay as they are and the drives slow "
        "themselves down."
    ),
    standard=(
        "A checkpoint writes to all 40 drives, about 20 W each (estimate). "
        "Above the crossover the drives set the fan speed. Hold the fans at "
        "what the processors need instead, and the drives throttle to the "
        "crossover power."
    ),
    expert="Checkpoint at 20 W/drive: above P*. Drive-bound, or throttle to P*.",
)

# Phase -> (watts each drive is asked for, note). Illustrative: the memory
# trace says nothing about its drives, so this is the story told beside it.
DEMAND: dict[str, tuple[float, str]] = {
    "post": (5.0, _IDLE),
    "enumerate": (5.0, _IDLE),
    "boot": (5.0, _IDLE),
    "fill": (15.0, _READ),
    "spill": (10.0, _PART),
    "tier": (5.0, _IDLE),
    "steady": (20.0, _WRITE),
}


def _point(op: nv.Operating) -> ThermalPoint:
    return ThermalPoint(
        airflow_cfm=round(op.q_cfm, 1),
        fan_watts=round(op.fan_w, 1),
        drive_watts=round(op.drive_w, 2),
        throughput_percent=round(100 * op.throttle, 1),
        drive_temp_c=round(op.tc_c, 1),
        cpu_temp_c=round(op.tj_c, 1),
        preheat_kelvin=round(op.preheat_k, 1),
        binds=op.binds,
        throttled=op.throttled,
    )


def simulate_thermal(ambient_c: float) -> list[MemoryState]:
    """The memory trace with the thermal block on every powered-host step."""
    crossover_w = round(nv.crossover(ROW, SINKS, ambient_c), 2)
    states = []
    for state in simulate():
        if state.phase not in DEMAND:  # dark or standby: no drive power
            states.append(state)
            continue
        demand, note = DEMAND[state.phase]
        block = ThermalBlock(
            ambient_c=ambient_c,
            drive_count=ROW.n,
            drive_demand_watts=demand,
            crossover_watts=crossover_w,
            cool_drives=_point(nv.operate(ROW, SINKS, FANS, ambient_c, demand, nv.COOL_DRIVES)),
            hold_fans=_point(nv.operate(ROW, SINKS, FANS, ambient_c, demand, nv.HOLD_FANS)),
            note=note,
        )
        states.append(state.model_copy(update={"thermal": block}))
    return states


@lru_cache(maxsize=None)
def _bind_fraction(ambient_c: float, demand_w: float) -> float:
    return nv.drives_bind_fraction(ROW, SINKS, ambient_c, demand_w)


def _fan_ratio(exponent: float) -> float:
    row = nv.DriveRow(**{**ROW.__dict__, "exponent": exponent})
    hot, cool = (nv.fan_w(FANS, nv.q_drive(row, t, ROW.p_max_w)) for t in (35.0, 25.0))
    return round(hot / cool, 2)


def thermal_summary(ambient_c: float) -> ThermalSummary:
    p = nv.crossover(ROW, SINKS, ambient_c)
    q = nv.q_cpu(ROW, SINKS, ambient_c, p)
    hot = nv.operate(ROW, SINKS, FANS, ambient_c, ROW.p_max_w, nv.COOL_DRIVES)
    held = nv.operate(ROW, SINKS, FANS, ambient_c, ROW.p_max_w, nv.HOLD_FANS)
    f15, f20 = _bind_fraction(ambient_c, 15.0), _bind_fraction(ambient_c, 20.0)
    ratio, laminar = _fan_ratio(ROW.exponent), _fan_ratio(0.5)
    deg = f"{ambient_c:.0f} °C"
    finding = L(
        novice=(
            f"In a {deg} room, the drives only start to decide the fan speed "
            f"when each draws more than {p:.1f} W. Writing flat out, fans that "
            f"keep the drives happy use {hot.fan_w:.0f} W. Fans set only for "
            f"the processors use {held.fan_w:.0f} W, and the drives then slow "
            f"to {100 * held.throttle:.0f}% of their working range."
        ),
        standard=(
            f"At {deg} the two needs cross at {p:.2f} W a drive and "
            f"{q:.0f} CFM. At {ROW.p_max_w:.0f} W a drive, cooling the drives "
            f"takes {hot.q_cfm:.0f} CFM and {hot.fan_w:.0f} W of fan; holding "
            f"the fans at the processors' need takes {held.fan_w:.0f} W and "
            f"the drives settle at {held.drive_w:.2f} W, the crossover."
        ),
        expert=(
            f"{deg}: P* {p:.2f} W at {q:.0f} CFM. {ROW.p_max_w:.0f} W/drive: "
            f"{hot.fan_w:.0f} W fans uncapped, {held.fan_w:.0f} W held with "
            f"drives at P*."
        ),
    )
    robustness = L(
        novice=(
            "Most of the numbers behind this are estimates. When each is moved "
            f"up or down by up to 30%, the drives decide the fan speed in "
            f"{100 * f20:.0f}% of tries at 20 W a drive and {100 * f15:.0f}% "
            "at 15 W. So where exactly the switch happens is not settled."
        ),
        standard=(
            "With every estimated constant moved by up to 30% either way, the "
            f"drives set the airflow in {100 * f20:.0f}% of 2,000 seeded draws "
            f"at 20 W a drive and {100 * f15:.0f}% at 15 W. The switch exists; "
            "these estimates do not settle where."
        ),
        expert=(
            f"±30% sweep: drive-bound {100 * f20:.0f}% at 20 W, "
            f"{100 * f15:.0f}% at 15 W. P* is not robust."
        ),
    )
    assumption = L(
        novice=(
            "We assume a drive that draws less power also moves data more "
            "slowly, in step. Real drives slow down in jumps."
        ),
        standard=(
            "Throughput is assumed proportional to f, the fraction of the "
            "drive's idle-to-full power range it may use. That is an "
            "assumption; real firmware steps between power states."
        ),
        expert="Assumption: throughput proportional to f. Firmware steps in power states.",
    )
    return ThermalSummary(
        ambient_c=ambient_c,
        crossover_watts=round(p, 2),
        crossover_cfm=round(q, 1),
        fan_ratio=ratio,
        fan_ratio_laminar=laminar,
        binds_fraction_15w=round(f15, 3),
        binds_fraction_20w=round(f20, 3),
        finding=finding,
        robustness=robustness,
        assumption=assumption,
        constants=CONSTANTS,
    )


_BASIS = L(
    standard=(
        "A steady-state model (twinkit/nvme_thermal.py), mostly on estimates. "
        "Dell's R7725 thermal tables were not read, so this does not say the "
        "build is supported at this temperature."
    ),
    novice=(
        "A simple calculation, mostly from estimated numbers. It is not Dell "
        "saying this server may be built or run this way."
    ),
)
_SOURCES = [SourceLink(label="KIOXIA CM7-R E3.S product page (ready and active power, operating range)", url=KIOXIA_CM7)]


def _scenario(scenario_id: str, ambient_c: float) -> ScenarioInfo:
    return ScenarioInfo(
        id=scenario_id,
        name=f"Drives heat the processors, {ambient_c:.0f} °C room",
        summary=L(
            standard=(
                "The same memory trace with the 40 front drives drawn as heat "
                "sources: their heat is the processors' inlet heat, and past a "
                "certain drive power they, not the processors, set the fans."
            ),
            novice=(
                "The same story, now showing the 40 drives at the front getting "
                "warm. The processors sit behind them and breathe that warmed air."
            ),
        ),
        hero_metric="drive watts at which the drives take over the fans",
        basis=_BASIS,
        sources=_SOURCES,
    )


SCENARIOS = [
    ScenarioInfo(
        id=DEFAULT_SCENARIO,
        name="Memory tiering",
        summary=L(
            standard="The memory trace this twin opens with.",
            novice="The main story: the server runs out of memory slots and finds more.",
        ),
        hero_metric="application changes",
        basis="See the anatomy page's sources.",
    ),
    *[_scenario(i, t) for i, t in AMBIENTS.items()],
]
