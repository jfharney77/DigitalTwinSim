# DellUnispherePowerMax

A twin of Unisphere for PowerMax. Its one idea: **The screen that gives each group of volumes on a PowerMax a rank: a full array can't work harder, so it keeps the top rank quick by making the lower ones wait, and the lowest wait a little even when it is idle.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUnispherePowerMax.md`](../product_specs/DellUnispherePowerMax.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUnispherePowerMax        # backend :8278, frontend :5451
```

Trace endpoint: `GET /api/rank` (7 steps, the last 5 of them the act, `rank`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `somebody-has-to-wait` (`#tour/somebody-has-to-wait`); the beat before it, `the-copy`, carries the question.

## The act

Who gets the array's work, in thousand requests a second. The rows add to the last column on every step.

| Step | Label | Bookings, Diamond | Web shop, Silver | Old mail, Bronze | Unused | What the array can do |
|---|---|---|---|---|---|---|
| 2 | A quiet morning | 120 | 80 | 60 | 140 | 400 |
| 3 | A big copy starts, and nobody has a rank | 90 | 60 | 250 | 0 | 400 |
| 4 | The same copy, with ranks | 120 | 80 | 200 | 0 | 400 |
| 5 | Payday, and the pause grows | 240 | 80 | 80 | 0 | 400 |
| 6 | At night, and Bronze still waits | 20 | 10 | 60 | 310 | 400 |

Under the map the reader sets "The bookings ask for" (6 choices) and "The old mail asks for" (5 choices) and "Ranks" (2 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Aims for the answer: Diamond 0.6 ms, Platinum 0.8, Gold 1, Silver 3.6, Bronze 7.2. A sixth rank, Optimized, has no aim. The paper is from September 2019 and covers PowerMax and VMAX All Flash. [Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf), read 2026-12-30.
- With storage-class memory in the array the aims are shorter for two ranks: Diamond 0.4 ms and Platinum 0.6. [Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf), read 2026-12-30.
- When a higher rank is at risk, the lower ranks get a delay on their answers. It grows step by step, to "approximately five times the target response time of the service level", and shrinks step by step afterwards. [Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf), read 2026-12-30.
- Silver and Bronze also have a lower limit, about 3.6 and 7.2 ms. Diamond, Platinum and Gold have none. [Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf), read 2026-12-30.
- Optimized takes what it can get, like Diamond, is never held back for another rank, and should not be mixed with the other ranks. [Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf), read 2026-12-30.
- Unisphere judges each group every 30 minutes, over the last four hours and the last two weeks. Both in order is stable, one is marginal, neither is critical. [Dell KB 000022528, How does the Workload Planner function](https://www.dell.com/support/kbdoc/en-us/000022528/how-does-the-workload-planner-function), read 2026-12-30.

**Worked out from those**

- The longest pause is about 5 × 3.6 = 18 ms for Silver and 5 × 7.2 = 36 ms for Bronze.
- A group keeps the same number of requests waiting, so when its answers take twice as long it gets half as much done. The archive wants 333 and gets 200, so its answers take 7.2 × 333 / 200 = 12 ms. On payday it gets 80, and they take 30 ms. At the longest pause a group still gets a fifth.

**Chosen for this example**

- An array that does 400,000 requests a second, what the three groups ask for, and how long the bookings wait. Bronze gives way before Silver: Dell's paper says that lower ranks are held back and not in which order.
- The two firms on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's question, how fast an idle array answers Bronze, is answered by the last step. A tour's question has to be answered by the signature beat, so the tour asks what makes the bookings quick again, and the idle array became the beat about the price.
- The spec left open how fast the pause grows. The paper gives no figure, so the pauses of 12 and 30 ms are worked out from how much of its work the archive gets done.
- The spec asked for the aims on today's PowerMax 2500 and 8500. Dell's current sheets give none, and Dell's newer pages on it lead to a front page, so the aims stay those of the 2019 paper and say so.
- Whether the lower limits of Silver and Bronze can be switched off is still open. The page tells a firm that sells nothing by rank to leave its groups unranked.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the array does 400 on every step with or without ranks
- the figures of the story
- a higher rank never gives way while a lower one still can
- without ranks everybody gives up the same share
- bronze waits at least its floor and at most five times that
- ranks run out of people to hold back

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
