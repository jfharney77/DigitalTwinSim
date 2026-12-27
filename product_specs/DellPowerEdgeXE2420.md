# PowerEdge XE2420: does everything from its front, so it can stand in a cabinet with a wall behind it

- **Twin:** `DellPowerEdgeXE2420` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeXR8720t` and `DellPowerEdgeXR9700` are about radio sites and weather. This one is about the back of a cupboard.

## The idea

Shops, exchanges and factory offices have shallow cabinets against a wall. An ordinary server is too long for them, and its cables come out where nobody can reach. The XE2420 is short, and its power, network and drives are all at the front. The twin spends the depth of a cabinet in millimetres.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, two 2nd-generation Xeon Scalable, 16 DDR4 slots | from memory |
| Short depth, about 440 mm | to check with Dell before building |
| Power and I/O at the front | from memory |
| Up to four accelerators | from memory |
| Optional filtered bezel | to check with Dell before building |

## The picture

Service manual, front view and "Inside the system". The front view matters most here. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **front: supplies, network ports, drives, management port**, filter, processors, memory, accelerator risers, fans, rear wall. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `cabinet`. **Ledger:** Depth of a 600 mm cabinet: server, cables, clearance, over. The sum is always 600, and one row can go negative only in the counterfactual.

| Step | What happens | Ledger |
|---|---|---|
| 1 | A cabinet with a wall behind it | 600 mm free |
| 2 | The server goes in | about 440 used |
| 3 | Every cable on the front | cables and door clearance |
| 4 | A drive and a supply are changed | nobody walks round the back |
| 5 | An ordinary 2U server | about 750 mm does not fit |

## Components, builds and tour

- **Categories:** processors, memory, drives, accelerators, network, power, filter, boot, management.
- **Builds:** A supermarket's camera analysis in a back office. A data centre, where front cables get in the way and the R740 is right.
- **Signature step:** `nothing-behind-it`
- **Question:** Which jobs need someone behind this server? A: power. B: network. C: none. Answer: C.

## Tests that only this twin has

- The cabinet's depth is always accounted for.
- Every serviceable part on the map has its edge on the front.
- The ordinary server's row does not fit, by arithmetic.

## Open questions

- Dell's exact depth with and without the bezel.
- Whether the fans can be reached from the front too. If they cannot, the claim must be narrowed.
