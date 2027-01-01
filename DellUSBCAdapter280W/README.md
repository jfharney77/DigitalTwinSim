# DellUSBCAdapter280W

A twin of Dell 280W USB-C GaN Adapter. Its one idea: **A USB-C charger with 40 W more than the plug's rules allow: any device gets up to 240 W, only Dell's own large machines get all 280, and another maker's best charger is at least 40 W short for them at full load.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUSBCAdapter280W.md`](../product_specs/DellUSBCAdapter280W.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUSBCAdapter280W        # backend :8290, frontend :5463
```

Trace endpoint: `GET /api/ask` (8 steps, the last 6 of them the act, `ask`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `forty-watts-off-the-book` (`#tour/forty-watts-off-the-book`); the beat before it, `the-end-of-the-rules`, carries the question.

## The act

What becomes of 280 watts, in W. The rows add to the last column on every step.

| Step | Label | Flowing, inside the USB rules | Flowing, beyond the USB rules | More than the device wants | Missing at the device | What the charger has |
|---|---|---|---|---|---|---|
| 2 | An older laptop | 100 | 0 | 180 | 0 | 280 |
| 3 | A newer one | 140 | 0 | 140 | 0 | 280 |
| 4 | One that goes to the end of the rules | 240 | 0 | 40 | 0 | 280 |
| 5 | The Dell Pro Max at full load | 240 | 40 | 0 | 0 | 280 |
| 6 | The adapter was left at home | 240 | 0 | 0 | 40 | 280 |
| 7 | Perhaps the laptop takes even less | 96 | 0 | 0 | 184 | 280 |

Under the map the reader sets "Charger" (4 choices) and "Device" (5 choices) and "What the Dell laptop takes from another maker's charger" (2 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell sells the Pro Max 16 Plus with a 165 W or this 280 W adapter. Its battery holds 96 Wh. [Dell Pro Max 16 Plus spec sheet](https://www.delltechnologies.com/asset/en-us/products/workstations/technical-support/dell-pro-max-16-plus-laptop-spec-sheet.pdf), read 2026-12-30.
- Dell lets an adapter of another maker give only part of its power to many laptops: "limiting the maximum wattage for Non-Dell adapters". For the Precision generation before the Pro Max the limit is 96 W. The Pro Max itself isn't on that list. [Dell support 000226078, Dell computers can be purchased without an AC adapter](https://www.dell.com/support/kbdoc/en-us/000226078), read 2026-12-30.
- On its rugged laptops, Dell says, the battery keeps emptying on an adapter that is too small, although the adapter is plugged in, and the computer gets slower. A warning says so. [Dell support 000337535, Rugged laptops with an undersized adapter](https://www.dell.com/support/kbdoc/en-tv/000337535/dell-pro-rugged-laptops-have-power-issues-using-an-undersized-ac-adapter), read 2026-12-30.

**Read elsewhere**

- The USB rules go up to 240 W. Fixed steps of 28, 36 and 48 volts allow 140, 180 and 240 W. Before 2021 the end was at 100 W, with 20 volts and 5 amperes. [USB-IF, USB Charger (USB Power Delivery)](https://www.usb.org/usb-charger-pd), read 2026-12-30.
- Dell's adapter is rated at 5.83 A at up to 48 V, "40 W (0.83 A)" above that limit. The reviewer found no other USB-C charger of 280 W and says it "may as well be a proprietary Dell power supply". It measures about 162 x 89 x 23 mm. [ServeTheHome, Dell Pro Max 16 Plus review, page 4](https://www.servethehome.com/dell-pro-max-16-plus-review-intel-nvidia-rtx-pro-5000-blackwell-system/4/), read 2026-12-30.
- A shop lists outputs of 5, 9, 15, 20, 28, 36 and 48 volts, and the Pro Max 16 Plus, the Pro Max 18 Plus and the Pro Max with GB10 as the machines for it. [Newegg, Dell 280W USB-C GaN AC Adapter](https://www.newegg.com/p/16J-001J-05061), read 2026-12-30.
- Part 492-BFCX, 184.99 dollars at one American shop. [CDW, Dell 280W USB-C GaN AC Adapter](https://www.cdw.com/product/dell-280w-usb-c-gan-ac-adapter/8514680), read 2026-12-30.
- Under full load the Pro Max 18 Plus takes nearly all of it: "the 280W adapter barely has headroom left to top up the battery". [Digital Trends, Dell Pro Max 18 Plus review](https://www.digitaltrends.com/computing/dell-pro-max-18-plus-review/), read 2026-12-30.
- A USB-C cable is made for 60 W or for 240 W, and to be certified it "must be labelled" with one of the two. [USB-IF, USB-C cable power marking](https://usb.org/node/596), read 2026-12-31.

**Worked out from those**

- 48 V x 5.83 A = 280 W and 48 x 5 = 240, a difference of 40 W, one seventh of the whole. 28 x 5 = 140 and 20 x 5 = 100. A battery of 96 Wh gives 40 W for 2.4 hours, and 184 W for about half an hour.
- That only Dell's own machines get the last 40 W follows from the rules, which have no way to ask for more than 240. Nobody whose test we read has tried it with other makers' laptops.

**Chosen for this example**

- The other makers' laptops in the queue, the colleague's charger, and the two customers on the use-case page. That the Dell laptop wants 280 W all the time is the hardest case, not the usual one.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec let the Dell laptop take 240 W from another maker's charger, to be checked with Dell. No page says what the Pro Max does. A Dell support article says that the generation before it takes only 96 W from such a charger. So the act has a sixth step with that case, and the page says that the Pro Max's own limit isn't known.
- The spec's question about two chargers rested on that open point. The question in the tour now asks how much the Dell laptop can draw from Dell's adapter.
- In the last two steps the adapter isn't there. The 280 W are then what the laptop wants, as the spec has it, and the ledger's total line says so.
- Whether the cable is fixed to the adapter was not found, and the shop's figure of up to 7 A stays unexplained.
- Several of these pages were served as stored copies, most of them without a date.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rows add to 280 and follow the queue
- nobody but dell with dell gets past the rules
- only dell with dell has a row beyond the rules
- volts times amperes are the watts
- below 240 watts the battery is never needed with a full charger
- the gap in hours of battery
- the page says that the cap is not known for this laptop

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
