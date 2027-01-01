"""What the Data Processing Engine twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented job. A portion is 64 MB, the size Spark aims for, and takes one second.
WORKERS = 20
PORTION_MB = 64
ORDINARY = 199
BIG = 100
PORTIONS = ORDINARY + BIG
#: Spark's two limits for a piece that is too big.
TIMES_MEDIAN = 5
THRESHOLD_MB = 256

_DOCS = ("Dell Data Processing Engine, overview in the product's documentation", "https://dell.starburst.io/476-e/dell-data-processing-engine/overview.html")
_DELL = ("Dell Data Engines", "https://www.dell.com/en-gb/shop/artificial-intelligence/sc/data-engines")
_SPARK = ("Apache Spark 3.5.6, SQL performance tuning", "https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html")

FACTS = [
    from_other("The engine is \"built for Apache Spark\", version 3.5.6 in the edition read. Jobs run on request, on a schedule, or by hand from another program, and "
               "administrators set up pools of resources.", *_DOCS, "2026-12-30"),
    from_dell("\"Prepare, cleanse and enrich streaming and batch data at scale.\" It runs on ObjectScale and PowerScale storage. The page gives no price; it is sold through "
              "Dell's sales people.", *_DELL, "2026-12-30"),
    from_other("Spark cuts a join or a sum into 200 pieces unless told otherwise, and aims for pieces of 64 MB when it adjusts them.", *_SPARK, "2026-12-30"),
    from_other("In a join a piece counts as too big when it is over 5 times the middle size and also over 256 MB. Spark then acts \"by splitting (and replicating if needed) "
               "skewed tasks into roughly evenly sized tasks\". This is switched on unless somebody switches it off.", *_SPARK, "2026-12-30"),
    from_other("The guide describes that cure for one kind of join, the sort-merge join. It doesn't promise it for other work.", *_SPARK, "2026-12-30"),
    illustrative("The job: 20 workers, 199 pieces of 64 MB, one of 6,400 MB, and one second for every 64 MB. The ordinary pieces are handed out first. Also the two customers."),
    illustrative("Dell's pages don't say whether the engine changes Spark's settings. The twin assumes that it doesn't."),
    worked_out("199 + 100 = 299 portions of 64 MB. Shared evenly, 20 workers need 15 seconds. With the big piece whole it is started at second 9 and finished at second 109."),
    worked_out("20 workers for 109 seconds are 2,180 worker-seconds. 299 were worked and 1,881 waited, which is 86%."),
]

#: What was built differently from product_specs/DellDataProcessingEngine.md, and why.
CHANGES = [
    "The spec's step at second 9 is folded into the one at second 10, and a step at second 60 is added, because that is where the waiting can be seen.",
    "The first run is shown with the check for big pieces switched off. Spark 3.5.6 has it on by default, so a join like this one would normally be cut without anyone asking. "
    "The twin says so.",
    "The last step shows the price of the cut: the other table's matching rows are read a hundred times.",
    "Open: whether Dell's engine keeps Spark's settings, and whether it can be bought alone. Neither is on the pages read.",
]
