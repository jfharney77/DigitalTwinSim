"""The Alienware Area-51 as a menu, ordered by what the airflow depends on.

The fan layout comes first because it is the one thing the buyer does not
choose and the thing every other choice lives inside. The layout options
carry the engine's ``LAYOUTS`` ids and quote its arithmetic
(``tests/test_catalog.py`` checks they agree), so the catalog's claims about
pressure and unfiltered air are the engine's sums, not separate prose.
Categories map to anatomy regions via ``region_ids``.
"""

from __future__ import annotations

from twinkit.glossary import term

from .engine import (
    CPU_PPT_W,
    CPU_TDP_W,
    FANS,
    FULL_SPEED_CFM,
    GPU_PEAK_W,
    LAYOUTS,
    layout_row,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_LAYOUT = {layout.id: layout for layout in LAYOUTS}
_BANK = {f.id: f for f in FANS}


def _balance(layout_id: str) -> str:
    """One layout's full-speed balance as a sentence, computed by the engine."""
    row = layout_row(_LAYOUT[layout_id])
    if row.positive:
        tail = (
            f"the vents pass the remaining {row.passive_out_cfm} CFM outward "
            f"at about {row.pressure_pa} Pa above the room, and "
            f"{row.unfiltered_in_cfm} CFM enters unfiltered."
        )
    else:
        tail = (
            f"the case sits below room pressure and {row.unfiltered_in_cfm} "
            "CFM enters unfiltered through the vents and gaps."
        )
    return (
        f"At full speed, fans blow {row.fan_in_cfm} CFM in and pull "
        f"{row.fan_out_cfm} CFM out ({row.intake_fans} intake, "
        f"{row.exhaust_fans} exhaust): {tail}"
    )


def _bank(bank_id: str) -> str:
    b = _BANK[bank_id]
    return f"{b.count * b.cfm_each} CFM at full speed (illustrative)"


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="airflow-design",
        name="Airflow design",
        blurb=L(
            novice=(
                "Start here. This is the part of the machine nobody picks "
                "from a menu: which way the fans blow. In this case they "
                "all blow in, and the air finds its own way out of the "
                "back. Everything else on this page sits inside that "
                "decision."
            ),
            standard=(
                "Not an option on the order form: the direction of every "
                "fan. All intake, sealed chassis, passive rear exhaust. "
                "Every other choice is made inside it."
            ),
            expert="Fixed: 7 in, 0 out, sealed, passive rear exhaust.",
        ),
        limits=(
            "The fan positions, sizes and directions, the sealed chassis "
            "and the passive exhaust are Dell's description. The airflow "
            f"figures are illustrative ({FULL_SPEED_CFM} CFM at full speed "
            "in the twin); Dell publishes none. Dell's 25% more airflow, "
            "up to 13% cooler and 45% quieter are Dell's claims, measured "
            "against its two previous Aurora desktops with comparable "
            "parts."
        ),
        region_ids=["fans-front", "fans-bottom", "fans-top", "rear-vent", "slot-vent"],
        options=[
            CatalogOption(
                id="as-built",
                name="Positive pressure, as Dell builds it",
                summary="Seven fans in, none out; the pressure pushes the air out of the rear.",
                details=(
                    L(
                        standard=(
                            "The layout in the trace. " + _balance("as-built") + (
                                " Positive pressure means "
                                + term(
                                    "positive pressure",
                                    "the inside of the case is at a higher "
                                    "pressure than the room",
                                )
                                + ", so every opening that is not a fan "
                                "carries air outward. Two things follow. "
                                "No exhaust fan is needed, and no air "
                                "enters except through a filter. The "
                                "condition is a sealed case: Dell uses "
                                "gaskets and close-fitting panels so the "
                                "air cannot leave before it has passed "
                                "the hot parts."
                            )
                        ),
                        novice=(
                            "This is the layout the trace plays. "
                            f"{_balance('as-built')} Positive pressure "
                            "means the air inside the case is squeezed a "
                            "little harder than the air in the room, the "
                            "way air is inside a balloon. So every "
                            "opening that does not have a fan in it leaks "
                            "air outward, never inward. Two things follow "
                            "from that. The case needs no fan to push air "
                            "out, because the pressure does it. And no "
                            "air gets in except through a fan, and every "
                            "fan has a filter in front of it. It only "
                            "works if the case is sealed. Dell fits "
                            "gaskets, which are soft seals, and panels "
                            "that close tightly, so the air cannot slip "
                            "out before it has passed over the hot parts."
                        ),
                        expert=(
                            f"The trace layout. {_balance('as-built')} "
                            "Positive pressure: every non-fan opening "
                            "flows outward, so no exhaust fan and no "
                            "unfiltered intake. Requires the sealed "
                            "chassis (gaskets, close-fitting panels)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="add-rear-fan",
                name="An owner adds a rear exhaust fan",
                summary="Tried by a reviewer; the arithmetic says why it changed little.",
                details=(
                    "The rear vent has room for a 120 mm fan, and Gizmodo's "
                    "reviewer fitted one. " + _balance("add-rear-fan") + " "
                    "The case is still positive, so the added fan moves "
                    "air the pressure was already moving. The reviewer "
                    "reported no major difference in a benchmark or in "
                    "two game sessions, which is what this sum predicts."
                ),
            ),
            CatalogOption(
                id="flipped",
                name="The counterfactual: fans turned round",
                summary="Not a Dell configuration; shown to make the sign of the pressure visible.",
                details=(
                    "Turn the top and bottom fans round to exhaust and "
                    "leave only the front pair blowing in. "
                    + _balance("flipped") + " "
                    "This is the ordinary failure of an exhaust-heavy case: "
                    "it cools, and it fills with dust, because the shortfall "
                    "is made up through whatever gaps there are."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="intake-fans",
        name="Intake fans",
        blurb=L(
            standard=(
                "Three banks on three faces, three sizes, one direction."
            ),
            novice=(
                "The case has three groups of fans, one in the front, one "
                "in the floor and one in the roof. Each group uses a "
                "different size of fan. All of them do the same thing: "
                "blow room air in."
            ),
            expert=(
                "Front 180 mm, bottom 140 mm, top 120 mm. All intake."
            ),
        ),
        limits=(
            "Sizes and positions as reported from Dell's launch briefing. "
            "The top bank has two fans with the 240 mm cooler and three "
            "with the 360 mm. Fan speeds, curves and airflow ratings are "
            "not published."
        ),
        region_ids=["fans-front", "fans-bottom", "fans-top"],
        options=[
            CatalogOption(
                id="front-180",
                name="Front: 2 × 180 mm",
                summary="The main stream, blown across the card, processor and memory.",
                details=(
                    L(
                        standard=(
                            "Two 180 mm fans behind the front panel. A fan's flow "
                            "grows with its swept area and its speed, and its noise "
                            "grows steeply with speed, so a large fan turning "
                            "slowly is the quiet way to move a given volume of "
                            "air. The twin gives this bank " + _bank("fans-front") + "."
                        ),
                        novice=(
                            "Two fans, each 180 mm across, behind the "
                            "front panel. How much air a fan moves "
                            "depends on how big it is and how fast it "
                            "turns. How loud it is depends mostly on how "
                            "fast it turns, and the noise climbs quickly "
                            "with speed. So the quiet way to move a lot "
                            "of air is a big fan turning slowly. The twin "
                            f"gives this pair {_bank('fans-front')}. CFM "
                            "means cubic feet of air per minute."
                        ),
                        expert=(
                            "Two 180 mm front fans: flow scales with "
                            "swept area and speed, noise steeply with "
                            f"speed. {_bank('fans-front')}."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bottom-140",
                name="Bottom: 2 × 140 mm",
                summary="Fresh air sent straight up to the graphics card.",
                details=(
                    "Two 140 mm fans in the floor. The graphics card is "
                    "the largest heat source, and these give it air that "
                    "has not passed any other part. The twin gives this "
                    "bank " + _bank("fans-bottom") + "."
                ),
            ),
            CatalogOption(
                id="top-120",
                name="Top: 2 or 3 × 120 mm",
                summary="Intakes through the liquid cooler's radiator.",
                details=(
                    "The roof fans sit on the radiator and blow room air "
                    "through it into the case. A roof radiator is usually "
                    "set to exhaust; as an intake it sees room-temperature "
                    "air, and the processor's heat joins the stream inside "
                    "the case. The twin gives three fans "
                    + _bank("fans-top") + ", reduced by the radiator's "
                    "resistance."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="filters",
        name="Dust filters",
        blurb=L(
            standard=(
                "The only way in, and therefore the part that needs cleaning."
            ),
            novice=(
                "A filter is a fine mesh that stops dust. In this case "
                "air can only come in through one of the filters, so that "
                "is where the dust collects, and that is the part the "
                "owner has to clean."
            ),
            expert=(
                "Sole inlet; the maintenance item."
            ),
        ),
        limits=(
            "Dell lists three removable filters. Their placement outside "
            "the three fan banks is the twin's reading. Dell's maintenance "
            "video advises cleaning them every quarter, and the BIOS has a "
            "reminder that is off until you set it."
        ),
        region_ids=["filter-front", "filter-bottom", "filter-top"],
        options=[
            CatalogOption(
                id="removable-filters",
                name="Three removable filters",
                summary="All incoming air crosses one of them.",
                details=(
                    L(
                        standard=(
                            "In a positive-pressure case the filters collect all "
                            "the dust that would otherwise settle on heat sinks. "
                            "That is the benefit and the chore. A clogged filter "
                            "passes less air, so the fans must turn faster for the "
                            "same flow and the machine gets louder before it gets "
                            "hotter. The floor filter, nearest the desk or carpet, "
                            "loads fastest."
                        ),
                        novice=(
                            "Because air only comes in through the "
                            "filters, they catch the dust that would "
                            "otherwise settle on the heat sinks, the "
                            "finned metal blocks that cool the chips. "
                            "That is the good part, and it is also the "
                            "chore, because the filters have to be "
                            "cleaned. A filter full of dust lets less air "
                            "through. The fans then have to spin faster "
                            "to move the same amount of air, so the first "
                            "sign of a dirty filter is a louder machine, "
                            "and only later a hotter one. The filter in "
                            "the floor is closest to the desk or the "
                            "carpet, so it fills up first."
                        ),
                        expert=(
                            "Filters take the dust load that heat sinks "
                            "would otherwise collect. A loaded filter "
                            "raises fan speed for the same flow: louder "
                            "before hotter. The floor filter loads "
                            "fastest."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            standard=(
                "Its heat reaches the air at the roof radiator, whichever one is chosen."
            ),
            novice=(
                "The processor is the main chip. Whichever one is chosen, "
                "liquid carries its heat up to the radiator in the roof, "
                "and that is where the heat passes into the air."
            ),
            expert=(
                "Heat rejected at the roof radiator for every option."
            ),
        ),
        limits=(
            "Configurations vary by region and date. Dell quotes 280 W of "
            "headroom for processing in this chassis. Core counts, cache "
            "and power figures are AMD's and Intel's."
        ),
        region_ids=["cpu", "radiator"],
        options=[
            CatalogOption(
                id="ryzen7-9850x3d",
                name="AMD Ryzen 7 9850X3D",
                summary="Eight cores with stacked cache; announced for the Area-51 at CES 2026.",
                details=(
                    L(
                        standard=(
                            "Eight Zen 5 cores, sixteen threads, up to 5.6 GHz, "
                            f"{CPU_TDP_W} W TDP (thermal design power; up to "
                            f"{CPU_PPT_W} W at the socket) and 96 MB of L3 cache. "
                            "X3D means 3D V-Cache: a second piece of silicon "
                            "holding extra L3 cache is bonded to the processor die "
                            "in a stack. Games chase pointers through large data "
                            "structures, and each request that misses the cache "
                            "waits on main memory for something like a hundred "
                            "times longer than a hit. Tripling the L3 keeps more "
                            "of that working set on the chip, so frame rates rise "
                            "with cache hits where a faster clock would not help. "
                            "Reviewers describe this part as a slightly faster "
                            "9800X3D. Dell announced the configuration in January "
                            "2026 and it has been on sale since early 2026."
                        ),
                        novice=(
                            "This processor has eight cores, which are "
                            "eight separate processors on one chip, built "
                            "to AMD's Zen 5 design. They can run sixteen "
                            "threads of work at up to 5.6 GHz. It is "
                            f"rated at {CPU_TDP_W} W of heat, called its "
                            "TDP or thermal design power, and can draw up "
                            f"to {CPU_PPT_W} W at the socket. It has 96 MB "
                            "of L3 cache, a small and very fast memory on "
                            "the chip itself. X3D means 3D V-Cache: a "
                            "second piece of silicon holding extra cache "
                            "is bonded on top of the processor, in a "
                            "stack. Here is why that helps games. A game "
                            "keeps jumping around inside large sets of "
                            "data. When the piece it wants is in the "
                            "cache, the answer comes almost at once. When "
                            "it is not, the processor waits on the main "
                            "memory, which takes something like a hundred "
                            "times longer. Tripling the cache means more "
                            "of what the game is working on is close at "
                            "hand. So the frame rate goes up because of "
                            "fewer waits, in cases where a faster clock "
                            "would not help. Reviewers describe this chip "
                            "as a slightly faster 9800X3D. Dell announced "
                            "the configuration in January 2026 and it has "
                            "been on sale since early 2026."
                        ),
                        expert=(
                            "8 Zen 5 cores, 16 threads, up to 5.6 GHz, "
                            f"{CPU_TDP_W} W TDP ({CPU_PPT_W} W PPT), 96 MB "
                            "L3. 3D V-Cache triples the L3 with a stacked "
                            "die, which lifts frame rate in "
                            "memory-latency-bound games where clock would "
                            "not. Reviewed as a slightly faster 9800X3D. "
                            "Announced January 2026, on sale since early "
                            "2026."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ryzen9-9950x3d",
                name="AMD Ryzen 9 9950X3D",
                summary="Sixteen cores, stacked cache on one of its two core groups.",
                details=(
                    "The sixteen-core option, for buyers who also render "
                    "or compile. It is a 170 W TDP part, so it puts more "
                    "heat into the radiator than the eight-core chip under "
                    "all-core load, and a 360 mm cooler is the sensible "
                    "pairing."
                ),
            ),
            CatalogOption(
                id="core-ultra9-285k",
                name="Intel Core Ultra 9 285K",
                summary="The launch processor: 24 cores, 250 W maximum turbo power.",
                details=(
                    "The chassis launched in 2025 with Intel's Core Ultra "
                    "200S. The 285K has 24 cores (8 performance, 16 "
                    "efficient), a 125 W base power and a 250 W maximum "
                    "turbo power (Intel's figures), the largest processor "
                    "heat load of the three."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb=L(
            standard=(
                "A sealed loop that moves the processor's heat to the roof."
            ),
            novice=(
                "A closed loop of liquid, filled at the factory. A pump "
                "moves the liquid past the processor, where it warms up, "
                "and on to a radiator in the roof, where fans cool it "
                "down again."
            ),
            expert=(
                "Sealed AIO loop, cold plate to roof radiator."
            ),
        ),
        limits=(
            "Dell offers 240 mm and 360 mm coolers and says a 420 mm one "
            "fits. Radiator capacity in watts is not published."
        ),
        region_ids=["radiator", "fans-top", "cpu"],
        options=[
            CatalogOption(
                id="aio-240",
                name="240 mm liquid cooler",
                summary="Two 120 mm fans on the roof.",
                details=(
                    L(
                        standard=(
                            (
                                "An all-in-one (AIO) cooler: "
                                + term(
                                    "AIO",
                                    "cold plate, pump, tubes and radiator, "
                                    "filled and sealed at the factory",
                                )
                                + ". With this size the top bank has two "
                                "fans, so the case has six intakes, not "
                                "seven, and still no exhaust."
                            )
                        ),
                        novice=(
                            "AIO stands for all-in-one. It is a liquid "
                            "cooler that comes as one finished piece: the "
                            "cold plate that sits on the processor, the "
                            "pump, the tubes and the radiator, already "
                            "filled with liquid and sealed at the "
                            "factory. The 240 mm size has room for two "
                            "fans on its radiator, not three. So with "
                            "this cooler the case has six fans blowing "
                            "in, not seven. It still has no fan blowing "
                            "out."
                        ),
                        expert=(
                            "Factory-sealed AIO. Two top fans, so six "
                            "intakes, still zero exhaust."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="aio-360",
                name="360 mm liquid cooler",
                summary="Three 120 mm fans on the roof; the one drawn.",
                details=(
                    L(
                        standard=(
                            "Half again the fin area of the 240 mm unit, and a "
                            "third roof fan. More fin area lets the same heat "
                            "leave at a lower fan speed."
                        ),
                        novice=(
                            "This radiator is half as big again as the "
                            "240 mm one, so it has more thin metal fins "
                            "for the air to pass over, and it carries a "
                            "third fan on the roof. With more fin "
                            "surface, the same amount of heat can leave "
                            "while the fans turn more slowly."
                        ),
                        expert=(
                            "1.5 times the fin area of the 240 mm unit, "
                            "three roof fans: the same heat at a lower "
                            "fan speed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="aio-420-diy",
                name="420 mm, fitted by the owner",
                summary="The chassis has the room; Dell does not sell it fitted.",
                details=(
                    "Dell says the roof accepts a 420 mm radiator (three "
                    "140 mm fans) as an owner's upgrade. An owner who fits "
                    "one should keep its fans as intakes, or the balance "
                    "in this twin no longer describes the machine."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics card",
        blurb=L(
            standard=(
                "Most of the heat in the case, and the reason for the floor fans."
            ),
            novice=(
                "The graphics card draws the pictures and gives off most "
                "of the heat in the case. The two fans in the floor are "
                "there to feed it cool air."
            ),
            expert=(
                "The dominant heat term; what the floor intakes serve."
            ),
        ),
        limits=(
            "Dell quotes headroom for more than 600 W of graphics power. "
            "Card options vary by region. Power figures are NVIDIA's."
        ),
        region_ids=["gpu", "fans-bottom", "slot-vent"],
        options=[
            CatalogOption(
                id="rtx-5090",
                name="NVIDIA GeForce RTX 5090",
                summary=f"{GPU_PEAK_W} W; the card in the trace.",
                details=(
                    f"NVIDIA gives the card a total graphics power of "
                    f"{GPU_PEAK_W} W and 32 GB of memory. Nearly all of "
                    "that power becomes heat released inside the case, "
                    "about three quarters of the total at the trace's "
                    "peak."
                ),
            ),
            CatalogOption(
                id="rtx-5080",
                name="NVIDIA GeForce RTX 5080",
                summary="360 W; the same airflow with much less to carry.",
                details=(
                    "NVIDIA gives the card a total graphics power of "
                    "360 W. In the same case the fans can turn more "
                    "slowly for the same exhaust temperature, which is "
                    "where a quieter machine comes from."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supply",
        blurb=L(
            standard=(
                "Two ratings, both ATX12VO."
            ),
            novice=(
                "The power supply turns electricity from the wall into "
                "what the computer uses. Dell offers two sizes. Both "
                "follow a standard called ATX12VO, in which the supply "
                "makes 12 volts only and the motherboard makes the lower "
                "voltages."
            ),
            expert=(
                "850 W or 1,500 W, ATX12VO."
            ),
        ),
        limits=(
            "850 W 80 PLUS Gold or 1,500 W 80 PLUS Platinum. Which cards "
            "Dell pairs with which supply is set by its configurator."
        ),
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="psu-850",
                name="850 W, 80 PLUS Gold",
                summary="For the smaller cards.",
                details=(
                    L(
                        standard=(
                            (
                                "ATX12VO is "
                                + term(
                                    "ATX12VO",
                                    "a supply standard with a single 12 volt "
                                    "output",
                                )
                                + "; the motherboard converts it to the "
                                "lower voltages. How a supply's rating "
                                "bounds the graphics card is the subject "
                                "of the Pro Max Tower T2 twin and is not "
                                "repeated here."
                            )
                        ),
                        novice=(
                            "ATX12VO is a standard for power supplies. A "
                            "supply built to it gives out one voltage "
                            "only, 12 volts. The motherboard then turns "
                            "that into the lower voltages some parts "
                            "need. How the size of a power supply limits "
                            "which graphics card a machine can run is "
                            "explained in the Pro Max Tower T2 twin, so "
                            "it is not repeated here."
                        ),
                        expert=(
                            "ATX12VO: single 12 V rail, lower rails made "
                            "on the board. Rating versus graphics card: "
                            "see the Pro Max Tower T2 twin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-1500",
                name="1,500 W, 80 PLUS Platinum",
                summary="The supply reviewers received with the RTX 5090.",
                details=(
                    "The supply in the reviewed RTX 5090 systems, with "
                    "several hundred watts of headroom over the trace's "
                    "peak. Its losses are part of the heat the airflow "
                    "removes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-storage",
        name="Memory and storage",
        blurb=L(
            standard=(
                "Small heat sources in the front fans' stream."
            ),
            novice=(
                "Memory and storage drives give off a little heat each. "
                "They sit where the air from the front fans passes over "
                "them."
            ),
            expert=(
                "Minor heat sources, in the front stream."
            ),
        ),
        limits="Two DDR5 slots, up to 64 GB. Three M.2 slots, up to 12 TB in Dell's configurations.",
        region_ids=["memory", "board"],
        options=[
            CatalogOption(
                id="ddr5-32",
                name="32 GB DDR5 (2 × 16 GB)",
                summary="The common configuration.",
                details=(
                    "Two modules in the only two slots. Dell lists speeds "
                    "up to 6400 MT/s on the Intel configuration."
                ),
            ),
            CatalogOption(
                id="ddr5-64",
                name="64 GB DDR5 (2 × 32 GB)",
                summary="The maximum.",
                details=(
                    "With two slots, 64 GB is the ceiling, and more "
                    "memory later means replacing both modules."
                ),
            ),
            CatalogOption(
                id="nvme-m2",
                name="M.2 NVMe solid-state drives",
                summary="Three slots, one PCIe Gen5.",
                details=(
                    "Solid-state drives on the motherboard. A Gen5 drive "
                    "under sustained writes runs warm and benefits from "
                    "the front fans' stream; in a game it is busy mostly "
                    "while a level loads."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="upgradability",
        name="Upgrades and service",
        blurb=L(
            standard=(
                "A case meant to outlive the parts first fitted to it."
            ),
            novice=(
                "The case is built to be kept. When the first parts get "
                "old, standard-sized replacements fit, so the owner can "
                "change them and keep the case."
            ),
            expert=(
                "Standard form factors; the chassis outlasts its first "
                "build."
            ),
        ),
        limits=(
            "Fitting a third-party motherboard needs Dell's conversion "
            "kit, sold separately. Changing fan directions is the owner's "
            "responsibility."
        ),
        region_ids=["board", "gpu", "psu"],
        options=[
            CatalogOption(
                id="standard-parts",
                name="Standard-size parts",
                summary="Standard-layout board, standard supply size, long-card clearance.",
                details=(
                    "Earlier Alienware desktops used proprietary boards "
                    "and supplies. This chassis takes standard sizes, with "
                    "a conversion kit for third-party motherboards, and a "
                    "sliding bracket that supports the end of a long "
                    "graphics card."
                ),
            ),
            CatalogOption(
                id="qr-guides",
                name="QR codes on the parts",
                summary="Each links to its replacement guide.",
                details=(
                    "The graphics card, drives, supply and memory carry QR "
                    "codes that open Dell's instructions for replacing "
                    "them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Fan control",
        blurb=L(
            standard=(
                "Where the fan speeds in the trace come from."
            ),
            novice=(
                "The trace shows the fans speeding up and slowing down. "
                "This is the program that decides those speeds."
            ),
            expert=(
                "Source of the trace's fan speeds."
            ),
        ),
        limits="Fan curves are not published; the trace's speeds are illustrative.",
        region_ids=["fans-front", "fans-bottom", "fans-top"],
        options=[
            CatalogOption(
                id="command-center",
                name="Alienware Command Center",
                summary="Dell's utility for thermal profiles, monitoring and lighting.",
                details=(
                    L(
                        standard=(
                            "Alienware Command Center (AWCC) selects a thermal "
                            "profile, which sets how fan speed follows "
                            "temperature. A quieter profile means less air and a "
                            "warmer exhaust for the same heat; a performance "
                            "profile the reverse. No profile changes a fan's "
                            "direction, so none changes the sign of the pressure."
                        ),
                        novice=(
                            "Alienware Command Center, AWCC for short, is "
                            "Dell's program for this machine. In it the "
                            "owner picks a thermal profile. A profile is "
                            "a rule for how fast the fans should turn at "
                            "each temperature. A quiet profile turns the "
                            "fans more slowly, so less air moves and the "
                            "air leaving the back is warmer for the same "
                            "heat. A performance profile does the "
                            "opposite. No profile can make a fan blow the "
                            "other way. So no profile can change the fact "
                            "that the case is at a higher pressure than "
                            "the room."
                        ),
                        expert=(
                            "AWCC thermal profiles set the fan curve: "
                            "quieter means less flow and a warmer exhaust "
                            "for the same heat. No profile reverses a "
                            "fan, so the sign of the pressure never "
                            "changes."
                        ),
                    )
                ),
            ),
        ],
    ),
]
