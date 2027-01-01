# DellRuggedControlCenter

A twin of Rugged Control Center. Its one idea: **A key that makes a rugged laptop go dark, silent and off the air while it works on: it switches off what is ticked in a list, and nothing that somebody forgot to tick.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellRuggedControlCenter.md`](../product_specs/DellRuggedControlCenter.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellRuggedControlCenter        # backend :8328, frontend :5501
```

Trace endpoint: `GET /api/vanish` (7 steps, the last 5 of them the act, `vanish`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-list-not-the-key` (`#tour/the-list-not-the-key`); the beat before it, `a-normal-afternoon`, carries the question.

## The act

The laptop's nine functions, in functions. The rows add to the last column on every step.

| Step | Label | Silent | On, and nobody wants it | On, because it is wanted | Functions on Dell's list |
|---|---|---|---|---|---|
| 2 | At the desk, everything on | 0 | 0 | 9 | 9 |
| 3 | Night, and the button is pressed | 7 | 2 | 0 | 9 |
| 4 | A restart, and it all comes back | 0 | 9 | 0 | 9 |
| 5 | The list finished, and pressed again | 9 | 0 | 0 | 9 |
| 6 | Someone finds a dead laptop | 9 | 0 | 0 | 9 |

Under the map the reader sets "Boxes ticked" (7 choices) and "After the button" (3 choices) and "Needed tonight" (2 choices). The page looks up one of 42 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Stealth Mode turns off "the display, the LED lights, internal speakers, the fan, and all wireless radios" together. The settings decide "which system functions are disabled". [Dell Rugged Control Center User's Guide, Stealth Mode](https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/stealth-mode?guid=guid-98e501fe-6b23-422a-b853-e54c2a2f0c16&lang=en-us), read 2026-12-30.
- The list has nine entries: speaker, fans, system lamps, screen brightness, mobile network, Wi-Fi, Bluetooth, GPS and WiGig. The screen can be set to a dim level in place of off. One of the laptop's programmable buttons has to be given this job first. [Dell Rugged Control Center User's Guide, Modify Stealth Mode settings](https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/modify-stealth-mode-settings?guid=guid-3b51ea4c-7fe6-4a66-a2e4-169eca23251a&lang=en-us), read 2026-12-30.
- In version 4.5 the mode is off by default. A switch called Persist Stealth Mode on reboot keeps the chosen functions off after a restart. Dell recommends turning it on, and Launch at Startup with it. [Dell Rugged Control Center 4.5 User's Guide, Stealth Mode setting](https://www.dell.com/support/manuals/en-us/rugged-control-center/rugged-control-center_4.5_ug/stealth-mode-setting?guid=guid-3d2054bf-2a1b-4cd0-9791-182fb0b63637&lang=en-us), read 2026-12-30.
- The person who runs the laptops can lock the Stealth Mode settings, so that a user can't change them. Read in the guide for version 4.2.1. [Dell Rugged Control Center 4.2.1 User's Guide](https://dl.dell.com/topicspdf/rugged-control-center_users-guide4_en-us.pdf), read 2026-12-30.
- Version 4.7 can't keep the mode's settings when the laptop wakes from hibernation. Newer notes, up to version 4.9 of October 2024, don't mention it. [Dell Rugged Control Center Release Notes](https://dl.dell.com/topicspdf/rugged-control-center_Release-Notes1_en-us.pdf), read 2026-12-30.
- On many rugged Latitudes the key is F9. Owners press it by accident and report a laptop with no power and no picture. Dell's advice is to press F9 again. [Dell, Rugged computers in Rugged Stealth Mode can appear to be a no POST or no power issue](https://www.dell.com/support/kbdoc/en-us/000216889/rugged-computers-in-rugged-stealth-mode-can-appear-to-be-a-no-post-no-power-issue), read 2026-12-30.

**Read elsewhere**

- The Pro Rugged 13 Extreme and the Pro Rugged 14 of 2026 come with the program. [StorageReview, Dell Pro Rugged 13 Extreme and Pro Rugged 14](https://www.storagereview.com/news/dell-pro-rugged-13-extreme-pro-rugged-14-intel-core-ultra-series-3), read 2026-12-29.

**Worked out from those**

- Nine entries: two can be seen, two can be heard and five are radios. GPS only receives, so four of the five radios can be heard by a receiver.
- Without the switch, a restart brings every function back. Dell's page says this only the other way round, by saying what the switch is for.

**Chosen for this example**

- Which two entries were forgotten, the night itself, the eye, the ear and the receiver, and the customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's sixth step, what the laptop does when it gets hot with its fan off, is still open: three editions of the guide and the release notes don't say.
- The button carries no name on the map, because its name differs from laptop to laptop. The F9 of Dell's support article is given among the facts.
- Added from Dell's release notes: version 4.7 can't keep the mode through hibernation.
- The nine entries are from an older edition of the guide. The guide for version 4.5 shows its list as a picture that could not be read as text.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- nine functions on every step
- the button changes only what is ticked
- the eye never notices a radio
- both nights look the same and the ledger tells them apart
- a restart needs the switch
- gps is on the list and never found by the receiver
- a wire carries something only from a ticked box

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
