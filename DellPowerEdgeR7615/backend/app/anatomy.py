"""Server-anatomy data: the Dell PowerEdge R7615 as a block map.

A plan view with the front at the LEFT: the drive bays, the fan wall, the
one processor with its twelve DIMM slots (six on each side, one per
channel), the four PCIe risers and the power supplies. A logical drawing,
not millimetres; riser numbering follows the GPU kit's names (R1 to R4), and
their placement on the map is the twin's.
"""

from __future__ import annotations

from .engine import DIMMS
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import (
    CHANNELS,
    CPU_MAX_MTS,
    GPU_KIT_URL,
    GUIDELINES_URL,
    MEMORY_URL,
    PRODUCT_URL,
    RATED_MTS,
)

__all__ = ["ANATOMY", "ASSEMBLE_INTRO", "ASSEMBLE_INTRO_TITLE"]


def _dimm(i: int, letter: str) -> ServerRegion:
    y = 1 + i * 2.2 if i < 6 else 31 + (i - 6) * 2.2
    side = "above" if i < 6 else "below"
    return ServerRegion(
        id=f"dimm-{letter}", kind="dimm", label=f"DIMM {letter.upper()}", x=30, y=round(y, 1), w=26, h=2,
        description=L(
            novice=(
                f"Memory slot {letter.upper()}, on channel {letter.upper()}, {side} the processor. "
                f"Each of the processor's twelve memory channels has exactly one slot. "
                f"Whatever speed is printed on the stick, it runs at {CPU_MAX_MTS} MT/s here."
            ),
            standard=(
                f"Channel {letter.upper()}: one DDR5 RDIMM slot (1 DPC), rated {RATED_MTS} MT/s, "
                f"running at {CPU_MAX_MTS} MT/s, the 4th-gen EPYC's 1 DPC ceiling."
            ),
            expert=f"Ch {letter.upper()}, 1 DPC, rated {RATED_MTS}, runs {CPU_MAX_MTS} MT/s.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r7615",
    name="Dell PowerEdge R7615",
    vendor="Dell Technologies",
    form_factor="2U one-socket server",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="drives", kind="storage", label="Front drive bays", x=1, y=1, w=12, h=42,
            description=L(
                novice=(
                    "The drive bays at the front. Dell offers several layouts, from eight "
                    "large 3.5-inch disks to twenty-four small 2.5-inch ones. The layout "
                    "matters for graphics cards: the twelve-bay version for large disks, "
                    "and any build with drives at the back, cannot take a GPU at all."
                ),
                standard=(
                    "Front chassis: 8 x 2.5-inch, 8 x 3.5-inch, 12 x 3.5-inch, 16 x 2.5-inch "
                    "(default), 24 x 2.5-inch or EDSFF. \"12 x 3.5-inch and rear drive "
                    "configuration systems do not support GPU card.\""
                ),
                expert="Front: 8/16/24 x 2.5, 8/12 x 3.5, EDSFF; 12 x 3.5 and rear drives exclude GPUs.",
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Fans", x=15, y=1, w=5, h=42,
            description=L(
                novice=(
                    "Six fans across the server. The default ones are called High "
                    "Performance. A build with graphics cards must swap them for the "
                    "strongest kind, HPR Gold."
                ),
                standard=(
                    "Six fans; the page's default is \"High Performance Fan x6\". The GPU kit "
                    "replaces them with six HPR Gold (VHP) fans."
                ),
                expert="6 fans; default HPF; GPU kit: 6 x HPR Gold (VHP).",
            ),
        ),
        ServerRegion(
            id="cpu", kind="cpu", label="EPYC (one socket)", x=30, y=15, w=26, h=14,
            description=L(
                novice=(
                    "The one processor, a 4th-generation AMD EPYC. It sets the memory's "
                    f"speed: whatever the sticks are labelled, it drives them at {CPU_MAX_MTS} "
                    "MT/s. The default chip has 16 cores; the page offers up to 128."
                ),
                standard=(
                    f"One 4th-gen EPYC (default 9124: 16 cores, 200 W, DDR5-4800; up to 128 "
                    f"cores). Twelve memory channels at one DIMM each, at {CPU_MAX_MTS} MT/s. "
                    "GPU builds need the L-type heat sink and the GPU shroud."
                ),
                expert=f"1S EPYC 9004-class; 12 ch, 1 DPC, {CPU_MAX_MTS} MT/s max; L-type HSK with GPUs.",
            ),
        ),
        *[_dimm(i, letter[-1]) for i, letter in enumerate(DIMMS)],
        *[
            ServerRegion(
                id=f"riser{n}", kind="riser", label=f"Riser R{n}", x=62, y=1 + (n - 1) * 11, w=16, h=9,
                description=L(
                    novice=(
                        f"Riser {n}, a board that holds expansion cards upright. "
                        + ("Risers 1 and 4 are where the big two-slot graphics cards go."
                           if n in (1, 4) else "It takes smaller cards.")
                    ),
                    standard=(
                        f"Riser R{n}. "
                        + ("\"R1P and R4P supports Double Width (DW) GPU\"; configuration 10-2 "
                           "takes a DW GPU only in slot 2, 5-2 only in slot 7." if n in (1, 4)
                           else "No double-width GPU position in the kit's table.")
                    ),
                    expert=f"R{n}: " + ("DW-capable (R1P/R4P)." if n in (1, 4) else "no DW position."),
                ),
            )
            for n in (1, 2, 3, 4)
        ],
        ServerRegion(
            id="psus", kind="power", label="PSUs", x=82, y=1, w=17, h=42,
            description=L(
                novice=(
                    "The power supplies at the back. The default build has a single 800 watt "
                    "supply; the page offers one or two, from 700 to 2,400 watts."
                ),
                standard="PSUs from 700 W to 2,400 W, 1+0 or 1+1; default one 800 W mixed-mode unit.",
                expert="PSU 700-2400 W; default 1 x 800 W (1+0).",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="2U, one socket"),
        Stat(label="Processor", value="4th generation AMD EPYC; default EPYC 9124 (16 cores, 200 W, DDR5-4800); up to 128 cores"),
        Stat(label="Memory", value=f"{CHANNELS} DDR5 RDIMM slots, one per channel; 16 GB to 256 GB; 3,072 GB maximum"),
        Stat(label="Memory speed", value=f"DIMMs rated {RATED_MTS} MT/s run at {CPU_MAX_MTS} MT/s (the processor's 1 DPC maximum)"),
        Stat(label="Peak bandwidth", value="12 x 4.8 GT/s x 8 B = 460.8 GB/s, whatever the label; peak, not achieved"),
        Stat(label="GPUs", value="Two double-width or eight single-width; none with 12 x 3.5-inch or rear drives"),
        Stat(label="Availability", value="dell.com US, 2026-12-10: Starting at $10,098.99"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R7615 Rack Server (configurator)", url=PRODUCT_URL),
        SourceLink(label="R7615 Installation and Service Manual: memory specifications", url=MEMORY_URL),
        SourceLink(label="R7615 Installation and Service Manual: system memory guidelines", url=GUIDELINES_URL),
        SourceLink(label="R7615 Installation and Service Manual: GPU kit", url=GPU_KIT_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R7615 is a server with one AMD processor, in a box about "
            "9 centimetres tall. It teaches two things straight from Dell's own pages. "
            "First, memory sticks are sold by speed, and Dell's page offers sticks "
            "labelled 5600 and 6400, but this processor drives every one of them at "
            "4800. The faster label buys nothing here. Second, adding graphics cards is "
            "a set of rules: the right chassis, at most two big cards in the right "
            "slots, the strongest fans and a special heat sink. Break any rule and Dell "
            "will not build it."
        ),
        standard=(
            "A 2U, one-socket server for 4th-generation AMD EPYC. Dell's configurator "
            "defaults to 5600 MT/s DIMMs and offers 6400, while the manual says 6400 "
            "\"will be clocked down to match the system CPU max DDR frequency (1 DPC) at "
            "4800 MT/s\": the label is not the speed, and the twin shows the bandwidth "
            "that costs. The manual's GPU kit is a small rule system (chassis, count, "
            "slots, fans, heat sink), and the twin assembles builds against it."
        ),
        expert=(
            "1S 2U, EPYC 9004-class: 12 ch x 1 DPC at 4800 regardless of DIMM label "
            "(460.8 GB/s peak). GPU kit: no 12 x 3.5/rear, <= 2 DW in R1P/R4P, HPR Gold, L-type."
        ),
    ),
)

ASSEMBLE_INTRO_TITLE = L(
    novice="The speed on the memory's label, and the rules for graphics cards",
    standard="The 6400 MT/s DIMM that runs at 4800, and the GPU that takes away the 3.5-inch drives",
    expert="R7615: DIMM label vs run speed; GPU kit rules",
)

ASSEMBLE_INTRO = L(
    novice=(
        "Follow one server as it is put together. First the memory: the sticks on "
        "Dell's page say 5600 or 6400, and you will see the speed they really run at "
        "and what that means for how fast data can move. Then the graphics cards: "
        "two big ones are tried in one layout after another until every rule Dell "
        "writes down is met. Below the story you can build your own and see which "
        "rule, if any, it breaks."
    ),
    standard=(
        "Eight steps: the page's default build, its DIMMs training at 4800 MT/s "
        "(460.8 GB/s peak), the 6400 MT/s upgrade that changes nothing, the bandwidth "
        "per core, then two double-width H100s refused in the 12 x 3.5-inch chassis, "
        "refused again for the fans, accepted with HPR Gold fans and L-type heat sinks, "
        "and a third refused. Every rule is quoted from Dell's GPU kit page. Build "
        "your own below."
    ),
    expert="Default; train at 4800; 6400 upgrade = same 460.8 GB/s; per core; GPU kit walk.",
)
