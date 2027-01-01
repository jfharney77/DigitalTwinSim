# DellOneFSSmallFiles

A twin of PowerScale Small File Storage Efficiency. Its one idea: **A nightly job that packs many small files into large boxes, because a small file is kept three times and a box needs only about a quarter extra for protection: no file gets smaller, and there is more room.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSSmallFiles.md`](../product_specs/DellOneFSSmallFiles.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSSmallFiles        # backend :8370, frontend :5543
```

Trace endpoint: `GET /api/pack` (7 steps, the last 5 of them the act, `pack`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-smaller-more-room` (`#tour/nothing-smaller-more-room`); the beat before it, `ten-million`, carries the question.

## The act

Where 720 GB of disk space go, in GB. The rows add to the last column on every step.

| Step | Label | The files themselves | Copies and protection | Holes | Free | All the disk space |
|---|---|---|---|---|---|---|
| 2 | Ten million small files have arrived | 240 | 480 | 0 | 0 | 720 |
| 3 | A night later they are packed | 240 | 60 | 0 | 420 | 720 |
| 4 | A quarter of them is deleted | 180 | 60 | 60 | 420 | 720 |
| 5 | The holes are closed | 180 | 45 | 0 | 495 | 720 |
| 6 | The copy in another town isn't packed | 180 | 360 | 0 | 180 | 720 |

Under the map the reader sets "Stored are" (2 choices) and "Deleted since" (7 choices) and "Jobs that have run" (3 choices). The page looks up one of 42 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Files smaller than 128 KB are unable to fill a stripe unit, so are mirrored rather than FEC protected." Mirrored means kept as whole copies. Dell's example is a file of 24 KB that takes 72 KB with two more copies. This and the next six facts were read in a copy of the paper from 2026-11-04. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- Packed files lie in containers, which are protected by calculated pieces. That will "typically provide storage efficiency of 80% or greater". [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- Only files that haven't been touched for a while are packed, 24 hours unless somebody changes it. The nightly job for this runs at 10 pm by default. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- As delivered it packs files of up to about 1 MB. Dell calls a file small below 512 KB. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- Deleting and overwriting leave holes in the containers. The job that closes them is switched off as delivered. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- "This is a storage efficiency product, not a performance product." Reading a packed file takes a little longer. No figure is given. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- When SyncIQ copies files to another cluster they travel unpacked, and packing has to be set up there as well. A file so small that it fits into its own directory entry isn't packed at all. [Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-30.
- Packing needs no license. A packed file isn't looked at by the system's inline search for duplicates. [Dell Info Hub, PowerScale OneFS Data Reduction and Storage Efficiency](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-data-reduction-and-storage-efficiency), read 2026-12-30.

**Worked out from those**

- Ten million times 24 KB are 240 GB. Three copies are 720. Packed, 240 GB are eight tenths of 300, so 60 are protection. With a quarter deleted, 180 GB lie in boxes that still take 300. Closed up they take 225.
- Unpacked files give all three copies back when they are deleted, and packed ones give nothing back until the boxes are tidied. So if more than 58 percent is deleted and nobody tidies, packing has cost room.

**Chosen for this example**

- Ten million files of 24 KB, a quarter of them deleted a year later, a second cluster of the same size, and ten slices to a container. How many slices there really are depends on the number of nodes and on the level of protection.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The ledger has four rows and not three. Protection and holes are kept apart, because one is wanted and the other isn't.
- The spec wasn't sure whether files are packed up to 512 KB or 1 MB. The paper's default is about 1 MB, and 512 KB is its definition of a small file.
- The spec asked for which files packing is worth it when tiny ones can live in their directory entry. Dell's paper says that such files are left out of the packing. How small they have to be was not found.
- The panel under the map shows a turning point that the spec doesn't have: from 58 percent deleted, untidied boxes take more room than three copies would.
- How much longer reading takes, and whether the gain adds to compression on all-flash nodes, is still open. The twin makes no claim about it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the disk space is the same on every step
- packing never changes the files themselves
- deleting frees nothing until the holes are closed
- the second cluster has three copies again
- untidied boxes lose against copies from 58 percent
- eighty percent of a box is files and every square is a whole one

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
