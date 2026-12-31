# Dell keyboard backlight: comes on when you press a key, which is just after you needed it to find one

- **Twin:** `DellKeyboardBacklight` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellProKM555` shows that a keyboard's battery goes by the hours it is awake. The spec for `DellAlienwareProKeyboard` spends nearly all of its battery on light. The spec for `DellAmbientLightSensor` follows the light in the room. This one is about when a light goes on, and it hardly has anything to do with the battery.

## The idea

The keys of a laptop glow, so that one can find them in the dark. After a few seconds without typing the light goes out, and that saves current. So far it is sensible. But what brings it back? A key. In the dark one looks for the right key, doesn't see it, presses some other, and then there is light. The light comes when it is no longer needed for this. Whoever types a lot never notices, because for them it never goes out. Whoever reads and presses something every few minutes looks for it in the dark each time. The remedy is a setting. The light may stay for a minute, or for ever. It costs a little of the battery, and one would think that this is why the time is so short. By the twin's estimate it is so little that one can hardly measure it. The short time is a habit and not a need, and it can be changed.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Many Dell laptops have a time in the BIOS after which the light goes out, counted from the last key press. Common values are 5, 15, 30 or 60 seconds and always on | read from Dell, summarised ([article 000132120](https://www.dell.com/support/kbdoc/en-us/000132120/)) |
| On the Latitude 5300 there are two such times, one on mains and one on battery. Both can be set from 5 seconds to 15 minutes or never, and both are at 10 seconds by default | read in a copy of Dell's guide, summarised ([Latitude 5300, page 28](https://manualowl.com/m/Dell/Latitude-5300/Manual/590936?page=28)) |
| There "dim" is half the brightness and "bright" is all of it | read in the same guide |
| On the XPS 15 9550 a customer found 10 seconds as well, one time for both, and at most 12 hours | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/xps/xps-15-9550-tutorial-set-keyboard-backlight-timeout-up-to-12-hrs/647f8281f4ccf8a8de13ae67)) |
| The light comes on when keys are pressed. A shorter time saves battery, and Dell gives no figure for it | read in article 000132120 |
| Where there is a sensor for the room light, it can have a say as well | read in the same article |
| That a touch on the touchpad also brings the light on many models | from memory. If so, it is the way out, and few know it |
| 0.5 W for the light, and an hour on a night train | illustrative |

**Added up:** One hour is 3,600 seconds. Someone reads and types 20 times for 30 seconds, which makes 600 seconds. With 10 seconds after each, 200 are added. At 0.5 W, 800 seconds are 0.11 Wh, and the whole hour would be 0.5 Wh. Of a pack of 54 Wh that is about 1%.

## The picture

No address of a picture was seen. Use a drawing of a cellar staircase with the switch at the bottom. Do not copy anything.

## The map

A night train is seen from the side, and in it somebody with a laptop. The screen glows, and the keys are dark. **A hand hovers over them and looks for one.** Under the keyboard runs a band for one hour. **It is bright where somebody types, pale where the light burns for nobody, and black where it is off.** **At the end of each black stretch stands a small question mark, and there the hand came down in the dark.** At the side is a dial for the seconds, from 5 to "always". **When it is turned up, the pale parts grow and the question marks disappear, but only when the pale parts touch each other.** Beside it stands a battery with a slice cut off, and it is so thin that a magnifying glass lies next to it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-switch-at-the-bottom`. **Ledger:** the 3,600 seconds of an hour: lit while typing, lit while nobody types, dark. The total is 3,600 on every step.

| Step | What happens | Lit and typing / lit for nobody / dark | Times a key was sought in the dark |
|---|---|---|---|
| 1 | Somebody reads and types 20 times. The light is switched off altogether | 0 / 0 / 3,600 | 20 |
| 2 | The light goes out after 10 seconds, as it does by default | 600 / 200 / 2,800 | 20 |
| 3 | After 60 seconds | 600 / 1,200 / 1,800 | 20 |
| 4 | Never | 600 / 3,000 / 0 | 0 |
| 5 | After 10 seconds again, but now somebody writes a letter, with pauses of a few seconds | 3,000 / 600 / 0 | 1 |

Step 2 makes the claim: the light is on for 800 seconds, and it was missing at every one of the twenty moments for which it is built. Step 3 is worth a look too. It costs nearly seventeen more minutes of light and helps nobody, because the pauses are longer than a minute. Step 4 is the cost, about 0.4 Wh more in the hour, and a glow that may disturb the person in the next seat.

## Components, builds and tour

- **Categories:** key, light, hand, band, question mark, dial, magnifying glass, neighbour.
- **Builds:** The reader on the train. The writer. A laptop with a sensor for the room light.
- **Signature step:** `the-light-comes-after-the-key`
- **Question:** The keyboard light goes out after 10 seconds. When does it help least? A: while you type. B: when you want to press one key after a long pause. C: when the battery is low. Answer: B.

## Tests that only this twin has

- The three figures add to 3,600 on every step.
- The light never comes on before a key is pressed.
- A longer time never makes "dark" longer.
- As long as the time is shorter than the pauses, the number of question marks stays the same.

## Open questions

- Does the touchpad wake the light, and on which models? The central claim gets weaker where it does, and the twin should show that as the better way.
- How much does the light take? 0.5 W is assumed. A measurement would settle whether the short time is only a habit.
- Are 10 seconds still the default on the Dell Pro and XPS models of today? The guide read is for a Latitude of 2019.
