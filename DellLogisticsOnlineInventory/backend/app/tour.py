"""The tour: up to the year in which the van drives to the cupboard, and the two ways it goes wrong."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-van-drives-to-the-cupboard"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past a cupboard of spare parts, to see who does the waiting when something breaks.",
            standard="Seven stops: a year without a shelf, a year with one, and the two ways in which a shelf grows old.", expert="LOIS: lead time, scan discipline, stale assortment."),
    beats=[
        beat("a-part-breaks", "A server is down", "A part breaks, and the next one is far away", ["servers", "van"], dict(
            novice="On the left is a room of servers. One of them has a broken part. The person who can mend it is standing there with a screwdriver. The new part is in a van, hours away.",
            standard="The server room is on the left, Dell's own parts store at the lower right. One server is down, and the part for it has to come by van.",
            expert="Baseline break-fix: the part is the critical path."), ms=20_000),
        beat("one-link", "The cupboard and its list", "A cupboard, a list and one link", ["cupboard", "scanner", "screen"], dict(
            novice="Now a cupboard with twenty compartments goes up beside the servers. A web page shows the same twenty. Only the scanner joins the two. The page knows what was scanned and nothing else.",
            standard="Spares on site, listed on Dell's web page. The two are joined by a hand scanner, and by nothing else.", expert="Physical stock, book stock, one scan between them."), whole=True, ms=24_000),
        beat("twenty-times-a-year", "A year without the cupboard", "A year without the cupboard", ["faults", "hours", "van"], dict(
            novice="First, a year before the cupboard came. Something breaks twenty times. Four hours of waiting and one hour of work, each time. The bar at the bottom is full: a hundred hours.",
            standard="Before the cupboard came: twenty faults, five hours each. The strip at the bottom shows the faults, and the bar beside it the 100 hours.", expert="20 × 5 h = 100 h."), whole=True, ms=20_000,
             question=question(L, dict(novice="Now with the cupboard. A power supply breaks at night, and there is a spare on the shelf. Somebody scans it and puts it in. Who is waiting for Dell's van now?",
                                       standard="The spare was on the shelf and has been fitted. Who waits for the van?", expert="Spare fitted from stock. What is waiting on delivery?"),
                               [(dict(novice="The server, because Dell has to bring the part anyway", standard="The server", expert="The host"), False),
                                (dict(novice="The empty compartment in the cupboard", standard="The empty compartment", expert="The depot slot"), True),
                                (dict(novice="Nobody, because no van is needed any more", standard="Nobody, since no van comes", expert="Nothing"), False)],
                               dict(novice="The van still comes, and it takes as long as before. It brings the next spare for the cupboard, and the server has been running for hours.",
                                    standard="A delivery is still needed, and it is no faster. It refills the shelf after the repair is done.", expert="Same lead time, moved behind the repair."))),
        beat(SIGNATURE_STEP_ID, "The van drives to the cupboard", "A year with it: the van drives to the cupboard", ["cupboard", "van", "servers"], dict(
            novice="Follow the arrows. A part goes from the cupboard to the server. The scan goes to the list, the list tells Dell, and the van sets off. It ends at the cupboard. Nothing travels faster "
                   "than before. What changed is who waits. Fifteen of the twenty faults go this way, and the year costs forty hours and not a hundred.",
            standard="The part leaves the shelf, the scan sets off a new one, and the van brings it to the cupboard. The delivery is as slow as ever, and no server waits for it. With 15 of the 20 "
                     "faults mended this way the year falls from 100 hours to 40.",
            expert="Scan-out, auto-dispatch, restock. Lead time unchanged, off the critical path: 100 h to 40 h."), whole=True, ms=38_000),
        beat("the-forgotten-scan", "A gap nobody knows of", "A year in a hurry", ["cupboard", "scanner", "screen"], dict(
            novice="Compare the two grids at the top. On the web page all twenty parts are there. In the cupboard four compartments are empty, because somebody was in a hurry. When will Dell send new ones? "
                   "Not until a person opens an empty compartment and notices.",
            standard="Four parts left without a scan. The list shows 20, the shelf holds 16, and nothing is on its way. Each gap is found by the next person who needs the part.",
            expert="Book 20, physical 16, no replenishment pending."), whole=True, ms=28_000),
        beat("full-and-useless", "Full, and of little use", "The servers changed, the cupboard didn't", ["servers", "cupboard", "hours"], dict(
            novice="This cupboard is full and its list is correct. But fifteen of every twenty servers are new, and the parts in orange are for the old ones. The year is back at eighty-four hours.",
            standard="Nothing is missing here. The servers were replaced and the stock wasn't, so 15 of the 20 parts fit nothing, and the year costs 84 hours.",
            expert="Assortment drift: 100% fill, 20% hit rate, 84 h."), whole=True, ms=24_000),
        beat("make-the-list-again", "The price is attention", "The list is made again", ["cupboard", "screen", "servers"], dict(
            novice="With a new list the cupboard is worth its place again. The service takes the waiting off the servers. In return it wants a scan each time and a new list whenever the servers change.",
            standard="A list made for today's servers brings the year to 36 hours. A site with many alike servers gets that cheaply. A room of eight different ones is better off with a repair contract.",
            expert="Reset assortment: 36 h. Pays with homogeneous fleets, not with eight one-offs."), whole=True, ms=26_000),
    ],
)
