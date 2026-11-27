"""Power map for the Dell Pro Rugged 14, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized: a mental model of where the power comes from and where
it goes, not a board layout (project scope guardrail).

The drawing makes the twin's argument in space. Along the bottom sit two
battery bays, drawn identical, each with its latch. Between the bays and
everything that uses power runs one strip, the shared power bus, and it spans
both bays and every load. Nothing that consumes power touches a bay: the
panel, the processor, the memory, the SSD and the radios all sit above the
bus, and the bays sit below it. So either bay can be emptied and the loads
are still connected to a source. The selector (the embedded controller and
its power-path switches) sits between the two bays, and the DC input sits
beneath it, drawn and never used in this trace.
"""

from __future__ import annotations

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, SourceLink, Stat

_BAY_DESC = (
    "holds one 3-cell, 53.5 Wh lithium-ion pack (Dell's configurator lists "
    "the same pack for both positions; the second is an option in place of a "
    "bay cover). The pack slides out from the underside without tools and "
    "carries its own charge-level lights, so a worker can tell a low pack "
    "from a full one before pulling anything. In the trace this bay is lit "
    "while its pack is the one feeding the bus, drawn with a charge bar "
    "while a pack is seated, and drawn dashed and empty while it is open."
)

ANATOMY = LaptopAnatomy(
    id="pro-rugged-14",
    name="Dell Pro Rugged 14 · two hot-swappable batteries",
    vendor="Dell Technologies",
    form_factor=(
        "14-inch semi-rugged clamshell, 33.6 mm, from about 2.0 kg (RB14250) "
        "or 2.13 kg (2026 refresh)"
    ),
    generation=(
        "RB14250 (2025, Intel Core Ultra Series 1) and the PR514260 refresh "
        "(October 2026, Intel Core Ultra Series 3)"
    ),
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is the Dell Pro Rugged 14, a tough 14-inch laptop made for "
            "people who work outdoors and in vehicles. It is tested against "
            "drops, dust, rain and extreme temperatures, and its screen can "
            "be ordered bright enough to read in direct sun. The feature "
            "this twin is about is on the underside: two battery slots "
            "instead of one. Both batteries connect to the same internal "
            "power line, drawn here as a strip called the power bus, and "
            "everything in the laptop takes its power from that strip, "
            "never from a battery directly. That means one battery can be "
            "pulled out and replaced with a charged one while the other "
            "keeps the laptop running. Swap them in turn and the laptop "
            "never has to be switched off, however long the day is, as "
            "long as there are charged spare batteries to hand. There are "
            "two versions of this laptop: the original from 2025 and an "
            "updated one from October 2026 with newer processors. The "
            "batteries and the swapping work the same way on both."
        ),
        plain=(
            "The Dell Pro Rugged 14 is a semi-rugged 14-inch laptop: tested "
            "to the US military's MIL-STD-810H methods, rated IP53 against "
            "dust and spraying water, with a display option of 1,100 nits "
            "for sunlight and optional 5G and satellite positioning. It has "
            "two battery bays, each taking a 53.5 Wh pack, and both feed "
            "one power bus. Because every part of the laptop draws from the "
            "bus and not from a particular battery, either pack can be "
            "pulled and replaced while the other carries the load. This is "
            "called hot swapping. A shift longer than any one battery is "
            "run by swapping packs, with no shutdown and no charger. Two "
            "generations exist: the RB14250 of 2025 on Intel Core Ultra "
            "Series 1 with DDR5 SODIMM memory, and the October 2026 "
            "refresh (PR514260) on Core Ultra Series 3 with replaceable "
            "LPCAMM2 memory. Both use the same hot-swappable packs."
        ),
        standard=(
            "The Dell Pro Rugged 14 is Dell's semi-rugged 14-inch laptop: "
            "MIL-STD-810H tested (including 36-inch drops), rated IP53 "
            "(dust-protected, and protected against spraying water), with a "
            "400-nit or 1,100-nit display, optional 5G and optional GNSS "
            "(satellite positioning). Two generations carry the name. The "
            "RB14250 of 2025 uses Intel Core Ultra Series 1 U-class "
            "processors and DDR5 SODIMM memory; the October 2026 refresh, "
            "model PR514260, moves to Core Ultra Series 3, replaceable "
            "LPCAMM2 memory and a 16:10 panel. Both take up to two 3-cell, "
            "53.5 Wh packs that are hot swappable: either can be pulled "
            "and replaced while the machine runs. The map shows why that "
            "works. Both bays feed one shared power bus, and every load "
            "sits on the far side of that bus, so no load depends on a "
            "particular bay. Dell's sources that this twin could open say "
            "the packs are hot swappable and do not say how the two share "
            "the load; the twin's reading is one pack at a time, with the "
            "embedded controller moving the load before the first pack is "
            "empty. Watts, hours and the handover threshold are "
            "illustrative."
        ),
        technical=(
            "Pro Rugged 14: MIL-STD-810H, IP53, 36 in drop, -29 to 63 C "
            "operating. RB14250 (2025): Core Ultra 5 125U / 135U, Ultra 7 "
            "165U, DDR5-5600 SODIMM, 14 in FHD at 400 or 1,100 nits (touch), "
            "optional Snapdragon X62 5G and u-blox GNSS. PR514260 (Oct "
            "2026): Core Ultra 5 335 / 336H, Ultra 7 366H, LPCAMM2 up to "
            "8,533 MT/s, 16:10 FHD+ at 400 or 1,100 nits, optional "
            "Snapdragon X72 5G, discrete GNSS, optional RTX Pro 500. Both: "
            "up to two hot-swappable 3-cell 53.5 Wh packs on one bus. "
            "Asserted: a seated pack supplies on every step; no draw from "
            "an open bay; per-pack ledger closes; delivered Wh exceeds the "
            "107 Wh installed at start; powerInterruptions is computed and "
            "0, and nonzero for the same shift without spares. Load "
            "sharing (sequential, 10% handover) is the twin's reading."
        ),
        expert=(
            "Semi-rugged 14 in, 810H / IP53. 2 x 53.5 Wh hot-swap bays on "
            "one bus; loads see the bus, not a bay. Sequential discharge "
            "is the twin's reading. Ledger closes; 0 interruptions with "
            "swaps."
        ),
    ),
    regions=[
        BoardRegion(
            id="panel", kind="display", label="Panel · 400 or 1,100 nits",
            x=4, y=4, w=92, h=6,
            description=(
                "The 14-inch screen, drawn as a strip because it lives in "
                "the lid. On the RB14250 it is a 1920 x 1080 panel at 400 "
                "nits, or 1,100 nits with touch; on the 2026 refresh it is "
                "a 16:10 1920 x 1200 panel at 400 nits, or 1,100 nits with "
                "or without touch (the touch layer works with gloves and "
                "when wet). A nit is a unit of brightness; an office laptop "
                "is around 300 to 400. Brightness costs power roughly in "
                "proportion, so the 1,100-nit setting is the largest single "
                "reason a pack empties sooner outdoors. The panel watts in "
                "this twin are illustrative."
            ),
        ),
        BoardRegion(
            id="soc", kind="cpu", label="Core Ultra processor",
            x=4, y=13, w=18, h=12,
            description=(
                "The processor. RB14250: Intel Core Ultra 5 125U or 135U, "
                "or Core Ultra 7 165U (Series 1, 15 W base power). 2026 "
                "refresh: Core Ultra 5 335 or 336H, or Core Ultra 7 366H "
                "(Series 3), with an optional NVIDIA RTX Pro 500 graphics "
                "chip alongside the 366H. For this twin the processor is "
                "one load among several on the bus. It does not know or "
                "care which bay its power comes from."
            ),
        ),
        BoardRegion(
            id="memory", kind="memory", label="Memory",
            x=24, y=13, w=12, h=12,
            description=(
                "Serviceable memory on both generations, in different "
                "forms. The RB14250 uses two DDR5-5600 SODIMM sticks, up to "
                "64 GB. The 2026 refresh uses LPCAMM2, a flat, screwed-down "
                "module of low-power memory that can be replaced in the "
                "field, in 16, 32 or 64 GB at up to 8,533 MT/s. A rugged "
                "laptop is kept for years, so memory that can be replaced "
                "matters more here than in a thin consumer machine."
            ),
        ),
        BoardRegion(
            id="ssd", kind="storage", label="NVMe SSD",
            x=38, y=13, w=10, h=12,
            description=(
                "The solid-state drive. A sudden power cut in the middle of "
                "a write is how field data gets corrupted, which is one "
                "practical reason an uninterrupted power bus matters: the "
                "drive in this trace never sees the supply drop."
            ),
        ),
        BoardRegion(
            id="modem-5g", kind="radio", label="5G modem (optional)",
            x=56, y=13, w=16, h=12,
            description=(
                "The optional mobile-broadband modem: a Qualcomm Snapdragon "
                "X62 on the RB14250 (Dell's configurator) and a Snapdragon "
                "X72 on the 2026 refresh. Transmitting to a distant cell "
                "tower is one of the more power-hungry things a laptop "
                "does. In the trace the modem is lit during the outdoor "
                "stretches, where it and the bright panel double the draw."
            ),
        ),
        BoardRegion(
            id="gnss", kind="radio", label="GNSS (optional)",
            x=74, y=13, w=10, h=12,
            description=(
                "The optional satellite-positioning receiver. GNSS is the "
                "general name for GPS and its counterparts. The RB14250 "
                "offers a dedicated u-blox NEO-M9N card; the 2026 refresh "
                "offers a discrete receiver that StorageReview identifies "
                "as an Airoha part. It only listens, so it draws far less "
                "than the 5G modem."
            ),
        ),
        BoardRegion(
            id="wifi", kind="radio", label="Wi-Fi",
            x=86, y=13, w=10, h=12,
            description=(
                "Wi-Fi and Bluetooth: Wi-Fi 7 (Intel BE211) is standard on "
                "the 2026 refresh. In the trace it carries the link "
                "whenever the laptop is in the vehicle, at a fraction of "
                "the 5G modem's transmit power."
            ),
        ),
        BoardRegion(
            id="bus", kind="bus", label="Shared power bus",
            x=4, y=29, w=92, h=4,
            description=(
                "The system power bus: the one electrical line every load "
                "draws from. It is drawn spanning both battery bays below "
                "it and every load above it, and nothing crosses it: no "
                "load connects to a bay directly. That is what makes a hot "
                "swap possible. As long as one seated pack is connected to "
                "the bus, the loads cannot tell that the other bay has "
                "been emptied. The trace keeps the bus fed on every step, "
                "and the power-interruptions counter records any step "
                "where it could not be. The DellXPS14 twin in this repo "
                "follows one fixed 70 Wh pack through a day; this twin is "
                "what changes when the pack can be replaced mid-shift."
            ),
        ),
        BoardRegion(
            id="latch-left", kind="latch", label="Latch", x=4, y=38, w=3, h=22,
            description=(
                "The tool-free latch that releases the left pack. It is "
                "lit in the trace on the steps where the left pack is "
                "being pulled or a spare is being seated."
            ),
        ),
        BoardRegion(
            id="bay-left", kind="battery", label="Left bay · 53.5 Wh",
            x=8, y=38, w=35, h=22,
            description="The left battery bay " + _BAY_DESC,
        ),
        BoardRegion(
            id="selector", kind="selector", label="EC + power path",
            x=45, y=36, w=10, h=13,
            description=(
                "The embedded controller (EC), a small always-on "
                "microcontroller that watches both bays, and the power-path "
                "switches it uses to connect a bay to the bus. It is drawn "
                "between the two bays because choosing between them is its "
                "job. In this twin it feeds the bus from one pack at a "
                "time and moves the load to the other when the first falls "
                "to about 10% of its charge, connecting the new pack before "
                "releasing the old one. That scheme is the twin's reading: "
                "the sources this twin could open say the packs are hot "
                "swappable and do not describe the switching."
            ),
        ),
        BoardRegion(
            id="dc-in", kind="charger", label="DC in + charger",
            x=45, y=51, w=10, h=9,
            description=(
                "The power input and the charger that refills the packs "
                "from an AC adapter, a vehicle dock or USB-C Power "
                "Delivery. Dell lists ExpressCharge-capable and "
                "long-life-cycle versions of the pack. It is drawn so the "
                "map is complete, and it is never lit in this trace: the "
                "point of the shift is that it runs with no charger at "
                "all. The plugged-in side of a laptop's power path is the "
                "subject of the DellAlienware twin."
            ),
        ),
        BoardRegion(
            id="bay-right", kind="battery", label="Right bay · 53.5 Wh",
            x=57, y=38, w=35, h=22,
            description="The right battery bay " + _BAY_DESC,
        ),
        BoardRegion(
            id="latch-right", kind="latch", label="Latch", x=93, y=38, w=3, h=22,
            description=(
                "The tool-free latch that releases the right pack. It is "
                "lit in the trace on the steps of the second swap."
            ),
        ),
    ],
    stats=[
        Stat(label="Batteries", value="Up to two 3-cell 53.5 Wh packs, hot swappable (both generations)"),
        Stat(label="Ingress rating", value="IP53: dust-protected, protected against spraying water (both generations)"),
        Stat(label="Ruggedness testing", value="MIL-STD-810H; 36 in (0.91 m) drops (both generations)"),
        Stat(label="Operating temperature", value="-29 to 63 C (both generations, per reviews)"),
        Stat(label="Display, RB14250 (2025)", value="14 in 1920 x 1080; 400 nits, or 1,100 nits with touch"),
        Stat(label="Display, 2026 refresh", value="14 in 16:10 1920 x 1200; 400 nits, or 1,100 nits with or without touch"),
        Stat(label="Processor, RB14250 (2025)", value="Core Ultra 5 125U / 135U, Core Ultra 7 165U"),
        Stat(label="Processor, 2026 refresh", value="Core Ultra 5 335 / 336H, Core Ultra 7 366H"),
        Stat(label="Memory", value="DDR5-5600 SODIMM (RB14250) · LPCAMM2 to 8,533 MT/s (2026 refresh)"),
        Stat(label="Mobile broadband (optional)", value="Snapdragon X62 5G (RB14250) · Snapdragon X72 5G (2026 refresh)"),
        Stat(label="GNSS (optional)", value="u-blox NEO-M9N (RB14250) · discrete receiver (2026 refresh)"),
        Stat(label="Weight · thickness", value="from 2.04 kg (RB14250) or 2.13 kg (refresh) · 33.6 mm"),
        Stat(label="2026 refresh availability", value="On Dell.com from early October 2026 (per StorageReview)"),
        Stat(label="Battery life", value="No Dell figure quoted; the twin's watts and hours are illustrative"),
        Stat(label="How the packs share load", value="Unpublished in the sources opened; one at a time is the twin's reading"),
    ],
    sources=[
        SourceLink(
            label="StorageReview — Dell Pro Rugged 14 review (RB14250: 53.5 Wh hot-swap packs, 400 / 1,100 nits, IP53, MIL-STD-810H, drops, temperatures, DDR5 SODIMM)",
            url="https://www.storagereview.com/review/dell-pro-rugged-14-review",
        ),
        SourceLink(
            label="StorageReview — Pro Rugged 13 Extreme and Pro Rugged 14 move to Core Ultra Series 3 (PR514260: processors, LPCAMM2, displays, X72 5G, GNSS, availability)",
            url="https://www.storagereview.com/news/dell-pro-rugged-13-extreme-pro-rugged-14-intel-core-ultra-series-3",
        ),
        SourceLink(
            label="Notebookcheck — Dell unveils rugged laptop with RTX Pro 500 Blackwell graphics and upgradeable LPCAMM2 memory (2026 refresh)",
            url="https://www.notebookcheck.net/Dell-unveils-rugged-laptop-with-RTX-Pro-500-Blackwell-graphics-and-upgradeable-LPCAMM2-memory.1413256.0.html",
        ),
        SourceLink(
            label="Dell — Pro Rugged 14 (RB14250) configurator (53.5 Wh primary and secondary packs, 1,100-nit touch panel, Snapdragon X62 5G, u-blox GPS, DDR5)",
            url="https://www.dell.com/en-us/shop/dell-laptops/dell-pro-rugged-14-laptop/spd/dell-pro-rb14250-rugged-laptop",
        ),
        SourceLink(
            label="RUGGED Limited (UK reseller) — Dell Pro Rugged 14 RB14250 specification listing (IP53, hot-swappable packs)",
            url="https://rugged.co.uk/dell-pro-rugged-14-laptop/",
        ),
    ],
)


SHIFT_INTRO_TITLE = L(
    novice="A long shift on batteries, and a laptop that never switches off",
    plain="One field shift, two bays, four packs, no shutdown",
    standard="A field shift on swapped batteries: the machine never turns off",
    technical="Pro Rugged 14 shift trace: hot swap on a shared bus",
    expert="Pro Rugged 14 hot-swap shift trace",
)

SHIFT_INTRO = L(
    novice=(
        "Follow this rugged laptop through an eleven-hour working day with "
        "no wall socket anywhere. It starts with two charged batteries. "
        "When the first runs low, the laptop quietly moves over to the "
        "second, and the worker pulls the low one out and slides in a "
        "charged spare, all while the laptop keeps running. Later the same "
        "thing happens on the other side. Watch three numbers as you play: "
        "batteries present, which goes two, one, two; swaps completed, "
        "which counts up; and power interruptions, which stays at zero "
        "from start to finish. The watts and hours are made-up but "
        "realistic figures, and the energy sums are real arithmetic."
    ),
    plain=(
        "Follow the Pro Rugged 14 through an eleven-hour shift with no "
        "charger. Two 53.5 Wh packs feed one power bus. When the first "
        "pack runs low the load moves to the second, the low pack is "
        "pulled and a charged spare is seated, and later the same happens "
        "on the other bay. Watch batteries present go 2, 1, 2, swaps "
        "completed count up, and power interruptions stay at zero. The "
        "watts are illustrative; the ledger is real arithmetic."
    ),
    standard=(
        "Follow the Pro Rugged 14 through an eleven-hour field shift with "
        "no charger in reach. Two 53.5 Wh packs sit on one power bus. The "
        "left pack carries the morning; when it runs low the load moves to "
        "the right pack, the low pack is pulled while the machine runs, and "
        "a charged spare is seated. The afternoon repeats it on the other "
        "bay. Watch batteries present go 2, 1, 2, swaps completed count "
        "up, and power interruptions, which the ledger computes at every "
        "step, stay at zero. By the end the load has taken more energy "
        "than the first two packs held. Watts, durations and the handover "
        "threshold are illustrative, and one-pack-at-a-time discharge is "
        "the twin's reading of a mechanism Dell does not publish."
    ),
    technical=(
        "Shift trace: seated, boot, work on the left bay, handover at 10%, "
        "live pull, spare seated, work on the right bay, mirrored swap, "
        "end. Per-pack ledger: Wh drawn from each pack equals the integral "
        "of load while it sourced. Delivered ~118 Wh > 107 Wh installed at "
        "start. powerInterruptions computed, 0. Watts illustrative; "
        "sequential discharge is the twin's reading."
    ),
    expert=(
        "Seated, boot, work, handover, live pull, insert, carry, mirrored "
        "swap, end. Ledger closes; ~118 Wh > 107 Wh; 0 interruptions."
    ),
)
