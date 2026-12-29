"""The SRDF/A tour: up to the parcel that is thrown away although it is newer."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "half-a-parcel-in-the-bin"
_FIRE, _BIN, _OPEN = "The first building burns", "The part that came is thrown away", "The far building opens"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the road between two buildings of a bank, to see why the far one throws good bookings away.",
            standard="Seven stops between two storage arrays 2,000 km apart, up to the moment the first one is lost.", expert="SRDF/A: set-atomic apply under loss of R1."),
    beats=[
        beat("two-buildings", "Two buildings, one set of books", "Two buildings, one set of books", ["bookings", "book"], dict(
            novice="On the left a bank takes bookings, a hundred every second. On the right, two thousand kilometers away, is a copy of its books. The question is how the "
                   "bookings get across, and what is missing if the left side burns down.",
            standard="A bank's array on the left, its copy 2,000 km away on the right. One small square is one second, or 100 bookings.",
            expert="R1 left, R2 right, 2,000 km."), ms=20_000),
        beat("no-time-to-wait", "Too far away to wait for", "Too far away to wait for", ["bookings", "waiting-mode", "book"], dict(
            novice="The blue way is the careful one: each booking waits until the far building has answered. Over this distance even light takes a fiftieth of a "
                   "second. For one booking that is nothing. For a program that makes thousands of them one after the other, it is far too long.",
            standard="In blue, the mode that waits for the far side at every write. Over 2,000 km that is at least 20 milliseconds each time. Dell means it for sites less "
                     "than 200 km apart.",
            expert="SRDF/S would add ≥ 20 ms per write."), whole=True, ms=20_000),
        beat("a-set-goes-in", "A parcel every fifteen seconds", "It is all there, and goes into the book", ["open-set", "road", "gate", "book"], dict(
            novice="So bookings are collected for fifteen seconds and sent together. The first box has just arrived. All of it is there, so it is entered in the "
                   "far book, the green squares. The next one has left.",
            standard="Bookings are collected for 15 seconds and sent as a set. The first has arrived whole and is in the far book, in green. The second is on the road.",
            expert="Set 1 applied, set 2 in transmit, set 3 capturing."), whole=True, ms=20_000),
        beat("always-behind", "Always a little old", "The far book is always a little old", ["book", "age"], dict(
            novice="The far book is always behind, by fifteen to thirty seconds. That is the price of not waiting, and on a normal day it doesn't matter to anyone.",
            standard="The far copy runs one to two cycles behind, 15 to 30 seconds. That is the cost of the distance.", expert="Lag between one and two cycles."),
             whole=True, ms=18_000),
        beat("the-fire", "Fire, with a parcel on the road", _FIRE, ["road", "gate", "book"], dict(
            novice="At second fifty the first building burns down. One box was on the road. A third of it lies at the far building, five hundred bookings, all "
                   "genuine and newer than anything in the book. The rest will never come.",
            standard="The first site is lost at second 50 in the middle of a transfer. 500 of the set's 1,500 bookings have arrived, and they are newer than the book.",
            expert="R1 lost mid-transmit: 500 of 1,500 received."), whole=True, ms=28_000,
             question=question(L, dict(novice="What should the far building do with the part of the box that has arrived?",
                                       standard="Only a part of the set has arrived. What does the far array do with it?", expert="Partial receive set at R2: what happens to it?"),
                               [(dict(novice="Enter it in the book, because it is newer and the bookings are real", standard="Apply it, because it is newer", expert="Apply it"), False),
                                (dict(novice="Throw it away and stay with the last complete box", standard="Discard it", expert="Discard"), True),
                                (dict(novice="Keep it aside until the rest of the box comes", standard="Hold it until the rest arrives", expert="Hold for R1"), False)],
                               dict(novice="A payment is two entries: money leaves one account and reaches another. In a part of a box there may be one without the other.",
                                    standard="A part of a set can hold one side of a payment without the other. Only a complete set is known to be right.",
                                    expert="A partial set breaks dependent-write order."))),
        beat(SIGNATURE_STEP_ID, "In the bin, although it is newer", _BIN, ["gate", "bin", "book"], dict(
            novice="The five hundred go into the bin. Imagine that one of them says a hundred dollars came in, and that the line saying where they came from is in the part "
                   "that burned. With it, the book would be newer and wrong, and nobody would know where. So the far building stays with the last whole box. "
                   "Its book is twenty seconds old, and every sum in it is right.",
            standard="The partial set is discarded. Had it been applied, money might stand in two accounts at once, and nobody could say in which. The "
                     "far book stays at its last complete set: twenty seconds old and consistent.",
            expert="Partial set to the bin. R2 stands at set 2, 20 s behind, dependent-write consistent."), whole=True, ms=36_000),
        beat("two-thousand-receipts", "What it costs", _OPEN, ["lost", "age", "bin"], dict(
            novice="Two thousand people hold a receipt for something the bank has forgotten. That is what the distance costs. It can be up to thirty seconds' worth, "
                   "and more if the line is too thin. Somebody has to find those people, and no storage system can do that.",
            standard="2,000 confirmed bookings are gone, twenty seconds' worth. With a line that keeps up it is never more than two cycles. With one that doesn't, it grows. "
                     "Try that under the map on the first page.",
            expert="Loss: 2,000 writes, 20 s. Bounded by two cycles only while the link keeps pace."), whole=True, ms=26_000),
    ],
)
