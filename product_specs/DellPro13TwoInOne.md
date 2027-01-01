# Dell Pro 7 13 2-in-1 (P703260): asks on the day you buy it how much memory you will need in its last year

- **Twin:** [`DellPro13TwoInOne/`](../DellPro13TwoInOne/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPrecision5` has its memory on a module that can be changed, and tells the opposite story. The spec [`DellPro14`](DellPro14.md) is about ports that are screwed on. This one is about a decision that can't be put off.

## The idea

A thin laptop whose lid folds all the way round has no room for sockets. The memory chips sit directly on the board, and stay there. That is fast and saves space. It also turns a small line on the order form into a forecast. Sixteen gigabytes are included, and today that is plenty. A company keeps its laptops for five years, though, and programs have never become smaller. In the fourth or fifth year the machine starts to move things back and forth between memory and disk, and gets slow, though everything in it is in order. Then there is nothing to be bought. On the first day it would have been one tick and 540 dollars. The odd thing is what Dell did make replaceable. The USB-C sockets of the same laptop come out with screws.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 13.3 inches, folds round by 360 degrees, from 1.38 kg, 55.8 Wh | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/)), in a copy from 2026-12-13, and in a review |
| From $2,301 with 16 GB. 32 GB cost $540 more and 64 GB $1,610 more | read on the product page |
| The memory is on the board | read on the product page, which says "onboard", and in a review, which says "soldered" ([StorageReview](https://www.storagereview.com/review/dell-pro-7-13-2-in-1-review)) |
| The USB-C sockets can be replaced | read in the same review |
| In a test of 30 minutes the largest processor kept about 79% of its first speed | read in the same review. It is left out here |
| How long a company keeps a laptop | assumed: five years |
| What the programs need in each year | illustrative: 12 GB in the first, 16 in the third, 24 in the fifth |
| What the laptop does when memory runs out | general knowledge: it moves pages to the disk, which is much slower |

**Added up:** $2,301 and $540 are $2,841, and spread over five years the second amount is $108 a year. A new laptop in the fifth year costs $2,301 again. So the tick pays if the chance that it will be needed is more than about one in four.

## The picture

`https://i.dell.com/assetlink/img/en/dell-pro-7-13-2-in-1-laptop-intel-enhanced-pdp-video-mobile-frame-1-dl11320a-png.png`

The address comes from Dell's page and seems to be a still from a film; the picture was not looked at. Pair it with a drawing of the board. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The laptop lies open with its base plate off. In the middle is the board. **On it, close to the processor, sit the memory chips, and round each of them the solder is drawn as a thick line.** At the edge are the sockets, and beside each USB-C socket are two screws. **A screwdriver lies next to the sockets and none next to the memory.** Above hangs a calendar with five leaves. **From leaf to leaf a coloured bar grows, and in the last year it runs over the edge of the chips and on into the disk.** To the right lies an order form with one box that isn't ticked. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `years`. **Ledger:** 32 GB: needed and in memory, needed but pushed out to the disk, not needed. The total is 32 on every step.

| Step | What happens | In memory / on the disk / not needed | What could still be done, and for how much |
|---|---|---|---|
| 1 | Year 1, bought with 16 GB | 12 / 0 / 20 | nothing needs doing |
| 2 | Year 3 | 16 / 0 / 16 | nothing, and it is just enough |
| 3 | Year 5. The programs want 24 | 16 / 8 / 8 | a new laptop, $2,301 |
| 4 | IT opens the case to add memory | 16 / 8 / 8 | the same. There is no socket |
| 5 | The same year in a laptop bought with 32 GB | 24 / 0 / 8 | it was done in year 1, for $540 |

Step 4 makes the claim. The case is open, the tool is in the hand, and there is nothing to be done with it. Step 3 is the cost. Nothing has broken in this laptop. It still does what it did on the first day.

## Components, builds and tour

- **Categories:** board, memory, processor, disk, USB-C sockets, battery, hinge, screen, modem.
- **Builds:** The base model with 16 GB. The same with 32. The one with 64 GB for someone who runs AI models on it.
- **Signature step:** `open-and-nothing-to-add`
- **Question:** In the fifth year the laptop is short of memory. What helps? A: a memory module. B: a larger disk. C: neither, it should have been chosen on the first day. Answer: C.

## Tests that only this twin has

- The three figures add to 32 on every step.
- The first figure is never larger than the memory that was bought.
- No step after the first changes the memory of a laptop.
- With 32 GB nothing is on the disk in any year of the default forecast.

## Open questions

- Is the memory chosen freely with every processor, or are some pairs only sold together? The page shows prices and not the combinations.
- How fast does the need really grow? A source with measured figures would be better than the assumption, since the whole trace hangs on it.
- Can a board be changed in the fifth year, and at what price? That would be a third way, between one tick and a new laptop.
