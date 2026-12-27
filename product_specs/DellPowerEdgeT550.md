# PowerEdge T550: is a tower that can lie down in a rack, where it takes more than twice the shelves of a rack server

- **Twin:** `DellPowerEdgeT550` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeT560`: its successor, about the wall socket and the noise. This one is about the day the office gets a rack.

## The idea

Small offices buy towers because they have no rack. Then they grow, and one day a rack arrives. The T550 can be turned on its side and mounted in it. Nothing has to be moved to a new machine. But it is a tall box, and on its side it fills about five shelves to hold what an R750 holds in two.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| Two sockets, 3rd-generation Xeon Scalable, 16 DDR4 slots | from memory |
| Rack conversion kit offered | to check with Dell before building |
| About 4.5U on its side | to check with Dell before building |
| Up to 8 x 3.5-inch or 24 x 2.5-inch drives | to check with Dell before building |

## The picture

Owner's or service manual, "Inside the system", from the side panel. Pair the standing view; the rack view is the same picture turned. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive cages, backplane, fans, shroud, memory, processors, system board, iDRAC, card slots, supplies, **feet**, **rack ears**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `rack`. **Ledger:** Shelves in a 24U rack: this server, everything else, free. The total is 24.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Under a desk | no rack yet |
| 2 | The feet come off, the ears go on | one shutdown |
| 3 | On its side in the rack | 5 / 0 / 19 |
| 4 | The rack fills | 5 / 15 / 4 |
| 5 | The same work in a rack server | 2 / 15 / 7 |

## Components, builds and tour

- **Categories:** processors, memory, drives, controller, graphics, network, boot, power, chassis form, management.
- **Builds:** An office that expects a rack within three years. A site that has one already, and should start with an R750.
- **Signature step:** `stands-up-then-lies-down`
- **Question:** On its side in a rack, how many shelves does the tower fill? A: 2. B: about 5. C: it cannot go in a rack. Answer: B.

## Tests that only this twin has

- The rack always adds to its height.
- The conversion happens with the server off.
- The drives and the serial number are the same before and after.

## Open questions

- Dell's exact height on its side, and whether the conversion is done by the customer. The idea depends on both.
