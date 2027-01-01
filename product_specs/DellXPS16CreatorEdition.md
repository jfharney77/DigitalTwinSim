# XPS 16 Creator Edition (DX16263): has one memory where other fast laptops have two, a gift at 128 GB and a squeeze at 32

- **Twin:** [`DellXPS16CreatorEdition/`](../DellXPS16CreatorEdition/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProMaxGB300` runs a model that is bigger than its graphics memory, across two memories with one set of addresses. `DellProMaxGB10` joins two boxes. Here there is a single memory, everything in the laptop shares it, and the buyer picks its size once.

## The idea

A fast laptop normally has two memories. One belongs to the graphics card. It is quick and small. The other belongs to Windows and the programs. What the card is to work on must fit into the small one. This laptop has one memory for everybody, and the graphics part can use nearly all of it. With 128 GB it holds an AI model that no card in a laptop could. That is the news, and it has another side. The cheapest one has 32 GB, for everything. An ordinary laptop with 32 GB and a card with 12 has 44. The one memory is also slower than the card's own. And it is soldered, so the day of the purchase decides.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| NVIDIA RTX Spark N1X. 32, 64 or 128 GB of LPDDR5X. $3,799.99 to $6,999.99 | read from Dell, summarised ([product page](https://dell.com/en-us/shop/laptop-computers/spd/xps16dx16263), stored copy of 2026-12-26) |
| 64 GB costs $4,799.99 and 128 GB $6,999.99, with the larger chip. The memory is soldered | read in a review, summarised ([Techaeris](https://techaeris.com/2026/11/13/dell-xps-16-creator-edition-review-rtx/), 13 November 2026) |
| Processor and graphics share the memory, and it moves up to 300 GB/s | read in a review of the chip in other laptops, summarised ([LTT Labs](https://www.lttlabs.com/articles/2026/10/16/nvidia-rtx-spark-n1x-review)) |
| An Alienware 16X Aurora with an RTX 5070 Ti has 12 GB at 672 GB/s for the card, and 89.6 GB/s for the rest | read from the same review |
| The model gpt-oss-120b has about 63 GB | read at one test site, summarised ([Petronella](https://petronellatech.com/ai/llm-benchmarks/models/gpt-oss-120b/)) |
| On an ASUS with the same chip the memory comes shared half and half, and the graphics part can be given up to about 96 GB | read in a review, summarised ([PCWorld](https://www.pcworld.com/article/3271512/asus-proart-p16-review-rtx-spark-vs-ai.html)). How Dell sets it was not found |
| Windows and open programs take 14 GB | illustrative |

**Added up:** 63 + 14 = 77 GB. A small model of 8 GB is read 672 / 8 = 84 times a second by the card and 300 / 8 = 37 times here, and a language model reads itself about once for every word. These are upper limits.

## The picture

- **The laptop, open:** [Dell's page](https://dell.com/en-us/shop/laptop-computers/spd/xps16dx16263), [first frame of the video](https://i.dell.com/assetlink/img/global/xps-16-creator-edition-dx16263-laptop-enhanced-pdp-video-first-frame-dl12tbmn-original.png), named after the product.

The address comes from Dell's page; the picture was not looked at. Pair the screen, the keyboard, the touchpad and the card slot. The chip and its memory are under the cover, so they are listed as not visible unless a photograph of the inside is found. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The laptop from above without its cover: **one chip with processor and graphics in it, and one block of memory beside it**, two fans, the battery, the drive. Next to it, small, the ordinary kind: **two chips, two memories and a narrow road between them**. The work is drawn as a block of 77 GB that is poured into each. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-pool`. **Ledger:** GB of the work: where the graphics part reaches them, where only the processor does, no room. The total is 77 on every step.

| Step | What happens | Graphics / processor only / no room |
|---|---|---|
| 1 | An ordinary fast laptop, 32 GB and a card with 12 | 12 / 32 / 33 |
| 2 | This one with 32 GB. It has the better chip and less room in all | 32 / 0 / 45 |
| 3 | With 64 GB. The model alone would just fit. Windows is there too | 64 / 0 / 13 |
| 4 | With 128 GB. Model, Windows and programs fit, and 51 GB are left | 77 / 0 / 0 |
| 5 | The owner of the first one wants more memory. It cannot be added | 32 / 0 / 45 |

Step 4 makes the claim, and steps 2 and 5 are the cost. The price between them is $3,200, and it cannot be paid later.

## Components, builds and tour

- **Categories:** the chip, the memory, how it is shared out, the battery and what the laptop draws, screen, fans, programs made for Arm, the drive, which is the one part that can be changed.
- **Builds:** A developer who tries large models on customers' data and may not send it anywhere. A photographer with small models and big games, for whom a laptop with its own card may be the quicker one.
- **Signature step:** `one-memory-for-everybody`
- **Question:** Your model has 9 GB and will stay that size. Which laptop answers faster? A: this one with 128 GB. B: an ordinary one with a 12 GB card. C: the same. Answer: B.

## Tests that only this twin has

- GB add to 77 on every step.
- With one memory the middle figure is always zero.
- A model that fits into the card is always quicker there, by 672 to 300.
- No step adds memory to a laptop.

## Open questions

- How much of the memory Dell lets the graphics part have. If it is half as delivered, step 4 needs a setting first.
- A measured speed for this laptop. The LTT review puts the numbers in charts that were not readable, and its text says that all shared-memory machines were about equal.
- Prices move quickly this year. Read them again on the day of the build.
