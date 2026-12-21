"""Component catalog for the PowerEdge R860 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the map's regions
via ``region_ids`` so the UI can light up where an option physically lives.
Counts, supply options and input ranges are from Dell's R860 product page,
read on 2026-12-19; supply outputs by voltage, supported processors and
thermal limits are from Dell's R860 Technical Guide, Rev. A05, read the same
day. Every wattage except a supply's or a processor's is the twin's estimate
and is labelled. No price is quoted: Dell's page offers
Contact Sales."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_CPUS = [f"cpu-{i}" for i in range(1, 5)]
_BANKS = [f"dimm-{i}{b}" for i in range(1, 5) for b in "ab"]
_PCIE = [f"pcie-{i}" for i in range(1, 9)]
_PSUS = ["psu-1", "psu-2"]
_FEEDS = ["feed-1", "feed-2"]

_GUIDE = "Dell's technical guide"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb="Two bays. Whatever goes in them, one has to be enough.",
        limits="Two supplies, 1+1 (Dell's technical guide); five options, 1,100 to 2,800 W (Dell)",
        region_ids=_PSUS,
        options=[
            CatalogOption(
                id="psu-1100",
                name="1,100 W Titanium",
                summary="100 to 240 V AC; 1,050 W on a 100 to 120 V feed.",
                details=L(
                    standard=(
                        "Dell lists it as 1,100 W Titanium, 100 to 240 V AC "
                        "or 240 V HVDC, hot-swap redundant. On a 100 to 120 "
                        f"V feed it gives 1,050 W ({_GUIDE}). Alone it "
                        "cannot carry either of the twin's builds: the "
                        "light build asks for 1,226 W."
                    ),
                    novice=(
                        "The smallest supply Dell offers for this server. "
                        "It works on any mains voltage from 100 to 240 "
                        "volts and gives 1,100 watts on the higher "
                        "voltages, a little less on the lower ones. Even "
                        "the twin's light build needs slightly more than "
                        "one of these can give, so a pair of them would "
                        "run it but would not protect it."
                    ),
                    expert="1,100 W Ti, 100-240 V AC; 1,050 W low line. Below both builds.",
                ),
            ),
            CatalogOption(
                id="psu-1400",
                name="1,400 W Platinum",
                summary="100 to 240 V AC; carries the light build alone at 200 to 240 V.",
                details=L(
                    standard=(
                        "1,400 W Platinum, 100 to 240 V AC or 240 V HVDC. "
                        "At 200 to 240 V one unit carries the 1,226 W light "
                        "build with 174 W spare, so a pair is 1+1. On a 100 "
                        f"to 120 V feed it gives 1,050 W ({_GUIDE}), 176 W "
                        "short of the same build."
                    ),
                    novice=(
                        "The supply the twin's light build uses. On data "
                        "centre mains one of them can run the light build "
                        "alone, with some to spare, so a pair gives real "
                        "protection. On ordinary 120 volt mains one of "
                        "them falls a little short."
                    ),
                    expert="1,400 W Pt. Light build: +174 W at high line, -176 W at low line (1,050 W).",
                ),
            ),
            CatalogOption(
                id="psu-1800",
                name="1,800 W Titanium",
                summary="200 to 240 V AC only (Dell).",
                details=(
                    "1,800 W Titanium, listed by Dell for 200 to 240 V AC or "
                    "240 V HVDC only, so it is not rated on a 100 to 120 V "
                    "feed. At 200 to 240 V one unit carries the light build "
                    "and falls 488 W short of the 2,288 W full build."
                ),
            ),
            CatalogOption(
                id="psu-2400",
                name="2,400 W Platinum",
                summary="100 to 240 V AC; 1,400 W on a 100 to 120 V feed.",
                details=L(
                    standard=(
                        "2,400 W Platinum, 100 to 240 V AC or 240 V HVDC. "
                        "At 200 to 240 V one unit carries the 2,288 W full "
                        "build with 112 W spare. On a 100 to 120 V feed it "
                        f"gives 1,400 W ({_GUIDE}), the largest output of "
                        "any supply on the list at that voltage, and 888 W "
                        "short of the full build. Four 350 W processors "
                        "are 1,400 W by themselves."
                    ),
                    novice=(
                        "The supply the twin's full build uses. On data "
                        "centre mains one of them gives 2,400 watts and "
                        "can run the full build alone. On ordinary 120 "
                        "volt mains the same supply gives only 1,400 "
                        "watts. That is still the most any of Dell's five "
                        "supplies can give on that voltage, and it is not "
                        "enough for the full build."
                    ),
                    expert="2,400 W Pt. Full build: +112 W at high line; 1,400 W at low line, -888 W.",
                ),
            ),
            CatalogOption(
                id="psu-2800",
                name="2,800 W Titanium",
                summary="200 to 240 V AC only (Dell); the largest option.",
                details=(
                    "2,800 W Titanium, listed for 200 to 240 V AC or 240 V "
                    "HVDC only. At 200 to 240 V one unit carries the full "
                    "build with 512 W spare. It is not rated on a 100 to "
                    "120 V feed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="feed",
        name="The feed",
        blurb="Not a Dell part. Its voltage decides what a supply gives.",
        limits="The trace uses 200 to 240 V and 100 to 120 V; amps are worked at 200 V and 120 V (estimates)",
        region_ids=_FEEDS,
        options=[
            CatalogOption(
                id="feed-high",
                name="200 to 240 V feed",
                summary="Every supply on Dell's list gives its full rating.",
                details=(
                    "The feed a data hall usually provides. All five "
                    "supplies are listed for it and give their rated "
                    "output, so the choice of supply decides the verdict: "
                    "1,400 W or more for the light build, 2,400 W or 2,800 "
                    "W for the full one."
                ),
            ),
            CatalogOption(
                id="feed-low",
                name="100 to 120 V feed",
                summary="Three supplies are listed for it, and the most any gives is 1,400 W.",
                details=(
                    "An ordinary North American outlet or a 120 V rack "
                    "strip. Dell lists the 1,100 W, 1,400 W and 2,400 W "
                    "supplies for it; the 1,800 W and 2,800 W are 200 to "
                    "240 V only. The outputs at this voltage (1,050 W, "
                    f"1,050 W and 1,400 W) are {_GUIDE}."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb="Four sockets; the only parts whose watts are sourced.",
        limits="Up to four 4th Gen Intel Xeon Scalable, up to 60 cores each (Dell)",
        region_ids=_CPUS,
        options=[
            CatalogOption(
                id="cpu-6418h",
                name="Xeon Gold 6418H",
                summary="24 cores, 185 W TDP, rated by Intel for four sockets.",
                details=(
                    "The light build's processor: 24 cores, a TDP of 185 W, "
                    "eight memory channels and four-socket scalability "
                    "(Intel's specification page). Dell's technical guide "
                    "lists it for the R860. Four are 740 W. TDP is a "
                    "thermal design figure, used here as planning watts."
                ),
            ),
            CatalogOption(
                id="cpu-8490h",
                name="Xeon Platinum 8490H",
                summary="60 cores, 350 W TDP: four are 1,400 W.",
                details=(
                    "The full build's processor: 60 cores, a TDP of 350 W, "
                    "eight memory channels, rated by Intel for up to eight "
                    "sockets. It is the largest of the ten processors in "
                    "Dell's technical guide. Dell's thermal tables hold it "
                    "to a 30 °C room in most chassis; for this build's "
                    "chassis one table prints 35 °C and another 30 °C, and "
                    "the twin uses the lower. Four are 1,400 W, "
                    "equal to the largest supply output on a 100 to 120 V "
                    "feed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="64 slots, sixteen beside each processor.",
        limits="64 DDR5 RDIMM slots, up to 4800 MT/s, 16 TB maximum (Dell)",
        region_ids=_BANKS,
        options=[
            CatalogOption(
                id="dimm-64",
                name="64 GB DDR5 RDIMM",
                summary="Booked at 8 W each, an estimate.",
                details=(
                    "The module both builds use: 32 of them in the light "
                    "build (one per channel, 4800 MT/s by Intel's page) and "
                    "64 in the full build (two per channel, 4400 MT/s). "
                    "The 8 W is this twin's estimate. Dell gives no DIMM "
                    "power for the R860; its R760xs manual prints 7.7 W for "
                    "a 64 GB module at 5200 MT/s and 12 W at 4800 MT/s. At "
                    "12 W the full build would be 2,544 W, and only the "
                    "2,800 W supply could carry it alone."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rest",
        name="Drives, cards, fans and the board",
        blurb="Everything else in the build, all on estimated watts.",
        limits="Up to 24 x 2.5-inch NVMe at the front, eight PCIe slots, up to six fans (Dell)",
        region_ids=["drive-bay", "boss", "ocp", "idrac", *_PCIE, *_FANS],
        options=[
            CatalogOption(
                id="nvme",
                name="2.5-inch NVMe drive",
                summary="Booked at 12 W each, an estimate.",
                details=(
                    "Four in the light build and eight in the full one. "
                    "Dell lists up to 24 at the front. The wattage is an "
                    "estimate."
                ),
            ),
            CatalogOption(
                id="pcie-card",
                name="PCIe card",
                summary="Booked at 25 W each, an estimate.",
                details=(
                    "Two in the light build and four in the full one, of "
                    "the eight slots Dell lists. A network or storage "
                    "card: Dell's specification sheet gives no GPU option, "
                    "and its air-cooling rules do not support a card above "
                    "25 W, which is the figure booked."
                ),
            ),
            CatalogOption(
                id="fans",
                name="Six fans",
                summary="Booked at 12 W each in the light build and 20 W in the full one, estimates.",
                details=(
                    "Dell lists up to six fans and says the server runs on "
                    "with one failed. It publishes no fan watts or speed, "
                    "so the watts are estimates and no speed is given."
                ),
            ),
            CatalogOption(
                id="board",
                name="System board, iDRAC, boot module and network card",
                summary="One 60 W estimate.",
                details=(
                    "What is left once the processors, memory, drives, "
                    "cards and fans are counted, booked as one figure."
                ),
            ),
        ],
    ),
]
