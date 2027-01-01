# DellPowerScaleSyncIQ

A twin of PowerScale SyncIQ. Its one idea: **A program that makes a folder in another town match this one at set times: it brings new files over and carries out deletions just as faithfully, mistakes included.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleSyncIQ.md`](../product_specs/DellPowerScaleSyncIQ.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleSyncIQ        # backend :8334, frontend :5507
```

Trace endpoint: `GET /api/mirror` (8 steps, the last 6 of them the act, `mirror`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `it-copies-the-deleting-too` (`#tour/it-copies-the-deleting-too`); the beat before it, `the-slip`, carries the question.

## The act

Where the files are, in files. The rows add to the last column on every step.

| Step | Label | In both towns | In one town only | Nowhere | All files of the company |
|---|---|---|---|---|---|
| 2 | The rule is written | 0 | 10,000 | 0 | 10,000 |
| 3 | The first run | 10,000 | 0 | 0 | 10,000 |
| 4 | Somebody deletes the wrong folder | 9,600 | 400 | 0 | 10,000 |
| 5 | The next run makes both sides equal | 9,600 | 0 | 400 | 10,000 |
| 6 | The first building loses its power | 0 | 9,600 | 400 | 10,000 |
| 7 | The same morning, with old snapshots kept | 9,600 | 400 | 0 | 10,000 |

Under the map the reader sets "The rule" (3 choices) and "It runs" (5 choices) and "Somebody notices" (4 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- There are two kinds of rule. "Synchronize" makes the far folder an exact duplicate, so a file that was deleted at home is removed there on the next run. "Copy" keeps it there. [Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf), read 2026-12-30.
- While the rule stands, only its own runs write to the far folder. To work there, the target is set to allow writes. Breaking the link for good means a full copy later. [Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf), read 2026-12-30.
- "By default, OneFS does not record when files or directories are deleted on the target cluster." The record can be switched on. [Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf), read 2026-12-30.
- A run can start by the clock, or whenever something at home changes. For the second, SyncIQ looks every 10 seconds. [Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf), read 2026-12-30.
- SyncIQ copies in the background and nobody at home waits for the far side. After a disaster the far copy is as old as the last finished run. [Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf), read 2026-12-30.
- Each run leaves one snapshot at the far side for emergencies, and replaces the one before it. Keeping older ones needs a SnapshotIQ license there. [Data Protection with Dell PowerScale SnapshotIQ (H15048)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.
- A snapshot takes no room when it is made. It grows with what is changed or deleted afterwards. [Data Protection with Dell PowerScale SnapshotIQ (H15048)](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf), read 2026-12-30.

**Worked out from those**

- 10,000 files less 400 are 9,600. With a run at every full hour, a slip at 9:10 can be undone from the far copy for 50 minutes. At best it is 60.

**Chosen for this example**

- 10,000 files, 400 deleted by mistake at 9:10, one run at every full hour that is finished at once, and no snapshots or backup at home.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The act has a sixth step the spec keeps among its builds: the same day with older snapshots kept at the far side, so that the way out is seen on the same map.
- The map says that SyncIQ keeps one snapshot of its own at the far side. The run at 10:00 replaces it, so it does not bring the 400 files back.
- The spec asked whether SyncIQ warns when unusually many files disappear. Dell's paper was searched for it and nothing was found, so the twin only says that no alarm is part of this story.
- The way back home after a disaster is left out. Its steps are in an appendix that was not read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all files are counted on every step
- the story in numbers
- equal means gone at the next run and not before
- the slip at ten past nine leaves fifty minutes
- a copy rule and kept snapshots never lose the files
- only the rule writes to the far copy until the disaster
- the squares show what the ledger says
- a square has the colour of where its file is

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
