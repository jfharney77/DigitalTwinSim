# Dell Data Processing Engine: keeps nineteen workers waiting for the one that got the big pile

- **Twin:** [`DellDataProcessingEngine/`](../DellDataProcessingEngine/README.md) · **Family:** platform · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellDataLakehouse` sends a question to where the data lies, with the query engine that ships in the same platform. This is the other engine, which cleans and reshapes whole tables. The spec for `DellDataSearchEngine` finds single documents. Here the work is cut into pieces, and the pieces are not alike.

## The idea

A table is too big for one machine, so the engine cuts the job into pieces and gives them to many workers. Rows that belong together, all orders of one customer for example, have to land in the same piece. Most customers have a handful of orders. One has a hundred times as many as anybody else. The job is not done until the last piece is done, so after ten seconds nineteen workers sit with their hands in their laps and watch the twentieth for a minute and a half. More workers would not help, since they would sit there too. What helps is to notice the big pile and cut it again. The engine can do that while the job runs. It then has to give every cutter a copy of the other table's matching rows.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Built on Apache Spark, version 3.5.6 in the edition read, and part of the Dell Data Analytics Engine | read in the product's documentation, summarised ([overview](https://dell.starburst.io/476-e/dell-data-processing-engine/overview.html)) |
| "Prepares, cleanses, and enriches" data in batches and as a stream. Works on ObjectScale and PowerScale | read from Dell, summarised ([page](https://www.dell.com/en-gb/shop/artificial-intelligence/sc/data-engines)) |
| Jobs run on request, on a schedule, or by hand from a notebook. Administrators set pools of resources | read from the documentation |
| Spark cuts a join or a sum into 200 pieces unless told otherwise | read from Apache, summarised ([tuning guide](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html)) |
| A piece counts as too big when it is over 5 times the middle size and also over 256 MB. The size aimed for is 64 MB | read from the same guide |
| For a join it then acts "by splitting (and replicating if needed) skewed tasks into roughly evenly sized tasks". On by default since Spark 3.2.0 | read from the same guide |
| Dell leaves these settings as Spark has them | inferred. Not found in Dell's pages |
| 20 workers, 199 pieces of 64 MB and one of 6,400 MB, one second for every 64 MB | illustrative |

**Added up:** 199 + 100 = 299 portions of 64 MB. Shared evenly among 20 workers that is 14.95, so 15 seconds. With the big pile whole, it starts at second 9 and ends at second 109. Paid for: 20 x 109 = 2,180 worker-seconds. Worked: 299. Waited: 1,881, or 86%. The big piece is 100 times the middle size and far over 256 MB, so it meets both conditions.

## The picture

Software has no front to photograph. Dell's page shows the engines as layers: [the drawing](https://i.dell.com/assetlink/img/global/nvidia-ai-factory-dell-ai-dl12pczx-original.png?hei=800&wid=1534).

The address comes from Dell's page; the picture was not looked at, and it is not about this engine alone. Pair the engine and the storage under it. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Twenty people at a long table, each with a pile of paper. Nineteen piles are as thick as a thumb. **One reaches the ceiling.** In front is a large clock, and at the end of the table a door marked "finished" that **opens only when all twenty are done**. Nineteen chairs turn grey when their people have nothing left. A pair of scissors hangs on the wall, and beside it a copier for the other table's rows. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `job`. **Ledger:** 299 portions of 64 MB: done, in hand, waiting. The total is 299 on every step.

| Step | What happens | Done / in hand / waiting |
|---|---|---|
| 1 | Second 0. Twenty workers begin with ordinary pieces | 0 / 20 / 279 |
| 2 | Second 9. The last 19 ordinary pieces are taken, and one worker opens the big one | 180 / 20 / 99 |
| 3 | Second 10. Nineteen are finished. The 98 portions that wait may only be done by the twentieth | 200 / 1 / 98 |
| 4 | Second 109. The door opens. 1,881 worker-seconds went by with empty hands | 299 / 0 / 0 |
| 5 | The same job with the big piece cut in 100, again at second 10. All twenty still have work, and it ends at second 15 | 200 / 20 / 79 |

Step 3 makes the claim: two thirds are done in ten seconds, and the rest takes a hundred. Step 5 is the cure, and its price is that the matching rows of the other table are read again for each of the 100 slices.

## Components, builds and tour

- **Categories:** tables, cut, workers, coordinator, piles, shuffle between workers, pools, schedule, storage.
- **Builds:** A retailer that joins two years of receipts to its customers every night, with one account for all passers-by. A laboratory whose files are all the same size, where nothing ever waits.
- **Signature step:** `the-last-pile-sets-the-time`
- **Question:** A job on 20 workers takes 109 seconds, and one pile takes 100 of them. What do 40 workers bring? A: it takes half as long. B: a few seconds. C: it takes longer. Answer: B. The big pile still takes its 100 seconds.

## Tests that only this twin has

- The three figures add to 299 on every step.
- With the big piece whole, no number of workers brings the job under 100 seconds.
- A piece is cut only when it passes both limits, the 5 times and the 256 MB.
- Worked and waited seconds add to workers times duration.

## Open questions

- Are Spark's own settings unchanged in Dell's engine?
- The cure is described for one kind of join. A plain sum over the same customers is not covered by it, and the twin should say so once this has been checked in version 3.5.6.
- What does Dell call the engine when it is sold alone, and can it be bought alone? The documentation shows it as part of the Data Analytics Engine.
