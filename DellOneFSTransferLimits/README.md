# DellOneFSTransferLimits

A twin of PowerScale SmartPools transfer limits. Its one idea: **A mark at which the nightly job that moves old files to the archive stops: no file ends up where nobody would look, and what didn't fit stays on the fast disks until somebody notices.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSTransferLimits.md`](../product_specs/DellOneFSTransferLimits.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSTransferLimits        # backend :8375, frontend :5548
```

Trace endpoint: `GET /api/mark` (7 steps, the last 5 of them the act, `mark`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `stops-with-the-trolley-half-full` (`#tour/stops-with-the-trolley-half-full`); the beat before it, `the-mark`, carries the question.

## The act

The archive's 500 TB, in TB. The rows add to the last column on every step.

| Step | Label | Filled | Still open to the job | Kept back from the job | The whole archive |
|---|---|---|---|---|---|
| 2 | A mark near the top | 400 | 50 | 50 | 500 |
| 3 | The job stops in the middle of its work | 450 | 0 | 50 | 500 |
| 4 | The next night nothing moves | 450 | 0 | 50 | 500 |
| 5 | Somebody copies straight into the archive | 490 | 0 | 10 | 500 |
| 6 | Room is made, and the rest follows | 450 | 0 | 50 | 500 |

Under the map the reader sets "Already in the archive" (5 choices) and "Old files waiting" (4 choices) and "The mark" (4 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- New in OneFS 9.5: once a group of disks is fuller than a set share, the rules for files stop sending data there. 90% is the default. It can be set for each group or turned off. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- Before that, "data would unexpectedly spill over into other storage pools" when the target was full. With the limits turned off it does so again. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- The limit counts only for the jobs that carry out file rules: SmartPools, SmartPoolsTree and FilePolicy. Whoever writes directly can fill a group to 100%, and then it spills over. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- The size of a file isn't looked at, so a large one may carry the group a little past the mark. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- Where a group has both SSDs and hard disks, both have to be below the mark. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- Dell's article names no alarm and shows no report of what was not moved. It doesn't say that there is none. [Dell Info Hub, OneFS SmartPools transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits), read 2026-12-30.
- The SmartPools job runs once a day by default. Dell advises keeping every group below 90% and holding back at least 10% as a virtual hot spare, which is room for the data of a failed disk. [Dell PowerScale OneFS best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices), read 2026-12-30.

**Worked out from those**

- 90% of 500 TB are 450. 400 are filled, so 50 of the 80 TB go in and 30 stay. Without the mark all 80 would have fitted, with 20 to spare.

**Chosen for this example**

- The archive of 500 TB, the fast group of 200 TB, the 80 TB of old files, the 40 TB that somebody copies, the 70 TB that are deleted, the age of 90 days in the rule, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open whether the job writes down what it has left behind. Dell's article doesn't show such a report and doesn't rule it out, so the twin says exactly that and calls the third night uneventful, not silent.
- The spec doesn't mention that all 80 TB would have fitted without the mark. The twin says it, because it is the price: the last tenth is paid for and the job may not use it.
- The question in the tour asks about the 30 TB that don't fit under the mark and not about an archive at 91%, so that its answer is the next picture.
- Whether the job starts again by itself once there is room was open in the spec. It runs once a day by default, so the twin lets it carry the rest in the following night.
- Dell's advice on how full a small group may be was not found. The best practices say 90% for every group.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the archive is 500 tb on every step
- the numbers of the story
- every square of both groups is drawn
- the job never fills past the mark and loses nothing
- direct writing goes past the mark and only stops when full
- without the mark nothing stays behind and a full archive spills
- what went past the mark has to go first

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
