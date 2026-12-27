"""Server-anatomy data: the Dell PowerEdge R760xs as a block map.

A plan view with the front on the LEFT: the drive cage, fan zone 1 and fans
2 to 6, the two Xeon processors with their DIMM rows, the BOSS card, the PCIe
slots (3, 4 and 6 marked as the A2's), the rear drive module and the power
supplies. A logical drawing, not millimetres; placement is the twin's.
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import ENV_URL, MATRIX_URL, MEMORY_URL, PRODUCT_URL

__all__ = ["ANATOMY", "ROOM_INTRO", "ROOM_INTRO_TITLE"]


def _cpu(n: int, y: float) -> ServerRegion:
    return ServerRegion(
        id=f"cpu{n}", kind="cpu", label=f"Xeon {n}", x=24, y=y, w=22, h=12,
        description=L(
            novice=(
                f"Processor {n} of two, an Intel Xeon. Dell's table gives each processor "
                f"model the highest room temperature it allows in each drive cage. A 250 W chip allows "
                f"30 °C behind twelve large disks and 35 °C behind small drives."
            ),
            standard=(
                f"Xeon socket {n}. Table 3 rows run from 45 °C (150 W and below, no "
                f"backplane) to 30 °C (250 W in 12 x 3.5-inch); processors of 185 W and up "
                f"take the HPR heat sink and are excluded from A3 and A4 above 185 W."
            ),
            expert=f"CPU{n}: 125-250 W; 30-45 °C by column; HPR HSK >= 185 W or 12 x 3.5.",
        ),
    )


def _dimms(n: int, y: float) -> ServerRegion:
    return ServerRegion(
        id=f"dimms{n}", kind="dimm", label=f"DIMMs, CPU {n}", x=24, y=y, w=22, h=6,
        description=L(
            novice=(
                f"Eight memory slots for processor {n}, one per channel. The 96 GB sticks "
                f"are the warm ones in Dell's table: they allow only 30 °C behind twelve "
                f"large disks, the same as the 250 W processors."
            ),
            standard=(
                f"Eight DDR5 RDIMM slots for CPU {n} (8 channels, 1 DPC). In Table 3 the "
                f"96 GB RDIMM is the limiting DIMM (30 °C in 12 x 3.5-inch); 32 and 64 GB "
                f"follow the 150 W processor row."
            ),
            expert=f"CPU{n}: 8 ch x 1 DPC; 96 GB 30-35 °C, others 35-45 °C.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r760xs",
    name="Dell PowerEdge R760xs",
    vendor="Dell Technologies",
    form_factor="2U two-socket server",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="drives", kind="storage", label="Front drive cage", x=1, y=1, w=12, h=42,
            description=L(
                novice=(
                    "The drive cage at the front, which every bit of cooling air must pass "
                    "through. Large 3.5-inch disks block more air than small 2.5-inch ones, "
                    "so the cage you pick moves the temperature limit of every other part. "
                    "In a 3.5-inch cage the fans are also held to 90 % speed, because faster "
                    "fans shake the disks."
                ),
                standard=(
                    "Eight Table 3 columns: no backplane, 8 or 12 x 3.5-inch (with or "
                    "without the rear module), 8 x 2.5-inch SAS or NVMe, 16 x 2.5-inch, "
                    "16 + 8 NVMe. 3.5-inch chassis cap the fans at 90 % \"due to the drive "
                    "dynamic profile\"."
                ),
                expert="8 cage columns; 3.5-inch: fans capped 90 %; 12 x 3.5: A2 only, HPR HSK.",
            ),
        ),
        ServerRegion(
            id="fan-zone1", kind="cooling", label="Zone 1", x=15, y=1, w=5, h=8,
            description=L(
                novice=(
                    "An optional fan position. It holds a blank unless the build has a "
                    "boot card, a graphics card or rear drives; then Dell asks for its "
                    "strongest fan, HPR Gold, here."
                ),
                standard="Fan zone 1: a blank, or an HPR Gold fan with BOSS, a GPU or the rear module (Table 4).",
                expert="Zone 1: blank / HPR Gold (BOSS, GPU, rear).",
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Fans 2-6", x=15, y=11, w=5, h=32,
            description=L(
                novice=(
                    "Five more fans. Simple builds use standard fans; the 12-disk cage, "
                    "NVMe drives, graphics cards and rear drives need stronger HPR Silver "
                    "ones."
                ),
                standard=(
                    "Fans 2 to 6: standard in no-backplane, 8 x 3.5, 8 x 2.5 SAS and "
                    "16 x 2.5; HPR Silver in 12 x 3.5, 8 x 2.5 NVMe and 16 + 8 NVMe, and "
                    "with a GPU or the rear module (the twin's reading of Table 4)."
                ),
                expert="Fans 2-6: STD or HPR Silver per Table 4.",
            ),
        ),
        _dimms(1, 1),
        _cpu(1, 8),
        _cpu(2, 23),
        _dimms(2, 37),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1", x=50, y=1, w=14, h=8,
            description=L(
                novice=(
                    "A small boot card with two tiny SSDs for the operating system. Dell "
                    "allows it only up to 35 °C in every cage, and not in the hotter A3 "
                    "and A4 classes, so adding it caps any build at 35 °C."
                ),
                standard="BOSS-N1: 35 °C in every Table 3 column, excluded from A3/A4; HPR Gold in fan zone 1.",
                expert="BOSS 35 °C everywhere; no A3/A4.",
            ),
        ),
        ServerRegion(
            id="gpu-slots", kind="riser", label="Slots 3, 4, 6", x=50, y=11, w=14, h=14,
            description=L(
                novice=(
                    "The three expansion slots that may take an NVIDIA A2, a small 75 W-class "
                    "graphics card. Dell allows two at most, and none at all with the "
                    "twelve-disk cage."
                ),
                standard=(
                    "\"Slot priority for the Nvidia A2 GPU is limited to slots 3, 4 and 6\"; "
                    "two at most. Table 3: 35 or 30 °C, \"Not supported\" in both "
                    "12 x 3.5-inch columns."
                ),
                expert="A2: slots 3/4/6, max 2; 30-35 °C; NS in 12 x 3.5.",
            ),
        ),
        ServerRegion(
            id="other-slots", kind="riser", label="Other PCIe", x=50, y=27, w=14, h=16,
            description=L(
                novice="The other expansion slots, for network and storage cards. Dell limits which cards may go here with the twelve-disk cage.",
                standard=(
                    "The other PCIe slots and OCP. In 12 x 3.5-inch, no card that needs "
                    "more than 300 LFM at 55 °C, and some 100 Gb adapters are not supported."
                ),
                expert="PCIe/OCP tier <= 5; 12 x 3.5 network limits.",
            ),
        ),
        ServerRegion(
            id="rear-drives", kind="storage", label="Rear drives", x=68, y=1, w=12, h=14,
            description=L(
                novice=(
                    "Two optional small drives at the back, offered only with the twelve-"
                    "disk cage. They breathe air that has already crossed the whole server."
                ),
                standard="Up to 2 x 2.5-inch rear bays, only with 12 x 3.5-inch front; excluded from A3/A4.",
                expert="Rear 2 x 2.5; 12 x 3.5 only; no A3/A4.",
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="PSUs", x=84, y=1, w=15, h=42,
            description=L(
                novice=(
                    "The power supplies. To run in a room hotter than 35 °C (the A3 and A4 "
                    "classes) the server needs both, running redundant."
                ),
                standard="PSUs 600 W Platinum to 1800 W Titanium; A3/A4 require two, redundant.",
                expert="PSU x2 required for A3/A4.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="2U, two sockets, air-cooled"),
        Stat(label="Processors", value="4th gen Xeon up to 32 cores, 5th gen up to 28 (product page)"),
        Stat(label="Memory", value="16 DDR5 RDIMM slots, 8 channels per processor, 1 DPC; up to 5200 MT/s"),
        Stat(label="Room limit", value="The lowest cell of the build's row set in Table 3: 30 to 45 °C"),
        Stat(label="GPUs", value="Up to 2 x 75 W single-width, low profile (NVIDIA A2 in the matrix)"),
        Stat(label="Availability", value="dell.com US, 2026-12-10: Contact Sales, no price shown"),
    ],
    sources=[
        SourceLink(label="R760xs Installation and Service Manual: thermal restriction matrix", url=MATRIX_URL),
        SourceLink(label="R760xs Installation and Service Manual: environmental specifications", url=ENV_URL),
        SourceLink(label="R760xs Installation and Service Manual: system memory guidelines", url=MEMORY_URL),
        SourceLink(label="Dell US product page: PowerEdge R760xs Rack Server", url=PRODUCT_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R760xs is the cheaper version of Dell's everyday 2U "
            "server, cooled by air only. Dell publishes a table that gives every part, "
            "in every drive layout, the highest room temperature it can run in. A build may only go "
            "in a room as warm as its weakest part allows. The weakest part is often not "
            "the processor: a drive cage full of big disks, a small boot card or a 75 W "
            "graphics card can each set the limit."
        ),
        standard=(
            "A 2U, two-socket, air-cooled Xeon server: 16 DIMM slots, up to two 75 W "
            "GPUs. Its manual's Table 3 gives each component's ambient limit per drive "
            "configuration, and \"the most limiting component\" sets the build's. The "
            "twin applies that rule to six builds: the drive cage, the BOSS card and the "
            "A2 GPU each set the room in turn."
        ),
        expert=(
            "R760xs: 2S 2U air; room limit = min(Table 3 cells); 12 x 3.5 costs the 250 W "
            "CPU 5 °C; A2 30 °C; BOSS 35 °C; A3/A4 exclusions."
        ),
    ),
)

ROOM_INTRO_TITLE = L(
    novice="How warm a room can this server live in? Its weakest part decides",
    standard="The drive cage, the boot card and a 75 W GPU set the room, not the processor",
    expert="R760xs: Table 3 minimum per build",
)

ROOM_INTRO = L(
    novice=(
        "Six builds of one server, each checked against Dell's own table of room "
        "temperatures. For each build you will see which part sets the limit, and "
        "which single change would raise it most without giving up every drive. Below "
        "the story you can make your own build."
    ),
    standard=(
        "Six builds against Table 3, each followed by the single change that raises "
        "its limit most without removing every drive: 30 °C (processor and 96 GB DIMMs), 35 (the same processor in "
        "another cage), 30 (the A2), 45 (nothing in particular), 35 (the BOSS) and "
        "not allowed (an A2 in 12 x 3.5-inch). Build your own below."
    ),
    expert="Six builds: 30, 35, 30, 45, 35 °C, refused; best single change each.",
)
