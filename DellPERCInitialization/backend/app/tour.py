"""The tour: a wall of rows, a shut door, an open one, and what the open one hides."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "open-before-it-is-done"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk to eight new disks, to see what happens between the moment they open and the moment they are ready.", standard="Seven stops through the first week of a new array.",
            expert="Full against fast initialization, in first-week hours."),
    beats=[
        beat("a-wall-of-rows", "Eight disks, one wall", "Eight disks that act as one", ["array", "controller"], dict(
            novice="The wall in the middle is eight new disks standing side by side, one column for each. The card on the right joins them, so that the server sees one large disk.",
            standard="Eight new disks, drawn as columns, and the PERC controller that joins them into one array.", expert="8-drive RAID 5 VD and its PERC."), ms=20_000),
        beat("one-sum-each", "A sum in every row", "In every row one cell is a sum", ["one-row", "controller"], dict(
            novice="On the left is one row, drawn large. The blue cell holds a sum of the other seven. It lets the disks work out what a dead one held. On new disks the sums are wrong, and each has to be put right once.",
            standard="One row, drawn large: seven cells of data and one sum in blue. On new disks no sum agrees yet, so every row needs one visit from the controller.",
            expert="7+1 per stripe; raw parity is meaningless until one pass."), whole=True),
        beat("the-shut-door", "The careful way", "Shut until everything is done", ["door", "array", "week"], dict(
            novice="In the careful way the door stays shut while the worker goes down the rows. Look at the calendar below. The orange squares are 100 hours in which nobody could use the disks. After that everything is green.",
            standard="The full way: shut for 100 hours, orange in the calendar below, and finished from then on.", expert="Full init: 100 h offline, then consistent."), whole=True),
        beat("longer-than-a-week", "Longer than a week", "The same, at the slow end", ["week", "door"], dict(
            novice="With slow disks it takes 200 hours, and the week is orange to the last square. Hardly anybody would wait for that. So Dell's servers come with another way, which opens after a minute.",
            standard="At the slow end it takes 200 hours, longer than the week. So servers arrive with the fast way, which opens within a minute.", expert="200 h at 2 min/GB. Hence fast init as the factory default."), whole=True, ms=26_000,
             question=question(L, dict(novice="A new server opened its disks after a minute. On its second day somebody measures them, and they are slower than promised. What should be looked at first?",
                                       standard="A new server is measured on its second day and its disks are slower than promised. What is the first thing to look at?", expert="Day-2 benchmark is low. First check?"),
                               [(dict(novice="The network, because something between the desk and the server may be slow", standard="The network", expert="Network path"), False),
                                (dict(novice="Whether the disks are still being put in order", standard="Whether the array is still being made", expert="BGI still running"), True),
                                (dict(novice="The processor, because the server may have been bought too small", standard="The processor", expert="CPU headroom"), False)],
                               dict(novice="The disks opened before their rows were put right. That work is still going on and takes its share of the disks' time.",
                                    standard="The array opened before the pass over its rows was made. That pass runs in the background and takes its share of the disks.", expert="Fast init defers the parity pass to BGI, which competes with host I/O."))),
        beat(SIGNATURE_STEP_ID, "Open before it is done", "Open after a minute, finished on day seven", ["door", "array", "controller", "week"], dict(
            novice="The door is open, and there is not one orange square in the calendar. People go in and out. Now look at the wall. Only a third of it is green after two days. The worker is still going down the rows among everybody, and he needs until "
                   "the seventh day. Every yellow square below is an hour in which the disks worked and were slower than they will be. Nothing is broken, and nobody has been told.",
            standard="There is no orange in the calendar: the array was open from the first minute. But after two days only 32% of its rows agree. The pass goes on in the background until hour 150, and for all those yellow hours the array is slower than it "
                     "will be.",
            expert="Online from minute one, 32% consistent at 48 h, BGI until hour 150. Yellow hours are degraded hours."), whole=True, ms=36_000),
        beat("more-for-the-worker", "Make it shorter", "Give the worker more of the time", ["controller", "speed", "week"], dict(
            novice="The worker can be given more of the disks' time. Then he is finished after two days and not seven, and the people wait longer in those two days. The new setting counts only after a new start.",
            standard="A higher rate shortens the work to 45 hours at the best pace anyone reported. It is taken from the people using the array, and it counts only from the next run.", expert="BGI at 90%: 45 h at best, paid in host latency; applies on the next run."),
             whole=True),
        beat("lost-patience", "The worst of both", "Shut for 40 hours, and then a restart", ["door", "array", "week"], dict(
            novice="Here somebody waited outside for 40 hours and then restarted the server. That breaks the careful work off. The fast way's worker takes over, and the 40 hours are lost. So choose at the start: wait to the end, or don't wait at all. Under "
                   "the map on the first page you can look for the size at which waiting fits into a night.",
            standard="A restart after 40 hours breaks the full way off, and the background work begins in its place. Decide before you begin, and don't restart. The panel under the map shows up to which size waiting fits into one night.",
            expert="Reboot aborts the full init; BGI starts. Full init pays only where it fits overnight, about 900 GB at 1 min/GB."), whole=True, ms=26_000),
    ],
)
