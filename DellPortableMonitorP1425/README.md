# DellPortableMonitorP1425

A twin of Dell's Dell Pro P 14 Portable Monitor (P1425). Its one idea: **A 14-inch travel monitor with no battery and no power supply: a 65 W charger plugged in through it gives the laptop 45 W, although the screen uses at most 7 of the other 20.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPortableMonitorP1425.md`](../product_specs/DellPortableMonitorP1425.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPortableMonitorP1425        # backend :8208, frontend :5381
```

Trace endpoint: `GET /api/share` (7 steps, the last 5 of them the act, `share`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-screen-takes-its-cut` (`#tour/the-screen-takes-its-cut`); the beat before it, `phone-charger`, carries the question.

## The act

Where the charger's watts go, in W. The rows add to the last column on every step.

| Step | Label | To the screen | To the laptop | Not passed on | What the charger can give |
|---|---|---|---|---|---|
| 2 | On the train, the laptop pays | 0 | 0 | 0 | 0 |
| 3 | A phone charger helps a little | 7 | 7.5 | 5.5 | 20 |
| 4 | The laptop's charger, through the screen | 7 | 45 | 13 | 65 |
| 5 | The same charger, into the laptop | 7 | 58 | 0 | 65 |
| 6 | A bigger charger, through the screen | 7 | 65 | 18 | 90 |

Under the map the reader sets "Charger" (6 choices) and "Plugged into" (2 choices) and "The laptop is using" (5 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- $259.99. 5.4 W in use, 7 W at most, 0.3 W asleep. Two USB-C ports, each passing on up to 65 W. (Seen in a stored copy of 2026-12-25.) [Dell Pro P 14 Portable Monitor (P1425), US shop page](https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-14-portable-monitor-p1425/p1425/-), read 2026-12-29.
- The older P1424H also passes on up to 65 W. Its page gives no figures for smaller chargers. [Dell P1424H Monitor Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-us/000214598/dell-p1424h-monitor-usage-and-troubleshooting-guide), read 2026-12-29.

**Read elsewhere**

- Dell's guide on what passes through the screen: from a charger of 90 W or above up to 65 W, from 65 W up to 45 W, from 45 W up to 30 W, from less than 30 W up to 7.5 W. Nothing is said about sizes in between. [Dell P1425 User's Guide, a copy on a reseller's site](https://img.itbox.ua/prod_files/8/U1036058/6552/user_manual_monitor_Dell_P1425_210_BQTB_.pdf), read 2026-12-29.
- Without a charger the computer has to supply 7.0 W (5 V, 1.4 A). A computer that needs 90 W or more should have its charger plugged into itself. When the charger is pulled out of the screen, the screen goes blank. The two ports carry no USB data. [Dell P1425 User's Guide, a copy on a reseller's site](https://img.itbox.ua/prod_files/8/U1036058/6552/user_manual_monitor_Dell_P1425_210_BQTB_.pdf), read 2026-12-29.
- 0.62 kg with its stand and cables. 1920 x 1200 at 60 Hz, 400 nits. In the box: the monitor and one 1 m USB-C cable, and no charger. Three years of exchange service. [Dell Pro 14 Plus Portable Monitor P1425 data sheet, a copy on a reseller's site](https://dt-shop.sk/media/attachments/dell-pro-14-plus-portable-monitor-p1425-datasheet.pdf), read 2026-12-29.

**Worked out from those**

- "Not passed on" is the charger's rating less what the screen takes at most and less what Dell's list lets through. It is not heat. The charger is simply never asked for it.
- With the charger in the laptop, the laptop gets the rating less the 7 W that it hands to the screen.

**Chosen for this example**

- A laptop that uses 8 W and has a 55 Wh battery, a 20 W phone charger, the journey and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's buyer needs 130 W because Dell's guide was thought to name that figure. The guide says 90 W or above, so the buyer and the text use 90.
- The laptop battery is shown with the laptop's own 8 W as well as the screen's 7, so on the train it gives 15 W and not 7.
- Chargers between 30 and 45 W and between 65 and 90 W are not in Dell's list. The what-if panel does not offer them.
- Dell's support page lists a guide for the monitor under its present name, but the file could not be read, so the figures are from the 2025 guide for the same model number.
- No picture address was found, so there is no comparison with Dell's own drawing.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the shares of every step
- shares add to the charger whatever it is
- never more than 65 through the screen
- the step comes from dells list and is always larger than the screens use
- sizes that dell does not list are refused
- without a charger the laptops battery pays for both
- fifty watts is where the two ways part

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
