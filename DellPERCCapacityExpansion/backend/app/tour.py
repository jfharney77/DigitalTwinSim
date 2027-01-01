"""The capacity expansion's tour: up to the step on which every stripe is being carried."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import DISKS, simulate
from .leveling import L

SIGNATURE_STEP_ID = "every-stripe-is-carried"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a full server that gets one more disk, to see what has to happen before the disk is of any use.",
            standard="Seven stops from a full array of three disks to one of four, by way of everything on it.", expert="OCE on PERC: restripe, write-through, extend."),
    beats=[
        beat("rows-across-three", "Every row crosses three disks", "One file, spread over three disks", ["disk-1", "disk-2", "disk-3"], dict(
            novice="Three disks, drawn as towers of squares. Read them from left to right: two yellow squares are pieces of files, and the blue one is a sum that can replace either. Every row crosses all three disks. They are full.",
            standard="An array of three disks. Each stripe crosses all of them, two parts of files and one of protection.", expert="RAID 5, 2+1."), ms=22_000),
        beat("quick-because-of-memory", "Why saving is quick", "The card and its fast memory", ["people", "card"], dict(
            novice="People save through a card. It has a fast memory that takes the work at once and brings it to the disks later.",
            standard="The card confirms a write as soon as it is in its own memory. The disks follow.", expert="Write-back."), whole=True, ms=18_000),
        beat("an-empty-tower", "A new disk that changes nothing", "A fourth disk goes in", ["disk-4", "windows"], dict(
            novice="A fourth disk is pushed in. It is empty, and the room that Windows shows on the right is the same as before. No row reaches the new disk.",
            standard="The new disk is there and belongs to no stripe. Windows still sees 8 TB, all of them full.", expert="Raw +4 TB, usable +0."), whole=True, ms=20_000),
        beat("the-order", "The first thing is a loss", "The order is given", ["people", "card", "windows"], dict(
            novice="The order to use the disk is given. The first thing that happens is that the fast memory goes dark, and saving gets slow for everybody. The carrying hasn't begun.",
            standard="The expansion starts, and the card stops using its memory for writes. From now on they wait for the disks.", expert="Write-through from the first second."), whole=True, ms=26_000,
             question=question(L, dict(novice="8 TB of files lie on the three old disks, and the new one is empty. How much has to be moved before anybody gets more room?",
                                       standard="How much of the 8 TB has to be moved before the new disk gives any room?", expert="Data restriped before the added capacity is usable?"),
                               [(dict(novice="Nothing, new files simply go to the new disk", standard="Nothing, new files go to the new disk", expert="None: append to the new member"), False),
                                (dict(novice="A quarter, to fill the new disk evenly", standard="A quarter, 2 TB", expert="A quarter: rebalance only"), False),
                                (dict(novice="All of it, because every row has to cross four disks", standard="All 8 TB", expert="100%: every stripe changes width"), True)],
                               dict(novice="A row either crosses three disks or four. To make them all cross four, every one has to be picked up and laid down again.",
                                    standard="The stripes get wider, and that changes the place of every piece and the content of every sum.", expert="Changing 2+1 into 3+1 relocates all data and recomputes all parity."))),
        beat(SIGNATURE_STEP_ID, "Every stripe is carried", "Half of it is carried", [*DISKS, "card"], dict(
            novice="Forty hours have passed, and it is half done. At the top the rows cross four disks, with three yellow squares to each blue one. At the bottom they still cross three. The card is taking up the old rows one after the other and "
                   "laying them down again above. No file changes, and none stays where it was. Nobody has more room yet.",
            standard="Above, stripes over four disks. Below, stripes over three, waiting their turn. All 8 TB pass through the card, although not one file changes. Until the last stripe is down, the empty squares are out of reach.",
            expert="3+1 above the watermark, 2+1 below it. 8 TB moved to gain 4; nothing usable until 100%."), whole=True, ms=36_000),
        beat("done-and-still-full", "Done, and still full", "All of it is carried", ["windows", "clock", "fast-memory"], dict(
            novice="After 80 hours the card is finished and saving is quick again. But look on the right: Windows still says 8 TB, all of it full. Nothing is broken. It just hasn't been told.",
            standard="80 hours, and the array has 12 TB for files. The volume in Windows doesn't follow by itself.", expert="Virtual disk 12 TB, volume 8."), whole=True, ms=22_000),
        beat("one-click-more", "The gain, and what it cost", "Windows is told", [*DISKS, "windows"], dict(
            novice="Somebody lets the volume grow, and there are 4 TB free. The blue squares have not become more, so all of the new disk went to files. The price was three days of slow saving, in which a dead disk would have had to wait for "
                   "its repair. So begin with a backup that somebody has tried out, and before quiet days.",
            standard="4 TB won with no extra protection to pay. It cost 80 hours of slow writes, with the automatic repair on hold. Dell asks for a tested backup and a maintenance window, and this is why.",
            expert="+4 TB net. Cost: 80 h write-through with rebuilds deferred. Tested backup first."), whole=True, ms=28_000),
    ],
)
