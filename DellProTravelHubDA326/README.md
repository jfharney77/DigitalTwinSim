# DellProTravelHubDA326

A twin of Dell Pro 7-in-1 Travel Hub DA326. Its one idea: **A travel hub with no supply of its own that keeps at least 15 W of the charger before the laptop is asked: 100 W becomes up to 85 W, which nobody notices until the charger is a small one.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProTravelHubDA326.md`](../product_specs/DellProTravelHubDA326.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProTravelHubDA326        # backend :8237, frontend :5410
```

Trace endpoint: `GET /api/charger` (7 steps, the last 5 of them the act, `charger`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-hub-eats-first` (`#tour/the-hub-eats-first`); the beat before it, `the-big-one`, carries the question.

## The act

The charger's watts, in W. The rows add to the last column on every step.

| Step | Label | Offered to the laptop | Kept back by the hub | More than the hub passes on | The charger's rating |
|---|---|---|---|---|---|
| 2 | The laptop's own charger, no hub | 65 | 0 | 0 | 65 |
| 3 | A big charger through the hub | 100 | 15 | 15 | 130 |
| 4 | A 100 watt charger through the hub | 85 | 15 | 0 | 100 |
| 5 | The small charger through the hub | 50 | 15 | 0 | 65 |
| 6 | Unplug everything else | 50 | 15 | 0 | 65 |

Under the map the reader sets "The charger" (6 choices) and "Plugged in" (2 choices) and "A laptop that is full speed from" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Up to 100W based on 130W power input (Dell-on-Dell), up to 85W based on 100W power input (for non-Dell)." Seven ports: HDMI 2.1, DisplayPort 1.4, 2.5 Gb/s network, USB-A at 5 and at 10 Gb/s, and two USB-C, one of which takes the charger. 2.80 inches across, 3.30 ounces, $109.99 on the copy of the page stored on 2026-12-14. [Dell Pro 7-in-1 USB-C Travel Hub DA326, shop page](https://www.dell.com/en-us/shop/cables-adapters/apd/dell-pro-7-in-1-usb-c-travel-hub-da326/50c79/-), read 2026-12-30.
- Of the hub before this one, the DA310, Dell writes that it "reserves 15 W, so your computer gets 15 W less from the power source", that this "can cause the slow charging message to appear", and that it is better to connect the charger straight to the computer. [Dell, DA310 Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-us/000198817), read 2026-12-30.

**Read elsewhere**

- Dell's data sheet: the hub "rebalances power based on real-time device consumption" and warns before an overload. The 85 W are "for non-Dell devices". One 6K screen or two 4K screens. [Dell DA326 data sheet, at a dealer](https://www.oktabit.gr/media/products/pdf/209-50-DESDA326/dell-pro-7-in-1-usb-c-travel-hub-da326-datasheet.pdf), read 2026-12-30.
- A Dell Pro 7 14 2-in-1 wants a 65 W charger, charges more slowly below 60 W, and needs at least 27 W. "A warning message may appear" about the weaker charger. [Dell Pro 7 14 2-in-1, Setup and Specifications, copy on a price site](https://gzhls.at/blob/ldb/2/4/a/b/16437070074cefe47e42a25c89c6d2a9dc71.pdf), read 2026-12-30.

**Worked out from those**

- 100 less 85 is 15. 130 less 100 is 30, and 15 of that is taken to be more than the hub passes on, not more than it keeps.
- Inferred, and not Dell's: that the hub keeps the same 15 W of a smaller charger. 65 less 15 is 50, which is under this laptop's 60. Dell gives no figure for a charger below 100 W.
- Dell's figures say "up to", so 85 W is the most, and 15 W the least that is held back. With hungry devices in the sockets the laptop may get less. Dell gives no figure for that.

**From memory, not checked**

- That laptop chargers of 45, 65, 90 and 100 W are common, and that a charger without the hub offers the laptop its whole rating.

**Chosen for this example**

- The trip, the things that are plugged in, the laptops in the panel that need 45 or 90 W, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's data sheet says that this hub rebalances power by what the devices use. The spec had a fixed share that never moves. The page now says that 15 W is the least it keeps, because Dell's figures are "up to", and that the laptop may get less when the sockets are busy.
- The 50 W with a 65 W charger are still inferred, on every step and answer that shows them. A Dell article on the older DA310 says that it reserves 15 W and passes on 15 W less, which supports it.
- The spec says that no message tells what is wrong. The laptop's guide says that a message about a weak charger may appear. The page says that the message is about the charger and not the hub.
- Whether the 85 W are for another make of charger or of laptop is not clear. The shop page and the data sheet put it differently, and the page says so.
- In the third step nothing else is plugged in, so that the question of the tour is answered by the picture.
- No picture of the hub is compared, because no steady address of one was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rows add to the charger on the desk
- dells two figures come out of the rule
- the offer never passes 100 watts
- the small charger is enough alone and short through the hub
- unplugging everything else does not change the offer
- every figure that is not dells says so

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
