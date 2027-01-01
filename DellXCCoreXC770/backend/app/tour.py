"""The XC770's tour: a machine that moves in a minute, and the data that comes after."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-data-comes-after"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through four servers, to find out what happens to a program's data when the program moves house.",
            standard="Six stops through an XC770 cluster: a machine at home, a move, and how its data comes after.", expert="Data locality across a live migration and a node failure."),
    beats=[
        beat("four-shelves", "Four servers, four shelves", "Four servers and no storage box", ["server-a", "server-b", "server-c", "server-d"], dict(
            novice="These are four servers. Each has its own shelf of disks, and there is no storage machine beside them. Software joins the four shelves, so that together they are one "
                   "big store.",
            standard="Four XC770 servers in one Nutanix cluster. Each brings its own drives, and the software makes one store of them.", expert="Four-node cluster, local NVMe, no external array."), ms=20_000),
        beat("written-at-home", "Written where it runs", "One machine writes where it runs", ["slot-a", "shelf-a", "port-a"], dict(
            novice="On server A runs a virtual machine, a computer made of software. What it writes goes straight down onto its own shelf. A second copy goes to one of the other "
                   "servers, so that nothing is lost if this one breaks.",
            standard="A virtual machine on A writes to A's own drives. A second copy of each piece crosses the network to B, C or D.", expert="Local replica on A, second replica spread."), whole=True, ms=20_000),
        beat("at-home", "Everything within reach", "It has always lived on A", ["slot-a", "shelf-a"], dict(
            novice="After a year all hundred yellow bricks are on its own shelf. Whatever it wants is right there. The network below is quiet.",
            standard="All 1,000 GB are on A, and every read is answered there. The blue bricks on the other shelves are the second copies.", expert="1,000 GB local, 0 remote reads."), whole=True, ms=18_000),
        beat("the-move", "The machine moves, the bricks don't", "It moves to B in a minute", ["slot-b", "shelf-b", "shelf-a"], dict(
            novice="Now the machine moves to server B. It took a minute, and nobody noticed. But look at the shelves: nothing has been carried. A third of its bricks happen to be here "
                   "already, as second copies. The others are still on server A.",
            standard="The machine runs on B, and its data is where it was. A third is on B by chance, as second copies. The other two thirds are only elsewhere.",
            expert="VM on B: 333 GB local by placement, 667 GB remote."), whole=True, ms=26_000,
             question=question(L, dict(novice="The machine works on server B from now on. When will all of its bricks be on shelf B?",
                                       standard="When will all of the machine's data be on B?", expert="Time to 100% locality on B?"),
                               [(dict(novice="In the next few minutes, as soon as the network has time", standard="Within minutes, in the background", expert="Minutes, background copy"), False),
                                (dict(novice="After about a day of work", standard="After about a day", expert="About a day"), False),
                                (dict(novice="Possibly never, if some of them are never needed", standard="Possibly never", expert="Never, maybe"), True)],
                               dict(novice="Only bricks that are asked for are brought over. If nobody ever opens the old ones, they stay where they are.",
                                    standard="Nothing is copied ahead of time. A piece that is never read is never brought over.", expert="Localise-on-read only; cold extents stay put."))),
        beat(SIGNATURE_STEP_ID, "The data comes after, as far as it is needed", "After a month, and it stops there", ["slot-b", "shelf-b", "shelf-a"], dict(
            novice="A month later seventy yellow bricks are on shelf B. Each of them came across once, when it was first needed, and stayed. The bricks on shelf A that are only outlined are "
                   "old years that nobody has opened. Nobody will carry them over just to be tidy. The machine has everything it works with at home, and the network is quiet again.",
            standard="Four weeks after the move 700 GB are at home. 333 were there by chance and 367 followed, one piece at a time, when they were first read. The other 300 are "
                     "old years that nobody has opened, and they stay on A. Moving took a minute. Settling in took a month, and it covers only what is used.",
            expert="700 GB local after 550 GB touched; 300 GB cold and remote indefinitely. Locality follows the working set."), whole=True, ms=36_000),
        beat("begin-again", "Every move starts it again", "B breaks down, and it begins again", ["slot-c", "shelf-c", "shelf-b"], dict(
            novice="Then server B breaks down. Nothing is lost, and the machine starts again on C. But there it is a newcomer once more, with a third of its bricks. The first days "
                   "after every move are slower. A firm that moves its machines about all the time never gets to the good part.",
            standard="B fails, the machine restarts on C, and 333 GB are at home. No data is lost, and the slower first days come round again. A cluster that keeps shifting its "
                     "machines pays for local drives and reads over the network. Try other cluster sizes under the map on the first page.",
            expert="HA restart on C resets locality to ~1/(n-1). Frequent migration defeats it."), whole=True, ms=28_000),
    ],
)
