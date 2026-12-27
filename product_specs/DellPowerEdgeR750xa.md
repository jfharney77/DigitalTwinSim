# PowerEdge R750xa: gives its front to the GPUs, so they get the coldest air and the drives get what is left

- **Twin:** `DellPowerEdgeR750xa` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR750`: the same board and processors with drives across the front. `DellPowerEdgeXE7740` is the 4U answer to the same question.

## The idea

In most servers the drives stand at the front and the cards at the back, so by the time air reaches a graphics card it has crossed the drives, the memory and the processors. The R750xa puts four double-width GPUs in two cages at the front. They breathe first. The drives shrink to a small bay in the middle, and the processors behind the GPUs now breathe warm air.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, two 3rd-generation Xeon Scalable | from memory |
| Up to four double-width 300 W GPUs | from memory |
| GPUs in front cages, drives between them | from memory |
| Up to eight 2.5-inch drives | from memory |
| Supplies up to 2,400 W | from memory |

## The picture

Service manual, "Inside the system", and the front view. The GPU cages are the parts to pair. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **left GPU cage**, **drive bay in the middle**, **right GPU cage**, fans, shroud, memory, processors, system board, iDRAC, rear risers, OCP card, supplies. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `air`. **Ledger:** Temperature rise of the air, in degrees, by what it crosses: GPUs, processors and memory, rear cards. The total rise is the same in both layouts.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Drives in front, cards behind | R750 order; the GPU row comes last |
| 2 | The front changes hands | GPU row moves first |
| 3 | Four GPUs at full load | same total rise |
| 4 | The processors pay | inlet air to the processors is warmer than in the R750 |
| 5 | Eight bays instead of twenty-four | drive count beside the ledger |

## Components, builds and tour

- **Categories:** GPUs, processors, memory, drives, expansion, network, boot, power, management.
- **Builds:** An inference server with four GPUs and a small local disk. A database that wanted one GPU, and is better off with an R750 and 24 drives.
- **Signature step:** `the-gpus-breathe-first`
- **Question:** What did moving the GPUs to the front cost? A: nothing. B: most of the drive bays. C: the second processor. Answer: B.

## Tests that only this twin has

- The air's total rise is equal in the two orders at equal power.
- The GPU inlet is the room temperature in this machine and above it in the other.
- The drive count is at most eight.

## Open questions

- Dell's own thermal limits for processors in this chassis. Use them in place of any invented figure.
- Fan airflow. Without it the rises stay illustrative and must say so.
