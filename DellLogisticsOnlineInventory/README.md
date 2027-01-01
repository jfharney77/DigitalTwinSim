# DellLogisticsOnlineInventory

A twin of Logistics Online Inventory Solution. Its one idea: **A cupboard of spare parts on your own site: the repair happens in minutes and the waiting comes afterward, for the shelf, as long as somebody scans every part out.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLogisticsOnlineInventory.md`](../product_specs/DellLogisticsOnlineInventory.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLogisticsOnlineInventory        # backend :8313, frontend :5486
```

Trace endpoint: `GET /api/shelf` (7 steps, the last 5 of them the act, `shelf`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-van-drives-to-the-cupboard` (`#tour/the-van-drives-to-the-cupboard`); the beat before it, `twenty-times-a-year`, carries the question.

## The act

Where the part was when it was needed, in faults. The rows add to the last column on every step.

| Step | Label | On the shelf | Never kept there | Should have been there, and wasn't | Faults in the year |
|---|---|---|---|---|---|
| 2 | A year without the cupboard | 0 | 20 | 0 | 20 |
| 3 | A year with it: the van drives to the cupboard | 15 | 5 | 0 | 20 |
| 4 | A year in a hurry | 11 | 5 | 4 | 20 |
| 5 | The servers changed, the cupboard didn't | 4 | 16 | 0 | 20 |
| 6 | The list is made again | 16 | 4 | 0 | 20 |

Under the map the reader sets "Faults the list was made to cover" (4 choices) and "Parts taken without a scan" (4 choices) and "Servers replaced since" (5 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Spare parts lie on the customer's own site, in any place the customer picks, and a program on the web shows what is there. [Dell, Logistics Online Inventory Solution data sheet](https://www.delltechnologies.com/asset/en-ca/services/support/technical-support/logistics-online-inventory-solution-ds.pdf), read 2026-12-30.
- Dell recommends what to keep and helps to set up and fill the store. [Dell, Logistics Online Inventory Solution data sheet](https://www.delltechnologies.com/asset/en-ca/services/support/technical-support/logistics-online-inventory-solution-ds.pdf), read 2026-12-30.
- The order of a repair: the customer scans the new part out, fits it and sends the broken one back. Dell then sends another by itself, and the customer scans that one in. [Dell, Logistics Online Inventory Solution data sheet](https://www.delltechnologies.com/asset/en-ca/services/support/technical-support/logistics-online-inventory-solution-ds.pdf), read 2026-12-30.
- The service is on Dell's page of special services for data centers, with a link to its data sheet of May 2020. [Dell, Specialty Support Services for Infrastructure](https://www.dell.com/en-us/lp/specialty-support-services-for-infrastructure), read 2026-12-30.

**Worked out from those**

- The hours of a year are the repairs from the shelf times one hour, plus all the others times five.
- When 15 of every 20 servers are replaced, a list that covered 15 faults covers a quarter of that: 3.75, taken as 4.

**Chosen for this example**

- 20 faults in a year, 20 compartments, one hour for a repair with the part on the shelf and five with a van. The first list covers 15 of the 20 faults and the renewed one 16. Four parts are taken without a scan. Real figures depend on the site.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question on the tour is about who waits for the van, because it stands right before the beat that answers it. The spec's question about the forgotten scan became the text of the beat after that.
- The 4 faults still covered by the old list are worked out from 15 of 20 servers replaced, so that the panel can play with it.
- Dell's sheet doesn't say who owns the parts, what the service costs, or whether the returned broken part would give a forgotten scan away. The twin says so where it matters.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the years faults are twenty on every step
- hours follow from one and five and nothing else
- the list only changes when something is scanned
- a part for a server that has gone mends nothing
- with a cupboard the van drives to it and without one to the server
- every answer of the panel keeps the twenty

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
