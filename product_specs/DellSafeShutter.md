# Dell SafeShutter: shuts the camera's eye by itself after each call, so that nobody has to remember it, and opens it by itself as well

- **Twin:** [`DellSafeShutter/`](../DellSafeShutter/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProP27Conferencing` has a shutter that a hand closes, on a monitor. The spec for [`DellRuggedControlCenter`](DellRuggedControlCenter.md) makes a whole laptop dark with one key. Here no hand and no key is needed, and the question is who has the say instead.

## The idea

Many people have a strip of tape over their laptop's camera. It comes off for a call and is forgotten afterwards, or it stays on and everyone sees grey. This laptop has a small shutter in front of the lens and moves it itself. When a program for calls starts the camera, it opens, and when the call is over it shuts with a click. So for the whole rest of the day the lens is really covered, by a thing one can see and not by a promise. That is better than tape, because it doesn't depend on memory. It depends on something else now. The shutter opens because a program wants it to. One has allowed that once, for the programs one trusts. For the case that one doesn't, there is a key that keeps it shut, whatever any program says.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The shutter opens and closes with programs for video calls, but only if one has given permission | read from Dell, summarised ([blog on SafeShutter](https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/)) |
| F9 shuts the camera off and F4 the microphone, in hardware. Both outrank the programs | read in the same blog |
| A light shows that the camera is in use, and a click that it has shut | read in the same blog |
| It came with the Latitude 9420 and 9520 | read in the same blog, which is from 2021 |
| Dell still describes it in its buying guide as an automated shutter on select models | read from Dell, summarised ([guide to laptop cameras](https://www.dell.com/en-us/lp/hmc-laptop-cameras)), in a copy from 2026-11-05. It names no model |
| On the Latitude 9440 the shutter could stick shut after some time. Dell gives a newer driver as the cure | read from Dell, summarised ([article 000219930](https://www.dell.com/support/kbdoc/en-in/000219930/det-g&)) |
| Which of today's Dell Pro laptops have it | not known |
| A working day of 480 minutes with 90 minutes of calls | illustrative |

**Added up:** Without a shutter the lens is bare for all 480 minutes, and for 390 of them nobody needs it. With SafeShutter it is bare for 90. With a slider that is opened by hand at ten o'clock, two hours into the day, and then forgotten, it is bare for 360.

## The picture

No address of a picture was seen. Use a drawing of the lens with its shutter. Do not copy anything.

## The map

The upper edge of a laptop's screen is drawn very large. **In the middle is a round lens, and a small shutter with a coloured mark slides in front of it.** **From the shutter one thread runs down to a row of programs, and another to a key in the top row of the keyboard.** The key's thread is thicker and is on top. **One program in the row has a key ring with a permit on it, and the shutter moves when it wakes.** Beneath runs a day from eight to four, with light pieces for bare and dark ones for covered. Two more days lie below, one with a slider and one with tape. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `shutter`. **Ledger:** the 480 minutes of a working day: covered, bare in a call, bare for nothing. The total is 480 on every step.

| Step | What happens | Covered / in a call / for nothing | Who decided |
|---|---|---|---|
| 1 | A laptop without a shutter | 0 / 90 / 390 | nobody |
| 2 | One with a slider, opened at ten for the first call and forgotten | 120 / 90 / 270 | a hand, once |
| 3 | SafeShutter | 390 / 90 / 0 | the program for calls |
| 4 | A program with a permit turns the camera on for five minutes, without a call | 385 / 90 / 5 | the program |
| 5 | F9 is pressed in the morning and forgotten | 480 / 0 / 0 | a hand, once |

Step 3 makes the claim: the last figure is zero, and nobody has done anything for it. Step 4 is the limit. The light is on and the click was heard, but the shutter didn't ask. Step 5 shows that one can forget on this side too.

## Components, builds and tour

- **Categories:** lens, shutter, programs, permit, key, light, click, slider, tape.
- **Builds:** Someone with six calls a day. Someone with none. A laptop whose shutter sticks, on which every call is black.
- **Signature step:** `nobody-had-to-remember`
- **Question:** The shutter moves by itself with the program for calls. What do you do if you want to be sure that it stays shut, whatever a program wants? A: close the program. B: press F9. C: turn down the screen's brightness. Answer: B.

## Tests that only this twin has

- The three figures add to 480 on every step.
- With F9 pressed, no program ever opens the shutter.
- Without a permit the shutter doesn't move for a program.
- While the lens is bare and the camera is in use, the light is always on.

## Open questions

- Which laptops on sale today have it? Without an answer, the twin would show a thing from 2021 to 2023.
- What does the shutter do if a program with no permit uses the camera? If it stays shut the picture is black, and that would be a sixth step.
- Is the light in the same circuit as the camera? Only then is the last test true for every program.
