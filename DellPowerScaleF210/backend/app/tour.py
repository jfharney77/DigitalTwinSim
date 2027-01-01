"""The F210's tour: up to the fourth box, and what the set-aside really hangs on."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-fourth-box-is-all-yours"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past a few storage boxes, to see what safety costs when you have only three of them.",
            standard="Seven stops at a growing cluster, up to the box that costs no protection and on to the one that does.", expert="F210 protection overhead by node count."),
    beats=[
        beat("three-boxes", "Three boxes that act as one", "Equal boxes that act as one", ["box-1", "box-2", "box-3", "network"], dict(
            novice="These are flat computers full of fast drives. Joined by the network in the middle they behave like one large folder. The dashed places are still empty. Each small square is one terabyte.",
            standard="Three F210 boxes, 60 TB each, joined by a network into one file store. One square stands for one terabyte.", expert="3 × F210, 60 TB raw each."), ms=20_000),
        beat("pieces-and-spares", "Four pieces and two spares", "A file is cut up, with spares", ["files", "network", "box-1", "box-2", "box-3"], dict(
            novice="A file is cut into pieces, and two spare pieces are added. Each box gets two of the six. Lose any one box and the four that remain are enough to work out the rest.",
            standard="A file becomes four pieces and two calculated spares, two pieces to a box. Any one box can go.", expert="4+2, two units a node."), whole=True),
        beat("what-it-is-for", "One box dies, no file is lost", "One of the three fails", ["box-2", "files", "aside-1"], dict(
            novice="Box 2 has failed, and every file can still be read. That is what the yellow squares are for. All the yellow together, shown on the right, is as much as one box holds: 60 of 180 terabytes.",
            standard="Box 2 is gone and every file is readable. The price is the yellow band: 60 of 180 TB, one box's worth, a third of what was bought.", expert="Node loss survived. Cost: 60 of 180 TB."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Box 2 is replaced, and a fourth box of 60 terabytes comes in. How much of it can be used for files?",
                                       standard="A fourth box of 60 TB joins, at the same level of safety. How much room for files does it add?", expert="Node 4 at +2d:1n: usable TB gained?"),
                               [(dict(novice="40 terabytes, because a third is always set aside", standard="40 TB, two thirds", expert="40"), False),
                                (dict(novice="45 terabytes, because a quarter is now set aside", standard="45 TB, three quarters", expert="45"), False),
                                (dict(novice="All 60, because the set-aside doesn't grow", standard="60 TB, all of it", expert="60"), True)],
                               dict(novice="A quarter of 240 is 60, the same as a third of 180. The set-aside was large enough for one failing box, and it still is.",
                                    standard="A third of 180 and a quarter of 240 are both 60. The set-aside covers one failing box, and one box is no bigger than before.", expert="180/3 = 240/4."))),
        beat(SIGNATURE_STEP_ID, "The fourth box is all yours", "A fourth box comes in", ["box-4", "aside-1", "share", "room"], dict(
            novice="Look at the yellow. It has become thinner in every box, and on the right its total is exactly what it was. The files have 60 terabytes more, which is all of the new box. The first "
                   "three carried the whole cost of safety. The fourth rides for free.",
            standard="The band gets thinner in each box and its total stays at 60 TB. The share drops from 33% to 25%, and the room for files grows by the whole new box, from 120 to 180 TB.",
            expert="Protection constant at one node; overhead 1/N. Marginal usable of node 4: 100%."), whole=True, ms=36_000),
        beat("two-may-fail", "What it hangs on", "Now two boxes may fail", ["aside-1", "aside-2", "stands", "share"], dict(
            novice="Five boxes now, and the owner wants to survive two failures at once. A second portion lights up on the right, and the files lose 60 terabytes. The size of the set-aside follows the "
                   "number of failures you want to stand.",
            standard="Standing two failures doubles the set-aside to 120 TB, 40% of five boxes. With three or four boxes Dell's table has no such layout.", expert="+2n: 2/N, from five nodes."), whole=True, ms=26_000),
        beat("a-full-rack", "Eight boxes, and where the rule ends", "Back to one, and the rack is full", ["box-8", "aside-1", "share"], dict(
            novice="Back at the first level, with every place filled, the set-aside is still one box, an eighth of the whole. The rule holds up to nine boxes. After that the set-aside grows again. And "
                   "Dell warns that its figures are rough: millions of tiny files need much more. Try other numbers under the map on the first page.",
            standard="Eight boxes, and still 60 TB aside: 12.5%. The rule ends at nine boxes, 11%. From ten on the share stays the same and the amount grows. Dell calls the figures a rough guide, and small "
                     "files need more.",
            expert="12.5% at 8, 11% at 9, flat after that at 16+2. Rough guide only."), whole=True, ms=30_000),
    ],
)
