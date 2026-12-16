"""Failure scenario: the computer in charge keeps talking, and is wrong.

The happy path and ``doublefault`` are fail-silent: a computer stops and
everyone knows which one. Here channel A goes on sending well-formed steering
commands, with its heartbeat good, that are wrong by a constant sideways
acceleration. The cross-check can see that two commands differ. Two voters
cannot say which of them is wrong, so something else has to: one of three
arbiting rules, or nothing.

The rules are data (``RULES``). All are designs this twin compares, not
anything NVIDIA describes: NVIDIA publishes no mechanism for deciding which of
the two computers is wrong. Every time, distance and acceleration here is an
estimate. The arithmetic is in integer milliseconds and millimetres:

* while the wrong command is obeyed, drift = a t^2 / 2;
* a computer that takes over has to cancel the sideways speed a t; steering
  back at the same size of acceleration, the car gets as far as a t^2;
* the vehicle's own brake controller cannot see the road. Going back to the
  last agreed steering leaves the car pointing a little off its lane, so it
  goes on moving sideways all the way to the stop: a t^2/2 + a t T/2, with T
  the stopping time.

A constant wrong acceleration is the simplest error there is; a real fault may
come and go.

Same purity rule as the engine (AST-checked in ``tests/test_wrong_output.py``):
no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from math import isqrt

from .anatomy import ANATOMY
from .doublefault import SECURED_MS, fallback_stop_mm, fallback_stop_ms
from .engine import (
    CRUISE_KPH,
    HANDOVER_BUDGET_MS,
    _script,
    count_single_points_of_failure,
    failed_for,
    gap_millimetres,
    regions_for,
    unsafe_ms,
)
from .leveling import L
from .models import ArbitingRule, ScenarioInfo, SourceLink, WrongOutputState

SCENARIO_ID = "silent-wrong-answer"
NO_RULE = "none"

#: Estimate: the constant wrong sideways acceleration A's steering commands.
WRONG_ACCEL_MM_S2 = 2_000
#: Estimates: a car 1.9 m wide in a 3.5 m lane, centred.
CAR_WIDTH_MM = 1_900
LANE_WIDTH_MM = 3_500
LANE_MARGIN_MM = (LANE_WIDTH_MM - CAR_WIDTH_MM) // 2
#: Estimate: how long the two commands differ before the cross-check says so.
CROSSCHECK_SEEN_MS = 60
#: Estimate: from a decision to the other channel's commands being accepted.
SWITCH_MS = 20
#: Estimates: the two rules whose decision time is simply assumed.
SELF_CHECK_MS = 80
THIRD_VOTER_MS = 150
#: Estimate: how far from its planned path the plausibility rule lets a car get.
ENVELOPE_MM = 250


def drift_millimetres(ms: int) -> int:
    """Sideways distance after ``ms`` of the wrong command: a t^2 / 2."""
    return WRONG_ACCEL_MM_S2 * ms * ms // 2_000_000


def time_to_drift_ms(mm: int) -> int:
    """Whole milliseconds at which the drift reaches ``mm``."""
    return isqrt(mm * 2_000_000 // WRONG_ACCEL_MM_S2)


def lane_edge_ms() -> int:
    """When an unstopped wrong command has used up the room in the lane."""
    return time_to_drift_ms(LANE_MARGIN_MM)


def corrected_peak_mm(ms: int) -> int:
    """Furthest point if a seeing computer steers back at the same
    acceleration after ``ms`` of the wrong one: a t^2."""
    return WRONG_ACCEL_MM_S2 * ms * ms // 1_000_000


def blind_stop_peak_mm(ms: int, stop_ms: int) -> int:
    """Furthest point if the car is braked to a stop with no way to steer
    back: the drift, plus the sideways speed a t decaying over the stop."""
    return drift_millimetres(ms) + WRONG_ACCEL_MM_S2 * ms * stop_ms // 2_000_000


RULES: dict[str, ArbitingRule] = {
    r.id: r
    for r in (
        ArbitingRule(
            id=NO_RULE,
            name="No arbiting rule: two computers only",
            detect_ms=HANDOVER_BUDGET_MS,
            locates=False,
            how=L(
                novice=(
                    "Nothing decides which computer is wrong. After a fifth "
                    "of a second of disagreement the car's own brakes stop "
                    "listening to both of them."
                ),
                standard=(
                    "Nothing names the wrong channel. After 200 ms of "
                    "unresolved disagreement the vehicle's own controller "
                    "drops both and stops the car."
                ),
                expert="No arbiter: both dropped at 200 ms, blind stop.",
            ),
            cannot_catch=L(
                novice="It never finds out which computer was wrong.",
                standard="It never locates the fault, only the disagreement.",
                expert="Locates nothing.",
            ),
        ),
        ArbitingRule(
            id="self-check",
            name="Self-check: the faulty channel catches itself",
            detect_ms=SELF_CHECK_MS,
            locates=True,
            how=L(
                novice=(
                    "Each computer has a watcher inside it. The broken "
                    "computer's own watcher notices and owns up."
                ),
                standard=(
                    "Each channel's own monitor checks its output. A's "
                    "monitor catches the error and A withdraws."
                ),
                expert="Local monitor on the faulty channel; it withdraws.",
            ),
            cannot_catch=L(
                novice=(
                    "A fault that breaks the watcher too. The watcher runs "
                    "inside the broken computer."
                ),
                standard=(
                    "A fault that takes the monitor with it: the judge is "
                    "part of the broken computer."
                ),
                expert="Common cause with its own monitor.",
            ),
        ),
        ArbitingRule(
            id="plausibility",
            name="Plausibility: a safety stack vetoes what leaves the envelope",
            detect_ms=time_to_drift_ms(ENVELOPE_MM),
            locates=True,
            how=L(
                novice=(
                    "A simpler program on each computer checks every command "
                    "against the road. It refuses one once it would take the "
                    "car more than 25 centimetres off its planned path."
                ),
                standard=(
                    "Each channel's classical safety stack vetoes a command "
                    "that takes the car outside an envelope 250 mm either "
                    "side of the planned path."
                ),
                expert="Classical-stack envelope veto, 250 mm.",
            ),
            cannot_catch=L(
                novice=(
                    "A wrong command that stays close to the planned path. "
                    "It looks allowed."
                ),
                standard=(
                    "A wrong command that stays inside the envelope: it is "
                    "plausible, so nothing vetoes it."
                ),
                expert="Errors inside the envelope.",
            ),
        ),
        ArbitingRule(
            id="third-voter",
            name="Third voter: a small separate judge",
            detect_ms=THIRD_VOTER_MS,
            locates=True,
            how=L(
                novice=(
                    "A third, small judge makes its own rough answer and "
                    "sides with whichever computer is closer to it. "
                    "NVIDIA's material names no such part."
                ),
                standard=(
                    "A small third judge compares both commands with its own "
                    "and outvotes the odd one. Hyperion's material names no "
                    "such part, so it is drawn as a ghost."
                ),
                expert="2-of-3 with a ghost judge; not a named Hyperion part.",
            ),
            cannot_catch=L(
                novice=(
                    "A mistake that two of the three share, such as the same "
                    "bad picture from a camera. Then they agree and are "
                    "wrong together."
                ),
                standard=(
                    "An error two of the three share, such as one bad input "
                    "or one software bug: the majority is then wrong."
                ),
                expert="Common-mode error across two voters.",
            ),
        ),
    )
}

_REPORT = SourceLink(
    label=(
        "NVIDIA Autonomous Vehicles Safety Report, June 2026 edition (PDF): "
        "checks supported by a diverse modular stack; redundant and diverse "
        "functionality"
    ),
    url="https://images.nvidia.com/aem-dam/en-zz/Solutions/auto-self-driving-safety-report.pdf",
)
_HALOS = SourceLink(
    label=(
        "NVIDIA Halos for autonomous vehicles: safety monitors assessing "
        "proposed actions; Halos Classical Stack"
    ),
    url="https://www.nvidia.com/en-us/ai-trust-center/halos/autonomous-vehicles/",
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="One computer is wrong and keeps talking",
    summary=L(
        novice=(
            "This time computer A does not stop. It carries on sending "
            "steering instructions that look normal and are wrong, and it "
            "still says it is healthy. Computer B disagrees. With only two "
            "opinions there is no way to tell from the disagreement which "
            "one is right. Choose a way of deciding and watch how far the "
            "car drifts. NVIDIA publishes no way of deciding this, so the "
            "twin compares possible designs."
        ),
        standard=(
            "Channel A keeps sending well-formed wrong steering commands "
            "with its heartbeat good. The cross-check sees two different "
            "commands, and two voters cannot say which is wrong. Pick an "
            "arbiting rule, or none, and compare the drift against the lane "
            "edge. NVIDIA publishes no arbitration: these are designs the "
            "twin compares, not a description of what Hyperion does."
        ),
        expert=(
            "Fail-wrong on A, heartbeat good. Disagreement detectable, fault "
            "not locatable by two. Compare arbiting rules; all illustrative."
        ),
    ),
    what_fails=(
        "Channel A's steering output, by a constant 2 m/s2 sideways "
        "(estimate). Unstopped, it uses up the 800 mm beside the car in "
        "894 ms, 22 m of road at 90 km/h. Both hero counters stay at zero "
        "and cannot see it."
    ),
    what_holds=(
        "Authority never moves to B just because B says A is wrong. It moves "
        "only when a rule locates the fault. With no rule, both are dropped "
        "and the vehicle's own controller stops the car, which leaves its "
        "lane because nothing can steer it back."
    ),
    basis=(
        "Documented: NVIDIA's safety report says its safety architecture "
        "'guardrails the end-to-end driving model with checks supported by a "
        "diverse modular stack', and the Halos page names a classical stack "
        "beside the AI driving and safety monitors on proposed actions. "
        "Neither says how two computers that disagree decide which is wrong, "
        "and no NVIDIA material read for this twin does. That is not a claim "
        "that Hyperion cannot. The three rules, every time and distance, the "
        "wrong acceleration and the car and lane widths are this twin's "
        "estimates."
    ),
    sources=[_REPORT, _HALOS],
)


def _cruise_row() -> dict:
    return next(r for r in _script() if r["phase"] == "cruise")


def _lead_rows() -> list[dict]:
    """The happy path up to and including cruise."""
    lead = []
    for row in _script():
        lead.append(row)
        if row["phase"] == "cruise":
            return lead
    raise AssertionError("no cruise row")


def _onset_rows(rule: ArbitingRule) -> list[dict]:
    """A's output goes wrong; the cross-check sees it; a decision is awaited."""
    wait = rule.detect_ms - CROSSCHECK_SEEN_MS
    return [
        dict(
            phase="wrong-output", dur=CROSSCHECK_SEEN_MS,
            channels=["driving", "standby"], authority="a",
            automated=True, kph=CRUISE_KPH, wrong=True,
            label="A's steering goes wrong; its heartbeat stays good",
            description=L(
                novice=(
                    "Computer A starts giving a wrong steering instruction: a "
                    "gentle, steady pull to one side. It has not crashed. It "
                    "is still sending instructions on time, and still sending "
                    "the signal that says it is healthy. The brakes and "
                    "steering cannot tell a wrong instruction from a right "
                    "one, so they obey. Computer B, watching the same road, "
                    "works out a different instruction. After 60 "
                    "thousandths of a second the block between the two lanes "
                    "has seen that they differ. The car has moved sideways "
                    "by 3 millimetres. The example numbers are this twin's."
                ),
                plain=(
                    "Channel A starts commanding a steady sideways pull, 2 "
                    "metres per second squared in this example. Its commands "
                    "are well formed and on time and its heartbeat is good, "
                    "so the vehicle obeys them. Channel B computes a "
                    "different command. The cross-check registers the "
                    "difference after 60 ms; the car is 3 mm off its path."
                ),
                standard=(
                    "A fails in the harder way: it keeps sending well-formed, "
                    "wrong steering commands, a constant 2 m/s2 sideways "
                    "(estimate), with its heartbeat good. The actuators have "
                    "no reason to refuse them. B's commands now differ, and "
                    "after 60 ms (estimate) the cross-check says so. Drift is "
                    "a t squared over 2: 3 mm so far."
                ),
                technical=(
                    "A fail-wrong: 2 m/s2 lateral bias, well-formed, "
                    "heartbeat good. Cross-check flags divergence at 60 ms. "
                    "Drift at²/2 = 3 mm."
                ),
                expert="A fail-wrong, heartbeat good. Divergence flagged, 3 mm.",
            ),
        ),
        dict(
            phase="disagree", dur=wait,
            channels=["driving", "standby"], authority="a",
            automated=True, kph=CRUISE_KPH, wrong=True,
            label="Two commands differ; neither side can prove the other wrong",
            description=L(
                novice=(
                    "The two computers now disagree. A says one thing and B "
                    "says another, and both sound sure and both say they are "
                    "healthy. Think of two clocks showing different times: "
                    "you know one is wrong, but the two clocks cannot tell "
                    "you which. So the car does not hand over to B just "
                    "because B says A is wrong. A might be saying the same "
                    "about B. Until something else settles it, A goes on "
                    "steering and the car goes on drifting."
                ),
                plain=(
                    "Both channels are alive and each calls the other's "
                    "command wrong. The disagreement is certain; which side "
                    "is at fault is not. Authority stays where it is while "
                    "the car waits for something other than B's say-so, and "
                    "the drift grows with the square of the wait."
                ),
                standard=(
                    "The cross-check has two well-formed commands and two "
                    "good heartbeats. Detecting disagreement is not locating "
                    "the fault, so authority does not move on B's word: the "
                    "same evidence would let A accuse B. A keeps steering "
                    "while something else decides, and the drift grows as t "
                    "squared."
                ),
                technical=(
                    "Divergence without attribution: two heartbeats, two "
                    "valid commands. No authority transfer on peer "
                    "accusation. A retains authority pending arbitration."
                ),
                expert="Disagreement, no attribution. A retains authority.",
            ),
        ),
    ]


_DECIDE = {
    "self-check": (
        "A's own monitor rejects A's output",
        L(
            novice=(
                "The watcher inside computer A notices that A's own "
                "instruction is wrong, and A steps down. Now there is no "
                "argument to settle. This is quick: 80 thousandths of a "
                "second from the first wrong instruction. But the watcher "
                "lives inside the broken computer. We were lucky that the "
                "fault left it working. The change to computer B takes "
                "another 20 thousandths, during which the wheels keep the "
                "last wrong instruction."
            ),
            plain=(
                "A's internal monitor catches A's error at 80 ms and A "
                "withdraws. It is the fastest of the three rules and the one "
                "that depends most on luck, since the monitor runs on the "
                "faulty computer. B is accepted 20 ms later."
            ),
            standard=(
                "Rule, self-check: A's monitor rejects A's own output 80 ms "
                "after the first wrong command and A withdraws. Fast, but the "
                "judge is part of the broken computer. The 20 ms switch holds "
                "the last accepted command, which is the wrong one. All "
                "estimates."
            ),
            technical=(
                "Self-check fires at 80 ms; A withdraws. 20 ms switch holds "
                "the last (wrong) command."
            ),
            expert="Self-check at 80 ms, 20 ms switch.",
        ),
    ),
    "plausibility": (
        "The safety stack vetoes A: the command leaves the envelope",
        L(
            novice=(
                "A simpler program checks commands against the road itself "
                "instead of against the other computer's opinion. A gentle "
                "pull looks like any lane change at first, so it has to wait "
                "until the car is 25 centimetres off its planned path. That "
                "takes half a second, much the slowest of the three rules. "
                "Then it refuses A. The change to computer B takes another "
                "20 thousandths of a second."
            ),
            plain=(
                "Each channel's safety stack checks commands against an "
                "envelope around the planned path. A gentle pull is within "
                "normal steering at first, so the veto comes only when the "
                "car reaches the 250 mm limit, at 500 ms. It judges A against "
                "the road, not against B's word."
            ),
            standard=(
                "Rule, plausibility: the classical safety stack vetoes A once "
                "its command takes the car 250 mm from the planned path, at "
                "500 ms (computed from the envelope and the pull). The "
                "evidence is the road model, not B's opinion. The price is "
                "time: the car has drifted a quarter of a metre."
            ),
            technical=(
                "Envelope veto at 250 mm, t = sqrt(2d/a) = 500 ms. Attribution "
                "from the road model, not the peer."
            ),
            expert="Envelope veto at 500 ms.",
        ),
    ),
    "third-voter": (
        "The third judge sides with B and A is outvoted",
        L(
            novice=(
                "A third, small judge works out its own rough answer and "
                "compares. B is close to it and A is not, so it is two "
                "against one, 150 thousandths of a second after the first "
                "wrong instruction. This judge is a design idea drawn faintly "
                "on the map. NVIDIA's material names no such part. The "
                "change to computer B takes another 20 thousandths of a "
                "second."
            ),
            plain=(
                "A separate small judge computes its own estimate and votes. "
                "B agrees with it and A does not, so A is outvoted at 150 ms. "
                "The judge is a ghost on the map because Hyperion's published "
                "material names no such part."
            ),
            standard=(
                "Rule, third voter: a small independent judge sides with B at "
                "150 ms (estimate), and two of three name A. It is drawn as a "
                "ghost because NVIDIA's material names no such part. It only "
                "works while its errors are not shared with either computer."
            ),
            technical=(
                "2-of-3 vote resolves at 150 ms. Ghost judge; assumes "
                "independent failure."
            ),
            expert="Outvoted 2-of-3 at 150 ms.",
        ),
    ),
}


def _located_rows(rule: ArbitingRule) -> list[dict]:
    mrm = next(r for r in _script() if r["phase"] == "mrm")
    wrong_ms = rule.detect_ms + SWITCH_MS
    peak = corrected_peak_mm(wrong_ms)
    label, description = _DECIDE[rule.id]
    off = drift_millimetres(wrong_ms)
    return [
        dict(
            phase="decide", dur=SWITCH_MS,
            channels=["faulted", "standby"], authority="held",
            automated=True, kph=CRUISE_KPH, wrong=True,
            label=label, description=description,
        ),
        dict(
            phase="mrm", dur=mrm["dur"], channels=["faulted", "driving"],
            authority="b", automated=True, kph=mrm["kph"],
            cost=mrm.get("cost", 1), peak=peak,
            label="B steers back to the lane, then stops the car",
            description=L(
                novice=(
                    f"Computer B is now in charge. The car was {off} "
                    "millimetres off its path and still moving sideways, so "
                    "it goes further before B can bring it back: "
                    f"{peak} millimetres at the furthest, inside the "
                    f"{LANE_MARGIN_MM} millimetres of room. Then B slows, "
                    "pulls over and stops, as on the happy path."
                ),
                plain=(
                    f"B takes over {off} mm off the path with the car still "
                    "moving sideways. Steering back as hard as A pulled, it "
                    f"reaches {peak} mm before turning, within the "
                    f"{LANE_MARGIN_MM} mm beside the car, then makes the "
                    "minimal-risk stop."
                ),
                standard=(
                    f"B has authority with the car {off} mm off and carrying "
                    "sideways speed. Cancelling it at the same 2 m/s2 (an "
                    f"assumption) takes the car out to {peak} mm, inside the "
                    f"{LANE_MARGIN_MM} mm margin. Then the usual "
                    "minimal-risk manoeuvre."
                ),
                technical=(
                    f"B in authority at {off} mm; equal counter-steer gives "
                    f"a peak of at² = {peak} mm (< {LANE_MARGIN_MM}). MRM."
                ),
                expert=f"B: peak {peak} mm, then MRM.",
            ),
        ),
        dict(
            phase="stopped", dur=SECURED_MS, channels=["faulted", "driving"],
            authority="b", automated=False, kph=0, peak=peak,
            label="Stopped and secured by the computer a rule chose",
            description=L(
                novice=(
                    "The car is stopped. The computer that was wrong is "
                    "still switched on and still says it is healthy; it is "
                    "simply no longer obeyed. The car got home because "
                    "something other than the two computers' argument said "
                    "which one to believe. Each way of saying so has a "
                    "fault it would miss."
                ),
                plain=(
                    "Stopped, with A set aside although it is still sending. "
                    f"The car's furthest point was {peak} mm from its path. "
                    "The outcome depended on having a rule that could name "
                    "A, and each rule has a blind spot."
                ),
                standard=(
                    f"Stationary. Peak offset {peak} mm; A still beats and "
                    "still sends, and is ignored. Seconds without a safe "
                    "controller read 0 throughout, truthfully and "
                    "unhelpfully: B was aboard all along, and the counter "
                    "cannot see a wrong computer in charge."
                ),
                technical=(
                    f"Stopped on B. Peak {peak} mm. Unsafe-time counter 0: "
                    "blind to fail-wrong."
                ),
                expert=f"Stopped on B, peak {peak} mm.",
            ),
        ),
    ]


def _unresolved_rows(rule: ArbitingRule) -> list[dict]:
    stop_ms = fallback_stop_ms()
    wrong_ms = rule.detect_ms
    peak = blind_stop_peak_mm(wrong_ms, stop_ms)
    off = drift_millimetres(wrong_ms)
    stop_m = fallback_stop_mm() / 1000
    return [
        dict(
            phase="fallback", dur=stop_ms, channels=["standby", "standby"],
            authority="vehicle", automated=True, kph=0, cost=5, peak=peak,
            fallback_m=stop_m,
            label="No rule: the vehicle drops both and stops blind",
            description=L(
                novice=(
                    "Nothing can say which computer is wrong, and after 200 "
                    "thousandths of a second the car's own braking system "
                    "stops waiting. It ignores both computers, puts the "
                    "steering back to the last instruction they agreed on, "
                    "and brakes. It cannot see the road. The car is only "
                    f"{off} millimetres off its path, but it is pointing "
                    "slightly to one side, and going straight from there "
                    f"carries it {peak / 1000:.2f} metres over while it "
                    "stops. That is out of its lane."
                ),
                plain=(
                    "With the disagreement unresolved at 200 ms, the "
                    "vehicle's brake controller takes over, returns to the "
                    "last agreed steering and stops. It has no view of the "
                    "road to correct the car's heading, so a drift of "
                    f"{off} mm becomes {peak} mm by the time it stops, past "
                    f"the {LANE_MARGIN_MM} mm beside the car."
                ),
                standard=(
                    "Two voters that disagree leave one move that needs no "
                    "judgement: believe neither. At 200 ms the vehicle's own "
                    "controller returns to the last agreed steering and "
                    f"brakes at 4 m/s2, {stop_m:.1f} m. The car is {off} mm "
                    "off but already heading sideways, and nothing that can "
                    f"see is steering: it ends {peak} mm from its path, "
                    f"beyond the {LANE_MARGIN_MM} mm margin."
                ),
                technical=(
                    "Unresolved at budget: blind stop on last agreed "
                    f"steering. {off} mm plus heading error over "
                    f"{stop_m:.1f} m gives {peak} mm, out of lane."
                ),
                expert=f"Both dropped; blind stop, {peak} mm, out of lane.",
            ),
        ),
        dict(
            phase="stopped", dur=SECURED_MS, channels=["standby", "standby"],
            authority="vehicle", automated=False, kph=0, peak=peak,
            label="Stopped outside the lane, both computers running and unheeded",
            description=L(
                novice=(
                    "The car is stopped, partly outside its lane. Both "
                    "computers are running and both say they are fine. One "
                    "of them was right all along, but the car had no way to "
                    "know which. The top counters still read zero: a good "
                    "computer was aboard the whole time. Having one is not "
                    "the same as knowing which one it is."
                ),
                plain=(
                    f"Stopped {peak} mm from the intended path with both "
                    "computers still running. B was right, and nothing could "
                    "show it. The counters read zero because a good "
                    "controller was aboard, which did not help."
                ),
                standard=(
                    f"Stationary, {peak} mm off the path. Both channels still "
                    "beat. A correct computer was aboard on every step, so "
                    "both hero counters read 0; what was missing was a way "
                    "to tell which one it was."
                ),
                technical=(
                    f"Stopped, {peak} mm offset. Counters 0: redundancy "
                    "present, attribution absent."
                ),
                expert=f"Stopped out of lane, {peak} mm. No attribution.",
            ),
        ),
    ]


def rows(rule_id: str = NO_RULE) -> list[dict]:
    """Every row of the drive under ``rule_id``; raises ``KeyError`` for an
    unknown rule."""
    rule = RULES[rule_id]
    tail = _located_rows(rule) if rule.locates else _unresolved_rows(rule)
    return _lead_rows() + _onset_rows(rule) + tail


def simulate_wrong_output(rule_id: str = NO_RULE) -> list[WrongOutputState]:
    """The trace under one arbiting rule. The ledger is accumulated from the
    parked vehicle on; the trace begins at ``cruise``."""
    spof = count_single_points_of_failure(ANATOMY.regions)
    ledger = {"a": 0, "b": 0, "held": 0, "none": 0, "vehicle": 0}
    trace: list[WrongOutputState] = []
    seen: list[dict] = []
    elapsed = shadow = gap_ms = gap_mm = wrong_ms = peak = 0
    fallback_m = 0.0
    onset = located = started = False
    for row in rows(rule_id):
        channels, dur = row["channels"], row["dur"]
        elapsed += dur
        ledger[row["authority"]] += dur
        seen.append(row)
        if row["automated"]:
            shadow += dur * sum(1 for s in channels if s == "standby")
        if row["authority"] == "held":
            gap_ms += dur
            gap_mm += gap_millimetres(row["kph"], dur)
        if row.get("wrong"):
            onset = True
            wrong_ms += dur
        located = located or "faulted" in channels
        peak = max(peak, row.get("peak", drift_millimetres(wrong_ms)))
        fallback_m += row.get("fallback_m", 0.0)
        started = started or row["phase"] == "cruise"
        if not started:
            continue
        # The truth, not what the vehicle believes: a wrong computer is not
        # a safe controller, whether or not anyone knows which it is.
        safe = 1 if onset else 2
        trace.append(
            WrongOutputState(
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
                safe_controllers=safe,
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
                command_error_mm=drift_millimetres(wrong_ms),
                disagree_ms=wrong_ms,
                peak_offset_mm=peak,
                heartbeats=[True, True],
                fault_located=located,
            )
        )
    return trace
