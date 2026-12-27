"""The R7525's tour: five shared beats round a cable with two possible jobs."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "a-link-or-a-drive"

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane", "boss", "ocp"),
    intro=L(novice="A short walk through a server with two processors, ending at the cables they talk over, which could be doing something else.",
            standard="A walk through the R7525, ending at connectors that carry either a processor link or drives.", expert="R7525 walk-through; ends at the xGMI/NVMe connectors."),
    sources=ANATOMY.sources,
    setup=dict(
        id="running-out-of-lanes", title="The drives have taken most of the lanes", at="The drives take most of the rest", regions=["bay", "backplane", "links-a", "links-b"],
        script=dict(
            novice="Twenty-four fast drives have used most of the lanes that were free, and there are 32 left. The owner wants four big cards, and each needs sixteen. "
                   "That is 64. There is one more place to look: the blue cables, where the two processors talk to each other.",
            standard="The drives have taken 96 of 128 device lanes. Four x16 cards need 64 and 32 are left. The only other lanes in the machine are the ones carrying the "
                     "links between the processors.",
            expert="96 of 128 used; 4 × x16 wants 64. The remainder is in xGMI."),
        question=question(L, dict(novice="Give up one of the four links between the processors. How many lanes does that free for drives and cards?",
                                  standard="Dropping from four processor links to three frees how many lanes?", expert="4 → 3 xGMI frees how many lanes?"),
            [(dict(novice="Sixteen, because one link is sixteen lanes wide", standard="16, the width of one link", expert="16"), False),
             (dict(novice="Thirty-two, because each processor gives sixteen to it", standard="32, sixteen from each processor", expert="32"), True),
             (dict(novice="None, because the links are separate wires", standard="None: the links are separate from PCIe", expert="0"), False)],
            dict(novice="A link has two ends, and each end uses sixteen lanes of its own processor. Free the link and both ends get theirs back.",
                 standard="Each end of a link uses 16 of its own processor's lanes, so both processors get 16 back.", expert="x16 per side, two sides."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="The same connector, a different job", at="One link becomes 32 lanes", regions=["links-a", "links-b", "cpu1", "cpu2"],
        script=dict(
            novice="Look at the blue cables on both sides. Dell's name for the connectors they plug into has a slash in the middle: a link between the processors, or fast "
                   "drives. Same connector, either job. In this build one link has been given up. The ledger's first line went down by 32 and the free line went up by 32, and "
                   "the total never moved. The two processors now talk three quarters as fast as they could have. Nothing was gained for free. It was moved to where it "
                   "was needed.",
            standard="Dell's connector table labels these \"XGMI/NVMe\", because each can carry a link between the processors or lanes to devices. This build has three links "
                     "instead of four. Thirty-two lanes move from the first line of the ledger to the last, and the total stays at 256. The bandwidth between the processors "
                     "falls to three quarters. It is a trade, made with cables, before the server ever starts.",
            expert="\"XGMI/NVMe\" connectors: 3 links, +32 I/O lanes, cross-socket bandwidth × 3/4. Total constant at 256.")),
    closing=dict(
        novice="Four cards, twenty-four drives, and a slightly slower road between two processors that hardly need to talk. For a different job, the other choice would be right.",
        standard="Four cards and 24 drives, for a quarter of the bandwidth between two processors that mostly keep to themselves. For one program across both, choose four links.",
        expert="160 lanes for NUMA-pinned I/O; keep 4 links for shared-memory work."))
