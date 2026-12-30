# DellProPrecision9T4

A twin of Dell Pro Precision 9 T4. Its one idea: **A workstation that runs a 129 GB model 2.8 times as fast with a second 96 GB graphics card: the card adds little speed of its own, and takes away the part that waited in ordinary memory.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProPrecision9T4.md`](../product_specs/DellProPrecision9T4.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProPrecision9T4        # backend :8231, frontend :5404
```

Trace endpoint: `GET /api/fit` (7 steps, the last 5 of them the act, `fit`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `now-it-fits` (`#tour/now-it-fits`); the beat before it, `too-big-for-one`, carries the question.

## The act

Where the model lies, in GB. The rows add to the last column on every step.

| Step | Label | On the first card | On the second card | In ordinary memory | The whole model |
|---|---|---|---|---|---|
| 2 | Read from the drive into memory | 0 | 0 | 129.3 | 129.3 |
| 3 | One card takes what it can hold | 96 | 0 | 33.3 | 129.3 |
| 4 | The second card takes the rest | 96 | 33.3 | 0 | 129.3 |
| 5 | The second card is lent to a colleague | 96 | 0 | 33.3 | 129.3 |
| 6 | When the second card does very little | 60.9 | 0 | 0 | 60.9 |

Under the map the reader sets "Size of the model" (8 choices) and "Cards of 96 GB" (2 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **All parts:** 7 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/major-components-of-dell-pro-precision-9-t4-pw9t4260?guid=guid-b3969941-b83a-409c-9ff9-0d71c0f704ce&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-precision-9tower-t4-pw9t4260_sm/images/GUID-94CDCD67-36DD-41F0-88BC-66FD14932655-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- From $5,902. One RTX PRO 6000 Max-Q of 96 GB and 300 W adds $15,270; two add $30,820. Two cards of 48 GB add $17,900. The 600 W version of the 96 GB card costs the same as the other and is listed singly. The 2,400 W case adds $40. A stored copy of the page from 2026-12-28. [Dell Pro Precision 9 T4, Dell shop](https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision9t4pw9t4260), read 2026-12-30.
- The parts and their numbers on the picture. [Service manual, major components](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/major-components-of-dell-pro-precision-9-t4-pw9t4260?guid=guid-b3969941-b83a-409c-9ff9-0d71c0f704ce&lang=en-us), read 2026-12-30.

**Read elsewhere**

- The model MiniMax M2.7, cut to 4 bits, is 129.3 GB, "more than the 96GB on one RTX PRO 6000". [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- "On one card with the remainder in system memory, the T4 generated 30.3 tokens per second for one user." The first came after 16.2 seconds. Split across two cards: 83.7 a second, and 3.1 seconds. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- A model of 60.9 GB, gpt-oss 120B, gave one user 166.9 tokens a second on one card and 170.6 split across two. The first came after 1.2 and 0.7 seconds. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- With a copy of a model on each card, for many users at once, two cards did 1.85 to 2.02 times the work of one. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- The machine tested: a Xeon 698X with 86 cores, two 300 W cards of 96 GB, 256 GB of memory in 8 of 16 slots, a 2,400 W supply. About $66,600 as configured. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- Loading the 129.3 GB model took 40.5 seconds with one card and 27.6 with two. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.
- Six slots, two of them Gen5 x16. 16 memory slots, up to 4 TB. [StorageReview, Dell Pro Precision 9 T4 review](https://www.storagereview.com/review/dell-pro-precision-9-t4-review), read 2026-12-30.

**Worked out from those**

- A token took 33.0 ms and now takes 11.9. If every GB on a card takes the same time, the 96 GB on the first card need 8.9 ms, so the 33.3 GB in ordinary memory were taking 24.1 of the 33.0. The same rule gives about 178 tokens a second for the 60.9 GB model, and the test measured 166.9.
- In the panel, speeds other than the measured ones come from that rule and say "about".

**From memory, not checked**

- The part of a model left in ordinary memory is worked through by the main processor. The review does not say how its software shared the work.

**Chosen for this example**

- All 96 GB of a card are counted as free for the model. In practice some is kept back, so a little more than 33.3 GB would wait. This kind of model also doesn't read every part of itself for every token; the rule treats it as if it did.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had no figure for a model that fits on one card and one user. The same review gives one: 166.9 tokens a second on one card and 170.6 on two. The claim that such a model gains almost nothing is now measured and not reasoned.
- The ledger has a row for each card and one for ordinary memory. The review does not say how much went on which card; the twin fills the first card first.
- A last step was added: the 60.9 GB model on one card, what the second would add, and the price of the second card, $15,550 on Dell's page. The ledger's total is 60.9 GB there and 129.3 GB everywhere else.
- Dell's page lists the 600 W version of the 96 GB card singly and the pair only as the 300 W kind. Whether the supply could feed two 600 W cards was not found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the model is all there on every step
- no card holds more than 96
- the rule gives back both published speeds
- most of a token went on the quarter that waited
- a model that fits gains nothing and the test agrees
- the figures in the use cases

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
