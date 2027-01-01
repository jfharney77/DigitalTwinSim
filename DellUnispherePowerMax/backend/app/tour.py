"""Unisphere's tour: up to the step where somebody has to wait, and the night on which somebody still does."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "somebody-has-to-wait"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a full storage machine, to find out how it keeps a promise to one program without working any harder.",
            standard="Seven stops through ranks on a PowerMax: a full array, who is made to wait, and who waits for no reason.", expert="PowerMax service levels under contention, and the floor."),
    beats=[
        beat("three-streams", "Three kinds of work, one machine", "One machine for three kinds of work", ["bookings", "shop", "archive"], dict(
            novice="These are three kinds of work in a bank. The bookings are yellow, the web shop is blue, and the old mail is green. All of them run down into one storage "
                   "machine at the bottom.",
            standard="Three groups of volumes on one PowerMax: bookings, web shop and old mail. At the top right is Unisphere, the page on which they are managed.",
            expert="Three SGs, one PowerMax, Unisphere at the right."), ms=20_000),
        beat("four-hundred-squares", "Four hundred squares", "The array can do so much and no more", ["array"], dict(
            novice="This field is all the machine can do in a second. It has 400 squares, a thousand requests in each. A square that one kind of work takes is gone for the "
                   "others.",
            standard="The array's ceiling, drawn as 400 squares of a thousand requests a second. The figure is made up. That there is a ceiling is not.",
            expert="400k IOPS ceiling, 1k per cell."), whole=True, ms=18_000),
        beat("quiet-morning", "A quiet morning", "A quiet morning", ["array", "needle"], dict(
            novice="On a quiet morning everyone gets what they ask for, and a third of the squares are empty. The box at the right shows how long the bookings wait. It is less "
                   "than half of a thousandth of a second.",
            standard="260 of 400 in use, and the bookings wait 0.4 ms. Nobody needs a rank today.", expert="260k used, 0.4 ms, no contention."), whole=True, ms=18_000),
        beat("the-copy", "Somebody copies last year's mail", "A big copy starts, and nobody has a rank", ["archive", "bookings", "array", "needle"], dict(
            novice="Now somebody copies the old mail, and the green squares take over. Everyone gets less, the bookings too. The box at the right has turned orange, because "
                   "people at the counter are waiting. The machine is full, and it can't go any faster.",
            standard="The archive's copy fills the array. Each group gets three quarters of what it asks, and the bookings now wait 1.2 ms. Next, the three groups are given "
                     "their ranks in Unisphere.",
            expert="Array saturated, all at 75%, OLTP 1.2 ms. SLs are set next."), whole=True, ms=26_000,
             question=question(L, dict(novice="The bookings are given the highest rank, Diamond. How does the full machine make them quick again?",
                                       standard="The array is full and the bookings become Diamond. What makes them quick again?", expert="Saturated array, SG set to Diamond: mechanism?"),
                               [(dict(novice="It works harder for Diamond than it did before", standard="The array works harder for Diamond", expert="More array resources"), False),
                                (dict(novice="It makes the lower ranks wait before each of their requests", standard="It lays a pause on the requests of the lower ranks",
                                      expert="Latency injected into lower SLs"), True),
                                (dict(novice="It moves the bookings to a faster part of the machine", standard="It moves the bookings to faster drives", expert="Data promotion to a faster tier"), False)],
                               dict(novice="A full machine has nothing left to add. All it can do is make somebody else wait.",
                                    standard="All 400 squares are taken. The only way to give some back is to slow down whoever has them.", expert="Zero headroom, so lower SLs are throttled."))),
        beat(SIGNATURE_STEP_ID, "Somebody has to wait", "The same copy, with ranks", ["bookings", "gate-bronze", "needle", "archive"], dict(
            novice="Look at the orange gate. Every green request now has to stand there for about twelve thousandths of a second. So the green work shrinks, squares come "
                   "free, and the yellow ones move back in. The machine does as much as before, and not one square more. The bookings are quick again because the old mail waits.",
            standard="The array still does 400, no more than before. A pause of about 12 ms on every Bronze request has cut the archive from 333 to 200, and the bookings have "
                     "their 120 back at 0.6 ms. Diamond's promise is kept by somebody else's waiting.",
            expert="Still 400k total. Bronze delayed to ~12 ms, 333k to 200k; Diamond whole at 0.6 ms. The SL is paid for by the SG below."), whole=True, ms=36_000),
        beat("payday", "The pause grows, up to a point", "Payday, and the pause grows", ["bookings", "gate-bronze", "array"], dict(
            novice="On payday the yellow work doubles, and the gate for the green gets longer again. There is an end to that. The pause for Bronze never grows past "
                   "about thirty-six thousandths of a second. If that isn't enough, the bookings get slow after all, and the bank needs a bigger machine.",
            standard="The bookings double to 240 and stay at 0.6 ms. Bronze is at about 30 ms, close to the longest pause of about 36. Past that point ranks have nothing left "
                     "to take.",
            expert="Diamond 240k, Bronze ~30 ms of a ~36 ms maximum. Beyond it, undersized."), whole=True, ms=24_000),
        beat("idle-and-waiting", "Waiting for nobody", "At night, and Bronze still waits", ["gate-bronze", "array", "archive"], dict(
            novice="At night the machine is almost empty. The old mail asks for something, and still it waits at the gate for about seven thousandths of a second. The lowest "
                   "ranks are never answered faster than that. For someone who sells storage at three prices that makes sense. For everybody else it is time thrown away.",
            standard="78% of the array is idle, and Bronze is still answered after 7.2 ms, because that is its floor. If nobody in your firm pays by rank, think twice before "
                     "you call anything Bronze. Try your own loads under the map on the first page.",
            expert="78% idle, Bronze pinned at 7.2 ms. Good for chargeback, pure cost otherwise."), whole=True, ms=28_000),
    ],
)
