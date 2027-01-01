# DellXCCoreXC770

A twin of XC Core XC770. Its one idea: **A server for a Nutanix cluster that keeps a virtual machine's data on its own disks: when the machine moves, the data stays behind and only what is asked for follows, once.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellXCCoreXC770.md`](../product_specs/DellXCCoreXC770.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellXCCoreXC770        # backend :8279, frontend :5452
```

Trace endpoint: `GET /api/settling-in` (7 steps, the last 5 of them the act, `settling-in`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-data-comes-after` (`#tour/the-data-comes-after`); the beat before it, `the-move`, carries the question.

## The act

Where the machine's data is, in GB. The rows add to the last column on every step.

| Step | Label | On the server it runs on | Only on other servers | All of its data |
|---|---|---|---|---|
| 2 | It has always lived on A | 1,000 | 0 | 1,000 |
| 3 | It moves to B in a minute | 333 | 667 | 1,000 |
| 4 | After a day of work | 466 | 534 | 1,000 |
| 5 | After a month, and it stops there | 700 | 300 | 1,000 |
| 6 | B breaks down, and it begins again | 333 | 667 | 1,000 |

Under the map the reader sets "Servers in the cluster" (5 choices) and "Opened since the move" (7 choices). The page looks up one of 35 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The XC Core XC770 is a 2U rack server with two Intel Xeon 6 processors, 32 memory slots and room for 16 E3.S drives at the front. [Dell support, XC Core XC770 overview](https://www.dell.com/support/product-details/en-ge/product/dell-xc770-core/overview), read 2026-12-30.
- Up to 245 TB in one XC770. XC Core is "Nutanix-ready" and leaves a choice in licensing. XC Plus comes with the Nutanix licences in the box. [Dell XC Family page](https://www.dell.com/en-us/dt/converged-infrastructure/xcseries/index.htm), read 2026-12-30.
- The same machine as XC Plus runs alone or in a standard cluster of three servers and up. [Dell XC Plus spec sheet](https://www.delltechnologies.com/asset/en-in/products/converged-infrastructure/technical-support/xc-plus-spec-sheet.pdf), read 2026-12-30.

**Read elsewhere**

- "If the VM is writing data, it is written to the node where the VM resides", and a copy is stored on another server. The copies are distributed over the whole cluster. Three copies are an option. [Nutanix, How Nutanix gains performance and scalability with data locality](https://www.nutanix.com/blog/how-nutanix-gains-performance-and-scalability-with-data-locality), read 2026-12-30.
- After a move not all the data is at the new server at once. A read from elsewhere is noticed, and that piece is brought over. [Nutanix, How Nutanix gains performance and scalability with data locality](https://www.nutanix.com/blog/how-nutanix-gains-performance-and-scalability-with-data-locality), read 2026-12-30.
- "The system localizes remote reads only when they occur (at a 1MB granularity)." Whole disks are never moved. The only remote reads are of pieces with no copy on the local server. [Josh Odgers, articles on data locality](https://www.joshodgers.com/tag/data-locality/), read 2026-12-30.
- Pieces that are never read are "never pulled across the network". New writes go to the new server at once. [Open Exam Prep, Data locality mechanics](https://open-exam-prep.com/study-guides/nutanix-nca/ch-04-storage-fabric/data-locality-ilm), read 2026-12-30.

**Worked out from those**

- The second copies lie spread over the other three servers, so a third of the data, 333 GB, happens to be on whichever one the machine moves to.
- Of what the machine touches after the move, two thirds have to come over the network. 200 GB on the first day bring 133, and 550 GB in a month bring 367: 333 + 367 = 700 at home, and 300 that nobody has opened.
- There are always two copies, so when a piece settles on the new server an old copy is given up. The twin lets the server that the machine left give it up. The pages read don't say which one does. It decides how much is waiting on the third server when the second one fails.

**Chosen for this example**

- One virtual machine with 1,000 GB, a cluster of four servers, and how much the machine reads in a day and in a month.
- The two firms on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether copies that lie on the new server by chance count as home. They do: only pieces with no copy on the local server are read over the network.
- The spec left open how many servers a group needs. Dell's sheet for the same machine as XC Plus says one alone, or three and up, so the panel starts at three.
- The spec gives 333 GB at home again after the breakdown and doesn't say why. It needs an assumption about which old copy is given up, and the twin names it.
- 245 TB and the number of servers come from pages that list the XC770 as XC Plus. The box is the same, and the licence is what differs.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the thousand gigabytes are all there on every step
- without a read nothing moves
- what was touched is always at home and all of it only when all was opened
- two thirds of a day and of a month come over the network
- there are two copies of everything before and after settling in
- a dead server leaves a whole set on the others

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
