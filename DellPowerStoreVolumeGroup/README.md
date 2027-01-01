# DellPowerStoreVolumeGroup

A twin of PowerStore volume group. Its one idea: **Five volumes of one database photographed in the same instant: five good pictures taken one after another don't fit together, and a group gives one picture that does.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerStoreVolumeGroup.md`](../product_specs/DellPowerStoreVolumeGroup.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerStoreVolumeGroup        # backend :8403, frontend :5576
```

Trace endpoint: `GET /api/one-shutter` (7 steps, the last 5 of them the act, `one-shutter`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-shutter-for-five` (`#tour/one-shutter-for-five`); the beat before it, `five-good-pictures`, carries the question.

## The act

The 1,000 bookings, in bookings. The rows add to the last column on every step.

| Step | Label | Whole in the copy | Half in the copy | Not in the copy | All bookings made |
|---|---|---|---|---|---|
| 2 | Five seconds of work, and no copy yet | 0 | 0 | 1,000 | 1,000 |
| 3 | Five pictures, one after the other | 790 | 200 | 10 | 1,000 |
| 4 | One shutter for all five | 990 | 0 | 10 | 1,000 |
| 5 | One is damaged, and all five go back | 990 | 0 | 10 | 1,000 |
| 6 | A sixth volume has joined since | 990 | 0 | 10 | 1,000 |

Under the map the reader sets "Between the first and last picture" (5 choices) and "Bookings a second" (4 choices) and "The group since then" (2 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- With write-order consistency turned on, "the system takes a snapshot at the exact same time across all objects" of a volume group. "This setting is enabled by default." [Dell PowerStore: Snapshots and Thin Clones, H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf), read 2027-01-01.
- With the setting turned off, the snapshots of the single volumes can be taken at slightly different times, "with possibly newly written data" in between. How far apart they are isn't said. [Dell PowerStore: Snapshots and Thin Clones, H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf), read 2027-01-01.
- A snapshot that was taken in one instant can only be put back for the whole group, whatever the setting is now. One that wasn't can be put back for single volumes. [Dell PowerStore: Snapshots and Thin Clones, H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf), read 2027-01-01.
- To put it back, the group has to have the volumes that it had when the snapshot was taken. A volume that was added since has to be taken out of the group first. [Dell PowerStore: Configuring Volumes](https://dl.dell.com/topicspdf/pwrstr-cfg-vols_en-us.pdf), read 2027-01-01.
- A separate copy made from a snapshot of the group, a thin clone, always contains all its volumes, and it stays when the group is deleted. If only the group is deleted, its snapshots go with it. [Dell PowerStore: Snapshots and Thin Clones, H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf), read 2027-01-01.
- "All members of a volume group must be hosted from a single appliance." For the snapshot the array holds back the writes to all members for a moment. [Dell PowerStore: Configuring Volumes](https://dl.dell.com/topicspdf/pwrstr-cfg-vols_en-us.pdf), read 2027-01-01.
- Before putting back, PowerStore offers a snapshot of the present state, and the box for it is ticked already. Putting back is quick, because only pointers change. A timetable for snapshots is given to the group and not to a volume in it. [Dell PowerStore: Snapshots and Thin Clones, H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf), read 2027-01-01.

**Read elsewhere**

- A database writes down each change in its journal before it changes the data, so that after a crash it can work out what was half done. [PostgreSQL 18, Write-Ahead Logging](https://www.postgresql.org/docs/18/wal-intro.html), read 2027-01-01.
- If journal and data are on different disks, "the snapshots must be simultaneous". A copy from one instant looks to the database like a crash, and "this is not a problem". [PostgreSQL 17, File System Level Backup](https://www.postgresql.org/docs/17/backup-file.html), read 2027-01-01.

**Worked out from those**

- 200 bookings a second for five seconds are 1,000. In the last second 200 are made. With five pictures spread over that second they are in the data and not in the journal. With one picture at its end, 990 are complete, and the 10 under way are undone by the journal.

**Chosen for this example**

- The database with 200 bookings a second, each under way for a twentieth of a second. A whole second between the first and the last of five pictures is drawn large, so that the effect can be seen. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Five pictures one after the other give 790 whole, 10 missing and 200 half bookings, and not 600, 200 and 200. Both ways of copying now end at the same moment, so the only difference between them is the shutter.
- That a database writes its journal first was from memory in the spec. Two pages of the PostgreSQL manual now say it, and that snapshots of several disks have to be simultaneous.
- Dell's guide gives a second way out when a volume was added: take it out of the group, and the old snapshot can be put back. The step names both.
- Settled: all the volumes of a group have to be on one appliance of a cluster. Dell still gives no figure for how far apart the pictures are with the setting off, nor was the largest number of volumes found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every booking is counted once on every step
- with one shutter no booking is ever half
- the half ones are rate times the time between
- the pictures show one second or five different ones
- with one shutter a single volume never goes back alone
- a volume added since blocks putting it back in place
- the price is paid by the four good volumes

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
