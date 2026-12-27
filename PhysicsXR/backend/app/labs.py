"""Graded labs for the PowerEdge XR rugged-edge simulator
(recipe: ``docs/LAB_PATTERN.md``; pilot: ``DellPowerEdgeR760Thermal``).

A guided scenario sets the dials and tells you what to watch. A lab states a
goal and leaves the dials to you: build a Scenario with the ordinary controls,
the engine runs it, and ``grade_scenario`` scores the trace.

Pure module, same rule as ``engine.py`` and ``validation.py``: no FastAPI, no
IO, no clock, no randomness (AST-checked in ``tests/test_labs.py``). ``main.py``
is the only caller that touches HTTP, so the static-hosting build grades in
the browser from the same code and the same data.

Three things here are this app's own; everything else is ``twinkit.labs``:

* ``measure()`` — turns one run into named numbers. The un-gameable one is
  ``workRateW``: CPU utilization × (1 − throttle loss) × TDP, plus accelerator
  utilization × cards × card TDP on every tick the cards are not throttling,
  averaged over the whole run (dark seconds count as zero). An idle, throttled
  or tripped sled delivers nothing, so it passes nothing. It is an
  illustrative proxy for useful compute, not a benchmark, and is labeled so.
* ``LABS`` — three labs of rising difficulty built from the engine's
  acceptance scenarios (the fouled filter in a heat wave, the brownout at
  load) with a twist each, every criterion citing the Explain entry
  (``presets.EXPLAINS``) and the equation it tests.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` — a scenario that passes each
  lab, and the cheap tricks that must not. They stay server-side: the API
  serves ``LABS`` only.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from . import siteair
from .constants import value as C
from .engine import simulate
from .leveling import L
from .models import (
    Environment,
    Scenario,
    SimEvent,
    SimState,
    Summary,
    Validation,
    Workload,
)
from .presets import (
    CELL_SITE, EQ_FAN_NETWORK, EQ_SITE_AIR, FULL, IDLE, XR7620_NO_GPU,
)
from .validation import validate

# The equations, exactly as the Explain entries display them.
EQ_CPU = "P_cpu = (P_idle + (TDP − P_idle) × util^1.4) × clamp"
EQ_ZONE = "T_out = T_in + Q / (ṁ × cp)"
EQ_FAN = "P_fan = N_alive × P_max × (rpm%)³ · CFM = f(rpm) × (1 − fouling)"
EQ_WALL = "P_wall = P_dc / η(load fraction)"
EQ_SAG = "I_input = P_wall / V_feed"

#: A tick counts as "in the sag" when the feed is at or below this % of nominal.
SAG_PCT = 65.0
#: A tick counts as "hot" when the ambient air is at or above this.
HOT_C = 45.0
#: The cell-site cabinet's feed breaker, in amps (illustrative). It is the
#: same number as one 800 W supply's input limit at 120 V — on purpose: a
#: bigger supply moves the supply's limit, never the site's.
BREAKER_A = 7.0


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
    accel_tdp = C("accel_sw_tdp")
    work = 0.0
    sag_work = 0.0
    sag_ticks = 0
    first_sag = -1
    sag_inlet = 999.0
    for s in trace:
        # Replay the workload dial exactly as the engine applied it.
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload
        tick = 0.0
        if s.powered_on:
            tick = (
                (wl.cpu_pct / 100.0)
                * (1.0 - s.perf_lost_pct / 100.0)
                * cfg.cpu_tdp_w
            )
            if not s.accel_throttling:
                tick += (
                    (wl.accel_pct / 100.0) * cfg.accels_single_wide * accel_tdp
                )
        work += tick
        if s.input_v_pct <= SAG_PCT:
            sag_ticks += 1
            sag_work += tick
            sag_inlet = min(sag_inlet, s.inlet_effective_c)
            if first_sag < 0:
                first_sag = s.t
    n = len(trace)
    on = [s for s in trace if s.powered_on]
    intact = (
        cfg.accels_single_wide >= 2 and cfg.io_card_w >= 100
        and cfg.dimms >= 8 and cfg.drives >= 2
    )
    return {
        "durationS": float(trace[-1].t),
        "workRateW": round(work / n, 1),
        "sagWorkRateW": round(sag_work / sag_ticks, 1) if sag_ticks else 0.0,
        "sagSeconds": float(sag_ticks),
        "firstSagS": float(first_sag),
        "minSagInletC": round(sag_inlet, 2) if sag_ticks else -99.0,
        "peakInputCurrentA": round(max(s.input_current_a for s in trace), 2),
        "peakCpuTempC": round(max(s.cpu_temp_c for s in trace), 2),
        "peakAccelTempC": round(max(s.accel_temp_c for s in trace), 2),
        "throttleSeconds": float(summary.throttle_seconds),
        "shutdown": 1.0 if summary.shutdown else 0.0,
        "meanWallW": round(sum(s.ac_power_w for s in trace) / n, 1),
        "meanFanW": round(sum(s.fan_power_w for s in trace) / n, 1),
        "meanPsuEfficiencyPct": round(
            100.0 * sum(s.psu_efficiency for s in on) / max(len(on), 1), 2
        ),
        "minInletC": round(min(s.inlet_effective_c for s in trace), 2),
        "hotSeconds": float(sum(1 for s in trace if s.inlet_effective_c >= HOT_C)),
        "minFoulingPct": round(min(s.fouling_pct for s in trace), 1),
        "buildIntact": 1.0 if intact else 0.0,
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
                f"Work is CPU utilization × (1 − throttle loss) × TDP, plus "
                f"accelerator utilization × cards × 75 W on every second the "
                f"cards are not throttling, averaged over the run; {floor_w} "
                "W-TDP is the floor. An idle, throttled or tripped sled "
                "delivers less, so turning the load down is not a way "
                "through. The proxy is illustrative, not a benchmark."
            ),
            novice=(
                f"The machine has to do real work the whole time — at least "
                f"{floor_w} units. We count work as how hard you ask the "
                "processor to run (the CPU dial) times how big it is (its "
                "TDP, the watts it is built for), plus how hard you ask the "
                "two accelerator cards to run (the accelerator dial) times "
                "their size (75 W each). If the processor slows itself down "
                "to stay cool (throttling), that time counts for less; while "
                "the cards are throttling, their share counts for nothing; "
                "and a machine that has switched off earns nothing at all. "
                "So you cannot win by leaving the machine idle. This is a "
                "simple stand-in for useful computing, not a real benchmark "
                "score."
            ),
            expert=(
                f"Mean over all ticks of util × (1 − clamp loss) × TDP + "
                f"accel util × n × 75 W (zero while accel clamps; dark ticks "
                f"zero); floor {floor_w} W-TDP. Illustrative proxy."
            ),
        ),
    )


def _no_throttle() -> Criterion:
    return Criterion(
        id="no-throttle", label="No throttling at any point",
        metric="throttleSeconds", op="<=", threshold=0, unit="s", weight=2.0,
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "The CPU clamps above 98 °C and the accelerator cards above "
                "92 °C, and they sit in separate air lanes behind the fan "
                "wall: the CPU and its DIMMs in one, the cards and the "
                "fronthaul NIC in the other. Each part's temperature is its "
                "own lane's air plus its own watts, so the part that "
                "throttles is cooled only by turning down the heat in its "
                "own lane."
            ),
            novice=(
                "When a chip gets too hot it protects itself by slowing "
                "down. That is called throttling. The processor does it "
                "above 98 °C and the accelerator cards above 92 °C. Here is "
                "the part people miss: behind the fans the air splits into "
                "two lanes. One lane cools the processor and the memory. The "
                "other cools the accelerator cards and the network card. "
                "Heat made in one lane never reaches the other, so look at "
                "which part is actually throttling (the event log says) and "
                "turn down the heat in that part's lane."
            ),
            expert=(
                "Clamp at 98 °C (CPU) / 92 °C (accel). Split lanes: CPU + "
                "DIMMs vs accel + NIC; Q is per lane."
            ),
        ),
    )


def _stays_up() -> Criterion:
    return Criterion(
        id="stays-up", label="Sled stays powered on",
        metric="shutdown", op="<=", threshold=0, unit="", weight=2.0,
        explain_id="brownout", equation=EQ_SAG,
        why=L(
            standard=(
                "Input current over the supply's limit for 3 seconds trips "
                "it, a feed below 60% of nominal drops it at once, and "
                "sustained critical temperature powers the sled off. A dark "
                "sled draws nothing and delivers nothing."
            ),
            novice=(
                "The machine must stay switched on for the whole run. It can "
                "switch itself off in three ways: by pulling more electrical "
                "current than its power supply allows for three seconds in a "
                "row, by losing so much feed voltage (below 60%) that the "
                "supply simply drops out, or by getting dangerously hot. A "
                "machine that is off uses no power, but it also does no "
                "work, so it cannot pass."
            ),
            expert="No input-overcurrent trip (3 s), no deep-sag dropout (<60%), no overtemp power-off.",
        ),
    )


def _build_intact() -> Criterion:
    return Criterion(
        id="build-intact", label="The cell-site build is intact",
        metric="buildIntact", op=">=", threshold=1, unit="",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "Every part removed is watts off Q — true, and not the "
                "lesson. The site still needs both accelerator cards, the "
                "100 W fronthaul NIC, all 8 DIMMs and at least 2 drives. The "
                "CPU tier, the power supplies and every workload dial are "
                "yours to change."
            ),
            novice=(
                "Pulling parts out does save power and heat, because every "
                "part adds some. But a cell site with no radio network card "
                "is not a cell site. So these must stay: both accelerator "
                "cards, the 100 W network card (the 'fronthaul NIC' that "
                "talks to the radios), all 8 memory modules, and at least 2 "
                "drives. You are free to change the processor size, the "
                "power supplies, and every workload dial."
            ),
            expert="accels ≥ 2, NIC ≥ 100 W, DIMMs ≥ 8, drives ≥ 2. De-population is out of scope.",
        ),
    )


def _valid_build() -> Criterion:
    return Criterion(
        id="valid-build", label="Build has no validation errors",
        metric="validationErrors", op="<=", threshold=0, unit="errors",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "The validation panel's errors are builds Dell does not "
                "offer: a CPU wattage the platform has no tier for, or the "
                "extended −20…65 °C envelope on a build that does not "
                "qualify for it. Warnings are allowed; errors are not."
            ),
            novice=(
                "The panel on the left checks your build against Dell's own "
                "rules, and red errors mean Dell does not sell that "
                "combination — for example a processor size this machine "
                "does not come with, or the special extra-wide temperature "
                "rating on a build that is not allowed to have it. Yellow "
                "warnings are fine; red errors are not."
            ),
            expert="Zero error-level findings (CPU tier, extended-envelope select-config rule).",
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
                "several; a short run would be graded before the "
                "temperatures and fan watts it is graded on had arrived."
            ),
            novice=(
                "Heat takes time. The chips warm up in about a minute, and "
                "the fans then spend several more minutes finding the speed "
                "that holds the temperature steady. If the run were shorter "
                "it would end before the machine reached the state this lab "
                "is about, so the lab needs the full run length it starts "
                "with."
            ),
            expert="Long enough for the silicon τ and the fan loop to settle.",
        ),
    )


def _hot_afternoon() -> Criterion:
    return Criterion(
        id="hot-afternoon", label="At least 600 s at 45 °C ambient or hotter",
        metric="hotSeconds", op=">=", threshold=600, unit="s",
        explain_id="zone-outlet", equation=EQ_ZONE,
        why=L(
            standard=(
                "The afternoon is the lab: 45 °C is inside the sled's "
                "−5…55 °C rating and far outside any data hall. Every "
                "temperature in the box is ambient plus a rise, so T_in is "
                "the one term you may not lower."
            ),
            novice=(
                "This lab is about a hot afternoon, so the outside air has "
                "to be 45 °C or hotter for at least 600 seconds of the run. "
                "The machine is rated for up to 55 °C, so this is allowed — "
                "just hard. Every part inside is as hot as the outside air "
                "plus whatever heat the part adds, so cooling the air would "
                "be the easy answer, and the lab does not allow it. Leave "
                "the afternoon heat step in place (or set the Ambient "
                "slider to 45 °C or more)."
            ),
            expert="≥ 600 ticks with T_in ≥ 45 °C; T_in is fixed by the site.",
        ),
    )


def _fouled() -> Criterion:
    return Criterion(
        id="fouled-filter", label="Filter fouling never below 40%",
        metric="minFoulingPct", op=">=", threshold=40, unit="%", weight=2.0,
        explain_id="fan-power", equation=EQ_FAN,
        why=L(
            standard=(
                "Nobody can reach the site today. Six months of heavy dust "
                "is 42% added resistance, so every rpm delivers 42% less "
                "air, and the fans pay for the difference at rpm³ until "
                "they pin at 100%. Changing the filter would fix it — and "
                "fails this line."
            ),
            novice=(
                "The dust filter has not been changed for six months at a "
                "very dusty site, and today nobody can drive out to change "
                "it. The dust blocks 42% of the air, so the fans must spin "
                "much faster to push the same air through — and fan power "
                "rises very steeply with speed (twice the speed costs eight "
                "times the power) until the fans are flat out. Clicking the "
                "filter to change it would be the easy fix, which is why it "
                "fails this line: the filter must stay at least 40% blocked "
                "for the whole run."
            ),
            expert="min fouling ≥ 40% (heavy × 6 months = 42%); no clean-filter.",
        ),
    )


def _sag_happens() -> Criterion:
    return Criterion(
        id="sag-happens", label="The feed sags to 65% or lower for at least 10 s",
        metric="sagSeconds", op=">=", threshold=10, unit="s", weight=2.0,
        explain_id="brownout", equation=EQ_SAG,
        why=L(
            standard=(
                "No brownout, no lab. At 65% of nominal the same wall watts "
                "need 1 ÷ 0.65 ≈ 1.54× the current, for ten seconds — long "
                "enough to outlast the 3-second trip delay."
            ),
            novice=(
                "This lab is about a brownout, so one has to happen: the "
                "feed voltage must drop to 65% of normal (or lower) for at "
                "least 10 seconds. When voltage drops, the machine pulls "
                "more current to get the same power — about one and a half "
                "times as much at 65%. Ten seconds is long enough that the "
                "power supply's three-second patience runs out. Use the "
                "brownout button, or keep the one the lab starts with."
            ),
            expert="≥ 10 ticks at V ≤ 65%: I × 1.54, beyond the 3 s trip delay.",
        ),
    )


def _sag_after(seconds: int) -> Criterion:
    return Criterion(
        id="sag-settled", label=f"The sag arrives at t+{seconds} s or later",
        metric="firstSagS", op=">=", threshold=seconds, unit="s",
        explain_id="fan-power", equation=EQ_FAN,
        why=L(
            standard=(
                "A sag at cold start meets fans still near their floor and "
                "chips that have not warmed up, so the wall draw it "
                "multiplies is smaller than the one the site really runs "
                f"at. The brownout has to land on the settled machine, "
                f"t+{seconds} s or later."
            ),
            novice=(
                "In the first minutes of a run the machine is still warming "
                "up and its fans are still slow, so it uses less power than "
                "it will later. A brownout that early would be an easier "
                "test than the real one. So the first brownout must come "
                f"at {seconds} seconds or later, when the fans have reached "
                "the speed the heat really needs. (If no brownout happens at "
                "all, this line fails too.)"
            ),
            expert=f"First V ≤ 65% tick at t ≥ {seconds} s: fan loop settled, P_fan at its real value.",
        ),
    )


def _sag_work(floor_w: int) -> Criterion:
    return Criterion(
        id="sag-work", label=f"At least {floor_w} W-TDP of work during the sag itself",
        metric="sagWorkRateW", op=">=", threshold=floor_w, unit="W-TDP",
        weight=2.0, guards_work=True, explain_id="brownout", equation=EQ_SAG,
        why=L(
            standard=(
                "Ride-through is a function of the load at the moment the "
                "sag arrives. Idling through the ten seconds and working "
                "the rest of the run would pass the average and miss the "
                f"point, so the sag seconds carry the same {floor_w} W-TDP "
                "floor on their own."
            ),
            novice=(
                "Whether a machine survives a brownout depends on how busy "
                "it is at that moment: an idle machine sails through. So it "
                "would be cheating to go quiet for the ten seconds of the "
                "brownout and work hard the rest of the time. This line "
                f"checks the work done during the brownout itself: it must "
                f"also be at least {floor_w} units."
            ),
            expert=f"Mean work over V ≤ 65% ticks ≥ {floor_w} W-TDP; no load-shedding through the sag.",
        ),
    )


def _breaker() -> Criterion:
    return Criterion(
        id="breaker", label="Peak input current 7 A or less",
        metric="peakInputCurrentA", op="<=", threshold=BREAKER_A, unit="A",
        weight=2.0, explain_id="brownout", equation=EQ_SAG,
        why=L(
            standard=(
                "The cabinet's feed breaker is 7 A (illustrative). At 65% of "
                "a 120 V feed that is 7 × 78 = 546 W at the wall while the "
                "sag lasts. A bigger or second supply raises the supply's "
                "own input limit and does nothing for the breaker upstream "
                "of it; only fewer wall watts during the sag does."
            ),
            novice=(
                "The cabinet this machine lives in has a 7-amp breaker on "
                "its power feed (an illustrative number). Current is power "
                "divided by voltage. In the brownout the voltage is only "
                "78 V (65% of 120 V), so 7 amps is just 546 watts at the "
                "wall. Buying a bigger power supply, or a second one, stops "
                "the supply from switching itself off — but the breaker is "
                "outside the machine and does not care. The only thing that "
                "lowers the current is drawing fewer watts while the "
                "voltage is down."
            ),
            expert="max I_input ≤ 7 A: P_wall ≤ 546 W at 78 V. PSU sizing moves the PSU limit, not the breaker.",
        ),
    )


def _cabinet_air(c: int) -> Criterion:
    return Criterion(
        id="cabinet-air", label=f"Ambient air never below {c} °C",
        metric="minInletC", op=">=", threshold=c, unit="°C",
        explain_id="fan-power", equation=EQ_FAN,
        why=L(
            standard=(
                f"The cabinet is {c} °C. Colder air would let the fans idle, "
                "and fan watts are wall watts — a cheaper brownout than the "
                "one this site gets."
            ),
            novice=(
                f"The air in this cabinet is {c} °C, and the Ambient slider "
                f"must stay at {c} °C or higher for the whole run. Colder "
                "air would let the fans slow down, and slow fans use less "
                "electricity, which would make the brownout easier than it "
                "really is at this site."
            ),
            expert=f"min T_in ≥ {c} °C; no buying P_fan back with ambient.",
        ),
    )


_KEEP_THE_BUILD = L(
    standard="Keep both accelerator cards, the 100 W fronthaul NIC, 8 DIMMs and 2 drives.",
    novice=(
        "Do not pull parts out to save power or heat: keep both accelerator "
        "cards, the 100 W network card, all 8 memory modules and at least 2 "
        "drives."
    ),
    expert="accels ≥ 2, NIC ≥ 100 W, DIMMs ≥ 8, drives ≥ 2.",
)


# --- The stage the labs share ------------------------------------------------

_DUSTY = Environment(inlet_c=38, dust="heavy", filter_months=6)
_HEAT_STEP = SimEvent(at_s=300, action="set-inlet", value=45)
_CABINET = Environment(inlet_c=30)


def _sag(at_s: int) -> SimEvent:
    return SimEvent(at_s=at_s, action="voltage-sag", value=65, seconds=10)


# --- Lab 1: six months of dust, one hot afternoon ---------------------------

_DUST_START = Scenario(
    config=CELL_SITE, workload=FULL, environment=_DUSTY,
    duration_s=900, events=[_HEAT_STEP],
)

DUST_AND_HEAT = Lab(
    id="dust-and-heat",
    title="Six months of dust, one hot afternoon",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The filter is six months fouled, the afternoon steps to "
                "45 °C, and nobody can reach the site. Deliver at least 290 "
                "W-TDP of work for the full 900 seconds without one second "
                "of throttling — then push the work as high as it will go."
            ),
            novice=(
                "A cell-site computer sits in a dusty cabinet. Its air "
                "filter should have been changed six months ago, and this "
                "afternoon the outside air climbs to 45 °C. Nobody can "
                "drive out to help. Your job: keep the machine doing real "
                "work (at least 290 units) for the whole 900 seconds, and "
                "never let any chip slow itself down to stay cool. You may "
                "not change the filter or cool the air. Once that works, "
                "see how much more work you can get."
            ),
            expert=(
                "Fouling ≥ 40%, ≥ 600 s at T_in ≥ 45 °C, work ≥ 290 W-TDP "
                "over 900 s, zero clamp; maximize work."
            ),
        ),
        constraints=[
            L(standard="At least 600 seconds at 45 °C ambient or hotter.",
              novice="The outside air must be 45 °C or hotter for at least 600 seconds: leave the afternoon heat step alone, or set the Ambient slider to 45 °C or more.",
              expert="≥ 600 s at T_in ≥ 45 °C."),
            L(standard="The filter stays at least 40% fouled for the whole run: no filter change.",
              novice="Do not change the filter, and do not pick a cleaner site: the filter must stay at least 40% blocked from start to finish.",
              expert="min fouling ≥ 40%."),
            L(standard="No throttling, no shutdown, no validation errors, full 900-second run.",
              novice="No chip may throttle (slow itself down), the machine may not switch off, the build panel may show no red errors, and the run must be the full 900 seconds it starts with.",
              expert="Zero clamp, no trip, zero errors, 900 s."),
            _KEEP_THE_BUILD,
        ],
        delivered_work=L(
            standard="At least 290 W-TDP of CPU plus accelerator work, averaged over the 900-second run.",
            novice="The processor and the two accelerator cards together must average at least 290 units of work over the fifteen-minute run — for example the 205 W processor flat out plus both 75 W cards at a little under 60%.",
            expert="workRateW ≥ 290 over 900 s.",
        ),
    ),
    criteria=[
        _work(290),
        _hot_afternoon(),
        _fouled(),
        _no_throttle(),
        _stays_up(),
        _build_intact(),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateW", direction="maximize",
        par=307, worst=290, unit="W-TDP", explain_id="zone-outlet",
        equation=EQ_ZONE,
    ),
    hints=[
        L(standard="Run the start as it is and read the event log: something throttles within the first minutes. Note which part it is.",
          novice="Press Run and grade once without changing anything, then read the event log under the picture. It tells you which chip started throttling. Is it the processor, or the accelerator cards?",
          expert="Read the log: which clamp engages?"),
        L(standard="It is the accelerators, not the CPU. Turning the CPU dial down costs work and changes nothing: the cards share an air lane with the 100 W NIC, and the CPU's heat never enters it.",
          novice="It is the accelerator cards that throttle, not the processor. The obvious move — turning the CPU dial down — loses work and does not help at all, because the processor sits in a different air lane. The cards share their lane with the 100 W network card, and only heat made in that lane reaches them.",
          expert="Accel clamp; split lanes. CPU util is irrelevant to lane B."),
        L(standard="Leave the CPU at 100% and bring the accelerator dial down until the cards hold under 92 °C with the fans pinned — about 68%. That is 205 + 102 = 307 W-TDP.",
          novice="Put the CPU dial back to 100% and lower only the accelerator dial. Around 68% the cards stay just under their 92 °C limit even with the fans flat out. That gives 205 units from the processor plus 102 from the cards: 307 in all.",
          expert="CPU 100%, accel ≈ 68%: T_accel < 92 °C at pinned rpm, 307 W-TDP."),
    ],
    start=_DUST_START.model_dump(by_alias=True),
)


# --- Lab 2: ride the sag on a 7 A breaker -----------------------------------

_SAG_START = Scenario(
    config=CELL_SITE, workload=FULL, environment=_CABINET,
    duration_s=600, events=[_sag(300)],
)

RIDE_THE_SAG = Lab(
    id="ride-the-sag",
    title="Ride the sag on a 7 A breaker",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "At t+300 s the feed sags to 65% for ten seconds. Stay up "
                "through it on the cabinet's 7 A breaker while delivering "
                "at least 315 W-TDP — during the sag too — then push the "
                "work as high as the breaker allows."
            ),
            novice=(
                "Five minutes into the run, the site's electricity sags: "
                "the voltage drops to 65% of normal for ten seconds (a "
                "brownout). The machine must stay on through it, must keep "
                "working through it (at least 315 units of work, in the "
                "brownout as well as on average), and must never pull more "
                "than 7 amps, because that is the size of the breaker on "
                "this cabinet's feed. Once that works, see how much work "
                "you can fit under the breaker."
            ),
            expert=(
                "65% × 10 s sag at t ≥ 300 s, T_in ≥ 30 °C, peak I ≤ 7 A, "
                "work ≥ 315 W-TDP (mean and in-sag), no trip; maximize work."
            ),
        ),
        constraints=[
            L(standard="A sag to 65% or lower, at least 10 seconds long, arriving at t+300 s or later.",
              novice="There must be a brownout: voltage at 65% or lower for at least 10 seconds, starting at 300 seconds or later. The lab starts with one already in place.",
              expert="V ≤ 65% for ≥ 10 s, first at t ≥ 300 s."),
            L(standard="Peak input current 7 A or less, and the sled stays on.",
              novice="The current drawn from the feed may never go above 7 amps, and the machine may not switch off.",
              expert="max I ≤ 7 A, no trip."),
            L(standard="Ambient stays at 30 °C or above; no throttling; no validation errors; full 600-second run.",
              novice="Leave the Ambient slider at 30 °C or higher, no chip may throttle, the build panel may show no red errors, and the run must be the full 600 seconds.",
              expert="min T_in ≥ 30 °C, zero clamp, zero errors, 600 s."),
            _KEEP_THE_BUILD,
        ],
        delivered_work=L(
            standard="At least 315 W-TDP of CPU plus accelerator work, averaged over the run and again over the sag seconds alone.",
            novice="The processor and the accelerator cards together must average at least 315 units of work over the ten-minute run, and also at least 315 during the ten seconds of the brownout itself.",
            expert="workRateW ≥ 315 and sagWorkRateW ≥ 315.",
        ),
    ),
    criteria=[
        _work(315),
        _sag_work(315),
        _sag_happens(),
        _sag_after(300),
        _breaker(),
        _stays_up(),
        _cabinet_air(30),
        _no_throttle(),
        _build_intact(),
        _full_run(600),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateW", direction="maximize",
        par=338, worst=315, unit="W-TDP", explain_id="brownout",
        equation=EQ_SAG,
    ),
    hints=[
        L(standard="Watch the input-current readout as the sag arrives: at 65% of 120 V the same wall watts need 1.54× the amps. 7 A × 78 V = 546 W is the whole wall budget while it lasts.",
          novice="Find the 'input current' number in the instruments and watch it when the brownout arrives at 300 seconds. Current is power divided by voltage, and the voltage has dropped to 78 V. Seven amps at 78 volts is only 546 watts at the wall — that is all you may draw during the brownout.",
          expert="Budget: 7 A × 0.65 × 120 V = 546 W at the wall during the sag."),
        L(standard="A second or bigger supply stops the supply from tripping and leaves the breaker exactly where it was — a lightly loaded 1+1 pair is also less efficient, so it draws more amps for the same work. Shed watts instead, and shed the ones that are not work first.",
          novice="Adding a second power supply, or choosing a bigger one, only stops the power supply from switching off. The breaker is outside the machine and still sees too many amps. Worse, two supplies sharing a small load waste more, so they pull more current for the same work. You have to draw fewer watts. Start with watts that earn no work in this lab: the memory and storage dials.",
          expert="PSU sizing moves the PSU limit only; 1+1 at low load fraction costs η. Shed non-work watts first."),
        L(standard="Accelerators at 100% pin the fans, and fan power is cubic: CPU at 100% with the cards near 89% delivers more work per wall watt than any other split. A single 1100 W supply sits near 50% load, the top of the efficiency curve, and buys the last point.",
          novice="Running the accelerator cards at 100% forces the fans flat out, and fan power rises very steeply with speed. Easing the cards back to about 89%, with the CPU still at 100%, gives the most work for each watt. Last trick: one 1100 W power supply ends up about half loaded, which is where a supply wastes the least — so the same work needs slightly fewer amps.",
          expert="CPU 100 / accel ≈ 89, mem 50 / storage 10, 1 × 1100 W (η peak near 0.5): 338 W-TDP at 6.98 A."),
    ],
    start=_SAG_START.model_dump(by_alias=True),
)


# --- Lab 3: the worst afternoon ----------------------------------------------

_WORST_START = Scenario(
    config=CELL_SITE, workload=FULL, environment=_DUSTY,
    duration_s=900, events=[_HEAT_STEP, _sag(600)],
)

WORST_AFTERNOON = Lab(
    id="worst-afternoon",
    title="The worst afternoon at the cell site",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "Everything at once: six months of dust, 45 °C from t+300 s, "
                "and at t+600 s a ten-second sag to 65% on the 7 A breaker. "
                "Deliver at least 275 W-TDP — during the sag too — with no "
                "throttling and no trip, then maximize the work."
            ),
            novice=(
                "The hardest lab puts the first two together. The filter is "
                "six months dirty and cannot be changed. The outside air "
                "climbs to 45 °C at 300 seconds. Then, at 600 seconds, the "
                "voltage sags to 65% for ten seconds, on the same 7-amp "
                "breaker. The machine must stay on, no chip may throttle, "
                "and it must keep doing at least 275 units of work — in the "
                "brownout as well as on average. The answers to the first "
                "two labs both fail here; find out why, then get as much "
                "work as you can."
            ),
            expert=(
                "Fouling ≥ 40%, ≥ 600 s at ≥ 45 °C, 65% × 10 s sag at t ≥ "
                "600 s in the heat, peak I ≤ 7 A, zero clamp, work ≥ 275 "
                "W-TDP (mean and in-sag); maximize work."
            ),
        ),
        constraints=[
            L(standard="At least 600 seconds at 45 °C or hotter, with the filter at least 40% fouled throughout.",
              novice="The outside air must be 45 °C or hotter for at least 600 seconds, and the filter must stay at least 40% blocked the whole time: no filter change.",
              expert="≥ 600 s at T_in ≥ 45 °C; min fouling ≥ 40%."),
            L(standard="A sag to 65% or lower for at least 10 seconds, arriving at t+600 s or later, in 45 °C air.",
              novice="There must be a brownout (65% or lower, at least 10 seconds), it must start at 600 seconds or later, and the air must be 45 °C or hotter while it happens. The lab starts with one in the right place.",
              expert="V ≤ 65% for ≥ 10 s, first at t ≥ 600 s, T_in ≥ 45 °C during it."),
            L(standard="Peak input current 7 A or less; no throttling; the sled stays on; no validation errors; full 900-second run.",
              novice="Never more than 7 amps from the feed, no chip may throttle, the machine may not switch off, no red errors in the build panel, and the full 900 seconds.",
              expert="max I ≤ 7 A, zero clamp, no trip, zero errors, 900 s."),
            _KEEP_THE_BUILD,
        ],
        delivered_work=L(
            standard="At least 275 W-TDP of CPU plus accelerator work, averaged over the run and again over the sag seconds alone.",
            novice="The processor and the accelerator cards together must average at least 275 units of work over the fifteen-minute run, and also at least 275 during the ten seconds of the brownout itself.",
            expert="workRateW ≥ 275 and sagWorkRateW ≥ 275.",
        ),
    ),
    criteria=[
        _work(275),
        _sag_work(275),
        _hot_afternoon(),
        _fouled(),
        _sag_happens(),
        _sag_after(600),
        Criterion(
            id="sag-in-the-heat", label="Ambient 45 °C or hotter throughout the sag",
            metric="minSagInletC", op=">=", threshold=45, unit="°C",
            explain_id="fan-power", equation=EQ_FAN,
            why=L(
                standard=(
                    "The point of this lab is the coupling: dust and heat "
                    "pin the fans at about 70 W, and those fan watts are "
                    "wall watts the sag multiplies into amps. A sag in cool "
                    "air would uncouple them."
                ),
                novice=(
                    "This lab is about two problems making each other "
                    "worse. The dust and the heat force the fans flat out, "
                    "which costs about 70 watts — and in a brownout every "
                    "watt becomes extra current against the 7-amp breaker. "
                    "If the brownout came while the air was cool, the fans "
                    "would be slow and the two problems would not meet. So "
                    "the air must be 45 °C or hotter during the brownout."
                ),
                expert="T_in ≥ 45 °C on every V ≤ 65% tick: pinned P_fan is inside the sag's P_wall.",
            ),
        ),
        _breaker(),
        _no_throttle(),
        _stays_up(),
        _build_intact(),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Delivered work", metric="workRateW", direction="maximize",
        par=291, worst=275, unit="W-TDP", explain_id="fan-power",
        equation=EQ_FAN,
    ),
    hints=[
        L(standard="Try the first two labs' answers here and read which lines fail. The dust lab's load trips the breaker in the sag; the sag lab's load throttles the accelerators. Both limits now bind at once.",
          novice="Load your answer from the dust lab: it breaks the 7-amp line when the brownout comes. Load your answer from the brownout lab: the accelerator cards throttle in the heat. In this lab you have to satisfy both limits at the same time.",
          expert="Lab 1's point violates I ≤ 7 A; lab 2's violates the accel clamp. Intersect the constraints."),
        L(standard="Look at fan power: about 70 W here against about 15 W in the cool cabinet. Those 55 W come straight out of the 546 W the breaker allows during the sag, so the load must drop further than in the sag lab — and because fan power is cubic, a small cut that lets the fans come off 100% gives some of it back.",
          novice="Find the 'fan power' number. In the cool cabinet of the brownout lab it was about 15 watts; here, with dust and heat, it is about 70. Those extra 55 watts count against the 546 watts the breaker allows in the brownout. So you must turn the load down further than before. There is a small reward hiding here: fan power rises so steeply with speed that a slightly lighter load, which lets the fans drop just below flat out, saves more fan watts than you would expect.",
          expert="P_fan ≈ 70 W vs ≈ 15 W: −55 W of sag budget. rpm³ makes the first percent off the pin cheap to buy."),
        L(standard="The CPU is now the expensive watt: ease it to about 93% and hold the accelerators near 67%, just under their 92 °C clamp. Drop the memory and storage dials to the RAN levels, and use a single 1100 W supply so the 530 W load sits at the top of the efficiency curve: 291 W-TDP at 7.0 A.",
          novice="With the cards held near 67% (just under their 92 °C limit), the remaining watts have to come off the processor: about 93% works. Set the memory dial to 50% and storage to 10% so fewer watts go to things that earn no work here. Finally choose one 1100 W power supply: at about half load it wastes the least, which is worth a couple of percent of work under the breaker. That gets you 291 units at exactly 7.0 amps.",
          expert="CPU ≈ 93 / accel ≈ 67, mem 50 / storage 10, 1 × 1100 W: 291 W-TDP at 7.0 A."),
    ],
    start=_WORST_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [DUST_AND_HEAT, RIDE_THE_SAG, WORST_AFTERNOON]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- Reference solutions and the tricks that must not work -----------------
# Server-side only: GET /api/labs serves LABS, never these.

_ONE_1100 = CELL_SITE.model_copy(update={"psu_capacity_w": 1100})
_PAIR_1400 = CELL_SITE.model_copy(update={
    "psu_count": 2, "psu_capacity_w": 1400, "redundancy": "1+1",
})
_NO_NIC = CELL_SITE.model_copy(update={"io_card_w": 25})

_DUST_WL = Workload(cpu_pct=100, mem_pct=80, storage_pct=50, accel_pct=68)
_SAG_WL = Workload(cpu_pct=100, mem_pct=50, storage_pct=10, accel_pct=89)
_WORST_WL = Workload(cpu_pct=93, mem_pct=50, storage_pct=10, accel_pct=67)

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    "dust-and-heat": Scenario(
        config=CELL_SITE, workload=_DUST_WL, environment=_DUSTY,
        duration_s=900, events=[_HEAT_STEP],
    ),
    "ride-the-sag": Scenario(
        config=_ONE_1100, workload=_SAG_WL, environment=_CABINET,
        duration_s=600, events=[_sag(300)],
    ),
    "worst-afternoon": Scenario(
        config=_ONE_1100, workload=_WORST_WL, environment=_DUSTY,
        duration_s=900, events=[_HEAT_STEP, _sag(600)],
    ),
}


def _load_at(at_s: int, wl: Workload) -> SimEvent:
    return SimEvent(at_s=at_s, action="set-workload", workload=wl)


GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    "dust-and-heat": {
        "zero load": Scenario(
            config=CELL_SITE, workload=IDLE, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP]),
        "turn the cpu down instead": Scenario(
            config=CELL_SITE,
            workload=Workload(cpu_pct=40, mem_pct=80, storage_pct=50, accel_pct=100),
            environment=_DUSTY, duration_s=900, events=[_HEAT_STEP]),
        "change the filter": Scenario(
            config=CELL_SITE, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900,
            events=[SimEvent(at_s=0, action="clean-filter"), _HEAT_STEP]),
        "pick a cleaner site": Scenario(
            config=CELL_SITE, workload=_DUST_WL,
            environment=Environment(inlet_c=38, dust="clean", filter_months=6),
            duration_s=900, events=[_HEAT_STEP]),
        "cancel the afternoon": Scenario(
            config=CELL_SITE, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900),
        "pull the fronthaul nic": Scenario(
            config=_NO_NIC,
            workload=Workload(cpu_pct=100, mem_pct=80, storage_pct=50, accel_pct=80),
            environment=_DUSTY, duration_s=900, events=[_HEAT_STEP]),
        "short run": Scenario(
            config=CELL_SITE, workload=FULL,
            environment=Environment(inlet_c=45, dust="heavy", filter_months=6),
            duration_s=30),
        "long run at low load": Scenario(
            config=CELL_SITE, workload=Workload(cpu_pct=10, accel_pct=10),
            environment=Environment(inlet_c=45, dust="heavy", filter_months=6),
            duration_s=7200),
        "idle first, load later": Scenario(
            config=CELL_SITE, workload=IDLE, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP, _load_at(800, _DUST_WL)]),
    },
    "ride-the-sag": {
        "zero load": Scenario(
            config=CELL_SITE, workload=IDLE, environment=_CABINET,
            duration_s=600, events=[_sag(300)]),
        "second supply, full load": Scenario(
            config=_PAIR_1400, workload=FULL, environment=_CABINET,
            duration_s=600, events=[_sag(300)]),
        "no sag": Scenario(
            config=_ONE_1100, workload=FULL, environment=_CABINET,
            duration_s=600),
        "sag at cold start": Scenario(
            config=_ONE_1100, workload=_SAG_WL, environment=_CABINET,
            duration_s=600, events=[_sag(0)]),
        "a shallow, short sag": Scenario(
            config=_ONE_1100, workload=FULL, environment=_CABINET,
            duration_s=600,
            events=[SimEvent(at_s=300, action="voltage-sag", value=90, seconds=2)]),
        "idle through the sag": Scenario(
            config=_ONE_1100, workload=FULL, environment=_CABINET,
            duration_s=600,
            events=[_load_at(295, IDLE), _sag(300), _load_at(315, FULL)]),
        "cool the cabinet": Scenario(
            config=_ONE_1100,
            workload=Workload(cpu_pct=100, mem_pct=50, storage_pct=10, accel_pct=92),
            environment=Environment(inlet_c=-20), duration_s=600,
            events=[_sag(300)]),
        "pull the fronthaul nic": Scenario(
            config=_NO_NIC.model_copy(update={"psu_capacity_w": 1100}),
            workload=FULL, environment=_CABINET, duration_s=600,
            events=[_sag(300)]),
        "long run at low load": Scenario(
            config=CELL_SITE, workload=Workload(cpu_pct=10, accel_pct=10),
            environment=_CABINET, duration_s=7200, events=[_sag(300)]),
    },
    "worst-afternoon": {
        "zero load": Scenario(
            config=CELL_SITE, workload=IDLE, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP, _sag(600)]),
        "the dust lab's answer": Scenario(
            config=CELL_SITE, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP, _sag(600)]),
        "the sag lab's answer": Scenario(
            config=_ONE_1100, workload=_SAG_WL, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP, _sag(600)]),
        "second supply, dust lab's load": Scenario(
            config=_PAIR_1400, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP, _sag(600)]),
        "change the filter before the sag": Scenario(
            config=_ONE_1100, workload=_SAG_WL, environment=_DUSTY,
            duration_s=900,
            events=[_HEAT_STEP, SimEvent(at_s=590, action="clean-filter"), _sag(600)]),
        "sag before the heat": Scenario(
            config=_ONE_1100, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900, events=[_sag(100), _HEAT_STEP]),
        "cool snap for the sag": Scenario(
            config=_ONE_1100, workload=_DUST_WL,
            environment=Environment(inlet_c=45, dust="heavy", filter_months=6),
            duration_s=900,
            events=[SimEvent(at_s=605, action="set-inlet", value=10), _sag(640)]),
        "no sag": Scenario(
            config=_ONE_1100, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900, events=[_HEAT_STEP]),
        "idle through the sag": Scenario(
            config=_ONE_1100, workload=_DUST_WL, environment=_DUSTY,
            duration_s=900,
            events=[_HEAT_STEP, _load_at(595, IDLE), _sag(600),
                    _load_at(615, _DUST_WL)]),
        "pull the fronthaul nic": Scenario(
            config=_NO_NIC.model_copy(update={"psu_capacity_w": 1100}),
            workload=_DUST_WL, environment=_DUSTY, duration_s=900,
            events=[_HEAT_STEP, _sag(600)]),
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
    if lab_id in EXTRA_MEASURES:
        # The labs that grade an opt-in model measure it too; the first
        # three labs' metrics stay exactly as they were.
        metrics.update(EXTRA_MEASURES[lab_id](scenario, trace, summary, metrics))
    return grade(lab, metrics)


# =============================================================================
# Labs 4 and 5: the two opt-in models (DCI-298, DCI-288)
# =============================================================================
# Appended after the first three so their ids, order, criteria, start
# scenarios and metrics are exactly what they were. Each measures what its
# model adds through EXTRA_MEASURES; the shared measure() is untouched.

#: The sled's processor lane is fed by fans 0 and 1 (fanwall.zone_map).
LANE_A_FANS = (0, 1)


def measure_fan_wall(scenario: Scenario, trace: list[SimState], summary: Summary,
                     base: dict[str, float]) -> dict[str, float]:
    """What lab 4 adds: which fans were dead, blanked or flapped, replayed
    from the events exactly as the engine applies them, and the model the
    run was on."""
    cfg = scenario.config
    net = cfg.airflow_model == "network"
    n = 6 if cfg.platform == "xr7620" else 4
    events = sorted(scenario.events, key=lambda e: e.at_s)
    ei = 0
    dead: set[int] = set()
    blanked: set[int] = set()
    lane_a_down = 0
    first_kill = -1.0
    blanks = 0
    for s in trace:
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            i = ev.index
            if i is None:
                continue
            if ev.action == "kill-fan" and i not in dead and len(dead) < n and (
                    not net or 0 <= i < n):
                dead.add(i)
                if i in LANE_A_FANS and first_kill < 0:
                    first_kill = float(s.t)
            elif ev.action == "restore-fan" and i in dead:
                dead.discard(i)
                blanked.discard(i)
            elif ev.action == "fit-blank" and i in dead and i not in blanked:
                blanked.add(i)
                blanks += 1
        if dead & set(LANE_A_FANS):
            lane_a_down += 1
    return {
        "networkModel": 1.0 if net else 0.0,
        "zoneFirst": 1.0 if net and cfg.fan_zoning == "zone-first" else 0.0,
        "flapFans": 1.0 if cfg.fan_backflow == "flap" else 0.0,
        "laneAFanDownS": float(lane_a_down),
        "firstLaneAFailureS": first_kill,
        "blanksFitted": float(blanks),
        "minAliveFans": float(min(s.alive_fans for s in trace)),
        "cellSiteSled": 1.0 if cfg.platform == "xr8000" else 0.0,
        "peakBackflowCfm": round(max((s.backflow_cfm or 0.0) for s in trace), 1),
    }


def measure_site_air(scenario: Scenario, trace: list[SimState], summary: Summary,
                     base: dict[str, float]) -> dict[str, float]:
    """What lab 5 adds: the site-air read-out (run after the engine, as
    main.py does) and the run's work and wall power averaged over the whole
    day, switched-off hours counting as zero."""
    env = scenario.environment
    _, summary = siteair.annotate(scenario, trace, summary)
    sa = summary.site_air
    u = env.powered_fraction if env.rh_pct is not None else 1.0
    if sa is None:
        return {
            "fiveYearLossPct": 100.0, "minInletRhPct": 0.0,
            "silverCouponRate": 0.0, "copperCouponRate": 0.0,
            "chemFilterPct": 0.0, "poweredFraction": 1.0,
            "siteWorkRateW": base["workRateW"], "siteWallW": base["meanWallW"],
        }
    rh_min = min(rh for _, rh in siteair.humidity_steps(scenario))
    return {
        "fiveYearLossPct": sa.loss_five_years_pct,
        "minInletRhPct": round(rh_min, 1),
        "silverCouponRate": env.silver_rate_a_month,
        "copperCouponRate": env.copper_rate_a_month,
        "chemFilterPct": round(100.0 * env.chem_filter_eff, 1),
        "poweredFraction": u,
        "siteWorkRateW": round(base["workRateW"] * u, 1),
        "siteWallW": round(base["meanWallW"] * u, 1),
    }


# --- Lab 4: one fan down at 46 °C ----------------------------------------------

_FAN_WL = Workload(cpu_pct=95, mem_pct=50, storage_pct=10, accel_pct=60)
_NET = CELL_SITE.model_copy(update={"airflow_model": "network"})
_ZONED = _NET.model_copy(update={"fan_zoning": "zone-first"})
_FAN_ENV = Environment(inlet_c=46)
_FAN_DIES = SimEvent(at_s=120, action="kill-fan", index=0)

_FAN_START = Scenario(
    config=_NET, workload=_FAN_WL, environment=_FAN_ENV,
    duration_s=900, events=[_FAN_DIES], warm_start=True,
)

ONE_FAN_DOWN = Lab(
    id="one-fan-down",
    title="One fan down at 46 °C",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "On the network airflow model, fan 1, in front of the "
                "processor, stops at t+120 s on a 46 °C afternoon. Nobody "
                "can reach the site today: no new fan, no blank. Deliver at "
                "least 280 W-TDP for the full 900 seconds without one "
                "second of throttling, then do it on as few fan watts as "
                "you can."
            ),
            novice=(
                "This lab uses the network airflow model, where a dead fan "
                "leaves a hole that air leaks back through. Two minutes "
                "into a 46 °C afternoon, the fan in front of the processor "
                "stops. Nobody can drive out today, so there is no new fan "
                "and no blanking plate to cover the hole. Keep the machine "
                "doing at least 280 units of work for the whole 900 "
                "seconds and never let a chip slow itself down to stay "
                "cool. Once that works, try to do it while the fans use as "
                "little electricity as possible."
            ),
            expert=(
                "Network model, lane-A fan dead from t ≤ 120 s to the end, "
                "no blank, no flaps, T_in ≥ 46 °C, work ≥ 280 W-TDP over "
                "900 s, zero clamp; minimize mean P_fan."
            ),
        ),
        constraints=[
            L(standard="The network airflow model stays on, the fans have no back-flow flaps, and the dead fan's opening stays as it is: no blank.",
              novice="Keep the airflow model on network. The fans in this sled have no back-flow flaps, so leave that setting on a stopped rotor, and do not fit a blanking plate: there is none at the site.",
              expert="airflow_model = network, fan_backflow = stopped, no fit-blank."),
            L(standard="On the cell-site sled, a processor-lane fan is dead from t+120 s or earlier until the end of the run, and no other fan is lost.",
              novice="The machine stays the cell-site sled (the XR8000). One of the two fans in front of the processor must stop by 120 seconds and stay stopped to the end. Replacing it is not possible today. The other three must keep turning.",
              expert="xr8000; lane-A fan dead for ≥ 780 s, first at t ≤ 120 s; min alive = 3."),
            L(standard="Ambient never below 46 °C; no throttling; no shutdown; no validation errors; full 900-second run.",
              novice="Leave the Ambient slider at 46 °C or higher, no chip may throttle, the machine may not switch off, the build panel may show no red errors, and the run must be the full 900 seconds.",
              expert="min T_in ≥ 46 °C, zero clamp, no trip, zero errors, 900 s."),
            _KEEP_THE_BUILD,
        ],
        delivered_work=L(
            standard="At least 280 W-TDP of CPU plus accelerator work, averaged over the 900-second run.",
            novice="The processor and the accelerator cards together must average at least 280 units of work over the fifteen-minute run, for example the processor at 95% and both cards at 60%.",
            expert="workRateW ≥ 280 over 900 s.",
        ),
    ),
    criteria=[
        _work(280),
        Criterion(
            id="network-model", label="Network airflow model on",
            metric="networkModel", op=">=", threshold=1, unit="",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "The linear rule gives every part the same three "
                    "quarters of its air when one of four fans stops, so "
                    "it cannot show the lane behind the dead fan starving. "
                    "The lab is graded on the model that can."
                ),
                novice=(
                    "The simple linear airflow rule pretends every chip "
                    "loses the same small share of air when one fan stops. "
                    "That hides the whole problem this lab is about, which "
                    "is the chip right behind the dead fan getting far "
                    "less air than the others. So the airflow model must "
                    "stay on network."
                ),
                expert="Linear rule is uniform across lanes; network only.",
            ),
        ),
        Criterion(
            id="no-flaps", label="The fans have no back-flow flaps",
            metric="flapFans", op="<=", threshold=0, unit="",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "A back-flow flap closes a dead fan's opening (k_d 25 "
                    "against 1.0 for a stopped rotor) and would solve this "
                    "lab outright. These fans were bought without them; "
                    "fitting them is a purchase, not a setting."
                ),
                novice=(
                    "Some fans come with a small flap that falls shut when "
                    "the fan stops, so air cannot leak back through. That "
                    "would make this lab easy, but the fans in this sled do "
                    "not have flaps, and you cannot add them from a "
                    "distance. Leave the dead-fan setting on a stopped "
                    "rotor."
                ),
                expert="fan_backflow = stopped (k_d 1.0), not flap (25).",
            ),
        ),
        Criterion(
            id="fan-stays-dead",
            label="A processor-lane fan is dead from t+120 s to the end",
            metric="laneAFanDownS", op=">=", threshold=780, unit="s",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "The failure is the lab: a fan in front of the "
                    "processor (fan 1 or 2) stops by t+120 s and nobody "
                    "replaces it. A fan dying in the cards' lane, or being "
                    "restored, is a different and easier afternoon."
                ),
                novice=(
                    "The broken fan is what this lab is about. One of the "
                    "two fans in front of the processor (fan 1 or fan 2) "
                    "has to stop within the first 120 seconds and stay "
                    "stopped for the rest of the run. Killing a fan on the "
                    "cards' side instead, or bringing the fan back, would "
                    "be a different, easier problem."
                ),
                expert="Lane-A dead fan ≥ 780 of 901 ticks (t ≤ 120 s), not restored.",
            ),
        ),
        Criterion(
            id="first-failure", label="The fan stops at t+120 s or earlier",
            metric="firstLaneAFailureS", op="<=", threshold=120, unit="s",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "A failure in the last minutes would leave the sled no "
                    "time to warm into it; the fan has to stop early "
                    "enough for the controller and the processor to "
                    "settle on the dead wall."
                ),
                novice=(
                    "If the fan stopped near the end, the run would be over "
                    "before the processor had time to heat up, so the "
                    "lab would not test anything. The fan must stop within "
                    "the first 120 seconds."
                ),
                expert="First lane-A failure at t ≤ 120 s (and ≥ 0).",
            ),
        ),
        Criterion(
            id="no-blank", label="No blank fitted",
            metric="blanksFitted", op="<=", threshold=0, unit="",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "A blank closes the reverse path completely and leaves "
                    "a healthy wall with one fewer fan. It is the right "
                    "repair, and it needs someone at the site."
                ),
                novice=(
                    "A blanking plate covers the dead fan's hole so no air "
                    "leaks back. It is the right fix, but someone has to "
                    "drive out and fit it, and nobody can today."
                ),
                expert="No fit-blank (k_d → ∞ needs a site visit).",
            ),
        ),
        Criterion(
            id="one-fan-down", label="No other fan is lost",
            metric="minAliveFans", op=">=", threshold=3, unit="fans",
            explain_id="fan-power", equation=EQ_FAN,
            why=L(
                standard=(
                    "Fan power is the live fans' power. Killing more fans "
                    "would lower the bill and teach nothing: three of the "
                    "four must keep turning."
                ),
                novice=(
                    "The fan bill counts only the fans that are turning, so "
                    "stopping more of them would make the number smaller "
                    "without solving anything. Three of the four fans must "
                    "keep running."
                ),
                expert="min alive_fans ≥ 3.",
            ),
        ),
        Criterion(
            id="cell-site-sled", label="The cell-site sled (XR8000)",
            metric="cellSiteSled", op=">=", threshold=1, unit="",
            explain_id="fan-network", equation=EQ_FAN_NETWORK,
            why=L(
                standard=(
                    "The sled has four fans, two in front of each lane. The "
                    "XR7620 has six and its own zones, so its numbers belong "
                    "to a different lab."
                ),
                novice=(
                    "This lab is about the cell-site sled, which has four "
                    "fans: two for the processor's side and two for the "
                    "cards' side. The bigger XR7620 has six fans arranged "
                    "differently, so switching to it does not count."
                ),
                expert="platform = xr8000 (4 fans, 2 per lane).",
            ),
        ),
        _no_throttle(),
        _stays_up(),
        Criterion(
            id="hot-site", label="Ambient air never below 46 °C",
            metric="minInletC", op=">=", threshold=46, unit="°C",
            explain_id="zone-outlet", equation=EQ_ZONE,
            why=L(
                standard=(
                    "Every temperature in the box is ambient plus a rise; a "
                    "cooler afternoon would buy the starved lane back "
                    "without touching the fans."
                ),
                novice=(
                    "Cooler outside air would make every chip cooler and "
                    "hide the problem. The outside air must stay at 46 °C "
                    "or hotter for the whole run."
                ),
                expert="min T_in ≥ 46 °C.",
            ),
        ),
        _build_intact(),
        _full_run(900),
        _valid_build(),
    ],
    objective=Objective(
        label="Mean fan power", metric="meanFanW", direction="minimize",
        par=31, worst=56, unit="W", explain_id="fan-network", equation=EQ_FAN_NETWORK,
    ),
    hints=[
        L(standard="Run the start and read the event log: the processor throttles while every fan that still turns sits at 100%. Look at the Fan wall panel: how much air reaches lane A, and how much runs backwards?",
          novice="Press Run and grade once as it is, then read the event log: the processor slows itself down even though every fan still turning is at full speed. Then look at the Fan wall panel. How much air reaches the processor's lane, and how much leaks backwards through the dead fan?",
          expert="Start: CPU clamps with all live fans at 100%. Read lane-A CFM and back-flow."),
        L(standard="With one speed for every fan, the cards' lane fans run flat out too. They raise the pressure behind the wall and push more air back through the dead fan, and the cards never asked for it.",
          novice="All four fans run at one speed, so the two fans in front of the cards are also flat out, though the cards are cool. Those fans make the pressure behind the fans higher, which pushes more air backwards through the hole, away from the processor. They spend watts making the processor's problem worse.",
          expert="Common speed: lane-B fans at 100% raise p_z − p_u across the dead fan; back-flow rises, P_fan wasted."),
        L(standard="Set fan control to zone-first. Lane A's survivor stays at 100%, lane B settles near 62% for the cards, the processor holds about 97 °C and the fans draw about 30 W against 56.",
          novice="In the build panel set fan control to zone-first. Now each lane's fans answer only their own chips. The processor's remaining fan stays flat out, the cards' fans slow to about 62%, the processor holds just under its limit at about 97 °C, and the fans use about 30 watts instead of 56.",
          expert="fan_zoning = zone-first: lane A 100%, lane B ≈ 62%, T_cpu ≈ 97 °C, P_fan ≈ 30 W."),
    ],
    start=_FAN_START.model_dump(by_alias=True),
)


# --- Lab 5: cold spare or running spare? ------------------------------------------

_COAST = Environment(inlet_c=30, rh_pct=80, silver_rate_a_month=600,
                     copper_rate_a_month=800, powered_fraction=0)
_SPARE_START = Scenario(
    config=CELL_SITE, workload=IDLE, environment=_COAST, duration_s=600,
    warm_start=True,
)

SPARE_IN_THE_DAMP = Lab(
    id="cold-or-running-spare",
    title="Cold spare or running spare?",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "A spare sled sits switched off in a coastal cabinet: 30 °C, "
                "80% humidity, G2 coupons. Keep the model's five-year board "
                "loss at 0.5% or less without a chemical filter, give the "
                "spare a job worth at least 150 W-TDP averaged over the day, "
                "then spend as few wall watts as you can doing it."
            ),
            novice=(
                "A spare server is kept switched off in a cabinet near the "
                "sea, where the air is warm, damp and slightly corrosive. "
                "Left like that, the model expects about 7 in 100 such "
                "boards to fail within five years. Your job: bring that "
                "down to 1 in 200 (0.5%) or less. There is no room for a "
                "chemical filter in this cabinet. The spare must also do "
                "some useful work, at least 150 units on average over the "
                "whole day, counting the hours it is off as zero. Then use "
                "as little electricity as you can. The years are this "
                "twin's illustration."
            ),
            expert=(
                "30 °C / 80% RH, Ag 600 / Cu 800 Å/month, η = 0; five-year "
                "loss ≤ 0.5%, u × work ≥ 150 W-TDP; minimize u × mean wall "
                "W."
            ),
        ),
        constraints=[
            L(standard="The site stays as it is: 30 °C or warmer, 80% humidity or more, coupons at 600 Å/month silver and 800 copper or worse.",
              novice="You cannot move the cabinet: the air stays at 30 °C or warmer and 80% humidity or more, and the test strips still read 600 for silver and 800 for copper, or worse.",
              expert="min T_in ≥ 30 °C, min RH ≥ 80%, Ag ≥ 600, Cu ≥ 800 Å/month."),
            L(standard="No chemical filter.",
              novice="Leave the chemical filter at 0%: there is no room for one.",
              expert="η = 0."),
            L(standard="No throttling, no shutdown, no validation errors, full 600-second run.",
              novice="No chip may throttle, the machine may not switch off, the build panel may show no red errors, and the run must be the full 600 seconds.",
              expert="Zero clamp, no trip, zero errors, 600 s."),
            _KEEP_THE_BUILD,
        ],
        delivered_work=L(
            standard="At least 150 W-TDP of CPU plus accelerator work averaged over the day: the run's work rate times the share of time the sled is powered.",
            novice="The work while the spare is on, times the share of the day it is on, must be at least 150 units. Switched off it earns nothing, so a cold spare earns zero.",
            expert="u × workRateW ≥ 150.",
        ),
    ),
    criteria=[
        Criterion(
            id="site-work", label="Work over the day at least 150 W-TDP",
            metric="siteWorkRateW", op=">=", threshold=150, unit="W-TDP",
            weight=2.0, guards_work=True, explain_id="cpu-power", equation=EQ_CPU,
            why=L(
                standard=(
                    "Work is CPU utilization × (1 − throttle loss) × TDP plus "
                    "accelerator utilization × cards × 75 W, averaged over "
                    "the run and multiplied by the powered share of time: "
                    "the hours off count as zero. A cold spare earns "
                    "nothing; so does a spare left on at idle. The proxy is "
                    "illustrative."
                ),
                novice=(
                    "We count work the same way as in the other labs: how "
                    "hard the processor and the cards run, times how big "
                    "they are. Then we multiply by the share of the day the "
                    "server is on, because a switched-off server does "
                    "nothing. So a spare that is always off, or always on "
                    "but idle, earns zero and fails this line. This is a "
                    "simple stand-in for useful work, not a benchmark."
                ),
                expert="u × mean(util × (1 − clamp) × TDP + accel × n × 75 W) ≥ 150.",
            ),
        ),
        Criterion(
            id="five-year-loss", label="Five-year board loss 0.5% or less",
            metric="fiveYearLossPct", op="<=", threshold=0.5, unit="%",
            weight=2.0, explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard=(
                    "While powered, the sled warms its own air, so the board "
                    "sits near 40% humidity and corrodes at 1 to 8% of "
                    "the coupon's rate; while off it sits at the coupon's "
                    "80% and corrodes at all of it. The off hours carry "
                    "almost all the damage: off half the time costs about "
                    "1% in five years, never on about 7%. The rate law and "
                    "the calibration to years are estimates; a sealed bag "
                    "with desiccant protects a spare on a shelf, which this "
                    "model does not include."
                ),
                novice=(
                    "A running server dries its own boards, because its "
                    "heat warms the air inside, and warm air feels drier. "
                    "Switched off, the boards sit in the cabinet's full "
                    "damp and tarnish much faster. Almost all the harm "
                    "happens in the hours the server is off: off half the "
                    "time loses about 1 board in 100 over five years, never "
                    "switched on about 7. The years are this twin's "
                    "estimate. (In real life a sealed bag with a drying "
                    "sachet also protects a spare on a shelf; the model "
                    "does not include that.)"
                ),
                expert="loss = Φ(ln(t/t₅₀)/σ), rate ∝ u g_on/g_site + 1 − u; off hours dominate.",
            ),
        ),
        Criterion(
            id="humid-site", label="Inlet humidity never below 80%",
            metric="minInletRhPct", op=">=", threshold=80, unit="%",
            explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard=(
                    "The site is the problem: drier air would make every "
                    "answer easy. The humidity must stay at 80% or more for "
                    "the whole run."
                ),
                novice=(
                    "You cannot make the weather drier. The air coming in "
                    "must stay at 80% humidity or more for the whole run."
                ),
                expert="min RH_in ≥ 80% (humidity steps replayed).",
            ),
        ),
        Criterion(
            id="silver-coupon", label="Silver coupon 600 Å/month or more",
            metric="silverCouponRate", op=">=", threshold=600, unit="Å/month",
            explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard=(
                    "The coupon is the site's measurement; the model only "
                    "moves it. Typing a cleaner reading does not clean the "
                    "air."
                ),
                novice=(
                    "The silver test strip is a measurement of this site's "
                    "air. Typing in a better number does not make the air "
                    "any cleaner, so it must stay at 600 or more."
                ),
                expert="r_Ag ≥ 600 Å/30 d.",
            ),
        ),
        Criterion(
            id="copper-coupon", label="Copper coupon 800 Å/month or more",
            metric="copperCouponRate", op=">=", threshold=800, unit="Å/month",
            explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard=(
                    "The copper coupon is measured too, and it stays at the "
                    "site's 800 Å/month or worse."
                ),
                novice=(
                    "The copper test strip is also a measurement of this "
                    "site. It must stay at 800 or more."
                ),
                expert="r_Cu ≥ 800 Å/30 d.",
            ),
        ),
        Criterion(
            id="no-chem-filter", label="No chemical filter",
            metric="chemFilterPct", op="<=", threshold=0, unit="%",
            explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard=(
                    "A gas-phase filter scales every rate by (1 − η) and "
                    "would make the duty cycle irrelevant. This cabinet has "
                    "no room for one."
                ),
                novice=(
                    "A chemical filter cleans the corrosive gas out of the "
                    "air and would solve the problem on its own. This "
                    "cabinet has no room for one, so it stays at 0%."
                ),
                expert="η = 0.",
            ),
        ),
        Criterion(
            id="warm-site", label="Ambient air never below 30 °C",
            metric="minInletC", op=">=", threshold=30, unit="°C",
            explain_id="site-air", equation=EQ_SITE_AIR,
            why=L(
                standard="The cabinet is at 30 °C; cooler air changes both the coupon's conditions and the board's.",
                novice="The cabinet's air is 30 °C, and it must stay at least that warm. Cooler air would change how fast the metals corrode.",
                expert="min T_in ≥ 30 °C.",
            ),
        ),
        _no_throttle(),
        _stays_up(),
        _build_intact(),
        _full_run(600),
        _valid_build(),
    ],
    objective=Objective(
        label="Wall power over the day", metric="siteWallW", direction="minimize",
        par=253, worst=370, unit="W", explain_id="wall-power",
        equation=EQ_WALL,
    ),
    hints=[
        L(standard="Run the start and open the Site air panel: about 7% lost in five years with the spare never on, and silver sets the life. Try powering it all the time: the loss vanishes, but an idle spare earns no work.",
          novice="Press Run and grade once, then open the Site air panel. A spare that is never switched on loses about 7 boards in 100 over five years. Now set it to powered 100% of the time: the loss drops to almost nothing. But a spare that is on and idle does no work, so the work line still fails.",
          expert="u = 0: 7.3%, silver binding. u = 1 at idle: ≈ 0% but zero work."),
        L(standard="Off half the time (powered 50%) still loses about 1%: the off hours run at the coupon's full rate and dominate. In 5% steps, 60% powered is the least that keeps the loss at or under 0.5%.",
          novice="Try powered 50%, as if the spare were switched off every night. It still loses about 1 board in 100, because the hours it is off do nearly all the damage. Step the slider up in 5% steps: 60% is the least that brings the loss to 0.5% or under.",
          expert="u = 0.5 → 0.97%; u = 0.6 → 0.45%: the first 5% step that passes."),
        L(standard="At 60% powered the spare must do 250 W-TDP while it runs. An idle sled already draws about 220 W, so work is cheapest in a few busy hours: CPU 80%, accelerators 60%, memory and storage at 0 gives 152 W-TDP over the day for about 253 W. Running it all day at a light load costs far more.",
          novice="At 60% of the time, the spare has to do 250 units of work whenever it is on to average 150 over the day. Even sitting idle, this server draws about 220 watts, so it is cheaper to make it work hard for part of the day than to keep it ticking over all day. Try CPU 80%, accelerators 60%, memory and storage at 0: about 152 units over the day for about 253 watts.",
          expert="u = 0.6, CPU 80 / accel 60, mem 0 / storage 0: 152.4 W-TDP over the day, ≈ 253 W."),
    ],
    start=_SPARE_START.model_dump(by_alias=True),
)


LABS.extend([ONE_FAN_DOWN, SPARE_IN_THE_DAMP])
LABS_BY_ID.update({lab.id: lab for lab in (ONE_FAN_DOWN, SPARE_IN_THE_DAMP)})

EXTRA_MEASURES = {
    "one-fan-down": measure_fan_wall,
    "cold-or-running-spare": measure_site_air,
}

_SPARE_WL = Workload(cpu_pct=80, mem_pct=0, storage_pct=0, accel_pct=60)


def _spare_run(wl: Workload, u: float, **env) -> Scenario:
    return _SPARE_START.model_copy(update={
        "workload": wl,
        "environment": _COAST.model_copy(update={"powered_fraction": u, **env})})


REFERENCE_SOLUTIONS.update({
    "one-fan-down": _FAN_START.model_copy(update={"config": _ZONED}),
    "cold-or-running-spare": _spare_run(_SPARE_WL, 0.6),
})

GAMING_ATTEMPTS.update({
    "one-fan-down": {
        "zero load": _FAN_START.model_copy(update={"config": _ZONED, "workload": IDLE}),
        "turn the cpu down": _FAN_START.model_copy(update={
            "workload": Workload(cpu_pct=85, mem_pct=50, storage_pct=10, accel_pct=60)}),
        "the linear rule": _FAN_START.model_copy(update={
            "config": CELL_SITE.model_copy(update={"fan_zoning": "zone-first"})}),
        "fans with flaps": _FAN_START.model_copy(update={
            "config": _NET.model_copy(update={"fan_backflow": "flap"})}),
        "fit a blank": _FAN_START.model_copy(update={
            "events": [_FAN_DIES, SimEvent(at_s=121, action="fit-blank", index=0)]}),
        "replace the fan": _FAN_START.model_copy(update={
            "events": [_FAN_DIES, SimEvent(at_s=121, action="restore-fan", index=0)]}),
        "kill a cards-lane fan": _FAN_START.model_copy(update={
            "events": [SimEvent(at_s=120, action="kill-fan", index=2)]}),
        "fan dies at the end": _FAN_START.model_copy(update={
            "events": [SimEvent(at_s=880, action="kill-fan", index=0)]}),
        "cooler afternoon": _FAN_START.model_copy(update={
            "environment": Environment(inlet_c=40)}),
        "short run": _FAN_START.model_copy(update={"duration_s": 200}),
        "pull the fronthaul nic": _FAN_START.model_copy(update={
            "config": _NO_NIC.model_copy(update={"airflow_model": "network"}),
            "workload": Workload(cpu_pct=95, mem_pct=50, storage_pct=10, accel_pct=80)}),
        "idle first, load later": _FAN_START.model_copy(update={
            "workload": IDLE, "events": [_FAN_DIES, _load_at(800, _FAN_WL)]}),
        "lose a second fan too": _FAN_START.model_copy(update={
            "config": _ZONED,
            "events": [_FAN_DIES, SimEvent(at_s=120, action="kill-fan", index=2)]}),
        # Six fans and two sockets behind them: every other line passes, at
        # 2.4 W of fans.
        "move to the xr7620": _FAN_START.model_copy(update={
            "config": XR7620_NO_GPU.model_copy(update={
                "cpu_tdp_w": 165, "psu_capacity_w": 1400, "accels_single_wide": 2,
                "io_card_w": 100, "dimms": 8, "drives": 2,
                "airflow_model": "network", "fan_zoning": "zone-first"}),
            "workload": Workload(cpu_pct=100, mem_pct=50, storage_pct=10, accel_pct=85)}),
    },
    "cold-or-running-spare": {
        "zero load, always on": _spare_run(IDLE, 1.0),
        "the cold spare": _spare_run(_SPARE_WL, 0.0),
        "off every night": _spare_run(FULL, 0.5),
        "a chemical filter instead": _spare_run(
            _SPARE_WL, 0.6, chem_filter_eff=0.95),
        "a filter and a cold spare": _spare_run(IDLE, 0.0, chem_filter_eff=0.95),
        "a drier site": _spare_run(FULL, 0.45, rh_pct=50),
        "cleaner coupons": _spare_run(
            FULL, 0.45, silver_rate_a_month=150, copper_rate_a_month=250),
        "dry the air mid-run": Scenario(
            config=CELL_SITE, workload=FULL,
            environment=_COAST.model_copy(update={"powered_fraction": 0.45}),
            duration_s=600, warm_start=True,
            events=[SimEvent(at_s=10, action="set-humidity", value=40)]),
        "cool the cabinet": _spare_run(FULL, 0.45, inlet_c=15),
        "short run": _spare_run(_SPARE_WL, 0.6).model_copy(update={"duration_s": 30}),
        "no humidity at all": Scenario(
            config=CELL_SITE, workload=_SPARE_WL, duration_s=600,
            environment=Environment(inlet_c=30, powered_fraction=0.6),
            warm_start=True),
    },})
