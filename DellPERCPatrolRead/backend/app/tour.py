"""The tour: bad spots in the dust, a dead disk, and a walk that comes in good time."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "found-while-everyone-is-well"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along eight disks, to see why somebody reads what nobody has asked for.", standard="Seven stops at an array of eight disks, with a bad spot every three months and one dead disk.",
            expert="Patrol Read against latent errors on RAID 5."),
    beats=[
        beat("eight-shelves", "Eight shelves full of dust", "Eight disks, and most of it is never read", ["array"], dict(
            novice="These are eight hard disks, drawn as shelves. The yellow places at the top are used every day. All the dark ones below haven't been read by anybody for years.",
            standard="Eight hard disks as shelves. The yellow cells are in daily use, and the dark ones haven't been read in years.", expert="8 HDDs, mostly cold data."), ms=18_000),
        beat("a-row-is-a-team", "A row is a team", "Cells at the same height belong together", ["array", "controller", "spare-disk"], dict(
            novice="The eight cells at the same height belong together. Any seven of them know what the eighth said. So one disk may die, and a spare disk is filled in its place. But it takes all seven.",
            standard="Any seven cells of a row can work out the eighth. So one disk may die, if the other seven can be read in every row.", expert="RAID 5, one parity per stripe."), whole=True, ms=20_000),
        beat("nobody-knows", "Twelve bad spots, and all is quiet", "Three years in which nobody looks", ["array", "oldest"], dict(
            novice="Three years later twelve places have gone bad. We see them in blue. In the story nobody does, for nobody has tried to read them. The oldest has been there for almost three years.",
            standard="Twelve spots have gone bad, in blue, all in places that nobody reads. No error, no light.", expert="12 latent errors, undetected."), whole=True, ms=20_000),
        beat("the-worst-day", "Found on the worst day", "One disk dies, and every row is needed", ["array", "spare-disk", "lost"], dict(
            novice="Now disk 5 dies, and the other seven are read to the last corner. Twelve rows can't be worked out, because two of their cells are missing. Twelve places are lost, in orange. A day before, every one of them could "
                   "have been mended.",
            standard="Disk 5 dies, and the rebuild meets the twelve spots. In those rows two parts are missing, so all twelve are lost. The day before, each could have been mended.", expert="Rebuild meets 12 latent errors: 12 punctures."),
             whole=True, ms=30_000,
             question=question(L, dict(novice="On another server the controller reads all eight disks through every week, though everything works. What is that good for?",
                                       standard="Why would a controller read all eight disks through every week, though everything works?", expert="Why scan a healthy array weekly?"),
                               [(dict(novice="It keeps the disks in motion, so that they stay fast", standard="To keep the disks fast", expert="Performance"), False),
                                (dict(novice="It finds bad places while the other disks can still mend them", standard="To find bad spots while the others can still mend them", expert="Repair latent errors while redundant"), True),
                                (dict(novice="It spreads the work, so that all disks wear out equally", standard="To spread the wear", expert="Wear levelling"), False)],
                               dict(novice="A bad place can only be mended while the other seven are there. So it has to be found before one dies.", standard="A spot can be mended only while the rest of its row is there. So it has to be found in good time.",
                                    expert="Repair needs intact redundancy."))),
        beat(SIGNATURE_STEP_ID, "Found while everyone is well", "The same three years, with a walk every week", ["controller", "array", "walk"], dict(
            novice="Here are the same three years with a walk every seven days. The controller goes from shelf to shelf, down to the floor. When it finds a bad place, the other seven say what stood there, and it is written again. Eleven "
                   "places are green. None of this was urgent, and nobody noticed anything. That is the point of it: the same place that is lost on the night a disk dies costs almost nothing on an ordinary Sunday.",
            standard="With a walk every seven days, eleven of the twelve spots were found and mended while all eight disks were well. The mending is the same small job on any day but one. After a disk has died it can't be done at all.",
            expert="11 of 12 repaired from parity with the array optimal. Detection moved ahead of the failure."), whole=True, ms=38_000),
        beat("one-and-not-twelve", "One, and not twelve", "The same dead disk, and one spot lost", ["array", "spare-disk", "lost"], dict(
            novice="Again disk 5 dies. This time one place is lost and not twelve. It went bad two days ago, after the last walk. A walk once a week can't know about that.",
            standard="The same dead disk now costs one spot and not twelve. It had gone bad since the last walk.", expert="1 puncture: exposure is one interval."), whole=True, ms=22_000),
        beat("the-last-one", "What the last one costs", "The last one takes another disk", ["array", "controller"], dict(
            novice="The last one can be saved only by a second helper in each row, which costs the room of one more disk. So leave the walk switched on, take RAID 6 if the data matters, and keep a backup. If your server has only SSDs, "
                   "the walk is off as delivered, and you needn't pay for it.",
            standard="RAID 6 saves the last spot for the room of one more disk. Leave the walk on, and keep a backup. On SSDs it is off as delivered, so it's no reason to buy anything.", expert="RAID 6 closes the interval. Irrelevant on SSD."),
             whole=True, ms=26_000),
    ],
)
