# Dell Optimizer: locks the laptop a minute after you leave, and sometimes when you have only turned your head

- **Twin:** [`DellOptimizer/`](../DellOptimizer/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` keeps the secret that opens the laptop. `DellPro7Webcam` is about light on a sensor. Neither asks what happens after you have signed in and gone for coffee.

## The idea

A laptop locks itself when nobody has typed for a while. That is a guess, and it is wrong in both directions. If you leave, the screen stays open for ten minutes. If you read a long page, it goes dark in front of you. Dell Optimizer looks. A camera with a sensor sees whether a face is there, and a minute after the face is gone the laptop locks. That is much nearer to the truth, and it is still not the truth. The camera does not know that you left. It knows that it sees no face. Turn to the big screen on your left, put on a mask, sit with a window behind you, and for the camera you have gone.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Walk Away Lock locks when the user is not in view, after 60 seconds unless changed | read from Dell, summarised ([Dell Optimizer 6.0](https://www.dell.com/support/kbdoc/en-in/000273253/dell-optimizer-6-0-overview-and-common-questions?lang=en)) |
| It can lock with somebody in front of it: when the face is turned by about 90 degrees or more, when a mask, sunglasses or a hand hide it, in poor light, or when it is out of the camera's view | read from Dell, summarised ([KB 000209973](https://www.dell.com/support/kbdoc/el-gr/000209973/dell-optimizer-walk-away-lock-is-a-feature-of-users-presence-detection-module?lang=en)) |
| In the sister program for home laptops it waits while a program uses sound or picture, as in a video call | read from Dell, summarised ([My Dell 2.0](https://www.dell.com/support/kbdoc/en-uk/000198738/my-dell-2-0-user-presence-detect)). Whether Optimizer does the same was not found |
| The laptop needs the right sensor. Not every model has one | read from Dell, summarised ([Dell Optimizer 5](https://www.dell.com/support/kbdoc/en-us/000128673)) |
| Without it, Windows locks after ten minutes | illustrative. Every company sets its own time |
| A day of 480 minutes at the desk: six breaks of 15 minutes, and 390 at work, 60 of them turned to a second screen | illustrative |

**Added up:** 6 x 15 = 90 minutes away. With ten minutes of waiting 60 of them are open. With one minute it is 6.

## The picture

This is a program, and its pictures are screens. Dell's article on version 6 has one, and no address of it was seen. Pair the switch for the lock, the time and the switch for waking up. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A desk from above: the laptop in the middle, a big screen to the left, a door. From the laptop's camera **a cone of view**, and a person who sits, turns, leaves. Above, a strip of the day in **three colours: in use, open with nobody there, locked with somebody there**. A pointer on the strip shows the moment. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `presence`. **Ledger:** the minutes of the day: as it should be, open with nobody there, locked although somebody is there. The total is 480 on every step.

| Step | What happens | Right / open / locked out |
|---|---|---|
| 1 | Only Windows' clock, ten minutes | 420 / 60 / 0 |
| 2 | Walk Away Lock, one minute, and only the laptop on the desk | 474 / 6 / 0 |
| 3 | The big screen stands to the left. An hour is spent looking at it, with the face turned away | 415 / 6 / 59 |
| 4 | The laptop is moved until its camera sees the face from the side by less than 90 degrees | 474 / 6 / 0 |
| 5 | Annoyed by a morning like step 3, somebody else has switched it off | 420 / 60 / 0 |

Step 2 makes the claim. Step 3 is the cost and step 5 what comes of it. A safeguard that bothers people is switched off, and then it guards nothing.

## Components, builds and tour

- **Categories:** the sensor, the time, waking when you come back, dimming when you look away, a warning when somebody stands behind you, calls and films, the other parts of the program for battery, sound and network.
- **Builds:** A bank's counter, where one open minute is already too many. A home office with two large screens and nobody else in the flat, where the clock does.
- **Signature step:** `no-face-is-not-gone`
- **Question:** You sit at your desk and look at a screen far to your left for two minutes. What does the laptop do? A: it stays open. B: it may lock. C: it dims the other screen. Answer: B.

## Tests that only this twin has

- The three figures add to 480 on every step.
- The engine decides only from what the camera sees. It may not read whether the person is there.
- A shorter time never makes the open minutes more, and never the locked-out ones fewer.
- Without the sensor, step 2 is the same as step 1.

## Open questions

- Which of today's Dell Pro laptops have the sensor, and whether an outside monitor with a camera can take over.
- How often it locks somebody out in real life. No figure was found, and step 3 is the extreme case of one long hour.
- What the camera keeps. People will ask at once, and the page should answer from Dell's own text.
