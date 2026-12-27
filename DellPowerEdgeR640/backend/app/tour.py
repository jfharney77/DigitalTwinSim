"""The R640's tour: five shared beats round a sum that comes out both ways."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "half-the-rack-fewer-slots"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "rear-drives", "ndc"),
    intro=L(novice="A short walk through a server half as tall as the usual one, and a count of what that saves and what it costs.",
            standard="A walk through the R640, ending in two sums: rack units saved and card slots lost.", expert="R640 walk-through: U against slots."),
    sources=ANATOMY.sources,
    setup=dict(
        id="half-the-rack-stays-empty", title="Twenty servers, half a rack", at="Half the rack stays empty", regions=["cpu1", "cpu2", "dimm-a1", "dimm-b1"],
        script=dict(
            novice="Two processors and twenty-four memory slots: exactly what the taller R740 has. So for forty processors, twenty of these need twenty "
                   "shelves and the taller ones would need forty. It looks like the thin one wins easily.",
            standard="Two sockets and 24 memory slots, the same as the 2U R740. Forty processors take 20U here and 40U there. On this sum the 1U server wins "
                     "outright.",
            expert="Same sockets and DIMMs as the R740: 20U against 40U."),
        question=question(L, dict(novice="If the thin server holds the same processors and memory, what did it lose to become thin?",
                                  standard="What does the R640 give up to halve its height?", expert="What is traded for 1U?"),
            [(dict(novice="Processor speed: it has to use slower chips", standard="Processor speed, with slower models only", expert="CPU bins"), False),
             (dict(novice="Places for add-in cards, and room for big drives", standard="Card slots and large drive bays", expert="Slots and LFF bays"), True),
             (dict(novice="Its spare power supply: there is room for only one", standard="Power redundancy, with one supply only", expert="PSU redundancy"), False)],
            dict(novice="The same processors fit and there are still two power supplies. What will not fit in one shelf is a stack of cards or many large "
                        "drives.",
                 standard="The sockets and the supply pair are the same. Height is where risers stack and 3.5-inch drives stand, so those are what go.",
                 expert="Sockets and 1+1 stay; stacked risers and LFF go."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="The price of the empty half", at="Count the card slots", regions=["riser1", "rear-drives", "ndc"],
        script=dict(
            novice="Here is the bill. Look at the back of the server: two power supplies, two drives, one place for a card, all side by side, because there is "
                   "only one layer. This server takes three cards at most, and the taller one takes eight. For the whole rack that is sixty places instead of "
                   "a hundred and sixty. If you never needed the cards, you saved half a rack for nothing. If you did, no amount of empty shelves gives "
                   "them back.",
            standard="The rear of a 1U chassis is a single layer: supplies, network, drives and slots all compete for one row. The R640 takes up to three cards "
                     "and the R740 up to eight, so the rack that saved 20U has 60 slots where it could have had 160. Whether that is a price depends only on "
                     "whether the work needed cards.",
            expert="Single-layer rear: 60 slots against 160 for the same 40 sockets. Free if the workload needs no cards.")),
    closing=dict(
        novice="Thin or tall is not better or worse. It is a question about what the work plugs in.",
        standard="Neither height is better. The choice is a question about what the work has to plug in.", expert="Choose height by I/O, not by sockets."))
