# PowerEdge R6515: has more PCIe lanes than places to plug anything in

- **Twin:** `DellPowerEdgeR6515` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR7515`: the same processor in twice the height, where the lanes run out exactly. Here the height runs out first.

## The idea

The R6515 is a 1U server with one AMD EPYC processor. The processor offers 128 PCIe lanes. A 1U chassis has room for ten small drives, two card slots and a network card, and those use well under 128. The lanes that are left cannot be used by anyone. The saving is the shelf; the price is connections paid for and never reached.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 1U, one EPYC 7002 or 7003, up to 64 cores | from memory |
| 16 DDR4 slots on 8 channels | from memory |
| Up to 10 x 2.5-inch front drives | from memory |
| Two PCIe slots, plus a network card position | to check with Dell before building |
| 128 PCIe Gen4 lanes from one processor | from memory |

## The picture

Service manual, "Inside the system". Expect the front on the left or at the bottom, one heat sink between two memory banks. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fans, shroud, memory, **processor**, memory, system board, iDRAC, **riser with two slots**, **network card**, two supplies, BOSS card. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `lanes`. **Ledger:** 128 lanes: drives, cards, network, out of reach. The total never moves.

| Step | What happens | Ledger |
|---|---|---|
| 1 | 128 lanes, one shelf | 0 / 0 / 0 / 128 |
| 2 | Ten drives take 40 | 40 / 0 / 0 / 88 |
| 3 | Two cards take 32 | 40 / 32 / 0 / 56 |
| 4 | The network card takes 16 | 40 / 32 / 16 / 40 |
| 5 | Forty lanes with nowhere to go | the same, with the R7515's 128 / 0 beside it |

## Components, builds and tour

- **Categories:** processors, memory, front drives, controller, card slots, network, boot, power, management.
- **Builds:** A web tier that will never use the spare lanes and wants the shelf. A storage node that needs them, and should be an R7515.
- **Signature step:** `lanes-with-nowhere-to-go`
- **Question:** How many of the 128 lanes can this server use? A: all of them. B: about two thirds. C: about a quarter. Answer: B, 88.

## Tests that only this twin has

- The four rows add to 128 on every step.
- The unused row is above zero at the end, and the R7515's is zero.
- No part on the map claims a third card slot.

## Open questions

- How many slots the riser really has, and their widths. If a third slot exists the unused row shrinks and the title must change.
- Whether some lanes are kept for the boot card and built-in ports.
