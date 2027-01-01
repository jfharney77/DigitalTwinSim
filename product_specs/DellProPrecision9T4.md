# Dell Pro Precision 9 T4: runs a large model nearly three times as fast with a second graphics card, because only then does the model fit

- **Twin:** [`DellProPrecision9T4/`](../DellProPrecision9T4/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProMaxGB10` joins two small machines to hold a model that neither can hold, and each word comes more slowly. Here two cards sit in one case and each word comes faster. `DellProPrecision9T2` is the smaller tower, and asks what its power supply can feed.

## The idea

Two of anything seldom gives more than twice the speed. In a published test of this tower it gave 2.8 times. The model needs 129 GB, and one card holds 96. With one card, the last quarter of the model waits in the computer's ordinary memory, and for every word the machine has to go there. With two cards nothing waits. The second card did not add much speed of its own. It took away the slow part. For a model that already fits on one card the same report shows no such leap, and then the second card, among the dearest parts in the machine, is there for more people at once and not for one person's speed.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| MiniMax M2.7, cut to 4 bits, "takes 129.3GB", which is "more than the 96GB on one RTX PRO 6000" | read in a review, summarised ([StorageReview](https://www.storagereview.com/review/dell-pro-precision-9-t4-review)) |
| One card, "the remainder in system memory": 30.3 tokens a second for one user, first token after 16.2 seconds. Two cards: 83.7 and 3.1 | read in the same review |
| For many users at once on two cards, 1.85 to 2.02 times one card | read in the same review |
| The machine tested: Xeon 698X with 86 cores, two 300 W cards, 256 GB, 2,400 W supply | read in the same review |
| On sale from $5,902; supplies of 1,500 or 2,400 W; the pair of 96 GB cards is on the list as the 300 W kind | read from Dell, summarised, stored copy of 2026-12-26 ([shop](https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision9t4pw9t4260)) |
| Six slots, two of them Gen5 x16; 16 memory slots, 4 TB | read in the same review |
| All 96 GB of a card can be used for the model. In practice some is kept back, so a little more than 33.3 GB would wait | illustrative |

## The picture

- **All parts, drawn apart:** [Dell's page](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/major-components-of-dell-pro-precision-9-t4-pw9t4260?guid=guid-b3969941-b83a-409c-9ff9-0d71c0f704ce&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-precision-9tower-t4-pw9t4260_sm/images/GUID-94CDCD67-36DD-41F0-88BC-66FD14932655-low.jpg), 28 callouts. The graphics card is 15, the memory 19, the processor 23, the supply 27.
- **System board:** Dell has [a page of its callouts](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/system-board-call-outs?guid=guid-3dfeacc4-5a95-493d-ab44-3c0f5603b9b0&lang=en-us), not opened. It may pair better with the map.

The addresses come from Dell's pages; the pictures were not looked at. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The tower from the side: fans, **first card**, **second card**, slots, processor, **16 memory slots**, drives, supply. The model is drawn as a bar of 129.3 GB laid across whatever holds it, one colour to each place. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fit`. **Ledger:** GB of the model: on the cards, in ordinary memory. The total is 129.3 on every step. Beside it: tokens a second for one user, and seconds to the first one.

| Step | What happens | On cards / in memory (GB) | Tokens a second | First token |
|---|---|---|---|---|
| 1 | The model is read from the drive into memory | 0.0 / 129.3 | - | - |
| 2 | One card takes what it can hold | 96.0 / 33.3 | 30.3 | 16.2 s |
| 3 | A second card takes the rest | 129.3 / 0.0 | 83.7 | 3.1 s |
| 4 | The second card is lent to a colleague | 96.0 / 33.3 | 30.3 | 16.2 s |

Step 3 makes the claim. Turned into time it is clearer still: a token took 33.0 ms and now takes 11.9. If work on the cards goes at the same pace for each GB, the 96 GB on the first card needed about 8.9 ms, so a quarter of the model was taking about 24 of the 33. That split is the twin's own arithmetic and must be marked as such. The price is a second 96 GB card for a gain that vanishes with a smaller model.

## Components, builds and tour

- **Categories:** graphics cards in ones, pairs and threes, processors from 12 to 86 cores, memory, slots, supplies, drives, fans and shrouds, wall plug.
- **Builds:** A law firm that must keep one large model in the house for a few people, which gets the leap. A studio whose models fit on one card, which should buy one card and look at the second when people start to queue.
- **Signature step:** `now-it-fits`
- **Question:** A model needs 60 GB. One 96 GB card runs it for one person. A second card is added and the model is split. What happens to that person's speed? A: about 2.8 times. B: about double. C: little or nothing. Answer: C.

## Tests that only this twin has

- The two columns add to 129.3 on every step.
- No card holds more than 96.
- Both speeds are the published ones, and their ratio is between 2.7 and 2.8.
- For any model of 96 GB or less, the second card changes no figure for one user.

## Open questions

- The last claim, that a model which fits gains little from a second card, follows from splitting by layers. The review gives no such figure for one user. Find one or say that it is reasoned.
- The model is a mixture of experts, so not every GB is read for every token. The 8.9 and 24 ms assume that it evens out.
- The tested machine cost about $66,600 as configured. What one card costs was not read.
- Whether the supply feeds two 600 W cards here, which `DellProPrecision9T2` cannot. The shop lists the pair only as the 300 W kind.
