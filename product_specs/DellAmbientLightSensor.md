# Dell ambient light sensor: sets the screen by the light that falls on it, and can't see the bright window you are looking at

- **Twin:** `DellAmbientLightSensor` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellDynamicBacklightControl` looks at the picture and turns the lamp down. `PhysicsDisplay` lets a room be bright and reckons what the lamp needs. This one looks at the room, through a hole the size of a pinhead, and only in one direction.

## The idea

Beside the camera at the top of a laptop's screen there is a dark dot, and behind it a small eye. It doesn't take pictures. It only knows one thing, how much light is arriving. If much is arriving, it makes the screen brighter, and in the evening darker again. That spares the eyes and the battery, and one forgets that it exists. But this eye looks where the camera looks, at you and at the wall behind you. What you see, it doesn't see. If you sit with your face to a window, the wall behind you lies in shadow. So the little eye reports that it has got dark, and turns the screen down, just when you are blinking past it into the sun. It is no fault. It was asked how light it is where the screen is, and it answered. The question should have been how light it is where you are looking.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The sensor is usually a small dot beside the camera above the screen. It makes the screen brighter in bright rooms and darker in dark ones | read from Dell, summarised ([article 000137814](https://www.dell.com/support/kbdoc/en-us/000137814)) |
| Clouds, curtains and flickering lamps can make the screen go up and down all the time | read in the same article |
| It can be switched off in the BIOS | read in the same article |
| On older laptops it sat in a small window below the screen, and it didn't work properly if something covered it | read from Dell, summarised ([article 000127395](https://www.dell.com/support/kbdoc/en-ed/000127395/co-je-to-ambient-light-sensor-feature-on-a-portable-computer-and-how-do-i-adjust-the-settings-kb-article-301197?lang=en)) |
| On two XPS models it did nothing at all if the slider for brightness stood at 0%. Microsoft says that is intended, since the slider only shifts what the sensor finds | read from Dell, summarised ([article 000124125](https://www.dell.com/support/kbdoc/en-al/000124125/ambient-light-sensor-not-triggering-when-brightness-set-to-0)) |
| On the Dell Pro Precision 7 14 and 16 it could go wrong after waking up, until a Windows update in February 2026 | read from Dell, summarised ([article 000426886](https://www.dell.com/support/kbdoc/en-us/000426886/ambient-light-sensor-does-not-function-and-change-brightness-automatically?lang=nl)) |
| That it looks towards the user and so misses a window behind the screen | inferred from its place |
| A working day of 600 minutes, and how long the screen suits | illustrative |

**Added up:** The day has ten hours. With a fixed setting the screen suits for half of it, by assumption. With the sensor and a window at the side it is 560 of 600 minutes. With the same sensor and the window straight ahead it is 260, which is worse than with none.

## The picture

No address of a picture was seen. Use a drawing of a laptop between a person and a window. Do not copy anything.

## The map

A room from above: a desk, a laptop, a person, a window. The sun moves round the house. **From the dot above the screen a narrow cone goes out towards the person, and only what lies in the cone counts.** A second cone goes from the person's eyes past the laptop. **The two cones look in opposite directions.** A dial shows what the small eye reports, and another how bright the screen is. The visitor can turn the desk. **If the window is at the side, both cones get about the same, and the dials move together. If it is behind the laptop, the one cone is full of sun and the other full of shadow, and the screen goes dark in front of a dazzled face.** There is a strip of tape that one can stick over the camera. **If it is a little too wide, it covers the dot as well, and for the laptop it is night.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `small-eye`. **Ledger:** the 600 minutes of a working day: the screen suits, is too dark, is too bright. The total is 600 on every step.

| Step | What happens | Suits / too dark / too bright (minutes) | What the small eye sees |
|---|---|---|---|
| 1 | Fixed brightness, window at the side | 300 / 180 / 120 | not asked |
| 2 | Sensor on, window at the side | 560 / 20 / 20 | the room |
| 3 | Sensor on, window behind the laptop | 260 / 320 / 20 | the wall behind you |
| 4 | Window at the side again, and tape over the camera and the dot | 120 / 480 / 0 | nothing |
| 5 | Tape off, but the slider is at 0% | 60 / 540 / 0 | the room, and it doesn't help |

Step 3 makes the claim: the sensor works perfectly, and for five hours the screen is too dark. Step 4 is something that people do for quite another reason. All the minutes are assumed. What can be relied on is the direction in which they move.

## Components, builds and tour

- **Categories:** dot, cone, window, desk, eyes, dial, slider, tape.
- **Builds:** Window at the side. Window in front. Window behind you, where the screen gets too bright instead.
- **Signature step:** `it-looks-at-you-and-not-with-you`
- **Question:** Your screen gets darker as soon as the sun comes in through the window in front of you. What helps without changing any setting? A: turning the desk. B: cleaning the screen. C: a new battery. Answer: A.

## Tests that only this twin has

- The three figures add to 600 on every step.
- What lies behind the laptop never changes the dial of the small eye.
- With the dot covered, the screen is as in the darkest room.
- With the slider at 0%, no light in the room changes the screen.

## Open questions

- Which of today's Dell laptops have it, and is it on when they are new? Dell's old article says off, and the newer one doesn't say.
- Some light from a window in front falls on ceiling and walls and reaches the dot after all. The twin leaves that out, and in a white room it is a good deal.
- The rule about 0% was read for two models with one kind of screen. Whether it holds in general wasn't.
