"""Graded labs for the R760 power & thermal simulator — the pilot of
``docs/LAB_PATTERN.md``.

A guided scenario sets the dials and tells you what to watch. A lab states a
goal and leaves the dials to you: build a Scenario with the ordinary controls,
the engine runs it, and ``grade_scenario`` scores the trace.

Pure module, same rule as ``engine.py`` and ``validation.py``: no FastAPI, no
IO, no clock, no randomness (AST-checked in ``tests/test_labs.py``). ``main.py``
is the only caller that touches HTTP, so a static-hosting build can run this
grading in the browser from the same data.

Three things here are this app's own; everything else is ``twinkit.labs``:

* ``measure()`` — turns one run into named numbers. The un-gameable one is
  ``workRateW``: requested CPU utilization × (1 − throttle loss) × sockets ×
  TDP, averaged over the whole run (dark seconds count as zero). An idle or
  tripped server delivers nothing, so it passes nothing. It is an
  illustrative proxy for useful compute, not a benchmark, and is labeled so.
* ``LABS`` — three labs of rising difficulty, every criterion citing the
  Explain entry (``presets.EXPLAINS``) and the equation it tests.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` — a scenario that passes each
  lab, and the cheap tricks that must not. They stay server-side: the API
  serves ``LABS`` only.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import hot_spare_break_even_w, hot_spare_configured, simulate
from .leveling import L
from .models import (
    Environment,
    RoomSettings,
    Scenario,
    ServerConfig,
    SimEvent,
    SimState,
    Summary,
    Validation,
    Workload,
)
from .presets import BALANCED, DATABASE, HPC, MAX_CPU
from .validation import validate

# The equations, exactly as the Explain entries display them.
EQ_CPU = "P_cpu = sockets × (P_idle + (TDP − P_idle) × util^1.4) × clamp"
EQ_ZONE = "T_out = T_in + Q / (ṁ × cp)"
EQ_FAN = "P_fan = N_alive × P_max × (rpm%)³"
EQ_WALL = "P_wall = P_dc / η(load fraction)"
EQ_AISLE = "Q_c = Q_s + Q_l;  p < 0: T_in = T_s + P/(ρc_p) · (1/Q_c − 1/Q_s)"
EQ_ROOM = (
    "C_a dT_a/dt = P − G_s(T_a − T_s) − [fans] G_w(T_a − T_c) − q_env;  "
    "C_c dT_c/dt = [fans] G_w(T_a − T_c) − [pumps] G_p(T_c − T_l)"
)


# --- Measurement ----------------------------------------------------------

def measure(
    scenario: Scenario,
    trace: list[SimState],
    summary: Summary,
    validations: list[Validation],
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to."""
    cfg = scenario.config
    events = sorted(scenario.events, key=lambda e: e.at_s)
    ei = 0
    wl = scenario.workload
    work = 0.0
    for s in trace:
        # Replay the workload dial exactly as the engine applied it.
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload
        if s.powered_on:
            work += (
                (wl.cpu_pct / 100.0)
                * (1.0 - s.perf_lost_pct / 100.0)
                # A power cap (TI-104) takes processor watts too, so capped
                # ticks deliver less work. 0 on every uncapped tick.
                * (1.0 - getattr(s, "cap_clamp_pct", 0.0) / 100.0)
                * cfg.sockets * cfg.cpu_tdp_w
            )
    n = len(trace)
    on = [s for s in trace if s.powered_on]
    fan_count = max(s.alive_fans for s in trace)
    first_dead = next((s.t for s in trace if s.alive_fans < fan_count), -1)
    # Hot spare (DCI-065). A supply is asleep on a tick whose status list
    # says so; wakes and sleeps are counted only while both are healthy.
    asleep = [
        "asleep" in getattr(s, "psu_status", ()) for s in trace
    ]
    healthy = [s.powered_on and s.alive_psus == 2 for s in trace]
    wakes = sleeps = 0
    for i in range(1, len(trace)):
        if healthy[i] and healthy[i - 1]:
            wakes += asleep[i - 1] and not asleep[i]
            sleeps += asleep[i] and not asleep[i - 1]
    spare = hot_spare_configured(cfg)
    saved = 0.0
    if spare:
        # The same run with the pair sharing: DC is identical tick for
        # tick (the mode touches only the wall side), so the difference in
        # mean wall watts is what hot spare saved.
        shared, _, _ = simulate(scenario.model_copy(update={
            "config": cfg.model_copy(update={"psu_mode": "shared"}),
        }))
        saved = sum(a.ac_power_w - b.ac_power_w for a, b in zip(shared, trace)) / n
    lightest = min((s.dc_power_w for s in on), default=0.0)
    # When the cooling stops (DCI-283): the longest unbroken outage in the
    # trace, when it began and the least heat the row gave off from then to
    # the end (the air peaks after the restart, so easing the load there would
    # count too). A run with no cooling-stop event has no room fields and
    # measures no outage.
    cooling = [getattr(s, "cooling", "running") for s in trace]
    outage_s, outage_start, run_start = 0, -1, None
    for i, c in enumerate(cooling + ["running"]):
        if c == "stopped" and run_start is None:
            run_start = i
        elif c != "stopped" and run_start is not None:
            if i - run_start > outage_s:
                outage_s, outage_start = i - run_start, run_start
            run_start = None
    least_row_heat = (min(s.ac_power_w for s in trace[outage_start:])
                      * scenario.environment.row_servers
                      if outage_start >= 0 else 0.0)
    room = scenario.environment.room or RoomSettings()
    # Contained aisle (DCI-078): replay the environment's settings as the
    # engine applied them, for the limits a lab puts on them.
    env = scenario.environment
    supply_ratio, leak, supply_c = env.supply_ratio, env.leak_area_m2, env.inlet_c
    max_ratio, min_leak, min_supply_c = supply_ratio, leak, supply_c
    for ev in events:
        if ev.value is None or ev.at_s > trace[-1].t:
            continue
        if ev.action == "set-supply-ratio":
            max_ratio = max(max_ratio, ev.value)
        elif ev.action == "set-leak-area":
            min_leak = min(min_leak, ev.value)
        elif ev.action == "set-inlet":
            min_supply_c = min(min_supply_c, ev.value)
    return {
        "aisleMode": 1.0 if env.recirculation_mode == "aisle" else 0.0,
        "maxInletC": round(max(s.inlet_effective_c for s in trace), 2),
        "meanFanW": round(sum(s.fan_power_w for s in trace) / n, 2),
        "maxSupplyRatio": round(float(max_ratio), 4),
        "minLeakAreaM2": round(float(min_leak), 4),
        "minSupplyC": round(float(min_supply_c), 2),
        "rowServers": float(env.row_servers),
        "meanRecircPct": round(
            sum(getattr(s, "recirc_pct", 0.0) for s in trace) / n, 2),
        "hotSpare": 1.0 if spare else 0.0,
        "spareWakes": float(wakes),
        "spareSleeps": float(sleeps),
        "psuSleepW": float(cfg.psu_sleep_w),
        "wallSavedW": round(saved, 2),
        "lightLoadOverBreakEvenW": round(
            lightest - hot_spare_break_even_w(cfg.psu_capacity_w, cfg.psu_sleep_w), 1
        ),
        "coolingStopped": 1.0 if outage_start >= 0 else 0.0,
        "outageS": float(outage_s),
        "outageStartS": float(trace[outage_start].t if outage_start >= 0 else -1),
        "leastRowHeatW": round(least_row_heat, 1),
        "roomVolumeM3": float(room.volume_m3),
        "envelopeM2": float(room.envelope_m2),
        "envelopeNeverWarms": 1.0 if room.envelope == "fixed" else 0.0,
        "coilWaterL": float(room.coil_water_l),
        "loopWaterM3": float(room.loop_water_m3),
        "durationS": float(trace[-1].t),
        "workRateW": round(work / n, 1),
        "peakCpuTempC": round(max(s.cpu_temp_c for s in trace), 2),
        "throttleSeconds": float(summary.throttle_seconds),
        "shutdown": 1.0 if summary.shutdown else 0.0,
        "meanWallW": round(sum(s.ac_power_w for s in trace) / n, 1),
        "meanPsuEfficiencyPct": round(
            100.0 * sum(s.psu_efficiency for s in on) / max(len(on), 1), 2
        ),
        "psuHeadroomW": round(cfg.psu_capacity_w - summary.peak_dc_w, 1),
        "redundantPsus": 1.0 if (
            cfg.redundancy == "1+1" and cfg.psu_count == 2
            and trace[-1].alive_psus == 2
        ) else 0.0,
        "minInletC": round(min(s.inlet_effective_c for s in trace), 2),
        "deadFanSeconds": float(sum(1 for s in trace if s.alive_fans < fan_count)),
        "firstFanFailureS": float(first_dead),
        "finalAliveFans": float(trace[-1].alive_fans),
        "dimms": float(cfg.dimms),
        "drives": float(cfg.drives),
        "validationErrors": float(sum(1 for v in validations if v.level == "error")),
    }


# --- Criteria shared between labs ------------------------------------------

def _work(floor_w: int) -> Criterion:
    return Criterion(
        id="work", label=f"Delivered work at least {floor_w} W-TDP",
        metric="workRateW", op=">=", threshold=floor_w, unit="W-TDP",
        weight=2.0, guards_work=True, explain_id="cpu-power", equation=EQ_CPU,
        why=L(
            standard=(
                f"Work is requested CPU utilization × (1 − throttle loss) × "
                f"sockets × TDP, averaged over the run; {floor_w} W-TDP is the "
                "floor. An idle, throttled, or tripped server delivers less, so "
                "turning the load down is not a way through. The proxy is "
                "illustrative, not a benchmark."
            ),
            novice=(
                f"The server has to do real work the whole time — at least "
                f"{floor_w} units. We count work as how hard you ask the "
                "processors to run (the CPU dial), times how big they are "
                "(their TDP, the watts they are built for), times how many "
                "there are. If the server slows itself down to stay cool "
                "(throttling) or switches off, that time counts for less or "
                "nothing. So you cannot win by leaving the server idle. This "
                "is a simple stand-in for useful computing, not a real "
                "benchmark score."
            ),
            expert=(
                f"Mean of util × (1 − clamp loss) × sockets × TDP over all "
                f"ticks, dark ticks zero; floor {floor_w} W-TDP. Illustrative proxy."
            ),
        ),
    )


def _no_throttle() -> Criterion:
    return Criterion(
        id="no-throttle", label="No throttling at any point",
        metric="throttleSeconds", op="<=", threshold=0, unit="s", weight=2.0,
        explain_id="cpu-power", equation=EQ_CPU,
        why=L(
            standard=(
                "Above 98 °C the CPU clamps its own power — the clamp term in "
                "the power equation — and every clamped second is lost work. "
                "The 60-second turbo boost at exactly 100% utilization is the "
                "usual culprit: it adds 20% to CPU power just when the "
                "heatsink is still warming up."
            ),
            novice=(
                "When a processor gets too hot (above 98 °C here) it protects "
                "itself by slowing down. That is called throttling, and every "
                "second of it is work you did not get. Watch out for one "
                "thing in particular: if you ask for exactly 100% load, the "
                "processors run in a short 'turbo' burst for the first minute "
                "and draw about a fifth more power than their rating. That "
                "burst is often what tips a hot server over the edge."
            ),
            expert=(
                "clamp < 1 above 98 °C. The 60 s, 1.2× TDP boost at util = "
                "100% is the usual trigger."
            ),
        ),
    )


def _stays_up() -> Criterion:
    return Criterion(
        id="stays-up", label="Server stays powered on",
        metric="shutdown", op="<=", threshold=0, unit="", weight=2.0,
        explain_id="wall-power", equation=EQ_WALL,
        why=L(
            standard=(
                "A sustained draw above 105% of the surviving PSU budget "
                "trips the supply, and sustained critical temperature powers "
                "the server off. A dark server draws nothing and delivers "
                "nothing."
            ),
            novice=(
                "The server must stay switched on for the whole run. It can "
                "switch itself off in two ways: by pulling more electrical "
                "power than its power supply can give for several seconds, or "
                "by getting dangerously hot. A server that is off uses no "
                "power, but it also does no work, so it cannot pass."
            ),
            expert="No PSU overcurrent trip (>1.05× budget, sustained) and no overtemp power-off.",
        ),
    )


def _valid_build() -> Criterion:
    return Criterion(
        id="valid-build", label="Build has no validation errors",
        metric="validationErrors", op="<=", threshold=0, unit="errors",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "The validation panel's errors are Dell's thermal restriction "
                "rules: CPUs above 165 W need the high-performance heatsink, "
                "and 300 W CPUs or double-wide GPUs need the Gold fans. A "
                "build Dell would not ship does not count."
            ),
            novice=(
                "The panel on the left checks your build against Dell's own "
                "rules, and red errors mean Dell would not sell that "
                "combination. Two rules matter most: bigger processors (above "
                "165 W) need the bigger heatsink, and the biggest processors "
                "(300 W and up) need the stronger 'Gold' fans, because only "
                "those move enough air to carry the heat away. Yellow "
                "warnings are allowed; red errors are not."
            ),
            expert="Zero error-level findings: HPR heatsink >165 W, Gold fans ≥300 W or DW GPU.",
        ),
    )


def _hot_inlet(c: int) -> Criterion:
    return Criterion(
        id="hot-inlet", label=f"Inlet air never below {c} °C",
        metric="minInletC", op=">=", threshold=c, unit="°C",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                f"The lab is set in a {c} °C cold aisle — the top of ASHRAE "
                "A2's allowable range. Every temperature in the box is inlet "
                "plus a rise, so T_in is the one term you may not lower."
            ),
            novice=(
                f"This lab happens in a warm room: the air going into the "
                f"front of the server is {c} °C, which is as warm as the "
                "industry guideline (ASHRAE class A2) allows. Every part "
                "inside is as hot as that air plus whatever heat the part "
                "adds. Cooling the room would be the easy answer, so the lab "
                "does not allow it: the Inlet slider has to stay at "
                f"{c} °C or higher for the whole run."
            ),
            expert=f"min(T_inlet_eff) ≥ {c} °C, the A2 allowable ceiling; T_in is fixed.",
        ),
    )


def _full_run(seconds: int) -> Criterion:
    return Criterion(
        id="full-run", label=f"Run lasts at least {seconds} s",
        metric="durationS", op=">=", threshold=seconds, unit="s",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "Silicon settles in about a minute but the fan loop takes "
                "several; a short run would be graded before the temperatures "
                "it is graded on had arrived."
            ),
            novice=(
                "Heat takes time. The processors warm up in about a minute, "
                "and the fans then spend several more minutes finding the "
                "speed that holds the temperature steady. If the run were "
                "shorter, it would end before the server reached the "
                "temperatures this lab is about, so the lab needs the full "
                "run length it starts with."
            ),
            expert="Long enough for the τ ≈ 20 s silicon and the fan loop to settle.",
        ),
    )


# --- Lab 1: the PSU sweet spot ---------------------------------------------

_SWEET_START = Scenario(
    config=BALANCED, workload=DATABASE, environment=Environment(), duration_s=600,
)

PSU_SWEET_SPOT = Lab(
    id="psu-sweet-spot",
    title="Find the PSU sweet spot",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "Size the power supplies to the load. Keep the redundant pair, "
                "deliver real work, and get the mean PSU efficiency to 95.2% "
                "or better — with enough headroom that one supply could carry "
                "the peak alone."
            ),
            novice=(
                "A power supply turns wall electricity into the kind the "
                "server uses, and it always wastes a little as heat. It wastes "
                "the least when it is about half loaded. Your job: keep two "
                "power supplies (so one can fail safely), keep the server "
                "busy, and choose the supply size and the load so that, on "
                "average, at least 95.2% of the wall power reaches the "
                "server. One supply must still be big enough to carry the "
                "highest power the server ever draws."
            ),
            expert=(
                "1+1 pair, mean η ≥ 95.2%, peak DC ≤ one PSU's rating, work "
                "floor 450 W-TDP."
            ),
        ),
        constraints=[
            L(standard="Two PSUs in 1+1 redundancy, both alive at the end.",
              novice="Keep two power supplies, set to '1+1' (each one can carry the server alone), and do not fail either of them.",
              expert="1+1, both alive."),
            L(standard="Peak DC power no higher than one PSU's capacity.",
              novice="The most power the server ever draws must fit inside a single power supply's rating, or the spare is not really a spare.",
              expert="max(P_dc) ≤ P_psu."),
            L(standard="No validation errors; the server stays on.",
              novice="No red errors in the build panel, and the server must not switch itself off.",
              expert="Zero errors, no trip."),
        ],
        delivered_work=L(
            standard="At least 450 W-TDP of CPU work, averaged over the run.",
            novice="The processors must do at least 450 units of work on average — roughly two 250 W processors at 90% load. An idle server does not count.",
            expert="workRateW ≥ 450.",
        ),
    ),
    criteria=[
        _work(450),
        Criterion(
            id="efficiency", label="Mean PSU efficiency at least 95.2%",
            metric="meanPsuEfficiencyPct", op=">=", threshold=95.2, unit="%",
            weight=2.0, explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Efficiency follows the load fraction: 94% at 20% load, "
                    "96% at 50%, 91% at 100%. A 1+1 pair shares the load, so "
                    "each supply sits at DC ÷ (2 × capacity). Oversized "
                    "supplies idle far down the curve; the pair peaks when DC "
                    "is close to one supply's rating."
                ),
                novice=(
                    "How much a power supply wastes depends on how hard it is "
                    "working. Lightly loaded (a fifth of its rating) it is "
                    "about 94% efficient; at half load it peaks at about 96%; "
                    "flat out it drops to 91%. With two supplies sharing the "
                    "job, each one carries only half the server's power. So "
                    "big supplies on a modest server sit at the wasteful low "
                    "end. The pair is happiest when the server draws about "
                    "as much as ONE supply is rated for — then each is near "
                    "half load."
                ),
                expert=(
                    "η(load), Titanium-class curve; shared 1+1 load fraction "
                    "= P_dc / 2P_psu. Peak at P_dc ≈ P_psu."
                ),
            ),
        ),
        Criterion(
            id="headroom", label="One PSU could carry the peak alone",
            metric="psuHeadroomW", op=">=", threshold=0, unit="W", weight=2.0,
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Redundancy is only real if the survivor can carry the "
                    "peak. The efficiency target pushes DC up toward one "
                    "supply's rating; this line stops it going past. The "
                    "turbo boost at 100% utilization is part of the peak."
                ),
                novice=(
                    "Two supplies only protect you if one of them can run "
                    "the whole server by itself. The efficiency goal tempts "
                    "you to load the supplies heavily; this line is the "
                    "limit. Look at the highest power the server reaches — "
                    "including the short turbo burst in the first minute at "
                    "100% load — and make sure it fits inside one supply."
                ),
                expert="P_psu − max(P_dc) ≥ 0, boost included.",
            ),
        ),
        Criterion(
            id="redundant", label="Two PSUs, 1+1, both alive",
            metric="redundantPsus", op=">=", threshold=1, unit="",
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Dropping to a single supply doubles its load fraction "
                    "and lifts efficiency for free — and removes the "
                    "redundancy the pair exists for. Not allowed here."
                ),
                novice=(
                    "There is a shortcut: use only one power supply, and it "
                    "works twice as hard and lands nearer its efficient "
                    "middle. But then one failure turns the server off. Real "
                    "data centers keep the spare, so this lab does too."
                ),
                expert="1+0 doubles load fraction; disallowed.",
            ),
        ),
        _stays_up(),
        _valid_build(),
    ],
    objective=Objective(
        label="Mean PSU efficiency", metric="meanPsuEfficiencyPct",
        direction="maximize", par=95.45, worst=95.2, unit="%",
        explain_id="wall-power", equation=EQ_WALL,
    ),
    hints=[
        L(standard="Look at the PSU load readout. With a 1+1 pair it is DC ÷ (2 × capacity), and the curve peaks at 50%.",
          novice="Find the 'PSU load' number in the instruments. With two supplies sharing, it is the server's power divided by both supplies together. The supplies waste the least when that number is near 50%.",
          expert="Shared load fraction = P_dc / 2P_psu; η peaks at 0.5."),
        L(standard="The Balanced build draws about 450 W from a pair of 1400 W supplies — 16% load. Either shrink the supplies or grow the load; the work floor says grow the load too.",
          novice="The starting server draws about 450 W, but its two supplies could give 2800 W together, so they are barely working (16%). You can choose smaller supplies, or make the server work harder, or both. The work goal means you have to raise the CPU load anyway.",
          expert="450 W on 2×1400 W is 16%. Downsize and load up."),
        L(standard="800 W supplies with two 250 W CPUs nearly does it, but at exactly 100% utilization the 60-second boost pushes the peak past 800 W. Try 99%.",
          novice="Two 250 W processors with 800 W supplies is close to perfect. The catch: at exactly 100% CPU load, the processors 'turbo' for the first minute and the peak power goes above 800 W, which breaks the one-supply-can-carry-it rule. Set the CPU dial to 99% and the burst never happens.",
          expert="800 W, 2×250 W at 99% — sidesteps the 1.2× boost peak."),
    ],
    start=_SWEET_START.model_dump(by_alias=True),
)


# --- Lab 2: hot aisle, lean wall -------------------------------------------

_HOT_START = Scenario(
    config=BALANCED, workload=DATABASE,
    environment=Environment(inlet_c=35), duration_s=600,
)

HOT_AISLE = Lab(
    id="hot-aisle-lean-wall",
    title="Hot aisle, lean wall",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The room is 35 °C. Deliver 450 W-TDP of work with the CPUs "
                "never above 90 °C and no throttling — then get the mean wall "
                "power as low as you can."
            ),
            novice=(
                "The air entering the server is a hot 35 °C and you cannot "
                "change that. Keep the processors busy (450 units of work), "
                "keep them at or below 90 °C, and never let them slow down to "
                "protect themselves. Once that works, the real game starts: "
                "use as little electricity from the wall as you can while "
                "still meeting every rule."
            ),
            expert=(
                "T_in = 35 °C, work ≥ 450 W-TDP, peak T_cpu ≤ 90 °C, zero "
                "clamp; minimize mean P_wall."
            ),
        ),
        constraints=[
            L(standard="Inlet stays at 35 °C or above for the whole run.",
              novice="Leave the Inlet slider at 35 °C or higher from start to finish.",
              expert="min T_in ≥ 35 °C."),
            L(standard="Peak CPU temperature 90 °C or less; no throttling; the server stays on.",
              novice="The processors may never go above 90 °C, may never throttle (slow themselves down), and the server may not switch off.",
              expert="max T_cpu ≤ 90 °C, no clamp, no trip."),
            L(standard="Keep at least 16 DIMMs and 8 drives; no validation errors.",
              novice="Do not strip the server to save power: keep at least 16 memory modules (DIMMs) and 8 drives, and no red errors in the build panel.",
              expert="≥16 DIMMs, ≥8 drives, zero errors."),
        ],
        delivered_work=L(
            standard="At least 450 W-TDP of CPU work, averaged over the 600-second run.",
            novice="The processors must average at least 450 units of work over the ten-minute run — for example two 250 W processors at 90% load.",
            expert="workRateW ≥ 450 over 600 s.",
        ),
    ),
    criteria=[
        _work(450),
        _hot_inlet(35),
        Criterion(
            id="cpu-temp", label="Peak CPU temperature 90 °C or less",
            metric="peakCpuTempC", op="<=", threshold=90, unit="°C", weight=2.0,
            explain_id="zone-outlet", equation=EQ_ZONE,
            why=L(
                standard=(
                    "CPU temperature is the air reaching the heatsink plus "
                    "per-socket watts × heatsink resistance, and that "
                    "resistance falls as airflow rises. At 35 °C inlet the "
                    "standard fans cannot move enough air to hold 90 °C at "
                    "this load; more airflow per watt, or fewer watts per "
                    "unit of work, can."
                ),
                novice=(
                    "A processor's temperature is the temperature of the air "
                    "blowing over its heatsink, plus an extra amount that "
                    "grows with the watts it burns. More air makes the "
                    "heatsink work better and lowers that extra amount. "
                    "Starting from 35 °C air there is not much room below "
                    "90 °C, and the standard fans cannot move enough air at "
                    "this load. You need either more air for each watt "
                    "(stronger fans) or fewer watts for the same work."
                ),
                expert=(
                    "T_cpu = T_air + P_socket × R_th(ṁ); R_th ∝ flow^−n. "
                    "Standard kit is airflow-limited at 35 °C."
                ),
            ),
        ),
        _no_throttle(),
        _stays_up(),
        Criterion(
            id="dimms", label="At least 16 DIMMs installed",
            metric="dimms", op=">=", threshold=16, unit="DIMMs",
            explain_id="zone-outlet", equation=EQ_ZONE,
            why=L(
                standard="Every DIMM removed is a few watts off Q — true, and not the lesson. The memory stays.",
                novice="Taking memory out does save a few watts, because every part adds heat. But a server with too little memory is not the server the customer asked for, so at least 16 modules must stay.",
                expert="Q reduction by de-population is out of scope.",
            ),
        ),
        Criterion(
            id="drives", label="At least 8 drives installed",
            metric="drives", op=">=", threshold=8, unit="drives",
            explain_id="zone-outlet", equation=EQ_ZONE,
            why=L(
                standard="Drives preheat the air every other part breathes and cost airflow, so pulling them helps twice — and is not allowed.",
                novice="Drives sit at the very front, so they warm the air before it reaches anything else, and they also block some of it. Removing them would help in two ways, which is exactly why the lab does not let you: keep at least 8.",
                expert="Front-zone preheat and airflow penalty stay in play.",
            ),
        ),
        _full_run(600),
        _valid_build(),
    ],
    objective=Objective(
        label="Mean wall power", metric="meanWallW", direction="minimize",
        par=602, worst=680, unit="W", explain_id="wall-power", equation=EQ_WALL,
    ),
    hints=[
        L(standard="Raise the CPU dial to reach the work floor and watch the peak: the standard fans run out of airflow just above 90 °C. Gold fans move more air for the same rpm.",
          novice="First turn the CPU dial up until the work goal is met. You will see the processors peak just above 90 °C. The standard fans simply cannot push enough air. Switch the fan kit to Gold: those fans move more air at the same speed.",
          expert="Standard kit is flow-limited; Gold CFM buys R_th."),
        L(standard="CPU power grows as util^1.4, but work grows as util × TDP. The same 450 W-TDP costs fewer watts on bigger CPUs run gently than on smaller CPUs run hard.",
          novice="Here is the surprising part. The power a processor burns rises faster than the load you give it — double the load, more than double the extra power. But our work score rises in a straight line with load and with processor size. So a big processor loafing along at 65% does the same work as a smaller one straining at 90%, and burns less power doing it.",
          expert="Convex P(util) vs linear work: high TDP, low util wins W per W-TDP."),
        L(standard="Then look at the wall: at about 650 W DC a pair of 1400 W supplies sits near 23% load. 800 W supplies put the same load near the top of the efficiency curve.",
          novice="Last step: the power supplies. Your server now draws about 650 W, but two 1400 W supplies share it, so each is loafing at under a quarter load, where they waste more. Choose 800 W supplies and the same server lands near the most efficient part of the curve, so less power is pulled from the wall.",
          expert="Right-size the pair: 800 W puts P_dc/2P_psu near 0.4."),
    ],
    start=_HOT_START.model_dump(by_alias=True),
)


# --- Lab 3: lose a fan, keep the clocks --------------------------------------

_FAN_START = Scenario(
    config=BALANCED, workload=HPC,
    environment=Environment(inlet_c=35), duration_s=900,
)

LOSE_A_FAN = Lab(
    id="lose-a-fan",
    title="Lose a fan, keep the clocks",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "35 °C inlet, and a fan dies in the first 100 seconds and "
                "stays dead. Deliver at least 650 W-TDP for the full 900 "
                "seconds without one second of throttling — then push the "
                "work as high as it will go."
            ),
            novice=(
                "The hardest lab. The room is hot (35 °C), and you must break "
                "one of the six fans yourself early in the run — click a fan "
                "in the picture before 100 seconds have passed — and leave it "
                "broken. With only five fans, the server still has to do a "
                "lot of work (650 units, more than the starting build can "
                "give) for fifteen minutes, and the processors may not slow "
                "down to protect themselves even for one second. After you "
                "pass, see how much more work you can squeeze out."
            ),
            expert=(
                "T_in = 35 °C, N−1 fans from t ≤ 100 s, work ≥ 650 W-TDP over "
                "900 s, zero clamp; maximize work."
            ),
        ),
        constraints=[
            L(standard="Inlet stays at 35 °C or above.",
              novice="Leave the Inlet slider at 35 °C or higher the whole time.",
              expert="min T_in ≥ 35 °C."),
            L(standard="A fan fails by t+100 s and is never replaced (click a fan in the chassis view early in the run).",
              novice="Break a fan early: press 'Reset to cold start', pause, drag the time slider to somewhere before 100 seconds, and click one of the six fans in the picture. Do not click it again — that would replace it.",
              expert="kill-fan at t ≤ 100 s, no restore."),
            L(standard="No throttling, no shutdown, no validation errors, full 900-second run.",
              novice="The processors may never throttle, the server may not switch off, the build panel may show no red errors, and the run must be the full 900 seconds it starts with.",
              expert="Zero clamp, no trip, zero errors, 900 s."),
        ],
        delivered_work=L(
            standard="At least 650 W-TDP of CPU work, averaged over the 900-second run — beyond what two 300 W CPUs can deliver.",
            novice="The processors must average at least 650 units of work. Two 300 W processors flat out only reach 600, so you will need bigger ones — and bigger ones run hotter.",
            expert="workRateW ≥ 650 (> 2 × 300 W at 100%).",
        ),
    ),
    criteria=[
        _work(650),
        _hot_inlet(35),
        Criterion(
            id="fan-dies-early", label="A fan fails by t+100 s",
            metric="firstFanFailureS", op="<=", threshold=100, unit="s",
            explain_id="fan-power", equation=EQ_FAN,
            why=L(
                standard="The failure has to land while the boost and warm-up are still in play; a fan lost after the box has settled is a gentler test.",
                novice="The fan has to break early, while the processors are still heating up and may still be in their turbo burst. Losing a fan later, after everything has settled, is an easier problem than this lab is asking about.",
                expert="Failure inside the boost/warm-up transient.",
            ),
        ),
        Criterion(
            id="fan-dead", label="A fan has actually failed",
            metric="firstFanFailureS", op=">=", threshold=0, unit="s", weight=2.0,
            explain_id="fan-power", equation=EQ_FAN,
            why=L(
                standard="No fan failure, no lab: the run is graded on surviving with N_alive = 5.",
                novice="If no fan ever breaks, this line fails — the whole lab is about getting through with five fans instead of six. Click a fan in the picture to break it.",
                expert="Requires N_alive < 6 at some tick.",
            ),
        ),
        Criterion(
            id="fan-stays-dead", label="The fan is never replaced",
            metric="finalAliveFans", op="<=", threshold=5, unit="fans",
            explain_id="fan-power", equation=EQ_FAN,
            why=L(
                standard="Five survivors must replace the sixth's airflow by spinning faster, and fan power grows with the cube of speed — the price of the failure is in P_fan.",
                novice="The broken fan has to stay broken to the end. The five fans that are left make up for it by spinning faster, and a fan's power rises very steeply with speed (twice the speed costs eight times the power). You can see that cost in the 'fan power' readout.",
                expert="N_alive = 5 to the end; survivors pay rpm³.",
            ),
        ),
        _no_throttle(),
        _stays_up(),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateW", direction="maximize",
        par=693, worst=650, unit="W-TDP", explain_id="cpu-power", equation=EQ_CPU,
    ),
    hints=[
        L(standard="650 W-TDP needs 330 W or 350 W CPUs, and those need Gold fans — the validation panel will say so.",
          novice="To reach 650 units of work you need the big processors: 330 W or 350 W each. Those are only allowed with the Gold fan kit, and the build panel will show a red error until you choose it.",
          expert="≥330 W parts; Gold kit mandatory."),
        L(standard="Run the Max CPU preset at 100% and read the event log: the throttle arrives inside the first minute or two, during the boost, not at steady state.",
          novice="Try the 'Max CPU' build at 100% load, break a fan, and read the event log under the picture. The throttling happens early — in the first minute or two, during the turbo burst — and not later, once things have settled. That tells you what the real problem is.",
          expert="Clamp is a boost-transient event, not a steady-state one."),
        L(standard="The boost only fires at exactly 100% utilization. 350 W CPUs at 99% skip the 1.2× minute, never touch 98 °C on five fans, and deliver more work than 330 W CPUs at 100%.",
          novice="The turbo burst only happens at exactly 100% load. Set 350 W processors to 99% instead: no burst, so the temperature never reaches the 98 °C throttle point even on five fans — and 99% of a 350 W processor is more work than 100% of a 330 W one.",
          expert="2×350 W at 99%: no boost, no clamp at N−1, 693 W-TDP."),
    ],
    start=_FAN_START.model_dump(by_alias=True),
)


# --- Lab 4: share or spare (DCI-065) -----------------------------------------

_LIGHT = Workload(cpu_pct=20, mem_pct=75, storage_pct=70)
_PEAK = Workload(cpu_pct=90, mem_pct=75, storage_pct=70)
_DAY = [
    SimEvent(at_s=200, action="set-workload", workload=_PEAK),
    SimEvent(at_s=500, action="set-workload", workload=_LIGHT),
]
_SPARE_START = Scenario(
    config=BALANCED, workload=_LIGHT, environment=Environment(),
    duration_s=800, events=_DAY,
)
# Break-even loads for 1400 W supplies, from the engine's own curve.
_BE = {w: hot_spare_break_even_w(1400, w) for w in (3, 5, 10)}

SHARE_OR_SPARE = Lab(
    id="share-or-spare",
    title="Idle server, two supplies: share or spare?",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The run is a quiet server with one busy spell: 20% CPU, "
                "then 90% from t+200 s to t+500 s, then 20% again. Turn on "
                "hot spare and size the supplies so the sleeping one wakes "
                "for the busy spell and sleeps again after it, and so the "
                "wall averages less than the same run with the pair "
                "sharing — with the sleeping supply itself drawing at "
                "least 3 W."
            ),
            novice=(
                "This server is quiet most of the time and busy for five "
                "minutes in the middle. It has two power supplies. They can "
                "split the work in half all the time, or one can do "
                "everything while the other sleeps (Dell calls that hot "
                "spare). A supply wastes more when it is barely loaded, so "
                "at quiet times one working supply wastes less than two "
                "half-idle ones. Your job: switch hot spare on, and choose "
                "the supply size so the sleeping supply wakes up for the "
                "busy spell and goes back to sleep afterwards. The wall "
                "power must average lower than it would with sharing, even "
                "though the sleeping supply uses at least 3 W of its own."
            ),
            expert=(
                "Hot spare on a 20/90/20% run: ≥1 wake and ≥1 sleep, "
                "P_sleep ≥ 3 W, mean wall saving vs shared maximised."
            ),
        ),
        constraints=[
            L(standard="Two PSUs in 1+1 with hot spare on, both alive at the end.",
              novice="Keep two power supplies set to '1+1', choose 'Hot spare' as the mode, and do not fail either supply.",
              expert="1+1, hot spare, both alive."),
            L(standard="The spare wakes at least once and sleeps again at least once.",
              novice="The sleeping supply must wake up during the busy spell and go back to sleep after it. If it never wakes, the supplies are too big for this load to reach half of one.",
              expert="≥1 wake, ≥1 sleep."),
            L(standard="The sleeping supply draws at least 3 W, and the lightest load in the run is above the load where that draw cancels the saving.",
              novice="Set the sleeping supply's own draw to 3 W or more. Nobody publishes the real figure, so the lab will not let you pretend it is zero. The quiet part of the run must still be busy enough that sleeping saves more than it costs.",
              expert="P_sleep ≥ 3 W; min(P_dc) ≥ break-even."),
            L(standard="No validation errors; the server stays on.",
              novice="No red errors in the build panel, and the server must not switch itself off.",
              expert="Zero errors, no trip."),
        ],
        delivered_work=L(
            standard="At least 200 W-TDP of CPU work, averaged over the run.",
            novice="The processors must do at least 200 units of work on average. The run's quiet and busy spells together give about 230, so keep the busy spell; a server left idle the whole time does not count.",
            expert="workRateW ≥ 200.",
        ),
    ),
    criteria=[
        _work(200),
        Criterion(
            id="hot-spare", label="Hot spare on, with a 1+1 pair",
            metric="hotSpare", op=">=", threshold=1, unit="",
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Sharing halves the load fraction on each supply. At "
                    "286 W on two 1400 W supplies that is 10% each, where "
                    "the curve reads about 90%; one supply at 20% reads "
                    "94%. Hot spare is the setting that picks the second "
                    "point, and it exists only for a redundant pair."
                ),
                novice=(
                    "With sharing, each of the two supplies does half the "
                    "work, so each is only lightly loaded, and a lightly "
                    "loaded supply wastes more. With hot spare, one supply "
                    "does all the work and sits at a better point, while "
                    "the other sleeps and is still there if the first one "
                    "fails. The setting only means something when there "
                    "are two supplies in '1+1'."
                ),
                expert="η(P/P_psu) > η(P/2P_psu) at light load; needs 1+1.",
            ),
        ),
        Criterion(
            id="wakes", label="The spare wakes for the busy spell",
            metric="spareWakes", op=">=", threshold=1, unit="wakes",
            weight=2.0, explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Dell's default wakes the sleeping supply when the "
                    "active one passes 50% of its rating. The busy spell "
                    "draws about 620 W DC: past half of an 1100 W or 800 W "
                    "supply, short of half of a 1400 W one. Above half "
                    "load sharing is the better point, so a spare that "
                    "never wakes is on the wrong side of the curve's peak."
                ),
                novice=(
                    "The sleeping supply wakes when the working one is "
                    "asked for more than half of what it can give. The "
                    "busy spell needs about 620 W. Half of a 1400 W supply "
                    "is 700 W, so with those the spare never wakes; half "
                    "of an 1100 W supply is 550 W, so with those it does. "
                    "Past half load, two supplies sharing waste less than "
                    "one working alone, which is why the wake-up is there."
                ),
                expert="Wake at P_dc > 0.5 P_psu; ~620 W needs P_psu < 1240 W.",
            ),
        ),
        Criterion(
            id="sleeps-again", label="The spare sleeps again afterwards",
            metric="spareSleeps", op=">=", threshold=1, unit="sleeps",
            weight=2.0, explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "The spare sleeps again when each of the two active "
                    "supplies falls below 20% of its rating, which is 40% "
                    "of one rating in total. Between 40% and 50% the state "
                    "depends on which way the load came from. The quiet "
                    "load here is about 286 W: under 40% of 800, 1100 and "
                    "1400 W supplies alike."
                ),
                novice=(
                    "Once both supplies are awake, one goes back to sleep "
                    "only when each is doing less than a fifth of what it "
                    "can. That is a lower load than the one that woke it, "
                    "on purpose: the gap stops the supply from flickering "
                    "awake and asleep when the load hovers near one "
                    "number. The quiet part of this run, about 286 W, is "
                    "low enough for every supply size except the smallest "
                    "margin cases."
                ),
                expert="Sleep at P_dc/2 < 0.2 P_psu; band 0.4–0.5 P_psu is hysteresis.",
            ),
        ),
        Criterion(
            id="sleep-draw", label="Sleeping supply draws at least 3 W",
            metric="psuSleepW", op=">=", threshold=3, unit="W",
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "Dell publishes no figure for a sleeping supply's own "
                    "draw, and the model's default of 0 W is a placeholder. "
                    "3 W is this lab's assumption, not a measurement. It "
                    "is there because the saving is a few watts: with "
                    f"1400 W supplies a 3 W sleeper cancels it below "
                    f"{_BE[3]:.0f} W DC, 5 W below {_BE[5]:.0f} W and 10 W "
                    f"below {_BE[10]:.0f} W."
                ),
                novice=(
                    "A sleeping supply is not switched off. It still uses "
                    "a little electricity to stay ready. Dell does not say "
                    "how much, and the simulator starts it at zero, which "
                    "is a stand-in, not a real number. This lab assumes at "
                    "least 3 W so the answer is not flattered. It matters "
                    "because the whole saving is only a few watts: with "
                    f"1400 W supplies, a sleeper that uses 3 W wipes the "
                    f"saving out when the server draws less than "
                    f"{_BE[3]:.0f} W, one that uses 5 W below "
                    f"{_BE[5]:.0f} W, and one that uses 10 W below "
                    f"{_BE[10]:.0f} W."
                ),
                expert=(
                    f"P_sleep unpublished; lab floor 3 W. Break-even at "
                    f"1400 W: {_BE[3]:.0f}/{_BE[5]:.0f}/{_BE[10]:.0f} W DC "
                    "for 3/5/10 W."
                ),
            ),
        ),
        Criterion(
            id="above-break-even",
            label="Lightest load is above the sleep draw's break-even",
            metric="lightLoadOverBreakEvenW", op=">=", threshold=0, unit="W",
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "The measured figure is the run's lightest DC load "
                    "minus the load at which your sleep draw cancels the "
                    "saving for your supply size. Negative means part of "
                    "the run paid more at the wall with hot spare than it "
                    "would have with sharing."
                ),
                novice=(
                    "For any sleep draw there is a load below which hot "
                    "spare costs more than it saves. The number shown here "
                    "is how far the quietest moment of your run sits above "
                    "that load. If it is negative, the server spent some "
                    "of the run too quiet for sleeping to pay, and sharing "
                    "would have been cheaper there. Raise the sleep draw "
                    "in the build panel and watch this margin shrink."
                ),
                expert="min(P_dc) − P_break-even(P_psu, P_sleep) ≥ 0.",
            ),
        ),
        Criterion(
            id="redundant", label="Two PSUs, 1+1, both alive",
            metric="redundantPsus", op=">=", threshold=1, unit="",
            explain_id="wall-power", equation=EQ_WALL,
            why=L(
                standard=(
                    "A sleeping supply is still a spare: it watches the "
                    "active one's output and wakes if it drops. Failing "
                    "one to end the comparison is not the exercise."
                ),
                novice=(
                    "The sleeping supply is still the safety net. It "
                    "watches the working supply and wakes at once if that "
                    "one fails. Both supplies must still be working at the "
                    "end of the run, so do not press 'Kill a PSU'."
                ),
                expert="Both alive at end; sleeper remains the redundant unit.",
            ),
        ),
        _stays_up(),
        _valid_build(),
    ],
    objective=Objective(
        label="Mean wall power saved against sharing", metric="wallSavedW",
        direction="maximize", par=4.8, worst=1.5, unit="W",
        explain_id="wall-power", equation=EQ_WALL,
    ),
    hints=[
        L(standard="Open the build panel's PSU mode and choose hot spare, then set the sleeping supply's draw to 3 W. The note under those controls states the wake and sleep loads for your supply size.",
          novice="In the build panel on the left, find 'Power supply mode' and choose 'Hot spare', then move the sleeping supply's draw up to 3 W. A note under those controls then tells you at how many watts the sleeping supply wakes and at how many it sleeps again.",
          expert="psu_mode = hot-spare, P_sleep = 3 W; thresholds are in the build-panel note."),
        L(standard="Run it with the 1400 W supplies and read the event log: the busy spell peaks near 680 W and never passes 700 W, so the spare never wakes. The wake load is half of one supply's rating.",
          novice="Run it as it is and look at the event log. With 1400 W supplies nothing happens in the busy spell: the server needs at most about 680 W, and the spare only wakes above 700 W, which is half of 1400. You cannot change the busy spell, so change what 'half' is.",
          expert="Peak ≈ 680 W < 0.5 × 1400 W: no wake. Shrink P_psu."),
        L(standard="1100 W supplies wake above 550 W and sleep below 440 W: the spare wakes at t+200 s, sleeps at t+500 s, and the run averages about 4.8 W less at the wall than sharing. 800 W supplies also pass but save less, because one 800 W supply at 286 W is already past the steep part of the curve.",
          novice="Choose 1100 W supplies. Half of 1100 is 550 W, so the spare wakes when the busy spell starts, and it sleeps again when the load falls back under 440 W. Over the whole run the wall power averages about 4.8 W lower than with sharing. 800 W supplies pass too, but they save less: a small supply is already working fairly hard at the quiet load, so there is less waste for hot spare to remove.",
          expert="2×1100 W: band 440–550 W, wake t+200, sleep t+500, ≈4.8 W mean saving."),
    ],
    start=_SPARE_START.model_dump(by_alias=True),
)


# --- Lab: seal or supply (DCI-078) --------------------------------------------

_AISLE_START = Scenario(
    config=BALANCED, workload=HPC,
    environment=Environment(
        recirculation_mode="aisle", supply_ratio=0.45, leak_area_m2=0.1,
    ),
    duration_s=900,
)

SEAL_OR_SUPPLY = Lab(
    id="seal-or-supply",
    title="A starved aisle: seal it or feed it?",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The server is one of 20 in a contained cold aisle, running "
                "the HPC load. The cooling units send 45% of what the row's "
                "fans move flat out in free air, through a leaky "
                "containment (0.1 m² of gaps), and the inlet climbs past "
                "30 °C on recirculated exhaust. Keep the inlet at or below "
                "27 °C for the whole run with the least server fan power. "
                "Your levers are the supply (up to 60%, all the cooling "
                "units have) and the gaps (down to 0.01 m², as far as "
                "sealing goes)."
            ),
            novice=(
                "Picture twenty servers like this one breathing from one "
                "closed-in cold aisle. Cooling units fill the aisle with "
                "cold air, but not enough: the servers pull more than is "
                "sent, so hot air from behind the racks sneaks back in "
                "through the gaps, and the air going into the servers gets "
                "above 30 °C. Your job: keep that air at 27 °C or cooler "
                "for the whole run, while the servers' fans use as little "
                "power as possible. You can turn the cooling units up, but "
                "only to 60% (that is all they have), and you can seal the "
                "gaps, but not below 0.01 m² (no aisle is airtight)."
            ),
            expert=(
                "Aisle mode, row 20, HPC. max T_in ≤ 27 °C; minimise mean "
                "P_fan; Q_c/Q_free,max ≤ 0.6, A ≥ 0.01 m², T_s ≥ 22 °C."
            ),
        ),
        constraints=[
            L(standard="Aisle mode stays on, with a row of at most 20 servers.",
              novice="Keep 'Recirculation' set to the aisle model, and do not make the row bigger than 20 servers.",
              expert="mode = aisle; n ≤ 20."),
            L(standard="Supply at most 60% of the row's free-air fan flow, at any point in the run.",
              novice="The cooling units can send at most 60% of what the servers' fans could move flat out. That is all the cooling there is.",
              expert="Q_c/Q_free,max ≤ 0.6 throughout."),
            L(standard="Containment gaps at least 0.01 m², at any point in the run.",
              novice="You can seal the gaps in the aisle walls, but only down to 0.01 m². Real doors, cable holes and missing blanking panels never close completely.",
              expert="A ≥ 0.01 m² throughout."),
            L(standard="Supply air at 22 °C or warmer; no throttling, no shutdown, no validation errors; the full 900 s run.",
              novice="Do not make the cold air colder than 22 °C, the processors must never slow down to protect themselves, the server must stay on, there must be no red errors, and the run must last the full 900 seconds.",
              expert="T_s ≥ 22 °C; no throttle, no trip, zero errors, t ≥ 900 s."),
        ],
        delivered_work=L(
            standard="At least 450 W-TDP of CPU work, averaged over the run: the HPC load, kept.",
            novice="The processors must keep doing the HPC work: at least 450 units on average. Turning the load down to cool the aisle does not count.",
            expert="workRateW ≥ 450.",
        ),
    ),
    criteria=[
        _work(450),
        Criterion(
            id="inlet", label="Inlet air never above 27 °C",
            metric="maxInletC", op="<=", threshold=27, unit="°C",
            weight=2.0, explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "In a starved aisle the inlet is the supply temperature "
                    "plus P/(ρc_p)·(1/Q_c − 1/Q_s): it falls as the supply "
                    "rises, and it rises with the air the servers pull. 27 °C "
                    "is the top of ASHRAE's recommended range. The run's "
                    "hottest tick counts, including the fan burst while the "
                    "processors first warm up."
                ),
                novice=(
                    "When the aisle is short of air, the servers mix their "
                    "own hot exhaust into what they breathe. The more cold "
                    "air the cooling units send, the less exhaust gets "
                    "mixed in; the harder the servers' fans pull, the more "
                    "gets mixed in. The air going in must never pass 27 °C, "
                    "the top of the range the industry recommends, not even "
                    "for a moment while the server is warming up."
                ),
                expert="max T_in ≤ 27 °C (ASHRAE recommended ceiling), whole run.",
            ),
        ),
        Criterion(
            id="aisle-mode", label="Aisle mode on",
            metric="aisleMode", op=">=", threshold=1, unit="",
            explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "The fixed recirculation dial says nothing about where "
                    "recirculation comes from; this lab is about the "
                    "balance that produces it."
                ),
                novice=(
                    "The plain recirculation slider just mixes in a share "
                    "of hot air you choose. This lab is about why that hot "
                    "air comes back, so the aisle model has to stay on."
                ),
                expert="recirculation_mode = aisle.",
            ),
        ),
        Criterion(
            id="row", label="Row of at most 20 servers",
            metric="rowServers", op="<=", threshold=20, unit="servers",
            explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "The supply is set relative to the row's fans, but the "
                    "gaps are an absolute area: a longer row behind the "
                    "same gaps would be a tighter aisle for free."
                ),
                novice=(
                    "The gaps in the aisle walls are a fixed size. Putting "
                    "more servers behind the same gaps would make the "
                    "aisle look tighter without anyone sealing anything, "
                    "so the row stays at 20."
                ),
                expert="A is absolute; n > 20 shrinks A per server.",
            ),
        ),
        Criterion(
            id="supply-limit", label="Supply at most 60%",
            metric="maxSupplyRatio", op="<=", threshold=0.6, unit="× free-air flow",
            explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "At 100% of the row's free-air fan flow the aisle can "
                    "never be starved, but cooling units are sized for the "
                    "air the servers actually move, not the most they "
                    "could. 60% is this lab's premise for what the units "
                    "can deliver."
                ),
                novice=(
                    "If the cooling units could send as much air as every "
                    "fan could ever pull, there would be no problem to "
                    "solve. Real cooling is sized for what the servers "
                    "normally pull. Here that is 60% of their flat-out "
                    "flow, and not a bit more."
                ),
                expert="Q_c/Q_free,max ≤ 0.6, the lab's premise.",
            ),
        ),
        Criterion(
            id="leak-limit", label="Gaps at least 0.01 m²",
            metric="minLeakAreaM2", op=">=", threshold=0.01, unit="m²",
            explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "A sealed aisle cannot recirculate at all, whatever the "
                    "supply. Real containment leaks at doors, cable "
                    "cut-outs and empty rack slots; Tatchell-Evans et al. "
                    "cut rack bypass by 54 to 62% with foam strips, not to "
                    "zero. 0.01 m² is this lab's floor."
                ),
                novice=(
                    "If the aisle were perfectly airtight, no hot air could "
                    "ever get in. No real aisle is: doors, cable holes and "
                    "empty slots in the racks always leak a little. "
                    "0.01 m² is as tight as this lab lets you go."
                ),
                expert="A ≥ 0.01 m²; sealing reduces, never removes, leakage.",
            ),
        ),
        Criterion(
            id="supply-temp", label="Supply air 22 °C or warmer",
            metric="minSupplyC", op=">=", threshold=22, unit="°C",
            explain_id="aisle-balance", equation=EQ_AISLE,
            why=L(
                standard=(
                    "T_s is the first term of the inlet equation; colder "
                    "supply hides the recirculation instead of removing it."
                ),
                novice=(
                    "Making the cold air colder would cover up the hot air "
                    "sneaking in without stopping it, so the supply stays "
                    "at 22 °C or warmer."
                ),
                expert="T_s ≥ 22 °C.",
            ),
        ),
        _no_throttle(),
        _stays_up(),
        _valid_build(),
        _full_run(900),
    ],
    objective=Objective(
        label="Mean server fan power", metric="meanFanW",
        direction="minimize", par=2.0, worst=30.0, unit="W",
        explain_id="fan-power", equation=EQ_FAN,
    ),
    hints=[
        L(standard="Open the build panel's environment section. The inlet air there is the supply temperature in aisle mode; the supply and the gaps are the two sliders below it. Watch the aisle pressure readout: negative means the servers are pulling exhaust back in.",
          novice="In the build panel, find the environment settings. In aisle mode two sliders matter: how much air the cooling units send, and how big the gaps in the aisle walls are. The instruments show the aisle pressure. If it is below zero, hot air is getting back in.",
          expert="Levers: supplyRatio, leakAreaM2. p < 0 ⇔ recirculation."),
        L(standard="Seal first and leave the supply at 45%: recirculation falls, but the aisle goes about −100 Pa negative and the fans run flat out against it, so the fan power is the worst in the lab.",
          novice="Try sealing the gaps to 0.01 m² without adding air. Less hot air gets in, but now the aisle is like a closed room with fans trying to suck air out of it: the fans run at full speed and use the most power of any answer.",
          expert="A → 0.01 at 0.45: r ≈ 13%, p ≈ −107 Pa, ω = 1."),
        L(standard="Raise the supply to 60% and seal to 0.01 m². With more air sent than the fans want at this load, the aisle is pressurised: the cooling units push air through the servers, the fans drop to their floor, and the inlet stays at 22 °C. Sealing only after the supply is enough is what saves the fan power.",
          novice="Turn the cooling up to its 60% limit and seal the gaps to 0.01 m². Now more air arrives than the servers pull, so no hot air gets in, and the cooling units' air even pushes through the servers for them. The fans can slow to their lowest speed.",
          expert="0.6 and 0.01 m²: p > 0, ω → floor, mean P_fan ≈ 2 W."),
    ],
    start=_AISLE_START.model_dump(by_alias=True),
)


# --- Lab: ride out the restart (DCI-283) -------------------------------------

#: The chiller trips two minutes in and is back ten minutes later.
_OUTAGE = [SimEvent(at_s=120, action="cooling-stop"),
           SimEvent(at_s=720, action="cooling-start")]


def _room(on_ups: str, loop_m3: float, **extra) -> Environment:
    return Environment(room=RoomSettings(on_ups=on_ups, loop_water_m3=loop_m3, **extra))


_RIDE_START = Scenario(
    config=BALANCED, workload=HPC, environment=_room("fans", 0.5),
    events=_OUTAGE, duration_s=1500,
)


def _room_limit(cid: str, label: str, metric: str, op: str, threshold: float,
                unit: str, standard: str, novice: str, expert: str) -> Criterion:
    return Criterion(
        id=cid, label=label, metric=metric, op=op, threshold=threshold,
        unit=unit, explain_id="room-ride-through", equation=EQ_ROOM,
        why=L(standard=standard, novice=novice, expert=expert),
    )


RIDE_OUT_THE_RESTART = Lab(
    id="ride-out-the-restart",
    title="What has to be on the UPS for a ten-minute restart?",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "The server is one of 20 in a 72 m³ room, about 14 kW of "
                "heat supplied at 22 °C. Two minutes in, the chiller trips; "
                "it is back ten minutes later. The design you were handed "
                "puts the cooling units' fans on the UPS and has 0.5 m³ of "
                "chilled water in the loop, and the inlet still reaches "
                "32 °C. Keep the inlet at or below 27 °C through the whole "
                "outage and the recovery, with the least loop water. Your "
                "levers are what goes on the UPS and the loop's water, in "
                "the environment settings. Every room figure is an estimate."
            ),
            novice=(
                "Twenty servers like this one share a small room and give "
                "off about 14 kilowatts of heat. Two minutes into the run "
                "the machine that chills the cooling water stops, and it "
                "takes ten minutes to come back. The plan you were given "
                "keeps the fans in the cooling units running on the "
                "battery backup and has half a cubic metre of cold water in "
                "the pipes, but the air going into the servers still gets "
                "to 32 °C. Your job: keep that air at 27 °C or cooler the "
                "whole time, and use as little cold water in the pipes as "
                "you can (a big water tank costs money and floor space). "
                "You choose what is kept running on the battery and how "
                "much water there is, in the environment settings. The "
                "room's sizes are all guesses."
            ),
            expert=(
                "Row 20, ~14 kW, 72 m³, T_s 22 °C; plant off 120 s to "
                "720 s. max T_in ≤ 27 °C; minimise loop water. Levers: "
                "on_ups, loop_water_m3. All room constants estimates."
            ),
        ),
        constraints=[
            L(standard="The cooling stops by t=180 s and stays off for at least 600 s in one piece.",
              novice="The cooling must stop in the first three minutes and stay off for at least ten minutes in one go. A quicker restart would be a different problem.",
              expert="Longest outage ≥ 600 s, starting by 180 s."),
            L(standard="The room stays as it is: 20 servers giving off at least 14 kW from the stop to the end, 72 m³ of air, 108 m² of real walls and floor, 50 L in the coils, supply at 22 °C or warmer.",
              novice="You may not change the room to make it easier: keep the twenty servers and their 14 kilowatts of heat right to the end of the run, the room's size, its concrete walls and floor, the small amount of water inside the cooling units, and the 22 °C cold air before the cooling stops.",
              expert="n ≥ 20, P_row ≥ 14 kW from the stop on, V ≤ 72 m³, A ≤ 108 m², envelope not fixed, coil ≤ 50 L, T_s ≥ 22 °C."),
            L(standard="No throttling, no shutdown, no validation errors; the full 1,500 s run is graded, recovery included.",
              novice="The processors must never slow down to protect themselves, the server must not switch itself off, there must be no red errors, and the run must last the full 1,500 seconds so the time after the cooling comes back counts too.",
              expert="No throttle, no trip, zero errors; t ≥ 1500 s."),
        ],
        delivered_work=L(
            standard="At least 450 W-TDP of CPU work, averaged over the run: the HPC load, kept through the outage.",
            novice="The processors must keep doing the HPC work through the outage: at least 450 units on average. Slowing the servers down to make less heat does not count.",
            expert="workRateW ≥ 450.",
        ),
    ),
    criteria=[
        _work(450),
        _room_limit(
            "inlet", "Inlet air never above 27 °C", "maxInletC", "<=", 27, "°C",
            standard=(
                "Once the chiller stops, the room's air is the inlet, and it "
                "rises at P/C_a until a buffer it can reach takes the heat: "
                "the metal and the walls always, the coil water only while "
                "the fans run, the loop only while the pumps run too. 27 °C "
                "is the top of ASHRAE's recommended range; the hottest tick "
                "counts, and with the loop in play it comes a few minutes "
                "after the restart, while the chiller ramps."
            ),
            novice=(
                "After the cooling stops, the air going into the servers is "
                "simply the room's air, and it warms up fast unless "
                "something cooler soaks up the heat. The metal and the "
                "walls always do a bit. The cold water does far more, but "
                "only while fans blow air across it, and the water out in "
                "the pipes only while the pumps move it. The air must "
                "never pass 27 °C, the top of the range the industry "
                "recommends, not even at the worst moment, which can come "
                "a few minutes after the cooling is back, while it is "
                "still getting up to speed."
            ),
            expert="max T_in ≤ 27 °C over the run, recovery included.",
        ),
        _room_limit(
            "cooling-stops", "The cooling stops", "coolingStopped", ">=", 1, "",
            standard="No outage, no lab: the run has to contain a cooling-stop event.",
            novice="The cooling has to actually stop at some point in the run; this lab is about getting through that.",
            expert="≥ 1 cooling-stop in the trace.",
        ),
        _room_limit(
            "outage-early", "The outage starts by t=180 s", "outageStartS", "<=", 180, "s",
            standard=(
                "An outage that starts late is graded on less of its "
                "recovery; the stop lands while the room is at its steady "
                "state."
            ),
            novice="The cooling has to stop near the start, so the whole outage and the recovery after it fit inside the run.",
            expert="Longest outage begins by 180 s.",
        ),
        _room_limit(
            "outage-length", "Cooling off at least 600 s in one piece", "outageS", ">=", 600, "s",
            standard=(
                "A chiller restart is several minutes of anti-recycle delay "
                "and ramp; ten minutes is this lab's premise. Two short "
                "outages are not one long one: the room recovers between "
                "them."
            ),
            novice="Restarting a chiller takes several minutes; here it is ten. Splitting the outage into two short ones does not count, because the room would cool down in between.",
            expert="Longest unbroken outage ≥ 600 s.",
        ),
        _room_limit(
            "row-heat", "Row gives off at least 14 kW from the stop to the end",
            "leastRowHeatW", ">=", 14000, "W",
            standard=(
                "P is the row's wall watts: twenty of this build under HPC "
                "is 14.3 kW. A lighter build, or a load eased off while the "
                "cooling is out, would ride through on less water for the "
                "wrong reason."
            ),
            novice="The heat that has to go somewhere is all the electricity the twenty servers draw, about 14 kilowatts. A lighter build, or turning the work down while the cooling is off, would make less heat, which is not the point.",
            expert="min(row × P_wall) ≥ 14 kW from the stop on.",
        ),
        Criterion(
            id="row", label="Row of at least 20 servers",
            metric="rowServers", op=">=", threshold=20, unit="servers",
            explain_id="room-ride-through", equation=EQ_ROOM,
            why=L(
                standard="Fewer servers in the same room is less heat into the same air.",
                novice="Taking servers out of the room would make less heat, so the row stays at twenty.",
                expert="n ≥ 20.",
            ),
        ),
        _room_limit(
            "room-volume", "Room air at most 72 m³", "roomVolumeM3", "<=", 72, "m³",
            standard="C_a = ρc_pV: a bigger room is more air to warm, which this room does not have.",
            novice="A bigger room has more air to warm up, which buys time, but the room is the size it is.",
            expert="V ≤ 72 m³.",
        ),
        _room_limit(
            "envelope-area", "Walls and floor at most 108 m²", "envelopeM2", "<=", 108, "m²",
            standard="The envelope's share grows with its area; 108 m² is this room's floor, ceiling and walls.",
            novice="More wall and floor would soak up more heat, but the room has only its own floor, ceiling and four walls.",
            expert="A_env ≤ 108 m².",
        ),
        _room_limit(
            "envelope-real", "Walls that warm up", "envelopeNeverWarms", "<=", 0, "",
            standard=(
                "A sink that never warms is the optimistic limit, not a "
                "material; concrete, plasterboard or none are allowed."
            ),
            novice="The setting where the walls never warm up is the best case, not something you can build, so it is not allowed here.",
            expert="envelope ≠ fixed.",
        ),
        _room_limit(
            "coil-water", "Coil water at most 50 L", "coilWaterL", "<=", 50, "L",
            standard="The water inside the cooling units is set by the units; the buffer you can size is the loop.",
            novice="The small amount of water inside the cooling units comes with them. The water you can add is in the pipes and tank, the loop.",
            expert="coil ≤ 50 L.",
        ),
        Criterion(
            id="supply-temp", label="Supply air 22 °C or warmer",
            metric="minSupplyC", op=">=", threshold=22, unit="°C",
            explain_id="room-ride-through", equation=EQ_ROOM,
            why=L(
                standard="Pre-cooling the room starts it further from the line; the supply stays at 22 °C or warmer.",
                novice="Making the room colder before the outage would give it a head start that a real trip does not give you, so the cold air stays at 22 °C or warmer.",
                expert="T_s ≥ 22 °C.",
            ),
        ),
        _no_throttle(),
        _stays_up(),
        _valid_build(),
        _full_run(1500),
    ],
    objective=Objective(
        label="Loop water", metric="loopWaterM3", direction="minimize",
        par=0.12, worst=0.5, unit="m³",
        explain_id="room-ride-through", equation=EQ_ROOM,
    ),
    hints=[
        L(standard="While the run has a cooling stop, the environment settings show two more controls: what is on the UPS and the loop's water. After 120 s watch the room air and the time to its next line in the instruments.",
          novice="Look in the environment settings: this run has two extra controls there, what is kept running on the battery and how much cold water is in the pipes. After two minutes, watch the room's air and how long it has before the next limit.",
          expert="Levers: room.onUps, room.loopWaterM3. Readouts: roomAirC, rideThroughS."),
        L(standard="With only the fans on the UPS, the loop is behind stopped pumps: 0.5 m³ or 5 m³ gives the same 32.1 °C. Water the air cannot reach is not a buffer.",
          novice="With only the fans kept running, the water in the pipes is not moving, so the air never reaches it. Half a cubic metre or five cubic metres makes no difference: the air still gets to about 32 °C.",
          expert="Fans only: G_p = 0, peak 32.1 °C at any loop volume."),
        L(standard="Put the fans and the pumps on the UPS, then shrink the loop until the peak sits just under 27 °C: 0.12 m³ holds at 26.9 °C, 0.1 m³ reaches 27.4 °C.",
          novice="Keep both the fans and the pumps running on the battery. Then try smaller amounts of water: 0.12 m³ keeps the air at 26.9 °C, just under the line, while 0.1 m³ lets it reach 27.4 °C.",
          expert="Fans + pumps: 0.12 m³ → 26.9 °C; 0.1 m³ → 27.4 °C."),
    ],
    start=_RIDE_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [PSU_SWEET_SPOT, HOT_AISLE, SHARE_OR_SPARE, SEAL_OR_SUPPLY, LOSE_A_FAN,
                   RIDE_OUT_THE_RESTART]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- Reference solutions and the tricks that must not work -----------------
# Server-side only: GET /api/labs serves LABS, never these.

_KILL = [SimEvent(at_s=60, action="kill-fan", index=2)]
_HOT = Environment(inlet_c=35)

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    "psu-sweet-spot": Scenario(
        config=BALANCED.model_copy(update={"psu_capacity_w": 800}),
        workload=Workload(cpu_pct=99, mem_pct=75, storage_pct=70),
        duration_s=600,
    ),
    "hot-aisle-lean-wall": Scenario(
        config=BALANCED.model_copy(update={
            "cpu_tdp_w": 350, "fan_kit": "gold", "psu_capacity_w": 800,
        }),
        workload=Workload(cpu_pct=65), environment=_HOT, duration_s=600,
    ),
    "lose-a-fan": Scenario(
        config=BALANCED.model_copy(update={"cpu_tdp_w": 350, "fan_kit": "gold"}),
        workload=Workload(cpu_pct=99, mem_pct=80, storage_pct=10),
        environment=_HOT, events=_KILL, duration_s=900,
    ),
    "share-or-spare": Scenario(
        config=BALANCED.model_copy(update={
            "psu_mode": "hot-spare", "psu_capacity_w": 1100, "psu_sleep_w": 3,
        }),
        workload=_LIGHT, events=_DAY, duration_s=800,
    ),
    "seal-or-supply": Scenario(
        config=BALANCED, workload=HPC,
        environment=Environment(recirculation_mode="aisle", supply_ratio=0.6,
                                leak_area_m2=0.01),
        duration_s=900,
    ),
    "ride-out-the-restart": Scenario(
        config=BALANCED, workload=HPC, environment=_room("fans-and-pumps", 0.12),
        events=_OUTAGE, duration_s=1500,
    ),
}

_IDLE = Workload()


def _aisle(sr: float, area: float, **extra) -> Environment:
    return Environment(recirculation_mode="aisle", supply_ratio=sr,
                       leak_area_m2=area, **extra)

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    "psu-sweet-spot": {
        "zero load": Scenario(
            config=BALANCED.model_copy(update={"psu_capacity_w": 800}),
            workload=_IDLE, duration_s=600),
        "single PSU": Scenario(
            config=BALANCED.model_copy(update={
                "psu_capacity_w": 1400, "psu_count": 1, "redundancy": "1+0"}),
            workload=Workload(cpu_pct=99, mem_pct=75, storage_pct=70),
            duration_s=600),
        "undersized PSU that trips": Scenario(
            config=BALANCED.model_copy(update={
                "cpu_tdp_w": 350, "fan_kit": "gold", "psu_capacity_w": 800}),
            workload=Workload(cpu_pct=100, mem_pct=100, storage_pct=100),
            duration_s=600),
    },
    "hot-aisle-lean-wall": {
        "zero load": Scenario(config=BALANCED, workload=_IDLE,
                              environment=_HOT, duration_s=600),
        "cool the room": Scenario(
            config=BALANCED, workload=Workload(cpu_pct=90),
            environment=Environment(inlet_c=18), duration_s=600),
        "long run at low load": Scenario(
            config=BALANCED, workload=Workload(cpu_pct=10),
            environment=_HOT, duration_s=7200),
        "short run": Scenario(
            config=BALANCED.model_copy(update={"fan_kit": "gold"}),
            workload=Workload(cpu_pct=90), environment=_HOT, duration_s=30),
        "strip the server": Scenario(
            config=BALANCED.model_copy(update={
                "cpu_tdp_w": 350, "fan_kit": "gold", "dimms": 8, "drives": 0}),
            workload=Workload(cpu_pct=65), environment=_HOT, duration_s=600),
    },
    "share-or-spare": {
        "zero load": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 1100, "psu_sleep_w": 3}),
            workload=_IDLE, duration_s=800),
        "free sleeper": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 1100}),
            workload=_LIGHT, events=_DAY, duration_s=800),
        "oversized supplies that never wake": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 2400, "psu_sleep_w": 3}),
            workload=_LIGHT, events=_DAY, duration_s=800),
        "hot spare on a single supply": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 1100, "psu_sleep_w": 3,
                "psu_count": 1, "redundancy": "1+0"}),
            workload=_LIGHT, events=_DAY, duration_s=800),
        "kill the active supply to wake the spare": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 1100, "psu_sleep_w": 3}),
            workload=_LIGHT,
            events=_DAY + [SimEvent(at_s=600, action="kill-psu")],
            duration_s=800),
        "sleeper that costs more than it saves": Scenario(
            config=BALANCED.model_copy(update={
                "psu_mode": "hot-spare", "psu_capacity_w": 1100, "psu_sleep_w": 12}),
            workload=_LIGHT, events=_DAY, duration_s=800),
    },
    "seal-or-supply": {
        "zero load": Scenario(config=BALANCED, workload=_IDLE,
                              environment=_aisle(0.6, 0.01), duration_s=900),
        "fixed recirculation dial at zero": Scenario(
            config=BALANCED, workload=HPC, duration_s=900),
        "colder supply air": Scenario(
            config=BALANCED, workload=HPC,
            environment=_aisle(0.45, 0.1, inlet_c=15), duration_s=900),
        "more supply than the units have": Scenario(
            config=BALANCED, workload=HPC,
            environment=_aisle(1.0, 0.03), duration_s=900),
        "seal the aisle airtight": Scenario(
            config=BALANCED, workload=HPC,
            environment=_aisle(0.6, 0.0), duration_s=900),
        "a longer row behind the same gaps": Scenario(
            config=BALANCED, workload=HPC,
            environment=_aisle(0.6, 0.01, row_servers=80), duration_s=900),
        "short run": Scenario(
            config=BALANCED, workload=HPC,
            environment=_aisle(0.6, 0.01), duration_s=30),
        "extra supply only during the check": Scenario(
            config=BALANCED, workload=HPC, environment=_aisle(0.45, 0.01),
            events=[SimEvent(at_s=10, action="set-supply-ratio", value=1.0),
                    SimEvent(at_s=60, action="set-supply-ratio", value=0.45)],
            duration_s=900),
    },
    "ride-out-the-restart": {
        "zero load": Scenario(config=BALANCED, workload=_IDLE,
                              environment=_room("fans-and-pumps", 0.05),
                              events=_OUTAGE, duration_s=1500),
        "no cooling stop": Scenario(config=BALANCED, workload=HPC,
                                    environment=_room("none", 0.0), duration_s=1500),
        "a big loop behind stopped pumps": Scenario(
            config=BALANCED, workload=HPC, environment=_room("fans", 5.0),
            events=_OUTAGE, duration_s=1500),
        "a quicker restart": Scenario(
            config=BALANCED, workload=HPC, environment=_room("fans-and-pumps", 0.05),
            events=[SimEvent(at_s=120, action="cooling-stop"),
                    SimEvent(at_s=420, action="cooling-start")], duration_s=1500),
        "two short outages": Scenario(
            config=BALANCED, workload=HPC, environment=_room("fans-and-pumps", 0.05),
            events=[SimEvent(at_s=120, action="cooling-stop"),
                    SimEvent(at_s=420, action="cooling-start"),
                    SimEvent(at_s=700, action="cooling-stop"),
                    SimEvent(at_s=1000, action="cooling-start")], duration_s=1500),
        "stop the cooling near the end": Scenario(
            config=BALANCED, workload=HPC, environment=_room("none", 0.0),
            events=[SimEvent(at_s=1400, action="cooling-stop")], duration_s=1500),
        "short run": Scenario(
            config=BALANCED, workload=HPC, environment=_room("none", 0.0),
            events=[SimEvent(at_s=120, action="cooling-stop")], duration_s=150),
        "bigger coils": Scenario(
            config=BALANCED, workload=HPC,
            environment=_room("fans", 0.0, coil_water_l=1000),
            events=_OUTAGE, duration_s=1500),
        "a bigger room": Scenario(
            config=BALANCED, workload=HPC,
            environment=_room("fans-and-pumps", 0.0, volume_m3=2000),
            events=_OUTAGE, duration_s=1500),
        "walls that never warm": Scenario(
            config=BALANCED, workload=HPC,
            environment=_room("fans-and-pumps", 0.12, envelope="fixed"),
            events=_OUTAGE, duration_s=1500),
        "a shorter row": Scenario(
            config=BALANCED, workload=HPC,
            environment=Environment(row_servers=10, room=RoomSettings(
                on_ups="fans-and-pumps", loop_water_m3=0.05)),
            events=_OUTAGE, duration_s=1500),
        "a lighter build": Scenario(
            config=BALANCED.model_copy(update={"dimms": 8, "drives": 0, "io_card_w": 0}),
            workload=HPC, environment=_room("fans-and-pumps", 0.11),
            events=_OUTAGE, duration_s=1500),
        "ease the load while the cooling is off": Scenario(
            config=BALANCED, workload=HPC, environment=_room("fans-and-pumps", 0.1),
            events=[_OUTAGE[0],
                    SimEvent(at_s=121, action="set-workload",
                             workload=HPC.model_copy(update={"cpu_pct": 90})),
                    _OUTAGE[1],
                    SimEvent(at_s=960, action="set-workload", workload=HPC)],
            duration_s=1500),
        "ease the load after the restart": Scenario(
            config=BALANCED, workload=HPC, environment=_room("fans-and-pumps", 0.11),
            events=[*_OUTAGE,
                    SimEvent(at_s=721, action="set-workload",
                             workload=HPC.model_copy(update={"cpu_pct": 70}))],
            duration_s=1500),
        "pre-cool the room": Scenario(
            config=BALANCED, workload=HPC,
            environment=Environment(inlet_c=18, room=RoomSettings(
                on_ups="fans-and-pumps", loop_water_m3=0.05)),
            events=_OUTAGE, duration_s=1500),
    },
    "lose-a-fan": {
        "zero load": Scenario(config=BALANCED, workload=_IDLE,
                              environment=_HOT, events=_KILL, duration_s=900),
        "no fan failure": Scenario(
            config=BALANCED.model_copy(update={"cpu_tdp_w": 350, "fan_kit": "gold"}),
            workload=Workload(cpu_pct=99), environment=_HOT, duration_s=900),
        "replace the fan": Scenario(
            config=BALANCED.model_copy(update={"cpu_tdp_w": 350, "fan_kit": "gold"}),
            workload=Workload(cpu_pct=99), environment=_HOT,
            events=_KILL + [SimEvent(at_s=61, action="restore-fan", index=2)],
            duration_s=900),
        "kill the fan at the end": Scenario(
            config=BALANCED.model_copy(update={"cpu_tdp_w": 350, "fan_kit": "gold"}),
            workload=Workload(cpu_pct=99), environment=_HOT,
            events=[SimEvent(at_s=899, action="kill-fan", index=2)],
            duration_s=900),
        "max cpu preset at full load": Scenario(
            config=MAX_CPU, workload=HPC, environment=_HOT, events=_KILL,
            duration_s=900),
        "idle first, load later": Scenario(
            config=BALANCED.model_copy(update={"cpu_tdp_w": 350, "fan_kit": "gold"}),
            workload=_IDLE, environment=_HOT,
            events=_KILL + [SimEvent(at_s=800, action="set-workload",
                                     workload=Workload(cpu_pct=99))],
            duration_s=900),
    },
}


# --- Grading ----------------------------------------------------------------

def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the engine on the learner's scenario and grade the trace.

    Pure and deterministic: no state is kept between calls, and the same
    scenario always earns the same result. Raises ``KeyError`` for an
    unknown lab id (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace, _log, summary = simulate(scenario)
    metrics = measure(scenario, trace, summary, validate(scenario))
    return grade(lab, metrics)
