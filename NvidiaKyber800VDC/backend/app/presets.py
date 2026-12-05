"""The equations the graded labs test, and the default scenario.

Pure data, like the engine: no FastAPI, no IO. The equations restate the
engine's own arithmetic (``busbar_amps``, ``busbar_loss_watts``, ``ledger``);
``tests/test_labs.py`` checks the relations they state against the engine.
"""

from __future__ import annotations

from .leveling import L
from .models import Explain, Scenario

#: The energisation trace's own voltage, efficiencies and megawatt.
DEFAULT_SCENARIO = Scenario()

EXPLAINS: list[Explain] = [
    Explain(
        id="delivered-power",
        title="What reaches the silicon",
        equation="delivered = (busbar power − busbar loss) × DC/DC efficiency × regulator efficiency",
        explanation=L(
            standard=(
                "The rack's power is pinned where it enters the rack "
                "busbar. From there the busbar's own loss comes off, and "
                "the two converters after it each pass on a fraction. "
                "Only those stages decide what the GPUs receive. A rack "
                "that draws nothing delivers nothing, which is why "
                "delivered power is the work every lab measures."
            ),
            novice=(
                "Think of the rack's power as a quantity measured at the "
                "moment it enters the copper bars inside the rack. A "
                "little is lost as heat in the bars. Then two converters "
                "in a row each pass most of it on and waste the rest. "
                "What comes out of the second one is what the chips "
                "actually get. If the rack is drawing no power, the "
                "chips get none, so this is the figure the labs treat as "
                "work done."
            ),
            expert="Pinned at the busbar input; only the busbar and the two downstream stages set delivered.",
        ),
    ),
    Explain(
        id="grid-draw",
        title="What the grid must supply",
        equation="grid power = busbar power ÷ (busway efficiency × rectifier efficiency)",
        explanation=L(
            standard=(
                "The stages before the rack busbar are walked backward "
                "from the busbar's power: each must be fed its output "
                "plus its loss. Improving them lowers what the grid "
                "supplies for the same rack, and changes nothing at the "
                "silicon."
            ),
            novice=(
                "The rectifier and the row line come before the rack. "
                "Each wastes a little, so the grid has to send more than "
                "the rack takes in. Making those two stages better means "
                "less has to be bought from the grid for the same rack. "
                "It does not give the chips any more power, because the "
                "rack's intake was the starting point of the sum."
            ),
            expert="Upstream stages are walked backward from the pin: they move grid draw, not delivered.",
        ),
    ),
    Explain(
        id="busbar-current",
        title="Current on the busbar",
        equation="I = P ÷ V",
        explanation=L(
            standard=(
                "For the same power, current falls in proportion as "
                "voltage rises. The busbar's current is the rack's power "
                "divided by the distribution voltage, so the voltage is "
                "the only input that moves it at a given load."
            ),
            novice=(
                "Electrical power is voltage multiplied by current. So "
                "to carry the same power you can use a high voltage and "
                "a small current, or a low voltage and a large current. "
                "Divide the rack's power by the voltage and you have the "
                "current in the copper bars. Doubling the voltage halves "
                "it."
            ),
            expert="Same P, current inversely proportional to V.",
        ),
    ),
    Explain(
        id="busbar-copper",
        title="Copper in the busbar",
        equation="conductor area = rated current ÷ current density; copper = area × length × 2 conductors × density",
        explanation=L(
            standard=(
                "The busbar is sized once, for the rack's rated power at "
                "the chosen voltage, at one illustrative current "
                "density. Its cross-section and its copper therefore "
                "scale with the rated current, and so inversely with "
                "voltage, whatever load is on it today."
            ),
            novice=(
                "A copper bar can safely carry only so much current for "
                "each square millimetre of its cross-section. So the "
                "more current the rack could ever draw, the thicker the "
                "bars must be, and thicker bars hold more copper. "
                "Because a higher voltage needs less current, it needs "
                "thinner bars. The bars are sized for the rack's full "
                "rating, so running the rack lightly does not shrink "
                "them."
            ),
            expert="Sized for rated I at fixed J: area and mass scale as 1/V, independent of today's load.",
        ),
    ),
    Explain(
        id="busbar-loss",
        title="Loss in the busbar",
        equation="busbar loss = I² × R",
        explanation=L(
            standard=(
                "The busbar's loss is the square of its current times "
                "its resistance. Resistance is fixed by the sizing, so "
                "the loss falls with the square of the load, and at a "
                "given power a lower voltage loses more."
            ),
            novice=(
                "Copper is a good conductor but not a perfect one, so "
                "the bars warm up and waste some power. The waste is the "
                "current multiplied by itself, times the bars' "
                "resistance. Twice the current means four times the "
                "waste. That is why a low voltage, which needs a large "
                "current, loses more in the bars."
            ),
            expert="I²R with R fixed by the sizing: quadratic in load, worse at lower V.",
        ),
    ),
    Explain(
        id="stage-loss",
        title="A stage's efficiency",
        equation="stage output = stage input × efficiency; stage loss = input − output",
        explanation=L(
            standard=(
                "Each conversion stage passes on a fraction of what it "
                "is fed. The stages multiply, so a point of efficiency "
                "is worth most on the stage that has the lowest "
                "efficiency to begin with. Every efficiency in this twin "
                "is illustrative."
            ),
            novice=(
                "Every stage on the route passes on most of the power "
                "it receives and loses the rest as heat. Since each "
                "stage works on what the one before it passed on, the "
                "fractions multiply together. Improving the weakest "
                "stage by one step helps a little more than improving a "
                "strong one by the same step. The efficiency figures "
                "here are examples chosen to show the idea."
            ),
            expert="Efficiencies multiply; a point is worth 1/η, most on the weakest stage. Illustrative.",
        ),
    ),
    Explain(
        id="ledger",
        title="The ledger closes",
        equation="grid power = delivered power + the sum of every stage's loss",
        explanation=L(
            standard=(
                "Each stage's output is the next stage's input, in whole "
                "watts, so the path closes with no tolerance: everything "
                "the grid supplies is either delivered to the silicon or "
                "listed as one stage's loss."
            ),
            novice=(
                "Every watt that comes in from the grid has to end up "
                "somewhere. It either reaches the chips or it is lost as "
                "heat in one of the stages, and the table says which. "
                "Add the delivered power to all the losses and you get "
                "the grid power exactly, with nothing left over."
            ),
            expert="Integer-watt conservation, stage by stage, zero tolerance.",
        ),
    ),
]

EXPLAINS_BY_ID = {e.id: e for e in EXPLAINS}
