"""The pieces of a job at the left, to scale, and the twenty workers' time at the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import SQUARES
from .facts import FACTS, WORKERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("ordinary", "pieces", "Ordinary pieces", (2, 2, 27, 21.3), dict(
        novice="The parts of the job that have a normal size, 199 of them. Each square is one piece. Yellow is being worked on, green is done.",
        standard="199 pieces of about 64 MB each, one square per piece. Spark cuts a join into 200 pieces unless told otherwise; the last one is drawn below.",
        expert="199 shuffle partitions of 64 MB, one task each."), grid=[20, 10]),
    _r("big-piece", "pieces", "The big piece", (2, 27, 27, 13.8), dict(
        novice="The two hundredth piece. Its squares are the same size as the ones above, and there are a hundred of them. All of them belong to one customer.",
        standard="One piece of 6,400 MB, drawn as 100 squares of 64 MB. All its rows share one customer number, so Spark puts them together.",
        expert="Skewed partition, 6.4 GB, one key."), grid=[20, 5]),
    _r("other-table", "source", "This customer in the other table", (2, 45, 27, 10), dict(
        novice="The second table of the job. To put a name to each sale, a worker needs the customer's rows from here. If the big piece is cut into slices, every slice needs "
               "its own copy.",
        standard="The matching rows of the table that is joined. One worker reads them once. A hundred slices read them a hundred times.",
        expert="Matching rows on the other join side, replicated once per split.")),
    _r("workers", "worker-rows", "Twenty workers, a row each. A square is ten seconds", (35, 2, 63, 38.8), dict(
        novice="The people of this story are programs, running on several servers. Each has a row, and time runs to the right. Yellow is ordinary work, blue is the big "
               "piece, and orange is waiting. A square is coloured once its ten seconds have begun.",
        standard="Twenty workers on the engine's servers, one row each, a square for every ten seconds begun. Yellow: ordinary pieces. Blue: the big piece. Orange: waiting.",
        expert="20 task slots over time, 10 s per cell. Orange is idle."), grid=[SQUARES, WORKERS]),
    _r("check", "check", "Is a piece far too big?", (35, 45, 19, 10), dict(
        novice="A check that the engine makes while the job runs. If one piece is far larger than the others, it cuts it into slices.",
        standard="Spark's check for oversized pieces in a join. It cuts a piece that is over 5 times the middle size and also over 256 MB. It is on unless switched off.",
        expert="spark.sql.adaptive.skewJoin: factor 5, threshold 256 MB, on by default.")),
    _r("clock", "clock", "Clock", (57, 45, 18, 10), dict(
        novice="Seconds since the job began. Drawn here, not a part of the product.",
        standard="Seconds since the start. Drawn here, not a part.", expert="Wall time. Not a component.")),
    _r("finished", "result", "The finished table", (78, 45, 20, 10), dict(
        novice="The result. Nobody may use it until every single piece is done, however small the rest. The bar shows how much is ready.",
        standard="The joined table. It opens when the last of the 200 pieces is done. The bar shows the share that is ready.",
        expert="Stage output, available when the last task commits."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="data-processing-engine", name="Data Processing Engine", tagline="Software that shares out work on very large tables among many workers",
    height=57, left_caption="The work, 64 MB to a square", right_caption="The workers' time",
    kind_labels={"pieces": "pieces of the job", "source": "the second table", "worker-rows": "the workers", "check": "a check the engine makes", "clock": "a clock, not a part",
                 "result": "the result"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some tables are too large for one computer. This software cuts the work into pieces and shares them out among many computers. That goes well as long as the pieces "
               "are alike. If one is a hundred times as large as the rest, one worker sits over it while all the others wait, and the result isn't ready until it is done. "
               "The software can notice such a piece and cut it again. Then the work is spread evenly, and a little extra copying is the price.",
        plain="Software that shares work on huge tables among many computers. One oversized piece makes everybody wait. The software can spot it and cut it into slices, "
              "which costs some extra copying.",
        standard="Dell's Data Processing Engine runs Apache Spark on Dell storage. It cuts a job into pieces for many workers, and the job lasts as long as its slowest piece. In "
                 "this twin one customer makes a piece a hundred times the usual size: 109 seconds, of which 19 workers wait for nearly a hundred. Cut into slices, the same "
                 "job takes 15 seconds.",
        technical="Spark 3.5.6 on ObjectScale or PowerScale. A 6.4 GB partition among 64 MB ones holds a 20-slot stage for 109 s at 14% use. Skew-join splitting brings it to "
                  "15 s and replicates the matching rows of the other side to 100 tasks.",
        expert="Spark as part of Dell's data platform. Skew: 109 s down to 15 s with AQE skew join, at the cost of replication."),
    stats=[Stat(label="Built on", value="Apache Spark 3.5.6"), Stat(label="Works on", value="ObjectScale and PowerScale storage"), Stat(label="Pieces by default", value="200"),
           Stat(label="Too big", value="over 5 × the middle size and over 256 MB"), Stat(label="Jobs start", value="on request, on a schedule or by hand")],
)
