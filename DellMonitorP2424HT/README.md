# DellMonitorP2424HT

A twin of Dell Pro 24 Plus Touch Monitor (P2424HT). Its one idea: **A touch monitor that takes its picture in by one road and sends your finger out by another: over HDMI the second road is a cable of its own, and it may end at a different computer.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMonitorP2424HT.md`](../product_specs/DellMonitorP2424HT.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMonitorP2424HT        # backend :8302, frontend :5475
```

Trace endpoint: `GET /api/touch` (7 steps, the last 5 of them the act, `touch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-way-out` (`#tour/one-way-out`); the beat before it, `one-cable`, carries the question.

## The act

Twenty taps on the glass, in taps. The rows add to the last column on every step.

| Step | Label | Felt by the one you see | Felt by the other one | Felt by nobody | All the taps |
|---|---|---|---|---|---|
| 2 | The PC on HDMI alone | 0 | 0 | 20 | 20 |
| 3 | A second cable from the same PC | 20 | 0 | 0 | 20 |
| 4 | A laptop on one cable | 20 | 0 | 0 | 20 |
| 5 | The PC shows and the laptop charges | 0 | 20 | 0 | 20 |
| 6 | An Android tablet on the good cable | 0 | 0 | 20 | 20 |

Under the map the reader sets "The picture comes" (3 choices) and "On the USB-C port" (7 choices). The page looks up one of 21 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Three ways that work: one USB-C cable, or DisplayPort and a USB cable, or HDMI and a USB cable. [Dell support, Touch function does not work on the P2424HT](https://www.dell.com/support/kbdoc/en-ie/000225948/touch-function-does-not-work-on-dell-p2424ht?lang=en), read 2026-12-30.
- One port leads out to a computer, a USB-C one. It takes in a picture, carries the data and charges with up to 90 W. The panel has 1920 x 1080 pixels. [Dell support, P2424HT usage and troubleshooting guide](https://www.dell.com/support/kbdoc/en-us/000217453/dell-p2424ht-monitor-usage-and-troubleshooting-guide), read 2026-12-30.
- Both USB cables are in the box, USB-C to USB-C and USB-C to USB-A, and a DisplayPort cable. The list has no HDMI cable. The stand tilts the screen back by up to 60 degrees. [Dell data sheet of the P2424HT, in Spanish](https://delltechnologies.com/asset/es-es/products/electronics-and-accessories/technical-support/dell-24-touch-usb-c-hub-monitor-p2424ht-datasheet.pdf.external), read 2026-12-30.
- In the United States $449.99 and "currently unavailable", on a page stored on 2026-12-22. The page for Canada says the same. [Dell US shop, P2424HT](https://www.dell.com/en-us/shop/p/APD/210-BHSF/), read 2026-12-30.
- In Australia it could be put in the basket for AU$534.60, on a page stored on 2026-12-28. [Dell Australia shop, P2424HT](https://www.dell.com/en-au/shop/dell-pro-24-plus-touch-usb-c-hub-monitor-p2424ht/apd/210-bjjp/monitors-monitor-accessories), read 2026-12-30.

**Read elsewhere**

- "The touch input only works if a data cable is connected from the monitor's upstream USB-C port" to the computer. [User's guide of the Dell P2424HT, at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf), read 2026-12-30.
- The USB-C port has to be connected for touch, and it doesn't have to be the one that shows the picture. [PCWorld, review of the Dell P2424HT](https://www.pcworld.com/article/2063582/dell-p2424ht-review.html), read 2026-12-30.
- When HDMI or DisplayPort is showing and a laptop is plugged in by USB-C, the monitor asks what the USB-C connection is for. One answer is "Only charge device". The guide doesn't say what that does to touch. [User's guide of the Dell P2424HT, at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf), read 2026-12-30.
- Ten fingers at once with Windows and macOS, three with Linux. iPadOS, iOS and Android are not supported. [User's guide of the Dell P2424HT, at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf), read 2026-12-30.
- macOS needs an extra driver for more than one finger. [User's guide of the Dell P2424HT, at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf), read 2026-12-28.
- The USB sockets and the network socket of the monitor work only through the same USB-C port. [User's guide of the Dell P2424HT, at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf), read 2026-12-30.

**Worked out from those**

- With a PC on HDMI and a laptop on the USB-C port, the taps go to the laptop. This follows from the one port that leads out. No page describes it and nobody has tried it for this twin.

**Chosen for this example**

- The twenty taps, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has step 2 make the claim. Its own question is about step 4, where a tap reaches the other computer, so the signature beat is there.
- Step 4 is still worked out and not read. A review now supports half of it: the port that carries touch doesn't have to be the one that shows the picture. The twin says that nobody has tried it with two computers.
- The monitor is unavailable in the United States and Canada and was on sale in Australia. Dell doesn't call it discontinued. A shop in New Zealand does.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the five ways to plug it in
- a tap is felt by one computer at most
- changing the picture alone never changes who feels
- hdmi and displayport never carry a tap
- every tap leaves by the usb c port or not at all
- dells list of systems

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
