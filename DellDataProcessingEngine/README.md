# DellDataProcessingEngine

A twin of Data Processing Engine. Its one idea: **An engine that cuts a large table into pieces for twenty workers: one customer with a hundred times the orders makes one piece huge, and nineteen workers wait for it unless the engine notices that piece and cuts it again.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataProcessingEngine.md`](../product_specs/DellDataProcessingEngine.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataProcessingEngine        # backend :8285, frontend :5458
```

Trace endpoint: `GET /api/job` (8 steps, the last 6 of them the act, `job`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-last-pile-sets-the-time` (`#tour/the-last-pile-sets-the-time`); the beat before it, `ten-seconds-in`, carries the question.

## The act

Portions of 64 MB, in portions. The rows add to the last column on every step.

| Step | Label | Done | In hand | Waiting | The whole job |
|---|---|---|---|---|---|
| 2 | All twenty begin | 0 | 20 | 279 | 299 |
| 3 | Nineteen have nothing left | 200 | 1 | 98 | 299 |
| 4 | The last pile sets the time | 250 | 1 | 48 | 299 |
| 5 | The job is finished | 299 | 0 | 0 | 299 |
| 6 | The same job, with the big piece cut | 200 | 20 | 79 | 299 |
| 7 | Done in fifteen seconds, at a price | 299 | 0 | 0 | 299 |

Under the map the reader sets "Workers" (5 choices) and "The largest piece" (5 choices) and "Oversized pieces" (2 choices). The page looks up one of 50 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Prepare, cleanse and enrich streaming and batch data at scale." It runs on ObjectScale and PowerScale storage. The page gives no price; it is sold through Dell's sales people. [Dell Data Engines](https://www.dell.com/en-gb/shop/artificial-intelligence/sc/data-engines), read 2026-12-30.

**Read elsewhere**

- The engine is "built for Apache Spark", version 3.5.6 in the edition read. Jobs run on request, on a schedule, or by hand from another program, and administrators set up pools of resources. [Dell Data Processing Engine, overview in the product's documentation](https://dell.starburst.io/476-e/dell-data-processing-engine/overview.html), read 2026-12-30.
- Spark cuts a join or a sum into 200 pieces unless told otherwise, and aims for pieces of 64 MB when it adjusts them. [Apache Spark 3.5.6, SQL performance tuning](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html), read 2026-12-30.
- In a join a piece counts as too big when it is over 5 times the middle size and also over 256 MB. Spark then acts "by splitting (and replicating if needed) skewed tasks into roughly evenly sized tasks". This is switched on unless somebody switches it off. [Apache Spark 3.5.6, SQL performance tuning](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html), read 2026-12-30.
- The guide describes that cure for one kind of join, the sort-merge join. It doesn't promise it for other work. [Apache Spark 3.5.6, SQL performance tuning](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html), read 2026-12-30.

**Worked out from those**

- 199 + 100 = 299 portions of 64 MB. Shared evenly, 20 workers need 15 seconds. With the big piece whole it is started at second 9 and finished at second 109.
- 20 workers for 109 seconds are 2,180 worker-seconds. 299 were worked and 1,881 waited, which is 86%.

**Chosen for this example**

- The job: 20 workers, 199 pieces of 64 MB, one of 6,400 MB, and one second for every 64 MB. The ordinary pieces are handed out first. Also the two customers.
- Dell's pages don't say whether the engine changes Spark's settings. The twin assumes that it doesn't.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's step at second 9 is folded into the one at second 10, and a step at second 60 is added, because that is where the waiting can be seen.
- The first run is shown with the check for big pieces switched off. Spark 3.5.6 has it on by default, so a join like this one would normally be cut without anyone asking. The twin says so.
- The last step shows the price of the cut: the other table's matching rows are read a hundred times.
- Open: whether Dell's engine keeps Spark's settings, and whether it can be bought alone. Neither is on the pages read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- done in hand and waiting add to 299 at every second
- no number of workers gets below the big piece
- a piece is cut only when it passes both limits
- worked and waited are workers times duration
- the readers job is finished when its duration is over
- the picture of the workers is the schedule

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
