# PowerEdge T350: has a second of almost everything, and the row that is left says what it does not have

- **Twin:** `DellPowerEdgeT350` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeT160`: one of everything, counted in hours of downtime. The T350 keeps the same rows, so the two can be read side by side.

## The idea

The T160 twin counts the hours an office loses when each single part fails. The T350 is the next tower up. It can have two supplies, mirrored hot-swap drives and a separate mirrored boot card. Row by row the hours go to zero. One row does not: there is still one processor and one board.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| One Xeon E-2300 processor, 4 DDR4 ECC slots | from memory |
| Up to 8 x 3.5-inch hot-swap drives | from memory |
| Optional second supply | from memory |
| BOSS card available | from memory |

## The picture

Service manual, "Inside the system", from the side. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive cage, backplane, fan, memory, processor, **system board**, iDRAC, card slots, **PSU 1**, **PSU 2**, **BOSS card**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `office`. **Ledger:** Hours lost in a bad year, by part: supply, drive, boot drive, fan, board. Same rows and same assumed repair times as the T160.

| Step | What happens | Ledger |
|---|---|---|
| 1 | A supply dies on Monday | 0 hours where the T160 lost a day |
| 2 | A drive dies in March | 0 |
| 3 | The boot drive dies | to check: 0 or one restart |
| 4 | The board dies | the same hours as the T160 |
| 5 | What the seconds cost | price of three spares beside the hours they saved |

## Components, builds and tour

- **Categories:** processors, memory, drives, controller, power, boot, network, service plan, management.
- **Builds:** A dental practice that cannot stop on a weekday. A workshop with a spare machine on the shelf, for whom the T160 is right.
- **Signature step:** `a-second-of-almost-everything`
- **Question:** Which failure still stops this server for a day? A: a supply. B: a drive. C: the system board. Answer: C.

## Tests that only this twin has

- The ledger's rows are the T160's rows, by name.
- Every row with a spare is zero.
- The board's row equals the T160's.

## Open questions

- Whether the BOSS drives here can be changed without opening the case.
- Agree the assumed repair times with the T160 twin instead of inventing new ones.
