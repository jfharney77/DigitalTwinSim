"""The R8815's tour: from the room it saves to the day its lid is lost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-lid-five-petabytes"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a very full server, and through the two days after it breaks down.",
            standard="Seven stops: 4.9 petabytes in one rack unit, and what the rest of the cluster does when that unit dies.", expert="R8815: density against failure domain."),
    beats=[
        beat("a-flat-box", "Five petabytes in a flat box", "Twenty long drives in a flat box", ["server", "drives"], dict(
            novice="At the top you look into a server from above. It is lower than a hand is wide. The blue rows on the left are twenty drives, and together they hold almost five million gigabytes. With drives of four thousand gigabytes it would take more than 1,200 of them.",
            standard="The R8815 from above, with twenty long drives in front, one in each row. 4.9 petabytes in a single rack unit.",
            expert="20 × 245.76 TB E3.L in 1U."), ms=20_000),
        beat("kept-twice", "A second home for everything", "Everything is kept twice", ["drives", "left", "fresh"], dict(
            novice="The strip at the bottom is the other servers. They keep a second copy of everything in the box at the top, and on the right they have some empty room. So if one box breaks, nothing is lost.",
            standard="Every piece also lives in another box of the cluster, drawn below, and there is free room for new copies. One dead box loses no data.",
            expert="Two replicas and spare capacity."), whole=True),
        beat("green-for-safe", "Green is safe", "A normal day", ["drives", "left"], dict(
            novice="On a normal day everything is green. Green means that a piece is kept in two places.",
            standard="Green: two homes. On a normal day that is all 4,915 TB.",
            expert="Green: fully replicated."), whole=True, ms=16_000),
        beat("the-lid", "One box stops", "The box dies", ["server", "drives", "left"], dict(
            novice="On Tuesday at nine the box stops. Every piece still exists below, but it is now the only one of its kind, and so it turns orange. The other boxes start to make new copies at once.",
            standard="The box is gone, and all 4,915 TB are down to one home. The others begin to copy: read a piece, send it over the network, write it into free room.",
            expert="Node down, 4,915 TB at one replica. Re-replication starts: read, network, write."), whole=True, ms=24_000,
             question=question(L, dict(novice="What would make everything safe again sooner?", standard="What would shorten the copying most?", expert="What cuts re-replication time?"),
                               [(dict(novice="Faster drives", standard="Drives that read and write faster", expert="Faster SSDs"), False),
                                (dict(novice="A wider network cable between the boxes", standard="More network between the boxes", expert="More network bandwidth"), True),
                                (dict(novice="A faster processor", standard="A processor with more cores", expert="More cores"), False)],
                               dict(novice="Twenty drives can write 70 gigabytes a second, and the cable carries 50. The copies wait for the cable.",
                                    standard="The network carries 50 GB/s. Twenty drives write 70 and read 240, so it is the slowest of the three.", expert="50 GB/s network against 70 write and 240 read."))),
        beat(SIGNATURE_STEP_ID, "One lid, five petabytes", "After a whole working day", ["left", "cable", "fresh", "clock"], dict(
            novice="It is five in the afternoon. The cable has been full all day, and look how much is still orange: more than two thirds. If another box stopped now, the pieces that live only there would be gone. Nothing here is slow. There was simply that much behind one lid, and it all has to pass "
                   "through a cable that hasn't grown as fast as the drives have.",
            standard="Eight hours at 400 Gb/s have made 1,440 TB safe. 3,475 TB still have one home, and a second fault among them would cost data. No part is slow. The amount behind one lid has grown faster than the network that has to carry it away.",
            expert="t = 8 h: 71% still single-replica. Capacity per node has outgrown bandwidth per node."), whole=True, ms=36_000),
        beat("the-next-noon", "The next day at noon", "Whole again", ["left", "fresh", "done"], dict(
            novice="On Wednesday after noon everything is green again. It took more than twenty-seven hours. The free room is used up, so a new box has to come before the next bad day.",
            standard="Everything has two homes after 27.3 hours, and the free room is full. The dead box has to be replaced before another can be borne.",
            expert="27.3 h, spare consumed."), whole=True, ms=20_000),
        beat("twenty-small-ones", "The way round it, and its price", "The same data on twenty small boxes", ["small-boxes", "left", "done"], dict(
            novice="The same data in twenty small boxes: one dies, a few squares turn orange, and after an hour and a half they are green. That is much calmer. It also takes twenty times the room, and twenty machines to buy and to power. So buy the large box if you need many of them, and small ones "
                   "if you would need only two.",
            standard="In twenty small boxes a fault touches a twentieth of the data and is mended in 1.4 hours. It costs twenty rack units and twenty of everything. The large box is for those who need many, so that one of them is a small part of the whole.",
            expert="20 nodes: 5% exposed, 1.4 h, 20U. Size the node by failure domain."), whole=True, ms=28_000),
    ],
)
