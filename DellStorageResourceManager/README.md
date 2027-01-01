# DellStorageResourceManager

A twin of Storage Resource Manager. Its one idea: **A program that asks the array and the server about the same terabyte: one knows what was given away, the other what is used, and between the two answers lies the space nobody missed.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellStorageResourceManager.md`](../product_specs/DellStorageResourceManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellStorageResourceManager        # backend :8270, frontend :5443
```

Trace endpoint: `GET /api/both-ends` (7 steps, the last 5 of them the act, `both-ends`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `given-is-not-used` (`#tour/given-is-not-used`); the beat before it, `nearly-full`, carries the question.

## The act

Where the disks are, in TB. The rows add to the last column on every step.

| Step | Label | Kept for protection | Not handed out | Handed out and empty | Written | All disks |
|---|---|---|---|---|---|---|
| 2 | Only the arrays are asked | 200 | 100 | 0 | 700 | 1,000 |
| 3 | The servers are asked as well | 200 | 100 | 300 | 400 | 1,000 |
| 4 | The quiet volumes are taken back | 200 | 160 | 240 | 400 | 1,000 |
| 5 | Every department gets a bill | 200 | 300 | 100 | 400 | 1,000 |
| 6 | Finance looks for its volume | 200 | 280 | 120 | 400 | 1,000 |

Under the map the reader sets "Take back what was quiet for" (4 choices) and "Bills to the departments" (2 choices) and "The arrays set space aside" (2 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- It gathers capacity, speed and settings, and does "capacity planning and chargeback reporting for Dell and multivendor storage environments". [Dell Storage Resource Manager](https://www.dell.com/en-au/lp/dt/storage-resource-manager), read 2026-12-30.
- It shows the way "end to end", from a program over the server to the storage. It shows "where you can reclaim unused storage (LUNs with no IOPs, unmasked LUNs)": volumes that nobody reads or writes, and volumes that no server can see. [Dell EMC Storage Resource Manager data sheet](https://www.delltechnologies.com/asset/en-mk/products/storage/technical-support/h12350-storage-resource-management-suite-ds.pdf), read 2026-12-30.
- The bill for a volume is "calculated per LUN capacity", at a price for each class of storage, usually once a day. [Dell KB 000183385, SRM Chargeback Reporting](https://www.dell.com/support/kbdoc/en-ie/000183385/srm-chargeback-reporting), read 2026-12-30.
- Version 5.1 is current, with guides from 2025, and no end of life is given. [Dell KB 000308274, SRM 5.1 documentation index](https://www.dell.com/support/kbdoc/000308274/dell-srm-storage-monitoring-and-reporting-5-1-x-x-product-documentation-index), read 2026-12-30.

**Read elsewhere**

- A customer wrote in Dell's forum in 2014 that the report on volumes without reading or writing looked at the past month unless told otherwise, and that each find has to be looked into. [Dell Community, Reclaiming Storage Resources](https://www.dell.com/community/en/conversations/vipr/reclaiming-storage-resources/647f492cf4ccf8a8de1896cd), read 2026-12-30.

**Worked out from those**

- 200 + 100 + 300 + 400 is 1,000 TB. Of the 700 TB handed out 300 are empty, which is 43%.
- The arrays here set disk space aside when they hand it out. Many newer ones take up space only when something is written. Then the empty part is a promise and takes no disks, and the panel under the map can show that kind.

**Chosen for this example**

- The company: 1,000 TB of disks with 200 for protection, 700 handed out and 400 written, split between four departments. So are the quiet volumes, the space handed back and the price of 20 dollars for a TB each month.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's four totals were split into four departments whose figures add to them, so that the map can show who holds the empty space.
- The quiet 60 TB hold no data, because the spec counts them as empty. Finance needs its 20 TB as a work area at the year's end, so it loses time and no data. A quiet volume with data in it would first have to be copied.
- The three months of quiet stay invented. The only figure found, one month, is from a forum post of 2014. The 5.1 user guide has a chapter on taking space back, and its text could not be read.
- The spec asked for newer arrays that store only what is written. The act shows the older kind and says so, and the panel offers both.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rows are the story
- asking the servers changes nothing on the disks
- the map has a square for every ten terabytes
- volumes go back only after a person said yes
- only empty space can be taken back
- an empty terabyte costs as much as a full one

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
