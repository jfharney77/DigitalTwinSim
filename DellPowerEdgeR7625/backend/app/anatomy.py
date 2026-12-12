"""Server-anatomy data: the Dell PowerEdge R7625, drawn as a block map.

A logical top view, not a photograph: the front drive cage at the bottom
edge, the fan wall behind it, the two sockets with their twelve DIMM slots
each in the middle, and the rear at the top (risers 1 to 4, the rear drive
module position, OCP, iDRAC, the supplies). Regions wired to processor 2 are
drawn faint on any step where the second socket is empty.

Sources: Dell's US product page and the Installation and Service Manual
(dell.com, read 2026-12-10, see ``rules.py``). The technical guide refused
automated reads (HTTP 403); what DCI-122 quotes from it is labelled.
"""

from __future__ import annotations

from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .rules import GUIDE_URL, ISM_AIR_URL, ISM_ENV_URL, ISM_MEMORY_URL, ISM_RISER_URL, PRODUCT_URL

__all__ = ["ANATOMY", "INTRO", "INTRO_TITLE"]


def _r(id: str, kind: str, label: str, x: float, y: float, w: float, h: float, description: str) -> ServerRegion:
    return ServerRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=description)


ANATOMY = ServerAnatomy(
    id="poweredge-r7625",
    name="Dell PowerEdge R7625",
    vendor="Dell Technologies",
    form_factor="2U rack server, two sockets",
    generation="16th generation PowerEdge",
    year=2023,
    width=100,
    height=70,
    overview=L(
        novice=(
            "The PowerEdge R7625 is a rack server two units tall with room for two AMD EPYC "
            "processors. Dell's shop starts it with one. That sounds like half the cores and "
            "nothing else, but it is more than that: every expansion slot, every memory slot "
            "and every place a graphics card could go is wired to one of the two processors. "
            "If a processor is missing, the things wired to it do nothing. This map shows the "
            "server from above, with the front at the bottom and the back at the top. Parts "
            "wired to the second processor fade out while its socket is empty."
        ),
        standard=(
            "A 2U two-socket AMD EPYC 9004 server, sold on Dell's US page from one 200 W EPYC "
            "9124 in the 12 x 3.5-inch chassis with Riser Config 9 (2 x8 FH + 1 x16 LP), a "
            "64 GB RDIMM and one 800 W supply. Each processor owns twelve DDR5 channels (24 "
            "sockets at one DIMM per channel) and its own riser slots (manual Table 1), so the "
            "empty second socket removes half the memory channels, fifteen of the sixteen "
            "riser configurations and every GPU position the default chassis could have used. "
            "Front at the bottom, rear at the top; processor 2's parts fade while it is empty."
        ),
        expert=(
            "R7625, 2U 2S SP5: 24 DIMM (12 ch/CPU, 1DPC, 4800 MT/s), risers 1-4 per Table 1, "
            "16 riser configs (Table 2; only Cfg 9 is 1P), 12x3.5 default chassis. Store "
            "default: 1 x 9124, Cfg 9, 64 GB, 1 x 800 W."
        ),
    ),
    regions=[
        _r("riser1", "riser", "Riser 1", 2, 4, 18, 16,
           "Riser 1 (1B, 1P, 1Q or 1S): slots 1 and 2, wired to processor 1 (manual Table 1). "
           "In Config 9 it is the 1B riser with two x8 full-height slots."),
        _r("riser2", "riser", "Riser 2 (low profile)", 22, 4, 12, 16,
           "Riser 2A: slot 3 on processor 1 and slot 6 on processor 2, both low profile and x16 "
           "(Table 1). Config 9's only x16 slot is this one's slot 3, so no full-height x16 card "
           "fits a one-processor build."),
        _r("riser3", "riser", "Riser 3", 36, 4, 16, 16,
           "Riser 3 (3A or 3B): slots 4 and 5, wired to processor 2. Empty while the second "
           "socket is."),
        _r("riser4", "riser", "Riser 4", 54, 4, 18, 16,
           "Riser 4 (4B, 4P or 4Q): slots 7 and 8, wired to processor 2. Configs 4 and 5 use it "
           "for the full-length double-wide GPU positions."),
        _r("idrac", "management", "iDRAC", 74, 4, 10, 7,
           "iDRAC9, the management controller. It runs with either socket count."),
        _r("ocp", "network", "OCP NIC 3.0", 74, 12, 10, 8,
           "The OCP 3.0 network slot. The A3 and A4 lists also restrict OCP cards."),
        _r("psus", "power", "Power supplies", 86, 4, 12, 16,
           "One or two hot-plug supplies, 800 W (the store default, single) up to 3200 W. A3 and "
           "A4 require two in redundant mode."),
        _r("rear", "rear", "Rear drive module", 2, 22, 32, 6,
           "Rear drives, possible only in Configs 6, 7, 10 and 11 (Table 2). A rear module rules "
           "out GPUs (the technical guide as quoted) and A3/A4 (manual)."),
        _r("dimms-cpu1", "dimm", "Processor 1 DIMMs (12)", 2, 30, 16, 16,
           "Twelve DDR5 RDIMM sockets on processor 1's twelve channels, 4800 MT/s per the manual. "
           "The store's default DIMM is 64 GB; A3 and A4 allow 32 GB at most."),
        _r("cpu1", "cpu", "Processor 1", 20, 30, 22, 16,
           "Socket 1. Dell's default is the 16-core 200 W EPYC 9124; the store lists eighteen "
           "processors from 200 W to 400 W."),
        _r("cpu2", "cpu", "Processor 2 (empty in the default)", 56, 30, 22, 16,
           "Socket 2. Empty in Dell's starting build, and with it everything Table 1 wires to "
           "processor 2: risers 3 and 4, riser 2's slot 6, and twelve DIMM sockets."),
        _r("dimms-cpu2", "dimm", "Processor 2 DIMMs (12)", 80, 30, 18, 16,
           "Twelve more DIMM sockets, on processor 2's channels. Usable only with a second "
           "processor: the manual gives 3 TB for one processor and 6 TB for two."),
        _r("fans", "cooling", "Fan wall", 2, 48, 96, 8,
           "The fans between the drives and the processors. The ASHRAE class limits the air "
           "they pull in."),
        _r("drives", "storage", "Front drive cage", 2, 58, 96, 10,
           "Front storage: 8 or 12 x 3.5-inch, 8, 16 or 24 x 2.5-inch, or EDSFF (product page). "
           "The default is 12 x 3.5-inch, where the technical guide (as quoted) allows no GPU."),
    ],
    stats=[
        Stat(label="Form factor", value="2U rack, two SP5 sockets"),
        Stat(label="Store default (2026-12-10)", value="1 x EPYC 9124 (16C, 200 W), 12 x 3.5-inch, Riser Config 9, 64 GB RDIMM, 1 x 800 W, from $12,198.99"),
        Stat(label="Processors", value="18 on the US product page, 200 W to 400 W; 2 are 200 W or less"),
        Stat(label="Memory", value="24 DDR5 sockets, 12 per processor, 4800 MT/s; 3 TB with one processor, 6 TB with two"),
        Stat(label="Riser configurations", value="16 in manual Table 2; Config 9 is the only one for one processor"),
        Stat(label="GPUs", value="Per configuration (Tables 4 to 20): up to 6 A2 or 2 double-wide; none on 12 x 3.5-inch (guide, as quoted)"),
        Stat(label="A3 and A4", value="No CPU over 200 W, no GPU, no DIMM over 32 GB, no rear drives, two PSUs"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R7625 (processors, default build, chassis, price), read 2026-12-10", url=PRODUCT_URL),
        SourceLink(label="R7625 Installation and Service Manual: expansion card risers (Tables 1 to 20), read 2026-12-10", url=ISM_RISER_URL),
        SourceLink(label="R7625 Installation and Service Manual: thermal air restrictions (ASHRAE A3 and A4), read 2026-12-10", url=ISM_AIR_URL),
        SourceLink(label="R7625 Installation and Service Manual: memory specifications, read 2026-12-10", url=ISM_MEMORY_URL),
        SourceLink(label="R7625 Installation and Service Manual: environmental specifications (Tables 1 to 4), read 2026-12-10", url=ISM_ENV_URL),
        SourceLink(label="R7625 Technical Guide, Rev. A07 (refused the twin's reader, HTTP 403; quoted from DCI-122 only)", url=GUIDE_URL),
    ],
)

INTRO_TITLE = L(
    novice="One server, one empty socket, and what the socket was holding",
    standard="The socket owns the slots",
    expert="R7625: socket count, riser config, chassis, GPU, room",
)

INTRO = L(
    novice=(
        "Follow one order for a two-socket server that Dell sells with one socket filled. Try "
        "to add two big graphics cards, and Dell's own tables refuse. Then watch what it takes "
        "to get them in: a second processor, a different front, different risers. Finally the "
        "server moves to a warmer room, and the room takes the graphics cards back out. Every "
        "yes and no comes from a row in Dell's manual, and each one is quoted."
    ),
    standard=(
        "Eight changes to one order. Dell's starting build has one processor, so manual Table 2 "
        "allows only Riser Config 9 and twelve of the 24 DIMM sockets work. Two double-wide GPUs "
        "are refused; the second socket, the 24 x 2.5-inch chassis and Riser Config 4 let them "
        "in; an ASHRAE A3 room takes them out again, along with the 64 GB DIMMs and every store "
        "processor over 200 W. Each verdict quotes its row."
    ),
    expert=(
        "Default 1P/Cfg 9 → +2 DW GPU (blocked) → 2P → 24x2.5 → Cfg 4 → GPUs ok → A3 → 9654. "
        "Counters: slots/lanes per CPU, DIMMs, GB/s, configs, GPU maximums."
    ),
)
