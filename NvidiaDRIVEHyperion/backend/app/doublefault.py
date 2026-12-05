"""Failure scenario: the second computer faults during the command hold.

A second pure trace over the same map as ``engine.simulate()``. It does not
start from a parked vehicle: step 0 is the happy path's cruise, with the
ledger exactly as that step leaves it. Then channel A faults as before, and
60 ms into the command hold, before its commands have been accepted,
channel B faults too. No computer is left. The actuators go on holding the
last valid command until the hold has lasted the 200 ms the twin's vehicle
tolerates, and then the vehicle's own brake controller stops the car in its
lane.

The rows of this trace use the engine's own ledger functions
(``unsafe_ms``, ``gap_millimetres``, ``regions_for``, ``failed_for``,
``count_safe``, ``count_single_points_of_failure``), so the first hero
counter is counted here by the same rule as on the happy path. It is not
zero in this trace, and that is the scenario: 6.39 s of automated driving
with no safe controller aboard.

What is sourced and what is not. NVIDIA publishes the goal (its safety
report: a level 3 or 4 system must reach a minimal-risk condition, and what
that is depends on the failure) and that Hyperion has two DRIVE AGX Thor
computers. It publishes nothing about a fault in both. Everything here is
this twin's illustration: that the two faults are 60 ms apart, that the
actuators hold for 200 ms, that the vehicle maker's brake controller then
stops the car in lane without steering to the shoulder, the 4 m/s2
deceleration and every distance. The actuators are the vehicle maker's and
are outside Hyperion, which the map already says.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    CRUISE_KPH,
    HANDOVER_BUDGET_MS,
    _script,
    count_safe,
    count_single_points_of_failure,
    failed_for,
    gap_millimetres,
    regions_for,
    unsafe_ms,
)
from .leveling import L
from .models import DoubleFaultState, ScenarioInfo, SourceLink

SCENARIO_ID = "both-computers-fault"
DEFAULT_ID = "drive"

PHASE_ORDER = ["cruise", "fault", "second-fault", "fallback", "stopped"]

#: Illustrative: how far into the command hold channel B faults. It is less
#: than the 120 ms after which B's commands would have been accepted.
SECOND_FAULT_AFTER_MS = 60
#: Illustrative: the deceleration of the vehicle's own in-lane stop.
FALLBACK_DECEL_MM_S2 = 4_000
#: Illustrative: how long the vehicle is held stationary at the end.
SECURED_MS = 10_000


def speed_mm_s(kph: int) -> int:
    return kph * 1_000_000 // 3_600


def fallback_stop_ms(kph: int = CRUISE_KPH) -> int:
    """Time to stop from ``kph`` at the fallback deceleration: v / a."""
    return speed_mm_s(kph) * 1_000 // FALLBACK_DECEL_MM_S2


def fallback_stop_mm(kph: int = CRUISE_KPH) -> int:
    """Distance to stop from ``kph`` at the fallback deceleration: v2 / 2a."""
    v = speed_mm_s(kph)
    return v * v // (2 * FALLBACK_DECEL_MM_S2)


_REPORT = SourceLink(
    label=(
        "NVIDIA Autonomous Vehicles Safety Report, June 2026 edition (PDF): "
        "a level 3 or 4 system must reach a minimal-risk condition; "
        "fallback strategy"
    ),
    url="https://images.nvidia.com/aem-dam/en-zz/Solutions/auto-self-driving-safety-report.pdf",
)
_PRODUCT = SourceLink(
    label="NVIDIA: DRIVE Hyperion product page (dual DRIVE AGX Thor; redundant compute and sensors)",
    url="https://www.nvidia.com/en-us/solutions/autonomous-vehicles/drive-hyperion/",
)

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    name="One computer faults (the happy path)",
    summary=(
        "The computer in charge faults at 90 km/h. The other was already "
        "computing, takes over after a 120 ms hold and stops the car."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="Both computers fault",
    summary=L(
        novice=(
            "The car is cruising on computer A with computer B ready, as "
            "before. Computer A breaks. Then, a sixteenth of a second "
            "later and before it has taken over, computer B breaks too. "
            "There is now no computer to drive the car. What is left is "
            "the car's own braking system, which notices that no "
            "instructions are arriving and brings the car to a stop in its "
            "lane. This scenario is this twin's illustration. NVIDIA "
            "publishes nothing about a fault in both computers."
        ),
        standard=(
            "Channel A faults at 90 km/h, and 60 ms into the command hold "
            "channel B faults before its commands are accepted. No "
            "computer remains. The actuators hold the last valid command "
            "until the 200 ms budget runs out, and the vehicle's own brake "
            "controller then stops the car in lane. The hero counter that "
            "exists to be zero counts 6.39 s here. Illustrative "
            "throughout: NVIDIA publishes nothing on a double fault."
        ),
        expert=(
            "A faults; B faults 60 ms into the hold. Hold runs to the "
            "200 ms budget, then an in-lane stop by the vehicle's brake "
            "controller. Unsafe time 6.39 s. Illustrative."
        ),
    ),
    what_fails=(
        "Both DRIVE AGX Thor computers fault within 60 ms. For 6.39 s the "
        "car is moving under automation with no safe controller aboard, "
        "so the first hero counter is not zero. The car stops in its lane "
        "and does not pull over."
    ),
    what_holds=(
        "No step has nobody in charge: the actuators hold the last valid "
        "command for 200 ms, never longer than the budget, and the "
        "vehicle's own brake controller then stops the car in 78.1 m. The "
        "authority ledger still sums to the elapsed time exactly, with the "
        "last-resort stop as its own row."
    ),
    basis=(
        "Documented: NVIDIA's safety report says a level 3 or 4 system "
        "must reach a minimal-risk condition, which depends on the "
        "failure, and Hyperion carries two DRIVE AGX Thor computers. "
        "Nothing NVIDIA publishes describes a fault in both. This twin's "
        "illustration: the 60 ms between the faults, the 200 ms hold, the "
        "stop performed by the vehicle maker's brake controller, the "
        "4 m/s2 deceleration and every distance. The steering and brakes "
        "belong to the vehicle maker, not to Hyperion."
    ),
    sources=[_REPORT, _PRODUCT],
)

SCENARIOS = [DEFAULT, SCENARIO]


def _failure_rows() -> list[dict]:
    """The authored rows that follow the happy path's cruise."""
    hold_left = HANDOVER_BUDGET_MS - SECOND_FAULT_AFTER_MS
    stop_ms = fallback_stop_ms()
    stop_m = fallback_stop_mm() / 1000
    return [
        dict(
            phase="fault",
            dur=SECOND_FAULT_AFTER_MS,
            channels=["faulted", "standby"],
            authority="held",
            automated=True,
            kph=CRUISE_KPH,
            label="Channel A faults at speed; the actuators hold",
            description=L(
                novice=(
                    "Computer A breaks, exactly as on the happy path. Its "
                    "block is drawn with a dashed outline and its wire to "
                    "the brakes goes dark. The steering and brakes keep "
                    "doing what they were last told. Computer B is "
                    "running, has been watching the same road all along, "
                    "and has noticed that A has gone quiet. In another 60 "
                    "thousandths of a second its instructions would be "
                    "accepted and it would be driving. So far nothing is "
                    "different from the story with the good ending, and "
                    "the top counter still reads zero. The car has "
                    "travelled one and a half metres since A broke."
                ),
                standard=(
                    "At 90 km/h the Thor computer in channel A faults, as "
                    "on the happy path. The actuators hold the last valid "
                    "command while B's cross-check registers A's silence. "
                    "This step is the first 60 ms of that hold, 1.5 m of "
                    "road. Channel B is hot, so safe controllers reads 1 "
                    "and seconds without a safe controller is still 0. On "
                    "the happy path B's commands are accepted 120 ms "
                    "after the fault. Here they never are."
                ),
                expert=(
                    "A faults. First 60 ms of the hold, 1.5 m. B hot: "
                    "safeControllers 1, unsafe time 0."
                ),
            ),
        ),
        dict(
            phase="second-fault",
            dur=hold_left,
            channels=["faulted", "faulted"],
            authority="held",
            automated=True,
            kph=CRUISE_KPH,
            cost=4,
            label="Channel B faults too; the hold runs to its 200 ms limit",
            description=L(
                novice=(
                    "Before computer B can take over, it breaks as well. "
                    "Both computers are now drawn with dashed outlines, "
                    "and the count of computers fit to drive reads zero. "
                    "This is the situation the design with two computers "
                    "cannot cover, because it has run out of computers. "
                    "The steering and brakes are still holding the last "
                    "instruction they received, which keeps the car "
                    "straight and at speed. They will not do that for "
                    "ever. The car in this twin allows 200 thousandths of "
                    "a second without a fresh instruction, and then "
                    "treats the silence itself as an emergency. That "
                    "limit is now reached, five metres after computer A "
                    "broke. The top counter has started counting."
                ),
                standard=(
                    "60 ms into the hold, channel B faults before its "
                    "commands are accepted. Both computers are in "
                    "failedRegions and safe controllers is 0. Nobody is "
                    "issuing commands, but somebody is still in charge of "
                    "the actuators: they go on holding the last valid "
                    "command for the remaining 140 ms, until the hold has "
                    "lasted the 200 ms the twin's vehicle tolerates. "
                    "That is 5.0 m at 25 m/s. The hold never exceeds the "
                    "budget. Seconds without a safe controller now reads "
                    "0.14 and is rising. Single points of failure still "
                    "reads 0, correctly: this took two faults, and the "
                    "counter is about one."
                ),
                expert=(
                    "B faults at +60 ms. safeControllers 0. Hold runs to "
                    "200 ms (budget), 5.0 m. Unsafe time 0.14 s. SPOF "
                    "still 0."
                ),
            ),
        ),
        dict(
            phase="fallback",
            dur=stop_ms,
            channels=["faulted", "faulted"],
            authority="vehicle",
            automated=True,
            kph=0,
            cost=5,
            fallback_m=stop_m,
            label="Last resort: the vehicle's own brake controller stops the car in lane",
            description=L(
                novice=(
                    "With no instructions for 200 thousandths of a second, "
                    "the car's own braking system acts by itself. It is a "
                    "separate, much simpler controller that belongs to "
                    "the car maker, not to the two computers. It cannot "
                    "see the road, so it cannot change lanes or pull over "
                    "to the side. It can do one thing: brake firmly and "
                    "keep the wheels straight. The car slows from 90 "
                    "kilometres an hour to a stop in six and a quarter "
                    "seconds, covering 78 metres. This is a worse ending "
                    "than the happy path, where a working computer chose "
                    "a safe place to stop. The car is now standing in a "
                    "traffic lane. But at every moment something was in "
                    "charge of the brakes, and the car did stop."
                ),
                standard=(
                    "The hold has reached its budget with no valid "
                    "command from either channel, so the vehicle's own "
                    "brake controller takes the last-resort path: an "
                    "in-lane stop at 4 m/s2 with the steering held. From "
                    "25 m/s that takes 6.25 s and 78.1 m. The authority "
                    "ledger gains a fifth row, vehicle, and still sums to "
                    "the elapsed time. Seconds without a safe controller "
                    "ends at 6.39: 0.14 s of hold and 6.25 s of braking "
                    "with no computer aboard. This is not the "
                    "minimal-risk manoeuvre of the happy path. Nothing is "
                    "perceiving the road, so the car cannot pull over; it "
                    "stops where it is. The whole path is this twin's "
                    "illustration and belongs to the vehicle maker."
                ),
                expert=(
                    "Budget expired: brake controller stops in lane, "
                    "4 m/s2, 6.25 s, 78.1 m. Ledger gains a vehicle row. "
                    "Unsafe time 6.39 s."
                ),
            ),
        ),
        dict(
            phase="stopped",
            dur=SECURED_MS,
            channels=["faulted", "faulted"],
            authority="vehicle",
            automated=False,
            kph=0,
            label="Stopped in lane, held by the vehicle, both computers down",
            description=L(
                novice=(
                    "The car is standing still with its brakes held on. "
                    "Both computers are still broken, so it cannot move "
                    "again by itself and it cannot tell where it is "
                    "standing. Someone has to come and deal with it. Add "
                    "up what happened. Two computers failed within a "
                    "sixteenth of a second. The top counter reads 6.39 "
                    "seconds, the time the car was moving with no "
                    "computer fit to drive it. That number was zero on "
                    "the happy path, and it is the honest cost of the "
                    "second failure. What did not fail is the chain of "
                    "command: first computer A, then the held "
                    "instruction, then the car's own brakes. No moment "
                    "was left with nobody in charge."
                ),
                standard=(
                    "Stationary and held by the vehicle. Both channels "
                    "remain faulted, so there is no automated driving "
                    "left and the stopped time is not counted against "
                    "the hero counter, which stays at 6.39 s. The ledger "
                    "closes: A, B, held, nobody and vehicle sum to the "
                    "elapsed time, the nobody column has not grown since "
                    "before the car pulled away, and no automated step "
                    "had authority none. The car is in a live lane, "
                    "which is why this is a last resort and not the "
                    "minimal-risk condition a surviving computer would "
                    "have chosen. NVIDIA publishes nothing about this "
                    "case; every figure is illustrative."
                ),
                expert=(
                    "Stopped in lane, both channels down. Unsafe time "
                    "final 6.39 s. Five-way ledger closes; nobody column "
                    "unchanged since pull-away."
                ),
            ),
        ),
    ]


def rows() -> list[dict]:
    """Every row of the drive: the happy path up to and including cruise,
    then the failure. The happy path's rows are the engine's own."""
    lead = []
    for row in _script():
        lead.append(row)
        if row["phase"] == "cruise":
            break
    return lead + _failure_rows()


def simulate_double_fault(script: list[dict] | None = None) -> list[DoubleFaultState]:
    """The failure trace. The ledger is accumulated over every row from the
    parked vehicle on; the trace begins at ``cruise``."""
    spof = count_single_points_of_failure(ANATOMY.regions)
    trace: list[DoubleFaultState] = []
    elapsed = 0
    ledger = {"a": 0, "b": 0, "held": 0, "none": 0, "vehicle": 0}
    shadow = 0
    gap_ms = 0
    gap_mm = 0
    fallback_m = 0.0
    seen: list[dict] = []
    started = False
    for row in rows() if script is None else script:
        channels = row["channels"]
        dur = row["dur"]
        elapsed += dur
        ledger[row["authority"]] += dur
        seen.append(row)
        if row["automated"]:
            shadow += dur * sum(1 for s in channels if s == "standby")
        if row["authority"] == "held":
            gap_ms += dur
            gap_mm += gap_millimetres(row["kph"], dur)
        fallback_m += row.get("fallback_m", 0.0)
        started = started or row["phase"] == PHASE_ORDER[0]
        if not started:
            continue
        trace.append(
            DoubleFaultState(
                step=len(trace),
                phase=row["phase"],
                label=row["label"],
                description=row["description"],
                active_regions=regions_for(channels, row["authority"]),
                failed_regions=failed_for(channels),
                channel_states=channels,
                authority=row["authority"],
                automated=row["automated"],
                speed_kph=row["kph"],
                safe_controllers=count_safe(channels),
                elapsed_ms=elapsed,
                duration_ms=dur,
                authority_ms_a=ledger["a"],
                authority_ms_b=ledger["b"],
                authority_ms_held=ledger["held"],
                authority_ms_nobody=ledger["none"],
                authority_ms_vehicle=ledger["vehicle"],
                seconds_without_a_safe_controller=unsafe_ms(seen, "hot") / 1000,
                single_points_of_failure=spof,
                handover_gap_ms=gap_ms,
                handover_gap_metres=gap_mm / 1000,
                shadow_ms=shadow,
                fallback_stop_metres=fallback_m,
                cycle_cost=row.get("cost", 1),
            )
        )
    return trace
