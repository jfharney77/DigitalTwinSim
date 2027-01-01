"""The engine's tour: up to the minute in which nineteen workers wait for one, and the cure."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-last-pile-sets-the-time"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="Twenty workers share a job, and one of them gets a very large pile. A short walk through what the other nineteen do.",
            standard="Seven stops through one job on the Data Processing Engine, with one piece a hundred times too large.", expert="Partition skew and skew-join splitting, in seven stops."),
    beats=[
        beat("cut-in-pieces", "Too large for one computer", "A job is cut into pieces", ["ordinary", "other-table"], dict(
            novice="A shop wants to match every sale with the customer who made it. The tables are too large for one computer, so the work is cut into pieces. Each yellow square is "
                   "one of them.",
            standard="The Data Processing Engine joins two tables that are too large for one computer. It cuts the job into 200 pieces, and most of them are about 64 megabytes.",
            expert="A 200-partition join, 64 MB median."), ms=20_000),
        beat("one-customer", "One customer in one piece", "One customer, one piece", ["ordinary", "big-piece"], dict(
            novice="All sales of one customer must stay together. One account collects everybody who pays without a card, and its piece is as large as a hundred others. The blue "
                   "squares show it at the same scale.",
            standard="Rows of the same customer have to land in the same piece. One account holds all sales without a loyalty card, so its piece is a hundred times the usual size.",
            expert="Hot key: one 6.4 GB partition."), ms=22_000),
        beat("twenty-begin", "Everyone is busy", "All twenty begin", ["workers", "ordinary"], dict(
            novice="Twenty workers take a piece each, and then another. In the big picture each worker has a row, and time runs to the right.",
            standard="Twenty workers begin with the ordinary pieces. Each has a row in the picture, with ten seconds to a square. The engine's check for oversized pieces is off "
                     "for now.",
            expert="20 slots, skew handling off."), whole=True, ms=18_000),
        beat("ten-seconds-in", "Two thirds done", "Nineteen have nothing left", ["workers", "big-piece", "clock"], dict(
            novice="Ten seconds later two thirds of the work is done. The last worker has just opened the big piece, and nobody may help with it. It will take a hundred seconds.",
            standard="After ten seconds 200 of 299 portions are done. The twentieth worker has just opened the big piece, which takes a hundred seconds, and one piece can't be shared.",
            expert="200/299 at 10 s. One 100 s task has just started."), whole=True, ms=24_000,
             question=question(L, dict(novice="The whole job takes 109 seconds on twenty workers. What would forty workers bring?",
                                       standard="On 20 workers this job takes 109 seconds. What do 40 bring?", expert="109 s on 20 slots. On 40?"),
                               [(dict(novice="Half the time, because there are twice as many", standard="It takes half as long", expert="About 55 s"), False),
                                (dict(novice="A few seconds, and hardly more", standard="A few seconds", expert="About 104 s"), True),
                                (dict(novice="More time, because they get in each other's way", standard="It takes longer", expert="Longer: more overhead"), False)],
                               dict(novice="They get through the small pieces sooner. The big one still takes its hundred seconds, and it can only be started a little earlier.",
                                    standard="The ordinary pieces are gone at second 5. The big one is opened at second 4 and still needs 100, so the job ends at 104.",
                                    expert="Bounded by the longest task: 4 + 100."))),
        beat(SIGNATURE_STEP_ID, "The last pile sets the time", "The last pile sets the time", ["workers", "big-piece"], dict(
            novice="This is second sixty. Orange means waiting. Nineteen workers are switched on, cost money and have nothing to do, because one is still halfway through its pile. "
                   "The job isn't finished until the last piece is. How many others are ready doesn't matter.",
            standard="Second 60. Nineteen workers have waited for fifty seconds, and one is halfway through the big piece. A shared job lasts as long as its slowest piece. More "
                     "workers would only add more orange.",
            expert="t = 60: 19 idle, one straggler at 51%. The stage is bounded by its longest task."), whole=True, ms=36_000),
        beat("cut-again", "Notice it, and cut it again", "The same job, with the big piece cut", ["check", "big-piece", "workers"], dict(
            novice="Now the check is switched on, as it normally is. The engine sees that one piece is far too large and cuts it into a hundred slices. At second ten everybody still has work.",
            standard="With the check on, the engine finds a piece over 5 times the middle size and over 256 megabytes, and cuts it into 100 slices while the job runs. All twenty go on "
                     "working.",
            expert="Skew join: over 5× median and 256 MB, split into 100."), whole=True, ms=24_000),
        beat("what-it-costs", "Fifteen seconds, and the price", "Done in fifteen seconds, at a price", ["other-table", "workers", "finished"], dict(
            novice="The job is done after fifteen seconds. For that, one customer's rows had to be copied to every slice, a hundred times. That's cheap here. And the guide promises this "
                   "help for joining tables only, so other work with one big pile can still keep everyone waiting.",
            standard="Fifteen seconds. The price is that the other table's matching rows are read a hundred times. The guide describes the cure for one kind of join, so for other jobs you "
                     "still have to look for the big pile yourself.",
            expert="15 s, with the other side replicated 100 times. Sort-merge joins only."), whole=True, ms=28_000),
    ],
)
