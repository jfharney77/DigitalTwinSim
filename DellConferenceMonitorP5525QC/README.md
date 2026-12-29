# DellConferenceMonitorP5525QC

A twin of Dell's Dell Pro P 55 4K Monitor (P5525QC). Its one idea: **A 55-inch meeting-room monitor that carries the room's computer in a holder in its back and powers it: one mains lead feeds the room where there were two, and that one lead then stops everything.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConferenceMonitorP5525QC.md`](../product_specs/DellConferenceMonitorP5525QC.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConferenceMonitorP5525QC        # backend :8209, frontend :5382
```

Trace endpoint: `GET /api/leads` (7 steps, the last 5 of them the act, `leads`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-lead-to-the-wall` (`#tour/one-lead-to-the-wall`); the beat before it, `under-the-table`, carries the question.

## The act

Where the room's leads run, in leads. The rows add to the last column on every step.

| Step | Label | To the wall | Behind the screen | Across the room | All the leads in the room |
|---|---|---|---|---|---|
| 2 | The usual room | 4 | 0 | 3 | 7 |
| 3 | The computer moves into the screen | 3 | 3 | 1 | 7 |
| 4 | A visitor plugs in one cable | 3 | 3 | 1 | 7 |
| 5 | The computer has to be mended | 3 | 3 | 1 | 7 |
| 6 | The one lead is pulled out | 3 | 3 | 1 | 7 |

Under the map the reader sets "The computer is" (2 choices) and "The screen's own network lead" (2 choices) and "What goes wrong" (4 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- $1,349.99. A "lockable, powered compartment" for a Dell Pro Micro. One USB-C lead from a laptop brings its picture and gives it up to 90 W. (Seen in a stored copy of 2026-12-22.) [Dell Pro P 55 4K Monitor (P5525QC), US shop page](https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-55-4k-monitor-p5525qc/p5525qc/-), read 2026-12-29.
- The same compartment on the UK page. The screen weighs 22.4 kg without its stand. [Dell 55 4K Conference Room Monitor (P5525QC), UK shop page](https://www.dell.com/en-uk/shop/dell-55-4k-conference-room-monitor-p5525qc/apd/210-bntn/monitors-monitor-accessories), read 2026-12-27.

**Read elsewhere**

- On the back there is a holder "to hold a Micro Form Factor OptiPlex PC". The steps are to take it out, put the computer and its power adapter in, lay the cables in its hooks and slide it back. [Dell P5525QC User's Guide, a copy on a product-data site](https://objects.icecat.biz/objects/mmo_122712307_1727960080_3584_4176901.pdf), read 2026-12-29.
- Number 10 on the back: "AC power for Micro Optiplex PC power adapter (power rating: 100-240V~50/60HZ 2.4A)". Number 2 is a slot for a security cable lock, which is sold separately. The RJ45 socket is for remote management of the screen. [Dell P5525QC User's Guide, a copy on a product-data site](https://objects.icecat.biz/objects/mmo_122712307_1727960080_3584_4176901.pdf), read 2026-12-29.
- 77.1 W in normal use and 300 W at most, the second with every USB port loaded. The screen's own mains inlet is rated at 8.3 A. Its USB ports work only while it is on or in standby. [Dell P5525QC User's Guide, a copy on a product-data site](https://objects.icecat.biz/objects/mmo_122712307_1727960080_3584_4176901.pdf), read 2026-12-29.
- The box holds a separate power lead for joining the computer to the screen. [Dell 55 4K Conference Room Monitor P5525QC data sheet, a copy on a reseller's site](https://dt-shop.sk/media/attachments/dell-55-4k-conference-room-monitor-p5525qc-datasheet.pdf), read 2026-12-27.

**Worked out from those**

- The 300 W most likely leaves the computer out. At 100 V it is 3 A, and the screen's inlet is rated at 8.3 A, which leaves room for the outlets in its back. Dell does not say so in words, and this twin adds no watts together.

**Chosen for this example**

- The seven leads of the example room, counted from the sockets above, the shelf, the visitor, the cleaner and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The room is not a second small drawing beside the screen. The wall, the shelf and the visitor stand around the back of the screen, so that every lead is drawn once.
- Dell's guide and service manual do not say whether the outlet for the computer stays live when the screen is switched off, so the twin says that it is open.
- The guide names the OptiPlex Micro and the shop page the Dell Pro Micro. No page read lists the models or sizes that fit.
- No page read says that the screen passes its network on to the computer, so two network leads stay in the count.
- No picture address was found, so there is no comparison with Dell's own drawing.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- seven leads on every step and none vanishes
- mains leads go from two to one
- pulling the one lead stops both and in the usual room only the screen
- the visitors lead is never behind the screen
- what goes behind is the computers mains picture and usb

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
