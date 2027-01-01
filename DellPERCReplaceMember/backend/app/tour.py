"""The tour: a warning, two ways to wait, and a copy made in good time."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "copied-while-it-still-lives"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through two days with a sick disk, to see what one can do with a warning.", standard="Seven stops in the 48 hours after a disk's warning.", expert="Replace Member against the rebuild window."),
    beats=[
        beat("a-team-of-four", "A team of four", "Four disks that cover for each other", ["array", "spare"], dict(
            novice="Four disks work as a team. If one dies, the other three can work out what was on it. A fifth stands ready on the right. That is called a spare.",
            standard="Four disks in RAID 5, where one may die, and a hot spare on the right.", expert="RAID 5, 3+1, hot spare."), ms=18_000),
        beat("the-warning", "Disk 4 says that it will fail", "Disk 4 says that it will fail", ["array", "controller"], dict(
            novice="Disk 4 has noticed that it is making mistakes, and says so. It still runs, and everything on it can still be read. In this story it has ten hours left.",
            standard="Disk 4 reports a predicted failure. It still runs, and in this story it will for ten more hours.", expert="SMART trip on drive 4, 10 h to live."), whole=True, ms=18_000),
        beat("waited", "Nobody did anything", "Wait, and work it out later", ["array", "controller", "spare", "hours"], dict(
            novice="We waited, and the disk died. Now three disks are read from end to end to work out what the fourth held. Look at the strip at the bottom. In the orange hours a second dead disk would be the end of everything.",
            standard="After ten hours the disk died. The three others are read in full, and for twelve hours, in orange, no second disk may fail.", expert="Rebuild: 12 TB, 12 h degraded."), whole=True, ms=24_000),
        beat("no-spare", "And without a spare it is worse", "The same, with no spare in the server", ["new-disk", "hours"], dict(
            novice="Without a spare one has to wait for a new disk first. Now 36 hours are orange. And yet disk 4 had warned us in good time.",
            standard="Without a spare there are 36 hours without protection, though the warning came ten hours before.", expert="No spare: 36 h degraded."), whole=True, ms=24_000,
             question=question(L, dict(novice="The card could also copy the sick disk right away, while it still runs. What is the best thing about that?",
                                       standard="Why would the card copy a disk that still works, and not wait until it is dead?", expert="Main benefit of copying at the predictive failure?"),
                               [(dict(novice="The old disk is still under warranty and has to be sent back full", standard="Because of the warranty", expert="RMA terms"), False),
                                (dict(novice="No disk is ever missing, so the data keeps its protection the whole time", standard="Because the array keeps its protection that way", expert="No degraded window"), True),
                                (dict(novice="A sick disk runs faster than a healthy one", standard="Because the disk is still fast", expert="Source throughput"), False)],
                               dict(novice="While the old disk runs, the team is complete. The new one takes its place only when it is finished.",
                                    standard="The old disk stays in the array until the copy is complete, so there is never one too few.", expert="Source fails only after completion."))),
        beat(SIGNATURE_STEP_ID, "Copied while it still runs", "Copy it while it still runs", ["disk-4", "spare", "controller", "hours"], dict(
            novice="Here the card didn't wait. It read disk 4 while the disk still knew everything, and wrote it to the spare. One thin task of five hours, in yellow. Look along the strip: there is no orange in it. The old disk was called dead "
                   "only after the spare had it all. It is like asking a cook for the recipes while the cook still works here, and not guessing them later from the taste.",
            standard="The card copied disk 4 to the spare while it still ran: 4 TB from one disk in five hours, and not 12 TB from three. The strip has no orange hour, because disk 4 was marked as failed only when the spare was complete.",
            expert="4 TB single-source copy, 5 h, source failed on completion, 0 h degraded."), whole=True, ms=36_000),
        beat("dead-at-sixty", "When the disk doesn't last", "It dies before the copy is done", ["disk-4", "spare", "hours"], dict(
            novice="Sometimes the disk dies in the middle of it. Then the card has to work everything out after all, and the twelve orange hours are back. The copy is a race against the disk, and nobody knows how long it will run.",
            standard="If the disk dies after three of the five hours, the rebuild follows after all, with twelve hours without protection. Nobody knows beforehand how long a disk lasts after its warning.",
            expert="Source lost at 60%: back to 12 h degraded."), whole=True, ms=24_000),
        beat("spare-again", "The spare is free again", "A new disk, and the spare is free again", ["spare", "new-disk", "controller"], dict(
            novice="At the end a new disk takes the old one's place, and the card copies everything back. Now the spare is waiting again. Try below the map on the first page how long the disk has to live so that it pays.",
            standard="A new disk in the old slot is filled from the spare, and the spare waits again. Under the map on the first page you can set the disk's remaining life yourself.",
            expert="Copy-back, spare reverted. Try the break-even in the planner."), whole=True, ms=20_000),
    ],
)
