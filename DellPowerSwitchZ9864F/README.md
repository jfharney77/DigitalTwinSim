# DellPowerSwitchZ9864F

A twin of Dell's PowerSwitch Z9864F-ON. Its one idea: **A 2U switch with 64 cages of 800 Gb/s that runs out of ports before it runs out of speed: it can count 320, so splitting every cage into eight leaves 24 cages and 19.2 of the 51.2 Tb/s dark, and leaving 28 whole lights them all.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchZ9864F.md`](../product_specs/DellPowerSwitchZ9864F.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchZ9864F        # backend :8188, frontend :5361
```

Trace endpoint: `GET /api/split` (7 steps, the last 5 of them the act, `split`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `ports-run-out-first` (`#tour/ports-run-out-first`); the beat before it, `cut-in-four`, carries the question.

## The act

Where the switch's speed is, in Tb/s. The rows add to the last column on every step.

| Step | Label | In cages that are split | In cages left whole | In dark cages | What the switch was bought for |
|---|---|---|---|---|---|
| 2 | Every cage whole | 0 | 51.2 | 0 | 51.2 |
| 3 | Cut in two | 51.2 | 0 | 0 | 51.2 |
| 4 | Cut in four | 51.2 | 0 | 0 | 51.2 |
| 5 | Cut in eight, and the ports run out | 32 | 0 | 19.2 | 51.2 |
| 6 | Leave some whole | 28.8 | 22.4 | 0 | 51.2 |

Under the map the reader sets "Cages to split" (9 choices) and "Ports from each split cage" (3 choices). The page looks up one of 27 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Port side:** 3 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-50321662-7B31-470E-BF33-D9333215F234-low.png).
- **Supply side:** 6 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-462C3AFD-285F-4C5D-9222-7DB372147473-low.png).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- 64 cages of 800 Gb/s in 2U, for OSFP112 plugs. With split cables the switch stops at "a maximum of 320 ports". [Dell PowerSwitch Z9864F-ON spec sheet](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-z9864f-on-spec-sheet.pdf), read 2026-12-29.
- Port counts: 64 at 800G, 128 at 400G, 256 at 200G, 320 at 100G. [Dell Z9864F-ON Installation Guide, Introduction](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us), read 2026-12-27.
- 165.2 MB of packet buffer in two halves. 1,500 W typical with copper cables on every port, 2,848 W at most. [Dell PowerSwitch Z9864F-ON spec sheet](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-z9864f-on-spec-sheet.pdf), read 2026-12-29.
- Two power supplies back each other up on 200 to 240 V only. On a low-voltage outlet the switch needs both. [Dell Z9864F-ON Installation Guide, Introduction](https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us), read 2026-12-27.
- Four fan modules, and the switch runs with one of them out. Air can be ordered in either direction. [Dell PowerSwitch Z9864F-ON spec sheet](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-z9864f-on-spec-sheet.pdf), read 2026-12-29.

**Read elsewhere**

- "Dell's 320-port ceiling limiting 8x100G to 40 cages at once." The chip is one Broadcom Tomahawk 5. [StorageReview, Dell PowerSwitch Z9864F-ON 800GbE lab report](https://www.storagereview.com/review/dell-powerswitch-z9864f-on-800gbe-lab-report), read 2026-12-29.

**Worked out from those**

- The limit of 320 is taken to count every port, split or whole. So 36 cages in eighths and 28 whole ones use 316 ports. Dell's pages do not say whether some cages must stay together, so check that order with Dell before cabling it.

**Chosen for this example**

- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether 320 is a limit for the whole chip or for each group of cages. Dell's pages still do not say, so the twin counts for the whole chip and says so beside the numbers.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the speed bought is the total on every step
- ports are counted from the cages and never pass the limit
- two and four lose nothing and eight leaves 24 dark
- 36 is the most eight way cages with nothing dark
- the way out costs 32 server ports

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
