# DellProActivePenPN526

A twin of Dell Pro Active Pen PN526. Its one idea: **A pen that sends five kinds of signal because every laptop screen listens for one: a pen of the wrong kind leaves no mark and no message, and on one of the five the battery lasts eight months instead of twelve.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProActivePenPN526.md`](../product_specs/DellProActivePenPN526.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProActivePenPN526        # backend :8248, frontend :5421
```

Trace endpoint: `GET /api/match` (7 steps, the last 5 of them the act, `match`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-pen-every-screen` (`#tour/one-pen-every-screen`); the beat before it, `two-seconds`, carries the question.

## The act

What the pen in hand does, in laptops. The rows add to the last column on every step.

| Step | Label | It writes | Not noticed | Laptops in the office |
|---|---|---|---|---|
| 2 | A pen that knows AES | 12 | 18 | 30 |
| 3 | A pen for two kinds, out of its box | 12 | 18 | 30 |
| 4 | Both buttons, held for two seconds | 24 | 6 | 30 |
| 5 | One pen, and every screen notices it | 30 | 0 | 30 |
| 6 | Nine months later | 18 | 12 | 30 |

Under the map the reader sets "The pen" (4 choices) and "The laptops" (5 choices) and "Months on one battery" (4 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The PN526 sends five kinds of signal: AES 1.0, AES 2.0, WGP, USI 2.0 and MPP 2.0. It costs $39.99. [Dell Pro Active Pen PN526, product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), read 2026-12-30.
- One AAAA battery lasts up to 12 months, and up to 8 months on laptops that use MPP. [Dell Pro Active Pen PN526, product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), read 2026-12-30.
- The pen is 5.5 inches long (14 cm) and weighs about 0.37 oz (10 g). Spare tips, a tool to pull the tip and a battery are in the box. [Dell Pro Active Pen PN526, product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), read 2026-12-30.
- 4,096 steps of pressure, two buttons, a tip that can be replaced. For Windows 10, Windows 11 and ChromeOS. [Dell Pro Active Pen PN526, product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), read 2026-12-30.
- Dell's settings program for pens does not support this pen on laptops that use USI or MPP. [Dell Pro Active Pen PN526, product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), read 2026-12-30.
- "Using the wrong protocol means the pen will not be detected at all." [Dell support, How to fix a Dell Active Pen that's not working (KB 000126601)](https://www.dell.com/support/kbdoc/en-in/000126601/dell-active-pen-identification-control-panel-installation-and-troubleshooting), read 2026-12-30.
- An older pen, the PN579X, knows AES and MPP. On an Inspiron that uses MPP it does not write until both buttons have been held for two seconds. [Dell support, PN579X not working with supported Inspiron systems (KB 000134974)](https://www.dell.com/support/kbdoc/en-in/000134974/dell-active-pen-pn579x-not-working-with-supported-inspiron-systems?lang=en), read 2026-12-30.
- Dell's PN5122W and PN7522W pens know AES 1.0, AES 2.0 and WGP. Its PN350M knows MPP. [Dell Pen Compatibility Brochure](https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/briefs-summaries/Dell_Pen_Compatibility_Brochure.pdf), read 2026-12-30.
- Dell's page for the PN7522W pen calls WGP a protocol of Wacom's. [Dell support, Dell Pro Premium Active Pen PN7522W (KB 000197901)](https://www.dell.com/support/kbdoc/en-us/000197901/dell-premier-rechargeable-active-pen-pn7522w-support-center), read 2026-12-31.
- Dell's guide for pens names the kinds: Wacom AES, WGP, Microsoft Pen Protocol, or MPP for short, and USI. [Dell support, How to fix a Dell Active Pen that's not working (KB 000126601)](https://www.dell.com/support/kbdoc/en-in/000126601/dell-active-pen-identification-control-panel-installation-and-troubleshooting), read 2026-12-31.

**Read elsewhere**

- The screen notices the tip at a height of 5 to 10 mm on AES. The guide names two causes for a pen that does not write, an unsupported laptop and an empty battery. It gives no way to change the kind of signal. [Dell Pro Active Pen PN526 User's Guide, May 2026, copy at a parts dealer](https://cdn.iceshop.nl/objects/mmo_146620885_1780663812_0072_3531767.pdf), read 2026-12-30.
- A pen with a battery makes a signal that the touch layer of the screen picks up, and sends pressure and buttons along with it. [Wikipedia, Active pen](https://en.wikipedia.org/wiki/Active_pen), read 2026-12-28.
- USI was started in 2015 by makers of computers, pens and touch circuits together. Google, Intel, Lenovo and Samsung are among them, and the first Chromebooks with it came in 2019. [Wikipedia, Universal Stylus Initiative](https://en.wikipedia.org/wiki/Universal_Stylus_Initiative), read 2026-12-31.

**Worked out from those**

- 12 + 12 + 6 = 30 laptops. Two years are 2 batteries at 12 months each, and 3 at 8 months each.

**Chosen for this example**

- The office of 30 laptops: 12 that listen for AES, 12 for MPP and 6 Chromebooks for USI. Which of Dell's laptops use which kind is not in a table that could be read, so look it up for your own models.
- In the panel for trying your own numbers, the older pens are given the same battery life as the PN526.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked how the pen finds the right kind of signal. Dell's guide for the pen names no button and no setting, so step 4 says only that it writes and that the guide gives nothing to switch.
- The map shows one listening layer for each kind of laptop and not the glass in all its layers, because the idea rests on what the glass listens for.
- The first pen in the trace is a real one, Dell's PN5122W, which also knows WGP. No laptop in the office uses WGP, so the count is the spec's.
- The question is asked about the six Chromebooks. The one in the spec was already answered by the first two steps.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the office has thirty laptops on every step
- the counts of the story
- a pen writes only when it sends the kind the screen listens for
- no button adds a kind the pen does not know
- only mpp shortens the battery
- where all laptops are alike the simple pen does as well
- the empty pens are the ones on mpp

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
