# DellPowerScaleA3100

A twin of PowerScale A3100. Its one idea: **A storage box whose disks lie four to a drawer: pulling a drawer to change one disk takes four away, but each belongs to a different group, so every group misses one, can bear another, and all files stay readable.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleA3100.md`](../product_specs/DellPowerScaleA3100.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleA3100        # backend :8264, frontend :5437
```

Trace endpoint: `GET /api/drawer` (8 steps, the last 6 of them the act, `drawer`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-of-each-colour` (`#tour/one-of-each-colour`); the beat before it, `one-dead`, carries the question.

## The act

Where the 80 disks are, in disks. The rows add to the last column on every step.

| Step | Label | In place | Healthy, in an open drawer | Dead | Disks in the box |
|---|---|---|---|---|---|
| 2 | All is well | 80 | 0 | 0 | 80 |
| 3 | One disk dies | 79 | 0 | 1 | 80 |
| 4 | The drawer is pulled out | 76 | 3 | 1 | 80 |
| 5 | And now another disk dies | 75 | 3 | 2 | 80 |
| 6 | The same bad luck in a careless box | 75 | 3 | 2 | 80 |
| 7 | One drawer at a time | 79 | 0 | 1 | 80 |

Under the map the reader sets "A drawer holds" (2 choices) and "Open drawers" (6 choices) and "Dead disks of group A in node 4" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Four nodes in one box four units high, 20 hard disks to a node, one processor with 8 cores and one or two SSDs in each. The box holds up to 1.9 PB. The smallest cluster is four nodes and the largest 252. [Dell PowerScale A3100](https://www.dell.com/en-us/shop/ipovw/powerscale-a3100), read 2026-12-30.
- Boxes of this kind have five drawers to a node, with three or four disks in each. The A3000, the model before, is the deep version with 80 disks to a box. [Dell Info Hub, PowerScale platform update](https://www.dell.com/en-us/infohub/articles/powerscale-platform-update), read 2026-12-30.
- The groups are spread over all five drawers of each node. By default a group withstands the loss of two disks or of one whole node. [Dell PowerScale OneFS technical overview](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-technical-overview), read 2026-12-30.
- When a disk fails, the store starts by itself to write its content again on the free space of the others. The disk can be replaced once that is done. [Dell Info Hub, OneFS SmartFail](https://www.dell.com/en-us/infohub/articles/onefs-smartfail), read 2026-12-30.
- The system marks the rule that it suggests for each group of nodes, and sets it by itself in most cases. Dell's paper says that disks of 16 and 20 TB take much longer to write again, which makes a second failure in the meantime more likely. In its example 80 nodes run with a stronger rule: three disks, or one node and one disk. The twin uses the usual one. [Dell PowerScale OneFS, high availability and data protection](https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas), read 2026-12-31.
- On nodes with very many hard disks the SSDs can keep nothing but the lists that describe the files, so that folders open quickly. [Dell PowerScale OneFS best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices), read 2026-12-31.
- A rule moves files between kinds of nodes by itself, and the folders stay as they were. [Dell PowerScale OneFS technical overview](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-technical-overview), read 2026-12-31.
- The message about a dead disk names the node, the drawer and the slot. With the old version 8.1.2 the slot could be wrong. [Dell KB 000058568, wrong drive sled slot number in the replacement alert](https://dell.com/support/kbdoc/000058568/isilon-gen-6-wrong-drive-sled-slot-number-reported-for-sys-disk-wrong-att), read 2026-12-31.

**Read elsewhere**

- "Each drive in a disk sled belongs to a separate disk pool." The parts of the system itself are kept twice and never both in one drawer. The blog names the A3100 among these machines. [Unstructured Data Tips, PowerScale H and A-series journal mirroring and hardware resilience](https://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/), read 2026-12-30.
- The nodes work in pairs. The two of a pair keep a copy of each other's newest writes. [Unstructured Data Tips, PowerScale H and A-series journal mirroring and hardware resilience](https://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/), read 2026-12-30.
- In 2025, 1.36% of the hard disks in one large company's computer centers failed. [Backblaze, Drive Stats for 2025](https://www.backblaze.com/blog/backblaze-drive-stats-for-2025/), read 2026-12-31.

**Worked out from those**

- 1.36% of 80 disks is about one a year.
- 20 disks in 5 drawers are 4 to a drawer. One of each group in every drawer makes 4 groups with 5 disks in each node, and 20 in the whole box. 80 disks of 24 TB are 1,920 TB before protection. The page's other sizes for a box, 960 TB, 1.28 PB and 1.6 PB, come to disks of 12, 16 and 20 TB.

**Chosen for this example**

- The disk that dies, the second one that dies at the worst moment, the two minutes the drawer is open, the careless box to compare with, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In the spec a careless box loses files as soon as one drawer is out. By Dell's rule it wouldn't: four disks of one group in one node are no worse than the loss of that node, which the rule covers. What it loses is every reserve. So the twin lets a second disk die in another node while the drawer is open. The real box goes on, and the careless one stops reading that group.
- The ledger counts the 80 disks of the box and not the 20 of one node, because the second disk that dies is in another node.
- A group is a row on the map and not a color, since a color already says whether a disk is in place, out or dead.
- Dell's page for the A3100 doesn't mention drawers. Five to a node comes from Dell's articles on this kind of box, and four disks in each from dividing 20 by 5.
- Open: how long a drawer may stay open before the store starts to write its content again elsewhere. No page that could be read gives a time. The two minutes are the twin's own.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the disks add to 80 on every step
- the drawers hold every disk once
- no drawer holds two disks of one group
- one open drawer takes one disk from each group
- two drawers in different nodes take every group to the limit
- the careless box has the same ledger and cannot read a group
- a whole node may be away
- the panel agrees with the story

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
