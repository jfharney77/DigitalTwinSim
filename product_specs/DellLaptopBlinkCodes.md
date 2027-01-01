# Dell laptop diagnostic light: counts its trouble out in amber and white when there is no screen, and says how far it got, not what is broken

- **Twin:** `DellLaptopBlinkCodes` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellScreenSelfTest` shows colours on a screen that still works. `DellAlienware` mentions such a code as one stop on the way to charging. The spec for `DellF1Prompt` has a server that asks and waits. This one can neither show nor ask. It has one small light.

## The idea

You press the power button, and the screen stays black. Is the laptop dead? Look at the small light by the charging socket. It blinks twice in amber, waits a moment, then blinks three times in white. Then there is a longer pause, and it begins again. That is a sentence. It is the only one the laptop can still say, since it has no picture and often no sound. Two and three means: I looked for memory and found none. When a laptop starts, it goes down a corridor from door to door and checks each part, and at the first door that doesn't open it stops and blinks the number of the door. That is worth a great deal, and it is less than it looks. It doesn't know what is behind the doors farther on. If the memory has come loose and the screen is broken too, it says only the first. Whoever pushes the memory back in gets a new number for a reward, and thinks that they have broken something.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The code consists of two numbers, first amber blinks and then white ones. Between them is a pause of about a second and a half, and after three seconds it begins again | read from Dell, summarised ([article 000131044](https://www.dell.com/support/kbdoc/en-us/000131044)) |
| Two and three means that no memory was found, two and four a fault in the memory, two and seven the screen, two and one the processor, three and one the coin cell | read in the same article, for Latitude laptops |
| The codes show how far the self-check got. They don't name the fault that stopped it | read from Dell, summarised, in the guide for Precision laptops ([article 000135030](https://www.dell.com/support/kbdoc/en-ap/000135030/a-reference-guide-to-the-precision-mobile-diagnostic-indicators)) |
| On models from 2021 on, the battery light is the one that speaks. Older ones used the power light, or three lights together, each with its own table | read in the same guide |
| Some series beep as well, and the numbers mean something different from series to series | read from Dell, summarised ([article 000132041](https://www.dell.com/support/kbdoc/en-us/000132041)) |
| What it does when two parts are faulty | not read. That it names only the first is inferred from its stopping there |
| Eight doors, in the order power, processor, main board, memory, video, screen, clock, drive | illustrative. The real order wasn't read |

**Added up:** There are eight doors. If the memory is missing, three are passed, the fourth is shut, and four are unknown. If the memory is back and the screen is faulty, five are passed, the sixth is shut, and two are unknown.

## The picture

No address of a picture was seen. Use a drawing of a closed laptop with one light, and of a corridor. Do not copy anything.

## The map

A corridor with eight doors runs through the inside of a laptop. **A small figure with a lamp goes from door to door and knocks.** **At each that opens, a tick appears on the wall.** **At the first that stays shut, it stops, and it doesn't look round the corner to the next.** From there a wire leads to a small light on the outside of the case. **The light has two colours and nothing else, and the figure presses a key: twice amber, three times white.** Outside sits a person with a sheet of paper and counts. **On the doors beyond hangs a grey cloth, and nobody knows what is behind it.** One of them is a little crooked under its cloth. A second sheet lies on the table, from another series, with the same numbers and other words. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `first-shut-door`. **Ledger:** eight doors on the way to a picture: passed, shut, not reached. The total is 8 on every step.

| Step | What happens | Passed / shut / not reached | What the light says |
|---|---|---|---|
| 1 | A healthy laptop | 8 / 0 / 0 | nothing |
| 2 | The laptop has been dropped. The memory is loose, and the screen is broken | 3 / 1 / 4 | 2 amber, 3 white |
| 3 | The memory is pushed back in | 5 / 1 / 2 | 2 amber, 7 white |
| 4 | A new screen | 8 / 0 / 0 | nothing |
| 5 | Another laptop, which gets no power at all | 0 / 0 / 8 | nothing |

Step 2 makes the claim: two things are broken, and the light tells of one. Step 3 looks like a new fault and is progress, two doors farther on. Step 5 is what the light can't do. It says nothing, exactly as in step 1, for a laptop without power can't even say that it has none.

## Components, builds and tour

- **Categories:** corridor, door, figure with a lamp, tick, grey cloth, two-coloured light, table of codes, pause.
- **Builds:** One fault. Two faults. No power.
- **Signature step:** `it-stops-at-the-first-door`
- **Question:** A laptop blinks for missing memory. You push the memory back in, and now it blinks for the screen. What has happened? A: you have broken the screen. B: the check got farther than before. C: the light is faulty. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- There is never more than one shut door.
- With each repair the figure gets at least as far as before.
- Without power the light never blinks.

## Open questions

- In which order does the laptop check its parts? The order here is made up. If the screen came before the memory, steps 2 and 3 would change places.
- Does today's Dell Pro range use the same table as the Latitude? The article lists several generations, and the build must name one laptop and take its own table.
- Many Dell laptops can test themselves with a key held down at the start. That says more than the light and needs a working screen. It isn't in the trace, and it belongs in the tour.
