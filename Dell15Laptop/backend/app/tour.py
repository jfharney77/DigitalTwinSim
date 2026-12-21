"""The narrated tour of the Dell 15 (DC15250): pure data.

It plays the default scenario: one 16 GB DDR5 module at 5200 MT/s, a pass of
10 operations a byte, then two 8 GB modules. The signature beat is
``second-stick-is-the-graphics-card``, on the second run of the pass, where
the rate is exactly twice the first. Layers: 0 the parts you could point at
from outside, 1 the parts under the base cover.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget, Tour, TourChoice, TourQuestion, TourResponse, TourSource,
    TourStep, camera_around, whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin.
SIGNATURE_STEP_ID = "second-stick-is-the-graphics-card"

_OUTER = 0
_BOARD = 1


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    inner = {"soc", "gpu", "memory", "storage", "wireless", "cooling"}
    return {r.id: _BOARD if r.kind in inner else _OUTER for r in anatomy.regions}


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="the-laptop-as-listed",
            title="The laptop as listed",
            script=L(
                novice=(
                    "This is the Dell 15, Dell's ordinary 15.6-inch laptop, "
                    "drawn as a simple map. The one in Dell's shop has an "
                    "Intel Core i7 processor and 16 gigabytes of memory. The "
                    "title of the shop page says its graphics are called "
                    "Iris Xe. Further down, the same page says Intel UHD "
                    "Graphics. Both are right, and the reason is under the "
                    "cover."
                ),
                standard=(
                    "The Dell 15, model DC15250, as dell.com lists it: a "
                    "Core i7-1355U, 16 GB of DDR5 and a 120 Hz panel. The "
                    "page's title says Iris Xe graphics and its "
                    "specification list says Intel UHD Graphics. Both are "
                    "right."
                ),
                expert="DC15250, i7-1355U, 16 GB. Title: Iris Xe. List: UHD.",
            ),
            camera=whole_map(anatomy), region_ids=["panel", "battery"],
            layer_reveal=_OUTER, trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="one-slot-empty",
            title="Two slots, one module",
            script=L(
                novice=(
                    "With the cover off there are two sockets for memory "
                    "sticks, and only one has a stick in it. Each stick "
                    "gives the processor one lane to fetch data through. "
                    "One lane at this memory's speed carries at most 41.6 "
                    "gigabytes a second. The processor has a second lane "
                    "with nothing on it, so another 41.6 is left on the "
                    "table."
                ),
                standard=(
                    "Dell's manual gives the laptop two SODIMM slots; the "
                    "listed build fills one with a 16 GB module. One module "
                    "is one 64-bit channel: 41.6 GB/s at 5200 MT/s. The "
                    "processor has two channels, so 41.6 GB/s is left on the "
                    "table."
                ),
                expert="1 of 2 SODIMM slots: 64-bit, 41.6 GB/s; 41.6 unpopulated.",
            ),
            camera=frame("soc", "gpu", "dimm-a", "dimm-b"),
            region_ids=["dimm-a", "dimm-b", "soc"], layer_reveal=_BOARD,
            trace_cursor=2, duration_ms=26_000,
        ),
        TourStep(
            id="the-name-follows-the-memory",
            title="The name follows the memory",
            script=L(
                novice=(
                    "The graphics are part of the processor and use the "
                    "laptop's memory as their own. Intel has a rule about "
                    "their name. They may be called Iris Xe only when both "
                    "memory lanes are in use. With one stick, Windows calls "
                    "them Intel UHD Graphics. It is the same part with the "
                    "same 96 working units. Only the supply of memory "
                    "behind it is different."
                ),
                standard=(
                    "Intel's specification page lists these graphics as "
                    "Iris Xe, eligible: the name needs 128-bit, dual-channel "
                    "memory, and otherwise the UHD brand is used. So the "
                    "driver says Intel UHD Graphics. The 96 execution units "
                    "and the 1.3 GHz ceiling are the same under either name."
                ),
                expert="Iris Xe needs 128-bit memory; 64-bit reads UHD. 96 EU either way.",
            ),
            camera=frame("soc", "gpu"), region_ids=["gpu", "dimm-a"],
            layer_reveal=_BOARD, trace_cursor=3, duration_ms=26_000,
        ),
        TourStep(
            id="a-pass-waits-for-memory",
            title="A pass waits for memory",
            script=L(
                novice=(
                    "Now a game draws a picture. In this example it does 10 "
                    "sums on every byte it reads. The graphics could do "
                    "nearly 2,000 billion sums a second, by this twin's "
                    "guess, but one lane of memory only brings enough data "
                    "for 416 billion. The graphics spend most of their time "
                    "waiting. This example job is made up to show the "
                    "effect, and it is not a measurement."
                ),
                standard=(
                    "An illustrative pass of 10 operations a byte. The "
                    "graphics' ceiling is about 1,997 GFLOP/s by the twin's "
                    "estimate, but 41.6 GB/s feeds only 416 GFLOP/s. The "
                    "pass is memory-bound, and the ridge point on one "
                    "channel is 48 operations a byte."
                ),
                expert="10 FLOP/B x 41.6 GB/s = 416 GFLOP/s; ridge 48. Illustrative.",
            ),
            camera=frame("gpu", "dimm-a", "dimm-b", "panel"),
            region_ids=["gpu", "dimm-a", "panel"], layer_reveal=_BOARD,
            trace_cursor=4, duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the single stick is swapped for two smaller "
                        "ones holding the same total. What happens to this "
                        "job?"
                    ),
                    standard="The 16 GB module is swapped for two 8 GB modules. What does the same pass get?",
                    expert="1 x 16 to 2 x 8 GB: attainable rate?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="Nothing: it is the same graphics and the same amount of memory",
                        standard="The same: the graphics and the capacity did not change",
                        expert="Unchanged",
                    ), correct=False),
                    TourChoice(text=L(
                        novice="It runs twice as fast",
                        standard="Twice the rate",
                        expert="2 x",
                    ), correct=True),
                    TourChoice(text=L(
                        novice="It runs four times as fast",
                        standard="Four times the rate",
                        expert="4 x",
                    ), correct=False),
                ],
                explanation=L(
                    novice=(
                        "Twice as fast. The job was waiting for memory, and "
                        "two sticks open a second lane."
                    ),
                    standard="Twice: the pass is memory-bound and two modules are two channels.",
                    expert="2 x: memory-bound, bandwidth doubles.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The second stick is the graphics card",
            script=L(
                novice=(
                    "Two sticks, one in each socket, still 16 gigabytes in "
                    "all. Now both lanes carry data: 83.2 gigabytes a second "
                    "where there was 41.6. The same job gets 832 billion "
                    "sums a second, exactly twice what it had. Windows now "
                    "calls the graphics Intel Iris Xe. Nothing about the "
                    "graphics changed. On this laptop, the second memory "
                    "stick is the graphics upgrade."
                ),
                standard=(
                    "Two 8 GB modules, one on each channel: 128 bits wide "
                    "and 83.2 GB/s. The same pass now gets 832 GFLOP/s, "
                    "exactly twice 416, and the ridge point has moved from "
                    "48 to 24 operations a byte. The driver says Intel Iris "
                    "Xe Graphics. The second stick is the graphics card."
                ),
                expert="2 x 8 GB: 83.2 GB/s, 832 GFLOP/s, ridge 24, Iris Xe.",
            ),
            camera=frame("gpu", "dimm-a", "dimm-b"),
            region_ids=["gpu", "dimm-a", "dimm-b"], layer_reveal=_BOARD,
            trace_cursor=7, duration_ms=30_000,
        ),
        TourStep(
            id="what-dell-lists",
            title="What Dell lists",
            script=L(
                novice=(
                    "One caution. Dell's manual does not list this laptop "
                    "with two sticks of this kind of memory, and says 16 "
                    "gigabytes is the most it takes. So the swap shown here "
                    "is a what-if that stays inside those limits. The "
                    "bandwidth figures are upper limits worked out from "
                    "Intel's and Dell's numbers, and the example job is this "
                    "twin's own."
                ),
                standard=(
                    "Dell's manual lists no two-module DDR5 build and a 16 "
                    "GB maximum, so the swap is the twin's what-if inside "
                    "those limits. The bandwidth figures are peaks from "
                    "Intel's and Dell's numbers; the workload and the "
                    "graphics' ceiling are estimates."
                ),
                expert="2 x 8 GB DDR5 unlisted; peaks derived, workload estimated.",
            ),
            camera=whole_map(anatomy), region_ids=["dimm-a", "dimm-b"],
            layer_reveal=_BOARD, trace_cursor=8, duration_ms=24_000,
        ),
    ]

    return Tour(
        id="dell15-tour",
        title="One module, one channel",
        intro=L(
            novice=(
                "A short guided look at why a laptop sold as having Iris Xe "
                "graphics shows Intel UHD Graphics, and what a second stick "
                "of memory changes. Pause any time and click a part."
            ),
            standard=(
                "A narrated look at one memory module, the name it gives the "
                "graphics and what a second module changes. Pause to "
                "explore; Resume brings the camera back."
            ),
            expert="Single vs dual channel on the DC15250; pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy), layers=layer_map(anatomy),
        map_width=anatomy.width, map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
