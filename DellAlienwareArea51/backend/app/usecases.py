"""Three owners of the same case, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``),
and each use case names the fan layout it runs, which the tests check
against the engine's ``layout_row()``: no use case describes a machine at
negative pressure. Airflow figures are the engine's illustrative sums.
"""

from __future__ import annotations

from .engine import LAYOUTS, PEAK_HEAT_W, layout_row, simulate
from .leveling import L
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
            L(
                standard=(
                    "This is the build the trace plays. The first minutes of a "
                    "session say little about cooling, because the coolant, the "
                    "heat sinks and the chassis are still warming. The figures "
                    "that describe the evening are the ones reached after the "
                    f"heat soak: {PEAK_HEAT_W} W of heat, the fans near "
                    f"{_SOAK.fan_percent}%, {_SOAK.intake_cfm} CFM in and "
                    f"{_SOAK.exhaust_cfm} CFM out, and exhaust about "
                    f"{_SOAK.exhaust_rise_c} degrees warmer than the room (all "
                    "illustrative)."
                ),
                novice=(
                    "This is the machine the trace plays. The first few "
                    "minutes of a gaming session tell you little about "
                    "how well the case cools. The liquid in the cooler, "
                    "the metal heat sinks and the case itself are all "
                    "still warming up, and they soak up heat while they "
                    "do. The numbers that describe the rest of the "
                    "evening are the ones the machine settles at once "
                    "everything is warm. That settling is called the heat "
                    f"soak. After it, the parts give off {PEAK_HEAT_W} W "
                    f"of heat, the fans run near {_SOAK.fan_percent}% of "
                    f"full speed, {_SOAK.intake_cfm} CFM of air goes in "
                    f"and {_SOAK.exhaust_cfm} CFM comes out, and the air "
                    f"leaving the back is about {_SOAK.exhaust_rise_c} "
                    "degrees warmer than the room. CFM means cubic feet "
                    "of air per minute. All of these figures are the "
                    "twin's examples, not Dell's."
                ),
                expert=(
                    "The trace build. Judge it after the heat soak, not "
                    f"in the first minutes: {PEAK_HEAT_W} W, fans near "
                    f"{_SOAK.fan_percent}%, {_SOAK.intake_cfm} CFM in and "
                    f"{_SOAK.exhaust_cfm} CFM out, exhaust about "
                    f"{_SOAK.exhaust_rise_c} degrees over ambient (all "
                    "illustrative)."
                ),
            ),
            L(
                standard=(
                    "The processor choice is about frame rate, not heat. The "
                    "9850X3D's stacked cache keeps more of a game's working data "
                    "on the chip, which raises the frame rate in the many games "
                    "that are limited by memory access. It is also a 120 W-class "
                    "part, a modest load for a 360 mm radiator."
                ),
                novice=(
                    "The processor was picked to make games run faster, "
                    "not to keep the case cool. The 9850X3D has extra "
                    "cache, a small fast memory, stacked on top of the "
                    "chip. That keeps more of what a game is working on "
                    "right on the chip. Many games spend their time "
                    "waiting for data from the slower main memory, and in "
                    "those games the extra cache raises the frame rate. "
                    "The chip is also in the 120 W class, which is an "
                    "easy load for a 360 mm radiator."
                ),
                expert=(
                    "The processor is chosen for frame rate: the "
                    "9850X3D's stacked cache helps memory-bound games. At "
                    "120 W-class it is a modest load on a 360 mm "
                    "radiator."
                ),
            ),
            L(
                standard=(
                    "What the owner should expect is noise that follows "
                    "temperature with a delay. Dell claims the design is 45% "
                    "quieter than its previous Aurora desktops; one reviewer "
                    "found the machine loud under full load all the same. Both "
                    "can be true, since the comparison is with a smaller case."
                ),
                novice=(
                    "The owner should expect the noise to trail behind "
                    "the heat. The fans speed up as the parts get warm, "
                    "and warming takes time, so the machine gets louder "
                    "some minutes after the game gets demanding and stays "
                    "loud for a while after it stops. Dell claims the "
                    "design is 45% quieter than its earlier Aurora "
                    "desktops. One reviewer still found the machine loud "
                    "when it was working flat out. Both statements can be "
                    "true, because Dell is comparing it with a smaller "
                    "case."
                ),
                expert=(
                    "Noise follows temperature with a lag. Dell claims "
                    "45% quieter than the previous Aurora desktops; one "
                    "reviewer found it loud at full load. Both can hold, "
                    "since the baseline is a smaller case."
                ),
            ),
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
            L(
                standard=(
                    "Dust gets into a computer wherever air does. In a case that "
                    "pulls more air out than it blows in, the inside is below "
                    "room pressure, and the difference is made up through every "
                    "seam, port cut-out and unused bracket. None of that air has "
                    "passed a filter, and what it carries settles on the fins."
                ),
                novice=(
                    "Dust gets into a computer wherever air gets in. "
                    "Think of a case whose fans pull more air out than "
                    "they blow in. The air inside is then at a lower "
                    "pressure than the room, and the room pushes air in "
                    "to make up the difference. It comes in through every "
                    "gap: the seams between panels, the holes cut for "
                    "sockets, the empty slots at the back. None of that "
                    "air has gone through a filter. The dust it carries "
                    "settles on the fins of the heat sinks."
                ),
                expert=(
                    "Dust enters with air. An exhaust-heavy case runs "
                    "below room pressure and makes up the deficit through "
                    "seams, port cut-outs and empty brackets, all "
                    "unfiltered, and the dust lands on the fins."
                ),
            ),
            L(
                standard=(
                    "In this case the sign is the other way. With every fan an "
                    "intake the inside is above room pressure whenever the fans "
                    "turn, so the seams leak outward and the only way in is "
                    "through one of three filters. The twin's counter for "
                    "unfiltered intake reads zero on every step for that reason."
                ),
                novice=(
                    "This case works the other way round. Every fan blows "
                    "in, so whenever the fans are turning the air inside "
                    "is at a higher pressure than the room. Air leaks out "
                    "through the gaps, not in. The only way in is through "
                    "one of the three filters. That is why the twin's "
                    "counter for air that came in without passing a "
                    "filter reads zero at every step."
                ),
                expert=(
                    "Here the sign is reversed: all-intake means positive "
                    "pressure whenever the fans turn, seams leak outward, "
                    "and the three filters are the only inlet. Unfiltered "
                    "intake is zero on every step."
                ),
            ),
            L(
                standard=(
                    "The dust does not vanish. It collects on the filters, the "
                    "floor one first, and a loaded filter passes less air. The "
                    "owner trades opening the case to clean heat sinks for "
                    "pulling three filters and rinsing them. Dell publishes no "
                    "interval; a monthly look is the twin's suggestion, not "
                    "Dell's."
                ),
                novice=(
                    "The dust does not disappear. It ends up on the "
                    "filters, and the one in the floor fills first. A "
                    "filter covered in dust lets less air through. So the "
                    "owner swaps one job for another. The old job was "
                    "opening the case and blowing dust off the heat "
                    "sinks. The new one is pulling out three filters and "
                    "rinsing them. Dell does not say how often to do it. "
                    "Checking once a month is the twin's suggestion, not "
                    "Dell's."
                ),
                expert=(
                    "The dust moves to the filters, the floor one first, "
                    "and a loaded filter passes less air. The chore "
                    "becomes rinsing three filters. Dell publishes no "
                    "interval; monthly is the twin's suggestion."
                ),
            ),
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
            L(
                standard=(
                    "The instinct is reasonable: almost every tower has a rear "
                    "exhaust fan, and the Area-51 has a vent where one would go. "
                    "A reviewer at Gizmodo tried it and found no major difference "
                    "in a benchmark or in two fifteen-minute game sessions."
                ),
                novice=(
                    "Wanting a fan there makes sense. Almost every tower "
                    "computer has a fan at the back that blows hot air "
                    "out, and the Area-51 has an opening in exactly that "
                    "spot with nothing in it. A reviewer at Gizmodo "
                    "fitted a fan to find out. It made no major "
                    "difference, either in a benchmark, which is a "
                    "standard speed test, or in two fifteen-minute game "
                    "sessions."
                ),
                expert=(
                    "A reasonable instinct, and tested: Gizmodo's "
                    "reviewer fitted a rear fan and found no major "
                    "difference in a benchmark or two fifteen-minute "
                    "sessions."
                ),
            ),
            L(
                standard=(
                    "The balance says why. " + _balance("the-tinkerer").capitalize()
                    + " at full speed. The seven intakes still bring in far more "
                    "than one small fan removes, the case is still above room "
                    "pressure, and the same air leaves by the same route. The fan "
                    "does a share of the work the pressure was doing."
                ),
                novice=(
                    "The sums show why. "
                    f"{_balance('the-tinkerer')} when "
                    "everything runs at full speed. CFM means cubic feet "
                    "of air per minute. Seven fans are still bringing in "
                    "far more air than one small fan can take out. The "
                    "inside of the case is still at a higher pressure "
                    "than the room, and the air still leaves by the same "
                    "openings as before. All the new fan does is take "
                    "over part of a job the pressure was already doing."
                ),
                expert=(
                    f"{_balance('the-tinkerer')} at full "
                    "speed. Still positive, same exit path; the fan takes "
                    "over a share of what the pressure was doing."
                ),
            ),
            L(
                standard=(
                    "The change that would matter is the one to avoid: turning "
                    "intakes round. With the top and bottom banks exhausting, the "
                    "twin's sum goes negative and the case draws unfiltered air. "
                    "An owner fitting a larger radiator should keep its fans "
                    "blowing in."
                ),
                novice=(
                    "There is one change that really would matter, and it "
                    "is the one to avoid: turning the intake fans round "
                    "so they blow out. If the roof and floor fans are set "
                    "to blow out, the twin's sum goes below zero. The "
                    "case is then at a lower pressure than the room, and "
                    "it sucks in air that has not been through a filter. "
                    "So an owner who fits a bigger radiator in the roof "
                    "should keep its fans blowing in."
                ),
                expert=(
                    "The change to avoid is reversing intakes: with top "
                    "and bottom exhausting, the sum goes negative and the "
                    "case draws unfiltered air. Keep a larger radiator's "
                    "fans as intakes."
                ),
            ),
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
