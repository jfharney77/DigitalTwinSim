"""Three owners of the same case, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
and each use case names the fan layout it runs, which the tests check
against the engine's ``layout_row()``: no use case describes a machine at
negative pressure. Airflow figures are the engine's illustrative sums.
"""

from __future__ import annotations

from .engine import LAYOUTS, PEAK_HEAT_W, layout_row, simulate
from .models import Stat, UseCase, UseCaseItem

#: The fan layout each use case runs, checked against ``layout_row()``.
LAYOUT_OF: dict[str, str] = {
    "long-sessions": "as-built",
    "dusty-room": "as-built",
    "the-tinkerer": "add-rear-fan",
}

_ROW = {layout.id: layout_row(layout) for layout in LAYOUTS}
_SOAK = next(s for s in simulate() if s.phase == "soak")


def _balance(uc_id: str) -> str:
    row = _ROW[LAYOUT_OF[uc_id]]
    return f"{row.fan_in_cfm} CFM in, {row.fan_out_cfm} CFM pulled out by fans, {row.passive_out_cfm} CFM out through vents"


USE_CASES: list[UseCase] = [
    UseCase(
        id="long-sessions",
        title="Long sessions on the largest card",
        summary=(
            "A player runs demanding games for hours at a time on a "
            "GeForce RTX 5090 and a Ryzen 7 9850X3D."
        ),
        narrative=[
            "This is the build the trace plays. The first minutes of a "
            "session say little about cooling, because the coolant, the "
            "heat sinks and the chassis are still warming. The figures "
            "that describe the evening are the ones reached after the "
            f"heat soak: {PEAK_HEAT_W} W of heat, the fans near "
            f"{_SOAK.fan_percent}%, {_SOAK.intake_cfm} CFM in and "
            f"{_SOAK.exhaust_cfm} CFM out, and exhaust about "
            f"{_SOAK.exhaust_rise_c} degrees warmer than the room (all "
            "illustrative).",
            "The processor choice is about frame rate, not heat. The "
            "9850X3D's stacked cache keeps more of a game's working data "
            "on the chip, which raises the frame rate in the many games "
            "that are limited by memory access. It is also a 120 W-class "
            "part, a modest load for a 360 mm radiator.",
            "What the owner should expect is noise that follows "
            "temperature with a delay. Dell claims the design is 45% "
            "quieter than its previous Aurora desktops; one reviewer "
            "found the machine loud under full load all the same. Both "
            "can be true, since the comparison is with a smaller case.",
        ],
        config=[
            UseCaseItem(category_id="airflow-design", option_id="as-built", qty=1,
                        rationale="Seven intakes, no exhaust fan: the layout the ledger describes."),
            UseCaseItem(category_id="processor", option_id="ryzen7-9850x3d", qty=1,
                        rationale="Stacked cache for frame rate; a light load on the radiator."),
            UseCaseItem(category_id="liquid-cooling", option_id="aio-360", qty=1,
                        rationale="Three roof intakes and the larger fin area."),
            UseCaseItem(category_id="graphics", option_id="rtx-5090", qty=1,
                        rationale="The reason for the case: 575 W to carry out of the rear."),
            UseCaseItem(category_id="power-supply", option_id="psu-1500", qty=1,
                        rationale="The supply Dell pairs with this card in reviewed systems."),
            UseCaseItem(category_id="memory-storage", option_id="ddr5-64", qty=1,
                        rationale="Both slots filled once, at the ceiling."),
        ],
        outcomes=[
            Stat(label="Heat at the peak", value=f"{PEAK_HEAT_W} W (illustrative split)"),
            Stat(label="Airflow after the soak", value=f"{_SOAK.intake_cfm} CFM in = {_SOAK.exhaust_cfm} CFM out"),
            Stat(label="Exhaust fans", value="0"),
        ],
    ),
    UseCase(
        id="dusty-room",
        title="A carpeted room with a dog in it",
        summary=(
            "The owner's last PC needed its heat sinks blown out twice a "
            "year. This one is bought for where the dust ends up."
        ),
        narrative=[
            "Dust gets into a computer wherever air does. In a case that "
            "pulls more air out than it blows in, the inside is below "
            "room pressure, and the difference is made up through every "
            "seam, port cut-out and unused bracket. None of that air has "
            "passed a filter, and what it carries settles on the fins.",
            "In this case the sign is the other way. With every fan an "
            "intake the inside is above room pressure whenever the fans "
            "turn, so the seams leak outward and the only way in is "
            "through one of three filters. The twin's counter for "
            "unfiltered intake reads zero on every step for that reason.",
            "The dust does not vanish. It collects on the filters, the "
            "floor one first, and a loaded filter passes less air. The "
            "owner trades opening the case to clean heat sinks for "
            "pulling three filters and rinsing them. Dell publishes no "
            "interval; a monthly look is the twin's suggestion, not "
            "Dell's.",
        ],
        config=[
            UseCaseItem(category_id="airflow-design", option_id="as-built", qty=1,
                        rationale="Positive at every fan speed, so every leak blows outward."),
            UseCaseItem(category_id="filters", option_id="removable-filters", qty=3,
                        rationale="The only way in; the part to maintain."),
            UseCaseItem(category_id="intake-fans", option_id="bottom-140", qty=2,
                        rationale="The floor intake sits nearest the carpet and loads its filter fastest."),
            UseCaseItem(category_id="graphics", option_id="rtx-5080", qty=1,
                        rationale="Less heat to carry, so lower fan speeds and less dust drawn per hour."),
            UseCaseItem(category_id="power-supply", option_id="psu-850", qty=1,
                        rationale="Enough for the smaller card."),
        ],
        outcomes=[
            Stat(label="Unfiltered intake", value="0 CFM on every step"),
            Stat(label="Full-speed balance", value=_balance("dusty-room")),
            Stat(label="Maintenance", value="Three filters to rinse; interval not published"),
        ],
    ),
    UseCase(
        id="the-tinkerer",
        title="The owner who cannot leave an empty fan mount alone",
        summary=(
            "An enthusiast sees the fanless rear vent as an omission and "
            "fits a 120 mm exhaust fan."
        ),
        narrative=[
            "The instinct is reasonable: almost every tower has a rear "
            "exhaust fan, and the Area-51 has a vent where one would go. "
            "A reviewer at Gizmodo tried it and found no major difference "
            "in a benchmark or in two fifteen-minute game sessions.",
            "The balance says why. " + _balance("the-tinkerer").capitalize()
            + " at full speed. The seven intakes still bring in far more "
            "than one small fan removes, the case is still above room "
            "pressure, and the same air leaves by the same route. The fan "
            "does a share of the work the pressure was doing.",
            "The change that would matter is the one to avoid: turning "
            "intakes round. With the top and bottom banks exhausting, the "
            "twin's sum goes negative and the case draws unfiltered air. "
            "An owner fitting a larger radiator should keep its fans "
            "blowing in.",
        ],
        config=[
            UseCaseItem(category_id="airflow-design", option_id="add-rear-fan", qty=1,
                        rationale="Still positive; the added fan changes little."),
            UseCaseItem(category_id="liquid-cooling", option_id="aio-420-diy", qty=1,
                        rationale="The roof has room; keep the fans as intakes."),
            UseCaseItem(category_id="upgradability", option_id="standard-parts", qty=1,
                        rationale="Standard sizes are what make owner changes possible."),
            UseCaseItem(category_id="software", option_id="command-center", qty=1,
                        rationale="Profiles change fan speed, never fan direction."),
        ],
        outcomes=[
            Stat(label="Full-speed balance with the added fan", value=_balance("the-tinkerer")),
            Stat(label="Case pressure", value=f"Still positive, about {_ROW['add-rear-fan'].pressure_pa} Pa"),
            Stat(label="Reviewer's measured difference", value="No major difference (Gizmodo)"),
        ],
    ),
]
