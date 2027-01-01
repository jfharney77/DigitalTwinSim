"""The S5296F-ON's tour: two racks on one box, the night of the restart, and the second box."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-neighbour-goes-dark-too"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past two cabinets of servers that share one network box, to see what sharing costs.",
            standard="Seven stops: one 96-port switch for two racks, what it saves, and the night when it restarts.", expert="S5296F-ON: one failure domain across two racks."),
    beats=[
        beat("two-racks-one-switch", "Two racks and one switch", "A switch twice as tall as usual", ["ports", "second-switch"], dict(
            novice="These are two tall cabinets full of servers, called racks. At the top of the left one sits a switch, the box that all the servers' cables go into. The same place in "
                   "the right rack is empty.",
            standard="Two racks side by side. The left one has a switch with 96 ports at its top, twice the usual number. The right one has none.", expert="Rack A holds the switch, rack B doesn't."),
             ms=20_000),
        beat("the-way-out", "Eight fast ports lead out", "Eight fast ports lead out", ["fast-ports", "outside"], dict(
            novice="The larger sockets at the very top are the way to the rest of the world. There are eight of them for everybody.",
            standard="Eight ports of 100 Gb/s connect the switch with the rest of the network, 800 Gb/s for all 96 ports.", expert="8 × 100G north."), ms=18_000),
        beat("over-the-wall", "Cables over the top", "The rack next door joins", ["ports", "over-the-top", "servers-right"], dict(
            novice="Now the neighbour joins. Cables run over the top from the switch to the servers on the right. Yellow sockets belong to the left rack and blue ones to the right. "
                   "Forty servers, one box, and it isn't even full. It looks like a good bargain.",
            standard="40 blue cables cross to the right rack. One switch serves 40 servers with 16 ports to spare, and there is one box to buy, to name and to look after.",
            expert="80 of 96 ports, 40 hosts, one box."), whole=True),
        beat("a-busy-evening", "The small price", "Everybody sends at once", ["fast-ports", "way-out"], dict(
            novice="When everybody sends at once, the eight fast sockets are too few, and it takes two and a half times as long. That can be planned for. On Sunday at two in the morning "
                   "something else is planned: the switch gets new software and has to restart.",
            standard="With all servers sending, 800 of 2,000 Gb/s get out. That is the small price. The switch also needs new software, and the restart is set for Sunday, 02:00.",
            expert="2.5:1 at peak. Next: a scheduled reload."), whole=True, ms=26_000,
             question=question(L, dict(novice="The switch restarts. Every server has two cables. How many of the two racks lose their network?",
                                       standard="One switch serves two racks, every server has two cables, and the switch restarts. How many racks lose their network?",
                                       expert="Single switch, dual-cabled hosts, reload: racks lost?"),
                               [(dict(novice="None, because every server has a second cable", standard="None", expert="0, dual-attached"), False),
                                (dict(novice="One, the rack the switch sits in", standard="The one it stands in", expert="1, the local rack"), False),
                                (dict(novice="Both of them", standard="Both", expert="2"), True)],
                               dict(novice="All the cables end in the same box. When it stops, it stops for everybody.",
                                    standard="Both cables of each server end in the same switch, and so do the cables of the other rack.", expert="One box, one failure domain."))),
        beat(SIGNATURE_STEP_ID, "The neighbour goes dark too", "New software, and both racks go dark", ["ports", "servers-left", "servers-right"], dict(
            novice="The switch restarts, and all its sockets are dark. Every server in both racks is orange, because nobody can reach it. The people who run the right rack did nothing "
                   "that night. They may not even have known. Their servers have two cables each, for safety, and both cables end in a box in somebody else's rack.",
            standard="96 ports are silent, and 40 servers are off the network. The right rack goes dark because of work that was done in the left one. Two cables on each server make no "
                     "difference as long as both end in the same switch.",
            expert="Reload takes 40 hosts dark across two racks. Dual cabling, single box."), whole=True, ms=36_000),
        beat("a-second-box", "The way out, and its price", "A second switch, and one cable moves", ["ports", "second-switch", "servers-left", "servers-right"], dict(
            novice="A second switch goes into the empty place, and each server moves one cable over. So there are two boxes again, which is what the bargain wanted to avoid. "
                   "But now each of them stands in for the other.",
            standard="The empty place gets a second switch, and each server has one cable in each. That costs a second box and a few fast ports for the link between the two.",
            expert="VLT pair, hosts dual-homed. Cost: one box plus the peer link."), whole=True, ms=24_000),
        beat("nobody-notices", "The same night again", "The next restart stops nobody", ["ports", "second-switch", "servers-left", "servers-right"], dict(
            novice="The first switch restarts again, and all forty servers keep their network through the other one, a little slower for a few minutes. Try under the map on the first page what "
                   "happens with two switches that don't stand in for each other.",
            standard="The first switch is silent, and all 40 servers go on at half speed through the second. Under the map you can compare this with two switches that each stand alone.",
            expert="Rolling reload, no host lost."), whole=True, ms=24_000),
    ],
)
