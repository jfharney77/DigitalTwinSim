# PERC S160: is a RAID controller without a controller, and has to wait for the drives because it cannot remember

- **Twin:** [`DellPERCS160/`](../DellPERCS160/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPERC13` is the opposite. It is a real card with a memory of its own that survives a power cut, and so it may say "done" early. This one is a program that borrows the server's memory, and that memory forgets.

## The idea

Two drives with the same content are the simplest insurance there is. For that one normally buys a card. The S160 does it with a program: the server's own processor writes everything twice, and no card is needed. That works, and for a pair of drives it is often enough. The difference shows in one word. When a card has a new write in its memory, it says "done", because its memory keeps what it has when the power fails. The S160 has only ordinary memory. So by default it keeps quiet until the write lies on the drives. One can persuade it to speak earlier, for more speed. Dell then recommends a battery supply for the whole server, and with good reason. Without one, a power cut takes writes with it that everyone believed to be done.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A software RAID for PowerEdge servers, for SATA and NVMe drives. At most 30 drives, and the server needs at least 16 GB of memory | read from Dell's guide, summarised ([copy of the guide, overview](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696981?page=6)) |
| Its cache is a part of the server's memory | read from Dell, summarised ([guide, cache policies](https://www.dell.com/support/manuals/en-us/poweredge-r660/perc_s160_ug1/virtual-disk-cache-policies?guid=guid-c07b48f8-51a7-466d-963c-6977e1201a3f&lang=en-us)) |
| By default it writes straight through to the drives. "To enable Write Back (WB), a UPS is recommended" | read on the same page |
| Early "done" is not offered for NVMe drives at all | read on the same page |
| Two drives make a mirror. Three to eight make a RAID 5, four to eight a RAID 10 | read from Dell's guide, summarised ([edition of April 2024](https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf)) |
| Under Linux it starts the server only from a mirror. Other levels are made with Linux's own tools | read in the same guide |
| A check compares the two halves of a mirror. By default the first drive is taken to be right | read in the same guide |
| It has to be started by the owner, and Dell recommends doing it regularly | read in the same guide |
| How many writes are under way at one moment, and what the doubled work costs the processor | illustrative, not known |

**Added up:** 1,000 writes on two drives are 2,000 writes that the server's processor sends out. In step 2, 996 lie on both drives and 4 on one, which makes 1,996 of the 2,000. In step 5, 50 writes are lost, 5% of the thousand, and the program that made them has been told that all 1,000 are done.

## The picture

There is nothing to photograph, for the product is a program. No address of a picture was seen. Use Dell's inside view of the `DellPowerEdgeR660` twin, and mark in the drawing the place where a card would be. Do not copy anything.

## The map

The server is open. **Where the RAID card would sit there is an empty outline with a dotted line.** From the processor two equal arrows go to two drives. Beside the processor stands the memory, and a corner of it is marked off for new writes. **This corner has a plug, and the plug hangs in the same socket as everything else.** To the left stands the program that wants to write, with a list and a pencil. **It ticks off a line only when it hears "done", and on the way to it is a switch with two positions: after the drives, or after the memory.** For comparison, the real card stands small in a corner, with a battery in its hand. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `mirror`. **Ledger:** 1,000 writes: on both drives, on one drive only, on none. The total is 1,000 on every step.

| Step | What happens | Both / one / none | The program believes to be done |
|---|---|---|---|
| 1 | As delivered: "done" is said only after the drives | 1,000 / 0 / 0 | 1,000 |
| 2 | The same again, and the power fails in the middle of the last four | 996 / 4 / 0 | 996 |
| 3 | The server starts, and the check makes both halves equal | 1,000 / 0 / 0 | 996 |
| 4 | Two SATA drives, and the switch is set to "after the memory" | 950 / 0 / 50 | 1,000 |
| 5 | The power fails, and there is no battery supply | 950 / 0 / 50 | 1,000 |

Step 1 makes the claim, and step 2 shows what it is worth: the program never believes more than is true. In step 5 the row looks just as in step 4, but in step 4 the 50 were on their way, and now they are gone. The last column does not know the difference, and that is the cost.

## Components, builds and tour

- **Categories:** drives, mirror, levels, server memory, processor, cache setting, check, spare drive, battery supply.
- **Builds:** A small server with two NVMe drives as a mirror, left as delivered. Four SATA drives with the early "done" and a battery supply. The same server with a PERC card, for comparison.
- **Signature step:** `never-believes-more-than-is-true`
- **Question:** Why does Dell recommend a battery supply for the server when the early "done" is switched on? A: the drives need more power. B: the writes then lie in ordinary memory, which is empty after a power cut. C: the processor gets hotter. Answer: B.

## Tests that only this twin has

- Both, one and none add to 1,000 on every step.
- As delivered, the program never believes more to be done than lies on both drives.
- The early "done" can be switched on only for SATA drives.
- With a battery supply, step 5 ends with nothing lost.

## Open questions

- Is the check started by itself after a power cut? The guide says that the owner starts it. If nobody does, the two halves may differ for months, and step 3 needs a person in it.
- How much of the processor does it use? No figure from Dell was found, and the twin should not guess one.
- Which servers still offer it? It was read for the R660, R760 and MX760c. For the R670 and its siblings it has to be looked up.
