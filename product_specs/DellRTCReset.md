# Dell RTC reset: brings back a laptop that seems dead if you hold its power button for half a minute, and does nothing if you let go too early or too late

- **Twin:** `DellRTCReset` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellCoinCell` is about what a server's clock lives on. The spec for `DellSupportAssistOSRecovery` repairs Windows from a room of its own. The spec for `DellBIOSUpdateBitLocker` asks for a number after a change. This one is for the moment in which nothing at all happens when one presses the button.

## The idea

The laptop doesn't start. No light, no sound. Everybody then does the same, and holds the button down, for five seconds, for ten. Nothing. What few know is that behind this one button there are several. Which one you press depends on how long. If you hold it for half a minute, something quite different happens from what happens at ten seconds. The laptop forgets. It forgets the time and its settings, down to the state in which it left the factory, and tries to begin again. Sometimes that is enough, if it wasn't broken but had only got tangled up. But this button is well hidden, so that nobody presses it by mistake. Let go after twenty seconds, and nothing has happened. Hold on after the light has blinked, for a good forty seconds, so as to be quite sure, and nothing has happened either. And without the charger nothing happens at all, and the laptop doesn't say so.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Charger in, hold the power button for about 30 to 35 seconds until the light has blinked three times, then let go | read from Dell, summarised ([article 000125880](https://www.dell.com/support/kbdoc/en-us/000125880/)) |
| Under 25 or over 40 seconds it is broken off. The same if the charger is pulled out | read in the same article |
| It resets the date and the BIOS settings. The TPM, the passwords and the logs stay | read in the same article |
| Afterwards Windows may not start until a setting for the drive is put back | read in the same article |
| Since June 2025 it can be blocked if a BIOS password has been set | read in the same article |
| It is there on Intel laptops from about 2017 on, and since 2018 in a better kind that also restarts the inner power circuits | read in the same article |
| On desktops from 2020 on it is 30 seconds, then two to five minutes of patience. BitLocker may ask for its number | read from Dell, summarised ([article 000126023](https://dell.com/support/kbdoc/en-au/000126023)) |
| On older desktops one has to open the case and move a jumper | read in the same article |
| How many dead laptops it brings back | not known |
| 100 laptops that don't start, of which 70 have only got tangled up | illustrative |

**Added up:** From 25 to 40 seconds there is a window of 15 seconds. Someone who holds the button for ten misses it by 15, and someone who counts slowly to 45 misses it by five. Of a minute, a quarter is right.

## The picture

No address of a picture was seen. Use a drawing of a button with a long dial round it. Do not copy anything.

## The map

In the middle is a power button, as large as a plate, and round it runs a dial with 60 seconds. **On the dial only one piece is green, from 25 to 40.** A hand starts when the visitor presses. **Before the green nothing happens, and behind it nothing happens either. If one lets go in the green, a door opens behind the button.** At the side dangles a charger. **If it isn't plugged in, the whole dial is grey, and the hand goes round just the same.** Behind the door is a small room with a clock and a board full of switches. **The clock springs to an old date, and all the switches fall back into their first position.** One of them says how the drive is addressed. **If it had been moved, Windows doesn't find its drive afterwards.** In a corner stands a safe with the passwords, and it isn't touched. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `half-a-minute`. **Ledger:** 100 laptops that don't start: work again, unchanged, awake but without Windows. The total is 100 on every step.

| Step | What happens | Work / unchanged / without Windows | Seconds |
|---|---|---|---|
| 1 | Everybody presses as they always do | 0 / 100 / 0 | 10 |
| 2 | Long enough, but the charger is in the bag | 0 / 100 / 0 | 33 |
| 3 | Long enough, with the charger | 60 / 30 / 10 | 33 |
| 4 | Instead, to be quite sure, a little longer | 0 / 100 / 0 | 45 |
| 5 | After step 3, the setting for the drive is put back on ten | 70 / 30 / 0 | 33 |

Step 3 makes the claim: the same button, 23 seconds longer, and 70 of 100 are awake. Step 4 is the cruellest line. Whoever does it has done everything right and then five seconds too much, and goes to the repair shop. How many really come back isn't known. The 70 are assumed, and the 30 are truly broken.

## Components, builds and tour

- **Categories:** button, dial, green piece, charger, light, clock, board of switches, safe.
- **Builds:** A tangled laptop. A broken one. One with a BIOS password, where the green piece is missing.
- **Signature step:** `twenty-three-seconds-longer`
- **Question:** You have held the button for 33 seconds, and nothing has happened. What do you look at first? A: whether the charger is in and has power. B: the screen. C: the date. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Outside the green piece no laptop changes its state.
- Without the charger, no length is right.
- The safe looks the same before and after.

## Open questions

- The article says 30 to 35 seconds in one place and draws its limits at 25 and 40. The twin shows the limits and advises the narrower range.
- Does it exist on today's AMD laptops? A few Alienware models are named, and nothing general is said.
- Is a file ever lost? The article for desktops says no. For laptops it speaks only of settings. The twin should say plainly that the drive isn't touched, once that has been read for laptops as well.
