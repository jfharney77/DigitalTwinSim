# PowerSwitch SN5600D: has no power supply of its own, so it is lighter and simpler, and goes dark with everything else on the same bar

- **Twin:** [`DellPowerSwitchSN5600D/`](../DellPowerSwitchSN5600D/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the proposed `DellPowerSwitchSN5610` is nearly the same switch with four supplies. `NvidiaKyber800VDC` follows the power for a whole hall down to a chip. `DellPowerEdgeXE9712` is the kind of rack this switch is made for.

## The idea

An ordinary switch carries two supplies, so that one can fail. In a rack that already turns wall power into 48 volts for everybody and hands it out along a metal bar, that is the same job done twice. The SN5600D leaves its supplies out and plugs into the bar. The switch inside is the same as the SN5600: the same 64 ports, the same speed. It is five kilograms lighter and has two parts fewer to fail. What it gives up is its independence. With supplies of their own, switches fail one at a time. On the bar they are safe from the small failures and share the large one.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "The SN5600D system is powered by a DC busbar assembly." It has no supplies where the SN5600 has two; both have four fans | read from NVIDIA, summarised ([introduction](https://networking-docs.nvidia.com/sn5000hw/introduction)) |
| 48 volts, from 40 to 60; 940 W typical with copper cables, the same as the SN5600 | read from NVIDIA, summarised ([specifications](https://networking-docs.nvidia.com/sn5000hw/specifications)) |
| 18.5 kg against 23.5 | read from the same page |
| 64 x 800 GbE, 51.2 Tb/s, 160 MB buffer; fits a 19-inch rack of NVIDIA's MGX kind | read from the same pages, and from Dell's data sheet on a reseller's site ([data sheet](https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf)) |
| Dell's data sheet gives two supplies, 1+1, and "AC or DC bus bar input" in the SN5600D column, which does not agree with NVIDIA | read from the same data sheet |
| Sold by Dell through its sales desk, no price shown | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5600d)) |
| Four switches in a rack, the shelf that feeds the bar, and what fails | illustrative |

## The picture

- **Port side and rear:** NVIDIA's introduction page above has a figure of each. They are NVIDIA's pictures, not Dell's.
- **Dell's shop page** has one view from the front and left.

The addresses come from those pages; the pictures were not looked at. Whether NVIDIA's may be shown live the way Dell's are has to be settled first. Do not copy them. The rear is the view that matters, because the clip for the bar is where the supplies would be.

## The map

A rack from the side, twice. On the left four SN5600s, **each with two supplies and two cables to the wall**. On the right four SN5600Ds clipped to **one bar**, and at the bottom **a shelf of supplies that feeds it**. Inside one switch: ports, chip, fans, clip. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `bar`. **Ledger:** the 3,760 W that four switches need: from their own supplies, from the bar, missing. The total is 3,760 on every step. Beside it: switches that are dark.

| Step | What happens | Own / bar / missing (W) | Dark |
|---|---|---|---|
| 1 | Four SN5600s. One loses a supply, and its other one carries on | 3760 / 0 / 0 | 0 |
| 2 | The same switch loses its second supply | 2820 / 0 / 940 | 1 |
| 3 | Four SN5600Ds. Two supplies in the shelf fail and the rest take over | 0 / 3760 / 0 | 0 |
| 4 | The bar itself is switched off, for a repair somewhere else in the rack | 0 / 0 / 3760 | 4 |

Step 3 makes the claim: the switches never notice, though they have nothing of their own. Step 4 is the cost: one act, four dark switches, and there is no second cable to have plugged in elsewhere.

## Components, builds and tour

- **Categories:** ports and split cables, the bar and its clip, the shelf and its spare supplies, fans, optics and their heat, network OS, the SN5600 and SN5610 beside it.
- **Builds:** A row of GPU racks that already have the bar, where a switch with its own supplies is the odd one out. A network room with ordinary racks and two feeds from the wall, where this switch cannot be plugged in at all.
- **Signature step:** `nothing-of-its-own`
- **Question:** Two supplies fail in the shelf that feeds four SN5600Ds, and the shelf has two to spare. How many switches go dark? A: two. B: one. C: none. Answer: C.

## Tests that only this twin has

- The three columns add to 3,760 on every step.
- An SN5600D never shows a watt under "own", and an SN5600 never shows one under "bar".
- Failures in the shelf up to its spares change nothing; one more is felt by every switch at once.
- With the bar off, every switch on it is dark.

## Open questions

- Dell's data sheet and NVIDIA's manual disagree on whether this model has supplies. The idea rests on NVIDIA being right. Ask Dell first.
- Which Dell rack this switch goes into, and how that rack's shelf is built. Then step 3 can use its real number of supplies.
- How much is saved by turning wall power into 48 volts once. No figure was read, so the page claims none.
- Whether two bars can feed one switch. If they can, step 4 is too harsh.
