"""The R740xd's tour: five shared beats round four drives in the middle of the wind."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "drives-in-three-places"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "rear-drives"),
    intro=L(novice="A short walk through the R740xd, filling its three places for drives and listening to the fans.",
            standard="A walk through the R740xd as its three drive locations are filled.", expert="R740xd walk-through: front, mid, rear."),
    sources=ANATOMY.sources,
    setup=dict(
        id="twelve-at-the-front", title="Twelve at the front, and room for six more", at="Twelve at the front", regions=["bay", "backplane"],
        script=dict(
            novice="The front is full: twelve large drives, in the coolest air. The fans went up a little. There are two more places left. Four "
                   "drives can go on a tray over the processors, and two can go in a cage at the back.",
            standard="The front bay is full and the fans have risen slightly. Two locations remain: a tray for four above the processors, and a "
                     "cage for two at the rear.",
            expert="Front full. Mid takes 4, rear takes 2."),
        question=question(L, dict(novice="Which drives will make the fans speed up the most?", standard="Which location will raise the fan speed the most?",
                                  expert="Largest fan step?"),
            [(dict(novice="The twelve at the front, because there are so many of them", standard="The front twelve, being the most drives", expert="Front, by count"), False),
             (dict(novice="The four in the middle, because they stand in the way of the air", standard="The middle four, being in the processors' air", expert="Mid, in the CPU airflow"), True),
             (dict(novice="The two at the back, where the air is already hot", standard="The rear two, in the warmest air", expert="Rear, warmest air"), False)],
            dict(novice="It is where they are, not how many. The tray blocks and warms the air on its way to the processors. The back pair gets air that "
                        "has finished its main job.",
                 standard="Place beats number. The tray narrows and warms the path to the heat sinks; the front is before it and the rear is after it.",
                 expert="Mid is upstream of the heat sinks and in the flow path; front and rear are not in that path."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Four drives in the middle of the wind", at="Four over the processors",
        regions=["mid-tray", "mid-backplane", "cpu1", "cpu2", "fan-0", "fan-5"],
        script=dict(
            novice="The tray folds down and four drives lie on top of the processors. Four drives use only a third of the power that twelve did. But "
                   "the fans have jumped by more than twice as much, because the air has less room and arrives warmer. That is why this place is filled "
                   "last, and why the processors under it have to be cooler ones. The same drive costs a different price depending on where you put it.",
            standard="Four drives now lie above the processors. They add a third of the watts the front twelve did, and the fans have risen more than twice "
                     "as far. The tray narrows the path to the heat sinks and preheats what gets through, so Dell pairs it with lower heat sinks and a "
                     "processor wattage limit. Same drives, same watts each, three different prices.",
            expert="+32 W here against +96 W at the front, but the larger fan step. Mid tray: preheat plus restriction, hence the CPU cap.")),
    closing=dict(
        novice="Eighteen drives in a box two shelves tall. The front ones cost almost nothing to cool, the back ones cost card slots, and the middle ones "
               "cost the processors some of their power.",
        standard="Eighteen large drives in 2U. The front costs little, the rear costs card slots and the middle costs processor wattage.",
        expert="18 LFF in 2U: front cheap, rear costs slots, mid costs CPU watts."))
