# PowerEdge R840: shares its fast drives out among four processors, so a read is quick only if the right processor asks

- **Twin:** `DellPowerEdgeR840` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR960`: the same question asked of memory. Here it is asked of drives.

## The idea

The R840 fits four processors and up to 24 NVMe drives in 2U. Each drive is wired to one processor. A program on that processor reads it directly. A program on any of the other three has to ask across. Spread work without thinking and three reads in four cross over. Pin each job beside its drives and none do.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, four 1st- or 2nd-generation Xeon Scalable | from memory |
| 48 DDR4 slots | from memory |
| Up to 24 NVMe drives | from memory |
| How the 24 drives are divided among processors | to check with Dell before building |
| Whether two processors sit on an upper module, as in the R940 | to check with Dell before building |

## The picture

Service manual, "Inside the system". If the upper processors hide the lower, take both of Dell's figures. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **drive bay in four groups**, backplane, fans, shroud, **four processors**, their memory, system board, iDRAC, risers, network card, supplies. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `reads`. **Ledger:** Reads in a second: answered at home, answered across. The total is the work asked for.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Four processors, four groups of drives | which belongs to which |
| 2 | Work lands anywhere | 1 in 4 at home, 3 in 4 across |
| 3 | Work is pinned beside its drives | all at home |
| 4 | One hot drive | its processor is busy while three wait |
| 5 | When four sockets were the wrong answer | two 2-socket servers beside it |

## Components, builds and tour

- **Categories:** processors, memory, front drives, controller, expansion, network, boot, power, management.
- **Builds:** A log analytics system that can split its files four ways. A single shared volume, which cannot be pinned.
- **Signature step:** `the-right-processor-asks`
- **Question:** Work lands on any processor at random. What share of drive reads cross to another? A: a quarter. B: half. C: three quarters. Answer: C.

## Tests that only this twin has

- Home plus across equals the total on every step.
- Random placement gives exactly 1/4 at home when drives are shared evenly.
- Pinning gives none across.

## Open questions

- The real drive-to-processor map. If the drives hang off two processors and not four, the quarter becomes a half and the page must be rewritten.
