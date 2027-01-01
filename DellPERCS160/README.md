# DellPERCS160

A twin of PERC S160. Its one idea: **RAID made by a program on the server's own processor: every write goes to two drives with no card to buy, and as delivered it says done only when the drives have it, because its memory forgets in a power cut.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPERCS160.md`](../product_specs/DellPERCS160.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPERCS160        # backend :8331, frontend :5504
```

Trace endpoint: `GET /api/mirror` (8 steps, the last 6 of them the act, `mirror`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `never-believes-more-than-is-true` (`#tour/never-believes-more-than-is-true`); the beat before it, `the-word-done`, carries the question.

## The act

Where the thousand writes lie, in writes. The rows add to the last column on every step.

| Step | Label | On both drives | On one drive only | On neither | Writes that the program sent |
|---|---|---|---|---|---|
| 2 | As delivered, "done" comes after the drives | 1,000 | 0 | 0 | 1,000 |
| 3 | The power fails | 996 | 4 | 0 | 1,000 |
| 4 | A check makes both halves equal | 1,000 | 0 | 0 | 1,000 |
| 5 | "Done" is said early, for speed | 950 | 0 | 50 | 1,000 |
| 6 | The power fails again | 950 | 0 | 50 | 1,000 |
| 7 | The same cut with a battery supply | 1,000 | 0 | 0 | 1,000 |

Under the map the reader sets ""Done" is said" (3 choices) and "The power" (3 choices) and "Writes not finished" (3 choices). The page looks up one of 27 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "The PERC S160 uses part of system memory for cache." As delivered it writes straight through to the drives. [Dell PERC S160 User's Guide, Virtual disk cache policies](https://www.dell.com/support/manuals/en-us/poweredge-r660/perc_s160_ug1/virtual-disk-cache-policies?guid=guid-c07b48f8-51a7-466d-963c-6977e1201a3f&lang=en-us), read 2026-12-30.
- "To enable Write Back (WB), a UPS is recommended." Write Back is the early "done", and a UPS is a battery supply for the whole server. [Dell PERC S160 User's Guide, Virtual disk cache policies](https://www.dell.com/support/manuals/en-us/poweredge-r660/perc_s160_ug1/virtual-disk-cache-policies?guid=guid-c07b48f8-51a7-466d-963c-6977e1201a3f&lang=en-us), read 2026-12-30.
- For NVMe drives these settings can't be chosen at all. [Dell PERC S160 User's Guide, Virtual disk cache policies](https://www.dell.com/support/manuals/en-us/poweredge-r660/perc_s160_ug1/virtual-disk-cache-policies?guid=guid-c07b48f8-51a7-466d-963c-6977e1201a3f&lang=en-us), read 2026-12-30.
- The sheet for the newer rack servers lists only cards and the BOSS boot module as storage controllers, and no software RAID. [Dell PowerEdge rack series spec sheet, June 2025](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-rack-series-spec-sheet.pdf), read 2026-12-30.
- The PERC H965i, a card, has 8 GB of memory of its own, listed as flash backed cache. [Dell article SLN292279, list of PERC types](https://www.dell.com/support/article/SLN292279), read 2026-12-31.
- The guide for an earlier card, the PERC 10, says how that works. A battery powers the move of the waiting writes into flash, where they can stay "indefinitely". With the early "done" the card reports as soon as its memory holds the writes. [Dell PERC 10 User's Guide](https://dl.dell.com/topicspdf/perc10_ug_en-us.pdf), read 2026-12-31.

**Read elsewhere**

- The S160 is "a Software RAID solution for the Dell PowerEdge systems". It takes up to 30 drives, SATA and NVMe counted together. [Dell PERC S160 User's Guide, overview, copy at ManualOwl](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696981?page=6), read 2026-12-30.
- Two drives make a mirror, called RAID 1. Three to eight make a RAID 5 and four to eight a RAID 10. The server needs at least 16 GB of memory. [Dell PERC S160 User's Guide, April 2024, copy at Multitronic](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf), read 2026-12-30.
- A check compares the two halves of a mirror. If they differ, "the data on the primary physical disk in a mirror set is assumed to be the correct data". Dell recommends running it regularly. [Dell PERC S160 User's Guide, April 2024, copy at Multitronic](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf), read 2026-12-30.
- The check has to be started by someone, with Dell's management program or by a schedule there. The setup screens of the server can't start it. [Dell PERC S160 User's Guide, April 2024, copy at Multitronic](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf), read 2026-12-30.
- Under Linux the server can start only from a mirror. Other kinds are made with Linux's own tools. [Dell PERC S160 User's Guide, April 2024, copy at Multitronic](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf), read 2026-12-29.
- The guide lists servers such as the R660, R760, R6615, R7625 and C6620. [Dell PERC S160 User's Guide, April 2024, copy at Multitronic](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf), read 2026-12-30.

**Worked out from those**

- 1,000 writes on two drives are 2,000 writes for the server's processor. After the first power cut 996 lie on both drives and 4 on one, which is 1,996 of the 2,000.

**Chosen for this example**

- The 1,000 writes, the 4 and the 50 that are under way when the power fails, and the two customers. No figure from Dell was found for either, nor for what the doubled work costs the processor.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question on the tour is about what the program believes after the first power cut, and not about the battery supply. The answer to a question must be the signature step, and that step is the power cut with the late "done".
- A sixth step was added, the same cut with a battery supply, since that is what Dell recommends.
- The spec asks whether the check starts by itself after a power cut. The guide says only how to start it, so in the third step a person does it.
- The spec asks which newer servers offer the S160. Dell's sheet for the 2025 rack servers doesn't list it, and the options say so.
- The guide's two copies are on sites that aren't Dell's, so facts read there are marked as from elsewhere.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a thousand writes on every step
- the steps say what the spec says
- as delivered it never believes more than lies on both drives
- the numbers do not move when the waiting writes are lost
- with a battery supply nothing is lost
- nvme drives never lose a write that was called done
- 1996 of 2000

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
