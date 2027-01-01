"""The Repository Manager's tour: what goes into the suitcase, and the two ways in which it goes wrong."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "only-what-fits"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk from Dell's shelf to a hall with a thick door, to find out what somebody has to carry in and why it is so little.",
            standard="Six stops from Dell's catalog to a hall without a cable: what is packed, who was forgotten, and what a Monday does.", expert="DRM: from enterprise catalog to air-gapped fleet."),
    beats=[
        beat("closed-hall", "A hall without a cable", "A hall with no line to the outside", ["hall", "servers", "door"], dict(
            novice="On the right is a hall with forty servers. No cable leads out of it, so nobody can break in from afar. The servers still need repairs from time to time, and "
                   "those have to come through the door in somebody's hand.",
            standard="Forty servers that have no line to the internet, on purpose. Every update they get is carried in.", expert="Air-gapped hall, 40 nodes."), ms=20_000),
        beat("dells-shelf", "Dell's shelf", "Dell's shelf, renewed every Monday", ["shelf", "calendar"], dict(
            novice="On the left is everything Dell offers for its servers. One small square is ten packages, and there are four hundred squares. Below it is a calendar. On every "
                   "Monday, part of the shelf is replaced.",
            standard="Dell's catalog, ten packages to a square, 4,000 in this story. It is renewed on Mondays.", expert="Enterprise catalog, 4,000 DUPs assumed, weekly refresh."), whole=True, ms=20_000),
        beat("everything", "To be safe, take it all", "Take the whole shelf, to be safe", ["shelf", "suitcase"], dict(
            novice="The simplest thing is to copy the whole shelf. Then nothing can be missing. But it is a truckload, and somebody in the hall would have to look through four "
                   "thousand packages. So the program is now given a list of the forty servers.",
            standard="Copying all 4,000 packages misses nothing and leaves the sorting to somebody in the hall. Next, the program gets an inventory of the 40 servers.",
            expert="Full mirror: complete, unsorted. Inventory comes next."), whole=True, ms=24_000,
             question=question(L, dict(novice="The program now holds the list of forty servers against the shelf. What does it put into the suitcase?",
                                       standard="With the list of 40 servers in hand, what does the program pack?", expert="Repository scope from a 40-node inventory?"),
                               [(dict(novice="Everything Dell has replaced in the last few weeks, because old things are of no use", standard="Everything that is new on the shelf", expert="All recent DUPs"), False),
                                (dict(novice="Only what fits one of these servers and is newer than what it already has", standard="What fits these servers and is newer than what they have",
                                      expert="Applicable and newer only"), True),
                                (dict(novice="Everything for the kinds of server on the list, whether they have it already or not", standard="Everything for these models, installed or not", expert="All DUPs per model"), False)],
                               dict(novice="It knows what is inside each server and how old it is, so it can leave out all the rest.",
                                    standard="The inventory says what is installed and in which version, so anything that doesn't fit or isn't newer stays on the shelf.",
                                    expert="Inventory carries versions, so only newer applicable DUPs are chosen."))),
        beat(SIGNATURE_STEP_ID, "Only what fits", "Hold the list against the shelf", ["shelf", "list", "suitcase"], dict(
            novice="Look at the shelf. Six yellow squares go into the suitcase, and all the blue ones stay. That is sixty packages out of four thousand. Each of them fits a server "
                   "in the hall and is newer than what that server has. One person can carry this, and nobody in the hall has to sort anything. The whole art is in the list.",
            standard="Of 4,000 packages, 60 fit one of the 40 servers and are newer than what is installed. The other 3,940 stay where they are. A list held against a "
                     "shelf has replaced a truck, and it all rests on the list being right.",
            expert="60 of 4,000 DUPs applicable. The rest is excluded by inventory, which makes the inventory the single point of trust."), whole=True, ms=36_000),
        beat("forgotten", "Somebody was not on the list", "A new kind of server is not on the list", ["list", "servers", "shelf"], dict(
            novice="Four servers in the hall are orange. They came last week, and nobody wrote them down. The program packed nothing for them and gave no warning, because it had "
                   "never heard of them. The list has to be put right first.",
            standard="Four new servers are missing from the list, and with them eight packages. The program can't warn about a server it has never heard of.",
            expert="Inventory drift: 4 nodes, 8 DUPs, silent."), whole=True, ms=24_000),
        beat("one-monday", "And then came a Monday", "A Monday lies between packing and use", ["calendar", "suitcase", "door", "servers"], dict(
            novice="The list is right now, and the suitcase waits nearly a week for the door. In that time a Monday goes by. Three packages are out of date when they arrive. "
                   "Pack on the morning of the visit if you can. If your servers have a line to the internet, you don't need a suitcase at all.",
            standard="Packed on Thursday, carried in on Wednesday of the next week, and Dell renewed the shelf on the Monday between. 3 of 68 are out of date. Pack late. And if your "
                     "servers can reach the internet, let OpenManage Enterprise fetch updates and skip the suitcase.",
            expert="One refresh between export and install: 3 of 68 superseded. Export late, or stay online with OME."), whole=True, ms=28_000),
    ],
)
