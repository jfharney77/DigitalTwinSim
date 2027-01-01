"""The DS-7730B's tour: a full front, sixteen more links, and one part taken out."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "two-links-one-hole"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the front of a storage switch, to find out how 128 cables fit into 112 holes, and what that costs on the day of a repair.",
            standard="Seven stops at the DS-7730B, from an empty front to one part that takes two links with it.", expert="DS-7730B: SFP-DD density and its failure domain."),
    beats=[
        beat("the-front", "A front made of holes", "A front full of holes", ["front"], dict(
            novice="This is the front of a storage switch. Servers reach their shared storage through it, and every cable needs a hole. There are 112 holes, and no room for one more.",
            standard="The Connectrix DS-7730B, 2U tall. Its front holds 112 holes and is full from edge to edge.", expert="DS-7730B, 2U, 112 cages."), ms=18_000),
        beat("paid-in-lots", "Links are bought in lots", "Links are paid for in lots", ["lot-first", "lot-24-1", "lot-24-2", "lot-32"], dict(
            novice="The switch comes with 48 links switched on. The rest are bought in lots. Two lots of 24 are for the ordinary holes, and one lot of 32 is for the sixteen holes at "
                   "the right.",
            standard="48 links come with the switch. Two lots of 24 open the other ordinary holes, and one lot of 32 opens the sixteen at the right.",
            expert="48 + 24 + 24 on SFP+, 32 on SFP-DD."), ms=20_000),
        beat("ordinary-full", "All ordinary holes in use", "Every ordinary hole is full", ["ordinary", "double", "holes"], dict(
            novice="By June all 96 ordinary holes are lit. Sixteen holes are left, and the lot that opens them has 32 links in it.",
            standard="All 96 ordinary holes are in use. Sixteen are left, for a lot of 32 links.", expert="96 up; 16 cages for 32 licences."), whole=True, ms=18_000),
        beat("no-way-out", "Paid for, with no way out", "Ordinary optics in the double holes", ["double", "holes"], dict(
            novice="Somebody has filled the sixteen holes with the ordinary part, which has one plug. Now every hole is full. But look at the pattern on the right: every second square is "
                   "dark. Sixteen links were paid for and can't be reached.",
            standard="Ordinary optics fill the last sixteen holes. All 112 holes are in use, and every second square at the right is dark: 16 links are paid for and can't be reached.",
            expert="SFP+ in all 16 DD cages: 112 cages full, 16 licences idle."), whole=True, ms=28_000,
             question=question(L, dict(novice="Every hole is full, and sixteen links that were paid for are dark. What would light them?",
                                       standard="All 112 holes are full and 16 paid links are dark. What lights them?", expert="112 cages full, 16 ports dark. Fix?"),
                               [(dict(novice="Paying for one more lot of links", standard="One more lot of links", expert="Another POD"), False),
                                (dict(novice="A second switch, because this one has no holes left", standard="A second switch", expert="Another chassis"), False),
                                (dict(novice="A different part in those sixteen holes, with two plugs in it", standard="An optic with two plugs in each of the sixteen",
                                      expert="SFP-DD in the 16 cages"), True)],
                               dict(novice="The switch already has the links behind those holes. The part in the hole has only one plug to reach them with.",
                                    standard="Both links are there behind each double hole. An ordinary optic only reaches one of them.", expert="SFP+ uses one of two lanes."))),
        beat(SIGNATURE_STEP_ID, "Two links in one hole", "The double optics go in", ["double", "optic", "plug-1", "plug-2", "body", "server-a", "server-b"], dict(
            novice="Each of the sixteen holes now takes a longer part with two small plugs, drawn large at the bottom right. All the squares are lit: 128 links through 112 holes. "
                   "Follow the two blue lines from the optic. One goes to server A and the other to server B, two machines that have nothing to do with each other. All they share is "
                   "this one small part.",
            standard="Sixteen double optics, and the same 112 holes carry 128 links. The two links in an optic are independent and can lead anywhere. Here they go to servers A and B, "
                     "which have only this part in common.",
            expert="16 × SFP-DD: 128 links, 112 cages. Two independent links, one module."), whole=True, ms=36_000),
        beat("one-pull", "One pull, two links", "One link fails, and two go dark", ["optic", "plug-1", "plug-2", "body", "server-a", "server-b", "other-switch"], dict(
            novice="Server A's link breaks, and the part has to be changed. It comes out in one piece, so server B's healthy link goes dark as well. Both servers have a second cable "
                   "to another switch, in green, and nobody notices.",
            standard="The optic behind link 1 fails and comes out whole, and healthy link 2 goes with it. The second switch carries both servers through the repair.",
            expert="Module swap downs both links; fabric B carries both hosts."), whole=True, ms=26_000),
        beat("both-in-one", "The mistake to avoid", "The same repair, wired badly", ["optic", "server-a", "plug-1", "plug-2"], dict(
            novice="In another room both cables of server A were put into one part. It looks like two paths, and one repair takes both. So the owner of this switch has to write down which "
                   "links share a part. Try the lots and the optics yourself under the map on the first page.",
            standard="Both paths of server A in one optic count as two on a list and as one in a repair. Keeping track of who shares an optic is what the sixteen extra links cost.",
            expert="Both paths in one SFP-DD is a single point of failure. Track optic pairs."), whole=True, ms=26_000),
    ],
)
