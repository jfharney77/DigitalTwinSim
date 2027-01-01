# Dell Pro Precision 9 T6: has room for five graphics cards, and an ordinary wall outlet feeds three

- **Twin:** [`DellProPrecision9T6/`](../DellProPrecision9T6/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPrecision9T2` sells one 600 W card or two of 300, because of its supply. `DellPowerEdgeR860` loses its spare supply at a low voltage. Here supply and case are large enough, and the limit is in the wall of the office.

## The idea

This tower takes two graphics cards of 600 watts, five of 300 or seven of 50, and its supply is good for 2,400. So it says on the sheet, and there is a second line. The 2,400 hold from 200 volts upwards. Between 115 and 199 volts it gives 1,500, and below that 1,200. An American office has 120. The computer itself, with its large processor, wants some 500 of them, and what is left feeds three of the five cards. Nothing is broken and nothing is badly made. A wire that is good for fifteen amperes carries no more. So the last two cards need an electrician first, and it is better to know that before the pallet arrives.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two cards of 600 W, five of 300 or seven of 50 | read from Dell, summarised ([brochure](https://www.delltechnologies.com/asset/en-nz/products/workstations/briefs-summaries/dell-pro-max-and-precision-desktop-brochure.pdf)) |
| The 2,400 W supply gives 1,200 W at 100 to 114 volts, 1,500 at 115 to 199 and 2,400 at 200 to 240 | read in a news article, summarised ([StorageReview](https://www.storagereview.com/news/dell-expands-professional-workstation-portfolio-with-new-precision-and-pro-max-systems)). To check with Dell before building |
| Processors with up to 86 cores and 350 W, 16 memory slots, 31 to 53 kg | read in the same article |
| RTX PRO 6000 with 96 GB, as a 600 W card and as a 300 W one called Max-Q | read in the same article |
| From $7,979 | read from Dell, summarised ([desktops](https://www.dell.com/en-us/shop/workstations-isv-certified/sf/precision-desktops), stored copy of 2026-12-27) |
| 150 W for memory, drives, fans and board | illustrative |
| A supply takes about 8% more from the wall than it gives, and an American circuit of 15 A is planned for 12 A over hours | from memory |

**Added up:** 350 + 150 = 500 W without cards. 1,500 - 500 = 1,000, which is three cards of 300. 1,200 - 500 = 700, which is two. 2,400 - 500 = 1,900, which is five and 400 to spare. Five cards have 480 GB, three have 288. Three cards and the rest are 1,400 W, about 1,510 at the wall, and at 120 volts 12.6 A, a little over what is planned for.

## The picture

Dell's page for the desktops has a picture of this model, and no address of it was seen. A drawing of the parts exists for the smaller T4 and may exist here. Pair the slots, the supply, the fans and the processor. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The tower from the side, open, and beside it **the wall with its outlet and the cable to the fuse box**. In the case five long slots, **each card lit or grey**. The supply is a tank whose **size changes when the plug is changed**. Three plugs hang on the wall: 100, 120 and 230 volts. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `outlet`. **Ledger:** the five cards: at work, not fed. The total is 5 on every step. Beside it: watts asked of the supply and what it may give.

| Step | What happens | At work / not fed | Watts, asked of allowed |
|---|---|---|---|
| 1 | An office in Denver, 120 volts. Three cards are put in | 3 / 2 | 1,400 of 1,500 |
| 2 | Somebody puts in the fourth. Under full load the supply switches off, and the computer with it | 0 / 5 | 1,700 of 1,500 |
| 3 | An electrician puts in an outlet for 208 volts. All five run | 5 / 0 | 2,000 of 2,400 |
| 4 | The same computer goes to a trade fair in Tokyo, 100 volts | 2 / 3 | 1,100 of 1,200 |
| 5 | It goes on to Frankfurt, 230 volts | 5 / 0 | 2,000 of 2,400 |

Step 1 makes the claim and step 3 is the price. There is a second one: 2,000 watts are a heater that runs all day, and the room has to get rid of them.

## Components, builds and tour

- **Categories:** cards of 600, 300 and 50 W, processors, memory, slots and the added risers, supplies, plugs and circuits, fans, drives in front, heat in the room.
- **Builds:** A film studio in New York that plans the outlet with the furniture. A university in Leeds that plugs it in and notices nothing. Someone with seven small cards for many screens, 850 W in all, who is fine anywhere.
- **Signature step:** `the-wall-counts-the-cards`
- **Question:** The case has five slots for 300 W cards and the supply says 2,400 W. How many run on a 120 volt outlet? A: five. B: four. C: three. Answer: C.

## Tests that only this twin has

- Cards add to 5 on every step.
- The number at work follows from voltage and watts. No step types it in.
- Between 115 and 199 volts nothing changes.
- With the 50 W cards the voltage never matters.

## Open questions

- Dell's own table of supply and voltage. The figures come from one article, and the whole twin rests on them.
- Whether the computer refuses the fourth card at the start or only fails under load. That decides what step 2 shows.
- Whether Dell limits the cards by software when the voltage is low. Then step 2 would be slow and not dark.
