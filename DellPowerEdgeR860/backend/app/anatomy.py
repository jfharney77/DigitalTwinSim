"""Map data for the PowerEdge R860 twin: a four-socket 2U server, opened and
seen from above, front at the left, with its two feeds drawn beside it.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail). Dell's technical guide shows two processors on the system board
(Figure 9) and two more on a second board, the PEM, fitted above it (Figure
10). The map draws the two boards apart so that all four sockets show. The
guide's riser tables work with "2 or 4" processors on slots wired to CPU 1
and CPU 2, which is why those two are drawn on the system board; that reading
is the twin's. The two supplies stand at the rear corners in the figures;
the map gives them one column.

Left to right: the front drive bay, six fans, the four sockets each between
two banks of eight DIMM slots, the rear with eight PCIe slots, the network
card slot, the management controller and the boot module, then the two power
supply bays, and outside the chassis the two feeds they plug into.

The geometry lessons, all pinned by tests: every socket has the same sixteen
slots in two banks and nothing else has memory; there are exactly two supply
bays and exactly two feeds, one feed beside each supply; and the air meets
drives, fans, processors and the rear in that order.
"""

from __future__ import annotations

from .leveling import L
from .models import NodeAnatomy, NodeRegion, SourceLink, Stat

SOCKET_COUNT = 4
BANKS_PER_SOCKET = 2
SLOTS_PER_BANK = 8
CHANNELS_PER_BANK = 4
FAN_COUNT = 6
PCIE_SLOTS = 8
PSU_BAYS = 2


_FAN_DESC = (
    "One of up to six fans in a row behind the drive bay (Dell's product "
    "page). Air enters at the front, crosses the drives, and is pushed over "
    "the processors and memory and out of the rear. Dell's technical guide "
    "says the server keeps running with one fan failed (N+1). It gives no "
    "fan speed or airflow, so the twin gives none. The watts it books for the fans (12 W each in the "
    "light build, 20 W in the full one) are estimates. Direct "
    "liquid cooling is an option, sold as a rack solution."
)

_CPU_DESC = L(
    standard=(
        "One of four processor sockets. Dell lists up to four 4th "
        "Generation Intel Xeon Scalable processors with up to 60 cores "
        "each. The trace uses two parts Intel rates for four sockets or "
        "more: the 24-core Xeon Gold 6418H at 185 W and the 60-core Xeon "
        "Platinum 8490H at 350 W (Intel's TDP, a thermal design figure used "
        "here as planning watts). Four of the larger part are 1,400 W, "
        "which is the most any supply on Dell's list gives on a 100 to 120 "
        "V feed. Dell's technical guide lists ten supported processors, "
        "from 165 W to 350 W, and both are on it. Two sockets are on the "
        "system board and two on a second board fitted above it; the map "
        "draws the boards apart."
    ),
    novice=(
        "One of the four processors, the parts that do the computing. Dell "
        "says this server takes up to four, with up to 60 cores each. They "
        "are also the hungriest parts. Intel gives a design power figure "
        "for each processor model: 185 watts for the 24-core one this twin "
        "uses in its light build, and 350 watts for the 60-core one in its "
        "full build. Four of the big ones add up to 1,400 watts before "
        "anything else in the server is counted. Keep that number in mind. "
        "It is exactly what the largest power supply can give on ordinary "
        "120 volt mains."
    ),
    expert=(
        "One of four sockets: 4th Gen Xeon SP, up to 60 cores (Dell). Trace "
        "parts: Gold 6418H 185 W S4S, Platinum 8490H 350 W S8S (Intel TDP). "
        "4 x 350 W = 1,400 W. Ten SKUs supported, 165 to 350 W. Two "
        "sockets on the system board, two on the PEM board above."
    ),
)

_BANK_DESC = L(
    standard=(
        "One of eight banks of DDR5 slots, two beside each processor. A "
        "bank holds eight slots on four memory channels, two slots per "
        "channel, drawn as pairs. Dell lists 64 RDIMM slots, up to 4800 "
        "MT/s and 16 TB at most: 16 slots per processor. Intel rates both "
        "processors used here at 4800 MT/s with one DIMM per channel and "
        "4400 MT/s with two, and Dell's guide gives the same two speeds, so the light build (32 DIMMs) runs at 4800 and "
        "the full build (64) at 4400. The twin books 8 W for each 64 GB "
        "DIMM. That is an estimate; Dell gives no DIMM power for this "
        "server, and prints 7.7 W to 12 W for 64 GB modules in the "
        "R760xs manual."
    ),
    novice=(
        "One of eight banks of memory slots, two beside each processor. "
        "Each bank has eight slots, drawn here in pairs. Dell says the "
        "server has 64 slots in all and holds up to 16 terabytes. Memory "
        "modules use power too, though far less than processors. This twin "
        "guesses 8 watts for each module, because Dell does not publish a "
        "figure. In the light build only half the slots are filled, and "
        "only the first bank beside each processor lights up."
    ),
    expert=(
        "One of eight banks: 8 slots, 4 channels at 2DPC. 64 RDIMM slots, "
        "16 TB, up to 4800 MT/s (Dell); 4800 at 1DPC, 4400 at 2DPC (Intel). "
        "8 W per 64 GB RDIMM is an estimate."
    ),
)

_PCIE_DESC = (
    "One of eight PCIe slots at the rear (Dell's product page: slots 1, 2, 7 "
    "and 8 are x16 Gen5 or x8 Gen4, full height; 3 and 6 are x16 Gen5, low "
    "profile; 4 and 5 are x16 Gen5, full height). With all the risers "
    "fitted each processor has two of the eight (Dell's technical guide, "
    "Table 15). The twin books 25 W for a fitted card. That is an estimate, "
    "and also the most Dell's air-cooling rules allow a card in this "
    "server."
)

_PSU_DESC = L(
    standard=(
        "One of two power supply bays. Dell's product page lists five "
        "hot-swap supplies: 1,100 W Titanium, 1,400 W Platinum and 2,400 W "
        "Platinum for 100 to 240 V AC, and 1,800 W Titanium and 2,800 W "
        "Titanium for 200 to 240 V AC only. The four-socket 4U R960 has "
        "four bays; this chassis has two, with 1+1 redundancy (Dell's "
        "technical guide), so either supply alone has to carry the whole "
        "build. On a 100 to 120 V feed the guide rates the 1,100 W and "
        "1,400 W supplies at 1,050 W and the 2,400 W supply at 1,400 W. It "
        "also lists a higher peak output for each and does not say how "
        "long it lasts, so the twin leaves the peaks out of its verdict."
    ),
    novice=(
        "One of the two power supplies. A power supply turns mains "
        "electricity into the low voltages the parts inside use. Dell "
        "sells five sizes for this server, from 1,100 to 2,800 watts. The "
        "bigger sibling of this server has room for four supplies. This "
        "one has room for two. So if you want the server to survive a "
        "failed supply, the one that is left has to run everything alone. "
        "How much a supply can give also depends on the mains voltage. On "
        "the higher voltage that data centres use, a supply gives its full "
        "rating. On ordinary 100 to 120 volt mains it gives less, and the "
        "two largest are not offered for that voltage at all."
    ),
    expert=(
        "One of two PSU bays, 1+1 (Technical Guide). 1,100 W Ti, 1,400 W "
        "Pt, 2,400 W Pt at 100-240 V AC; 1,800 W Ti, 2,800 W Ti at 200-240 "
        "V AC only. Low line: 1,050 / 1,050 / 1,400 W (Table 32). Peaks "
        "listed without a duration; not used."
    ),
)

_FEED_DESC = L(
    standard=(
        "One of the two feeds, drawn outside the chassis: the outlet or "
        "rack power strip a supply's cord plugs into. A feed is not a Dell "
        "part. It is here because its voltage decides what the supply "
        "beside it can give. The trace uses two cases: a 200 to 240 V "
        "feed, where a supply gives its full rating, and a 100 to 120 V "
        "feed, where a 2,400 W supply gives 1,400 W. Amps are worked at "
        "200 V from the efficiency targets in Dell's guide and at 120 V "
        "from the 80 PLUS minimum, and are estimates."
    ),
    novice=(
        "One of the two places the server plugs in. It is not part of the "
        "server, but it is drawn here because it matters more than you "
        "would think. Mains electricity comes at different voltages. Homes "
        "and offices in North America have 120 volts at an ordinary "
        "outlet. Data centres usually provide 208 or 230 volts. A power "
        "supply can turn out more power from the higher voltage. So the "
        "same server with the same supplies can be protected against a "
        "supply failure in one room and not in another."
    ),
    expert=(
        "One of two feeds (not a Dell part). High line 200-240 V: full "
        "rating. Low line 100-120 V: derated or not rated. Amps at 200 V "
        "and 120 V via Dell's targets and the 80 PLUS minimum: estimates."
    ),
)


def _fan(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"fan-{i}", kind="cooling", label=f"fan {i}",
        x=11, y=4 + (i - 1) * 9.4, w=4, h=8.4, description=_FAN_DESC,
    )


#: Each socket's quadrant: (x of its left edge, y of its top edge).
QUADRANT = {1: (17, 38), 2: (45.5, 38), 3: (17, 5), 4: (45.5, 5)}
QUADRANT_H = 21.0
BANK_W = 8.0
CPU_W = 8.0


def _socket(i: int) -> list[NodeRegion]:
    x0, y0 = QUADRANT[i]
    board = "system board" if i <= 2 else "PEM board"

    def bank(letter: str, x: float, channels: str) -> NodeRegion:
        return NodeRegion(
            id=f"dimm-{i}{letter}", kind="memory", label=f"DIMMs {i}{channels}",
            x=x, y=y0, w=BANK_W, h=QUADRANT_H, description=_BANK_DESC,
            socket=i, slots=SLOTS_PER_BANK, channels=CHANNELS_PER_BANK,
        )

    return [
        bank("a", x0, "A"),
        NodeRegion(
            id=f"cpu-{i}", kind="cpu", label=f"CPU {i} · {board}",
            x=x0 + 9.5, y=y0, w=CPU_W, h=QUADRANT_H, description=_CPU_DESC, socket=i,
        ),
        bank("b", x0 + 19, "B"),
    ]


def _pcie(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"pcie-{i}", kind="pcie", label=f"PCIe slot {i}",
        x=75, y=4 + (i - 1) * 4.1, w=8, h=3.3, description=_PCIE_DESC,
    )


def _psu(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"psu-{i}", kind="power", label=f"PSU {i}",
        x=85, y=4 + (i - 1) * 29, w=6, h=27, description=_PSU_DESC,
    )


def _feed(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"feed-{i}", kind="outlet", label=f"feed {i}",
        x=93, y=4 + (i - 1) * 29, w=5.5, h=27, description=_FEED_DESC,
    )


REGIONS: list[NodeRegion] = [
    NodeRegion(
        id="drive-bay", kind="storage", label="front drive bay",
        x=2, y=4, w=7, h=56,
        description=(
            "The front drive bay. Dell's product page lists up to 24 "
            "2.5-inch NVMe drives or up to eight EDSFF E3.S Gen5 NVMe "
            "drives at the front, and up to two 2.5-inch SAS or SATA drives "
            "at the rear. The page's two drive sections give different "
            "capacity totals for some layouts, so the twin quotes none. It "
            "books 12 W for each NVMe drive, an estimate."
        ),
    ),
    *[_fan(i) for i in range(1, FAN_COUNT + 1)],
    *[r for i in (3, 4, 1, 2) for r in _socket(i)],
    *[_pcie(i) for i in range(1, PCIE_SLOTS + 1)],
    NodeRegion(
        id="ocp", kind="pcie", label="OCP / LOM",
        x=75, y=38.5, w=8, h=5,
        description=(
            "The network card slot. The twin counts its watts with the "
            "system board, in one 60 W estimate that also covers the "
            "management controller and the boot module."
        ),
    ),
    NodeRegion(
        id="idrac", kind="management", label="iDRAC9",
        x=75, y=45, w=8, h=5,
        description=(
            "iDRAC9, the management controller (Dell's product page lists "
            "iDRAC9, iDRAC Direct, the Redfish API and Quick Sync 2). It is "
            "awake whenever a supply has AC. It also monitors the supplies "
            "and can cap the server's power. What it does after a supply "
            "loss is not in Dell's technical guide beyond one sentence: "
            "system performance may be reduced."
        ),
    ),
    NodeRegion(
        id="boss", kind="storage", label="BOSS-N1",
        x=75, y=51.5, w=8, h=5,
        description=(
            "The boot module. Dell's page lists BOSS-N1 among the storage "
            "controllers. Its watts are inside the 60 W board estimate."
        ),
    ),
    *[_psu(i) for i in range(1, PSU_BAYS + 1)],
    *[_feed(i) for i in range(1, PSU_BAYS + 1)],
]


US_PAGE = "https://www.dell.com/en-us/shop/ipovw/poweredge-r860"
CA_PAGE = "https://www.dell.com/en-ca/shop/ipovw/poweredge-r860"
MANUAL_PSU = "https://www.dell.com/support/manuals/en-us/poweredge-r860/per860_ism_pub/psu-specifications"
TECH_GUIDE = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r860-technical-guide.pdf"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r860-spec-sheet.pdf"
INTEL_8490H = "https://www.intel.com/content/www/us/en/products/sku/231747/intel-xeon-platinum-8490h-processor-112-5m-cache-1-90-ghz/specifications.html"
INTEL_6418H = "https://www.intel.com/content/www/us/en/products/sku/232390/intel-xeon-gold-6418h-processor-60m-cache-2-10-ghz/specifications.html"


ANATOMY = NodeAnatomy(
    id="poweredge-r860",
    name="Dell PowerEdge R860",
    vendor="Dell Technologies",
    form_factor="2U rack server, four sockets",
    generation="4th Gen Intel Xeon Scalable (Intel launch Q1 2023)",
    year=2023,
    width=100,
    height=64,
    regions=REGIONS,
    overview=L(
        novice=(
            "A server is a computer built to sit in a rack and run other "
            "people's programs all day. Most have one or two processors. "
            "The Dell PowerEdge R860 has four, with 64 slots for memory, "
            "in a box only 87 millimetres high. Dell makes a taller server "
            "with the same four processors, the R960, and that one has "
            "room for four power supplies. This one has room for two. Two "
            "supplies are there so that one can fail without the server "
            "stopping, which means the one that is left has to power "
            "everything by itself. Whether it can depends on two things: "
            "how much the parts inside need, and how much a supply can "
            "give. The second one changes with the mains voltage. On 200 "
            "to 240 volts, the kind data centres use, a supply gives its "
            "full rating. On ordinary 100 to 120 volts it gives less. The "
            "twin builds the server two ways, pulls a supply out, and "
            "then moves the bigger build onto low-voltage mains, where "
            "the protection quietly disappears. The watts for the "
            "processors are Intel's. The watts for everything else are "
            "this twin's estimates, and it says so wherever it uses them."
        ),
        plain=(
            "The PowerEdge R860 puts four processors and 64 memory slots "
            "in a 2U server with two power supplies. Its taller sibling, "
            "the R960, has four. With two supplies, being redundant means "
            "one supply can run the whole server. That depends on the "
            "build and on the mains voltage: a supply gives its full "
            "rating at 200 to 240 V and less at 100 to 120 V. The twin "
            "shows a light build and a full build, removes a supply from "
            "each, then moves the full build to a 100 to 120 V feed, where "
            "one supply is no longer enough. Processor watts are Intel's "
            "figures; all other watts are estimates."
        ),
        standard=(
            "The PowerEdge R860 is Dell's four-socket 2U rack server: up "
            "to four 4th Generation Intel Xeon Scalable processors with up "
            "to 60 cores each and 64 DDR5 RDIMM slots, 16 TB at most. The "
            "4U R960 holds the same sockets and memory on four power "
            "supplies; the R860 has two. With two, redundancy is 1+1, so "
            "either supply alone must carry the whole build, and what a "
            "supply gives depends on the feed. Dell lists five supplies. "
            "Three accept 100 to 240 V AC and two (1,800 W and 2,800 W) "
            "200 to 240 V only. On 100 to 120 V the largest output on the "
            "list is 1,400 W, from the 2,400 W supply (Dell's technical "
            "guide). The trace computes a build's watts from "
            "its parts and judges it against one supply at the feed's "
            "voltage: a light build that a 1,400 W supply carries, a full "
            "build that needs 2,400 W, and that full build on a 100 to "
            "120 V feed, where 1+1 is lost. Processor watts are Intel's "
            "TDP; every other wattage is an estimate, and each verdict "
            "comes with how far the estimates could move before it flips."
        ),
        technical=(
            "R860: 2U, four 4th Gen Xeon SP sockets, 64 DDR5 RDIMM slots, "
            "two PSU bays against the R960's four, so redundancy is 1+1. "
            "Five supplies: 1,100 W Ti, 1,400 W Pt, 2,400 W Pt at 100 to "
            "240 V AC; 1,800 W Ti, 2,800 W Ti at 200 to 240 V only. Low "
            "line outputs 1,050, 1,050 and 1,400 W (Table 32). "
            "Verdict: build DC watts against one supply's output at the "
            "feed's voltage. Processor TDP sourced from Intel; other "
            "parts estimated, with the scale at which each verdict flips."
        ),
        expert=(
            "R860: 2U 4S, 64 DIMMs, 2 PSU bays, 1+1 only. PSUs 1,100 to "
            "2,800 W; 1,800 and 2,800 W are 200-240 V only; largest "
            "low-line output 1,400 W. Verdict = build DC <= one supply at "
            "the feed's voltage. TDP sourced, the rest estimated."
        ),
    ),
    stats=[
        Stat(label="Processors", value="Up to four 4th Gen Intel Xeon Scalable, up to 60 cores each (Dell)"),
        Stat(label="Memory", value="64 DDR5 RDIMM slots, up to 4800 MT/s, 16 TB maximum (Dell)"),
        Stat(label="Memory per processor", value="16 slots on 8 channels (derived; 8 channels per Intel)"),
        Stat(label="Memory speed", value="4800 MT/s at one DIMM per channel, 4400 at two (Intel, both processors used)"),
        Stat(label="Power supplies", value="Two, with 1+1 redundancy (Dell technical guide); the 4U R960 has four"),
        Stat(label="Supply options", value="1,100 W Titanium, 1,400 W Platinum, 1,800 W Titanium, 2,400 W Platinum, 2,800 W Titanium (Dell)"),
        Stat(label="Input range", value="100 to 240 V AC for 1,100, 1,400 and 2,400 W; 200 to 240 V AC only for 1,800 and 2,800 W (Dell)"),
        Stat(label="Output at 100 to 120 V", value="1,050 W, 1,050 W and 1,400 W for the 1,100, 1,400 and 2,400 W supplies (Dell technical guide)"),
        Stat(label="Peak output", value="2,380 W at 100 to 120 V for the 2,400 W supply (Dell technical guide, no duration given; not used)"),
        Stat(label="Supported processors", value="Ten, 8 to 60 cores and 165 to 350 W (Dell technical guide)"),
        Stat(label="Processor watts used", value="185 W (Xeon Gold 6418H) and 350 W (Xeon Platinum 8490H), TDP from Intel and Dell"),
        Stat(label="Other part watts", value="Estimates: 8 W per DIMM, 12 W per NVMe drive, 25 W per card, 12 or 20 W per fan, 60 W board"),
        Stat(label="Cooling", value="Up to six fans; direct liquid cooling optional (Dell)"),
        Stat(label="Expansion", value="Eight PCIe slots, Gen5 x16 or Gen4 x8 by slot (Dell)"),
        Stat(label="Drives", value="Up to 24 x 2.5-inch NVMe or 8 x E3.S at the front; up to 2 x 2.5-inch at the rear (Dell)"),
        Stat(label="Size", value="2U, 86.8 mm high, 482 mm wide, 883.2 mm deep with bezel, 42.97 kg at most (Dell)"),
        Stat(label="Availability", value="Listed with Contact Sales; no price on Dell's page, none quoted here"),
    ],
    sources=[
        SourceLink(
            label="Dell: PowerEdge R860 product page, US (2U, sockets, cores, memory, five supplies with class and input range, fans, slots, size; Contact Sales, no price)",
            url=US_PAGE,
        ),
        SourceLink(
            label="Dell: PowerEdge R860 product page, Canada (the same five supplies and input ranges)",
            url=CA_PAGE,
        ),
        SourceLink(
            label="Dell: PowerEdge R860 Technical Guide, Rev. A05 (two supplies with 1+1, output at high and low line, cords, efficiency targets, supported processors, memory speeds, thermal tables)",
            url=TECH_GUIDE,
        ),
        SourceLink(
            label="Dell: PowerEdge R860 specification sheet (the five supplies and input ranges, drives, cooling, size, no GPU option)",
            url=SPEC_SHEET,
        ),
        SourceLink(
            label="Dell R860 Installation and Service Manual: PSU specifications (not opened: HTTP 403 on 2026-12-19; nothing in the twin rests on it)",
            url=MANUAL_PSU,
        ),
        SourceLink(
            label="Intel: Xeon Platinum 8490H specifications (60 cores, TDP 350 W, 8 memory channels, 4800 MT/s 1DPC and 4400 MT/s 2DPC, scalability S8S)",
            url=INTEL_8490H,
        ),
        SourceLink(
            label="Intel: Xeon Gold 6418H specifications (24 cores, TDP 185 W, 8 memory channels, 4800 MT/s 1DPC and 4400 MT/s 2DPC, scalability S4S)",
            url=INTEL_6418H,
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
FEED_INTRO_TITLE = L(
    novice="Two power supplies, and whether one of them is enough",
    plain="Can one power supply run the whole server?",
    standard="Four sockets on two supplies: redundancy depends on the feed",
    technical="1+1 on a four-socket 2U: build watts against one supply at the feed's voltage",
    expert="R860 1+1 feasibility by feed voltage",
)

FEED_INTRO = L(
    novice=(
        "This server has four processors and two power supplies. Two "
        "supplies are fitted so that one can fail and the server keeps "
        "running, and that only works if one supply is big enough for "
        "everything. Play the timeline. A light build runs and survives "
        "losing a supply. A full build with bigger supplies does the same. "
        "Then the full build is moved to ordinary 100 to 120 volt mains, "
        "where each supply can give less, and the protection is gone even "
        "though the server still runs. Watch the counters on the right. "
        "The processors' watts are Intel's figures. All the other watts "
        "are estimates."
    ),
    plain=(
        "The R860 has two power supplies, so being redundant means one "
        "supply can carry the whole server. The trace runs a light build "
        "and a full build, removes a supply from each, and then moves the "
        "full build to a 100 to 120 V feed. There a 2,400 W supply gives "
        "1,400 W, and one supply is no longer enough. Processor watts are "
        "Intel's; the rest are estimates."
    ),
    standard=(
        "The R860 folds the R960's four sockets and 64 DIMMs into 2U with "
        "two supply bays instead of four. The trace computes each build's "
        "DC watts from its parts and compares it with one supply's output "
        "at the feed's voltage. The light build (1,226 W) is redundant on "
        "1,400 W supplies at 200 to 240 V. The full build (2,288 W) is "
        "redundant on 2,400 W supplies at 200 to 240 V and loses 1+1 on a "
        "100 to 120 V feed, where one supply gives 1,400 W. Only the "
        "processors' watts are sourced (Intel's TDP); the other parts are "
        "estimates, and the table under the map shows how far they could "
        "move before each verdict flips. Supply outputs are from Dell's "
        "technical guide."
    ),
    technical=(
        "Verdict: build DC watts <= one supply's output at the feed's "
        "voltage. Light 1,226 W on 2 x 1,400 W: holds at high line, fails "
        "at low line (1,050 W). Full 2,288 W on 2 x 2,400 W: holds at high "
        "line (112 W headroom), fails at low line (1,400 W, 888 W short). "
        "TDP and supply outputs sourced; other parts estimated."
    ),
    expert=(
        "1+1 iff build DC <= single-supply output at line. Full build: "
        "2,288 W, ok on 2,400 W at 200-240 V, -888 W at 100-120 V. TDP "
        "sourced, rest estimated."
    ),
)
