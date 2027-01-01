# DellInsightIQ

A twin of InsightIQ. Its one idea: **A program that records how a storage cluster is doing and presses ten minutes into one entry after a day: it remembers how high a peak was, and can no longer say how long it lasted.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellInsightIQ.md`](../product_specs/DellInsightIQ.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellInsightIQ        # backend :8306, frontend :5479
```

Trace endpoint: `GET /api/remember` (7 steps, the last 5 of them the act, `remember`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `how-high-but-not-how-long` (`#tour/how-high-but-not-how-long`); the beat before it, `the-same-day`, carries the question.

## The act

What can be said about the ten minutes, in s. The rows add to the last column on every step.

| Step | Label | Surely busy | Surely quiet | Nobody can say | Seconds in one entry |
|---|---|---|---|---|---|
| 2 | Somebody complains the same afternoon | 90 | 510 | 0 | 600 |
| 3 | The complaint comes two days later | 30 | 330 | 240 | 600 |
| 4 | A report that shows only the mean | 0 | 210 | 390 | 600 |
| 5 | The readings were saved in time | 90 | 510 | 0 | 600 |
| 6 | The oldest entry falls off the end | 0 | 0 | 600 | 600 |

Under the map the reader sets "The peak lasted" (5 choices) and "Requests waiting at the worst" (3 choices) and "What you can look at" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Any data that is older than 24 hours will be subject to downsampling." An entry then "represents a 10-minute period and the minimum and maximum value during that period will be retained". [Dell Info Hub, Beginner's Guide to PowerScale KPI Performance Metrics](https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics), read 2026-12-30.
- "Averages can hide the most important information, which is the variance away from the average." [Dell Info Hub, Beginner's Guide to PowerScale KPI Performance Metrics](https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics), read 2026-12-30.
- In the guide's example one drive had 42.889 requests waiting, "which is quite high", while the average over the drives was low. [Dell Info Hub, Beginner's Guide to PowerScale KPI Performance Metrics](https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics), read 2026-12-30.
- For close work the guide advises looking at 24 or 48 hours, and at a week for the general view. It was written for InsightIQ 4.1.3. [Dell Info Hub, Beginner's Guide to PowerScale KPI Performance Metrics](https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics), read 2026-12-30.
- The newest version is 6.4. Its manual couldn't be read here, so whether it still presses its readings in the same way is open. [Dell support, PowerScale InsightIQ Info Hub](https://www.dell.com/support/kbdoc/en-au/000220129/powerscale-insightiq-info-hub), read 2026-12-30.

**Read elsewhere**

- A user writes in Dell's forum that InsightIQ removes the oldest history by itself when its store is full, and that this can't be changed. [Dell community, InsightIQ datastore retention](https://www.dell.com/community/en/conversations/isilon/insightiq-datastore-retention/647f965ef4ccf8a8de924956), read 2026-12-30.
- A user in Dell's forum gives a command, iiq_data_export, that exports the requests waiting at each disk from InsightIQ. Saving by hand means such an export here. [Dell community, InsightIQ, export historical disk performance data](https://www.dell.com/community/en/conversations/isilon/insightiq-export-historical-disk-performance-data/647f9c62f4ccf8a8de07e449), read 2026-12-31.

**Worked out from those**

- Ten minutes are 600 seconds, or 20 readings. Three of them at 42 and seventeen at 0.5 add up to 134.5, and the mean is 6.7.
- From 42, 0.5 and 6.7 it follows that between 1 and 9 of the 20 readings were above 10. A tenth one would push the mean higher than 6.7.

**Chosen for this example**

- A reading every 30 seconds, the peak of 90 seconds, and 10 waiting requests as the line between quiet and busy. Dell's guide names no interval.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec counted one reading as surely busy, one as surely quiet and the other 540 seconds as unknown. The mean says more than that: at most nine readings can have been busy. So the second step shows 30, 330 and 240 seconds, and the third, with the mean alone, 0, 210 and 390.
- For that a line between quiet and busy was needed. It is set at 10 waiting requests and marked as invented.
- In the story all quiet readings are alike. Real ones differ, and then the three figures say even less.
- Dell's guide says that the lowest and the highest value are kept and the readings are combined. That the combined value is a plain mean is taken for granted here.
- "For years" was left out. How far back the history goes depends on the size of the store, and no figure was read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the 600 seconds
- the highest reading survives the press unchanged
- the truth always lies in the range
- the edges of the range can really happen
- each loss makes the unknown larger or leaves it
- after the press the fine readings never come back
- a single bad reading is the case the three figures settle

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
