"""Configuration catalog for the Pro Rugged 14 twin — backend data, not
frontend code. Categories map onto the power map via ``region_ids`` so the UI
can light up where an option lives. Copy is written for a technically skilled
reader new to rugged laptops; vocabulary (hot swap, watt-hour, nit, IP rating,
MIL-STD-810H, GNSS, LPCAMM2) is spelled out on first use. Each option says
which generation it belongs to. Figures are sourced where the anatomy lists a
source; watts and hours are illustrative."""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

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
                    L(
                        standard=(
                            "Intel Core Ultra 5 125U or 135U, or Core Ultra 7 165U "
                            "(15 W base power), two DDR5-5600 SODIMM slots up to "
                            "64 GB, and a 14-inch 1920 x 1080 panel at 400 nits or "
                            "1,100 nits with touch. From 2.04 kg and 33.6 mm thick "
                            "(StorageReview). This is the machine reviewers tested "
                            "and the one Dell's RB14250 configurator describes."
                        ),
                        novice=(
                            "This is the earlier of the two machines. Its processor is an "
                            "Intel Core Ultra 5 125U or 135U, or a Core Ultra 7 165U. These "
                            "are low-power chips with a base power of 15 watts. It has two "
                            "slots for memory sticks of a type called DDR5-5600 SODIMM, "
                            "taking up to 64 gigabytes. The screen is 14 inches with 1920 "
                            "by 1080 dots, and it comes at one of two brightness levels: "
                            "400 nits, or 1,100 nits with a touch screen. A nit is a unit "
                            "of brightness. The laptop starts at 2.04 kilograms and is 33.6 "
                            "millimetres thick, according to StorageReview. This is the "
                            "machine that reviewers tested, and the one described by Dell's "
                            "ordering page for the RB14250."
                        ),
                        expert=(
                            "Core Ultra 5 125U/135U or Core Ultra 7 165U (15 W base), two "
                            "DDR5-5600 SODIMM slots to 64 GB, 14-inch 1920 x 1080 at 400 "
                            "nits or 1,100 nits with touch. From 2.04 kg, 33.6 mm "
                            "(StorageReview). The reviewed machine and the one in Dell's "
                            "RB14250 configurator."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pr514260",
                name="Pro Rugged 14 PR514260 (October 2026 refresh)",
                summary="The refresh: Core Ultra Series 3, replaceable LPCAMM2 memory, 16:10 panel.",
                details=(
                    L(
                        standard=(
                            "Intel Core Ultra 5 335 or 336H, or Core Ultra 7 366H, "
                            "LPCAMM2 memory in 16, 32 or 64 GB at up to 8,533 MT/s, "
                            "a 16:10 1920 x 1200 panel, Wi-Fi 7, an optional "
                            "Snapdragon X72 5G modem and an optional NVIDIA RTX Pro "
                            "500 with the 366H. From 2.13 kg. StorageReview "
                            "reported it available on Dell.com from early October "
                            "2026. The hot-swappable 53.5 Wh packs carry over "
                            "unchanged, so this twin's trace applies to both."
                        ),
                        novice=(
                            "This is the newer of the two machines. Its processor is an "
                            "Intel Core Ultra 5 335 or 336H, or a Core Ultra 7 366H. Its "
                            "memory comes as an LPCAMM2 module, a flat replaceable piece, "
                            "in 16, 32 or 64 gigabytes, running at up to 8,533 MT/s, a "
                            "measure of memory speed. The screen is a slightly taller "
                            "shape, 16:10, with 1920 by 1200 dots. It has Wi-Fi 7. A "
                            "Snapdragon X72 modem for 5G mobile networks is optional, and "
                            "so is an NVIDIA RTX Pro 500 graphics chip, which is offered "
                            "only with the 366H processor. It starts at 2.13 kilograms. "
                            "StorageReview reported that it would be on sale at Dell.com "
                            "from early October 2026. The batteries are the same 53.5 "
                            "watt-hour packs, and they can still be changed while the "
                            "machine is running. So the trace in this twin applies to both "
                            "machines."
                        ),
                        expert=(
                            "Core Ultra 5 335/336H or Core Ultra 7 366H, LPCAMM2 at 16, 32 "
                            "or 64 GB up to 8,533 MT/s, 16:10 1920 x 1200, Wi-Fi 7, "
                            "optional Snapdragon X72 5G, optional RTX Pro 500 with the "
                            "366H. From 2.13 kg; on Dell.com from early October 2026 per "
                            "StorageReview. Same hot-swappable 53.5 Wh packs, so the trace "
                            "applies to both."
                        ),
                    )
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
                    L(
                        standard=(
                            "With one pack seated there is nothing to carry the "
                            "load while it is out, so replacing it means shutting "
                            "down or plugging in first. On Dell's RB14250 "
                            "configurator the second position defaults to a bay "
                            "cover."
                        ),
                        novice=(
                            "With only one battery pack in the laptop, nothing else can "
                            "power the machine while that pack is out. So changing it means "
                            "shutting the laptop down first, or plugging it into a charger "
                            "first. On Dell's ordering page for the RB14250, the second "
                            "battery position comes with a cover fitted over it unless you "
                            "choose otherwise."
                        ),
                        expert=(
                            "One pack means no source during a swap: shut down or plug in "
                            "first. The RB14250 configurator defaults the second position "
                            "to a bay cover."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="two-packs",
                name="Two packs",
                summary="Both bays filled: 107 Wh on board, and either pack can be swapped live.",
                details=(
                    L(
                        standard=(
                            "The configuration this twin models. Two 53.5 Wh packs "
                            "are 107 Wh on board, and because both feed one power "
                            "bus, either can be pulled while the other carries the "
                            "load. Dell's RB14250 configurator lists the second "
                            "pack as a low-cost option."
                        ),
                        novice=(
                            "This is the setup this twin follows. Two packs of 53.5 "
                            "watt-hours each give 107 watt-hours in the laptop. A watt-hour "
                            "is a measure of stored energy: one watt for one hour. Both "
                            "packs feed the same power line inside the machine, which "
                            "engineers call the power bus. So either pack can be pulled out "
                            "while the other keeps the laptop running. Dell's ordering "
                            "page for the RB14250 lists the second pack as a low-cost "
                            "option."
                        ),
                        expert=(
                            "The modelled configuration: two 53.5 Wh packs, 107 Wh, on one "
                            "power bus, so either can be pulled under load. A low-cost "
                            "option on the RB14250 configurator."
                        ),
                    )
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
                    L(
                        standard=(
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
                        novice=(
                            (
                                "A hot swap means "
                                + term("hot swap", "taking out a nearly empty battery pack and putting in a charged one while the laptop keeps running")
                                + ". So the claim that the laptop never stops depends on having "
                                "charged packs to hand as much as it depends on the "
                                "electronics. In the working day this twin follows, two spare "
                                "packs are used over eleven hours. How many you need is a "
                                "sum. Take the energy the whole shift uses, in watt-hours. "
                                "Divide it by the energy one pack usefully holds. Then "
                                "subtract the two packs already in the laptop. The "
                                "PhysicsClient app in this collection runs the same battery "
                                "sums as a simulator you can adjust."
                            )
                        ),
                        expert=(
                            "A hot swap needs a charged pack, so never stopping is "
                            "logistics as much as electronics. The twin's shift uses two "
                            "spares over eleven hours. Count: shift watt-hours over usable "
                            "watt-hours per pack, less the two seated. PhysicsClient runs "
                            "the same arithmetic interactively."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="swap-discipline",
                name="Swap the low pack, one bay at a time",
                summary="While a bay is open one pack carries everything, with nothing behind it.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "This is the real price of being able to swap batteries. From "
                            "the moment one pack is pulled out until its replacement is "
                            "pushed in, the laptop has only one source of power. If you "
                            "pull the pack that is powering the laptop while the other is "
                            "empty or missing, the laptop goes off at once and the work on "
                            "screen is lost. The packs have lights that show how full they "
                            "are, so you can find the low one before you pull anything. How "
                            "long the pack that stays in can run the laptop alone is its "
                            "stored energy in watt-hours divided by the watts being used. A "
                            "screen at 1,100 nits and a 5G modem that is sending data both "
                            "use a lot of power, so they shorten the time you have."
                        ),
                        expert=(
                            "Between pull and reseat the machine has one source. Pulling "
                            "the supplying pack with the other empty or absent ends the "
                            "session. Charge lights identify the low pack. Solo runtime is "
                            "watt-hours over watts, so a 1,100-nit panel and a transmitting "
                            "5G modem cut the margin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="one-at-a-time",
                name="One pack supplies at a time (the twin's reading)",
                summary="How the two packs share the load is not published; this is the twin's model.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "The sources this twin was able to read say that the packs can "
                            "be changed while the laptop is running. They do not say how "
                            "two packs in the laptop share the work. So this twin assumes "
                            "they are used one after the other. One pack powers the "
                            "machine. When it is down to about 10% of its charge, the "
                            "embedded controller, a small chip that manages power, moves "
                            "the laptop over to the other pack. It connects the second pack "
                            "before it lets go of the first. The real machine might "
                            "instead draw from both packs together. If it does, the energy "
                            "totals in this twin's ledger are still right. But both packs "
                            "would then run low at the same moment, and the advice about "
                            "when to swap would be different."
                        ),
                        expert=(
                            "The readable sources confirm hot swap but not load sharing. "
                            "The twin models sequential discharge: one pack feeds the bus "
                            "and the EC hands over at about 10%, make-before-break. If the "
                            "real machine drains both together the ledger totals hold, but "
                            "both packs run low at once and the swap advice changes."
                        ),
                    )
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
                    L(
                        standard=(
                            "The refresh's processors: the 335 with 8 cores, the "
                            "336H with 12 and the 366H with 16, each with a neural "
                            "processing unit for on-device AI (StorageReview). The "
                            "H-class chips can draw more under load, which shows "
                            "up in the ledger as packs emptying sooner during "
                            "heavy work."
                        ),
                        novice=(
                            "These are the processors in the newer machine. The 335 has 8 "
                            "cores, the 336H has 12 and the 366H has 16. A core is one of "
                            "the units inside a processor that does the computing. Each "
                            "chip also has a neural processing unit, a part made for "
                            "running AI tasks on the laptop itself, according to "
                            "StorageReview. The chips with an H in their name can use more "
                            "power when they are working hard. In the ledger, that shows up "
                            "as battery packs emptying sooner during heavy work."
                        ),
                        expert=(
                            "Series 3: the 335 (8 cores), 336H (12) and 366H (16), each "
                            "with an NPU (StorageReview). H-class parts draw more under "
                            "load, so packs empty sooner in heavy work."
                        ),
                    )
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
                    L(
                        standard=(
                            "LPCAMM2 packages low-power (LPDDR5X-class) memory as a "
                            "replaceable module that is screwed to the board "
                            "instead of soldered, at up to 8,533 MT/s here. It "
                            "gives the low idle power of soldered memory and "
                            "keeps the part serviceable, which suits a machine "
                            "kept in a fleet for years."
                        ),
                        novice=(
                            "LPCAMM2 is a way of packaging memory. The memory itself is a "
                            "low-power kind, of the class called LPDDR5X, which is normally "
                            "soldered permanently onto a laptop's main board. Here it is "
                            "on a module that is held to the board by screws, so it can be "
                            "replaced. In this machine it runs at up to 8,533 MT/s, a "
                            "measure of memory speed. The result is the low power use, when "
                            "the laptop is doing little, of soldered memory, in a part "
                            "that can still be serviced. That suits a machine that stays in "
                            "a fleet of work laptops for years."
                        ),
                        expert=(
                            "LPDDR5X-class memory on a screwed-down, replaceable module, up "
                            "to 8,533 MT/s here: the idle power of soldered memory with a "
                            "serviceable part, which suits a long-lived fleet machine."
                        ),
                    )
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
                    L(
                        standard=(
                            "On the RB14250 the 1,100-nit panel comes with touch; "
                            "on the 2026 refresh it is offered with or without "
                            "touch, and the touch layer works with gloves and when "
                            "wet. In the twin's shift, full brightness and the 5G "
                            "uplink together double the draw from 8.5 W to 17 W "
                            "(illustrative), which halves how long one pack "
                            "carries the machine alone."
                        ),
                        novice=(
                            "This is the brighter screen, at 1,100 nits. On the RB14250 it "
                            "always comes with a touch screen. On the 2026 machine you can "
                            "have it with or without touch, and the touch surface works "
                            "when you are wearing gloves and when it is wet. In the working "
                            "day this twin follows, turning the screen to full brightness "
                            "and sending data over 5G together double the power the laptop "
                            "uses, from 8.5 watts to 17 watts. Those figures are "
                            "illustrative. Doubling the power halves the time one pack can "
                            "run the laptop alone."
                        ),
                        expert=(
                            "1,100 nits: with touch on the RB14250, with or without on the "
                            "2026 refresh (glove and wet capable). In the twin's shift, "
                            "full brightness plus 5G uplink doubles draw from 8.5 W to 17 W "
                            "(illustrative), halving solo runtime."
                        ),
                    )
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
                    (
                        "GNSS is "
                        + term("GNSS", "the general term for GPS and the other satellite-positioning systems")
                        + ". A dedicated receiver holds a position fix more reliably "
                        "than a modem's built-in one. It only receives, so its draw "
                        "is small."
                    )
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
                    L(
                        standard=(
                            "An IP rating has two digits. The 5 means dust may get "
                            "in but not enough to interfere with operation; the 3 "
                            "means water sprayed at up to 60 degrees from vertical "
                            "does no harm. It is not a submersion rating. The "
                            "battery bays are openings in the chassis, which is "
                            "part of what any ingress rating on a hot-swap machine "
                            "has to account for."
                        ),
                        novice=(
                            "An IP rating says how well a device keeps out dust and water, "
                            "and it has two digits. This laptop is rated IP53. The 5 is "
                            "about dust. It means some dust may get in, but not enough to "
                            "stop the machine working properly. The 3 is about water. It "
                            "means water sprayed at the machine from above, at any angle up "
                            "to 60 degrees from straight down, does no harm. It does not "
                            "mean the laptop can be put under water. The battery bays are "
                            "openings in the case. Any rating of this kind on a machine "
                            "with swappable batteries has to take those openings into "
                            "account."
                        ),
                        expert=(
                            "IP53: dust may enter but not enough to interfere (5); spray up "
                            "to 60 degrees from vertical is harmless (3). Not a submersion "
                            "rating. The battery bays are chassis openings the rating has "
                            "to account for."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mil-std-810h",
                name="MIL-STD-810H testing",
                summary="Drops from 36 inches, vibration, dust, humidity, altitude, temperature extremes.",
                details=(
                    L(
                        standard=(
                            (
                                "MIL-STD-810H is "
                                + term("MIL-STD-810H", "a US military standard that defines test methods, not a single pass mark")
                                + ", so what matters is which tests were run. For this machine "
                                "the reported set includes 36-inch (0.91 m) transit and "
                                "operating drops, blowing dust, vibration, functional shock, "
                                "humidity, altitude and thermal extremes, with an operating "
                                "range of -29 to 63 C."
                            )
                        ),
                        novice=(
                            "MIL-STD-810H is a standard from the US military. It describes "
                            "ways of testing equipment. It does not set a single mark that "
                            "a product passes or fails. So what matters is which of its "
                            "tests were actually carried out. For this laptop, the reported "
                            "tests include being dropped from 36 inches (0.91 metres), "
                            "both in transit and while running, blowing dust, vibration, "
                            "shock while working, humidity, altitude, and extremes of heat "
                            "and cold. The laptop is rated to work from -29 to 63 degrees "
                            "Celsius."
                        ),
                        expert=(
                            "MIL-STD-810H defines test methods, not a pass mark, so the "
                            "tests run are what matter. Reported here: 36-inch (0.91 m) "
                            "transit and operating drops, blowing dust, vibration, "
                            "functional shock, humidity, altitude and thermal extremes; "
                            "operating range -29 to 63 C."
                        ),
                    )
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
                    L(
                        standard=(
                            "A dock in the vehicle powers the laptop and charges "
                            "its packs while driving. Where a dock exists, a shift "
                            "needs fewer spares; this twin's trace deliberately "
                            "leaves it out to show the swap carrying the whole "
                            "day."
                        ),
                        novice=(
                            "A dock is a holder fitted in the vehicle that the laptop clips "
                            "into. It powers the laptop and recharges its battery packs "
                            "while the vehicle is being driven. A crew with a dock needs "
                            "fewer spare packs for a shift. The trace in this twin leaves "
                            "the dock out on purpose, to show battery swaps alone getting "
                            "the laptop through the whole day."
                        ),
                        expert=(
                            "A vehicle dock powers the laptop and charges its packs while "
                            "driving, so fewer spares are needed. The trace omits it to "
                            "show the swap carrying the day."
                        ),
                    )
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
                    L(
                        standard=(
                            "Available only with the Core Ultra 7 366H. A discrete "
                            "GPU under load can draw more than the rest of the "
                            "machine combined, so a pack that lasts hours on forms "
                            "lasts far less on rendering. The twin's shift does "
                            "not include GPU work."
                        ),
                        novice=(
                            "This is a separate graphics chip, and it is offered only with "
                            "the Core Ultra 7 366H processor. When a graphics chip like "
                            "this is working hard, it can use more power than everything "
                            "else in the laptop put together. So a battery pack that lasts "
                            "for hours while someone fills in forms lasts far less time "
                            "when the laptop is producing complex images. The working day "
                            "this twin follows does not include any work for the graphics "
                            "chip."
                        ),
                        expert=(
                            "Only with the Core Ultra 7 366H. A discrete GPU under load can "
                            "outdraw the rest of the machine, so a pack lasts far less on "
                            "rendering than on forms. Not in the twin's shift."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rugged-13",
        name="Pro Rugged 13 siblings",
        blurb=(
            "The fully rugged 13-inch machines that share the 53.5 Wh pack and the two bays. "
            "The shift page can run this twin's day on either of them. Each figure says whether "
            "it is Dell's, reported by a reviewer, or this twin's estimate."
        ),
        limits="A separate product line from the Pro Rugged 14, not an option on it",
        region_ids=["panel", "bay-left", "bay-right"],
        options=[
            CatalogOption(
                id="ra13250",
                name="Pro Rugged 13 RA13250",
                summary="Dell: 13.3 in at 1,400 nits, two swappable 53.5 Wh batteries, from 2.40 kg.",
                details=L(
                    standard=(
                        "Dell's owner's manual: a 13.3-inch 1920 x 1080 panel at 1,400 nits "
                        "typical and 7.5 W at most, two swappable batteries (primary and "
                        "optional), operation from -29 to 63 °C, from 2.40 kg. Dell's New Zealand "
                        "configurator lists the second battery with airbay cover options, so it "
                        "can be bought with one pack and a blank. On the shift page that build "
                        "loses power partway through the day."
                    ),
                    novice=(
                        "This is a smaller, tougher laptop from the same family. Its screen is "
                        "13.3 inches and very bright, 1,400 nits, so it can be read in full sun. "
                        "Like the larger one it has two battery slots. It can be bought with a "
                        "battery in both, or with a blank cover in the second slot, and then it "
                        "cannot change batteries while running. These figures are Dell's own."
                    ),
                    expert=(
                        "Dell: 13.3 in FHD, 1,400 nit, 7.5 W max; two swappable 53.5 Wh; -29 to "
                        "63 °C; from 2.40 kg. Airbay cover option (NZ configurator)."
                    ),
                ),
            ),
            CatalogOption(
                id="pr713260",
                name="Pro Rugged 13 Extreme PR713260 (2026 refresh)",
                summary="Reported: Core Ultra Series 3, IP66, 1.82 m drops, up to two batteries.",
                details=L(
                    standard=(
                        "Reported by StorageReview and Notebookcheck, with no Dell page for it "
                        "read here: Core Ultra 5 335, 5 338H or X7 368H, 13.3 inches at up to "
                        "1,400 nits, up to two hot-swappable 53.5 Wh batteries, IP66, six-foot "
                        "drops, -29 to 63 °C, from 2.41 kg. Dell's claim of a cold boot on "
                        "battery down to -20 °C is reported by Notebookcheck."
                    ),
                    novice=(
                        "This is the newer version of the small tough laptop. What is written "
                        "here comes from technology news sites rather than from a Dell page: "
                        "newer processors, strong protection against water and dust, two battery "
                        "slots, and a claim that it can start from its battery in weather as cold "
                        "as -20 °C."
                    ),
                    expert=(
                        "Reported: Series 3, 13.3 in up to 1,400 nit, two 53.5 Wh hot swap, IP66, "
                        "-29 to 63 °C, 2.41 kg, claimed cold boot -20 °C."
                    ),
                ),
            ),
        ],
    ),
]
