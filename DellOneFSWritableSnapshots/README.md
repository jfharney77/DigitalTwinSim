# DellOneFSWritableSnapshots

A twin of OneFS writable snapshots. Its one idea: **Ten testers who each get ten terabytes of their own out of the same ten: only what they change takes room, and the old state can't be thrown away until the last of them has finished.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSWritableSnapshots.md`](../product_specs/DellOneFSWritableSnapshots.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSWritableSnapshots        # backend :8404, frontend :5577
```

Trace endpoint: `GET /api/ten-readers` (7 steps, the last 5 of them the act, `ten-readers`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-whole-library-and-three-sheets` (`#tour/a-whole-library-and-three-sheets`); the beat before it, `they-start-writing`, carries the question.

## The act

What the testers see, in TB. The rows add to the last column on every step.

| Step | Label | Copied in full | Written by themselves | Borrowed | All that they see |
|---|---|---|---|---|---|
| 2 | Ten real copies | 100 | 0 | 0 | 100 |
| 3 | Ten folders that are empty | 0 | 0 | 100 | 100 |
| 4 | Each has changed 3% | 0 | 3 | 97 | 100 |
| 5 | Weeks later, and nobody has tidied up | 0 | 3 | 97 | 100 |
| 6 | All thrown away and made anew | 0 | 0 | 100 | 100 |

Under the map the reader sets "Testers" (5 choices) and "Each has changed" (6 choices) and "The original since then" (3 choices). The page looks up one of 90 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Making one copies nothing. It needs a snapshot that exists already, and a new, empty place for the folder. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2026-12-30.
- What hasn't been changed is read from the snapshot beneath. In Dell's example the copy of a file "only consumes five physical blocks, as compared with 18019 blocks in the original file." [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- "Metadata will be consumed in full for each file and directory in a snapshot." So names and properties are written anew for every folder, as its files are looked at. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- "The read-only source snapshot will be locked for the entire life cycle of a writable snapshot." Deleting the writable one takes the lock off. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- "Writable snapshots cannot be refreshed from a newer read-only source snapshot." For newer data one makes a new one. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- No snapshot can be taken of one, and it can't be sent to another cluster with SyncIQ or backed up over NDMP. Deduplication doesn't work on it. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- They are deleted by hand, one at a time, and the cluster then clears them away in a job of its own. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- The same paper names two limits: "up to thirty active writable snapshots" on a cluster by default, and in another place a default of 1,024 that it advises against changing. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.
- It came with OneFS 9.3, and it is used by command or through the programming interface. The web page has no buttons for it. [Dell PowerScale OneFS: Writable Snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots), read 2027-01-01.

**Worked out from those**

- Ten testers see ten times 10 TB, which is 100 TB. 3% of that are 3 TB. With the original that makes 13 TB on the disks, and with ten real copies it would be 110. Once all of the original has been rewritten, the old 10 TB are extra, which makes 23. Names and properties, and the room that the cluster uses for protection, aren't counted.
- At one gigabyte a second, an example, copying 100 TB takes about 28 hours.

**Chosen for this example**

- The folder of 10 TB, the ten testers who each change 3%, and an original in which everything is new after some weeks. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour asks how much is on the disks after ten people have worked, and not how to bring a folder up to date, because the question has to lead to the signature step. That there is no refresh is told in the last beat.
- Dell's paper still gives both 30 and 1,024 as the default limit. The twin names both and doesn't choose.
- How much the names and properties weigh isn't given for a whole folder. They are left out of the sums, and the page says so.
- Whether newer versions have buttons in the web page wasn't found. The paper says 9.3 and later, without them.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the testers see 100 tb on every step
- a hundred are seen and three exist
- nothing that a tester writes reaches the original
- the disks never get emptier because a tester writes
- the old state stays locked while a folder is there and grows into a copy
- for one tester and a long time a real copy is smaller
- dells example stores five blocks of 18019

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
