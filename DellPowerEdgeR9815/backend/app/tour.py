"""The R9815's tour: the same job on both kinds of memory, and then another job."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "big-or-fast-never-both"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a server that takes either a lot of memory or fast memory, to find out which one gets the work done sooner.",
            standard="Seven stops through the R9815, with the same work on two kinds of memory.", expert="R9815: RDIMM against MRDIMM by working set."),
    beats=[
        beat("from-above", "A server from above", "One processor in the middle", ["processor", "drives"], dict(
            novice="This is a server with its lid off, seen from above. The drives on the left keep the data for good. The one processor in the middle does the work.",
            standard="The PowerEdge R9815 from above, drives in front on the left, and one processor of up to 256 cores in the middle.",
            expert="R9815, 1S, front left."), ms=18_000),
        beat("sixteen-slots", "Sixteen slots, all alike", "Sixteen slots, and no spare ones", ["slots-a", "slots-b", "processor"], dict(
            novice="Memory modules go into these sixteen slots, eight on each side of the processor. Dell allows only sixteen of the same. So the owner decides once "
                   "what kind of memory the whole server has.",
            standard="Sixteen slots, one to a channel, and all of them must hold the same module. There are two kinds to choose from: up to 4 TB at 8,000 million "
                     "transfers a second, or up to 2 TB at 12,800.",
            expert="16 × 1DPC, identical DIMMs. RDIMM-8000 to 4 TB or MRDIMM-12800 to 2 TB."), whole=True),
        beat("the-job", "The work to be done", "The job: three terabytes", ["job-data", "drives"], dict(
            novice="The strip at the bottom is the work: 3 terabytes of data that a program reads again and again. We will time how long it takes to read it once.",
            standard="The job is 3 TB, read from end to end over and over. One full pass is what we time.", expert="3 TB, repeated full scans."), whole=True, ms=18_000),
        beat("all-of-it-fits", "The big modules hold it all", "Sixteen big modules", ["slots-a", "slots-b", "job-data", "pass-clock"], dict(
            novice="With the big modules there are 4 terabytes of memory. Every square is green, which means all the data is in memory. One pass takes 2.9 seconds.",
            standard="4 TB of the big kind holds the whole job. At up to 1,024 GB/s one pass takes 2.9 seconds.", expert="RDIMM: 3 TB resident, 2.9 s."), whole=True, ms=26_000,
             question=question(L, dict(novice="The fast modules are 1.6 times as fast and hold 2 terabytes. The program still reads all 3 terabytes over and over. Which server "
                                              "finishes a pass first?",
                                       standard="The program reads all 3 TB over and over. Which memory finishes a pass first?", expert="3 TB scans: which is faster?"),
                               [(dict(novice="The one with 2 terabytes of fast memory, because most of the data moves faster", standard="2 TB at 12,800", expert="2 TB MRDIMM"), False),
                                (dict(novice="The one with 4 terabytes of slower memory, because nothing has to come from the drives", standard="4 TB at 8,000",
                                      expert="4 TB RDIMM"), True),
                                (dict(novice="They come out about the same, because speed makes up for size", standard="About the same", expert="A wash"), False)],
                               dict(novice="The terabyte that doesn't fit has to come from the drives each time, and that alone takes 10 seconds.",
                                    standard="One terabyte comes from the drives on every pass, at 100 GB/s. That is 10 seconds by itself.",
                                    expert="1 TB at 100 GB/s is 10 s; it swamps the DRAM gain."))),
        beat(SIGNATURE_STEP_ID, "Big or fast, never both", "Sixteen fast modules, same job", ["slots-a", "slots-b", "processor", "drives", "job-data", "pass-clock"], dict(
            novice="The slots are blue now: the fast kind. The last four squares are orange, because that terabyte doesn't fit and has to come from the drives on every "
                   "pass. The fast part of the pass is over in just over a second, and then the processor waits ten seconds for the rest. The faster memory has made the "
                   "server almost four times slower. No slot is left to add the missing room.",
            standard="2 TB at 1,638 GB/s takes 1.2 seconds, and the terabyte outside takes 10 more. The pass is 11.2 seconds against 2.9 with the slower modules. All sixteen "
                     "slots are taken and the kinds can't be mixed, so the server is either big or fast.",
            expert="1.2 s + 10 s = 11.2 s against 2.9 s. 1DPC and no mixing: capacity or bandwidth."), whole=True, ms=36_000),
        beat("another-job", "The same memory, the other way round", "Another job, on the fast ones", ["job-data", "pass-clock", "slots-a", "slots-b"], dict(
            novice="Nothing in the server has changed, only the program. This one works on half of its data all day, and that half fits. Now a pass takes 0.9 seconds. On "
                   "the big modules it would take 1.5. So the question to ask first is how much data the work touches again and again.",
            standard="A program that keeps to 1.5 TB of its data fits, and takes 0.9 seconds a pass against 1.5 on the big modules. The line between the two answers is just "
                     "above 2 TB.",
            expert="1.5 TB working set: 0.9 s against 1.5 s. Crossover 2.08 TB."), whole=True, ms=28_000),
        beat("changing-kinds", "What a wrong guess costs", "Changing your mind", ["slots-a", "slots-b"], dict(
            novice="If the guess was wrong, all sixteen modules come out and sixteen new ones go in. None of the old ones can stay. Measure the work before the order, and "
                   "try your own numbers under the map on the first page.",
            standard="Changing kinds means replacing all sixteen modules, with nothing kept. Measuring the work for a week before ordering costs much less.",
            expert="Wrong call: 16 DIMMs replaced. Measure the working set first."), ms=22_000),
    ],
)
