# Alienware hybrid graphics: lets the big graphics chip sleep by sending its pictures the long way round, and the long way is slower

- **Twin:** `DellAlienwareHybridGraphics` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellAlienware` follows the power from the wall into a gaming laptop. `DellXPS14` puts the big processor cores to sleep. `NvidiaGSync` has the screen wait for the picture. This one is about the road between the chip and the screen.

## The idea

A gaming laptop has two chips that can draw. The big one is made for games and eats accordingly. The small one sits in the processor and can do a letter or a film with next to nothing. So the clever thing is to let the big one sleep until a game starts. For that the screen has to be joined to the small one, because somebody has to draw while the big one is asleep. When it wakes, it hands its pictures to the small one, and the small one passes them on. That is the long way round, and on Dell's Area-51 laptops it ends at 144 pictures a second. There is a switch in the BIOS that joins the screen straight to the big chip. Then the same screen can do 300. But now the big one may never sleep, not even over a letter. So the figure in the brochure and the hours on the battery don't belong to the same laptop on the same day. And there is a small joke in it. After the switch Windows stays at 144, because that is what it was set to last.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On the Alienware 16 Area-51 and 18 Area-51 hybrid mode goes up to 144 Hz and discrete mode up to 300 Hz | read from Dell, summarised ([article 000303535](https://www.dell.com/support/kbdoc/en-ie/000303535/alienware-16-area-51-aa16250-and-18-area-51-aa18250-refresh-rate-does-not-change-when-the-graphic-mode-is-switched-in-the-bios?lang=en)) |
| After the change in the BIOS Windows keeps 144 Hz, and 300 has to be chosen by hand | read in the same article |
| In hybrid mode the USB-C and HDMI sockets hang on the big chip, and while the laptop starts the small one draws. A monitor at those sockets stays dark until Windows is there | read from Dell, summarised ([article 000303738](https://www.dell.com/support/kbdoc/en-ie/000303738/monitors-plugged-to-closed-alienware-area-51-laptops-have-no-display-during-a-restart?lang=en)) |
| The change of mode needs a restart, and the small chip uses much less power | read from Dell, summarised (article 000190229 on switching between the two) |
| A program that watches the big chip can keep the mode from changing. Dell's own Command Center did so until version 6.15.59.0 | read from Dell, summarised ([article 000516347](https://www.dell.com/support/kbdoc/en-us/000516347/)) |
| The 16 Area-51 has a battery of 96 Wh | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/cty/pdp/spd/alienware-area-51-aa16250-gaming-laptop)) |
| A game that manages 240 pictures a second, 16 W for the laptop over a letter, and 16 W more for a big chip that is awake and bored | illustrative |

**Added up:** Of 300 places for a picture in a second, hybrid mode shuts 156. A game with 240 pictures fills the 144 that are left. Over a letter 96 Wh last six hours at 16 W, and three hours at 32 W.

## The picture

No address of a picture was seen. Use a drawing of a laptop with its lid open and two chips under the keyboard. Do not copy anything.

## The map

The laptop is seen from above without its keyboard. **On the left lies a small chip with a lamp, on the right a big one in a bed.** The screen stands behind them, with 300 small slots in its lower edge. **A narrow road runs from the small chip to the screen, and on it a sign says 144.** **When the big one wakes, it carries its pictures over to the small one, and they go down the narrow road.** Pictures that don't fit fall beside it. **On the far side lies a second road, straight from the bed to the screen, with a barrier in front of it.** If the barrier goes up, the bed folds away. A battery at the front has a clock on it. In front of the slots sits a clerk from Windows with a slip of paper on which 144 is written, and the clerk goes on reading from it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-roads`. **Ledger:** the 300 places for a picture in one second: filled, shut, open but empty. The total is 300 on every step.

| Step | What happens | Filled / shut / empty | Hours on the battery over a letter |
|---|---|---|---|
| 1 | Hybrid, a letter at 60 pictures a second. The big chip sleeps | 60 / 156 / 84 | 6 |
| 2 | Hybrid, a game that could do 240 | 144 / 156 / 0 | 6 |
| 3 | The BIOS is set to the straight road. Windows still says 144 | 144 / 156 / 0 | 3 |
| 4 | Somebody sets Windows to 300 | 240 / 0 / 60 | 3 |
| 5 | The same laptop on a train, over a letter | 60 / 0 / 240 | 3 |

Step 4 makes the claim: the same game on the same chip shows 96 more pictures a second, because of a road and not because of the chip. Step 3 is the trap, for the hours are already gone and nothing has been gained. Step 5 is the cost. For 60 pictures a big chip stays up all day.

## Components, builds and tour

- **Categories:** small chip, big chip, bed, narrow road, straight road, barrier, slip of paper, battery.
- **Builds:** Hybrid. Straight. Hybrid with a monitor at the HDMI socket.
- **Signature step:** `same-chip-shorter-road`
- **Question:** An Area-51 laptop is changed to discrete mode in the BIOS. What does the screen run at right after it? A: 300 Hz. B: 144 Hz, until somebody changes it in Windows. C: 60 Hz. Answer: B.

## Tests that only this twin has

- The three figures add to 300 on every step.
- In hybrid mode never more than 144 are filled.
- With the straight road the big chip never sleeps.
- A monitor at the HDMI socket keeps the big chip awake in both modes.

## Open questions

- The article gives 300 Hz for both sizes together. The 16-inch model's page now lists a 240 Hz OLED screen. So 300 may belong to the larger one or to an earlier screen, and the build should name one laptop.
- What does the big chip really draw when it is awake and has nothing to do? The 16 W are made up, and the six and three hours hang on them.
- Newer models can change roads without a restart, which NVIDIA calls Advanced Optimus. Dell's articles name it. If it works on the chosen laptop, step 3 disappears, and the idea is about a road that changes by itself.
