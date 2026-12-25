# PowerEdge XE9640: swaps tall heat sinks for cold plates and fits four GPUs in half the height, once there is water to feed it

- **Twin:** `DellPowerEdgeXE9640` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeXE9685L` divides heat between water and air. This one divides the rack between servers and the plumbing they need.

## The idea

A 700 W GPU cooled by air needs a tall block of fins. That is why a four-GPU server is usually 4U. The XE9640 cools its GPUs and processors with water, and the fins go. Four GPUs fit in 2U. The water has to come from somewhere, though, and a distribution unit in the rack takes shelves of its own. One server saves nothing. Several do.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, two 4th-generation Xeon Scalable | from memory |
| Four NVIDIA H100 or Intel Max GPUs | from memory |
| GPUs and processors liquid cooled | from memory |
| The air-cooled relative is the 4U XE8640 | from memory |
| Height of an in-rack distribution unit, about 4U | to check with Dell before building |

## The picture

Service manual, "Inside the system", with the cold plates and hoses in view. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, **four GPU cold plates**, **manifold and hoses**, processors with cold plates, memory, small fans, system board, iDRAC, risers, supplies, **leak sensor**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `rack`. **Ledger:** Shelves for N servers of four GPUs: servers, water unit. Beside it, the air-cooled build with no water unit.

| Step | What happens | Ledger |
|---|---|---|
| 1 | One server | 2 + 4 = 6U against 4U |
| 2 | Two servers | 4 + 4 = 8U against 8U |
| 3 | Four servers | 8 + 4 = 12U against 16U |
| 4 | Eight servers | 16 + 4 = 20U against 32U |
| 5 | The room still cools the rest | memory, drives and supplies stay on air |

## Components, builds and tour

- **Categories:** GPUs, processors, memory, drives, cooling loop, network, boot, power, rack, management.
- **Builds:** A university filling a rack with 32 GPUs beside an existing water supply. A company that wants four GPUs, for whom the 4U air-cooled server is right.
- **Signature step:** `water-buys-back-the-height`
- **Question:** From how many servers does the water-cooled rack take less room? A: one. B: two. C: three. Answer: C, since two only break even.

## Tests that only this twin has

- Break-even is where 2N plus the water unit equals 4N, and the test computes it.
- The first step is worse than air, and the page says so.
- No step claims that every watt goes to water.

## Open questions

- The height and the capacity of the distribution unit Dell sells for it. Both move the break-even point.
- How much heat is left for the room.
