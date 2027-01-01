# PowerMax data reduction: leaves the busiest fifth of the data as it is, and packs what nobody has touched for a month a second time

- **Twin:** [`DellPowerMaxDataReduction/`](../DellPowerMaxDataReduction/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsDataDomain` works out how much a backup store saves, and there nobody is in a hurry. `DellPowerMax` shows the machine and its fabric. Here the data is in use, and the question is which of it to squeeze.

## The idea

Whoever packs saves room, and has to unpack each time they need something. For the winter coat that is right. For the coat one wears every day it is foolish. Storage that packs everything alike treats the two the same. The PowerMax looks at what is being used. Up to a fifth of the data, that which is asked for most, it leaves unpacked. The rest is packed when it is written. And what nobody has touched for thirty days it takes out once more in a quiet hour and packs it tighter, with a method that takes longer. So the array gives away room on purpose, and gives it away where it is needed most. That is a bet on tomorrow being like today. At the end of the quarter, when the old books are opened, the wrong things are packed the tightest.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 20% of the space, the busiest part, is kept uncompressed so that it isn't unpacked again and again | read from Dell, summarised ([paper on data reduction](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2)), in a copy from 2026-12-23, and in the newer [paper H19254](https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf) |
| What hasn't been touched for 30 days is compressed a second time with a stronger method | read in both papers |
| New data is not part of this exception. It is compressed as it comes in | inferred from the first paper, which says that new writes are not subject to the activity rule |
| The work is done by a part of its own in each controller. If that fails, the processor takes over | read in the first paper |
| Equal blocks are also kept only once | read in both papers. It is left out here |
| If compression is switched off for a group, what is already stored stays as it is | read in the first paper |
| Dell reckons with 4 to 1 for new systems. The real figure depends on the data | read in H19254 |
| 100 TB, 2 to 1 for the first packing and 4 to 1 for the second | illustrative |

**Added up:** 100 TB at 2 to 1 would need 50 TB. With 20 TB left as they are it is 20 and 40, together 60. After a month 40 TB are packed twice and need 10, and it is 20, 20 and 10, together 50 again. The speed for the busiest fifth has cost ten terabytes, and the forgotten part has paid for it.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerMax` twin for the array, if it is suitable, and a drawing of the wardrobe. Do not copy anything.

## The map

A wardrobe with three compartments, and above it a line of people who come and fetch something. **On the left is an open rail, short, and the coats on it hang free. Most hands reach for it.** In the middle lie flat bags, neatly stacked. **On the right are the same bags once more, pressed as thin as a board, and there is dust on them.** Between the compartments walks a caretaker with a list on which each thing has a number for how often it was fetched. **At the end of the quarter the whole line of people suddenly stands on the right.** Below, a bar shows how much of the wardrobe is taken. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `pack`. **Ledger:** 100 TB as the servers see it: not packed, packed once, packed twice. The total is 100 on every step.

| Step | What happens | Not packed / once / twice | Room taken |
|---|---|---|---|
| 1 | Everything is new and is packed as it comes in | 0 / 100 / 0 | 50 TB |
| 2 | The array has seen what is asked for most, and leaves that fifth open | 20 / 80 / 0 | 60 TB |
| 3 | 30 days later 40 TB have not been touched once | 20 / 40 / 40 | 50 TB |
| 4 | The end of the quarter. 30 of the 40 are read again, and the busiest fifth is a different one | 20 / 70 / 10 | 57.5 TB |
| 5 | A month after that, the books are closed | 20 / 40 / 40 | 50 TB |

Step 2 makes the claim. The array takes ten terabytes more and does so to be quick. Step 4 is the cost of the bet. On the day everybody wants the old books they have to be unpacked twice, and nobody has done anything wrong.

## Components, builds and tour

- **Categories:** controllers, packing part, activity list, busiest fifth, 30 days, second packing, equal blocks, groups, reports.
- **Builds:** A bank with a quarter's end. A shop whose busiest data is the same all year round. Data that is already encrypted, where packing gains nothing.
- **Signature step:** `ten-terabytes-for-speed`
- **Question:** Which part of the data takes up the most room for each terabyte? A: the oldest. B: the busiest. C: all the same. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The first figure is never above 20.
- The room taken is always the first figure, plus half of the second, plus a quarter of the third.
- Nothing is packed twice that was touched in the last 30 days.

## Open questions

- Does data that is only read come out of the second packing, as step 4 has it, or only when it is written again? This decides the fourth row and has to be read before a build.
- Is the open fifth given up when the array gets full? It would be sensible. It was not read.
- How much slower is a read from the tightly packed part in thousandths of a second? Without a figure the page should not hint at one.
