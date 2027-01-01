# DellPERCPatrolRead

A twin of PERC Patrol Read. Its one idea: **A weekly reading of every disk that finds bad spots while the other disks can still mend them: the same spot found after a disk has died can't be put right any more.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPERCPatrolRead.md`](../product_specs/DellPERCPatrolRead.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPERCPatrolRead        # backend :8380, frontend :5553
```

Trace endpoint: `GET /api/walk` (7 steps, the last 5 of them the act, `walk`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `found-while-everyone-is-well` (`#tour/found-while-everyone-is-well`); the beat before it, `the-worst-day`, carries the question.

## The act

The twelve bad spots, in spots. The rows add to the last column on every step.

| Step | Label | Mended | Still unknown | Can't be mended any more | Spots gone bad in three years |
|---|---|---|---|---|---|
| 2 | Three years in which nobody looks | 0 | 12 | 0 | 12 |
| 3 | One disk dies, and every row is needed | 0 | 0 | 12 | 12 |
| 4 | The same three years, with a walk every week | 11 | 1 | 0 | 12 |
| 5 | The same dead disk, and one spot lost | 11 | 0 | 1 | 12 |
| 6 | The last one takes another disk | 12 | 0 | 0 | 12 |

Under the map the reader sets "The walk" (5 choices) and "The array" (2 choices) and "Disks that die" (3 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "By default, patrol read automatically runs every seven days on configured SAS and SATA hard drives." It "scans and resolves potential problems". [Dell PERC 10 User's Guide](https://dl.dell.com/topicspdf/perc10_ug_en-us.pdf), read 2026-12-30.
- The guide for the next generation, PERC 11, says the same. [Dell PERC 11 User's Guide, in German](https://dl.dell.com/topicspdf/perc11_ug_de-de.pdf), read 2026-12-30.
- It reads disks that belong to an array, and their spare disks. Others it leaves out. [Dell PERC 10 User's Guide](https://dl.dell.com/topicspdf/perc10_ug_en-us.pdf), read 2026-12-30.
- If the server has much to do, the walk takes less for itself, so that the work comes first. [Dell article SLN292303, Patrol Read on PERC controllers](https://www.dell.com/support/article/SLN292303), read 2026-12-30.
- It can run by itself, only when somebody starts it, or not at all. [Dell article SLN292303, Patrol Read on PERC controllers](https://www.dell.com/support/article/SLN292303), read 2026-12-30.
- It doesn't run on a disk that is being rebuilt or checked in another way. [Dell article SLN292303, Patrol Read on PERC controllers](https://www.dell.com/support/article/SLN292303), read 2026-12-30.
- If the same row can't be read on more than one disk, what was in that row is lost. A PERC can still finish the rebuild and mark such a place. Dell calls it a puncture, or "rebuild with errors". [Dell article 000139251, double faults and punctures in RAID arrays, changed 1 May 2026](https://www.dell.com/support/kbdoc/en-hk/000139251/poweredge-como-corrigir-falhas-duplas-e-perfura%C3%A7%C3%B5es-em-arrays-raid?lang=en), read 2026-12-30.
- In RAID 5 every row holds enough to work out what one failed disk held, and in RAID 6 enough for two. [Dell article 000128635, the different RAID levels](https://www.dell.com/support/kbdoc/en-us/000128635), read 2026-12-31.

**Read elsewhere**

- "Patrol Read is not necessary on SSD and is disabled by default." [Dell PERC H310 User's Guide, page 21 (copy at manualslib.com)](https://www.manualslib.com/manual/692159/Dell-H310.html?page=21), read 2026-12-30.
- Patrol Read mends a bad spot by writing what should stand there once more: on a mirror it takes it from the other disk, and in RAID 5 and 6 it is worked out from the rest of the row. Written by IBM about controllers of its own. [IBM support, Patrol Read and a medium error on a mirror](https://www.ibm.com/support/pages/854688), read 2026-12-31.

**Worked out from those**

- Twelve spots in three years are one every three months. If the disks are read every seven days, a spot is three and a half days old on average when it is found. Without the walk it would be a year and a half.
- With the walk, at most the spots of the last seven days are unknown. In a week taken at random that is usually none. The story takes a week in which one had just come.

**Chosen for this example**

- Eight disks, twelve bad spots, where they lie, and the two customers. The disk that dies is the one without a spot, since a spot on it would be worked out with the rest.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature step is the walk while every disk is well, and not the dead disk after it. The step's name says exactly that, and it is the answer to the question. The dead disk with one spot lost comes right after it, as the proof and the limit.
- All twelve spots lie on the seven disks that stay. A spot on the dead disk would be worked out with the rest of it, so it could never be lost.
- Each spot has a row to itself. Two in the same row would be lost in RAID 5 even with every disk alive.
- The spec asks whether the newest controllers still do this by default. The guides for PERC 10 and 11 say so. In the guide for PERC 12 and 13 nothing about it could be opened. The PERC 13 in the neighbouring twin takes only NVMe drives, which aren't hard disks, so this twin speaks of controllers with hard disks.
- How long a walk takes over very large disks was not found. The options say what follows if it doesn't get done in a week.
- Whether the controller reports what it has mended was not found either, and the twin doesn't say that it does.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twelve spots in every case
- the five steps of the story
- nothing is lost while no disk has died
- after a walk no unknown spot is older than the time between walks
- with raid 5 and a dead disk every spot not found before is lost
- the map puts each spot in the dust in a row of its own and none on the dead disk

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
