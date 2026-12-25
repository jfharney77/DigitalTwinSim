"""The R7515's tour: five shared beats round one processor that pays for everything."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "one-socket-pays-for-everything"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane"),
    intro=L(novice="A short walk through a server with a single processor, to see whether one is enough.",
            standard="A walk through the R7515, ending with one processor's lanes shared out.", expert="R7515 walk-through; ends at the lane budget."),
    sources=ANATOMY.sources,
    setup=dict(
        id="one-owner", title="One processor, 128 lanes", at="128 lanes, one owner", regions=["cpu1", "board"],
        script=dict(
            novice="This is the only processor. It has 128 lanes, which are its connections to everything fast. At the front are 24 drives, and each one wants "
                   "four lanes. At the back are places for two big cards, and each wants sixteen.",
            standard="One processor with 128 PCIe lanes. Twenty-four NVMe drives want four each and two cards want sixteen each.",
            expert="128 lanes. Demand: 24 × x4 + 2 × x16."),
        question=question(L, dict(novice="Can one processor feed all of that at once?", standard="Can one processor feed 24 NVMe drives and two x16 cards at full width?", expert="24 × x4 + 2 × x16 on one socket?"),
            [(dict(novice="No, the drives would have to share their connections", standard="No: the drives would have to share lanes", expert="No, needs a switch"), False),
             (dict(novice="Yes, and it comes out exactly", standard="Yes, with none left over", expert="Yes, exactly"), True),
             (dict(novice="Only with a second processor in the other socket", standard="Only with a second processor fitted", expert="Only 2S"), False)],
            dict(novice="Twenty-four times four is 96. Two times sixteen is 32. Together that is 128, which is exactly what it has. And there is no other socket.",
                 standard="24 × 4 = 96 and 2 × 16 = 32, which makes 128. There is no second socket in this machine.", expert="96 + 32 = 128."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="Ninety-six lanes for the drives", at="Twenty-four drives take 96", regions=["bay", "backplane", "cpu1"],
        script=dict(
            novice="Every one of the 24 drives now has its own four lanes, straight to the processor. Nothing sits in the middle sharing things out. That takes 96 of the "
                   "128, and the last 32 are waiting for the cards. In many servers of the time, this many fast drives needed two processors, and the second was often "
                   "bought just for its connections. Here one is enough, and everything in the box is next to it.",
            standard="All 24 drives have four lanes each, directly to the processor, with no switch and no controller in the path. That is 96 of 128. A two-socket Xeon server "
                     "of the same years offered 96 lanes across both processors, so the second one was often bought for its lanes rather than its cores. Here the "
                     "sum closes on one socket.",
            expert="24 direct-attached x4 drives = 96 of 128 lanes, one root. 2S Xeon of the era: 2 × 48 = 96 in total.")),
    closing=dict(
        novice="One processor, and nothing left over and nothing out of reach. What it cannot do is grow: there is no place for a second.",
        standard="The budget is spent exactly and everything is local. The limit is growth: there is no second socket to add memory or cores with.",
        expert="Budget closed, all local; the ceiling is 1S."))
