# Dell Pro 14 Portable Monitor (P1425): has no power of its own, so it lives on the laptop's battery or takes a cut of the charger

- **Twin:** [`DellPortableMonitorP1425/`](../DellPortableMonitorP1425/README.md) · **Family:** client · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock`, which brings its own large adapter and gives watts away. This one brings none, stands between the charger and the laptop, and passes on less than it receives.

## The idea

The P1425 is a 14-inch second screen that weighs 0.62 kg with its cable. It gets there by leaving out the battery and the power supply. On a train it draws up to 7 W from the laptop. At a desk one charger can feed both, through the screen, and Dell publishes what comes out the other side: 65 W from a 90 W charger, 45 W from a 65 W one, 30 W from a 45 W one. The step down is always larger than the screen needs. So the tidy way to connect the charger, one cable through the screen, is also the slow way to charge.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Charger of 90 W or more: up to 65 W goes on. 65 W: up to 45 W. 45 W: up to 30 W. Under 30 W: up to 7.5 W | read from Dell's [user's guide](https://img.itbox.ua/prod_files/8/U1036058/6552/user_manual_monitor_Dell_P1425_210_BQTB_.pdf), summarised (a copy on a reseller's site) |
| Without a charger, the laptop or phone must supply 7.0 W (5 V, 1.4 A) | read from Dell's user's guide, summarised |
| 5.4 W in normal use, 7.0 W at most, 0.3 W asleep | read from Dell's [data sheet](https://dt-shop.sk/media/attachments/dell-pro-14-plus-portable-monitor-p1425-datasheet.pdf), summarised (a copy on a reseller's site) |
| Unplugging the charger blanks the screen | read from Dell's user's guide, summarised |
| Two USB-C ports, either side; picture and power, no USB data | read from Dell's user's guide, summarised |
| 1920 x 1200 at 60 Hz, 400 nits, 0.62 kg with stand and cable | read from Dell's data sheet, summarised |
| On sale in the US at $259.99 | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-14-portable-monitor-p1425/p1425/-), stored copy of 2026-12-25). An older listing for the same model says "currently unavailable" |
| A laptop that uses 8 W and has a 55 Wh battery; a 20 W phone charger | illustrative |

## The picture

User's guide, "Front and back view". The copy read is a PDF, so there is no picture address to give. Look for the same figure in Dell's online manual for the P1425; if Dell has only the PDF, the twin ships without the comparison. The parts to pair: the power button, the two USB-C ports, the menu buttons, the stand and the label. The front of the drawing is the screen side.

## The map

Left to right, as the power flows: charger, cable, **first USB-C port**, **power path inside the screen**, panel and backlight, **second USB-C port**, cable, laptop, **laptop battery**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `share`. **Ledger:** watts from the charger: to the screen, to the laptop, not passed on. The total is the charger's rating. The laptop battery's own flow is shown beside it.

| Step | What happens | Screen / laptop / not passed on | Total |
|---|---|---|---|
| 1 | On a train, no charger. The laptop's battery pays 7 W for the screen | 0 / 0 / 0 | 0 |
| 2 | A phone charger of 20 W | 7 / 7.5 / 5.5 | 20 |
| 3 | The laptop's own 65 W charger, through the screen | 7 / 45 / 13 | 65 |
| 4 | The same charger straight into the laptop, which then feeds the screen | 7 / 58 / 0 | 65 |
| 5 | A 90 W charger, through the screen | 7 / 65 / 18 | 90 |

Step 3 makes the claim: 20 W of a 65 W charger does not reach the laptop, and the screen uses at most 7 of them. Step 4 is the counterfactual and costs a second port on the laptop. The screen is counted at its 7 W maximum. "Not passed on" is what the charger could give and Dell's table does not offer; it is not heat, and the page must say so.

**The train, in hours (illustrative):** 55 Wh at 8 W is 6.9 hours. With the screen at its normal 5.4 W it is 55 / 13.4, or 4.1 hours.

## Components, builds and tour

- **Categories:** chargers, cables (a 5 A marked cable for the charging path), laptops and phones, panel, stand and VESA plate, ports, the older P1424H, warranty.
- **Builds:** A consultant with a 14-inch laptop that takes 65 W, who should carry a 90 W charger or use two ports. An engineer whose workstation needs 130 W, for whom Dell's guide says to connect a charger straight to the computer.
- **Signature step:** `the-screen-takes-its-cut`
- **Question:** A 65 W charger is plugged into the screen, and the screen into the laptop. How much can the laptop get? A: 65 W. B: 58 W. C: 45 W. Answer: C.

## Tests that only this twin has

- Screen, laptop and not passed on add to the charger's rating on every step.
- The laptop never gets more than 65 W through the screen, whatever the charger.
- What goes on to the laptop comes from Dell's four-row table and is never the charger minus 7.
- With no charger the laptop battery's flow is minus the screen's watts, never zero.

## Open questions

- Chargers between 30 and 45 W and between 65 and 90 W are not in Dell's table. The twin should refuse to guess, or say that it rounds down.
- Whether the guide's figures hold for the version sold now as "Dell Pro P 14 Portable Monitor". The model number is the same.
- Whether the P1424H has the same table. If it does, say so in the catalog.
- What a laptop does when it is offered less than its own charger gives: some charge slowly and some refuse. That is the laptop's behaviour and is not claimed here.
