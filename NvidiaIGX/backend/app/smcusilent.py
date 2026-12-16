"""Failure scenario: the safety microcontroller itself goes silent.

A second pure trace over the same map as ``engine.simulate()``. The happy
path hangs the AI stack and shows the safety chain stopping the machine.
This trace does the opposite: the AI stack stays healthy and keeps showing
frames, and the last active part of the safety chain, the safety MCU,
stops. The machine stops anyway, because in this twin the stop output does
not carry a command to stop. It carries a permit to run, which the safety
MCU has to keep refreshing. When the refreshes stop arriving, the permit
lapses and the machine's drive removes torque. The mass then takes the same
mechanical stage as on the happy path (``app/motion.py``) to come to rest.

Nothing is typed in. ``run_permit_held`` walks the anatomy's ``requires``
graph from the stop output with the engine's own ``requirements``: the
permit is held while everything the output needs is healthy. Run with the
other kind of output, one that has to be actively commanded to stop
(``output="command"``), the same model never stops the machine. Run with
the AI stack hung as well, it stops at the same millisecond: the AI stack
is not in the calculation.

What is sourced and what is not. NVIDIA documents the parts: a safety MCU
on the carrier board that works with the SoC to monitor faults and trigger
safety responses, and (for IGX Orin) one that is always on and controls
power and recovery pins. NVIDIA publishes no stop circuit for IGX Thor and
nothing about the safety MCU failing. The run permit, its refresh period
and window, and every millisecond are this twin's illustration. Wiring a
stop so that losing the signal stops the machine is ordinary machine-safety
practice (the de-energise-to-trip principle) and is the integrator's
design, not NVIDIA's.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    FRAME_LEDGER,
    GLASS_TO_GLASS_MS,
    HEARTBEAT_PERIOD_MS,
    HEARTBEATS_IN_WINDOW,
    STOP_LEDGER,
    actions_depending_on_ai,
    ai_stack_regions,
    requirements,
)
from .leveling import L
from .motion import DEFAULT_MACHINE, motion
from .models import Link, MachineSpec, ScenarioInfo, SilentLedgerLine, SilentState, SourceLink

SCENARIO_ID = "safety-mcu-heartbeat-lost"
DEFAULT_ID = "frame"

PHASE_ORDER = ["running", "silent", "lapse", "safe", "display"]

#: The part that stops.
SILENT_REGION = "smcu"

#: Illustrative: the run permit is refreshed once per heartbeat period, and
#: it lapses after the same number of missed refreshes as the happy path's
#: heartbeat window. Both figures are the engine's.
PERMIT_PERIOD_MS = HEARTBEAT_PERIOD_MS
REFRESHES_IN_WINDOW = HEARTBEATS_IN_WINDOW
PERMIT_WINDOW_MS = PERMIT_PERIOD_MS * REFRESHES_IN_WINDOW

#: The drive removing torque: the engine's own stop-ledger line.
_ACTUATE = next(line for line in STOP_LEDGER if line.id == "actuate")

#: The scenario's stop ledger: no stage on the board decides anything.
SILENT_STOP_LEDGER: list[SilentLedgerLine] = [
    SilentLedgerLine(
        id="lapse", label="Run permit lapses: three refreshes missed",
        ms=PERMIT_WINDOW_MS, phase="lapse",
    ),
    SilentLedgerLine(id="actuate", label=_ACTUATE.label, ms=_ACTUATE.ms, phase="safe"),
]
SILENT_STOP_MS = sum(line.ms for line in SILENT_STOP_LEDGER)  # 40


def run_permit_held(
    failed: set[str], links: list[Link] | None = None, output: str = "permit"
) -> bool:
    """Whether the machine is still being told it may run.

    ``output="permit"`` is this twin's stop output: a permit that is fresh
    only while the output and everything it requires are healthy.
    ``output="command"`` is the counterfactual: a line that stays in its
    run state until something healthy commands a stop, so a silent safety
    MCU leaves it where it was."""
    if output == "command":
        return True
    graph = ANATOMY.links if links is None else links
    needs = {"safe-stop"} | requirements("safe-stop", graph)
    return not (needs & failed)


def frame_regions(ms_in_flight: int) -> list[str]:
    """The frame-path regions working ``ms_in_flight`` into a frame, read
    off the engine's frame ledger."""
    by_stage = {
        "capture": ["camera"],
        "ingest": ["sensor-bridge", "connectx", "memory"],
        "preprocess": ["ccplex", "gpu", "memory"],
        "infer": ["ccplex", "gpu", "memory"],
        "render": ["ccplex", "dgpu"],
        "display": ["dgpu", "display"],
    }
    start = 0
    for line in FRAME_LEDGER:
        if start <= ms_in_flight < start + line.ms:
            return by_stage[line.id]
        start += line.ms
    return by_stage["display"]


_BRIEF = SourceLink(
    label=(
        "NVIDIA: IGX safety product brief, February 2026 (PDF): the safety "
        "MCU works with the SoC to monitor faults and trigger safety "
        "responses; heartbeat at various layers"
    ),
    url="https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf",
)
_ORIN_MCU = SourceLink(
    label=(
        "NVIDIA docs: IGX Orin product specification, safety MCU (Internet "
        "Archive copy of June 2023): always on, power and recovery pins"
    ),
    url="https://web.archive.org/web/20230607184250/https://docs.nvidia.com/igx-orin/product-specification/latest/safety-mcu.html",
)

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    name="The AI stack hangs (the happy path)",
    summary=(
        "One frame from camera to display, then the AI stack hangs and "
        "the safety island and safety MCU stop the machine anyway."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The safety MCU goes silent",
    summary=L(
        novice=(
            "On the happy path the big processors freeze and the small "
            "safety chip stops the machine. Here it is the other way "
            "round. The big processors are fine and keep showing "
            "pictures. The small safety chip, the one that is supposed to "
            "do the stopping, is the part that dies. The machine still "
            "stops, because of how the stop wire is used: the chip has to "
            "keep saying it is safe to run, and when it goes quiet the "
            "machine takes the silence as stop. This wiring is this "
            "twin's illustration and not a published NVIDIA design."
        ),
        standard=(
            "The AI stack stays healthy and the safety MCU stops "
            "answering. In this twin the stop output carries a run permit "
            "that the safety MCU refreshes every 10 ms. Three missed "
            "refreshes and the permit lapses; the drive removes torque 40 "
            "ms after the MCU went silent, and the brake brings the axis to "
            "rest at 240 ms. The frame in flight still reaches the display "
            "in 46 ms. Illustrative: NVIDIA publishes no stop circuit for "
            "IGX Thor."
        ),
        expert=(
            "sMCU silent, AI stack healthy. Run permit lapses after 3 "
            "missed 10 ms refreshes; torque off at +40 ms, standstill "
            "+240 ms. Frame still 46 ms. Illustrative."
        ),
    ),
    what_fails=(
        "The safety MCU, the last active part before the stop wire, goes "
        "silent. Nothing on the board can command a stop any more, and "
        "the machine is shut down while the application is still working, "
        "so availability is lost."
    ),
    what_holds=(
        "The drive removes torque 40 ms after the safety MCU goes silent, "
        "by the permit lapsing and not by a command; the axis is at rest "
        "200 ms later (an estimate). The AI stack's health is "
        "irrelevant to that: it is running throughout, the same stop "
        "happens with it hung, and the count of safety actions depending "
        "on the AI stack stays 0."
    ),
    basis=(
        "Documented: NVIDIA's safety brief says the safety MCU on the "
        "carrier board works with the SoC to monitor faults and trigger "
        "safety responses, and the IGX Orin specification calls its "
        "safety MCU always on. NVIDIA publishes no stop circuit for IGX "
        "Thor and nothing about the safety MCU failing. This twin's "
        "illustration: a stop output that carries a run permit, its 10 ms "
        "refresh, the three-refresh window and every millisecond. Making "
        "the loss of a signal mean stop is ordinary machine-safety "
        "practice and is the integrator's design."
    ),
    sources=[_BRIEF, _ORIN_MCU],
)

SCENARIOS = [DEFAULT, SCENARIO]


def simulate_smcu_silent(
    links: list[Link] | None = None,
    output: str = "permit",
    ai_stack_hung: bool = False,
    machine: MachineSpec = DEFAULT_MACHINE,
) -> list[SilentState]:
    """The failure trace. ``output`` and ``ai_stack_hung`` exist for the
    tests: a commanded stop output never stops the machine, and hanging the
    AI stack as well changes no number in the stop."""
    graph = ANATOMY.links if links is None else links
    depending = actions_depending_on_ai(graph)
    ai_hung = ai_stack_regions() if ai_stack_hung else []
    states: list[SilentState] = []
    clock = 0

    def add(
        *,
        phase: str,
        label: str,
        description: str,
        stage_ms: int,
        in_flight: int,
        frames: int,
        safety_regions: list[str],
        silent: bool,
        missed: int = 0,
        stop_ms: int = 0,
        actuated: bool = False,
        cycle_cost: int = 1,
    ) -> None:
        nonlocal clock
        clock += stage_ms
        failed = ({SILENT_REGION} if silent else set()) | set(ai_hung)
        # The permit can only be judged stale once a whole window of
        # refreshes has been missed.
        held = run_permit_held(failed, graph, output) or missed < REFRESHES_IN_WINDOW
        asserted = not held
        mech = motion(machine, SILENT_STOP_MS) if actuated and asserted else None
        frame = [] if ai_stack_hung else frame_regions(in_flight)
        active = [*frame, *[r for r in safety_regions if r not in frame]]
        states.append(
            SilentState(
                step=len(states),
                phase=phase,
                label=label,
                description=description,
                active_regions=[r for r in active if r not in failed],
                hung_regions=sorted(failed, key=[r.id for r in ANATOMY.regions].index),
                stage_ms=stage_ms,
                glass_to_glass_ms=0 if ai_stack_hung else in_flight,
                frames_displayed=1 if ai_stack_hung else frames,
                ai_path_alive=not ai_stack_hung,
                heartbeats_missed=0,
                stop_latency_ms=stop_ms,
                safe_stop_asserted=asserted,
                machine_moving=mech is None or mech.standstill_ms > stop_ms,
                torque_removed_ms=mech.torque_removed_ms if mech else None,
                standstill_ms=mech.standstill_ms if mech else None,
                coast_mm=mech.coast_mm if mech else None,
                safety_actions_depending_on_ai_stack=depending,
                elapsed_ms=clock,
                cycle_cost=cycle_cost,
                smcu_alive=not silent,
                permit_refreshes_missed=missed,
                run_permit_held=held,
            )
        )

    add(
        phase="running",
        label="Running: a frame on the display, the run permit fresh",
        stage_ms=GLASS_TO_GLASS_MS, in_flight=GLASS_TO_GLASS_MS, frames=1,
        safety_regions=["fsi", "smcu", "safe-stop", "machine", "power"],
        silent=False,
        description=L(
            novice=(
                "Everything is working. A picture has just travelled from "
                "the camera to the screen along the top row, which took 46 "
                "thousandths of a second. Along the bottom row the safety "
                "parts are doing their quiet job. Look at the small chip "
                "called the Safety MCU and the stop output beside it. In "
                "this twin that output does not wait for an order to stop "
                "the machine. It works the other way round. Every 10 "
                "thousandths of a second the Safety MCU sends a fresh "
                "message that means it is still safe to run, and the "
                "machine only keeps moving while those messages keep "
                "coming. Think of a train driver who must keep pressing a "
                "pedal for the train to keep going."
            ),
            standard=(
                "The system is running. One frame has crossed from glass "
                "to glass in 46 ms, and the machine is moving. In this "
                "twin the stop output carries a run permit: the safety "
                "MCU refreshes it every 10 ms, and the machine's drive "
                "runs only while the permit is fresh. That is a property "
                "of the stop circuit, which is the integrator's design; "
                "NVIDIA publishes none for IGX Thor. The permit is held "
                "because everything the output requires is healthy."
            ),
            expert=(
                "Running. Frame 46 ms. Stop output is a run permit, "
                "refreshed by the sMCU every 10 ms. Permit held."
            ),
        ),
    )
    add(
        phase="silent",
        label="The safety MCU goes silent: the first refresh is missed",
        stage_ms=PERMIT_PERIOD_MS, in_flight=PERMIT_PERIOD_MS, frames=1,
        safety_regions=["fsi", "safe-stop", "machine", "power"],
        silent=True, missed=1, stop_ms=PERMIT_PERIOD_MS,
        cycle_cost=3,
        description=L(
            novice=(
                "The Safety MCU stops. Perhaps its program has crashed, "
                "perhaps the chip has failed; it is drawn with a dashed "
                "outline. This is the part that was supposed to stop the "
                "machine in an emergency, so the obvious worry is that "
                "now nothing can. Notice what has not happened. The big "
                "processors on the top row have not noticed anything. A "
                "new picture is on its way from the camera exactly as "
                "before. And no alarm has been raised, because the chip "
                "that would raise it is the one that is gone. The only "
                "sign is an absence: the message saying it is safe to run "
                "was due, and it did not come. The machine is still "
                "moving, because one missed message could be a hiccup."
            ),
            standard=(
                "The safety MCU stops answering. It was the last active "
                "part before the stop wire, so no part of the board can "
                "now command a stop: the safety island's decision reaches "
                "the output only through the MCU. The AI stack is "
                "unaffected and a new frame is 10 ms into its path. The "
                "first refresh of the run permit has been missed. One "
                "missed refresh is inside the window, so the permit still "
                "counts as held and the machine is moving."
            ),
            expert=(
                "sMCU silent at t0. +10 ms: 1 refresh missed, permit "
                "still held, AI stack healthy, machine moving."
            ),
        ),
    )
    add(
        phase="lapse",
        label="Three refreshes missed: the run permit lapses",
        stage_ms=PERMIT_WINDOW_MS - PERMIT_PERIOD_MS, in_flight=PERMIT_WINDOW_MS, frames=1,
        safety_regions=["fsi", "safe-stop", "power"],
        silent=True, missed=REFRESHES_IN_WINDOW, stop_ms=PERMIT_WINDOW_MS,
        cycle_cost=5,
        description=L(
            novice=(
                "Two more messages fail to arrive. Three in a row is the "
                "limit. The machine's own drive now treats the permission "
                "to run as expired. Nobody decided this. No chip on the "
                "board worked out that something was wrong and sent a "
                "stop order, because the chip that sends orders is dead. "
                "The stop happens because a message that had to keep "
                "coming stopped coming. That is the whole trick, and it "
                "is why a dead safety chip is a nuisance and not a "
                "danger. Meanwhile the top row carries on. The picture "
                "that set off from the camera 30 thousandths of a second "
                "ago is being drawn, by processors that have no idea any "
                "of this is happening."
            ),
            standard=(
                "30 ms after the MCU went silent, three refreshes have "
                "been missed and the run permit lapses. The safe-stop "
                "state is now asserted, by absence: the output requires "
                "the safety MCU, the MCU is not healthy, so the permit "
                "cannot be fresh. No stage on the board decided or drove "
                "anything, which is why this ledger has no decide and no "
                "output line. The AI stack is running and the frame in "
                "flight is 30 ms along. The 10 ms period and the "
                "three-refresh window are illustrative."
            ),
            expert=(
                "+30 ms: 3 refreshes missed, permit lapsed, stop asserted "
                "by absence. No decision stage. AI stack healthy."
            ),
        ),
    )
    add(
        phase="safe",
        label="Torque removed; the AI stack never noticed",
        stage_ms=_ACTUATE.ms, in_flight=PERMIT_WINDOW_MS + _ACTUATE.ms, frames=1,
        safety_regions=["fsi", "safe-stop", "machine", "bmc", "power"],
        silent=True, missed=REFRESHES_IN_WINDOW, stop_ms=SILENT_STOP_MS,
        actuated=True, cycle_cost=2,
        description=L(
            novice=(
                "The drive removes power from the motor, which takes "
                "another 10 thousandths of a second: 40 from the safety "
                "chip dying to the force coming off. The arm is still "
                "moving. Its brake clamps and brings it to rest 200 "
                "thousandths of a second later, an estimate. The counter at "
                "the top still reads zero, as it should: no safety action "
                "depends on the big processors, and this stop did not even "
                "depend on the safety chip being alive. It depended on the "
                "chip being unable to pretend. There is a price. The machine "
                "is shut down although nothing dangerous was happening, and "
                "it stays down until someone restarts or replaces the safety "
                "chip. A separate management chip on the board can reset it."
            ),
            standard=(
                "The drive removes torque in 10 ms, 40 ms after the safety "
                "MCU went silent: 30 ms for the permit to lapse plus 10 ms "
                "to actuate. The axis is still moving; its holding brake "
                "brings it to rest at 240 ms, 120 mm after the drive let go "
                "(estimates). Safety actions depending on the AI stack is 0, "
                "computed from the same graph as on the happy path. The cost "
                "is availability. The process was healthy and is shut down, "
                "and it stays down until the safety MCU answers again; the "
                "BMC, which manages the MCU, can reset or reflash it. A "
                "failed safety part has cost uptime and has not cost safety."
            ),
            expert=(
                "+40 ms: torque removed. Ledger 30 + 10. Standstill +240 ms, "
                "120 mm (estimates). Hero counter 0. Cost: availability "
                "until the sMCU is reset via the BMC."
            ),
        ),
    )
    add(
        phase="display",
        label="The frame reaches the display: the AI stack is still healthy",
        stage_ms=GLASS_TO_GLASS_MS - PERMIT_WINDOW_MS - _ACTUATE.ms,
        in_flight=GLASS_TO_GLASS_MS, frames=2,
        safety_regions=["fsi", "safe-stop", "bmc", "power"],
        silent=True, missed=REFRESHES_IN_WINDOW, stop_ms=SILENT_STOP_MS,
        actuated=True,
        description=L(
            novice=(
                "Six thousandths of a second later the picture that was "
                "on its way arrives on the screen. It took 46, exactly "
                "what the first one took. The top row was healthy before "
                "the safety chip died, while it was dying and after the "
                "drive let go. The arm is still braking. Put this beside "
                "the happy path. There the big processors froze and the "
                "torque came off. Here the big processors are perfectly "
                "well and the torque came off. Whether it does not depend on "
                "how the big processors are doing, in either direction. "
                "That separation is what the board is built to provide. "
                "The exact wiring and every timing here are this twin's "
                "illustration."
            ),
            standard=(
                "The frame that was in flight when the safety MCU went "
                "silent reaches the display 46 ms after it left the "
                "sensor, the same glass-to-glass time as the first. Two "
                "frames displayed, the AI stack alive on every step, torque "
                "off and the axis still braking. On the happy path the AI "
                "stack was hung and the torque came off; here it is "
                "healthy and the torque came off. The stop is independent of the AI "
                "stack's health in both directions, and the tests run "
                "this trace with the AI stack hung to show the stop "
                "lands on the same millisecond. The permit, its timing "
                "and the stop circuit are illustrative."
            ),
            expert=(
                "Frame 2 displayed at 46 ms g2g. AI stack alive "
                "throughout; torque off, still braking. Stop independent of AI "
                "health both ways."
            ),
        ),
    )
    return states
