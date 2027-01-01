# PowerEdge power-loss throttle: brakes the processors the moment a cord is out, and with an early firmware went on braking when it was back in

- **Twin:** [`DellPowerLossThrottle/`](../DellPowerLossThrottle/README.md) · **Family:** server · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for `DellPowerEdgeC6525` slows four servers so that one supply can carry them all, and it ends when the supply is changed. `DellPowerEdgeR860` asks whether one supply is enough at all. This one is about the end of the braking, which somebody has to announce.

## The idea

A large server has two power supplies, each on a circuit of its own. If someone pulls out the wrong cord, the other has to carry everything from one moment to the next. If it is smaller than what the server needs, that goes wrong in the blink of an eye, much faster than any program could notice. So there is a wire on which one can shout "brake". The processors hear it and slow down at once. That is a good invention, and it lets people buy smaller supplies than they would otherwise need. But a brake that is pulled by a shout must also be let go by one. On the newest servers there was a firmware in which that was forgotten. The cord was out for a minute and is back in. Both lights are green. The report says that all is well and redundant. And the server runs with its brake on, that day and the next, and the people who work on it say that it has been slow lately, and nobody thinks of a cord.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On PowerEdge servers of the 17th generation the processors stayed slow after a supply had been removed and put back, with the policy "A/B Grid Redundant" | read from Dell, summarised ([article 000247062](https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10)) |
| The reason: iDRAC10 didn't take back the alarm that the removal had raised | read in the same article |
| Some loss of speed while the supply is missing is expected | read in the same article |
| It is cured by iDRAC10 firmware 1.10.17.00. Until then, taking the server off the mains helps, or the same by command | read in the same article |
| R570, R670, R770, R6715, R6725, R7715, R7725 and R7725xd are named | read in the same article |
| With that policy the supplies form two groups, and the server lives on if one group goes | read from Dell, summarised ([article 000202926](https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings)) |
| Dell's planning tool marks two sizes of supply. With the one, full speed is kept after a loss. With the other, the server survives and may get slower | read from Dell, summarised ([article 000204424](https://www.dell.com/support/kbdoc/000204424/amd-platform-not-support-fault-tolerant-r)) |
| The second kind isn't offered for AMD processors | read in the same article, for servers up to the 16th generation |
| A server that wants 1,000 W, with two supplies of 800 W | illustrative |

**Added up:** One supply of 800 W is 200 short of 1,000. So a fifth has to be held back while the cord is out. If the brake stays on for 30 days after one minute without a cord, that is 144 kWh of work not done, for a minute's mistake.

## The picture

No address of a picture was seen. Use a drawing of a cart with two horses and a brake. Do not copy anything.

## The map

A cart is drawn by two horses, and each has a rope of its own. On the cart sits a driver with a brake. **From each rope a thin cord leads to a bell on the driver's seat. If a rope tears, the bell rings, and before the driver has even looked round, the brake is on.** The cart goes slower, and the one horse can manage it. Then the second horse is harnessed again. **On the driver's seat is a second cord with a small sign, "all clear". In one build somebody pulls it, and the brake comes off. In the other it hangs there, and nobody has been told that this is his job.** **The two horses pull, both lamps are green, and sparks fly from the brake.** Beside the road stands a board with the speed, and nobody reads it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `brake`. **Ledger:** the 1,000 W that the server would like: from supply A, from supply B, held back. The total is 1,000 on every step.

| Step | What happens | A / B / held back (W) | What the lights say |
|---|---|---|---|
| 1 | An ordinary day | 500 / 500 / 0 | both green |
| 2 | Cord A is out | 0 / 800 / 200 | one red |
| 3 | The cord is back, and the alarm is withdrawn | 500 / 500 / 0 | both green |
| 4 | The cord is back, and nobody withdraws it | 400 / 400 / 200 | both green |
| 5 | The server is taken off the mains and started again | 500 / 500 / 0 | both green |

Steps 3 and 4 are two ways to go on from step 2. Step 4 makes the claim: the lights are the same as in step 1, and a fifth is missing. Step 5 is the cost, for a server that never stops has to stop once. How strongly the real brake grips wasn't read. Here it is exactly the 200 W that are lacking.

## Components, builds and tour

- **Categories:** supply, cord, bell, brake, all clear, processor, light, speed board.
- **Builds:** The corrected firmware. The early one. Supplies so large that one is enough.
- **Signature step:** `both-lights-green-and-the-brake-is-on`
- **Question:** A server has been a fifth slower since Tuesday. iDRAC reports no fault. What do you ask first? A: whether somebody was in the server room on Tuesday. B: whether the disks are full. C: whether it needs more memory. Answer: A.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- The brake is on before supply B is above its limit.
- With the early firmware, only a loss of all power lets go of the brake.
- Neither light ever says anything about the brake.

## Open questions

- Does the brake also come on with supplies so large that one would be enough? In what was read, a loss is expected as long as one is missing, without a word about their size.
- Does iDRAC show anywhere that the processors are being braked? If so, the visitor must be able to look there, and the twin gets a sixth step.
- Which signal goes to the processors is described in the article only by a short name. The map draws a bell, and that is enough.
