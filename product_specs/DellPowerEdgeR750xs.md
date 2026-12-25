# PowerEdge R750xs: has half the memory slots of the R750 and the same memory bandwidth

- **Twin:** `DellPowerEdgeR750xs` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR750`: 32 slots, two on each channel. `DellPowerEdgeR6625` tells the other half of the story, that one slot a channel cannot be added to.

## The idea

A 3rd-generation Xeon has eight memory channels. The R750 puts two slots on each. The R750xs puts one. Bandwidth comes from the channels, so sixteen modules here move as much as thirty-two there. What is gone is the room to grow, and a shorter, cheaper board is what the buyer gets for it.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, two 3rd-generation Xeon Scalable | from memory |
| 16 DDR4 slots | from memory |
| Processors up to 220 W | from memory |
| Up to 1 TB | to check with Dell before building |
| Up to 24 x 2.5-inch or 12 x 3.5-inch drives | from memory |

## The picture

Service manual, "Inside the system". Four slots each side of each processor, where the R750 has eight. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fans, shroud, **memory bank x 4 (short)**, processors, system board, iDRAC, risers, OCP card, supplies, BOSS-S2. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `channels`. **Ledger:** Memory bandwidth in GB/s by processor: 8 channels x 25.6 each. The sum is 409.6 in both servers.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Eight channels a processor | 204.8 + 204.8 |
| 2 | One module on each | 409.6, 16 modules |
| 3 | The R750 with a second on each | 409.6 at most, 32 modules |
| 4 | What the second sixteen buy | capacity doubles, bandwidth does not |
| 5 | When this server is too small | the workload needs more than 16 modules hold |

## Components, builds and tour

- **Categories:** processors, memory, front drives, controller, expansion, network, boot, power, management.
- **Builds:** A web and application host that fills every channel for the lowest price. An in-memory database, which needs the R750's other sixteen slots.
- **Signature step:** `half-the-slots-all-the-bandwidth`
- **Question:** The R750 has twice the slots. How much more bandwidth does that give it? A: twice. B: half as much again. C: none. Answer: C.

## Tests that only this twin has

- The ceiling is channels x 25.6 GB/s in both columns.
- It does not change when the second module goes in.
- Capacity does.

## Open questions

- Speed with two modules a channel on the R750 at each module type. If it falls, the R750 column falls below this one and the page should say so.
- The largest module Dell sells here.
