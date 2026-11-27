"""Three ways the same card meets its one connector, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
and each use case names the sense code it runs on, so its figures are the
engine's ``sense_row()`` and ``sharing_table()`` output and not separate
prose. Each summary says whether the case is sourced or representative.
"""

from __future__ import annotations

from .engine import PIN_RATING_A, sense_row, sharing_table
from .models import Stat, UseCase, UseCaseItem

#: The sense code each use case runs on, checked against the engine.
SETUPS: dict[str, str] = {
    "native-600w-cable": "ground-ground",
    "three-of-four-leads": "open-ground",
    "used-cable-uneven-share": "ground-ground",
}

_FULL = sense_row("ground-ground")
_CAPPED = sense_row("open-ground")
_EVEN, _UNEVEN = sharing_table()

USE_CASES: list[UseCase] = [
    UseCase(
        id="native-600w-cable",
        title="A new PC with a native 600 W cable",
        summary=(
            "Representative. A builder fits an RTX 5090 to a new supply "
            "with its own 16-pin cable: the case the trace plays."
        ),
        narrative=[
            "The supply has a native 12V-2x6 output with both sense pins "
            "strapped to ground. The builder seats the card, "
            "pushes the plug in until the latch clicks and no gap shows, "
            "and switches on. The card wakes on slot power, reads the "
            "sense pins, and knows it may take 600 W through the "
            "connector, 375 W until the driver has loaded.",
            f"Under a game the card reaches {_FULL.card_watts} W: "
            f"{_FULL.slot_watts} W from the slot and "
            f"{_FULL.connector_watts} W through the connector, "
            f"{_FULL.sustained_limit_watts - _FULL.connector_watts} W under "
            "the limit. The counter of watts above the sensed limit stays "
            "at zero for as long as the game runs.",
            f"What the builder is relying on is the even share. "
            f"{_EVEN.connector_amps} A across six pins is "
            f"{_EVEN.max_pin_amps} A each against a {PIN_RATING_A} A "
            "rating. A new cable, fully seated and not bent sharply at the "
            "plug, is what keeps the share close to even; the card will not "
            "report it either way.",
        ],
        config=[
            UseCaseItem(category_id="sense-code", option_id="ground-ground", qty=1,
                        rationale="Both sense pins grounded: the 600 W code the card needs for full power."),
            UseCaseItem(category_id="connector", option_id="12v-2x6", qty=1,
                        rationale="The current connector on both the card and the supply."),
            UseCaseItem(category_id="cable-type", option_id="native-cable", qty=1,
                        rationale="One cable, one pair of plugs, the fewest contacts in the path."),
            UseCaseItem(category_id="system-supply", option_id="psu-1000", qty=1,
                        rationale="NVIDIA's stated system power for this card."),
            UseCaseItem(category_id="input-design", option_id="founders-edition", qty=1,
                        rationale="The card drawn here; it measures the total input current only."),
            UseCaseItem(category_id="cooling", option_id="case-airflow", qty=1,
                        rationale="575 W of heat goes into the case and has to leave it."),
        ],
        outcomes=[
            Stat(label="Card power", value=f"{_FULL.card_watts} W"),
            Stat(label="Through the connector", value=f"{_FULL.connector_watts} W of {_FULL.sustained_limit_watts} W"),
            Stat(label="Above the sensed limit", value=f"{_FULL.above_limit_watts} W"),
            Stat(label="Per pin, even share", value=f"{_EVEN.max_pin_amps} A of {PIN_RATING_A} A"),
        ],
    ),
    UseCase(
        id="three-of-four-leads",
        title="Three of the adapter's four leads connected",
        summary=(
            "Sourced. ComputerBase ran two partner RTX 5090 cards with "
            "three 8-pin leads and found them capped at 450 W."
        ),
        narrative=[
            "An older supply has only three spare 8-pin graphics leads, and "
            "the adapter wants four. In February 2025 ComputerBase tried "
            "exactly this on two partner RTX 5090 cards, an Asus ROG "
            "Astral and a Zotac Solid. The cards started and ran, held "
            "to 450 W, for an average performance loss of 5 percent at "
            "UHD. On two leads the screen stayed black.",
            f"That is the sense code working as intended. Three 150 W "
            f"leads are a 450 W cable, the code says so, and the card "
            f"stays inside it. The engine's row for that code has an "
            f"obedient card at {_CAPPED.card_watts} W, with "
            f"{_CAPPED.connector_watts} W on the connector. A card that "
            f"ignored the code would put {_CAPPED.ignored_connector_watts} "
            f"W through a cable built for 450 W, "
            f"{_CAPPED.ignored_above_limit_watts} W over.",
            "Two cautions. The tests were on partner cards, and whether "
            "the Founders Edition and NVIDIA's own adapter behave the same "
            "way was not found in a source. And a card that works at 450 W "
            "is still a card NVIDIA specifies with all four leads "
            "connected.",
        ],
        config=[
            UseCaseItem(category_id="sense-code", option_id="open-ground", qty=1,
                        rationale="The 450 W code: what three 150 W leads add up to."),
            UseCaseItem(category_id="cable-type", option_id="adapter-4x8", qty=1,
                        rationale="The adapter in the box, with one of its four inputs left empty."),
            UseCaseItem(category_id="connector", option_id="12v-2x6", qty=1,
                        rationale="The card end is the same 16-pin plug either way."),
            UseCaseItem(category_id="input-design", option_id="partner-per-pin", qty=1,
                        rationale="ComputerBase tested partner cards, one of them the ASUS ROG Astral."),
        ],
        outcomes=[
            Stat(label="Sensed limit", value=f"{_CAPPED.sustained_limit_watts} W"),
            Stat(label="Card power, capped", value=f"{_CAPPED.card_watts} W"),
            Stat(label="Above the sensed limit", value=f"{_CAPPED.above_limit_watts} W"),
            Stat(label="If the code were ignored", value=f"{_CAPPED.ignored_above_limit_watts} W over"),
        ],
    ),
    UseCase(
        id="used-cable-uneven-share",
        title="A used cable, a correct total and two hot wires",
        summary=(
            "Sourced. der8auer measured a Founders Edition on a used cable: "
            "over 22 A in two wires, about 2 A in the others."
        ),
        narrative=[
            "In February 2025 the engineer and YouTuber der8auer (Roman "
            "Hartung) examined an RTX 5090 Founders Edition whose "
            "connector had melted, then tested another Founders Edition "
            "with a cable that had seen long use. As Hackaday reports his "
            "measurements, two of the six 12 V wires carried over 22 A "
            "each while the others carried about 2 A, and the connector at "
            "the supply end reached 150 °C.",
            f"Put that pattern through this twin and nothing moves. The "
            f"sense pins are still both grounded and the limit is still "
            f"600 W. The total is still {_UNEVEN.connector_watts} W, so "
            f"the counter of watts above the sensed limit still reads "
            f"{_UNEVEN.above_sensed_limit_watts}. The sharing table, with "
            f"illustrative contact resistances chosen to give the same "
            f"pattern, puts {_UNEVEN.max_pin_amps} A on each of two pins: "
            f"more than twice the {PIN_RATING_A} A rating, at a total the "
            "card regards as normal.",
            "The card cannot see it because, as the published board "
            "analyses describe the Founders Edition, the six pins are "
            "joined before anything measures them. A partner card with a "
            "shunt per pin would show the imbalance in software. Neither "
            "kind of card would correct it. The remedy is outside the "
            "card: a cable in good condition, fully seated.",
        ],
        config=[
            UseCaseItem(category_id="sense-code", option_id="ground-ground", qty=1,
                        rationale="The code is unchanged by wear: it still states 600 W."),
            UseCaseItem(category_id="cable-type", option_id="native-cable", qty=1,
                        rationale="A native cable that had been plugged and unplugged many times."),
            UseCaseItem(category_id="input-design", option_id="founders-edition", qty=1,
                        rationale="Six pins joined into one plane: the imbalance is invisible to the card."),
            UseCaseItem(category_id="connector", option_id="12v-2x6", qty=1,
                        rationale="The shortened sense pins guard against partial insertion, not against worn contacts."),
        ],
        outcomes=[
            Stat(label="Above the sensed limit", value=f"{_UNEVEN.above_sensed_limit_watts} W"),
            Stat(label="Hottest pin (illustrative contacts)", value=f"{_UNEVEN.max_pin_amps} A of {PIN_RATING_A} A"),
            Stat(label="Pins over their rating", value=f"{_UNEVEN.pins_over_rating} of 6"),
            Stat(label="Visible to the card", value="yes" if _UNEVEN.visible_to_the_card else "no"),
        ],
    ),
]
