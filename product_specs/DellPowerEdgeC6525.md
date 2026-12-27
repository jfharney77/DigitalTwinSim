# PowerEdge C6525: slows four servers down for a moment so that one power supply can carry them all

- **Twin:** `DellPowerEdgeC6525` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeC6600`: the same shape of chassis, where a sled faults and the others never notice. Here the shared part faults and everyone notices a little.

## The idea

Four two-processor servers share one 2U box and two power supplies. When a supply fails, the other must carry all four. If they are all busy, that is more than it can give. The chassis tells the sleds to slow down, at once, until the total fits. Nothing stops. Everything is a bit slower until the supply is changed.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, four sleds, two EPYC 7002 or 7003 each | from memory |
| 16 DDR4 slots a sled | from memory |
| Two shared supplies | from memory |
| Largest supply, 2,400 W | to check with Dell before building |
| Sleds are throttled when a supply is lost | to check with Dell before building |

## The picture

Service manual: chassis front and rear views, and "Inside the sled". Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay in four groups, midplane, **sled 1 to 4**, chassis fans, **PSU 1**, **PSU 2**, **chassis manager**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `cap`. **Ledger:** Watts by sled, plus the chassis. The total must be under what the working supplies give.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Four busy sleds, two supplies | total above one supply's rating |
| 2 | A supply fails | the total is briefly more than one can hold |
| 3 | All four slow down | the total drops under the line |
| 4 | The hot spare arrives | full speed again |
| 5 | Two sleds matter more | uneven caps: the rows differ, the total does not |

## Components, builds and tour

- **Categories:** processors, memory, drives, network, power supplies, power policy, liquid cooling option, management.
- **Builds:** A render farm that does not mind an hour at 70%. A trading system, which should buy bigger supplies or fewer sleds.
- **Signature step:** `four-share-one-supply`
- **Question:** One of two supplies fails with all four servers busy. What happens? A: two servers switch off. B: all four slow down. C: nothing changes. Answer: B.

## Tests that only this twin has

- The rows add to the chassis's power on every step.
- After the cap the total is at or under one supply's rating.
- No sled is ever at zero.
- Uneven caps have the same total as even ones.

## Open questions

- Dell's description of what really happens and how fast. The story needs it.
- Supply ratings at 200 to 240 V.
