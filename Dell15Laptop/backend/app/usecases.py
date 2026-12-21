"""Three buyers reading the memory line of the order. Dell's and Intel's
figures are named as theirs; the rest is the twin's arithmetic. Backend data."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _item(category, option, why):
    return UseCaseItem(category_id=category, option_id=option, qty=1, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="student-build",
        title="A laptop for documents and lectures",
        summary="The build as listed is a single-channel machine, and for this work that is fine.",
        narrative=[
            L(
                standard=(
                    "Documents, a browser and video calls read little memory "
                    "for each operation the graphics do. The one-module "
                    "build's 41.6 GB/s is far from the limit there: scanning "
                    "out the 120 Hz panel takes about 2.4% of it."
                ),
                novice=(
                    "Writing, browsing and video calls ask very little of "
                    "the graphics. The laptop as sold, with one stick of "
                    "memory, has plenty of memory supply for them. Simply "
                    "keeping the screen lit uses about 2.4% of it."
                ),
                expert="Light work is nowhere near 41.6 GB/s; scan-out is 2.4%.",
            ),
            L(
                standard=(
                    "What the buyer should know is which name to expect. "
                    "The title says Iris Xe; the specification list, and "
                    "Windows, will say Intel UHD Graphics. Nothing is "
                    "missing from the processor."
                ),
                novice=(
                    "The one thing to know is the name. The page title says "
                    "Iris Xe, but Windows will say Intel UHD Graphics. That "
                    "is not a fault and nothing is missing from the laptop."
                ),
                expert="Expect UHD in Device Manager; same EUs.",
            ),
        ],
        config=[
            _item("memory", "one-16-ddr5", "As listed. One channel, which this work never fills."),
            _item("processor", "i7-1355u", "The processor in the listed build."),
            _item("battery", "54wh", "The larger of the two packs, and the one listed."),
        ],
        outcomes=[
            Stat(label="Memory bandwidth (derived)", value="41.6 GB/s peak on one channel"),
            Stat(label="Graphics name (Intel's rule)", value="Intel UHD Graphics"),
        ],
    ),
    UseCase(
        id="light-gaming",
        title="The same laptop for light games",
        summary="A game pass that reads memory heavily gets twice the rate on two channels.",
        narrative=[
            L(
                standard=(
                    "Integrated graphics keep textures and frame buffers in "
                    "system memory, so a game pass is often limited by how "
                    "fast memory can be read. The twin's illustrative pass "
                    "does 10 operations a byte: 416 GFLOP/s on one channel "
                    "and 832 on two."
                ),
                novice=(
                    "Graphics that are built into the processor keep "
                    "everything a game draws in the laptop's ordinary "
                    "memory. A game is then often held back by how fast "
                    "memory can be read. In this twin's example, the same "
                    "game step runs twice as fast with two sticks as with "
                    "one."
                ),
                expert="Memory-bound pass at 10 FLOP/B: 416 to 832 GFLOP/s.",
            ),
            L(
                standard=(
                    "Dell's manual lists no two-module DDR5 build, so this "
                    "is a swap the owner makes, within the manual's 16 GB "
                    "maximum. The doubling is a ceiling on memory-bound "
                    "work. Real frame rates were not measured."
                ),
                novice=(
                    "Dell does not sell this laptop with two sticks of this "
                    "kind of memory, so the owner would have to fit them. "
                    "The doubling is the best case for jobs held back by "
                    "memory. Nobody measured a real game for this twin."
                ),
                expert="Unlisted swap; ceiling only, no measured frame rates.",
            ),
        ],
        config=[
            _item("memory", "two-8-ddr5", "Two channels: 83.2 GB/s peak and the Iris Xe name."),
            _item("processor", "i7-1355u", "96 execution units, the same as on one module."),
            _item("panel", "fhd-120", "The 120 Hz panel in the listed build."),
        ],
        outcomes=[
            Stat(label="Memory bandwidth (derived)", value="83.2 GB/s peak on two channels"),
            Stat(label="Ridge point (estimate)", value="24 operations a byte, down from 48"),
            Stat(label="Graphics name (Intel's rule)", value="Intel Iris Xe Graphics"),
        ],
    ),
    UseCase(
        id="upgrade-later",
        title="Deciding what to put in the empty slot",
        summary="The manual's 16 GB maximum makes the choice a swap, not an addition.",
        narrative=[
            L(
                standard=(
                    "The laptop arrives with 16 GB in one slot. A second 16 "
                    "GB module would use both channels and make 32 GB, and "
                    "the manual's maximum memory configuration is 16 GB. "
                    "The twin does not claim 32 GB works."
                ),
                novice=(
                    "The laptop comes with one 16-gigabyte stick. Adding a "
                    "second one would make 32 gigabytes, but Dell's manual "
                    "says the most this laptop takes is 16. This twin does "
                    "not say 32 would work."
                ),
                expert="1 x 16 + 16 = 32 GB exceeds the manual's 16 GB maximum.",
            ),
            L(
                standard=(
                    "Staying inside the manual means replacing the 16 GB "
                    "module with two 8 GB modules: the same capacity, twice "
                    "the channels. Work that is compute-bound gains nothing "
                    "from it; the compute-bound scenario shows a pass of 64 "
                    "operations a byte at the same rate on both layouts."
                ),
                novice=(
                    "To stay within the manual, the single stick is swapped "
                    "for two 8-gigabyte sticks. The total is the same and "
                    "both lanes are used. Jobs that are held back by the "
                    "graphics chip itself do not get faster, as one of the "
                    "scenarios shows."
                ),
                expert="Swap to 2 x 8 GB; no gain above the ridge (64 FLOP/B scenario).",
            ),
        ],
        config=[
            _item("memory", "two-8-ddr5", "Within 8 GB a slot and 16 GB in total; not in Dell's list."),
            _item("chassis", "dp-pd", "5200 MT/s per the manual; the data-only chassis is 4400."),
        ],
        outcomes=[
            Stat(label="Capacity", value="16 GB before and after"),
            Stat(label="Bandwidth left on the table (derived)", value="41.6 GB/s before, 0 after"),
        ],
    ),
]
