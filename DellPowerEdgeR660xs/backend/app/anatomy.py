"""Server-anatomy data: the Dell PowerEdge R660xs, drawn as a block map.

A logical top view, not a photograph: the front drive cage at the bottom
edge (where the room's air comes in, and where the ASHRAE class is
measured), the fan wall behind it, the two sockets and their DIMMs, and the
rear at the top (risers, the optional rear drives, OCP, iDRAC, supplies).

Sources: Dell's US product page and the Installation and Service Manual
(dell.com, read 2026-12-10, see ``rules.py``). The thermal-restriction
tables were read only through a summarising reader and are marked so.
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import ISM_ENV_URL, ISM_THERMAL_URL, PRODUCT_URL

__all__ = ["ANATOMY", "INTRO", "INTRO_TITLE"]


def _r(id: str, kind: str, label: str, x: float, y: float, w: float, h: float, description: str) -> ServerRegion:
    return ServerRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


ANATOMY = ServerAnatomy(
    id="poweredge-r660xs",
    name="Dell PowerEdge R660xs",
    vendor="Dell Technologies",
    form_factor="1U rack server, two sockets",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=70,
    overview=L(
        novice=(
            "The PowerEdge R660xs is a thin rack server with room for two Intel Xeon processors, "
            "sold as the economical choice in its family. Dell rates some of its builds for warm "
            "rooms: class A3 allows air up to 40 °C and A4 up to 45 °C, against 35 °C for the "
            "ordinary class A2. Those numbers hold at sea level. Higher up the air is thinner and "
            "cools less, so Dell lowers every limit, and it lowers the warm classes faster. This "
            "map shows the server from above, front at the bottom, back at the top."
        ),
        standard=(
            "A 1U two-socket server for up to two 5th generation Xeon Scalable processors (up to "
            "28 cores on Dell's US page), 4 x 3.5-inch, 8 x 2.5-inch or 10 x 2.5-inch front "
            "storage, up to two rear 2.5-inch drives and up to seven fans. The manual rates builds "
            "with no backplane for A3 up to 185 W and A4 up to 135 W, and builds with a backplane "
            "for A3 up to 150 W; it derates A2 by 1 °C per 300 m, A3 per 175 m and A4 per 125 m "
            "above 900 m. Front at the bottom, rear at the top."
        ),
        expert=(
            "R660xs, 1U 2S Xeon (5th gen, ≤ 28C); 4x3.5 / 8x2.5 / 10x2.5 + 2 rear; ≤ 7 fans. A3 "
            "≤ 185 W (no BP) or ≤ 150 W (BP); A4 ≤ 135 W, no BP only. Slopes 300 / 175 / 125 m/°C."
        ),
    ),
    regions=[
        _r("riser", "riser", "Risers", 2, 4, 30, 16,
           "The rear PCIe risers: with one processor 1 x16 Gen4 + 1 x8 Gen5, with two 1 x16 Gen4 + "
           "2 x8 Gen4 or 1 x16 Gen5 + 1 x8 Gen5 (product page)."),
        _r("rear", "rear", "Rear drives (optional)", 34, 4, 22, 16,
           "Up to two rear 2.5-inch drives. Every configuration with them is held to A2 by the "
           "manual's A3/A4 lists, and Table 2's NVMe and SAS4 builds with them drop to 30 °C from 195 W."),
        _r("ocp", "network", "OCP NIC 3.0", 58, 4, 12, 7, "The OCP 3.0 network slot."),
        _r("idrac", "management", "iDRAC", 58, 13, 12, 7, "iDRAC9, the management controller."),
        _r("psus", "power", "Power supplies", 72, 4, 26, 16,
           "One or two hot-plug supplies, 600 W to 1800 W on the product page."),
        _r("dimms-cpu1", "dimm", "Processor 1 DIMMs", 2, 24, 16, 20, "DDR5 slots on processor 1's channels."),
        _r("cpu1", "cpu", "Processor 1", 20, 24, 26, 20,
           "Socket 1. Tables 1 and 2 rate each configuration by the processor's base TDP, from "
           "125 W to 225 W; the heat sink (STD or HPR) follows the same rows."),
        _r("cpu2", "cpu", "Processor 2", 54, 24, 26, 20, "Socket 2, under the same TDP rows."),
        _r("dimms-cpu2", "dimm", "Processor 2 DIMMs", 82, 24, 16, 20, "DDR5 slots on processor 2's channels."),
        _r("fans", "cooling", "Fan wall (up to 7)", 2, 46, 96, 9,
           "Up to seven fans, STD, High Performance Silver or Gold (product page). Table 12: five fans "
           "for one processor without rear drives, otherwise seven."),
        _r("drives", "storage", "Front drive cage", 2, 57, 96, 11,
           "The inlet: no backplane, 4 x 3.5-inch, 8 x 2.5-inch or 10 x 2.5-inch (SAS3, SAS4 or NVMe). "
           "The ASHRAE class is a limit on the air entering here."),
    ],
    stats=[
        Stat(label="Form factor", value="1U rack, two sockets"),
        Stat(label="Processors", value="Up to two 5th generation Xeon Scalable, up to 28 cores (product page)"),
        Stat(label="Rooms", value="A2 10-35 °C, A3 5-40 °C, A4 5-45 °C at or below 900 m"),
        Stat(label="Altitude slopes", value="A2 1 °C per 300 m, A3 per 175 m, A4 per 125 m above 900 m; up to 3,048 m"),
        Stat(label="Where the lines meet", value="A2 and A3 at 3,000 m; A2 and A4 at 3,042.9 m; A3 and A4 at 3,087.5 m (past the range)"),
        Stat(label="A3 and A4", value="No backplane: A3 ≤ 185 W, A4 ≤ 135 W. Any backplane: A3 ≤ 150 W, no A4 (summarised)"),
        Stat(label="Price", value="Not shown on the US product page (2026-12-10)"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R660xs (processors, storage, risers, fans, supplies), read 2026-12-10", url=PRODUCT_URL),
        SourceLink(label="R660xs Installation and Service Manual: environmental specifications (Tables 1 to 5), read 2026-12-10", url=ISM_ENV_URL),
        SourceLink(label="R660xs Installation and Service Manual: thermal restrictions (Tables 1, 2 and 6 to 12), summarised 2026-12-10", url=ISM_THERMAL_URL),
    ],
)

INTRO_TITLE = L(
    novice="Carry one server up a mountain, and watch its warm-room rating disappear",
    standard="Altitude erases the class",
    expert="R660xs: class ceilings vs altitude, 0 to 3,048 m",
)

INTRO = L(
    novice=(
        "Pick a build and carry it from sea level to 3,048 metres, the highest Dell supports. At "
        "every height Dell lowers the room temperature each class allows, and it lowers the warm "
        "classes faster. Watch the margin the warm rating bought shrink until it is gone. Every "
        "number is Dell's table arithmetic."
    ),
    standard=(
        "One build carried from 0 to 3,048 m. The manual derates A2, A3 and A4 with different "
        "slopes, so the 5 °C gaps between them close: A3 meets A2 at 3,000 m and A4 meets A2 at "
        "3,042.9 m. The default, 8 x 2.5-inch SAS3 at 150 W, is rated to A3 and that buys 5 °C at "
        "sea level, 3.33 °C at 1,600 m and nothing at 3,000 m."
    ),
    expert=(
        "Climb 0 → 3,048 m; lines 35/40/45 − (h − 900)/300|175|125. Default 8x2.5 SAS3 150 W (A3): "
        "worth 5.00 → 3.33 → 0."
    ),
)
