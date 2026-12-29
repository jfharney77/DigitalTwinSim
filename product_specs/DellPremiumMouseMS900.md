# Dell Pro Premium Mouse MS900: finds its way on a glass table by what is lying on it

- **Twin:** `DellPremiumMouseMS900` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellAlienwareProMouse` counts how often a mouse reports, and the spec for `DellMouseMS526C` who may use it. This one is about the moment before: whether the mouse has seen anything at all that it could report.

## The idea

A mouse has no idea where it is. It takes pictures of the table, many hundreds a second, and compares each with the last. If the pattern has moved a little to the left, then the mouse has moved to the right. On wood or paper that is easy, because there is always some grain. On clear glass there is nothing, and the pointer stands still or jumps. This mouse can also work on glass. The way that is known for it is to light the glass from the side, so that the glass itself stays dark and each grain of dust, each tiny scratch and each fingerprint shines like a star. The mouse then steers by these stars. This turns the usual order round. A table that has just been polished gives it the least to go by.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Works on glass, wood, park benches and café tables, by Dell's account | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-in/products/electronics-and-accessories/technical-support/dell-premier-rechargeable-mouse-ms900-data-sheet.pdf)) |
| 800 to 8,000 steps to the inch. Three computers, two by Bluetooth and one by a small receiver | read on the same sheet |
| Up to three months on one charge at eight hours a day, and two minutes of charging for a day | Dell's claim, on the same sheet |
| How thick the glass has to be | not on the sheet |
| How the sensor in this mouse works | not on the sheet. The twin takes over the method that Logitech described in 2009 |
| That method: light from the side, the direct reflection left out, and dust, grease and scratches appear as bright spots on dark ground | read in a trade paper, summarised ([Laser Focus World](https://www.laserfocusworld.com/optics/article/16551161/dark-field-laser-mouse-works-on-transparent-surfaces)) |
| A clean table makes it harder | inferred from the method, not measured |
| Dell's shop address led to a list of accessories | seen in a copy of that page. So it isn't certain that the mouse is still sold there |
| All shares of good and empty pictures | illustrative |

**Added up:** The twin follows one movement of ten centimetres in 100 pictures, so each stands for a millimetre. If 95 of them show something, the pointer goes 95 percent of the way. At 800 steps to the inch, ten centimetres are 3,150 steps, and at 8,000 they are 31,500.

## The picture

No address of a picture was seen. Use a drawing of the mouse from below with its light, and beside it what the sensor sees: bright grain on wood, black on glass, and stars on glass lit from the side. Do not copy anything.

## The map

A table in section, half of it wood and half glass, and a mouse that can be pushed from one to the other. **Under the mouse is a round window that shows the picture the sensor is taking at this moment.** On wood it is full of grain. **On glass with light from above it is empty. With light from the side, small bright dots appear on black.** **Next to it lies a strip of 100 little frames, and each turns green or stays grey.** Above, on a screen, the pointer runs along a ruler and falls behind when frames are grey. **A cloth lies ready.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `glass`. **Ledger:** the 100 pictures of one movement: with something to go by, empty. The total is 100 on every step.

| Step | What happens | Useful / empty | Way of the pointer, 100 mm wanted |
|---|---|---|---|
| 1 | An ordinary mouse on the wooden half | 99 / 1 | 99 |
| 2 | The same mouse on the glass half | 10 / 90 | 10 |
| 3 | The MS900 on the same glass | 95 / 5 | 95 |
| 4 | Somebody takes the cloth and polishes the table | 80 / 20 | 80 |
| 5 | A day later, with the traces of a hand and a cup | 96 / 4 | 96 |

Step 3 makes the claim: where the first mouse was blind, the second sees a whole sky. Step 4 is the cost, and it comes from tidying up. The figures are invented and only the direction is meant.

## Components, builds and tour

- **Categories:** mouse, light, sensor, window, table, dust, scratches, battery, receiver, computers.
- **Builds:** A desk of clear glass. A meeting room with a glass table that is wiped after every guest. A wooden desk, where the cheaper mouse is just as good.
- **Signature step:** `stars-in-the-glass`
- **Question:** What does a mouse on glass see that makes it work? A: the glass. B: dust and tiny scratches. C: the floor below. Answer: B.

## Tests that only this twin has

- The two figures add to 100 on every step.
- The pointer's way is always the number of useful pictures in millimetres.
- With light from above, a clean glass never gives more useful pictures than wood.
- Dust never makes it worse for this mouse.

## Open questions

- Does this mouse really use the method with light from the side? Dell doesn't say, and the whole twin depends on it. Ask before building.
- How thick must the glass be, and does it work on a mirror? Makers of other such mice name a least thickness.
- Can the invented shares be measured? A ruler, a glass table and two mice would be enough.
