# PowerEdge XR4000: keeps the third vote in the same box as the two servers that need it

- **Twin:** `DellPowerEdgeXR4000` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `DellVxRail`: a cluster's first run with enough nodes to vote. This is the smallest cluster that can survive a tie.

## The idea

Two servers can mirror each other's work. But if they lose sight of each other, each may think the other is dead and both carry on, and the data splits. A third vote settles it. Usually that is another machine, somewhere else. The XR4000 is a small chassis that takes two server sleds and a tiny witness sled. The tie-breaker is in the box. So is the risk that the box goes and takes all three votes.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| Small rugged chassis with sleds, Xeon D processors | from memory |
| Up to two 2U or four 1U sleds | from memory |
| Optional witness sled | from memory |
| Chassis about 350 mm deep | from memory |
| Which clusters support the witness sled | to check with Dell before building |

## The picture

Service manual for the chassis and the sleds: front view with sleds, and "Inside the sled". Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: chassis, **sled A**, **sled B**, **witness sled**, supplies, sled network ports, sled fans. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `votes`. **Ledger:** Votes: A, B, witness. The total is three, and two are needed to go on.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Three votes | 1 + 1 + 1 |
| 2 | The link between A and B is cut | A and B each hold one; the witness picks |
| 3 | A has two votes and works | B stands down; no data splits |
| 4 | A sled fails | 2 of 3 remain |
| 5 | The box loses power | 0 of 3: what an outside witness would have saved |

## Components, builds and tour

- **Categories:** sleds, witness, processors, memory, drives, network, power, mounting, management.
- **Builds:** A ship with one cabinet and no link to shore. A chain of shops with a data centre, which can keep the witness there.
- **Signature step:** `the-third-vote-is-in-the-box`
- **Question:** Two servers lose sight of each other. Without a third vote, what is the danger? A: both stop. B: both carry on. C: nothing. Answer: B.

## Tests that only this twin has

- Votes held plus votes lost is three on every step.
- At no step do two sleds both act as the owner.
- Work continues exactly when two or more votes agree.

## Open questions

- Which software supports the witness sled today, and what it runs.
- Whether the witness has its own power path inside the chassis.
