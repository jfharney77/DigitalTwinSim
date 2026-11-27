"""Configuration catalog for the Pro Rugged 14 twin — backend data, not
frontend code. Categories map onto the power map via ``region_ids`` so the UI
can light up where an option lives. Copy is written for a technically skilled
reader new to rugged laptops; vocabulary (hot swap, watt-hour, nit, IP rating,
MIL-STD-810H, GNSS, LPCAMM2) is spelled out on first use. Each option says
which generation it belongs to. Figures are sourced where the anatomy lists a
source; watts and hours are illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_BAYS = ["bay-left", "bay-right"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="generation",
        name="Generation",
        blurb=(
            "Two machines carry the name. The battery bays, the 53.5 Wh "
            "packs, the IP53 rating and the MIL-STD-810H testing are common "
            "to both; the processor, memory and panel shape differ."
        ),
        limits="Chosen at purchase; the two generations are different chassis",
        region_ids=["soc", "memory", "panel"],
        options=[
            CatalogOption(
                id="rb14250",
                name="Pro Rugged 14 RB14250 (2025)",
                summary="The first Pro Rugged 14: Core Ultra Series 1, DDR5 SODIMM, 16:9 panel.",
                details=(
                    "Intel Core Ultra 5 125U or 135U, or Core Ultra 7 165U "
                    "(15 W base power), two DDR5-5600 SODIMM slots up to "
                    "64 GB, and a 14-inch 1920 x 1080 panel at 400 nits or "
                    "1,100 nits with touch. From 2.04 kg and 33.6 mm thick "
                    "(StorageReview). This is the machine reviewers tested "
                    "and the one Dell's RB14250 configurator describes."
                ),
            ),
            CatalogOption(
                id="pr514260",
                name="Pro Rugged 14 PR514260 (October 2026 refresh)",
                summary="The refresh: Core Ultra Series 3, replaceable LPCAMM2 memory, 16:10 panel.",
                details=(
                    "Intel Core Ultra 5 335 or 336H, or Core Ultra 7 366H, "
                    "LPCAMM2 memory in 16, 32 or 64 GB at up to 8,533 MT/s, "
                    "a 16:10 1920 x 1200 panel, Wi-Fi 7, an optional "
                    "Snapdragon X72 5G modem and an optional NVIDIA RTX Pro "
                    "500 with the 366H. From 2.13 kg. StorageReview "
                    "reported it available on Dell.com from early October "
                    "2026. The hot-swappable 53.5 Wh packs carry over "
                    "unchanged, so this twin's trace applies to both."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="batteries",
        name="Battery packs",
        blurb=(
            "One 3-cell, 53.5 Wh pack is standard. The second bay ships "
            "with a cover unless a second pack is ordered, and hot "
            "swapping needs both bays filled."
        ),
        limits="Two bays; up to two packs seated at once",
        region_ids=_BAYS,
        options=[
            CatalogOption(
                id="one-pack",
                name="One pack and a bay cover",
                summary="The base configuration: 53.5 Wh, and a swap means a shutdown.",
                details=(
                    "With one pack seated there is nothing to carry the "
                    "load while it is out, so replacing it means shutting "
                    "down or plugging in first. On Dell's RB14250 "
                    "configurator the second position defaults to a bay "
                    "cover."
                ),
            ),
            CatalogOption(
                id="two-packs",
                name="Two packs",
                summary="Both bays filled: 107 Wh on board, and either pack can be swapped live.",
                details=(
                    "The configuration this twin models. Two 53.5 Wh packs "
                    "are 107 Wh on board, and because both feed one power "
                    "bus, either can be pulled while the other carries the "
                    "load. Dell's RB14250 configurator lists the second "
                    "pack as a low-cost option."
                ),
            ),
            CatalogOption(
                id="long-life-pack",
                name="Long-life-cycle pack",
                summary="A pack built for more charge cycles, with a longer warranty.",
                details=(
                    "Dell lists ExpressCharge-capable packs (faster "
                    "charging) and a long-life-cycle pack with a three-year "
                    "warranty. A fleet that swaps packs every shift cycles "
                    "them hard, which is the case the long-life pack is "
                    "for. The capacity is the same 53.5 Wh."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hot-swap",
        name="Hot swap and spares",
        blurb=(
            "Not a line item on the order, but the practice the two bays "
            "exist for: which pack to pull, when, and what has to be in "
            "the bag."
        ),
        limits="Never both bays open at once; a swap needs a charged spare",
        region_ids=[*_BAYS, "latch-left", "latch-right", "selector", "bus"],
        options=[
            CatalogOption(
                id="spare-packs",
                name="Charged spare packs",
                summary="The claim depends on them: no charged spare, no swap.",
                details=(
                    "A hot swap replaces a low pack with a charged one, so "
                    "the laptop never stopping is a statement about "
                    "logistics as much as electronics. In the twin's shift "
                    "two spares are used over eleven hours. The count "
                    "needed is arithmetic: the shift's watt-hours divided "
                    "by what one pack usefully holds, less the two packs "
                    "already seated. The PhysicsClient app in this repo "
                    "runs the same battery arithmetic as an interactive "
                    "simulator."
                ),
            ),
            CatalogOption(
                id="swap-discipline",
                name="Swap the low pack, one bay at a time",
                summary="While a bay is open one pack carries everything, with nothing behind it.",
                details=(
                    "The honest cost of the feature. Between pulling a "
                    "pack and seating its replacement the machine has one "
                    "source. Pulling the pack that is supplying, when the "
                    "other is empty or absent, ends the session at once. "
                    "The packs carry charge-level lights so the low one "
                    "can be identified first. How long the remaining pack "
                    "can carry the load alone is its watt-hours divided by "
                    "the watts being drawn, so a 1,100-nit screen and a "
                    "transmitting 5G modem shorten the margin."
                ),
            ),
            CatalogOption(
                id="one-at-a-time",
                name="One pack supplies at a time (the twin's reading)",
                summary="How the two packs share the load is not published; this is the twin's model.",
                details=(
                    "The sources this twin could open say the packs are hot "
                    "swappable and do not describe how two seated packs "
                    "share the load. The twin models sequential discharge: "
                    "one pack feeds the bus, and at about 10% charge the "
                    "embedded controller moves the load to the other, "
                    "connecting it before releasing the first. If the real "
                    "machine instead drains both packs together, the "
                    "ledger's totals still hold, but both packs would run "
                    "low at the same time and the advice on when to swap "
                    "would change."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "The processor sets the floor of the power draw. In field use "
            "the screen and the radios usually add more than the processor "
            "does."
        ),
        limits="One soldered processor, fixed by the configuration ordered",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="series1-u",
                name="Core Ultra 5 125U / 135U, Core Ultra 7 165U (RB14250)",
                summary="Series 1 U-class chips with a 15 W base power.",
                details=(
                    "The RB14250's processors, with Intel vPro on the "
                    "business configurations. U-class parts are the "
                    "low-power end of the range, a sensible match for a "
                    "machine whose day is forms, maps and telemetry."
                ),
            ),
            CatalogOption(
                id="series3",
                name="Core Ultra 5 335 / 336H, Core Ultra 7 366H (2026 refresh)",
                summary="Series 3 chips with 8, 12 or 16 cores.",
                details=(
                    "The refresh's processors: the 335 with 8 cores, the "
                    "336H with 12 and the 366H with 16, each with a neural "
                    "processing unit for on-device AI (StorageReview). The "
                    "H-class chips can draw more under load, which shows "
                    "up in the ledger as packs emptying sooner during "
                    "heavy work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "Replaceable on both generations, in two different forms."
        ),
        limits="Two SODIMM slots (RB14250) or one LPCAMM2 module (2026 refresh)",
        region_ids=["memory"],
        options=[
            CatalogOption(
                id="ddr5-sodimm",
                name="DDR5-5600 SODIMM (RB14250)",
                summary="Two standard laptop memory sticks, up to 64 GB.",
                details=(
                    "The long-established socketed laptop memory format. "
                    "Two slots, up to 64 GB in total."
                ),
            ),
            CatalogOption(
                id="lpcamm2",
                name="LPCAMM2 (2026 refresh)",
                summary="A flat, screwed-down module of low-power memory: 16, 32 or 64 GB.",
                details=(
                    "LPCAMM2 packages low-power (LPDDR5X-class) memory as a "
                    "replaceable module that is screwed to the board "
                    "instead of soldered, at up to 8,533 MT/s here. It "
                    "gives the low idle power of soldered memory and "
                    "keeps the part serviceable, which suits a machine "
                    "kept in a fleet for years."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=(
            "The brightness option is the biggest battery decision on the "
            "order: light output costs power roughly in proportion."
        ),
        limits="One 14-inch panel; brightness and touch fixed at purchase",
        region_ids=["panel"],
        options=[
            CatalogOption(
                id="panel-400",
                name="400-nit non-touch panel",
                summary="The base panel: fine in a cab, hard to read in direct sun.",
                details=(
                    "A nit is a unit of screen brightness. 400 nits is "
                    "comfortable indoors and in a vehicle. Offered on both "
                    "generations."
                ),
            ),
            CatalogOption(
                id="panel-1100",
                name="1,100-nit sunlight-readable panel",
                summary="Readable in direct sun, at a real cost in watts.",
                details=(
                    "On the RB14250 the 1,100-nit panel comes with touch; "
                    "on the 2026 refresh it is offered with or without "
                    "touch, and the touch layer works with gloves and when "
                    "wet. In the twin's shift, full brightness and the 5G "
                    "uplink together double the draw from 8.5 W to 17 W "
                    "(illustrative), which halves how long one pack "
                    "carries the machine alone."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Radios",
        blurb=(
            "Wi-Fi is standard. The 5G modem and the satellite-positioning "
            "receiver are options, and each generation uses different "
            "parts."
        ),
        limits="One mobile-broadband slot and one GNSS option per machine",
        region_ids=["modem-5g", "gnss", "wifi"],
        options=[
            CatalogOption(
                id="five-g",
                name="5G mobile broadband (optional)",
                summary="Snapdragon X62 on the RB14250, Snapdragon X72 on the 2026 refresh.",
                details=(
                    "A cellular modem for work beyond Wi-Fi. Transmitting "
                    "to a distant tower is power-hungry, so heavy uploads "
                    "in weak coverage shorten a pack noticeably. The "
                    "refresh also offers pass-through connectors for "
                    "external vehicle antennas (StorageReview)."
                ),
            ),
            CatalogOption(
                id="gnss",
                name="Dedicated GNSS receiver (optional)",
                summary="Satellite positioning: u-blox NEO-M9N on the RB14250, a discrete receiver on the refresh.",
                details=(
                    "GNSS is the general term for GPS and the other "
                    "satellite-positioning systems. A dedicated receiver "
                    "holds a position fix more reliably than a modem's "
                    "built-in one. It only receives, so its draw is small."
                ),
            ),
            CatalogOption(
                id="wifi",
                name="Wi-Fi and Bluetooth",
                summary="Standard; Wi-Fi 7 on the 2026 refresh.",
                details=(
                    "The link used in the vehicle and at the depot. The "
                    "twin's cab stretches use it in place of 5G, part of "
                    "why they draw half as much."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ruggedness",
        name="Ruggedness",
        blurb=(
            "What semi-rugged means here, in the terms the ratings use. "
            "Both ratings apply to both generations."
        ),
        limits="Semi-rugged: the fully rugged sibling is the Pro Rugged 13 Extreme (IP66)",
        region_ids=["latch-left", "latch-right"],
        options=[
            CatalogOption(
                id="ip53",
                name="IP53 ingress rating",
                summary="Dust-protected, and protected against spraying water.",
                details=(
                    "An IP rating has two digits. The 5 means dust may get "
                    "in but not enough to interfere with operation; the 3 "
                    "means water sprayed at up to 60 degrees from vertical "
                    "does no harm. It is not a submersion rating. The "
                    "battery bays are openings in the chassis, which is "
                    "part of what any ingress rating on a hot-swap machine "
                    "has to account for."
                ),
            ),
            CatalogOption(
                id="mil-std-810h",
                name="MIL-STD-810H testing",
                summary="Drops from 36 inches, vibration, dust, humidity, altitude, temperature extremes.",
                details=(
                    "MIL-STD-810H is a US military standard that defines "
                    "test methods, not a single pass mark, so what matters "
                    "is which tests were run. For this machine the "
                    "reported set includes 36-inch (0.91 m) transit and "
                    "operating drops, blowing dust, vibration, functional "
                    "shock, humidity, altitude and thermal extremes, with "
                    "an operating range of -29 to 63 C."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="charging",
        name="Charging",
        blurb=(
            "How packs are refilled when a socket is available. The twin's "
            "shift never uses it, which is the point of the shift."
        ),
        limits="Charging happens through the laptop, or in whatever charger the fleet uses for spares",
        region_ids=["dc-in"],
        options=[
            CatalogOption(
                id="ac-adapter",
                name="AC adapter or USB-C Power Delivery",
                summary="Refills the seated packs at a desk or depot.",
                details=(
                    "The laptop charges its seated packs from its adapter; "
                    "the RB14250 also has Thunderbolt 4 ports with Power "
                    "Delivery. ExpressCharge-capable packs charge faster."
                ),
            ),
            CatalogOption(
                id="vehicle-dock",
                name="Vehicle dock",
                summary="Power and antennas in the cab; the refresh has a redesigned dock.",
                details=(
                    "A dock in the vehicle powers the laptop and charges "
                    "its packs while driving. Where a dock exists, a shift "
                    "needs fewer spares; this twin's trace deliberately "
                    "leaves it out to show the swap carrying the whole "
                    "day."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics",
        blurb=(
            "Integrated graphics on every configuration, with one discrete "
            "option on the refresh."
        ),
        limits="The discrete GPU is offered only with the Core Ultra 7 366H",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="integrated",
                name="Integrated Intel graphics",
                summary="Standard on both generations; the low-power choice.",
                details=(
                    "Enough for maps, forms, video calls and CAD viewing, "
                    "and the choice that keeps the draw, and so the number "
                    "of swaps, down."
                ),
            ),
            CatalogOption(
                id="rtx-pro-500",
                name="NVIDIA RTX Pro 500 (2026 refresh)",
                summary="A discrete GPU with 6 GB of memory, for field visualization and AI work.",
                details=(
                    "Available only with the Core Ultra 7 366H. A discrete "
                    "GPU under load can draw more than the rest of the "
                    "machine combined, so a pack that lasts hours on forms "
                    "lasts far less on rendering. The twin's shift does "
                    "not include GPU work."
                ),
            ),
        ],
    ),
]
