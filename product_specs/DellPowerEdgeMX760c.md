# PowerEdge MX760c: uses drives that are in the sled next door

- **Twin:** `DellPowerEdgeMX760c` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeMX7000`: a sled is replaced and its identity stays with the slot. This one is about what a sled can borrow.

## The idea

A compute sled has room for a few drives. A storage sled beside it has sixteen and no processor. The chassis joins them through a fabric of its own at the back, and the administrator says which drives belong to which compute sled. The drives never move. Which server sees them does.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| Sled for the MX7000, two 4th- or 5th-generation Xeon Scalable, 32 DDR5 slots | from memory |
| Storage sled MX5016s holds 16 SAS drives | from memory |
| Drives are mapped to sleds in the chassis manager | from memory |
| The chassis has a storage fabric, called C | from memory |
| The MX760c is supported with the MX5016s | to check with Dell before building |

## The picture

Service manual for the MX760c, "Inside the system", and the MX5016s manual for the drive drawer. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: sled front drives, memory, processors, **mini mezzanine card**, network mezzanine cards, midplane connectors; beside it **the storage sled's 16 bays**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `map`. **Ledger:** The 16 drives next door: this sled's, the other sled's, unassigned.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Sixteen drives and no owner | 0 / 0 / 16 |
| 2 | Eight are mapped here | 8 / 0 / 8 |
| 3 | Eight are mapped to a neighbour | 8 / 8 / 0 |
| 4 | This sled fails | 0 / 8 / 8; the drives are still healthy |
| 5 | They are mapped to its replacement | 8 / 8 / 0; nothing was carried |

## Components, builds and tour

- **Categories:** processors, memory, sled drives, storage mapping, network, boot, management.
- **Builds:** A chassis with two database sleds and one shared drawer. One sled that needs four drives, which it can hold itself.
- **Signature step:** `drives-from-next-door`
- **Question:** The compute sled fails. Where are its eight mapped drives? A: lost with it. B: still next door. C: in the replacement sled. Answer: B.

## Tests that only this twin has

- The three rows are 16 on every step.
- No drive has two owners.
- The failed sled's drives return to unassigned before they are mapped again.

## Open questions

- Support for this pairing and which mezzanine card it needs. If it is not supported, use the MX750c.
