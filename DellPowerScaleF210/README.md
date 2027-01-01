# DellPowerScaleF210

A twin of PowerScale F210. Its one idea: **A cluster of small file-storage boxes that sets one box's worth of room aside for a failure, whether there are three boxes or nine: a third of the room with three, a quarter with four, an eighth with eight.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleF210.md`](../product_specs/DellPowerScaleF210.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleF210        # backend :8354, frontend :5527
```

Trace endpoint: `GET /api/grow` (8 steps, the last 6 of them the act, `grow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-fourth-box-is-all-yours` (`#tour/the-fourth-box-is-all-yours`); the beat before it, `what-it-is-for`, carries the question.

## The act

The rack's 480 TB, in TB. The rows add to the last column on every step.

| Step | Label | Room for files | Set aside for a failure | Not bought yet | Eight full places |
|---|---|---|---|---|---|
| 2 | Three boxes, the smallest cluster | 120 | 60 | 300 | 480 |
| 3 | One of the three fails | 120 | 60 | 300 | 480 |
| 4 | A fourth box comes in | 180 | 60 | 240 | 480 |
| 5 | A fifth, and the same again | 240 | 60 | 180 | 480 |
| 6 | Now two boxes may fail | 180 | 120 | 180 | 480 |
| 7 | Back to one, and the rack is full | 420 | 60 | 0 | 480 |

Under the map the reader sets "Boxes" (8 choices) and "Boxes that may fail at once" (2 choices) and "Room in each box" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One rack unit high, four NVMe drives, 7.7 to 61 TB raw in each box, and 3 to 252 boxes in a cluster. [PowerScale F210, US product page](https://www.dell.com/en-us/shop/ipovw/powerscale-f210), read 2026-12-30.
- At most 286 watts for each box at 25 °C. [PowerScale all-flash nodes, spec sheet H15963](https://www.delltechnologies.com/asset/tr-tr/products/storage/technical-support/h15963-ss-powerscale-all-flash-nodes.pdf), read 2026-12-30.
- Dell's table for the level "+2d:1n", which stands two drives or one box failing: protection takes 33% with 3 boxes, 25% with 4, 20% with 5, 17% with 6, 14% with 7, 12.5% with 8, and 11% with 9, 10 or 12. [Dell Info Hub, OneFS Protection Overhead](https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead), read 2026-12-30.
- For the level "+2n", which stands two boxes failing: 40% with 5 boxes, 25% with 8, 20% with 10. The table has no entry for 3 or 4 boxes. [Dell Info Hub, OneFS Protection Overhead](https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead), read 2026-12-30.
- Dell calls the percentages "a very rough guide". They "will vary across different datasets, depending on quantities of small files". [Dell Info Hub, OneFS Protection Overhead](https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead), read 2026-12-30.
- The best level depends on the boxes, and the system marks the one it advises as "Suggested". The article advises "+2d:1n" for Dell's boxes built in a chassis and calls levels of this kind a good fit for dense flash boxes. It doesn't name the F210. [Dell Info Hub, PowerScale OneFS Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices), read 2026-12-30.
- Small clusters of 3 to 7 boxes should keep 15 to 20% of their room free, so that a lost box can be made good. [Dell Info Hub, PowerScale OneFS Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices), read 2026-12-19.
- Files smaller than 128 KB are kept as whole copies and not cut into pieces. In Dell's example a file of 24 KB takes 72 KB with its copies. So millions of small files take far more than the table says. [Dell Info Hub, OneFS Small File Storage Efficiency for Archive](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1), read 2026-12-31.

**Worked out from those**

- Three boxes of 60 TB are 180, and a third is 60. Four are 240, and a quarter is 60. Eight are 480, and an eighth is 60. So up to nine boxes the set-aside is always one box's worth. From the tenth on it grows again, because the sets stop getting wider.

**Chosen for this example**

- 60 TB in each box, the rack with eight places, the days, and the two buyers. Dell's promise of a data reduction of 2 to 1 is left out.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added in which one of the three boxes fails, so that the reader sees what the set-aside is for before a fourth box arrives.
- The spec asked where the rule ends. Dell's table answers it: at nine boxes protection takes 11%, and it stays at 11% for ten and twelve. The "try it yourself" panel goes to ten boxes.
- The spec sheet is cited from another of Dell's country pages, because the address in the spec no longer opens.
- Which level Dell suggests for the F210 today is still open. The twin says so in its facts.
- The colored band is drawn at one end of every box. On the real drives the pieces are spread out, and the twin says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rack is 480 tb on every step
- the set aside is one box from three to nine and grows at ten
- the rule gives dell s own table
- two failures are refused below five boxes
- the trace is the spec s table
- the yellow squares on the map add to the ledger
- one failed box never loses a file

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
