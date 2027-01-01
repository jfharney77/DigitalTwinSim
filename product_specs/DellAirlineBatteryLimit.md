# Dell's 99.5 Wh laptop battery: stops half a watt-hour below the line that airlines draw, so a longer day can only come from using less

- **Twin:** `DellAirlineBatteryLimit` · **Family:** client · **Status:** proposed
- **Nearest twin:** `Dell14S` turns one battery into six claims about its hours. `DellAlienware` mentions the line in a description of its battery. The spec for `DellLongLifeBattery` is about years and not about hours. This one is about why the largest one is as large as it is.

## The idea

There are laptops with a battery of 99.5 watt-hours, and there are none with 120. That isn't for want of room. A laptop with a large screen has space for more. It is because of a rule that has nothing to do with computers. Whoever boards a plane may have batteries of up to 100 watt-hours with them, and nobody asks. Above that the airline has to agree, and above 160 the battery stays on the ground. So every maker builds up to just below the line and stops there. That makes the large laptops strangely alike. The largest has hardly more in its battery than one that is a good deal smaller, and its chips want far more. Anyone who wants a longer day can't get it with more battery. They get it with a darker screen, a chip that sleeps, or a wall socket. Or they carry a second battery in their bag, for the rule counts each one by itself.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The Dell XPS 16 9640 has a battery of 99.5 Wh. It weighs up to 380 grams | read in Dell's manual at a manuals site, summarised ([page 22](https://www.manualowl.com/m/Dell/XPS-16-9640/Manual/728249?page=22)) |
| The Alienware 16 Area-51 has one of 96 Wh | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/cty/pdp/spd/alienware-area-51-aa16250-gaming-laptop)) |
| In the United States laptops with up to 100 Wh are allowed on board. From 101 to 160 the airline must agree, and above 160 they are forbidden | read from the FAA, summarised ([passengers and batteries](https://www.faa.gov/hazmat/packsafe/airline-passengers-and-batteries)) |
| Spare batteries may have up to 100 Wh each and must go in the cabin. Two between 101 and 160 are possible with the airline's leave | read from the FAA, summarised ([lithium batteries](https://www.faa.gov/hazmat/packsafe/lithium-batteries)) |
| That Dell chose 99.5 because of this rule | inferred. No sentence of Dell's that says so was read |
| A flight of ten hours, 10 watts for writing, 40 for cutting a film, a power bank of 99 Wh of which 85% arrives, and a battery of 140 Wh that Dell doesn't sell | illustrative |

**Added up:** 99.5 Wh at 10 watts last nearly ten hours, 597 minutes. At 40 watts it is 149 minutes. With 140 Wh it would be 210. With the power bank's 84 Wh on top it is 275, and that needs nobody's leave.

## The picture

No address of a picture was seen. Use a drawing of a scale at an airport desk. Do not copy anything.

## The map

At an airport stands a desk with a scale, and its hand moves over a dial from 0 to 200. **At 100 there is a thick green line, and at 160 a red one.** **On the scale lies a laptop's battery, and the hand stands a hair's breadth before the green line.** Behind it a row of laptops waits, from small to large. **With the small ones the battery grows from one to the next. With the three largest it is always the same, though there is still empty space round it in the case.** Behind the desk sits a clerk with a stamp, and it is needed only between green and red. **Above the scale hangs a clock for a flight of ten hours, and a hand runs over it, slowly for a page of writing and fast for a film.** In the passenger's bag lies a second block, with its own hair's breadth before the green line. At the seat there is a socket. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `green-line`. **Ledger:** the 600 minutes of a flight: the laptop runs on batteries, it is off, it runs from the seat's socket. The total is 600 on every step.

| Step | What happens | Batteries / off / socket | Does somebody have to agree? |
|---|---|---|---|
| 1 | 99.5 Wh, writing at 10 watts | 597 / 3 / 0 | no |
| 2 | 99.5 Wh, cutting a film at 40 watts | 149 / 451 / 0 | no |
| 3 | The same with an imagined battery of 140 Wh | 210 / 390 / 0 | yes, the airline |
| 4 | The same with 99.5 Wh and a power bank in the bag | 275 / 325 / 0 | no |
| 5 | The same with a socket at the seat that gives enough | 0 / 0 / 600 | no |

Steps 1 and 2 together make the claim: the battery is the same, and the day is four times as long if one draws a quarter. Step 3 shows what is given up below the line, one hour for a film. Step 4 is the rule's odd side. Two batteries that together hold more than the forbidden size are allowed without a question, and one of 140 isn't.

## Components, builds and tour

- **Categories:** scale, green line, red line, stamp, battery, row of laptops, clock, power bank, socket.
- **Builds:** A large laptop for writing. The same for film. With a power bank.
- **Signature step:** `a-hair-before-the-green-line`
- **Question:** Why do large laptops from many makers have batteries of just under 100 Wh? A: no larger ones can be built. B: above that an airline has to agree. C: they would charge too slowly. Answer: B.

## Tests that only this twin has

- The three figures add to 600 on every step.
- No battery in a build is above 100 without the stamp being asked for.
- At the same size the minutes depend only on the watts.
- The power bank is counted by itself and never added to the battery at the scale.

## Open questions

- Does Dell say anywhere that the line is the reason? If so, it belongs in the first row and replaces the inference.
- Airlines make their own rules for power banks, and some have lately become stricter. The build should give the date of the rule it shows.
- The rule was read for the United States. It comes from international rules for dangerous goods, as far as is remembered, and that should be read.
