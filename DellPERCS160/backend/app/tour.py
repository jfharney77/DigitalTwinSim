"""The PERC S160's tour: two power cuts, and what the program believes after each."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "never-believes-more-than-is-true"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a server that keeps everything twice, with the plug pulled two times.",
            standard="Seven stops through a mirror made by a program, with two power cuts on the way.", expert="PERC S160: write-through against write-back on volatile cache."),
    beats=[
        beat("everything-twice", "Everything twice", "Two drives with the same content", ["program", "processor", "drive-1", "drive-2"], dict(
            novice="A program on the left saves data. On the right are two drives, and each thing is written to both. If one drive breaks, nothing is gone.",
            standard="Every write goes to two drives, so that either one can fail. The cells show the last hundred of a thousand writes.", expert="RAID 1, last 100 writes drawn."), ms=20_000),
        beat("no-card", "The card that isn't there", "A program where a card would sit", ["card-slot", "processor", "new-writes", "real-card"], dict(
            novice="Usually a card does this work. Here its place is empty, and the server's own processor does it with a program. The program borrows some of the server's memory, which "
                   "is empty after every power cut.",
            standard="In place of a card, a program on the server's processor does the copying. Its memory is a corner of the server's, and that forgets without power.",
            expert="Host CPU and volatile host DRAM in place of a controller."), whole=True, ms=22_000),
        beat("the-word-done", "The word \"done\"", "As delivered, \"done\" comes after the drives", ["program", "done-rule", "drive-1", "drive-2"], dict(
            novice="After each write the program waits for the word \"done\". Then it ticks the write off and forgets it. As delivered, the S160 says the word when both drives have the write. Now the last "
                   "four writes are on their way, and the power goes off.",
            standard="The program ticks a write off when it hears \"done\". As delivered, that comes when both drives have it. In a moment the power will fail, with the last four of a thousand writes "
                     "on their way.",
            expert="Write-through acks. Next: power loss with four in flight."), whole=True, ms=28_000,
             question=question(L, dict(novice="The power fails while the last 4 of 1,000 writes are on their way to the drives. How many does the program believe to be saved?",
                                       standard="The power fails with the last 4 of 1,000 writes on their way. How many does the program believe to be done?", expert="Power cut, 4 of 1,000 in flight: how many acked?"),
                               [(dict(novice="All 1,000, because it has sent them all", standard="1,000, because it sent them all", expert="1,000"), False),
                                (dict(novice="996, because nobody told it that the last four are done", standard="996, it has heard \"done\" for no more", expert="996"), True),
                                (dict(novice="None, because the drives no longer match each other", standard="None, since the drives differ", expert="0, mirror inconsistent"), False)],
                               dict(novice="It only believes what it was told, and it was told \"done\" for 996.", standard="\"Done\" is said after the drives, so the last four were never called done.",
                                    expert="Write-through: in-flight writes are unacked."))),
        beat(SIGNATURE_STEP_ID, "It never believes more than is true", "The power fails", ["program", "drive-1", "drive-2"], dict(
            novice="Four writes made it to the first drive only. They are the blue cells. That sounds bad, but the program never heard \"done\" for them. It believes in 996 writes, and 996 lie safely on both "
                   "drives. When the power is back, it can send the last four again. A controller that can't remember has to be honest, and this one is.",
            standard="Four writes lie on one drive only, in blue, and none of them was called done. The program believes in 996 writes, and 996 are there twice. Because the S160 has no memory it can trust, "
                     "it says nothing until the drives have the write.",
            expert="996 acked, 996 mirrored, four unacked on one member. Volatile cache, so no early ack."), whole=True, ms=38_000),
        beat("someone-must-check", "Someone has to start the check", "A check makes both halves equal", ["check", "drive-1", "drive-2"], dict(
            novice="The two drives now differ in four places. A check puts that right, but it doesn't start by itself. Someone has to think of it.",
            standard="The drives differ in four places until someone starts the check. Nothing on the server shows that it is needed.", expert="Consistency check is admin-initiated."), whole=True, ms=18_000),
        beat("believes-too-much", "Now it believes too much", "The power fails again", ["program", "new-writes", "drive-1", "drive-2"], dict(
            novice="Here someone has told the S160 to say \"done\" early, for speed. The power fails again. Fifty writes were only in memory, and they are gone. The program ticked them off long ago, so nobody "
                   "will send them again.",
            standard="With \"done\" said early, 50 writes lay only in memory when the power failed. The program believes in 1,000, and the drives have 950.", expert="Write-back: 50 acked writes lost."), whole=True, ms=24_000),
        beat("buy-a-battery-or-a-card", "What the speed costs", "The same cut with a battery supply", ["battery-supply", "new-writes", "real-card"], dict(
            novice="With a battery supply for the whole server the fifty would have arrived. So speed is to be had, for the price of a battery. If you need it every day, compare that with the price of a real "
                   "card. If you don't, leave the setting alone.",
            standard="A battery supply saves the 50, and Dell recommends one for this setting. If you need the speed all day, price a real card as well. If you don't, leave the setting as it came.",
            expert="UPS for write-back, or a PERC with protected cache. Otherwise keep write-through."), whole=True, ms=24_000),
    ],
)
