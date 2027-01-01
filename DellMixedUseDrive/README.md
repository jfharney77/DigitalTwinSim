# DellMixedUseDrive

A twin of PowerEdge Mixed Use SSD. Its one idea: **A server drive that shows 3.2 TB of the flash its sister sells as 3.84: the hidden part keeps it from wearing out, so what you buy is years and not room.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMixedUseDrive.md`](../product_specs/DellMixedUseDrive.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMixedUseDrive        # backend :8360, frontend :5533
```

Trace endpoint: `GET /api/spare` (7 steps, the last 5 of them the act, `spare`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `less-on-the-label` (`#tour/less-on-the-label`); the beat before it, `a-busy-database`, carries the question.

## The act

Where the drive's flash is, in GB. The rows add to the last column on every step.

| Step | Label | Filled with data | Free for data | Kept hidden by the drive | Flash in the drive |
|---|---|---|---|---|---|
| 2 | Read Intensive, new | 0 | 3,840 | 256 | 4,096 |
| 3 | The database moves in | 3,000 | 840 | 256 | 4,096 |
| 4 | The same database on Mixed Use | 3,000 | 200 | 896 | 4,096 |
| 5 | It grows, and it no longer fits | 3,200 | 0 | 896 | 4,096 |
| 6 | A photo archive takes the first drive | 3,300 | 540 | 256 | 4,096 |

Under the map the reader sets "Drive" (2 choices) and "Data on it" (5 choices) and "Written each day" (7 choices). The page looks up one of 70 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell sells a drive with 3.84 TB under the name Read Intensive, and gives it one write a day in its title. [Dell 3.84TB SSD, Read Intensive](https://www.dell.com/en-us/shop/p/APD/345-BFRG/), read 2026-12-30.
- Dell lists a drive with 3.2 TB under the name Mixed Use, for the R470, R670, R770, R7725 and other PowerEdge servers. No price stands on the page. [Dell 3.2TB Data Center NVMe Mixed Use AG Drive E3s Gen5](https://www.dell.com/en-in/shop/dell-32tb-data-center-nvme-mixed-use-ag-drive-e3s-gen5-with-carrier/apd/345-bkfp/storage-drives-media), read 2026-12-30.
- Hidden room is a usual thing in flash drives. Dell's own example is a drive that shows 100 GB and has 28 more that it doesn't show. [Dell support, Solid state drive (SSD) FAQ](https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq), read 2026-12-30.
- "The firmware limits writes if a drive is written heavily." If a drive would wear out before its warranty ends, it slows the writing down. The article speaks of an older kind of flash. Dell's warranty for such drives in servers is three years, and with a support contract as long as the server's. [Dell support, Solid state drive (SSD) FAQ](https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq), read 2026-12-30.

**Read elsewhere**

- KIOXIA's CM7 for Dell servers: Read Intensive with 3,840 GB may be written with 7,008 TB, and Mixed Use with 3,200 GB with 17,520 TB. [KIOXIA, SSD solutions for Dell, product brief](https://americas.kioxia.com/en-ca/business/resources/product-brief/dell-oem.html), read 2026-12-30.
- That is one full write a day for five years against three. The sizes come in pairs, 1.92 and 1.6 TB, 3.84 and 3.2, 7.68 and 6.4, 15.36 and 12.8, and other KIOXIA drives for Dell have the same ones. [KIOXIA, SSD solutions for Dell, product brief](https://americas.kioxia.com/en-ca/business/resources/product-brief/dell-oem.html), read 2026-12-30.
- Of the generation before, the CM6, a reseller writes that both kinds are the same drive, "the difference being over-provisioning, not different flash". Over-provisioning means the hidden room. [Enterasource, SSD endurance: DWPD vs TBW](https://enterasource.com/blog/ssd-endurance-dwpd-vs-tbw), read 2026-12-30.
- "Mixed-use drives are typically more expensive than read-intensive drives." In the maker's own test the two were about equally fast. [KIOXIA CM7 performance brief, mixed-use against read-intensive](https://americas.kioxia.com/content/dam/kioxia/en-us/business/ssd/enterprise-ssd/asset/KIOXIA_CM7_DL385_VM_MUvsRI_Performance_Brief.pdf), read 2026-12-30.

**Worked out from those**

- Both CM7 drives are taken to hold 4,096 GB of flash, the next round size above their labels. The maker doesn't say so. Less 3,840 that leaves 256 GB hidden, and less 3,200 it leaves 896, three and a half times as much.
- At 8 TB a day, 7,008 TB last 876 days, or 2.4 years, and 17,520 TB last 2,190 days, or 6 years. Over a server's five years, one drive takes up to 3.84 TB a day and the other up to 9.6.

**Chosen for this example**

- The database of 3,000 GB that writes 8 TB a day and grows to 3,300, the photo archive that writes 0.1 TB a day, the five years of a server, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that Mixed Use costs more. The maker writes it in a brief of its own, so the twin says so. It gives no prices: two dealers' prices were read for older drives, both out of stock, and they were too far apart to mean anything.
- That both drives hold the same 4,096 GB of flash is still worked out and not read. Neither the maker's brief for Dell, its performance brief nor a test report says it. The page marks it.
- The spec's drive that is dead after two and a half years became one that has used up what its maker allows. Dell writes that such drives slow down first.
- Whether 640 GB left empty on the larger drive do the same job isn't settled. It should wear more slowly, but the number of writes that the maker allows stays the smaller one, and the page says that.
- Dell's shop pages came from stored copies of 3 December and 6 November 2026.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the flash is the total on every step
- the steps say what the spec says
- the allowed writes are the makers writes a day for five years
- the years at eight terabytes a day
- where the choice turns
- the hidden part never depends on what is stored
- data past the label is refused whatever is hidden
- the drawn squares are the flash

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
