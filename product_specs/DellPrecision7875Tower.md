# Precision 7875 Tower: gives its smallest processor every slot the largest one gets, so a machine built for cards need not pay for cores

- **Twin:** [`DellPrecision7875Tower/`](../DellPrecision7875Tower/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPrecision9T2` asks which two cards its power supply can feed. The proposed `DellPrecision7960Tower` is about drives that come out of the front. `DellPowerEdgeR7515` feeds 24 drives from one processor; here the point is that the cheap processor does it as well as the dear one.

## The idea

On many machines a small processor also means fewer connections: slots stay dead until a bigger one, or a second one, goes in. This tower takes AMD Threadripper PRO processors from 12 cores to 96, and every one of them brings the same 128 lanes and eight memory channels. Two graphics cards, a capture card, a fast network card and four drives all run on the 12-core. Changing it for the 96-core costs $10,460 more in Dell's shop and lights up nothing new. What the money does buy is cores and cache, and somebody who needs those should not be talked out of them.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Six slots: one Gen5 x16, one Gen4 x16, one Gen5 x8, two Gen4 x8, and one Gen4 x8 wired as x4. Four M.2 drives, two inside and two in front bays | read from Dell, summarised ([internal slots](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/internal-slots?guid=guid-97d4d247-eb0a-422e-8b30-106fe824f763&lang=en-us)). The page ties no slot to a processor |
| Twelve processors, 12 to 96 cores, all rated 350 W. Cache from 76 MB to 488 MB | read from Dell, summarised ([processor](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/processor?guid=guid-fc16090c-53af-40bd-98c0-91a0c4539e77&lang=en-us)) |
| 128 lanes and eight memory channels across the whole 7000 WX range | read from AMD, summarised ([white paper](https://www.amd.com/content/dam/amd/en/documents/products/processors/ryzen-threadripper/amd-ryzen-threadripper-pro-workstation-raising-the-bar-white-paper.pdf)) |
| $4,958 with the 12-core 7945WX; the 96-core 7995WX adds $10,460 | read from Dell, summarised, stored copy of 2026-12-27 ([shop](https://www.dell.com/en-us/shop/desktop-computers/spd/precisiontower7875)) |
| Two graphics cards of 300 W or one of 500 W; supplies of 1,000 and 1,350 W; eight DIMM slots | read from Dell, summarised ([spec sheet](https://i.dell.com/sites/csdocuments/Merchandizing_Docs/en/precision-7875-spec-sheet.pdf)) |
| Each drive uses four lanes | inferred; it is the usual width of an M.2 drive |
| The small processors reach less of the memory's speed, because they hold fewer chiplets | from memory; one unofficial note gives about 36 to 42 GB/s for each. To check before building |

## The picture

- **All parts, drawn apart:** [Dell's page](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/major-components-of-precision-7875-tower?guid=guid-185a6e7d-1a72-4de2-8ddc-50b1c1581f80&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/precision_7875_tower_om/images/GUID-4AF20DB8-B4E4-4EF1-8E1D-AFC04B7E81DB-low.jpg), 27 callouts.
- **System board:** [Dell's page](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/system-board-callouts?guid=guid-8c8bf2ff-d799-49db-855a-e1afc7a9f4c3&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/precision_7875_tower_om/images/GUID-893A565B-E8C3-4167-8920-1F784163316C-low.jpg), 33 callouts. This is the one to pair with the map: the processor is 5, the six slots are 24 to 29, the DIMMs are 31.

The addresses come from Dell's pages; the pictures were not looked at. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The system board from above: **processor**, eight DIMM slots, **six slots with their width drawn to scale**, two M.2 sockets, two connectors for the front bays. Around it: supply, fans, drive cage, front bays. The parts in bold carry the idea. A slot has two looks: empty, in use.

## The trace

After its own start-up, a phase named `fill`. **Ledger:** lanes Dell brings out to slots and drives: used by cards, used by drives, free. The total is 76 on every step. Beside it: cores, and what has been added to the price for the processor.

| Step | What happens | Cards / drives / free (lanes) | Cores | Added for the processor |
|---|---|---|---|---|
| 1 | The 12-core and one drive | 0 / 4 / 72 | 12 | $0 |
| 2 | A 300 W graphics card in each x16 slot | 32 / 4 / 40 | 12 | $0 |
| 3 | A capture card and a network card in x8 slots | 48 / 4 / 24 | 12 | $0 |
| 4 | Three more drives | 48 / 16 / 12 | 12 | $0 |
| 5 | The processor is changed for the 96-core | 48 / 16 / 12 | 96 | $10,460 |

Step 5 makes the claim: eight times the cores, and the ledger has not moved. The cost of staying small is on the page too: a job that uses every core, and one that lives in the cache, runs far slower on the 12-core.

## Components, builds and tour

- **Categories:** processors in two generations, memory, graphics cards, slots and their widths, drives inside and in front, supplies, fans, network.
- **Builds:** A colour grading suite with two graphics cards and capture hardware, where the 12-core does the job. A studio that renders on the processor overnight, where the cores are the machine.
- **Signature step:** `same-slots-eight-times-the-cores`
- **Question:** The 12-core is changed for the 96-core. How many more slots come to life? A: none. B: two. C: four. Answer: A.

## Tests that only this twin has

- Cards, drives and free add to 76 on every step, and 76 is computed from the slot list: 16 + 16 + 8 + 8 + 8 + 4 + 4 x 4.
- Changing the processor changes no lane figure.
- The price added is zero on every step but the last.
- Two 300 W cards are allowed and two 500 W cards are not.

## Open questions

- How much memory speed the 12 and 16-core processors really reach. If it is far below the eight channels' total, the page must say so beside step 5, because it is something the money does buy.
- Which of slots 3, 4 and 6 is the one wired as x4. The board page calls all three x8.
- The second x16 slot is Gen4, so the second card has half the first one's path. Decide whether to show it.
- The prices move. Show them with their date or use the difference in cores alone.
