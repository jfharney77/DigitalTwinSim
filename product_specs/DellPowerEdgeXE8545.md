# PowerEdge XE8545: runs the same GPU at 500 watts instead of 400, and the last hundred buy less than the first

- **Twin:** `DellPowerEdgeXE8545` · **Family:** server · **Status:** built (by another route; its README says what differs)
- **Nearest twin:** `DellPowerEdgeXE9680` is about how eight GPUs are joined. This is about how hard four are driven.

## The idea

The XE8545 holds four NVIDIA A100 GPUs in 4U, cooled by air. The larger A100 could be run at 500 W in it, where most servers stopped at 400 W. A quarter more power does not give a quarter more work. The twin turns the limit up in steps and shows both numbers, and what the room has to remove.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 4U, two EPYC 7003 processors | from memory |
| Four A100 SXM GPUs joined by NVLink, no switch | from memory |
| 40 GB model at 400 W, 80 GB model up to 500 W | from memory |
| Four supplies | to check with Dell before building |
| Work gained from 400 to 500 W | to check: use a published benchmark or label the curve illustrative |

## The picture

Service manual, "Inside the system". The four GPU heat sinks and the fan wall are the parts to pair. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, **front fans**, **four GPUs**, NVLink board, memory, processors, system board, iDRAC, risers, OCP card, four supplies. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `limit`. **Ledger:** Watts by part: four GPUs, processors and memory, drives and board, fans. The total is the server's power.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Four at 300 W | 1,200 + the rest |
| 2 | Four at 400 W | 1,600 + the rest |
| 3 | Four at 500 W | 2,000 + the rest, and a larger fans row |
| 4 | Work for each watt | falls at every step after the first |
| 5 | A supply fails | whether the rest still carry it |

## Components, builds and tour

- **Categories:** GPUs, power limit, processors, memory, drives, network, boot, power supplies, management.
- **Builds:** A lab with a deadline and a cold room. A shared cluster with a power budget, which does more work by running more GPUs at 400 W.
- **Signature step:** `the-last-hundred-watts`
- **Question:** The limit goes up by a quarter. How much more work is done? A: a quarter. B: less than a quarter. C: more. Answer: B.

## Tests that only this twin has

- The ledger closes on the server's power at every limit.
- Work rises with the limit and work per watt falls.
- GPU watts are exactly four times the limit.

## Open questions

- A sourced curve of work against power for this GPU.
- Which configurations Dell allowed at 500 W and at what room temperature.
