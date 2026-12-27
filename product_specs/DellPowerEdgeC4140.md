# PowerEdge C4140: joins four GPUs to its processors by one road or by four, and the cable plan decides which

- **Twin:** `DellPowerEdgeC4140` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeXE9685L` and the XE family are about GPU-to-GPU links. This one is about GPU-to-processor.

## The idea

The C4140 put four large GPUs in 1U. Dell offered several internal layouts. In one, all four GPUs sit behind a PCIe switch that reaches the processors through a single x16 link. In another, each GPU has its own x16 link. The GPUs are the same. Loading data from the processors is up to four times faster in the second.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 1U, two 1st- or 2nd-generation Xeon Scalable | from memory |
| Four double-width GPUs | from memory |
| Several configurations, named by letter | from memory |
| Configuration K: one x16 through a switch; configuration M: four x16 | to check with Dell before building |
| PCIe Gen3 x16 is about 16 GB/s each way | from memory |

## The picture

Service manual, "Inside the system". Then Dell's own block diagrams of the configurations, for reading, not for copying. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **four GPUs across the front**, fans, processors, memory, **PCIe switch**, system board, iDRAC, rear slots, supplies. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `roads`. **Ledger:** Lanes from the processors: to GPU 1, 2, 3, 4. 16 shared in one build, 64 in the other.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Four GPUs, one switch | 16 lanes for four |
| 2 | All four load data at once | a quarter of a link each |
| 3 | The other build | 16 each, 64 in all |
| 4 | The same load | four times as fast |
| 5 | When it does not matter | GPUs that talk mostly to each other over NVLink |

## Components, builds and tour

- **Categories:** GPUs, configuration, processors, memory, storage, network, power, management.
- **Builds:** Image training that streams from host memory, on four roads. Model training that stays on the GPUs, where one road is enough.
- **Signature step:** `one-road-for-four`
- **Question:** All four GPUs load data at once through one x16 link. How much does each get? A: all of it. B: half. C: a quarter. Answer: C.

## Tests that only this twin has

- Lanes given to GPUs never exceed lanes at the processors.
- Load time in the switched build is four times the direct one when all four load and equal when one does.
- NVLink traffic is not counted in the ledger.

## Open questions

- The configuration letters and their real wiring. The twin should not be built until Dell's document has been read.
- The product is out of sale; say so on the page.
