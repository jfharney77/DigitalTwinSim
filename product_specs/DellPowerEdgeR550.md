# PowerEdge R550: can be bought with one processor, and half of what is on the board stays dark until the second arrives

- **Twin:** `DellPowerEdgeR550` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR940`: more processors arrive on a second floor. Here the floor is already built and unlit.

## The idea

A two-socket server is often ordered with one processor to save money now. Memory slots and card slots are wired to a processor, not to the board. With the second socket empty, half the memory slots and some of the card slots are plastic. They look usable and nothing happens if they are used.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, two sockets, 3rd-generation Xeon Scalable | from memory |
| 16 DDR4 slots, 8 a processor | from memory |
| Up to 3 PCIe slots | from memory |
| 8 x 3.5-inch or up to 16 x 2.5-inch drives | to check with Dell before building |
| Which slot belongs to which processor | to check with Dell before building |

## The picture

Service manual, "Inside the system", and the expansion slot table that gives the processor for each slot. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fans, shroud, **memory for processor 1**, processor 1, **memory for processor 2**, **socket 2**, system board, iDRAC, **risers**, OCP card, supplies, BOSS. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `second`. **Ledger:** Memory slots: usable, dark. Card slots the same. The totals are what is on the board.

| Step | What happens | Ledger |
|---|---|---|
| 1 | One processor, sixteen slots | 8 usable, 8 dark |
| 2 | A module goes in a dark slot | still 8 usable; the server reports it or ignores it |
| 3 | The second processor arrives | 16 usable, 0 dark |
| 4 | The cards on its side wake | 3 slots usable |
| 5 | What waiting cost | a shutdown and a matching processor |

## Components, builds and tour

- **Categories:** processors (one or two), memory, front drives, controller, expansion, network, boot, power, management.
- **Builds:** A small firm that starts with one and plans the second. A branch office that never needs it, and should look at a one-socket server.
- **Signature step:** `half-the-board-is-dark`
- **Question:** With one processor fitted, how many of the 16 memory slots work? A: 16. B: 8. C: none until both are in. Answer: B.

## Tests that only this twin has

- Usable plus dark equals what is on the map at every step.
- No step before the second processor lights a part that belongs to it.
- After it, nothing is dark.

## Open questions

- What the server really does with a module in a dark slot. Do not write that step until Dell's manual has been read.
- Whether the later processor must match the first exactly.
