# Alienware 32 4K 165Hz OLED Monitor (AW3226Q): leaves out the pictures that the graphics card wouldn't have drawn anyway

- **Twin:** [`DellAlienwareAW3226Q/`](../DellAlienwareAW3226Q/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienware27QDOLED` compares two screens by how sharp they are in motion. The spec for `DellAlienware27DualResolution` gives up picture for speed. This one gives up speed, and asks who will miss it.

## The idea

Gaming screens are sold by one number, and it gets larger each year. Many with this picture size show 240 pictures a second. This one stops at 165 and costs 699 dollars. What is missing in the comparison is the computer. Somebody has to draw these pictures, and there are more than eight million dots in each. A strong graphics card makes about 40 of them a second in the heaviest games. On both screens these are the same 40. The other 200 on the dearer one stay empty places. With help from tricks in the card it may be 110, and 165 is still not reached. So for most games the money is saved on something that never happened. It is different for those who play light, quick games on a strong card. There the card does make 240, and a third of them can't be shown.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 31.5 inches, 3840 by 2160, up to 165 Hz, 250 cd/m² in normal use and 1,000 at the peak on 3 percent of the picture | read in Dell's fact sheet, summarised ([copy at mobiFlip](https://www.mobiflip.de/wp-content/uploads/2026/09/aw3226q-fact-spec-sheet.pdf)), in a copy from 2026-12-28 |
| Two sockets for HDMI 2.1 and one for DisplayPort 1.4 | read on the same sheet |
| 699 dollars. Lower refresh than competing OLED screens, very clear letters, no speakers, three years of cover that includes burnt-in pictures | read in a review, summarised ([PCWorld](https://www.pcworld.com/article/3261900/alienware-aw3226q-review.html)), in a copy from 2026-12-28 |
| Announced for autumn 2026. A comparable screen from another maker costs over 1,000 dollars | read in a report, summarised ([PC Gamer](https://www.pcgamer.com/hardware/gaming-monitors/alienware-aims-at-more-price-points-people-can-actually-reach-announces-a-tandem-oled-gaming-monitor-at-a-much-lower-price-than-our-current-top-pick/)) |
| Two heavy games run at about 40 pictures a second at this size on an RTX 5080 | read in a review of the card, summarised ([Tom's Hardware](https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5080-review/4)) |
| 240 Hz for the dearer kind | from memory of several such screens |
| 110 with help, and 240 in a light game | illustrative |

**Added up:** 3840 times 2160 are 8,294,400 dots. 240 less 165 are 75 pictures a second, or 31 percent, that this screen can never show. At 40 pictures, 200 places stay empty on the faster screen and 125 on this one. At 165 pictures and 30 bits a dot, 41 gigabits a second are needed without the pauses. That is more than DisplayPort 1.4 carries, so the picture is compressed there.

## The picture

The fact sheet and the reviews have photographs. They belong to them, and no address of Dell's own was seen. Look for the product page before building, and until then use a drawing of the screen with a film strip. Do not copy anything.

## The map

**A film strip with 240 frames, which is one second of the dearer screen, runs across the whole width. The last 75 frames are hatched, because this screen doesn't have them.** On the left stands a graphics card with a small hand that puts pictures into the frames, one after another. **Where the hand stops, the frames stay white.** Below the strip are the two screens, and **over each is a counter of pictures that were really shown.** At the side hang two price tags. A row of game boxes can be put on the card, from heavy to light. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `frames`. **Ledger:** the 240 places in one second of the faster screen: shown on this one, free on this one, beyond it. The total is 240 on every step.

| Step | What happens | Shown / free / beyond | The faster screen shows |
|---|---|---|---|
| 1 | Work on the desktop, with 60 pictures | 60 / 105 / 75 | 60 |
| 2 | A heavy game. The card makes 40 | 40 / 125 / 75 | 40 |
| 3 | The same with the card's tricks switched on | 110 / 55 / 75 | 110 |
| 4 | An old, light game. The card makes 240 | 165 / 0 / 75 | 240 |
| 5 | In the evening a film with 24 pictures | 24 / 141 / 75 | 24 |

Step 2 makes the claim: the two screens show the same, and one of them cost much less. Step 4 is the cost. There the last column finally is larger than the first figure, and for a person who plays only that, this is the wrong screen.

## Components, builds and tour

- **Categories:** panel, graphics card, HDMI, DisplayPort, refresh, game, tricks of the card, stand, warranty, price.
- **Builds:** A strong card and heavy games. A strong card and one quick game all evening. A laptop for work, for which the clear letters matter and nothing else.
- **Signature step:** `the-same-forty-on-both`
- **Question:** A game runs at 40 pictures a second. How many more does a 240 Hz screen show than this one? A: 75. B: none. C: 200. Answer: B.

## Tests that only this twin has

- The three figures add to 240 on every step.
- What lies beyond is 75 on every step, whatever the card does.
- This screen never shows more pictures than the card makes.
- The faster screen shows more only when the card makes more than 165.

## Open questions

- What do the 240 Hz screens of Dell's own cost today at this size? The comparison should stay in one family.
- Does a faster screen help even at 40 pictures, because each is drawn onto it more quickly? A little, and the twin should say so.
- How often do players really get above 165 at this size? One table with twenty games would settle for whom this screen is right.
