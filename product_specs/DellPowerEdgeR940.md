# PowerEdge R940: processors 3 and 4, and half the memory slots, are on a module that lies over the first two

- **Twin:** [`DellPowerEdgeR940/`](../DellPowerEdgeR940/README.md) · **Family:** server · **Status:** built 2026-12-25
- **Nearest twin:** `DellPowerEdgeR960`: four sockets on one board, and about placement.

## The idea

The PowerEdge R940 is Dell's 14th-generation four-socket server, in 3U. Two processors and 24 memory slots are on the system board. The other two processors, with 24 more slots, are on a processor expansion module that lies over them. Dell sells the machine with and without it. The ledger counts memory slots by floor: 24 and none, then 24 and 24.

## What is known

| Fact | How it is known |
|---|---|
| Read from Dell: both of Dell's figures, with two processors and with four; 3U, 24 slots without the module and 48 with it, 3 TB and 6 TB, from a search excerpt of Dell's overview; that the module is lowered by its handle until it clicks | read from Dell; `sources.json` says how each page was read |
| Processors: 2, or 4 with the expansion module | from memory |
| Memory: 24 DDR4 slots, or 48 with the module | from memory |
| Most memory: 3 TB with two processors, 6 TB with four | from memory |
| Front drives: 8 or 24 × 2.5-inch | from memory |
| Fans: 8, in two rows | from memory |
| Height: 3U | from memory |

## The picture

- **With four processors**: [Dell's page](https://www.dell.com/support/manuals/en-uk/poweredge-r940/per940_ism_pub/inside-the-system?guid=guid-eff4c9a5-2f73-4054-aae0-64a31f4a6fb7&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per940_ism_pub/images/GUID-A4AC3CC5-99AD-46CD-B52D-D250BB06BD37-low.jpg), 833 x 633 pixels, front on the left, 25 parts paired.
- **With two processors**: [Dell's page](https://www.dell.com/support/manuals/en-uk/poweredge-r940/per940_ism_pub/inside-the-system?guid=guid-eff4c9a5-2f73-4054-aae0-64a31f4a6fb7&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/per940_ism_pub/images/GUID-A5C97B4F-EA0E-4178-938E-93F21C26F27A-low.jpg), 799 x 633 pixels, front on the left, 20 parts paired.

## The map

Front to rear: Drive bay, Backplane, Expander board, NVDIMM battery, Fan 1, Fan 2, Fan 3, Fan 4, Fan 5, Fan 6, Fan 7, Fan 8, DIMMs, CPU 1, CPU 1, DIMMs, CPU 2, CPU 2, Expansion module, DIMMs, CPU 3, CPU 3, DIMMs, CPU 4, CPU 4, Air shroud, PSU 2, Left riser, PERC card, Network card, System board, iDRAC9, Right riser, PSU 1, BOSS card.

## The trace

Twelve shared power-on steps, then the `expand` phase:

| Step | What happens | Ledger | Total |
|---|---|---|---|
| 1 | Two processors on the ground floor | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 0 | 24 slots |
| 2 | The second floor is lowered in | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots |
| 3 | Four processors start together | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots |
| 4 | One machine on two floors | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots |

Memory slots by floor: 24 on the system board, then 24 more on the module.

## Components, builds and tour

- **Categories:** processor floors, processors, memory, front drives, storage controllers, boot, networking, card slots, power supplies, management.
- **Builds:** *A database that has to fit in memory.* A manufacturer's accounts and orders run in one in-memory database of about four terabytes. *Two processors were enough.* A hospital group looked at the R940 for its records system and then measured it.
- **Signature step:** `two-more-sockets-on-a-second-floor`
- **Question:** How does the R940 add memory slots beyond the board's 24? A: An external memory enclosure; B: A module above the board adds two processors and their slots; C: Each slot is split in two. Answer: A module above the board adds two processors and their slots.

## Tests that only this twin has

`DellPowerEdgeR940/backend/tests/test_idea.py`.

## Open questions

- Check the limits marked "from memory" against Dell's current spec sheet.
- Illustrative, and labelled so: the time to fit the module and every watt. Whether Dell supports turning a two-processor machine into a four-processor one in the field was not checked, and nothing in the twin says it does.
