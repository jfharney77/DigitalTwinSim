# Dell 280W USB-C GaN Adapter: has forty watts more than its plug is allowed to promise, and only its own laptops ask for them

- **Twin:** [`DellUSBCAdapter280W/`](../DellUSBCAdapter280W/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienware` follows the power through a laptop with a round plug that only fits Dell. `DellThunderboltDock` shares out a dock's supply. Here the plug fits everything from a telephone upwards, and the question is what each device may ask for.

## The idea

USB-C was meant to end the drawer full of chargers: one plug for all, with a rulebook that says how much may flow. The rulebook goes up to 240 watts. A large laptop with a workstation's graphics card needs more, so Dell built an adapter for 280. The plug is the same, and the first 240 watts follow the rules for everyone. The last forty are an agreement between Dell and Dell. So the adapter works with everything in the drawer, and only one kind of laptop gets all of it. The other way round it is less friendly. The best charger another maker can offer by the rules is forty watts short for this laptop, and nothing on the plug says so.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The USB rules go up to 240 W, with 28, 36 and 48 volts for 140, 180 and 240 W. Before 2021 the end was at 100 W, at 20 volts | read from the USB association, summarised ([page](https://www.usb.org/usb-charger-pd)) |
| The adapter gives up to 5.83 A at 48 V, "40 W (0.83 A) above" the limit. The reviewer calls it "a proprietary Dell power supply" in effect | read in a review, summarised ([ServeTheHome](https://www.servethehome.com/dell-pro-max-16-plus-review-intel-nvidia-rtx-pro-5000-blackwell-system/4/)) |
| It offers 5, 9, 15, 20, 28, 36 and 48 volts, and is listed for the Pro Max 16 Plus, the Pro Max 18 Plus and the Pro Max with GB10 | read at a shop, summarised ([Newegg](https://www.newegg.com/p/16J-001J-05061)). The shop is not Dell |
| 184.99 dollars, part 492-BFCX | read at a shop, summarised ([CDW](https://www.cdw.com/product/dell-280w-usb-c-gan-ac-adapter/8514680)) |
| Under full load the Pro Max 18 Plus takes all of it: "the 280W adapter barely has headroom left to top up the battery" | read in a review, summarised ([Digital Trends](https://www.digitaltrends.com/computing/dell-pro-max-18-plus-review/)) |
| Dell sells the same laptops with a 165 W adapter as well | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/de-de/products/workstations/technical-support/dell-pro-max-16-plus-laptop-spec-sheet.pdf)) |
| At 28 volts it gives other makers' laptops 140 W, and at 48 volts 240 W | inferred from the rules. Not tested by anyone we read |
| The laptop accepts another maker's 240 W charger and then makes do with 240 | To check with Dell before building |

**Added up:** 48 V x 5.83 A = 279.8 W, and 48 x 5 = 240. The difference is 40 W, one seventh of the whole. 28 x 5 = 140, and 20 x 5 = 100.

## The picture

No picture address was seen on a page by Dell. The review by ServeTheHome shows the adapter beside the laptop. Look there and in Dell's shop, and pair the plug, the label and the case. Show Dell's own picture live (skill, step 8). Do not copy one.

## The map

The adapter as a water tank with a scale up to 280. **At 240 a line is drawn across it, and "the rules" stands beside it. The water above the line has another colour.** From the tank comes one hose with the well-known small plug. In front of it a queue: a tablet, a thin laptop, a strong one from another maker, the big Dell. Each has a sign with the most it knows how to ask for. **Only the last one has a second line of writing on its sign.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask`. **Ledger:** the 280 W of the adapter: flowing, not flowing. The total is 280 on every step.

| Step | What happens | Flowing / not flowing |
|---|---|---|
| 1 | An ordinary laptop that knows the old rules, at 20 volts | 100 / 180 |
| 2 | A newer one at 28 volts | 140 / 140 |
| 3 | A strong laptop from another maker that goes to the end of the rules | 240 / 40 |
| 4 | The Dell Pro Max under full load. It knows the word for the rest | 280 / 0 |
| 5 | The adapter was forgotten at home. The same laptop is on a colleague's charger of 240 W, and the missing 40 come from the battery | 240 / 40 |

Step 4 makes the claim. Step 5 is what it costs: the plug fits, the battery sign shows a charger, and the battery goes down all the same. The 280 of that step are what the laptop wants, since the adapter isn't there.

## Components, builds and tour

- **Categories:** adapter, plug, cable, voltages, rulebook, private agreement, devices, battery.
- **Builds:** An engineer with one bag for laptop, tablet and telephone, who takes one charger. An office that stocks a single model of 240 W chargers for everybody, and wonders about two machines.
- **Signature step:** `forty-watts-off-the-book`
- **Question:** The same plug, two chargers: 240 W from another maker and 280 W from Dell. With a Dell Pro Max at full load, what is the difference? A: none, the plug is the same. B: the other one doesn't work. C: with the other one the battery slowly empties. Answer: C, if the laptop accepts it at all, which has to be checked.

## Tests that only this twin has

- The two figures add to 280 on every step.
- No device that isn't on Dell's list ever takes more than 240 W.
- Volts times amperes gives the watts at every voltage.
- The laptop in step 5 never draws from the battery when its load is under 240 W.

## Open questions

- What does the laptop do with a 240 W charger from another maker: 240 W, less, or a warning on the screen?
- Is the cable fixed to the adapter? If it isn't, a cable that is marked for less would set a limit of its own.
- The Newegg page says "up to 7A", which fits neither 5.83 A at 48 V nor the rules. The label on the adapter decides.
