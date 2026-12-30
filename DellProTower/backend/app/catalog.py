"""What can be ordered on the Dell Pro Tower, and what each choice does to the
supply's budget. Supply, card and processor options carry ``budget.py``'s ids
and names, and each wattage says where it came from."""

from __future__ import annotations

from . import budget as b
from .leveling import L
from .models import CatalogCategory, CatalogOption

_TAG = {
    "dell": "Dell's figure",
    "maker": "its maker's figure",
    "estimate": "an estimate; board power not published by Dell or the maker",
}

#: What the card's maker says about the supply, read on the maker's page.
_MAKER_PSU = {
    "rx-7400": "AMD's page recommends a 450 W supply as a minimum; Dell's configurator lists the card for this tower, whose supplies are 180 and 360 W. Ask Dell which one it pairs.",
    "rtx-5060": "NVIDIA's page gives a required system power of 550 W; Dell's largest supply here is 360 W.",
}


def _supply(supply_id: str) -> CatalogOption:
    s = b.SUPPLIES[supply_id]
    row = b.eightyplus.certified(s.grade, b.INPUT)
    allow = b.card_allowance_w(b.DEFAULT_CPU, supply_id)
    marks = ", ".join(f"{int(row[x] * 100)}% at {int(x * 100)}% load" for x in sorted(row))
    refused = [b.CARDS[c].name for c in b.CARDS if not b.fits(b.DEFAULT_CPU, c, supply_id)]
    return CatalogOption(
        id=supply_id, name=s.name,
        summary=f"Leaves {allow:g} W for a card beside a 65 W processor.",
        details=(
            f"80 PLUS {s.grade.capitalize()} asks for at least {marks} (115 V). "
            + (f"The twin refuses an order for the {', '.join(refused)} on it. " if refused
               else "Every card in this catalog fits on it. ")
            + "Dell names the wattage; the grade is an estimate, and Dell publishes no efficiency curve."
        ),
    )


def _card(card_id: str) -> CatalogOption:
    k = b.CARDS[card_id]
    if card_id == "integrated":
        return CatalogOption(
            id=k.id, name=k.name, summary="No card; counted inside the processor's watts.",
            details="The default on dell.com. The x16 slot stays empty and either supply carries the order.",
        )
    planned = b.planned_dc_w(b.DEFAULT_CPU, card_id)
    small = b.fits(b.DEFAULT_CPU, card_id, b.SMALL)
    return CatalogOption(
        id=k.id, name=k.name,
        summary=f"{k.dc_watts:g} W ({_TAG[k.source].split(';')[0]}); "
                + ("fits on either supply." if small else "fits only on the 360 W supply."),
        details=(
            f"{k.note} With a 65 W processor the order is {planned:g} W. "
            + ("It takes all its power through the slot. " if not k.needs_cable
               else "It is over the slot's 75 W, so it also needs a cable from the supply. ")
            + f"Listing: {k.listing}. "
            + _MAKER_PSU.get(card_id, "")
        ).strip(),
    )


def _cpu(cpu_id: str) -> CatalogOption:
    c = b.CPUS[cpu_id]
    return CatalogOption(
        id=c.id, name=c.name, summary=f"{c.dc_watts:g} W ({_TAG[c.source].split(';')[0]}).",
        details=(
            f"{c.note} It leaves {b.card_allowance_w(cpu_id, b.SMALL):g} W for a card on the 180 W supply "
            f"and {b.card_allowance_w(cpu_id, b.LARGE):g} W on the 360 W one. Its turbo limits in this "
            "chassis are not published, so the twin counts base power."
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="power-supply", name="Power supply (the choice that decides the rest)",
        blurb=L(
            standard="Two internal supplies for one chassis; the choice sets the card and the heat.",
            novice="Two sizes of power supply. The one you pick decides which graphics card can go in.",
        ),
        limits="Chosen on the order form as the base option. Dell's rule for which card needs which is not published.",
        region_ids=["psu", "ac-inlet"],
        options=[_supply(s) for s in b.SUPPLIES],
    ),
    CatalogCategory(
        id="graphics", name="Graphics",
        blurb=L(
            standard="Integrated graphics or one card in the x16 slot. Dell publishes no card wattage.",
            novice="The computer can draw its picture with the processor alone, or with one added card.",
        ),
        limits="One full-height Gen3 x16 slot; 75 W through the slot, more only with a cable.",
        region_ids=["gpu", "pcie-x16"],
        options=[_card(c) for c in b.CARDS],
    ),
    CatalogCategory(
        id="processor", name="Processor",
        blurb=L(
            standard="Five of the nine Intel processors Dell's US configurator lists, 60 or 65 W each.",
            novice="Five processors. They all use about the same power, so they barely change the sum.",
        ),
        limits="One socket.",
        region_ids=["cpu", "cpu-cooler"],
        options=[_cpu(c) for c in b.CPUS],
    ),
    CatalogCategory(
        id="memory-storage", name="Memory and drives",
        blurb="Two DDR5 slots, one M.2 slot and two bays. Their watts are estimates.",
        limits="Up to 64 GB in two UDIMMs (an estimate); one M.2 2230/2280 SSD; one 3.5-inch bay; one optical bay.",
        region_ids=["ddr5", "m2", "hdd-bay", "odd-bay"],
        options=[
            CatalogOption(id="mem-2", name="Two DDR5 modules", summary="Counted at 6 W, an estimate.",
                          details="The trace assumes both slots filled. The 64 GB limit is an estimate."),
            CatalogOption(id="ssd-m2", name="M.2 NVMe SSD", summary="Counted at 4 W, an estimate.",
                          details="The boot drive of every order here."),
            CatalogOption(id="bays", name="3.5-inch and optical bays", summary="Empty in the orders here.",
                          details="A hard drive or optical drive would add a few watts the trace does not count."),
        ],
    ),
]
