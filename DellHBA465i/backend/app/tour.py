"""The HBA465i's tour: the same card does nothing twice, once wrongly and once rightly."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-same-nothing-is-now-right"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look at a card that does nothing, and at when nothing is the right thing to do.", standard="Seven stops at three servers with the same disks, in which the same disk dies.", expert="RAID 6, JBOD, SDS: one failed disk each."),
    beats=[
        beat("three-times-the-same", "Three times the same server", "Three servers with the same disks", ["disks-a", "disks-b", "disks-c"], dict(
            novice="You see one server three times. At the bottom are its sixteen disks, always the same. What differs is the card above them, and what sits above the card. In each server one disk is going to die.",
            standard="Three pictures of one server, with 16 disks of 4 TB in each. The card and the software differ. The same disk will die in all three.", expert="16 × 4 TB, three stacks, one failure each."), ms=20_000),
        beat("clerk-or-no-clerk", "A clerk, or an empty counter", "Two kinds of card", ["card-a", "card-b", "card-c"], dict(
            novice="On the left a clerk stands at the counter: a RAID controller, which takes care of the disks. In the middle and on the right the counter is empty. That is the HBA465i. It lets everything through and does nothing.",
            standard="A RAID controller manages the disks behind the server's back. The HBA465i passes every disk through as it is.", expert="H965i against HBA465i."), whole=True, ms=20_000),
        beat("somebody-takes-care", "Somebody takes care", "A controller that takes care", ["view-a", "card-a", "disks-a"], dict(
            novice="In the first server a disk dies, and the clerk repairs it. The server doesn't even notice. It cost two disks' worth of room from the first day.", standard="With RAID 6 a dead disk costs nothing but the 8 TB that were set aside from the start. The server sees no change.",
            expert="RAID 6 degraded, 56 TB intact."), whole=True, ms=18_000),
        beat("nobody-does", "Nobody does", "The same disk dies", ["view-b", "card-b", "disks-b"], dict(
            novice="In the second server the same disk dies, and four terabytes are gone. The card did nothing about it. Now go to the third server. It has the very same card. Above it runs a program that keeps every file on two servers. There, too, a disk is about to die.",
            standard="Behind the HBA, with nothing above it, a dead disk takes its 4 TB along. The third server has the same card, under software that keeps each file on two servers. The same disk dies there.", expert="JBOD: 4 TB lost. Next: same HBA under replication, same failure."), whole=True, ms=28_000,
             question=question(L, dict(novice="What does the card in the third server do when the disk dies?", standard="What does the HBA465i in the third server do about the dead disk?", expert="HBA action on device loss under SDS?"),
                               [(dict(novice="It rebuilds the disk from the other fifteen", standard="It rebuilds it from the others", expert="Rebuild from parity"), False),
                                (dict(novice="Nothing, the same as before", standard="Nothing, as before", expert="None"), True),
                                (dict(novice="It fetches the copies from the other servers", standard="It gets the lost files back from the other servers", expert="Pulls replicas"), False)],
                               dict(novice="It is the same card, and it can't do anything else. The program above it does the work.", standard="The card has no such function. The software above sees the disk go and makes new copies.", expert="Pass-through only. The SDS layer re-replicates."))),
        beat(SIGNATURE_STEP_ID, "The same nothing, and now it is right", "The same nothing, and now it is right", ["view-c", "card-c", "disks-c", "server-2"], dict(
            novice="The card does nothing, exactly as in the second server. But here nothing is lost. The program at the top saw the disk go, because no clerk stood in between and kept it quiet. It knows what was on it, and the neighbors have it too. The card "
                   "hasn't become any better. What sits above it has changed, and now a card that keeps out of the way is just what is wanted.",
            standard="The card does as little as before, and now that is right. The software sees each disk itself, notices the loss at once and makes the missing copies again from the other servers. A controller in between would hide the disk and do the same work a second time.",
            expert="Same HBA, zero function, correct here: raw devices for the SDS layer, 32 TB safe. RAID below would be redundant."), whole=True, ms=38_000),
        beat("the-price", "What it costs", "The card itself dies", ["card-c", "disks-c", "server-2", "server-3"], dict(
            novice="This way has its price. Half of all the squares are copies, and it takes at least three servers. If the card dies, one server is dark until a new one is in. The new card has nothing to learn. If you have a single server, buy the clerk.",
            standard="The price is half of the space and three servers. A dead card darkens its server until it is exchanged, with nothing to restore afterwards. For a single server the RAID controller is the right card. Try the pairings under the map on the first page.",
            expert="50% capacity, 3 nodes, node outage on HBA loss. Single server: buy the PERC."), whole=True, ms=28_000),
    ],
)
