"""The GeForce RTX 5090's power input as a menu, ordered by what decides what.

The cable's sense code comes first because it bounds everything the card
may draw through its one connector. The sense-code options carry the same
ids and figures as the engine's ``SENSE_STATES`` and each option's
arithmetic is written by ``sense_row()`` (``tests/test_catalog.py`` checks
the catalog and the engine agree), so the catalog's claims are the engine's
sums, not separate prose. Categories map to anatomy regions via
``region_ids``.
"""

from __future__ import annotations

from .engine import (
    CARD_TGP_W,
    PIN_RATING_A,
    PINS_MONITORED_INDIVIDUALLY,
    POWER_PINS,
    SENSE_STATES,
    sense_row,
    sharing_table,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_PINS = [f"pin-{i}" for i in range(1, POWER_PINS + 1)]


def _sense_sum(sense_id: str) -> str:
    """One sense code's consequence as a sentence, computed by the engine."""
    row = sense_row(sense_id)
    if not row.powers_on:
        return (
            "The specification permits no power through the connector in "
            "this state, so the card does not start."
        )
    if row.full_power:
        return (
            f"The card runs at its full {row.card_watts} W: "
            f"{row.slot_watts} W from the slot and {row.connector_watts} W "
            f"through the connector, {row.sustained_limit_watts - row.connector_watts} W "
            f"under the limit."
        )
    return (
        f"An obedient card caps itself at {row.card_watts} W "
        f"({row.slot_watts} W slot, {row.connector_watts} W connector). A "
        f"card that ignored the code and drew its full {CARD_TGP_W} W would "
        f"put {row.ignored_connector_watts} W on the connector, "
        f"{row.ignored_above_limit_watts} W over the limit."
    )


_SENSE_NAMES = {
    "ground-ground": "Both grounded · 600 W",
    "open-ground": "SENSE0 open, SENSE1 grounded · 450 W",
    "ground-open": "SENSE0 grounded, SENSE1 open · 300 W",
    "shorted": "Shorted to each other · 150 W",
    "open-open": "Both open · no power",
}

_UNEVEN = next(r for r in sharing_table() if r.id == "uneven")
_EVEN = next(r for r in sharing_table() if r.id == "even")

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="sense-code",
        name="Cable sense code",
        blurb=L(
            novice=(
                "Start here. Two small pins in the plug tell the card how "
                "much power the cable and supply can deliver. How they are "
                "wired is decided when the supply and cable are made, and the card "
                "reads them before it takes anything through the cable."
            ),
            standard=(
                "SENSE0 and SENSE1 are each grounded or left open by the "
                "supply, or inside the plug of a fixed cable or adapter, "
                "and the code states the connector's limit. It "
                "comes first because it bounds everything the card may "
                "draw through its one connector, and it is read before the "
                "connector carries current."
            ),
            expert="SENSE0/SENSE1 strap: the connector's limit, read at zero load.",
        ),
        limits=(
            "Five states. Each has a sustained limit and a lower limit at "
            "power-up. The figures are the PCI Express card specification's "
            "for 12V-2x6, read from Table 3-6 of Intel's ATX 3.1 design "
            "guide, which reproduces them."
        ),
        region_ids=["cable", "sense0", "sense1", "controller"],
        options=[
            CatalogOption(
                id=s.id,
                name=_SENSE_NAMES[s.id],
                summary=(
                    f"{s.sustained_w} W sustained, {s.initial_w} W at power-up."
                    if s.sustained_w
                    else "No power permitted; also what a half-inserted plug reads."
                ),
                details=f"{_sense_sum(s.id)} {s.basis}",
            )
            for s in SENSE_STATES.values()
        ],
    ),
    CatalogCategory(
        id="connector",
        name="The 16-pin connector",
        blurb=(
            "One plug with six 12 V pins, six grounds and four sideband "
            "pins. Two generations share the same shape."
        ),
        limits=(
            f"600 W. Each 12 V pin is rated {PIN_RATING_A} A (Intel's "
            "ATX 3.1 design guide; 9.5 A is often quoted); six of them at "
            "12 V is 662 W, a margin of 1.10 over 600 W."
        ),
        region_ids=[*_PINS, "sense0", "sense1"],
        options=[
            CatalogOption(
                id="12v-2x6",
                name="12V-2x6",
                summary="The current connector: sense pins shortened so they mate last.",
                details=(
                    "The 2023 revision, defined with PCI Express CEM 5.1 "
                    "and ATX 3.1. Compared with 12VHPWR the power pins are "
                    "0.25 mm longer (4.45 mm) and the sense pins 1.25 mm "
                    "shorter (2.75 mm), as HWBusters reports (Intel's guide "
                    "confirms the direction, not the lengths), so a plug "
                    "that is not fully inserted loses its sense contacts "
                    "first and reads open/open, which now means zero "
                    "watts. The RTX 5090's card-side connector is this "
                    "one. The change guards against partial insertion. It "
                    "does not measure how current is shared between pins."
                ),
            ),
            CatalogOption(
                id="12vhpwr",
                name="12VHPWR",
                summary="The 2022 original: same housing, longer sense pins.",
                details=(
                    "The first 16-pin connector, used on the RTX 40 "
                    "Series. Cables made for it fit a 12V-2x6 socket and "
                    "the sense coding is compatible for the 600, 450 and "
                    "300 W states. On the original, open/open meant a "
                    "low limit rather than zero, and the longer sense "
                    "pins could make contact on a plug that was not "
                    "fully home."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cable-type",
        name="How the cable reaches the supply",
        blurb=(
            "NVIDIA lists two ways to feed the card's one connector. Both "
            "end in the same 16-pin plug."
        ),
        limits="One connector on the card either way.",
        region_ids=["cable", "psu"],
        options=[
            CatalogOption(
                id="native-cable",
                name="1× 600 W PCIe Gen 5 cable",
                summary="One cable from a supply with a native 16-pin output.",
                details=(
                    "NVIDIA's wording for a native 12V-2x6 cable from a "
                    "supply built to ATX 3.x. The sense pins are strapped "
                    "to state 600 W: inside the supply if the cable is "
                    "detachable, which is what Intel's guide requires, or "
                    "in the plug if it is fixed. NVIDIA "
                    "recommends a supply compliant with PCIe CEM 5.1."
                ),
            ),
            CatalogOption(
                id="adapter-4x8",
                name="Adapter from 4× PCIe 8-pin (in the box)",
                summary="Four older 8-pin leads joined into one 16-pin plug.",
                details=(
                    "The adapter NVIDIA ships with the card. Each 8-pin "
                    "lead is rated 150 W, so four make 600 W. ComputerBase "
                    "ran two partner RTX 5090 cards (Asus ROG Astral, "
                    "Zotac Solid) with only three leads connected and "
                    "found them capped at 450 W, because, in its words, "
                    "the adapter with three leads reports exactly that. "
                    "That is the sense code doing its job. How NVIDIA's own adapter "
                    "sets the code with a lead missing was not found in a "
                    "source."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="system-supply",
        name="System power supply",
        blurb=(
            "The supply feeds the connector, the slot and the rest of the "
            "PC. The card's connector limit and the supply's rating are "
            "different numbers."
        ),
        limits=(
            "NVIDIA gives a required system power of 1,000 W, based on a "
            "Ryzen 9 9950X system. The same page's installation notes say "
            "850 W minimum; the twin quotes both and uses neither in a sum."
        ),
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="psu-1000",
                name="1,000 W supply",
                summary="NVIDIA's stated system power for the RTX 5090.",
                details=(
                    "NVIDIA's figure, with the note that requirements "
                    "differ by system. The card's 575 W is one term in "
                    "the supply's budget; the processor and the rest of "
                    "the PC are the others. The DellProMaxTowerT2 twin "
                    "keeps that sum for a workstation with a 600 W card."
                ),
            ),
            CatalogOption(
                id="psu-larger",
                name="A larger supply",
                summary="More headroom for a high-power processor or brief excursions.",
                details=(
                    "Representative, not an NVIDIA requirement. Reviewers "
                    "have recorded the card exceeding its 575 W for "
                    "milliseconds at a time (Igor's Lab measured peaks of "
                    "about 900 W on a Founders Edition, lasting under a "
                    "millisecond), which modern supplies are specified to "
                    "ride through. A larger supply does not change the "
                    "connector's 600 W limit or the pins' rating."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="slot",
        name="PCIe slot",
        blurb="The card's small feed, and the one that wakes it.",
        limits="75 W at most from a x16 slot, by the card specification.",
        region_ids=["pcie-slot", "board"],
        options=[
            CatalogOption(
                id="pcie-x16",
                name="PCIe x16 slot",
                summary="Up to 75 W; the RTX 5090 takes about a sixth of that.",
                details=(
                    "The trace shows 12 W from the slot at full load. That "
                    "figure is illustrative: no slot-only measurement of "
                    "the Founders Edition was found. KitGuru measured 13 W "
                    "on a Palit partner card, whose cable carried about "
                    "607 W at the time, which is over the 600 W figure "
                    "this twin's 575 W card stays under. The point "
                    "it supports is robust to the exact number: the slot "
                    "carries a few percent and the connector the rest."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="input-design",
        name="What the card measures at its input",
        blurb=(
            "The sense pins state a total. Whether the card can see how "
            "the total is shared between six pins depends on how its "
            "input is built."
        ),
        limits=(
            f"At full power the six pins share {_EVEN.connector_amps} A. "
            f"Evenly, that is {_EVEN.max_pin_amps} A each against "
            f"{PIN_RATING_A} A."
        ),
        region_ids=["input-plane", "controller", *_PINS],
        options=[
            CatalogOption(
                id="founders-edition",
                name="Founders Edition: one plane, total only",
                summary=f"Measures {PINS_MONITORED_INDIVIDUALLY} of {POWER_PINS} pins individually.",
                details=(
                    "NVIDIA's own design, as the board analyses published "
                    "in 2025 describe it (Buildzoid's, summarised by "
                    "Hackaday): the six 12 V pins join in one plane and "
                    "current is measured after the join. With the "
                    "illustrative uneven contacts in the sharing table, "
                    f"two pins carry {_UNEVEN.max_pin_amps} A each at the "
                    "same total, and the card cannot tell that from an "
                    "even share. heise's account of the same analysis "
                    "puts a single shunt resistor on the merged rail."
                ),
            ),
            CatalogOption(
                id="partner-per-pin",
                name="Partner card with per-pin shunts",
                summary="Measures each 12 V pin and reports it; does not rebalance.",
                details=(
                    "Some partner RTX 5090 cards fit a current-sense "
                    "resistor on each 12 V pin. The ASUS ROG Astral is "
                    "the example the sources name. Software can then warn "
                    "when one pin is carrying too much. As reported, the "
                    "card does not redistribute the current or throttle "
                    "by itself, so this is detection, not protection."
                ),
            ),
            CatalogOption(
                id="grouped-balanced",
                name="Grouped and balanced input (RTX 3090 Ti, for contrast)",
                summary="Three measured pin groups, each feeding its own regulator phases.",
                details=(
                    "Not an RTX 5090 option. The 2022 RTX 3090 Ti, an "
                    "early card with the 16-pin connector, split its six "
                    "pins into three groups, each with a shunt and its "
                    "own set of regulator phases, and its controller "
                    "balanced load between the groups (as Hackaday "
                    "describes an EVGA board). A badly unbalanced cable "
                    "would have shown up. The arrangement was dropped "
                    "from the RTX 4090 onward."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="regulators",
        name="Voltage regulation",
        blurb="Converts the 12 V input to about 1 V for the GPU, at a cost.",
        limits="The loss shown, 75 W at full load, is illustrative.",
        region_ids=["vrm"],
        options=[
            CatalogOption(
                id="multiphase-vrm",
                name="Multiphase regulator",
                summary="Many small converters in parallel, sharing the current by design.",
                details=(
                    "Launch coverage of the Founders Edition describes a "
                    "30-phase design, up from 23 on the RTX 4090 (Tom's "
                    "Hardware). The "
                    "phases measure and balance their own currents, which "
                    "is sometimes mistaken for input balancing. It is "
                    "not: every phase draws from the same merged 12 V "
                    "plane, so the regulators cannot steer current "
                    "between connector pins."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-memory",
        name="GPU and memory",
        blurb="What the power is for.",
        limits="One configuration: GB202 with 32 GB of GDDR7.",
        region_ids=["gpu", "gddr7"],
        options=[
            CatalogOption(
                id="gb202-32gb",
                name="GB202 · 32 GB GDDR7",
                summary="21,760 CUDA cores and a 512-bit memory interface (NVIDIA).",
                details=(
                    "The GPU twin in this repo carries the GB202 die's "
                    "floorplan and an RTX 5090 profile for its roofline "
                    "model. Here the chip is a load: about 420 W of the "
                    "575 W at full power in this trace, with 45 W for "
                    "memory, both illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling and the case",
        blurb="All 575 W leaves the card as heat, into the case.",
        limits="NVIDIA lists a maximum GPU temperature of 90 °C.",
        region_ids=["cooler"],
        options=[
            CatalogOption(
                id="fe-cooler",
                name="Founders Edition cooler",
                summary="A two-slot, two-fan card 304 mm long (NVIDIA).",
                details=(
                    "Launch coverage describes a main board in the middle "
                    "of the card with a fan on each side blowing through "
                    "the fins, and separate small boards for the slot "
                    "connector and the display outputs (read from search "
                    "summaries). The cooler is not part of the power "
                    "ledger except for its fans."
                ),
            ),
            CatalogOption(
                id="case-airflow",
                name="A case built for the heat",
                summary="The card moves heat into the case; the case has to move it out.",
                details=(
                    "Representative. A 575 W card turns a PC case into a "
                    "575 W heater with a processor beside it. The "
                    "DellAlienwareArea51 twin follows a tower built "
                    "around that problem, with every fan blowing in and "
                    "the heat leaving through unfanned rear vents."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="outputs",
        name="Display outputs",
        blurb="Where the picture leaves.",
        limits="Up to four displays (NVIDIA).",
        region_ids=["outputs"],
        options=[
            CatalogOption(
                id="dp-hdmi",
                name="3× DisplayPort 2.1b, 1× HDMI 2.1b",
                summary="NVIDIA's list for the RTX 5090.",
                details=(
                    "Up to 4K at 480 Hz or 8K at 165 Hz with Display "
                    "Stream Compression, per NVIDIA. The outputs and fan "
                    "motors are the card's small loads, about 35 W "
                    "together at full power in this trace (illustrative)."
                ),
            ),
        ],
    ),
]
