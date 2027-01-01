# Dell Dynamic Backlight Control: turns down the lamp behind a dark picture and opens the picture wider, so that nobody should notice

- **Twin:** [`DellDynamicBacklightControl/`](../DellDynamicBacklightControl/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsDisplay` works out lamps and zones on a monitor. `DellAlienwareOLED39` has no lamp at all. The spec for `DellComfortViewPlus` changes the colour of the lamp for the eye's sake. This one has one lamp for the whole picture and tries to cheat you, for your battery's sake.

## The idea

Behind a laptop's screen there is a lamp, and in front of it are millions of little shutters. Black isn't dark because there is no light, but because the shutter is closed. In a dark film the lamp burns at full strength, and the shutters swallow nearly all of it. That is a waste, and somebody had a clever thought. If nothing in the picture is brighter than half, one can turn the lamp down to half and open all the shutters twice as wide. The picture is the same. The lamp takes half as much. It works very well, until somewhere in the dark picture a small white window opens. White needs the whole lamp. Either the window is grey, or the lamp jumps up, and then everything round it moves too. So a person who writes white on black in the evening sees the screen breathe, and is sure that it is broken. It isn't. It is saving.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It changes the brightness by what is on the screen, to save power, and Dell says that it works as it should | read from Dell, summarised ([article 000125391](https://www.dell.com/support/kbdoc/en-us/000125391/problemer-med-lysstyrke-p%C3%A5-xps-9343-9350-9360-9370-og-9365-2-i-1-lcd?lang=en)). The article is about XPS 13 models 9343 to 9370 |
| It is noticed most on plain white areas, or where dark and white meet | read in the same article |
| On the XPS 13 9370 it can be switched off in the BIOS. On two older ones only with a tool from Dell's support, and only with the finer of the two screens | read in the same article |
| On the plainer screen of those two it can't be switched off at all | read in the same article |
| Dell advises leaving it on | read in the same article |
| Intel's graphics have a trick of their own that does the same. It has its own switch, in another program | read from Dell, summarised ([article 000135009](https://www.dell.com/support/kbdoc/en-au/000135009/lcd-brightness-constantly-changing-with-intel-display-power-setting-enabled)) |
| Shutters that open wider when the lamp is lower | from memory. The article says only that the brightness is adjusted |
| How much it saves | not known, no figure was read |
| A dark picture whose average is 20 and whose brightest place is 50, on a scale to 100 | illustrative |

**Added up:** Without the trick, 100 leave the lamp and 20 arrive, so 80 are swallowed. With the lamp at 50, the same 20 arrive and 30 are swallowed. A white window on a twentieth of the screen adds 4 to what ought to arrive and calls for 50 more from the lamp.

## The picture

No address of a picture was seen. Use a drawing of a lamp behind a venetian blind. Do not copy anything.

## The map

A room with a large lamp, in front of it a blind with many small slats, and in front of that an eye. **When the picture is dark, most slats are nearly shut, and behind them the light piles up and turns to warmth.** A hand goes to the lamp and turns it down, and at the same moment all slats open a little. **The eye sees nothing of it, for two hands have moved at once and against each other.** Then in one corner a slat has to be fully open. **It is, and behind it there is too little light, and the white is grey.** The hand hurries back to the lamp. **If the slats are a moment late, the whole wall flares up.** At the side stands a battery with a thin and a thick line. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lamp-and-blind`. **Ledger:** the 100 parts of light that the lamp could give: arrive at the eye, swallowed by the shutters, never made. The total is 100 on every step.

| Step | What happens | Arrive / swallowed / never made | Brightest place |
|---|---|---|---|
| 1 | A white page | 100 / 0 / 0 | 100 |
| 2 | A dark film, without the trick | 20 / 80 / 0 | 50 |
| 3 | The same film, with it | 20 / 30 / 50 | 50 |
| 4 | A small white window opens in the film | 21.5 / 28.5 / 50 | 50, and it ought to be 100 |
| 5 | The lamp has caught up | 24 / 76 / 0 | 100 |

Step 3 makes the claim: the first figure is the same as in step 2, and half of the light was never made. Steps 4 and 5 are the cost. For a moment the white is grey, and then all of the saving is gone for a twentieth of the screen. What the shutters and filters swallow even when they are fully open is left out.

## Components, builds and tour

- **Categories:** lamp, shutter, picture, white window, eye, battery, switch in the BIOS, Intel's own trick.
- **Builds:** Switched off. Switched on. Switched on twice, once by Dell and once by Intel.
- **Signature step:** `same-picture-half-the-lamp`
- **Question:** The screen gets a little darker whenever you go from a white page to a black window. What is it? A: a loose cable. B: a worn lamp. C: a function that saves power. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With a wholly white page the trick saves nothing.
- If nothing is brighter than the lamp allows, the first figure is the same with and without it.
- An OLED screen has no such step, since it has no lamp.

## Open questions

- Do the XPS and Dell Pro laptops of today still have it, and where is the switch? What was read ends with the XPS 13 9370.
- How fast does the lamp follow? The breathing that people describe depends on that, and no time was read.
- How much does it save on an ordinary day of white pages? By the twin's own arithmetic almost nothing, and that is worth saying.
