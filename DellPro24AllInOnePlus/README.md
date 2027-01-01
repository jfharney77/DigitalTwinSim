# DellPro24AllInOnePlus

A twin of Dell Pro 24 All-in-One Plus. Its one idea: **An all-in-one PC that lends its screen to a laptop with one cable and one press: the picture changes hands, the keyboard, mouse and camera do not, and nobody promises that the screen works once its own computer has failed.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPro24AllInOnePlus.md`](../product_specs/DellPro24AllInOnePlus.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPro24AllInOnePlus        # backend :8222, frontend :5395
```

Trace endpoint: `GET /api/lend` (7 steps, the last 5 of them the act, `lend`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-press-and-it-is-yours` (`#tour/one-press-and-it-is-yours`); the beat before it, `beside-a-dark-screen`, carries the question.

## The act

Who has the screen in a ten-hour day, in hours. The rows add to the last column on every step.

| Step | Label | Its own computer | The visitor's laptop | Nobody, the screen is dark | The working day |
|---|---|---|---|---|---|
| 2 | The morning belongs to its own computer | 5 | 0 | 5 | 10 |
| 3 | An afternoon beside a dark screen | 5 | 0 | 5 | 10 |
| 4 | One cable, one press | 5 | 4 | 1 | 10 |
| 5 | The keyboard stays where it was | 5 | 4 | 1 | 10 |
| 6 | If its computer fails, plan for dark | 0 | 0 | 10 | 10 |

Under the map the reader sets "Hours for its own computer" (5 choices) and "Hours the visitor wants" (5 choices) and "The machine" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Ports on the back:** 4 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/back-panel?guid=guid-74b249f9-16e7-40fb-a4cf-330db006722e&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-24-aio-plus-qb24250-owners-manual/images/GUID-92AA5C45-01AD-437B-BFDC-04ECCE2E638A-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- Port 1 on the back is an "HDMI-in 1.4 FHD/HDCP 1.4 port", for a "gaming console, Blu-ray player, or other HDMI-out enabled device". [Owner's Manual, back panel](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/back-panel?guid=guid-74b249f9-16e7-40fb-a4cf-330db006722e&lang=en-us), read 2026-12-30.
- Button 7 on the bottom edge: "Press to switch display input to and from the device connected to the HDMI-in port on the back panel." [Owner's Manual, bottom view](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/bottom?guid=guid-d377e1f1-1d6e-45b5-a40c-ef9521a9e303&lang=en-us), read 2026-12-30.
- The panel is 1,920 x 1,080. It draws at most 15.18 W, or 17.26 W with touch. [Owner's Manual, display](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/display?guid=guid-73e1ca36-2dcd-41d4-b0bd-abbae75a1deb&lang=en-us), read 2026-12-30.
- A power supply of 160 W or 240 W is built in. [Owner's Manual, power ratings](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/power-ratings?guid=guid-2c403374-a387-4716-b099-c1ac5b566c0e&lang=en-us), read 2026-12-30.
- $2,247 with a Core Ultra 5 235, on a stored copy of the page from 2026-12-30. That copy carried a "Sold Out" label and Buy buttons at the same time. [Dell Pro 24 All-in-One Plus, Dell shop](https://www.dell.com/en-us/shop/desktop-computers/dell-pro-24-all-in-one-plus-desktop/spd/dell-pro-qb24250-aio), read 2026-12-30.

**Read elsewhere**

- On an older Dell all-in-one, the OptiPlex 7400, the microphone, speaker and camera "will not work during external monitor mode", says a reply on Dell's forum. [Dell Community, an OptiPlex 7400 All-in-One as a laptop's screen](https://www.dell.com/community/en/conversations/optiplex-desktops/can-dell-optiplex-7400-all-in-one-can-be-used-as-an-external-monitor-for-a-laptop/65b3dcb6a45eef362cabc8bd), read 2026-12-30.
- On an older one, the OptiPlex 7460, an owner turned off the drives and "the input switching button no longer functions". An even older model still switched. Dell's staff gave no answer there. [Dell Community, OptiPlex 7460 HDMI input without boot device](https://www.dell.com/community/en/conversations/optiplex-desktops/optiplex-7460-hdmi-input-without-boot-device/647f8bb3f4ccf8a8debd6bb7), read 2026-12-30.

**Worked out from those**

- The keyboard, mouse, camera and touch stay with the computer inside. HDMI-in is the only way in that the manual lists, and no page read mentions a way to pass them on. No QB24250 was tried.

**Chosen for this example**

- The reception desk, its ten-hour day, and how it is shared.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's last step had the screen working on in year eight, after its computer was retired. No page says the input works with the computer off or without a working drive, and an owner of an older model found that the button then did nothing. The step is gone. In its place the twin says to plan for a dark screen until someone has tried it.
- The title keeps the first half only: the screen is lent at the press of a button. Nothing in the twin says that it outlives the computer.
- The spec asked whether sound follows the picture. The only answer found is about an older model, where the speakers, microphone and camera do not work for the guest. The twin quotes it as that.
- The spec's question about the keyboard is asked before the button is pressed, because the shared rules want it on the beat before the signature step.
- The shop page of 2026-12-30 said both Sold Out and Buy Now. Dell does not call the machine retired on any page read. Check that it can still be ordered.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the day always adds to ten hours
- the input turns four dark hours into used ones
- one picture reaches the screen at a time
- the machines keyboard never reaches the laptop
- the guests picture is no larger than the input takes
- nothing is promised when the computer inside is dead

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
