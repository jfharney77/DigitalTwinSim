# Dell Pro 17 Monitor (E1715S): is still nearly square, because the program it shows will never be rewritten

- **Twin:** `DellMonitorE1715S` · **Family:** client · **Status:** proposed
- **Nearest twin:** the spec for `DellMonitorP2425E` asks what a taller screen gives a page and takes from a film. Here nobody chooses the shape. It was chosen twenty years ago by somebody who has left the firm.

## The idea

In a dairy stands a filling machine, and in its steel door is a screen. The program on it was written when all screens had this shape, five wide and four high, and it draws exactly 1,280 by 1,024 dots. The machine runs perfectly and will run for another fifteen years. The screen lasts six. So every six years somebody needs a new screen in a shape that no one has at home any more. A cheap wide one costs little more or even less, and then the round tanks on the picture become eggs, or the bottom row with the stop button is missing. And it doesn't fit into the hole. This small screen is among the last that still have the old shape. It is a spare part and not a monitor. The day it is no longer made, a machine worth a hundred thousand has a problem of a hundred.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 17 inches, 1,280 by 1,024 dots, five to four, 60 Hz, 250 cd/m² | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/dell-17-monitor-e1715s/apd/210-agpo/monitors-monitor-accessories)), in a copy from 2026-12-09 |
| Sockets for VGA and DisplayPort, with a VGA cable in the box | read on the same page |
| 14.7 inches wide and 12.1 high without its foot, with four holes at the back, 100 mm apart | read on the same page |
| 102.93 dollars, "temporarily out of stock" | read on the same page |
| On the market since 2014 | from the sheet of Dell products that this work follows |
| Other shops list it too, one as Dell Pro 17 | from the titles of offers, for example at [Bechtle](https://www.bechtle.com/de-en/shop/dell-pro-17-e1715s-monitor--4688861--p) |
| A small wide screen of the present day has 1,920 by 1,080 dots and is about 50 cm wide, and a small panel for machines has 1,366 by 768 | from memory |
| Who buys it and what for | inferred. Dell's page says nothing about machines |
| The dairy, six years and fifteen | illustrative |

**Added up:** 1,280 times 1,024 are 1,310,720 dots. On a screen with 768 lines, 256 are missing, and 256 times 1,280 are 327,680 dots, a quarter of the picture. Drawn out to 1,920 by 1,080, everything is 1.5 times as wide and only 1.05 times as high, so a circle becomes 42 percent wider than it is tall. The hole for a screen of 14.7 inches measures 373 mm.

## The picture

Dell's shop shows it at `https://i.dell.com/is/image/DellContent/content/dam/ss2/products/electronics-and-accessories/dell/monitors/e-series/dle1715s-11130006-lfp-0025rf.png`. The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the steel door. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A steel door with a hole, seen from the front. **In the hole a screen, and on it the picture of the plant: three round tanks above, a row of buttons below, and quite at the bottom a red one.** To the right on a workbench lie three other screens with their widths written on them. **When one of them is held against the hole, it either stands out on both sides or leaves the bottom row dark.** **Over the door hangs a frame that shows the tanks as they ought to be, for comparison.** On a shelf stands a box with one spare, and beside it a calendar of years. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `swap`. **Ledger:** the 1,311 thousand dots that the program draws: right, drawn out of shape, missing. The total is 1,311 on every step.

| Step | What happens | Right / out of shape / missing | Fits the hole |
|---|---|---|---|
| 1 | The old screen is dark. Somebody brings the wide one from the office | 0 / 1,311 / 0 | no |
| 2 | They set it so that it keeps the shape. The sides stay black | 1,311 / 0 / 0 | no |
| 3 | A smaller one that fits into the hole has too few lines | 983 / 0 / 328 | yes |
| 4 | The screen in the old shape arrives and is screwed on | 1,311 / 0 / 0 | yes |
| 5 | Six years later. If there is still one, everything is as in step 4. If not, as in step 3 | 983 / 0 / 328 | yes |

Step 4 makes the claim: only here do both columns say yes. Step 5 is the cost. It can be avoided with one box on a shelf, bought while there still are any.

## Components, builds and tour

- **Categories:** panel, VGA, DisplayPort, foot, holes at the back, cable, machine, program, steel door, spare.
- **Builds:** The dairy with a hole in steel. A cash desk with an old program and free space, where step 2 is enough. A hospital device that may be repaired only with the same part.
- **Signature step:** `both-columns-say-yes`
- **Question:** The old program draws 1,024 lines and the new screen has 768. What happens? A: everything gets smaller by itself. B: a part of the picture is missing. C: the program adjusts. Answer: B.

## Tests that only this twin has

- The three figures add to 1,311 on every step.
- A circle in the program is a circle on the screen exactly when nothing is out of shape.
- No screen that is wider than 373 mm ever fits the hole.
- The red button is on the last line of the program, and it is missing whenever anything is.

## Open questions

- Is it still being made, or is the last stock being sold? The page says that it is out of stock for a time.
- Would a wide screen with a small box that converts the picture do? For the picture yes, for the hole no.
- How long does Dell promise a screen of the E series? A figure would tell the dairy how many to put on the shelf.
