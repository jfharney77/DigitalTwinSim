"""Failure scenario: the loop overruns, with NVIDIA's own inference figure.

A second pure trace over the same robot-and-module map as
``engine.simulate()``. The happy path closes its 50 ms loop with 39.9 ms
of inference: NVIDIA's published figure for the current GR00T N1.7 with
TensorRT and mixed NVFP4 quantization in MAXN. NVIDIA's table for the older
GR00T N1.6 on the same hardware with TensorRT gives 38 ms for the backbone
and 49 ms for the action head, 92 ms end to end. This trace runs the same
ledger with those two stage times. (The scenario was written on 4 December
2026 against a default that used an independent developer's 41 ms; DCI-020
moved the default the next day and this module's numbers did not change.)

What must still hold, and is computed, not declared: the durations sum
exactly to the time used, the deadline that passes during the action head
is counted, the network-hop counter stays at zero (the loop still closes on
the robot, late), and the cycle ends on a whole tick, two periods after it
began.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is documented and what is not. NVIDIA's: 38 ms and 49 ms on Thor, 92 ms
end to end and 10.9 Hz, and 31 ms for the same model on an RTX 5090, all
from the Isaac-GR00T ``n1d6`` deployment guide. The twin's: the 20 Hz period,
every other stage time, the stage watts, the 30 ms wireless round trip, the
split of the 31 ms between the two remote stages (in the on-board
proportion, 38 : 49), and the rule that a cycle that overruns skips the tick
it missed and waits for the next one. NVIDIA's table also has 5 ms of data
processing; the twin does not add it, because its own sense, ingest and
check stages (5,500 µs, illustrative) stand in the same place. So the twin's
cycle is 94 ms of work where NVIDIA's end-to-end figure is 92 ms.
"""

from __future__ import annotations

from .developer import SCENARIO as DEVELOPER_SCENARIO
from .engine import (
    DECODE_US,
    ENCODE_US,
    ENVELOPE_MAX_W,
    ENVELOPE_MIN_W,
    PERIOD_US,
    POWER_CAPS_W,
    ROUND_TRIP_US,
    _CAP_SOURCES,
    _work_stages,
    network_hops,
)
from .leveling import L
from .models import LoopArithmetic, OverrunState, PowerModeRow, ScenarioInfo, SourceLink

DEFAULT_ID = "loop"
SCENARIO_ID = "loop-overruns"

PHASE_ORDER = ["tick", "sense", "ingest", "reason", "act", "check", "actuate", "wait"]

#: NVIDIA's GR00T N1.6 stage times on Jetson AGX Thor with TensorRT.
NVIDIA_REASON_US = 38_000
NVIDIA_ACT_US = 49_000
#: NVIDIA's end-to-end figure for the same model on a desktop RTX 5090.
NVIDIA_REMOTE_US = 31_000
#: The 31 ms split between the two remote stages in the on-board proportion
#: (38 : 49), rounded to 500 µs. Illustrative: NVIDIA publishes no split.
REMOTE_REASON_US = 13_500
REMOTE_ACT_US = NVIDIA_REMOTE_US - REMOTE_REASON_US

#: GR00T N1.6 predicts 16 actions per call (the default trace's N1.7: 40).
ACTIONS_PER_CHUNK = 16

#: Stages kept from the happy path unchanged, prose included: nothing in
#: them depends on how long the model takes.
_KEPT = ("tick", "sense", "ingest")

_N1D6 = SourceLink(
    label=(
        "NVIDIA Isaac-GR00T repository, n1d6 branch deployment guide — N1.6 "
        "timing table (Thor with TensorRT: backbone 38 ms, action head 49 ms, "
        "92 ms end to end; RTX 5090: 31 ms). Read as raw Markdown, November "
        "27, 2026."
    ),
    url="https://github.com/NVIDIA/Isaac-GR00T/blob/n1d6/scripts/deployment/README.md",
)

LOOP = ScenarioInfo(
    id=DEFAULT_ID,
    name="One control cycle",
    summary=(
        "Eight stages inside one 50 ms period, with the model on the "
        "module's own GPU and no network hop."
    ),
    hero_metric="deadlines missed",
    basis=(
        "The module's specifications are NVIDIA's. The 39.9 ms of "
        "inference is NVIDIA's published figure for GR00T N1.7 on Jetson "
        "AGX Thor with TensorRT and mixed NVFP4 quantization in MAXN, the "
        "fastest configuration it publishes; every other stage time is "
        "illustrative."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The loop overruns",
    summary=(
        "The same cycle with NVIDIA's own published stage times for the "
        "older GR00T N1.6 with plain TensorRT. The work takes 94 ms, the 50 ms deadline passes during the "
        "action head, and the robot acts on every second tick."
    ),
    hero_metric="deadlines missed",
    basis=(
        "Documented: NVIDIA's Isaac-GR00T deployment guide gives GR00T N1.6 "
        "on Jetson AGX Thor with TensorRT 38 ms for the backbone and 49 ms "
        "for the action head, 92 ms end to end (10.9 Hz), and 31 ms on an "
        "RTX 5090. This twin's reading: the 20 Hz period, every other stage "
        "time, the watts, the 30 ms round trip, the split of the 31 ms, and "
        "the rule that an overrunning cycle skips the tick it missed. "
        "NVIDIA's 5 ms of data processing is not added on top of the twin's "
        "own sensing and checking stages, so the work here is 94 ms."
    ),
    sources=[_N1D6],
)

SCENARIOS = [LOOP, SCENARIO, DEVELOPER_SCENARIO]


def _stages() -> list[dict]:
    """The overrunning cycle's stages, before the ledger is run over it."""
    kept = [s for s in _work_stages() if s["phase"] in _KEPT]
    return kept + [
        dict(
            phase="reason",
            label="The backbone runs, at NVIDIA's own figure",
            description=L(
                novice=(
                    "Now the AI model starts work on the robot's own "
                    "graphics chip. The first half of the model looks at "
                    "the camera pictures and the instruction and works out "
                    "what is going on. In the main story this takes under 14 "
                    "thousandths of a second: NVIDIA's figure for its "
                    "newest model, squeezed into a compact number format. "
                    "NVIDIA's published figure for the model before it, "
                    "without that squeezing, on this same computer is 38. "
                    "This story uses that one. When this "
                    "stage ends, 42 of the 50 thousandths are gone, with "
                    "the slower half of the model still to run. Nothing "
                    "has been missed yet, and no radio link is involved."
                ),
                standard=(
                    "The vision-language backbone runs on the module's "
                    "GPU. The happy path charges it 13,600 µs, NVIDIA's "
                    "figure for GR00T N1.7 with mixed NVFP4 quantization. "
                    "NVIDIA's Isaac-GR00T deployment guide gives 38 ms for "
                    "the older GR00T N1.6 on Jetson AGX Thor with "
                    "TensorRT, and this trace uses that: 38,000 µs. The running total is 42,000 µs of "
                    "50,000, with the action head still to come. Deadlines "
                    "missed: 0 so far. Network hops: 0. The offloaded "
                    "ledger beside it uses NVIDIA's 31 ms for an RTX 5090, "
                    "split 13,500 and 17,500 µs (the split is illustrative)."
                ),
                expert=(
                    "Backbone 38,000 µs (NVIDIA, N1.6, TensorRT). Cum. "
                    "42,000 of 50,000. 0 missed, 0 hops."
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["wifi", "round-trip", "remote-gpu"],
            us=NVIDIA_REASON_US, watts=118, cost=4,
            cf_us=ENCODE_US + ROUND_TRIP_US // 2 + REMOTE_REASON_US,
        ),
        dict(
            phase="act",
            label="The action head overruns the period",
            description=L(
                novice=(
                    "The second half of the model turns that understanding "
                    "into sixteen movements for the joints. NVIDIA's "
                    "figure for it is 49 thousandths of a second. It "
                    "started with 8 left. So the metronome ticks while the "
                    "model is still working, and the deadline is missed. "
                    "The counter that was meant to stay at zero now reads "
                    "1. Nothing is hidden: when this stage ends the trip "
                    "has used 91 thousandths, 41 more than it was allowed. "
                    "The robot does not fall over at that instant. It "
                    "keeps following the movements it was given last "
                    "time, which are getting stale. The other counter "
                    "still reads zero, because the work never left the "
                    "robot."
                ),
                standard=(
                    "The action head runs on the same GPU. NVIDIA's figure "
                    "is 49 ms, so the stage is 49,000 µs and the running "
                    "total reaches 91,000 µs. The 50,000 µs deadline passes "
                    "8,000 µs into the stage. Deadlines missed: 1, computed "
                    "the moment the total passes the period, and the "
                    "overrun so far is 41,000 µs. Network hops stay at 0: "
                    "the loop still closes on the robot, late. Until a new "
                    "chunk arrives the robot keeps executing the last one "
                    "(16 targets), which is the twin's reading of how an "
                    "action chunk is used. The offloaded ledger reaches "
                    "69,000 µs and has missed the same deadline, after two "
                    "hops. This is the longest stage."
                ),
                expert=(
                    "Action head 49,000 µs (NVIDIA). Cum. 91,000; deadline "
                    "passed at +8,000. Missed 1, overrun 41,000 µs, 0 "
                    "hops. Max dwell."
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["remote-gpu", "round-trip", "wifi"],
            us=NVIDIA_ACT_US, watts=112, cost=5,
            cf_us=REMOTE_ACT_US + ROUND_TRIP_US // 2 + DECODE_US,
        ),
        dict(
            phase="check",
            label="The real-time cores check a late chunk",
            description=L(
                novice=(
                    "The sixteen movements still have to be checked before "
                    "they are used. Ordinary hand-written software on the "
                    "processor cores makes sure no joint is asked to bend "
                    "too far or too fast. Being late does not excuse this "
                    "step, so it runs as usual and takes two thousandths "
                    "of a second. The trip has now used 93. The check "
                    "cannot tell that the movements were worked out from "
                    "pictures that are by now almost a tenth of a second "
                    "old. That is the real price of the overrun."
                ),
                standard=(
                    "The limit check runs exactly as on the happy path: "
                    "deterministic code on the real-time CPU cores clamps "
                    "the 16 targets to joint limits. 2,000 µs "
                    "(illustrative), for 93,000 µs in all, 43,000 past the "
                    "deadline. The check is not skipped to save time. It "
                    "bounds what the joints are asked to do; it cannot "
                    "make up for sensor data that is 93 ms old."
                ),
                expert=(
                    "RT-core limit check, 2,000 µs. Cum. 93,000; overrun "
                    "43,000."
                ),
            ),
            active_regions=["cpu", "lpddr5x"],
            cf_regions=["cpu", "lpddr5x"],
            us=2_000, watts=62, cost=1,
        ),
        dict(
            phase="actuate",
            label="Joint targets leave, 44 ms after the deadline",
            description=L(
                novice=(
                    "The first of the checked movements finally goes out "
                    "to the joints over the robot's own wiring. The trip "
                    "has taken 94 thousandths of a second. It was allowed "
                    "50. Add up the seven stages and you get exactly 94, "
                    "with nothing left out or rounded away. One deadline "
                    "was missed and it is on the counter. The version with "
                    "the far-away computer got its answer out sooner, at "
                    "72, because NVIDIA's figure for the big desktop chip "
                    "is much shorter. It still missed the same deadline, "
                    "and it needed two trips over a radio link to do it."
                ),
                standard=(
                    "The first targets leave on the CAN bus. 1,000 µs "
                    "(illustrative); the work is done at 94,000 µs, 44,000 "
                    "past the deadline. The seven durations sum to exactly "
                    "94,000 µs. With NVIDIA's own figures on both sides, "
                    "the offloaded cycle finishes at 72,000 µs: sooner "
                    "than the robot's own GPU, still one deadline missed, "
                    "and two network hops inside the loop. Neither closes "
                    "at 20 Hz."
                ),
                expert=(
                    "CAN out at 94,000 µs. Overrun 44,000. Σ work = "
                    "94,000. CF 72,000, missed 1, 2 hops."
                ),
            ),
            active_regions=["cpu", "can", "actuators"],
            cf_regions=["cpu", "can", "actuators"],
            us=1_000, watts=50, cost=2,
        ),
    ]


_WAIT = dict(
    phase="wait",
    label="Waiting for the next tick: every second one",
    description=L(
        novice=(
            "The trip is over, but the next one cannot start straight "
            "away. A new trip starts on a tick of the metronome, and the "
            "tick at 50 went by while the model was busy. The next is at "
            "100, six thousandths of a second from now, so the computer "
            "waits. One trip has used two ticks. The robot is deciding "
            "ten times a second, not twenty. Every thousandth is "
            "accounted for: 94 of work and 6 of waiting make exactly 100. "
            "This is why the main story names its conditions. It "
            "uses NVIDIA's newer model in its fastest published setup, "
            "just under 40, which fits. This older model, set up the "
            "ordinary way, does not."
        ),
        standard=(
            "The cycle that overran cannot start again until a tick. The "
            "tick at 50,000 µs was missed, so the next start is at "
            "100,000 µs and the module idles for 6,000 µs. The ledger "
            "closes exactly: 94,000 of work plus 6,000 of waiting is two "
            "periods. One deadline was missed and counted, no hop was "
            "taken, and the loop runs at 10 Hz where 20 was asked for. "
            "Skipping the missed tick is the twin's rule; NVIDIA quotes "
            "10.9 Hz for the model running back to back. NVIDIA's later "
            "GR00T N1.7 figure on this module, 39.9 ms with TensorRT and "
            "mixed NVFP4 in MAXN, is what the default trace uses, and it "
            "fits the period."
        ),
        expert=(
            "Idle 6,000 µs to the tick at 100,000. Σ = 2 periods. Missed "
            "1, hops 0, effective 10 Hz."
        ),
    ),
    active_regions=["power-tree", "battery"],
    cf_regions=["power-tree", "battery"],
    watts=42, cost=2,
)


# --- pure arithmetic --------------------------------------------------------

def missed(cumulative_us: int, period_us: int = PERIOD_US) -> int:
    """Deadlines a running total has passed: the period boundaries strictly
    before it. Ending exactly on a tick has not missed that tick."""
    return max(cumulative_us - 1, 0) // period_us


def periods_used(cumulative_us: int, period_us: int = PERIOD_US) -> int:
    """Whole periods a cycle that has run this long occupies."""
    return missed(cumulative_us, period_us) + 1


def work_us() -> int:
    return sum(s["us"] for s in _stages())


def offloaded_work_us() -> int:
    return sum(s.get("cf_us", s["us"]) for s in _stages())


def _ledger() -> list[dict]:
    """Every stage, the wait derived so the cycle ends on a tick."""
    stages = _stages()
    work = sum(s["us"] for s in stages)
    cf_work = sum(s.get("cf_us", s["us"]) for s in stages)
    end = periods_used(work) * PERIOD_US
    stages.append(dict(_WAIT, us=end - work, cf_us=end - cf_work))
    return stages


def simulate_loop_overruns() -> list[OverrunState]:
    """One overrunning control cycle as pure data, both ledgers run over it."""
    states: list[OverrunState] = []
    elapsed = 0
    energy = 0
    hops = 0
    cf_elapsed = 0
    cf_hops = 0
    for i, s in enumerate(_ledger()):
        cumulative = elapsed + s["us"]
        energy += s["watts"] * s["us"]
        hops += network_hops(s["active_regions"])
        cf_us = s.get("cf_us", s["us"])
        cf_elapsed += cf_us
        cf_hops += network_hops(s["cf_regions"])
        states.append(
            OverrunState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                elapsed_us=elapsed,
                duration_us=s["us"],
                cumulative_us=cumulative,
                slack_us=max(PERIOD_US - cumulative, 0),
                deadlines_missed=missed(cumulative),
                network_hops_in_loop=hops,
                module_watts=s["watts"],
                energy_uj=energy,
                cf_duration_us=cf_us,
                cf_cumulative_us=cf_elapsed,
                cf_overrun_us=max(cf_elapsed - PERIOD_US, 0),
                cf_deadlines_missed=missed(cf_elapsed),
                cf_network_hops=cf_hops,
                cycle_cost=s["cost"],
                overrun_us=max(cumulative - PERIOD_US, 0),
                periods_used=periods_used(cumulative),
            )
        )
        elapsed = cumulative
    return states


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def _work_us_at_cap(cap_watts: int) -> int:
    """The engine's cap model over this trace's stages."""
    total = 0
    for s in _stages():
        if s["watts"] > cap_watts:
            total += _ceil_div(s["us"] * s["watts"], cap_watts)
        else:
            total += s["us"]
    return total


def arithmetic() -> LoopArithmetic:
    """The sums behind the failure trace, in the happy path's shape."""
    trace = simulate_loop_overruns()
    energy = trace[-1].energy_uj
    inference = NVIDIA_REASON_US + NVIDIA_ACT_US
    total = offloaded_work_us()
    return LoopArithmetic(
        period_us=PERIOD_US,
        rate_hz=1_000_000 / PERIOD_US,
        work_us=work_us(),
        slack_us=max(PERIOD_US - work_us(), 0),
        onboard_inference_us=inference,
        remote_inference_us=NVIDIA_REMOTE_US,
        codec_us=ENCODE_US + DECODE_US,
        round_trip_us=ROUND_TRIP_US,
        offloaded_total_us=total,
        offloaded_overrun_us=max(total - PERIOD_US, 0),
        break_even_round_trip_us=max(PERIOD_US - (total - ROUND_TRIP_US), 0),
        energy_per_cycle_uj=energy,
        average_watts=round(energy / trace[-1].cumulative_us, 2),
        envelope_min_watts=ENVELOPE_MIN_W,
        envelope_max_watts=ENVELOPE_MAX_W,
        actions_per_chunk=ACTIONS_PER_CHUNK,
        power_modes=[
            PowerModeRow(
                cap_watts=cap,
                work_us=_work_us_at_cap(cap),
                fits_period=_work_us_at_cap(cap) <= PERIOD_US,
                max_rate_hz=round(1_000_000 / _work_us_at_cap(cap), 2),
                source=_CAP_SOURCES.get(
                    cap, "illustrative cap (bottom of NVIDIA's range; no stock mode)"
                ),
            )
            for cap in POWER_CAPS_W
        ],
    )
