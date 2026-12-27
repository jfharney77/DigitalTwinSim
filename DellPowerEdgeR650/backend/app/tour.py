"""The R650's tour: five shared beats round a card that is not in a slot."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "raid-without-a-slot"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "boss", "ocp"),
    intro=L(novice="A short walk through a very thin server, ending at a card that found somewhere clever to sit.",
            standard="A walk through the R650, ending at the RAID controller that uses no slot.", expert="R650 walk-through; ends at the fPERC."),
    sources=ANATOMY.sources,
    setup=dict(
        id="three-slots-and-no-more", title="Three slots and four things to plug in", at="Three slots, all free", regions=["riser2", "riser3"],
        script=dict(
            novice="These two metal frames at the back hold the places for add-in cards. There are three at most, and no way to add a fourth. The owner wants two "
                   "network cards, one storage network card, and something to look after the drives. That makes four.",
            standard="The risers hold up to three cards. The build needs two network adapters, a Fibre Channel adapter and a RAID controller. Four things, "
                     "three slots.",
            expert="3 slots; 2 NICs + HBA + RAID wanted."),
        question=question(L, dict(novice="Three places, four things. What gives?", standard="Four devices, three slots: how does the R650 fit them?", expert="4 devices, 3 slots?"),
            [(dict(novice="One of the network cards has to be left out", standard="One network adapter is left out", expert="Drop a NIC"), False),
             (dict(novice="The card for the drives does not need one of the three places", standard="The RAID controller does not use a riser slot", expert="RAID is off-riser"), True),
             (dict(novice="Two cards share one place", standard="Two cards share one slot", expert="Slot bifurcation"), False)],
            dict(novice="It sits at the front beside the drives, in a space that no ordinary card could use anyway.",
                 standard="It is mounted at the front on the backplane and cabled to the board, so the risers never see it.",
                 expert="fPERC: backplane-mounted, cabled PCIe."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="The RAID card that is not in a slot", at="RAID takes none of them", regions=["perc", "backplane", "bay"],
        script=dict(
            novice="We have moved to the front. Next to the drives, in the corner, is the card that looks after them. It plugs straight into the board the drives "
                   "plug into, and a cable takes it to the processor. Now look at the ledger. The line for this card says zero, and three places are still free. "
                   "In a taller server nobody would care. In one with only three places, putting this card where the drives are is worth a whole third of "
                   "everything the server can plug in.",
            standard="At the front, beside the drives, is the RAID controller. It is mounted on the backplane it serves and cabled back to the processor. The "
                     "ledger's RAID line reads zero and all three slots are free. In a 2U server with eight slots this would be a detail. With three, it is a "
                     "third of the machine's expansion.",
            expert="fPERC on the backplane. RAID row 0, three free. In 1U that is a third of all slots.")),
    closing=dict(
        novice="All three cards are in, the drives are protected, and the server is still only one shelf tall. The last step of the page shows which card would "
               "have been left in its box.",
        standard="Three cards, protected drives, one rack unit. The trace's last step shows the same build with a slot-mounted RAID card, and which adapter it "
                 "would have pushed out.",
        expert="3 cards + RAID in 1U; the last step is the counterfactual."))
