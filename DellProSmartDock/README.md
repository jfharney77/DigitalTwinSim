# DellProSmartDock

A twin of Dell Pro Smart Dock SD25. Its one idea: **A dock with a Wi-Fi radio of its own: a building full of them takes an update at two in the morning with no laptop attached, once each has been introduced by one cable, to a registered PC or a prepared network.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProSmartDock.md`](../product_specs/DellProSmartDock.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProSmartDock        # backend :8219, frontend :5392
```

Trace endpoint: `GET /api/night` (7 steps, the last 5 of them the act, `night`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `updated-with-nobody-there` (`#tour/updated-with-nobody-there`); the beat before it, `nobody-knows-it`, carries the question.

## The act

Where the 1,000 docks stand, in docks. The rows add to the last column on every step.

| Step | Label | Up to date | Reached over the air, not done | Someone has to go there | All the docks in the building |
|---|---|---|---|---|---|
| 2 | Delivered, and unknown to everyone | 0 | 0 | 1,000 | 1,000 |
| 3 | Each one is introduced once | 0 | 900 | 100 | 1,000 |
| 4 | Two in the morning, nobody in | 880 | 20 | 100 | 1,000 |
| 5 | The same night with wired docks | 0 | 0 | 1,000 | 1,000 |
| 6 | Monday, and what was taken on | 880 | 20 | 100 | 1,000 |

Under the map the reader sets "Docks enrolled beforehand" (4 choices) and "Desks with a laptop left on" (4 choices) and "Enrolled docks that do not answer" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Back:** 6 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/back?guid=guid-1ef7c4ef-4586-4d1a-9582-581adacb55ed&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/sd25_usersguide/images/GUID-B4684D4A-F834-476A-B651-C693ADE6E5B3-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- Dell's console "configures, deploys, and updates smart docks over Wi-Fi". The dock cost $299.99 on a stored copy of the page from 2026-12-16. [Dell Pro Smart Dock SD25, Dell shop](https://www.dell.com/en-us/shop/dell-pro-smart-dock-sd25/apd/210-brqc/docks), read 2026-12-30.
- Updates run by policy, when a dock checks in or on a schedule, "without a connected PC". [How to Update the Dell Pro Smart Docks, Dell support video](https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-update-the-dell-pro-smart-docks/6372064757112), read 2026-12-27.
- Enrolling through a PC: the console needs a Wi-Fi policy first, the PC must be registered and run two Dell programs, and the dock is cabled to it. Without the Wi-Fi policy the dock stays pending. [Dell article 000502283, enrol a dock through a PC](https://www.dell.com/support/kbdoc/en-us/000502283/how-to-enroll-a-dell-pro-smart-dock-using-dell-device-management-console), read 2026-12-30.
- The firewall must let three things out: UDP 123 to a time server, and TCP 443 to two Dell addresses. [Dell article 000502283, enrol a dock through a PC](https://www.dell.com/support/kbdoc/en-us/000502283/how-to-enroll-a-dell-pro-smart-dock-using-dell-device-management-console), read 2026-12-30.
- Enrolling without a PC: on a network whose DHCP or DNS has been set up for it, an Ethernet cable and a restart are enough. The dock then fetches its Wi-Fi settings. The light on top turns solid white when it is done. [Dell article 000501776, zero-touch provisioning of a smart dock](https://www.dell.com/support/kbdoc/nl-be/000501776/smart-dock-zero-touch-provisioning-configureren?lang=en), read 2026-12-30.
- A smart dock can be updated "even if the laptop is powered off or away from the dock". A wired dock gets updates "when the laptop is connected and powered on", and suits places that restrict Wi-Fi. [Smart or Wired Docks: A Practical Guide for IT, Dell](https://www.dell.com/en-us/blog/smart-or-wired-docks-a-practical-guide-for-it/), read 2026-12-30.
- Seven firmware parts take 15, 13, 31, 15, 156, 14 and 28 seconds. Measured from a Latitude 5400, "for reference only". [SD25 Administrator's Guide, approximate firmware update duration](https://www.dell.com/support/manuals/en-us/dell-pro-sd25-dock/sd25_adminguide/approximate-firmware-update-duration?guid=guid-12a64f7d-bd53-4d35-8287-48e44d4814dd&lang=en-us), read 2026-12-30.
- 180 W adapter. Up to 130 W to a Dell laptop and 96 W to others. Up to four displays. 2.5 Gb/s Ethernet. [SD25 User's Guide, product specifications](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/product-specifications?guid=guid-a939eb05-2705-41e6-8720-d9fba1cab5ba&lang=en-us), read 2026-12-27.
- The ports on the back: HDMI 2.1, two DisplayPort 1.4, one USB-C with display, USB-A, Ethernet and the power socket. [SD25 User's Guide, back](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/back?guid=guid-1ef7c4ef-4586-4d1a-9582-581adacb55ed&lang=en-us), read 2026-12-30.

**Worked out from those**

- The seven figures add to 272 seconds, 4 minutes 32 seconds a dock. One laptop doing 1,000 docks one after another needs 75.6 hours, before anyone walks between desks.
- Dell's table calls the longest part "Dell Dock RMM" and doesn't spell it out. The twin reads it as the remote management part.

**Chosen for this example**

- 1,000 docks, 900 of them enrolled in the first week, and 20 that did not answer on the night. In the panel, docks that do not answer stay undone, and laptops left on their docks are spread evenly over the desks.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says each dock must meet a registered PC once. Dell also has a second way in, zero-touch provisioning: a network cable, on a network prepared for it. The twin shows both, the third ledger row is called "Someone has to go there", and the tour's question asks about a dock that has met neither.
- The spec left open whether plain docks have a radio of their own. Dell's guide for IT now says that a wired dock is updated while a laptop is connected and switched on, so step 4 rests on that page. The twin says wired dock and names no model.
- How long an update takes over the air is still not published. Dell's seconds are from a PC, and the twin says so.
- What happens when someone docks in the middle of an update was not found, and the twin does not say.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for all the docks
- no smart dock is done without having been reachable
- nobody is there when the update runs
- a dock that was never enrolled needs a laptop
- one dock takes the sum of dells seven times
- the floor plan has a square for every five docks

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
