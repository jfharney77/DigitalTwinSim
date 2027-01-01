"""The PA110's tour: up to the hour in which its memory has filled, and on to the night in which that doesn't help."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-underneath"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a storage cluster that is too slow, and through the box without drives that is meant to help.",
            standard="Seven stops: a full cluster in the morning, a node with no drives, and the night that shows its limit.", expert="PA110: cache hits against drive-bound load."),
    beats=[
        beat("four-boxes", "Four boxes that act as one", "A row of boxes with drives", ["processors", "node-memory", "drives"], dict(
            novice="On the left are four boxes. Each has a processor, some memory and a stack of drives. Together they look like one very big disk to everybody in the office.",
            standard="Four ordinary nodes on the left, drawn in rows: processors, memory, drives. Together they are one file system.", expert="Four storage nodes, by layer."), ms=20_000),
        beat("two-kinds", "Asked for before, or not", "Two kinds of request", ["requests"], dict(
            novice="The bar at the top is one second of work, a thousand requests. Some are for a file that was opened a moment ago. Memory can answer those. The rest need a drive.",
            standard="One second of requests at the top. Those for files already opened can come from memory. The others need a drive.", expert="Hits and misses, 1,000 per second."),
             whole=True, ms=20_000),
        beat("a-full-morning", "Eight in the morning", "Eight in the morning", ["requests", "processors", "drives"], dict(
            novice="Everybody arrives at once. The four processors are full and four hundred requests wait, in orange. Look at the drives at the bottom: some of them have nothing to do.",
            standard="The processors are full, 400 requests wait, and the drives are at 83%. What is short is hands, not drives.", expert="CPU-bound; drives at 83%."), whole=True, ms=20_000),
        beat("the-new-box", "A box joins, and its memory is empty", "The PA110 joins, with nothing in its memory", ["pa-cpu", "shelf", "no-drives"], dict(
            novice="To the right of the four stands the PA110. It has a processor and a long shelf of memory. Below that, where the others have drives, there is nothing. The shelf is "
                   "still empty, so the box has to send for every file. Three hundred requests still wait.",
            standard="The PA110 brings a processor and memory, and no drives. Its memory is empty, so every file has to come from the other four. 300 requests still wait.",
            expert="Cold PA110: 300 still queued, drives now saturated."), whole=True, ms=26_000,
             question=question(L, dict(novice="Three hundred requests still wait. What has to happen before the new box can help more?",
                                       standard="300 requests still wait. What has to happen before the PA110 helps more?", expert="What clears the remaining 300?"),
                               [(dict(novice="Somebody has to put drives into it", standard="It needs drives of its own", expert="Add data drives"), False),
                                (dict(novice="People have to ask again for files it has already fetched", standard="People have to ask for the same files again", expert="Cache hits: repeated reads"), True),
                                (dict(novice="Nothing, it only has to be switched on for longer", standard="Nothing, it only needs time", expert="Uptime alone"), False)],
                               dict(novice="The box can only be quick with something that already lies in its memory. A file gets there when it is asked for the first time, and it pays off the second time.",
                                    standard="A file enters its memory on the first request and saves a drive from the second on. Time alone brings nothing if no request repeats.",
                                    expert="First read fills, repeats hit."))),
        beat(SIGNATURE_STEP_ID, "Nothing underneath, and nobody waits", "An hour later the shelf is full", ["pa-cpu", "shelf", "no-drives", "requests"], dict(
            novice="An hour later, half of the bar at the top is yellow. Those answers came from memory, most of them from the PA110's shelf, and no drive had to move for them. The blue half still comes "
                   "from the drives, and they can manage that. The orange is gone. Now look below the shelf: there is still nothing. The bar at the bottom shows as much room as before.",
            standard="Half of the requests are now answered from memory, 400 of them by the PA110. The drives keep the other 500 and have time to spare. The queue is gone, and not one drive was "
                     "bought. The room for files hasn't changed.",
            expert="Warm: 400 PA110 hits + 100 node hits, 500 from drives, no queue, no added capacity."), whole=True, ms=36_000),
        beat("at-night", "The same box at night", "At night every file is new", ["shelf", "drives", "requests"], dict(
            novice="At night every file is read once and never again. The shelf is full of things that nobody asks for. All the requests go to the drives, and four hundred wait, just as they did on "
                   "Monday morning.",
            standard="Nothing repeats at night, so the memory answers nothing. The drives set the pace, and 400 wait although the PA110 is there.", expert="No repeats, no gain: 400 queued."),
             whole=True, ms=24_000),
        beat("what-the-night-needs", "What the night needs", "A full node for the night", ["cpu-5", "drives-5", "room"], dict(
            novice="Only more drives help here. The box at the right end brings them, and with them room that the office didn't ask for. So the first question isn't which box is faster. It is how often "
                   "somebody asks for the same thing. The numbers here are made up. When Dell measured the older model with one kind of work, it came to about 13 percent.",
            standard="A full node brings drives, and room that has to be paid for as well. Before you choose, find out how many of your requests repeat. The numbers here are invented; Dell measured "
                     "about 13% with the older P100. Try your own share under the map on the first page.",
            expert="Miss-heavy load needs spindles or flash, not cache. Dell's P100 figure: +13% streaming read."), whole=True, ms=28_000),
    ],
)
