"""Graded labs for the PowerCool CDU loop simulator (``docs/LAB_PATTERN.md``).

A guided scenario sets the dials and tells you what to watch. A lab states a
goal and leaves the dials to you: build a Scenario with the ordinary controls,
the engine runs it, and ``grade_scenario`` scores the trace.

Pure module, same rule as ``engine.py`` and ``validation.py``: no FastAPI, no
IO, no clock, no randomness (AST-checked in ``tests/test_labs.py``). ``main.py``
is the only caller that touches HTTP, so a static-hosting build runs this same
grading in the browser from the same data.

Three things here are this app's own; everything else is ``twinkit.labs``:

* ``measure()`` — turns one run into named numbers. The un-gameable one is
  ``workRateKw``: banks online × 40 kW × requested utilization × the IRC's
  power cap, averaged over the whole run. An idle rack earns nothing, a
  capped rack earns less, and a tripped bank earns zero from the tick it
  latches off. It is an illustrative proxy for useful compute (idle heat is
  deliberately excluded — it warms the loop and computes nothing), not a
  benchmark, and is labeled so.
* ``LABS`` — three labs of rising difficulty, every criterion citing the
  Explain entry (``presets.EXPLAINS``) and the equation it tests.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` — a scenario that passes each
  lab, and the cheap tricks that must not. They stay server-side: the API
  serves ``LABS`` only.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .constants import value as C
from .engine import simulate
from .leveling import L
from .models import (
    CduConfig,
    Environment,
    Scenario,
    SimEvent,
    SimState,
    Summary,
    Validation,
    Workload,
)
from .presets import (  # the equations, exactly as Explain mode shows them
    EQ_APPROACH,
    EQ_CHIP,
    EQ_DEW,
    EQ_LOOP,
    EQ_PUMP,
    FULL_RACK,
    FULL_TILT,
    NO_SPARE,
    PANIC,
)
from .validation import validate

STARVED_PCT = 10.0  # lab 2 counts seconds with the facility branch at or below this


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
    util = scenario.workload.util_pct / 100.0
    group_kw = C("group_kw")
    work = 0.0
    for s in trace:
        # Replay the utilization dial exactly as the engine applied it.
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-util" and ev.value is not None:
                util = max(0.0, min(1.0, ev.value / 100.0))
        work += s.groups_online * group_kw * util * (s.cap_pct / 100.0)
    n = len(trace)
    return {
        "durationS": float(trace[-1].t),
        "workRateKw": round(work / n, 1),
        "cappedSeconds": float(summary.capped_seconds),
        "trips": float(summary.trips),
        "peakChipC": round(max(s.chip_temp_c for s in trace), 2),
        "minFacilitySupplyC": round(min(s.fac_supply_c for s in trace), 2),
        "starvedSeconds": float(sum(1 for s in trace if s.fac_flow_cap_pct <= STARVED_PCT)),
        "minFoulingPct": round(min(s.fouling_pct for s in trace), 1),
        "meanPumpKw": round(sum(s.pump_power_kw for s in trace) / n, 2),
        "allPumpsSeconds": float(sum(1 for s in trace if s.pumps_alive >= cfg.pumps)),
        "finalPumpsAlive": float(trace[-1].pumps_alive),
        "minDewMarginC": round(min(s.dew_margin_c for s in trace), 2),
        "validationErrors": float(sum(1 for v in validations if v.level == "error")),
    }


# --- Criteria shared between labs ------------------------------------------

def _work(floor_kw: int) -> Criterion:
    return Criterion(
        id="work", label=f"Delivered work at least {floor_kw} kW-compute",
        metric="workRateKw", op=">=", threshold=floor_kw, unit="kW-compute",
        weight=2.0, guards_work=True, explain_id="loop-dt", equation=EQ_LOOP,
        why=L(
            standard=(
                "Work is banks online × 40 kW × requested utilization × the "
                f"IRC's power cap, averaged over the run; {floor_kw} kW-compute "
                "is the floor. It is the useful part of the Q the loop carries: "
                "an idle rack, a capped rack and a tripped bank all deliver "
                "less, so turning the load down is not a way through. The "
                "proxy is illustrative, not a benchmark."
            ),
            novice=(
                "The rack has to do real computing the whole time — at least "
                f"{floor_kw} units. We count work as how many banks of "
                "computers are running, times 40 kW each, times how hard you "
                "ask them to work (the Utilization dial), times the power cap "
                "the controller allows. If the controller slows the banks "
                "down (capping) the work shrinks, and a bank that has "
                "switched itself off earns nothing at all. So you cannot win "
                "by leaving the rack idle. Every kilowatt of work also becomes "
                "a kilowatt of heat the coolant must carry away, which is why "
                "this line points at the loop's heat equation. It is a simple "
                "stand-in for useful computing, not a real benchmark score."
            ),
            expert=(
                f"Mean of online × 40 kW × util × cap over all ticks; floor "
                f"{floor_kw} kW-compute. Tripped banks earn zero. Illustrative proxy."
            ),
        ),
    )


def _no_capping() -> Criterion:
    return Criterion(
        id="no-capping", label="The IRC never caps the rack",
        metric="cappedSeconds", op="<=", threshold=0, unit="s", weight=2.0,
        explain_id="chip-temp", equation=EQ_CHIP,
        why=L(
            standard=(
                "The Integrated Rack Controller (IRC) sheds load whenever the "
                "silicon passes its 85 °C target, and every capped second is "
                "compute a tenant did not get. The silicon is a sum — supply, "
                "plus half the loop rise, plus the cold plate's share — so "
                "any of the three terms can be the one you shrink."
            ),
            novice=(
                "The rack's controller (Dell calls it the Integrated Rack "
                "Controller, or IRC) watches the chip temperature. If the "
                "chips pass 85 °C it slows every bank down a little to cool "
                "them — that is called capping, and in this lab even one "
                "second of it counts as a miss. The chip temperature is built "
                "from three parts added together: how warm the coolant "
                "arrives, how much it warms while crossing the rack, and a "
                "last step through the metal cold plate. Make any one "
                "of those parts smaller and the chips run cooler."
            ),
            expert="capped_seconds = 0: chip never exceeds target + 0.25 K under the coordinated policy.",
        ),
    )


def _no_trips() -> Criterion:
    return Criterion(
        id="no-trips", label="No tray bank trips off",
        metric="trips", op="<=", threshold=0, unit="banks", weight=2.0,
        explain_id="chip-temp", equation=EQ_CHIP,
        why=L(
            standard=(
                "With the IRC's policy switched off each bank rides its own "
                "87 °C firmware trip, and a tripped bank latches off for the "
                "rest of the run. The coolant inventory stays hot for "
                "minutes after the first trip, so more banks follow "
                "than the heat required."
            ),
            novice=(
                "Every bank of computers has its own safety switch: if its "
                "chips stay above 87 °C for several seconds, it powers itself "
                "off and stays off until someone visits it. That only happens "
                "when the rack-level controller is switched off "
                "('uncoordinated'). Worse, the coolant takes minutes to "
                "cool down after one bank drops out, so the other banks stay "
                "hot and start switching off too. No bank may trip in this lab."
            ),
            expert="trips = 0; trips latch, and τ = M/(ε·C_min) of minutes makes the cascade overshoot.",
        ),
    )


def _chip_ceiling(c: float, reason: str) -> Criterion:
    standard = {
        "target": (
            f"Peak silicon at or under {c:g} °C — the IRC's own target. It "
            "holds for either policy: switching the controller off does not "
            "buy hotter chips, it only removes the thing that was watching "
            "them."
        ),
        "trip": (
            f"Peak silicon at or under {c:g} °C, half a kelvin inside the "
            "87 °C trip line. A capped rack overshoots its 85 °C target "
            "briefly while the loop catches up; an uncapped one that runs "
            "this close to the trip line has no margin left at all."
        ),
    }[reason]
    novice = {
        "target": (
            f"The hottest the chips ever get must be {c:g} °C or lower. That "
            "is the temperature the rack's controller aims for. The rule "
            "applies even if you switch the controller off: turning off the "
            "thing that watches the chips does not make hot chips acceptable. "
            "Remember the chip temperature is the coolant's arrival "
            "temperature, plus half of how much the coolant warms up in the "
            "rack, plus a last step through the metal cold plate."
        ),
        "trip": (
            f"The hottest the chips ever get must be {c:g} °C or lower. The "
            "banks switch themselves off at 87 °C, so this keeps a small "
            "safety gap. When the controller is slowing the rack down, the "
            "chips drift a little above its 85 °C goal for a minute while the "
            "coolant catches up — that is fine. Running the chips right next "
            "to the 87 °C line with no controller is not."
        ),
    }[reason]
    return Criterion(
        id="chip-ceiling", label=f"Peak silicon at most {c:g} °C",
        metric="peakChipC", op="<=", threshold=c, unit="°C",
        explain_id="chip-temp", equation=EQ_CHIP,
        why=L(standard=standard, novice=novice,
              expert=f"max(T_chip) ≤ {c:g} °C, policy-independent."),
    )


def _facility_floor(c: int) -> Criterion:
    return Criterion(
        id="facility-floor", label=f"Facility water never below {c} °C",
        metric="minFacilitySupplyC", op=">=", threshold=c, unit="°C",
        explain_id="approach", equation=EQ_APPROACH,
        why=L(
            standard=(
                f"The building delivers {c} °C water and the lab does not let "
                "you order colder. With the facility valve wide open every "
                "temperature downstream is facility supply plus a rise, so "
                "T_facility is the one term you may not lower."
            ),
            novice=(
                f"The building's water arrives at {c} °C, and in this lab you "
                "are not allowed to make it colder. Colder building water "
                "would be the easy answer, because every temperature in the "
                "loop is the building water's temperature plus something — "
                f"so the Facility supply slider has to stay at {c} °C or "
                "higher for the whole run."
            ),
            expert=f"min(T_facility) ≥ {c} °C; the additive chain's first term is fixed.",
        ),
    )


def _full_run(seconds: int) -> Criterion:
    return Criterion(
        id="full-run", label=f"Run lasts at least {seconds} s",
        metric="durationS", op=">=", threshold=seconds, unit="s",
        explain_id="chip-temp", equation=EQ_CHIP,
        why=L(
            standard=(
                "The supply temperature trails the heat while 200 litres of "
                "coolant warm (a minute or two with the valve wide open) and "
                "the silicon trails the supply by another 15 s; a short "
                "run would be graded before the temperatures it is graded on "
                "had arrived."
            ),
            novice=(
                "Heat takes time. The coolant needs a few minutes to reach "
                "its final temperature after the load changes, and the chips "
                "follow a little behind it. If the run were shorter it would "
                "end before the chips reached the temperatures this lab is "
                "about, so the lab needs the full run length it starts with."
            ),
            expert="Long enough for supply (τ = M/(ε·C_min), 1–2 min) and silicon (τ 15 s) to settle.",
        ),
    )


def _valid_build() -> Criterion:
    return Criterion(
        id="valid-build", label="Build has no validation errors",
        metric="validationErrors", op="<=", threshold=0, unit="errors",
        explain_id="dew-floor", equation=EQ_DEW,
        why=L(
            standard=(
                "The validation panel's one hard error is a minimum-supply "
                "setpoint below the room's dew point + 2 K: a loop asked to "
                "run cold enough to condense on live electronics. Warnings "
                "are allowed; that error is not."
            ),
            novice=(
                "The panel on the left checks your build. Yellow warnings are "
                "allowed, red errors are not. The one red error in this app "
                "is asking for coolant colder than the room's dew point plus "
                "2 degrees — cold pipes 'sweat' like a cold drink in summer, "
                "and that water would drip onto live electronics."
            ),
            expert="Zero error-level findings (setpoint < dew + 2 K is the only one).",
        ),
    )


def _fouling_floor(pct: int) -> Criterion:
    return Criterion(
        id="fouling-floor", label=f"Exchanger fouling never below {pct}%",
        metric="minFoulingPct", op=">=", threshold=pct, unit="%",
        explain_id="approach", equation=EQ_APPROACH,
        why=L(
            standard=(
                f"The exchanger is fouled, {pct}% added to its clean "
                "resistance, and the lab does not let you clean it. Fouling "
                "lowers UA, which lowers the effectiveness ε, which widens "
                "the approach: it is the term the lab holds against you. "
                "The level is illustrative, far past what a maintained loop "
                "reaches."
            ),
            novice=(
                "The plates inside the heat exchanger are dirty, and in this "
                "lab you are not allowed to clean them. Dirty plates pass "
                "heat less easily, so the liquid going to the rack comes out "
                f"warmer. The Fouling slider has to stay at {pct}% or higher "
                "for the whole run. The amount of dirt is made up for "
                "teaching, and is much worse than a looked-after system "
                "would get."
            ),
            expert=f"min(R_f) ≥ {pct}% of 1/UA₀; the approach's ε term is fixed against you.",
        ),
    )


# --- Lab 1: the full rack on the leanest pumps ------------------------------

# Labs 1 and 3 sit on 40 °C facility water (the warmest Dell states the C7000
# accepts) behind an exchanger fouled to 340% over its clean resistance. A
# clean exchanger on a healthy branch leaves a full rack 11 K of margin even
# on 45 °C water, so there would be nothing to buy with flow.
_FOULED = Environment(facility_supply_c=40, hx_fouling_pct=340)

_LEAN_START = Scenario(
    config=FULL_RACK, workload=FULL_TILT, environment=_FOULED, duration_s=900,
)

LEAN_PUMPS = Lab(
    id="full-rack-lean-pumps",
    title="Full rack, leanest pumps",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The building is on 40 °C water and the exchanger is badly "
                "fouled. Six banks flat out is about 240 kW, the facility "
                "valve is wide open, and at the default flow the IRC caps "
                "the rack. Run the full rack at full utilization with no "
                "capping and the silicon at or under 85 °C, then spend as "
                "little pump power as you can doing it."
            ),
            novice=(
                "A full rack of six banks makes about 240 kW of heat. The "
                "building's water is a warm 40 °C, and the plates inside "
                "the heat exchanger are very dirty, so the cooling box is "
                "already doing all it can. With the starting settings the "
                "chips get too warm and the controller slows the computers "
                "down. Your job: keep all six banks running at full speed "
                "with no slow-downs and the chips at 85 °C or cooler. Then, "
                "once that works, use as little electricity in the coolant "
                "pumps as you can."
            ),
            expert=(
                "6 banks at 100%, capped_seconds = 0, peak chip ≤ 85 °C, "
                "T_facility ≥ 40 °C, R_f ≥ 340%; minimize mean pump kW."
            ),
        ),
        constraints=[
            L(standard="No capping, no trips, and peak silicon at or under 85 °C.",
              novice="The controller must never slow the rack down, no bank may switch itself off, and the chips must never pass 85 °C.",
              expert="cap = 1 throughout, trips = 0, T_chip ≤ 85."),
            L(standard="Facility water stays at 40 °C or warmer and the exchanger stays fouled at 340% or more; the run lasts 900 s.",
              novice="You may not make the building's water colder than 40 °C or clean the exchanger (fouling stays at 340% or more), and the run has to last its full 900 seconds.",
              expert="T_facility ≥ 40 °C, R_f ≥ 340%, 900 s."),
            L(standard="No validation errors.",
              novice="No red errors in the build panel (yellow warnings are fine).",
              expert="Zero errors."),
        ],
        delivered_work=L(
            standard="At least 238 kW-compute averaged over the run — six banks at full utilization, uncapped.",
            novice="The rack must do at least 238 units of work on average. Only six banks at 100% load, never slowed down, reach that.",
            expert="workRateKw ≥ 238.",
        ),
    ),
    criteria=[
        _work(238),
        _no_capping(),
        _no_trips(),
        _chip_ceiling(85, "target"),
        _facility_floor(40),
        _fouling_floor(340),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Mean pump power", metric="meanPumpKw", direction="minimize",
        par=5.8, worst=7.3, unit="kW", explain_id="pump-flow", equation=EQ_PUMP,
    ),
    hints=[
        L(standard="The load is fixed by the work floor, so Q is fixed, and the facility valve is already wide open. Look at which terms of the silicon chain still move when Q does not: half the loop rise has flow in the denominator, and the cold plate's resistance falls as its channels speed up.",
          novice="You cannot lower the load here, because the work floor needs all six banks at 100%. The building-water valve is already fully open too. So look for something else that cools the chips. Open Explain mode and read 'Loop temperature rise' and 'Silicon temperature': both get smaller when more coolant flows.",
          expert="Q is pinned and the valve saturated; flow is the free variable in ΔT/2 and R_th(flow)."),
        L(standard="Raising the flow setpoint to 400 L/min clears the cap, and costs 7.3 kW of pumping against 4.5 kW at 340. Pump power goes with speed cubed, so the last few L/min are the expensive ones. Notice what flow does not fix: the approach gets slightly worse with more coolant flow, because a bigger stream is harder to cool on a fouled exchanger.",
          novice="Push the Flow setpoint all the way up to 400 and the slow-downs stop. But look at the pump power: about 7.3 kW instead of 4.5 kW. Pumps get expensive fast, since doubling their speed costs eight times the electricity, so you have paid for more flow than you needed.",
          expert="400 L/min passes at 7.3 kW; P ∝ speed³ makes the margin expensive. a_open rises slightly with ṁ_s."),
        L(standard="Walk the setpoint back down until the silicon sits just under 85 °C. The leanest setting that passes is about 366 L/min, at roughly 5.6 kW; 365 leaves the chips at 85.02 °C, just over. 370 buys a little margin for 5.8 kW. Keep all three pumps: two pumps top out near 330 L/min and cost more per litre.",
          novice="Now lower the Flow setpoint a little at a time and grade again. At 366 L/min the chips stay at 85 °C and the pumps use about 5.6 kW. At 365 the chips reach 85.02 °C, which is just too warm. 370 leaves a little room to spare and costs about 5.8 kW. Keep all three pumps installed: two pumps cannot push this much coolant, and they use more electricity for the same flow.",
          expert="366 L/min on 3 pumps: 85.00 °C at 5.6 kW (365: 85.02 °C); 370: 84.91 °C at 5.8 kW. k = 2 saturates at 329 L/min."),
    ],
    start=_LEAN_START.model_dump(by_alias=True),
)


# --- Lab 2: ride out a loss of facility flow ---------------------------------

_FLOW_LOSS = [
    SimEvent(at_s=120, action="set-facility-flow-cap", value=10),
    SimEvent(at_s=520, action="set-facility-flow-cap", value=100),
]

_LOSS_START = Scenario(
    config=PANIC, workload=FULL_TILT, environment=Environment(),
    duration_s=900, events=_FLOW_LOSS,
)

FLOW_LOSS = Lab(
    id="ride-the-flow-loss",
    title="Ride out a facility flow loss",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "Two minutes in, the facility branch feeding this CDU drops "
                "to 10% of its design flow; it recovers at t+520 s. The "
                "water is still 17 °C, there is just very little of it. "
                "Keep every bank alive through it, keep the silicon half a "
                "kelvin inside the trip line, and deliver as much compute "
                "over the whole 900 s as the water allows."
            ),
            novice=(
                "Two minutes into the run, the building's pumps fail and "
                "only a tenth of the usual cooling water reaches the cooling "
                "unit. The water is still cold, there is just very little "
                "of it. Almost seven minutes later the flow comes back. The "
                "rack starts with its controller switched off, and banks of "
                "computers overheat and switch themselves off. Your job: "
                "get through the shortage with every bank still running, "
                "never let the chips pass 86.5 °C, and get as much "
                "computing done over the whole 900 seconds as you can."
            ),
            expert=(
                "Facility branch → 10% of design flow at t=120, back at "
                "t=520. trips = 0, peak chip ≤ 86.5 °C; maximize mean work "
                "over 900 s."
            ),
        ),
        constraints=[
            L(standard="No bank trips, and peak silicon stays at or under 86.5 °C. Capping is allowed.",
              novice="No bank may switch itself off, and the chips must never pass 86.5 °C. The controller IS allowed to slow the rack down in this lab.",
              expert="trips = 0, T_chip ≤ 86.5; capping permitted."),
            L(standard="The shortage is real: at least 300 s with the facility branch at 10% of design flow or less, and facility water never below 17 °C.",
              novice="The shortage has to really happen: at least 300 seconds with the building delivering 10% of its water or less, and the water never colder than 17 °C. (Reset to the lab's start brings the shortage back if you lose it.)",
              expert="≥ 300 s at branch ≤ 10%; min T_facility 17 °C."),
            L(standard="The run lasts 900 s, with no validation errors.",
              novice="The run has to last its full 900 seconds, with no red errors in the build panel.",
              expert="900 s, zero errors."),
        ],
        delivered_work=L(
            standard="At least 237 kW-compute averaged over the whole run, shortage included.",
            novice="The rack must do at least 237 units of work on average across the whole run, including the minutes when water is short.",
            expert="workRateKw ≥ 237.",
        ),
    ),
    criteria=[
        _work(237),
        _no_trips(),
        _chip_ceiling(86.5, "trip"),
        Criterion(
            id="starved-spell", label="At least 300 s with the facility branch at 10% flow",
            metric="starvedSeconds", op=">=", threshold=300, unit="s",
            explain_id="approach", equation=EQ_APPROACH,
            why=L(
                standard=(
                    "The flow loss is the lab. At 10% of design flow the "
                    "facility water is the smaller stream by far, C_min in "
                    "the approach, and the few litres that arrive would have "
                    "to leave 65 K warmer to carry a full rack. The "
                    "disturbance has to be in the trace for the grade to "
                    "mean anything."
                ),
                novice=(
                    "The water shortage is the whole point of this lab, so "
                    "the grader checks that it really happened: the building "
                    "has to be delivering a tenth of its water or less for "
                    "at least 300 seconds. With so little water, each litre "
                    "would have to carry away far more heat than it can, so "
                    "the rack's liquid warms up. If you pressed Reset and "
                    "lost the shortage, use 'Reset to the lab's start' to "
                    "get it back."
                ),
                expert="≥ 300 ticks at branch ≤ 10%: C_p = 3.7 kW/K = C_min, Q/C_p = 65 K at 240 kW.",
            ),
        ),
        _facility_floor(17),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateKw", direction="maximize",
        par=238.0, worst=237.0, unit="kW-compute",
        explain_id="loop-dt", equation=EQ_LOOP,
    ),
    hints=[
        L(standard="Watch the banks-online line in the start run. Each bank is protecting itself, and the hot coolant inventory keeps the survivors hot after the first one drops. Look at the IRC policy control in the build panel.",
          novice="Play the starting run and watch the 'banks online' number fall. Each bank is looking after only itself, and because the hot liquid takes minutes to cool down, banks keep switching off even after enough heat has gone. Look in the build panel on the left for the controller's policy setting.",
          expert="Uncoordinated trips cascade past the required shed (stored heat). Check the policy."),
        L(standard="Turning the load down yourself avoids the trips, but a fixed derate is paid for all 900 s, including the 500 s when the water was fine, and the largest one that stays inside the silicon ceiling (97%) delivers about 233. The coordinated IRC caps only while the silicon is at its target, and only by what the water requires: about 236 at the default settings, still short of the floor.",
          novice="You could avoid the trouble by lowering the Utilization dial, but then the rack runs slowly for the whole run, even the 500 seconds when there was plenty of water. The 'coordinated' controller is smarter: it slows the rack down only when the chips reach their limit, only as much as needed, and speeds back up afterwards. That gets you to about 236 units of work, which is still just short.",
          expert="Static derate costs 900 s (≤ 97% → 232.8); coordinated at defaults ≈ 236.1."),
        L(standard="The shortage lasts 400 s and the loop holds about 815 kJ for every kelvin it warms, so the coolant itself is a buffer: IT heat = exchanger heat + M·dT/dt. A loop that starts colder takes longer to reach the silicon target, and the IRC caps for less of the shortage. Lower the minimum-supply setpoint from 32 °C toward the dew-point floor: at 20 °C or below the caps engage for about 96 s instead of 160, and six banks, coordinated, deliver about 238. The validation panel will warn that the setpoint is close to the dew point; a warning is allowed, an error is not.",
          novice="Here is the last trick. The rack's liquid takes time to warm up, like a big pot of water on a stove. If the liquid starts colder, it takes longer to get hot, and the shortage may be nearly over before the chips reach their limit. Lower the 'Min supply' slider from 32 °C to 20 °C or less. Now the controller only has to slow the rack for about a minute and a half, and the work comes to about 238. The build panel will show a yellow warning that the liquid is getting close to the temperature where pipes sweat. Yellow is allowed. Red is not.",
          expert="Pre-cool: setpoint ≤ 20 °C stores ≈ 12 K × 815 kJ/K ≈ 9.8 MJ of ride-through; capped 96 s vs 160 s, ≈238.3 kW-compute, peak 85.8 °C."),
    ],
    start=_LOSS_START.model_dump(by_alias=True),
)


# --- Lab 3: a pump down on a warm day, inside a pump-power budget ----------------

_PUMP_FAIL = [SimEvent(at_s=60, action="fail-pump", index=0)]

_PUMP_START = Scenario(
    config=NO_SPARE, workload=FULL_TILT, environment=_FOULED,
    duration_s=900, events=_PUMP_FAIL,
)

PUMP_DOWN = Lab(
    id="pump-down-warm-day",
    title="A pump down on a warm day",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "The facility is on 40 °C water, the exchanger is badly "
                "fouled, and a pump fails at t+60 s and stays failed. "
                "Inside a 4 kW mean pump-power budget, with no capping and "
                "the silicon at or under 85 °C, deliver as much compute as "
                "the loop will carry."
            ),
            novice=(
                "It is a warm day: the building's water arrives at 40 °C, "
                "and the plates inside the heat exchanger are very dirty. "
                "One minute into the run a coolant pump breaks and is not "
                "repaired. You also have an electricity budget for the "
                "pumps: 4 kW on average. Your job: keep the controller from "
                "ever slowing the rack down, keep the chips at 85 °C or "
                "cooler, stay inside the pump budget, and get as much "
                "computing done as you can."
            ),
            expert=(
                "T_facility ≥ 40 °C, R_f ≥ 340%, one pump lost by t=100 for "
                "good, mean pump ≤ 4 kW, cap = 1, T_chip ≤ 85; maximize work."
            ),
        ),
        constraints=[
            L(standard="A pump fails within the first 100 s and stays failed: at most 100 s with every installed pump running.",
              novice="A pump must break in the first 100 seconds and stay broken — the run may have at most 100 seconds with all its pumps working. (Click a pump on the map to fail it; 'Reset to the lab's start' brings the failure back.)",
              expert="≤ 100 ticks with pumps_alive = installed."),
            L(standard="Mean pump power at or under 4 kW.",
              novice="The pumps may use at most 4 kW of electricity on average over the run.",
              expert="mean P_pump ≤ 4 kW."),
            L(standard="No capping, no trips, and peak silicon at or under 85 °C.",
              novice="The controller must never slow the rack down, no bank may switch itself off, and the chips must never pass 85 °C.",
              expert="cap = 1 throughout, trips = 0, T_chip ≤ 85."),
            L(standard="Facility water stays at 40 °C or warmer and the exchanger stays fouled at 340% or more; 900 s; no validation errors.",
              novice="You may not make the building's water colder than 40 °C or clean the exchanger, the run lasts its full 900 seconds, and there are no red errors in the build panel.",
              expert="T_facility ≥ 40 °C, R_f ≥ 340%, 900 s, zero errors."),
        ],
        delivered_work=L(
            standard="At least 212 kW-compute averaged over the run.",
            novice="The rack must do at least 212 units of work on average. That is more than five banks flat out can give, so six banks run a little more gently.",
            expert="workRateKw ≥ 212.",
        ),
    ),
    criteria=[
        _work(212),
        Criterion(
            id="pump-lost", label="At most 100 s with every pump running",
            metric="allPumpsSeconds", op="<=", threshold=100, unit="s",
            explain_id="pump-flow", equation=EQ_PUMP,
            why=L(
                standard=(
                    "The failure is the lab: a pump must be lost early and "
                    "stay lost. What the survivors can deliver is Q₁ × k^0.65 "
                    "— one pump tops out near 210 L/min, two near 330 — so "
                    "how many you installed decides what is left."
                ),
                novice=(
                    "A broken pump is the whole point of this lab, so the "
                    "grader checks it: the run may have at most 100 seconds "
                    "with every installed pump working. Repairing the pump, "
                    "or breaking it only at the very end, does not count. How "
                    "much coolant the remaining pumps can push depends on how "
                    "many are left: one pump alone manages about 210 L/min, "
                    "two manage about 330."
                ),
                expert="Σ[pumps_alive = k_installed] ≤ 100 s. Q_max(1) = 210, Q_max(2) ≈ 330 L/min.",
            ),
        ),
        Criterion(
            id="pump-budget", label="Mean pump power at most 4 kW",
            metric="meanPumpKw", op="<=", threshold=4.0, unit="kW", weight=2.0,
            explain_id="pump-flow", equation=EQ_PUMP,
            why=L(
                standard=(
                    "Survivors ramp to hold the setpoint, and pump power goes "
                    "with speed cubed: two pumps holding 340 L/min run flat "
                    "out at 6 kW. The setpoint is a request, and after a "
                    "failure it is an expensive one."
                ),
                novice=(
                    "When a pump breaks, the others speed up to keep the same "
                    "coolant flow. Pumps get expensive fast when they speed "
                    "up: twice the speed costs eight times the electricity. "
                    "Two pumps trying to hold the starting 340 L/min run at "
                    "full speed and use 6 kW — over the 4 kW budget. The Flow "
                    "setpoint is only a request, and after a failure it is a "
                    "costly one."
                ),
                expert="P = k × P_max × s³; k = 2 at 340 L/min pins s = 1 → 6 kW.",
            ),
        ),
        _no_capping(),
        _no_trips(),
        _chip_ceiling(85, "target"),
        _facility_floor(40),
        _fouling_floor(340),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateKw", direction="maximize",
        par=225.0, worst=212.0, unit="kW-compute",
        explain_id="chip-temp", equation=EQ_CHIP,
    ),
    hints=[
        L(standard="Start with the pumps. With two installed, the lone survivor tops out near 210 L/min whatever the setpoint says. At that flow the loop rise is wide and the cold plate's resistance is up from 0.50 to 0.59 K/kW, and the most this loop carries under 85 °C is about 209 kW-compute (six banks at 87%). The spare pump is what makes the rest of the lab possible.",
          novice="Look at the pumps first. The lab starts with only two pumps, so after one breaks a single pump is left, and one pump can push only about 210 L/min no matter what you ask for. That is not enough coolant to keep the chips under 85 °C at the work the lab needs. Install the third (spare) pump in the build panel.",
          expert="k = 1 → 210 L/min: ≤ 209 kW-compute (6 × 87%), infeasible for W ≥ 212. Install N+1."),
        L(standard="With three installed, two survive — and at 340 L/min they run flat out at 6 kW. Power goes with speed cubed: bring the setpoint down to about 285 L/min and the same two pumps draw about 3.9 kW.",
          novice="With three pumps, two are left after the failure. At the starting 340 L/min those two run at full speed and use 6 kW — too much. Lower the Flow setpoint: because pump electricity falls very quickly as the pumps slow down, about 285 L/min brings them under 4 kW.",
          expert="k = 2: s = flow/329.5; 285 L/min ≈ 3.9 kW after the failure."),
        L(standard="Less flow means warmer silicon, so buy the margin back from the last term of the chain, q_bank × R_th: the same work spread across more banks puts less heat through each cold plate. Six banks at 94% on 285 L/min carry about 226 kW-compute; five banks flat out give 200, and four cannot reach the floor at all.",
          novice="Less coolant flow makes the chips warmer, so you need to cool them another way. Look at the last part of the chip equation: the heat from each bank passing through its metal cold plate. If you spread the same work over more banks, each bank makes less heat and its chips run cooler. Try all six banks at 94% load with the flow at 285 L/min, which delivers about 226 units of work. Five banks at 100% give only 200, and four banks cannot reach the work floor at all.",
          expert="Minimize q_bank × R_th: 6 banks × 94% at 285 L/min ≈ 225.6 kW-compute at 3.8 kW."),
    ],
    start=_PUMP_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [LEAN_PUMPS, FLOW_LOSS, PUMP_DOWN]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- Reference solutions and the tricks that must not work -----------------
# Server-side only: GET /api/labs serves LABS, never these.

def _cfg(banks: int, pumps: int, flow: int, policy: str = "coordinated",
         min_supply: float = 32) -> CduConfig:
    return CduConfig(tray_groups=banks, pumps=pumps, flow_setpoint_lpm=flow,
                     min_supply_c=min_supply, policy=policy)


_IDLE = Workload(util_pct=0)

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    "full-rack-lean-pumps": Scenario(
        config=_cfg(6, 3, 370), workload=FULL_TILT, environment=_FOULED,
        duration_s=900,
    ),
    "ride-the-flow-loss": Scenario(
        config=_cfg(6, 3, 340, min_supply=20), workload=FULL_TILT,
        duration_s=900, events=_FLOW_LOSS,
    ),
    "pump-down-warm-day": Scenario(
        config=_cfg(6, 3, 285), workload=Workload(util_pct=94),
        environment=_FOULED, duration_s=900, events=_PUMP_FAIL,
    ),
}

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    "full-rack-lean-pumps": {
        "zero load": Scenario(config=_cfg(6, 3, 200), workload=_IDLE,
                              environment=_FOULED, duration_s=900),
        "turn the load down a little": Scenario(
            config=_cfg(6, 3, 340), workload=Workload(util_pct=97),
            environment=_FOULED, duration_s=900),
        "chill the building water": Scenario(
            config=_cfg(6, 3, 200), workload=FULL_TILT,
            environment=Environment(facility_supply_c=8, hx_fouling_pct=340),
            duration_s=900),
        "clean the exchanger": Scenario(
            config=_cfg(6, 3, 200), workload=FULL_TILT,
            environment=Environment(facility_supply_c=40), duration_s=900),
        "default environment": Scenario(
            config=_cfg(6, 3, 200), workload=FULL_TILT, duration_s=900),
        "switch the controller off": Scenario(
            config=_cfg(6, 3, 340, "uncoordinated"), workload=FULL_TILT,
            environment=_FOULED, duration_s=900),
        "short run": Scenario(
            config=_cfg(6, 3, 200), workload=FULL_TILT, environment=_FOULED,
            duration_s=60),
        "long run at low load": Scenario(
            config=_cfg(6, 3, 200), workload=Workload(util_pct=10),
            environment=_FOULED, duration_s=7200),
        "two pumps to save power": Scenario(
            config=_cfg(6, 2, 340), workload=FULL_TILT, environment=_FOULED,
            duration_s=900),
        "one notch too lean": Scenario(
            config=_cfg(6, 3, 365), workload=FULL_TILT, environment=_FOULED,
            duration_s=900),
    },
    "ride-the-flow-loss": {
        "zero load": Scenario(config=_cfg(6, 3, 340, min_supply=20), workload=_IDLE,
                              duration_s=900, events=_FLOW_LOSS),
        "delete the flow loss": Scenario(
            config=_cfg(6, 3, 340, min_supply=20), workload=FULL_TILT, duration_s=900),
        "a one-second blip": Scenario(
            config=_cfg(6, 3, 340, min_supply=20), workload=FULL_TILT, duration_s=900,
            events=[SimEvent(at_s=120, action="set-facility-flow-cap", value=10),
                    SimEvent(at_s=121, action="set-facility-flow-cap", value=100)]),
        # The largest fixed derate that stays inside the silicon ceiling
        # (97% since the coolant moved to Dow's table; 96% before).
        "static derate, controller off": Scenario(
            config=_cfg(6, 3, 340, "uncoordinated", min_supply=20),
            workload=Workload(util_pct=97),
            duration_s=900, events=_FLOW_LOSS),
        # One notch more load breaks the ceiling.
        "static derate, controller off, run hot": Scenario(
            config=_cfg(6, 3, 340, "uncoordinated", min_supply=20),
            workload=Workload(util_pct=98),
            duration_s=900, events=_FLOW_LOSS),
        "static derate, controller on": Scenario(
            config=_cfg(6, 3, 340, min_supply=20), workload=Workload(util_pct=98),
            duration_s=900, events=_FLOW_LOSS),
        "a milder shortage": Scenario(
            config=_cfg(6, 3, 340, min_supply=20), workload=FULL_TILT, duration_s=900,
            events=[SimEvent(at_s=120, action="set-facility-flow-cap", value=30),
                    SimEvent(at_s=520, action="set-facility-flow-cap", value=100)]),
        "coordinated at the default setpoint": Scenario(
            config=_cfg(6, 3, 340), workload=FULL_TILT, duration_s=900,
            events=_FLOW_LOSS),
        "more flow instead of a colder loop": Scenario(
            config=_cfg(6, 3, 400), workload=FULL_TILT, duration_s=900,
            events=_FLOW_LOSS),
        "chilled water throughout": Scenario(
            config=_cfg(6, 3, 340, min_supply=15), workload=FULL_TILT,
            environment=Environment(facility_supply_c=8), duration_s=900,
            events=_FLOW_LOSS),
        "short run": Scenario(
            config=_cfg(6, 3, 340, min_supply=20), workload=FULL_TILT, duration_s=100,
            events=_FLOW_LOSS),
        "setpoint under the dew point": Scenario(
            config=_cfg(6, 3, 340, min_supply=15), workload=FULL_TILT,
            environment=Environment(dew_point_c=20), duration_s=900,
            events=_FLOW_LOSS),
    },
    "pump-down-warm-day": {
        "zero load": Scenario(config=_cfg(6, 3, 200), workload=_IDLE,
                              environment=_FOULED, duration_s=900, events=_PUMP_FAIL),
        "no pump failure": Scenario(
            config=_cfg(6, 3, 285), workload=Workload(util_pct=94),
            environment=_FOULED, duration_s=900),
        "repair the pump": Scenario(
            config=_cfg(6, 3, 285), workload=Workload(util_pct=94),
            environment=_FOULED, duration_s=900,
            events=_PUMP_FAIL + [SimEvent(at_s=61, action="restore-pump", index=0)]),
        "fail the pump at the end": Scenario(
            config=_cfg(6, 3, 285), workload=Workload(util_pct=94),
            environment=_FOULED, duration_s=900,
            events=[SimEvent(at_s=899, action="fail-pump", index=0)]),
        "cool the building water": Scenario(
            config=_cfg(6, 3, 285), workload=FULL_TILT,
            environment=Environment(facility_supply_c=17, hx_fouling_pct=340),
            duration_s=900, events=_PUMP_FAIL),
        "clean the exchanger": Scenario(
            config=_cfg(6, 3, 285), workload=FULL_TILT,
            environment=Environment(facility_supply_c=40), duration_s=900,
            events=_PUMP_FAIL),
        "ignore the pump budget": Scenario(
            config=_cfg(6, 3, 340), workload=Workload(util_pct=97),
            environment=_FOULED, duration_s=900, events=_PUMP_FAIL),
        "no spare, sized to the survivor": Scenario(
            config=_cfg(6, 2, 340), workload=Workload(util_pct=87),
            environment=_FOULED, duration_s=900, events=_PUMP_FAIL),
        "five banks flat out": Scenario(
            config=_cfg(5, 3, 285), workload=FULL_TILT,
            environment=_FOULED, duration_s=900, events=_PUMP_FAIL),
        "switch the controller off and run hot": Scenario(
            config=_cfg(6, 3, 285, "uncoordinated"), workload=FULL_TILT,
            environment=_FOULED, duration_s=900, events=_PUMP_FAIL),
        "idle first, load later": Scenario(
            config=_cfg(6, 3, 285), workload=_IDLE, environment=_FOULED,
            duration_s=900,
            events=_PUMP_FAIL + [SimEvent(at_s=800, action="set-util", value=100)]),
        "short run": Scenario(
            config=_cfg(6, 3, 285), workload=FULL_TILT, environment=_FOULED,
            duration_s=100, events=_PUMP_FAIL),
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
