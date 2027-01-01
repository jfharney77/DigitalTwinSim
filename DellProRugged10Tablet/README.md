# DellProRugged10Tablet

A twin of Pro Rugged 10 Tablet. Its one idea: **A small rugged tablet with one bay for a scanner, a network socket or nothing: every other socket is behind a cover, so in the rain it can do only what is in the bay.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProRugged10Tablet.md`](../product_specs/DellProRugged10Tablet.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProRugged10Tablet        # backend :8343, frontend :5516
```

Trace endpoint: `GET /api/bay` (8 steps, the last 5 of them the act, `bay`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-rain-closes-the-other-holes` (`#tour/the-rain-closes-the-other-holes`); the beat before it, `scanner-in`, carries the question.

## The act

The week's work, in tasks. The rows add to the last column on every step.

| Step | Label | With the module in the bay | With an adapter at the side | Not possible | Tasks in the week |
|---|---|---|---|---|---|
| 3 | Ordered with the blank | 0 | 40 | 60 | 100 |
| 4 | Ordered with the scanner | 60 | 40 | 0 | 100 |
| 5 | The same tablet, and it rains | 60 | 0 | 40 | 100 |
| 6 | A second tablet is bought | 85 | 0 | 15 | 100 |
| 7 | The sun is back | 85 | 15 | 0 | 100 |

Under the map the reader sets "In the bay" (4 choices) and "In a second tablet's bay" (4 choices) and "Weather" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- An optional bay: "Choose from USB-A, RJ-45, Updated Longer Range Barcode Scanner, Global Headset Jack." Beside it are two USB-C sockets and one USB-A socket. [Dell Pro Rugged 10 Tablet, product brochure](https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/briefs-summaries/dell-pro-rugged-10-tablet-product-brochure-spec-sheet.pdf.external), read 2026-12-30.
- Two batteries of 18 Wh, each changed while the tablet runs. 1,000 nits, from 1.04 kg, a camera of 11 megapixels at the back. [Dell Pro Rugged 10 Tablet, product brochure](https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/briefs-summaries/dell-pro-rugged-10-tablet-product-brochure-spec-sheet.pdf.external), read 2026-12-30.
- Rated IP66: tight against dust and against strong jets of water. Tested with drops from 4 feet. [Dell, Dell Pro Rugged durability explained](https://www.dell.com/en-us/blog/dell-pro-rugged-durability-explained), read 2026-12-30.

**Read elsewhere**

- The bay takes one thing: a 1-gigabit network socket, a USB socket, a headset socket, a barcode scanner or a blank. "Port covers seal the I/O ports to prevent dust and moisture from entering and damaging the connectors." [Setup and specifications for the Pro Rugged 10, a reseller's copy of Dell's document](https://www.promisegulf.com/wp-content/uploads/2026/04/dell-pro-ruggedtab-10-ra00260-ss-a00-en-us.pdf), read 2026-12-30.
- The bay is in the top edge. "All I/O ports are shielded by covers that require a tactile, secure 'click' to engage the gaskets." The 12-inch sister has a second bay at the side, for an HDMI socket, and two batteries of 35.6 Wh. [StorageReview, Dell Pro Rugged 10 and 12 review](https://www.storagereview.com/review/dell-pro-rugged-10-12-review-purpose-built-tablets-for-harsh-edge-environments), read 2026-12-30.
- From $3,134.09, and the 12-inch sister from $3,561.19, from 1.31 kg. [StorageReview, Dell Pro Rugged 10 and 12 review](https://www.storagereview.com/review/dell-pro-rugged-10-12-review-purpose-built-tablets-for-harsh-edge-environments), read 2026-12-30.
- On the 10-inch tablet before this one, the scanner in the bay came out only after the back cover, in a section "intended for authorized service technicians only". The manual of the new tablet was not found, so whether its owner can change the module is open. [Owner's manual of the Latitude 7030, the 10-inch tablet before this one, page 90](https://www.manualowl.com/m/Dell/Latitude-7030-Rugged-Extreme-Tablet/Manual/723181?page=90), read 2026-12-30.
- A separate scanner that works over Bluetooth, the Zebra DS2278, was $489.20 at one shop. [CDW, Zebra DS2278 cordless scanner](https://www.cdw.com/product/zebra-ds2278-sr-2d-imager-cradle-usb/4814541), read 2026-12-31.

**Worked out from those**

- 60 + 25 + 15 = 100 tasks. Scanner in the bay: 60 in the rain. A second tablet with the network socket: 60 + 25 = 85. Two tablets: 2 × $3,134.09 = $6,268.18, before the modules.
- That an open cover ends the protection is a conclusion from Dell's sentence on what the covers do. No page read says how tight a socket is while a cable is in it. The twin counts the network socket in the bay as usable in the rain, and that may be too kind.

**Chosen for this example**

- The week of 100 tasks: 60 scans, 25 at a network socket and 15 with a wired headset. A scan counts only with the built-in scanner: reading codes with the camera, or with a separate scanner over Bluetooth, is left out, and so are wireless headsets. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether the module can be changed later. For the tablet before this one it was work for a service technician, with the back cover off; for this one no manual was found. The page says both and calls the choice one to settle before ordering.
- The USB module is on the map and in the options and left out of the panel, because none of the three kinds of work needs a second USB socket.
- Bluetooth scanners and headsets are named on the page as the cheap way round the problem. The spec did not mention them.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the week is a hundred tasks on every step
- the story in numbers
- no adapter works in the rain and weather never touches the bay
- a bay never holds more than one module
- even two tablets do not finish a wet week
- two tablets cost twice one

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
