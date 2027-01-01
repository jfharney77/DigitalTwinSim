# DellCompactKeyboardKB740

A twin of Dell Pro Plus Compact Keyboard KB740. Its one idea: **One small keyboard for a PC, a laptop and a tablet: it saves the space of two, and sooner or later a sentence is typed into the wrong one.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCompactKeyboardKB740.md`](../product_specs/DellCompactKeyboardKB740.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCompactKeyboardKB740        # backend :8363, frontend :5536
```

Trace endpoint: `GET /api/three` (7 steps, the last 5 of them the act, `three`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `hands-and-eyes-apart` (`#tour/hands-and-eyes-apart`); the beat before it, `the-same-hands`, carries the question.

## The act

Where the thirty lines are, in lines. The rows add to the last column on every step.

| Step | Label | On the screen that was meant | On another screen | Still to be typed | To be typed this morning |
|---|---|---|---|---|---|
| 2 | Ten lines on the PC | 10 | 0 | 20 | 30 |
| 3 | One key, and the laptop has the hands | 20 | 0 | 10 | 30 |
| 4 | The eyes move on, and the hands don't | 20 | 6 | 4 | 30 |
| 5 | Noticed after six lines | 24 | 6 | 0 | 30 |
| 6 | The same morning with three keyboards | 30 | 0 | 0 | 30 |

Under the map the reader sets "Moves to another computer" (4 choices) and "The key is forgotten" (3 choices) and "Lines typed before you look up" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Works with three devices, over "two Bluetooth 5.0 and 2.4GHz wireless connection methods". 363.2 mm by 121.5 mm on the desk, 506 g without batteries. [Dell Compact Multi-Device Wireless Keyboard KB740 data sheet](https://www.delltechnologies.com/asset/en-ca/products/electronics-and-accessories/technical-support/dell-compact-multi-device-wireless-keyboard-kb740-datasheet.pdf), read 2026-12-30.
- Sold in the United States as Dell Pro Plus Compact Keyboard, at $49.99. "Seamlessly switch between 3 devices anytime with the press of a key." [Dell shop page, Dell Pro Plus Compact Keyboard KB740](https://www.dell.com/en-us/shop/p/APD/580-AKNM/), read 2026-12-30.
- Up to 36 months on its batteries, by Dell's own way of reckoning. Dell's program on the PC can show the battery and which connection is up. [Dell Compact Multi-Device Wireless Keyboard KB740 data sheet](https://www.delltechnologies.com/asset/en-ca/products/electronics-and-accessories/technical-support/dell-compact-multi-device-wireless-keyboard-kb740-datasheet.pdf), read 2026-12-30.
- Two AA cells. The connection lights blink white while nothing is connected, stay white when something is, and blink amber when the batteries are low. Bluetooth is meant for up to 10 m. [Dell support, KB740 Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-gq/000202174/dell-compact-multi-device-wireless-keyboard-kb740-usage-and-troubleshooting-guide), read 2026-12-30.

**Read elsewhere**

- The guide speaks of connection-mode lights, one for each connection. The matching one comes on when a connection is chosen, and after pairing it is white for 3 seconds. [Dell KB740 user's guide, a copy on a manuals site](https://www.manualslib.com/manual/2781833/Dell-Kb740.html?page=12), read 2026-12-30.

**Worked out from those**

- That the light goes out again soon after every change is inferred from those 3 seconds. The pages read do not say how long it stays on when the key is pressed on an ordinary day.
- 363.2 × 121.5 mm is about 441 square centimeters of desk. Three keyboards of this size take 1,324.

**Chosen for this example**

- The morning: 30 lines, ten for each computer, six typed before anybody notices, and one minute to put a stray line right. Also the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether the lights show which computer is connected. Dell's guide has a light for each connection, so the keyboard does say it for a moment. The twin shows three lights that go out again, and the idea is that the eyes are on a screen by then.
- The spec was unsure whether it is still sold in the United States. Dell's shop there lists it at $49.99.
- The comparison desk with three keyboards is the last step and a bar for desk space. It is not a second drawing, so that the map stays one picture.
- How long a change takes before the first letter arrives was not found, so the twin leaves it out.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the thirty lines are all accounted for on every step
- text goes where the key says whatever the eyes do
- new lines only ever appear on the connected screen
- six lines go astray and stay astray after the key is pressed
- three keyboards lose nothing and take three times the desk
- looking up sooner never makes it worse
- the panel agrees with the story

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
