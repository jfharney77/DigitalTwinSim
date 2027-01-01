# PowerScale A3100: lets you pull out four disks to change one, because no two of the four belong together

- **Twin:** [`DellPowerScaleA3100/`](../DellPowerScaleA3100/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleH710` compares a hybrid and an archive node on the same disks. `DellPowerScale` works out how likely it is to lose data, with groups of disks as given. This one shows how the groups are laid out, and why it matters to the person with the screwdriver.

## The idea

Eighty large disks stand in a box four units high. There is no way to reach each of them from the front, so they lie in drawers, four in a row, one behind the other. When one disk dies, you pull out its drawer, and the three others in it go off as well. That sounds careless in a store that survives the loss of two disks. The trick is in the lists. The disks of a node are sorted into four groups, and each file lives in one group only. Every drawer holds one disk from each. So the open drawer takes four disks away and no group misses more than one. To the data it looks like four small losses in four separate places.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Four nodes in 4 rack units, 20 disks to a node, 80 in all, up to 24 TB each. Up to 1.9 PB. At least four nodes | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/powerscale-a3100), stored copy of 2026-12-18) |
| One processor with 8 cores and one or two SSDs as a cache in each node | read from the same page |
| Five drawers to a node, with three or four disks in each | read from Dell, summarised, for the generation before ([platform update](https://www.dell.com/en-us/infohub/articles/powerscale-platform-update)) |
| "Each drive in a disk sled belongs to a separate disk pool" | read in a Dell engineer's blog, summarised ([hardware resilience](http://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/)) |
| The parts of the system itself are kept twice, and never both in one drawer | read in the same blog |
| Two nodes that stand next to each other keep a copy of each other's newest writes | read in the same blog |
| The usual protection survives two disks or one node in a group | from memory. The twin `DellPowerScale` has the details |

**Added up:** 5 drawers x 4 disks = 20 for a node. In 4 groups that is 5 disks of every node in each group. Across four nodes a group has 20.

## The picture

- **The box from the left:** [Dell's page](https://www.dell.com/en-us/shop/ipovw/powerscale-a3100), [the picture](https://i.dell.com/assetlink/img/global/storage-powerscale-a3100-black-bestof-500-ng-dl1frgz-large.png).
- **Another view:** [the same page](https://www.dell.com/en-us/shop/ipovw/powerscale-a3100), [picture named after the A300](https://i.dell.com/is/image/DellContent/content/dam/images/products/storage/powerscale/a300/dellemc-powerscale-a300-00015lf.psd?fmt=png-alpha&wid=4338&hei=1659), so check which model it shows.

The addresses come from Dell's page; the pictures were not looked at. Pair the twenty drawer fronts and the display. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The box from above, drawn long: **twenty drawers side by side, five to a node, with four disks one behind the other**. The disks have **four colours, and every drawer shows each colour once, always in the same order**. A drawer can be pulled out towards the reader. At the back the four nodes, in pairs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `drawer`. **Ledger:** disks of one node: in place, away. The total is 20 on every step. Beside it: the most that any one group is missing.

| Step | What happens | In place / away | Worst group misses |
|---|---|---|---|
| 1 | All is well | 20 / 0 | 0 |
| 2 | One disk dies. Its content is made again on the others | 19 / 1 | 1 |
| 3 | The drawer is pulled out. Three healthy disks go off with it | 16 / 4 | 1 |
| 4 | A new disk is in, and the drawer is closed after two minutes | 20 / 0 | 0 |
| 5 | A box as one might build it without thinking, with one group to a drawer. The drawer is pulled out | 16 / 4 | 4 |

Step 3 makes the claim: four disks away, and no group worse off than before. Step 5 has the same ledger, and there the files in that group cannot be read. The cost is discipline. While one drawer is open, a second one must stay shut.

## Components, builds and tour

- **Categories:** drawers and disks, groups, protection levels, nodes and their pairs, cache, newest writes in memory, network, sorting old files here from faster nodes, lights that show which drawer.
- **Builds:** A broadcaster with forty years of film and one technician. A hospital that must keep scans for thirty years, and wants a second box in another building as well, because no drawer helps against fire.
- **Signature step:** `one-of-each-colour`
- **Question:** The store survives two lost disks. You pull out a drawer with four. What happens? A: files are lost. B: nothing. C: it stops until the drawer is back. Answer: B.

## Tests that only this twin has

- Disks add to 20 on every step.
- No drawer holds two disks of one group, in any node.
- With one drawer open no group misses more than one disk through it.
- Two open drawers in different nodes make two missing in every group. The engine warns before the second one.

## Open questions

- Whether the A3100 has the same five drawers. It is inferred from the disks and from the model before it.
- How long a drawer may stay open before the store starts to make its content again. Dell's service guide should say, and it was not opened.
- What the store does when a disk in the open drawer is written to in the meantime. The page needs one sentence on it.
