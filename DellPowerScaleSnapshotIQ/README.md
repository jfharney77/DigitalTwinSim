# DellPowerScaleSnapshotIQ

A twin of PowerScale SnapshotIQ. Its one idea: **Snapshots that keep hold of what somebody deletes: a mistake can be undone for a week, and whoever clears out 40 TB to make room gets none of it back until the last snapshot that holds it runs out.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleSnapshotIQ.md`](../product_specs/DellPowerScaleSnapshotIQ.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleSnapshotIQ        # backend :8346, frontend :5519
```

Trace endpoint: `GET /api/hold` (7 steps, the last 5 of them the act, `hold`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `deleted-is-not-gone` (`#tour/deleted-is-not-gone`); the beat before it, `make-room`, carries the question.

## The act

What the cluster is filled with, in TB. The rows add to the last column on every step.

| Step | Label | In the folders | Held only by snapshots | Free | The cluster |
|---|---|---|---|---|---|
| 2 | Nearly full | 180 | 0 | 20 | 200 |
| 3 | 40 TB are deleted | 140 | 40 | 20 | 200 |
| 4 | Somebody misses a project | 150 | 40 | 10 | 200 |
| 5 | The three newest are thrown away | 150 | 40 | 10 | 200 |
| 6 | The last promise has run out | 150 | 0 | 50 | 200 |

Under the map the reader sets "Days since the clear-out" (9 choices) and "Deleted by hand on that Monday" (4 choices) and "Disks" (2 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "The moment a snapshot is created, it essentially consumes zero space." It only holds on to what is there. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- "Delete snapshots in order, beginning with the oldest." "Deleting the oldest snapshot ensures you will actually free up the space." "Newer snapshots are mostly pointers to older snapshots." [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- A deleted snapshot is first only marked. A job clears it away, and it "will only run if the cluster is in a fully available state (no drives or nodes are down)". [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- "Copying a file from a snapshot duplicates that file." A clone of the file takes no further space until it or the original is changed. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- In Dell's table of suggested schedules a daily snapshot is kept for one week. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- Up to 20,000 snapshots in a cluster, with 1,024 for each folder as the recommended limit. A reserve can be set for them, but it does not limit what they take up. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- People find the old files in a hidden folder named .snapshot. The cluster reports the space held by all saved snapshots as a figure of its own. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- Snapshots whose names start with SIQ belong to SyncIQ, which copies folders to another cluster. Deleting them can force it to begin with a full copy again. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- SnapshotIQ comes with the cluster's software and needs a license key to be switched on. [Dell PowerScale OneFS SnapshotIQ, white paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.

**Worked out from those**

- 180 in use and 20 free are 200 TB. After 40 TB are deleted: 140 in folders, 40 held, 20 free. After 10 TB are copied back: 150, 40 and 10. When the last snapshot that holds them is gone: 150, 0 and 50.
- The clear-out is on Monday afternoon. Monday's snapshot was made at midnight before it and runs out on the next Monday. If the three newest are deleted on Tuesday, the last that still holds the files is Saturday's, and it runs out on Saturday.
- Scratch files of 40 TB a day under a nightly snapshot kept for a week: 7 × 40 = 280 TB held. A cluster of 200 TB is full on the fifth day, 5 × 40 = 200.

**Chosen for this example**

- The cluster of 200 TB, what is deleted and fetched back, the days of the story, the file that somebody misses, and the two customers on the use-case page. Protection copies are left out: a terabyte here is a terabyte of files.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether fetching a file back takes space again. Dell's paper says a plain copy does and a clone does not, so step 3 is a plain copy, and the page names the clone as the better way.
- The spec asked what the cluster shows. It has a figure for the space held by snapshots, so the riddle can be looked up, and the page says where.
- Each snapshot now carries its day. That shows one thing the spec left out: deleting the three newest frees nothing at once, but it brings the day forward from Monday to Saturday.
- SyncIQ keeps snapshots of its own, and they hold on to deleted files as well. That was an open question; it is in the options.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cluster is the total on every step
- the story in numbers
- there are seven snapshots every day
- one snapshot from before is enough to hold everything
- deleting the newest frees nothing and only moves the day
- deleting the oldest alone does not move the day
- with a disk missing nothing gets free even when the time is up

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
