# PowerEdge R6625: has one memory slot on each channel, so every memory upgrade is a replacement

- **Twin:** `DellPowerEdgeR6625` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR6715`: two slots a channel, where the second module slows the bus. Here there is no second slot to put it in.

## The idea

The R6625 is a 1U server with two AMD EPYC 9004 processors. Each has twelve DDR5 channels, and the board gives each channel one slot. That keeps the memory at full speed however much is fitted. It also means that a full server cannot be added to. Going from 64 GB modules to 128 GB modules takes 24 modules out and leaves them on the bench.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 1U, two EPYC 9004 or 9005 | from memory |
| 24 DDR5 slots, 12 channels a processor | from memory |
| One slot a channel | from memory |
| 4,800 MT/s with 9004 | from memory |
| Up to 6 TB with 256 GB modules | to check with Dell before building |

## The picture

Service manual, "Inside the system". Twelve slots beside each heat sink. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fan modules, shroud, **memory bank x 4**, processors, system board, iDRAC, risers, OCP card, supplies, BOSS-N1. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `upgrade`. **Ledger:** Modules bought: in the server, taken out. Capacity and speed are shown beside it.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Twelve modules, half the channels | 12 in, 0 out; 768 GB |
| 2 | Twenty-four modules, every channel | 24 in, 0 out; 1,536 GB |
| 3 | The server is full and the database is not | 24 in, 0 out |
| 4 | Every module comes out | 24 in, 24 out; 3,072 GB |
| 5 | If the first order had been larger | 24 in, 0 out; 3,072 GB |

## Components, builds and tour

- **Categories:** processors, memory size, front drives, controller, expansion, network, boot, power, management.
- **Builds:** A simulation node bought once at its final size. A virtualization host whose owner expects to grow, and should buy larger modules now or a server with two slots a channel.
- **Signature step:** `nothing-to-add-only-replace`
- **Question:** The server has 1.5 TB in 24 slots and needs 3 TB. How many modules must be bought? A: 12. B: 24. C: none. Answer: B.

## Tests that only this twin has

- Modules in the server never exceed 24.
- Speed is the same on every step.
- Modules bought equals in plus out on every step.
- The counterfactual ends with none taken out and the same capacity.

## Open questions

- Whether any R6625 board offers two slots a channel.
- Module sizes Dell sells for it.
