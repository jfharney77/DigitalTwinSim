"""The narrated tour of a DDR5 RDIMM: pure data.

Seven beats over the module map, pinned to the default trace. The signature
beat, ``one-module-two-channels``, points at the ``two-at-once`` step: a
second cache line on subchannel B in the same burst time. Every number is
read from the engine here. Pure (AST-checked).

Layers: 0 the edge and the helper chips; 1 the RCD; 2 the DRAMs.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import EDGES, SENSORS, SIDE_A, SIDE_B, simulate
from .leveling import L
from .models import ModuleAnatomy

SIGNATURE_STEP_ID = "one-module-two-channels"
_LAYERS = {"connector": 0, "power": 0, "management": 0, "buffer": 1, "memory": 2, "ecc-memory": 2}


def layer_map(anatomy: ModuleAnatomy) -> dict[str, int]:
    return {r.id: _LAYERS[r.kind] for r in anatomy.regions}


def build_tour(anatomy: ModuleAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    power, rails, _, _, one, two, peak = simulate()
    burst = f"{one.burst_ns:g}"
    sub, full = f"{one.delivered_gbs:g}", f"{two.peak_gbs:g}"
    volts = f"{rails.dram_volts:g}"

    steps = [
        TourStep(
            id="a-stick-of-memory",
            title="One server memory module",
            script=L(
                novice=(
                    "This is one stick of DDR5 server memory, seen from the front with its gold contacts at the "
                    "bottom. Most of it is memory chips. A few smaller chips do other jobs: one makes power, one "
                    "describes the stick, one passes on commands, and two measure temperature. We will visit "
                    "each, then watch the stick answer two requests at once."
                ),
                standard=(
                    "A 64 GB DDR5 RDIMM, front face, edge at the bottom: forty DRAMs, the PMIC, the SPD hub, two "
                    "temperature sensors and the RCD in the middle. The left half and the right half are "
                    "separate channels; the tour ends on why that matters."
                ),
                expert="64 GB DDR5 RDIMM: 40 DRAMs, PMIC, SPD hub, 2 TS, RCD.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=0, trace_cursor=0, duration_ms=24_000,
        ),
        TourStep(
            id="power-made-on-the-module",
            title=f"12 V in, {volts} V made here",
            script=L(
                novice=(
                    f"The slot hands the stick {power.board_volts:g} volts. The memory chips need only {volts}. "
                    f"In older memory the motherboard made that low voltage. On DDR5, this little chip, the "
                    f"PMIC, makes it right here on the stick, a few centimetres from the chips it feeds."
                ),
                standard=(
                    f"The board supplies {power.board_volts:g} V and the PMIC on the module makes the {volts} V "
                    f"VDD. On DDR4 the motherboard regulated the DRAM rail; DDR5 moved the regulator next to "
                    f"the load."
                ),
                expert=f"PMIC: {power.board_volts:g} V to {volts} V on-DIMM.",
            ),
            camera=frame("pmic", *SIDE_A), region_ids=["pmic"], layer_reveal=0, trace_cursor=1,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-module-describes-itself",
            title="The SPD hub tells the host what it is",
            script=L(
                novice=(
                    "Before the server uses the memory, it asks this chip what kind of stick it is: how much it "
                    "holds, how fast it runs, and the timings to use. The two thermometers at the ends report "
                    "over the same side line."
                ),
                standard=(
                    "The SPD hub answers the host over the I3C sideband with the module's size, speed and "
                    "timings, and connects the two temperature sensors to the same bus."
                ),
                expert="SPD hub over I3C; TS0 and TS1 behind it.",
            ),
            camera=whole_map(anatomy), region_ids=list(SENSORS), layer_reveal=0, trace_cursor=2,
            duration_ms=20_000,
        ),
        TourStep(
            id="one-rcd-two-sides",
            title="One RCD, two sides",
            script=L(
                novice=(
                    "The chip in the centre receives every command from the server and passes it on. It has two "
                    "sets of outputs, one for the left half of the stick and one for the right. Each half can be "
                    "told to do something different."
                ),
                standard=(
                    "The RCD buffers command and address for the module and drives the left and right halves "
                    "separately. That is what lets the two subchannels act on different requests."
                ),
                expert="Shared RCD, separate CA per subchannel.",
            ),
            camera=frame("rcd", "ecc-a", "ecc-b"), region_ids=["rcd"], layer_reveal=1, trace_cursor=3,
            duration_ms=20_000,
        ),
        TourStep(
            id="a-whole-line-per-half",
            title="A whole cache line from one half",
            script=L(
                novice=(
                    f"The processor asks for 64 bytes. The left half answers on its own 32 data wires, in sixteen "
                    f"quick beats lasting {burst} billionths of a second. It delivers the whole 64 bytes by "
                    f"itself, plus check bits on eight more wires."
                ),
                standard=(
                    f"Subchannel A returns the whole 64-byte line: 32 bits x 16 beats in {burst} ns at "
                    f"{one.mts} MT/s, with {one.ecc_bytes} bytes of ECC beside it. One half on its own is "
                    f"{sub} GB/s."
                ),
                expert=f"A: BL16 x 32b = 64 B in {burst} ns.",
            ),
            camera=frame(*SIDE_A, "rcd"), region_ids=list(one.active_regions), layer_reveal=2, trace_cursor=4,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"The left half is busy for {burst} billionths of a second sending its 64 bytes. A second "
                        f"request arrives for a different address that belongs to the right half. When is it "
                        f"answered?"
                    ),
                    standard=(
                        f"Subchannel A is mid-burst for {burst} ns. A second request maps to subchannel B. When "
                        f"does its data move?"
                    ),
                    expert="A busy; next request on B. When?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="After the left half finishes, because the stick does one thing at a time.",
                        standard="After A's burst: one module, one transfer at a time.", expert="After A.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="At the same time, because the right half has its own wires.",
                        standard="In the same burst window, on its own wires.", expert="Concurrently.",
                    )),
                    TourChoice(text=L(
                        novice="Never, because only the left half is allowed to answer.",
                        standard="It is refused until A is idle.", expert="Refused.",
                    )),
                ],
                explanation=L(
                    novice="At the same time. Each half has its own data wires, so both can be sending at once.",
                    standard="In the same window. B has its own 40 bits and its own side of the RCD.",
                    expert="Concurrent: independent subchannels.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One module, two channels",
            script=L(
                novice=(
                    f"So here it is. While the left half sends one block, the right half sends another, for a "
                    f"different request, in the same {burst} billionths of a second. Two cache lines arrive in the "
                    f"time of one. One stick of DDR5 memory behaves as two separate memories, and each one "
                    f"delivers a complete block on its own."
                ),
                standard=(
                    f"Subchannel B serves a second, unrelated line in the same {burst} ns: {two.lines_in_flight} "
                    f"lines and {two.data_bytes} bytes in flight, {two.ecc_bytes} bytes of ECC beside them. One "
                    f"module is two channels, and each returns a whole cache line by itself."
                ),
                expert=f"A + B: {two.lines_in_flight} x 64 B per {burst} ns, {full} GB/s.",
            ),
            camera=frame(*SIDE_A, *SIDE_B, *EDGES, "rcd"), region_ids=list(two.active_regions), layer_reveal=2,
            trace_cursor=5, duration_ms=30_000,
        ),
        TourStep(
            id="concurrency-not-peak",
            title="Twice the requests, the same peak",
            script=L(
                novice=(
                    f"Together the halves top out at {full} gigabytes a second, exactly what one 64-wire path "
                    f"would manage at the same speed. Splitting the stick did not raise its best speed. It lets "
                    f"two requests be served at once, so less time is spent waiting. Try sending all your "
                    f"requests to one half on the first page, and watch the speed halve."
                ),
                standard=(
                    f"{full} GB/s is what one 64-bit bus carries at {peak.mts} MT/s. The subchannels double the "
                    f"requests in flight, not the peak, and they only help when the stream reaches both: send "
                    f"every line to one side on the first page and it halves."
                ),
                expert=f"{full} GB/s = 64b x {peak.mts}; concurrency only.",
            ),
            camera=whole_map(anatomy), region_ids=list(peak.active_regions), layer_reveal=2, trace_cursor=6,
            duration_ms=24_000,
        ),
    ]
    return Tour(
        id="ddr5-rdimm-tour",
        title="Inside a DDR5 RDIMM: one module, two channels",
        intro=L(
            novice=(
                "A guided walk across one stick of server memory, narrated beat by beat. Watch it play, or pause "
                "and click any chip to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk across a DDR5 RDIMM. Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated module walk-through.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ModuleAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy), layers=layer_map(anatomy), map_width=anatomy.width, map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
