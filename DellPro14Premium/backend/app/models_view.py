"""The configuration picker's answer: every card with the engine's verdict."""

from __future__ import annotations

from .engine import FLEET, shipments
from .leveling import L
from .models import LaptopConfigRow, LaptopModel, ModelsResponse
from .models_catalog import (
    DEFAULT_MODEL,
    MODEL_NAMES,
    PAGE_URL,
    PLUS_CONFIGS,
    PLUS_MODEL,
    READ_DATE,
    labelled_count,
)

NOTES = [
    L(
        novice=(
            "“vPro” comes in two grades and the listing does not say which. "
            "The remote screen used in this repair belongs to the fuller "
            "grade, so check the grade before counting on it."
        ),
        standard=(
            "The card says vPro and names no tier. The repair needs AMT's "
            "hardware KVM, which vPro Enterprise has and vPro Essentials "
            "(Intel Standard Manageability) generally does not. The twin "
            "assumes the full tier for a labelled card; Dell's listing and "
            "manual pages read for this twin do not confirm it."
        ),
        expert="Tier unstated. KVM assumes Enterprise, not ISM. Unconfirmed.",
    ),
    L(
        novice=(
            "The Plus comes with two kinds of memory. On some processors it "
            "is on plug-in sticks, on the others it is built into the chip "
            "and cannot be changed."
        ),
        standard=(
            "Dell's owner's manuals: the 200U builds have two SODIMM slots of "
            "DDR5; the 200V builds have memory on the processor package, not "
            "upgradeable."
        ),
        expert="200U: 2x SODIMM DDR5. 200V: LPDDR5x on package.",
    ),
    L(
        novice=(
            "A network-cable socket can only be had on some builds, and never "
            "on the ones with the second kind of processor."
        ),
        standard=(
            "The optional RJ45 port is not offered on the 2-in-1 or with 200V "
            "processors. The manual lists an I219-LM controller for vPro "
            "configurations and an I219-V for the rest, so the twin lets AMT "
            "use a cable on a vPro build."
        ),
        expert="RJ45: 200U clamshell only. I219-LM on vPro, I219-V otherwise.",
    ),
    L(
        novice=(
            "The map on this page is drawn for the Premium model. The Plus "
            "has a different Wi-Fi card and battery, and the story does not "
            "depend on either."
        ),
        standard=(
            "The map is the Pro 14 Premium's. The Plus lists Wi-Fi 6E AX211 "
            "and a 55 Wh battery by default, which change nothing in the trace."
        ),
        expert="Map is PA14260's; AX211 and 55 Wh do not enter the trace.",
    ),
]


def _row(card) -> LaptopConfigRow:
    shipped = shipments(**FLEET, vpro=card.vpro)[-1]
    return LaptopConfigRow(
        **card.model_dump(),
        devices_shipped=shipped,
        # Conditional on purpose: the card names no vPro tier, and the repair
        # needs the tier with AMT's remote screen.
        badge="ships in a box" if shipped else "repaired remotely, if full AMT",
    )


def build_models() -> ModelsResponse:
    rows = [_row(c) for c in PLUS_CONFIGS]
    remote = sum(1 for r in rows if r.devices_shipped == 0)
    total = len(rows)
    return ModelsResponse(
        models=[
            LaptopModel(id=DEFAULT_MODEL, name=MODEL_NAMES[DEFAULT_MODEL]),
            LaptopModel(id=PLUS_MODEL, name=MODEL_NAMES[PLUS_MODEL], configs=rows),
        ],
        read_date=READ_DATE,
        source=PAGE_URL,
        count_line=(
            f"{remote} of {total} listed builds can be repaired remotely if "
            "their vPro includes AMT's remote screen; "
            f"{total - remote} carry no vPro label and ship. "
            f"({labelled_count()} labelled, as read {READ_DATE}.)"
        ),
        notes=NOTES,
    )
