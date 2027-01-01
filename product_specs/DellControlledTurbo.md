# Dell Controlled Turbo: takes away the processor's fastest moments, so that no moment is a slow one

- **Twin:** [`DellControlledTurbo/`](../DellControlledTurbo/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR7715` chooses a processor by the price of its licences. `PhysicsClient` has a laptop that runs fast for a short time. This one wants the opposite of fast for a short time.

## The idea

A processor today has no fixed speed. If few of its cores have work, these run faster. If more join in, all get a little slower. That happens many times a second, by itself, and for nearly everybody it is a gift. Not for those whose work has to take the same time every time. In a trading firm a program answers a price in a few millionths of a second. If it takes a little less now and a little more then, the average is good, and the late ones lose. This setting in a PowerEdge's BIOS does something that sounds foolish. It takes away the top speed that a few cores could reach and holds all of them at the speed that all can keep up together. The processor gets slower and the answers come more evenly. One gives up the best time so as to be rid of the worst.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It "helps to keep core frequency at the maximum all-cores Turbo frequency, which reduces jitter" | read from Dell, summarised ([BIOS settings](https://www.dell.com/en-us/infohub/articles/bios-settings-for-optimized-performance-on-next-generation-dell-poweredge-servers)), in a copy from 2026-10-28 |
| It is off by default. Dell recommends it for low latency and not for throughput | read in the same article |
| It works only with the processor at highest performance and turbo on | read from Dell, summarised ([tuning guide for the 16th generation](https://www.dell.com/en-us/infohub/articles/poweredge-bios-performance-and-workload-tuning-guide-for-16g)), in a copy from 2026-12-28 |
| With a licence for one server, one, two or three further steps can be taken off | read from Dell, summarised ([article 000129434](https://www.dell.com/support/kbdoc/en-us/000129434)) |
| Dell names high-frequency trading as an example, and says that it can do better than turning turbo off | read in the same article |
| How much more even it gets | not known. No page that was read gives a figure |
| A processor with 2.6 GHz as its base, 3.4 with all cores in turbo and 4.0 with a few | illustrative. A step is 0.1 GHz |

**Added up:** In steps of 0.1 GHz the bar has 40. 34 of them all cores can always reach together, and six come and go. With the setting on, the six are gone, 15 percent of the top speed. Turning turbo off altogether would cost 14 steps in place of six.

## The picture

No address of a picture was seen. Use a drawing with a bar and two rows of dots. Do not copy anything.

## The map

In the middle stands a processor with sixteen small squares, and beside it a bar with forty marks. **Up to the thirty-fourth the bar is full and still, and above that it flickers.** A few of the squares glow brightly, and when others join in, the flickering part shrinks. Below run two rows of dots, one for each answer, on a line for time. **In the upper row the dots lie scattered, some early, some late. In the lower one they stand like beads on a string.** **The string hangs a little to the right of where the earliest dots of the upper row were.** At the edge is a switch, and next to it a small key for three more steps. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `steady`. **Ledger:** the 40 steps up to the top speed: always there, comes and goes, not used. The total is 40 on every step.

| Step | What happens | Always / comes and goes / not used | Speed of a busy core |
|---|---|---|---|
| 1 | As delivered, with work changing all the time | 34 / 6 / 0 | between 3.4 and 4.0 GHz |
| 2 | The setting is turned on | 34 / 0 / 6 | 3.4 GHz |
| 3 | All cores get work at once | 34 / 0 / 6 | 3.4 GHz |
| 4 | With the licence, one step less, to be on the safe side | 33 / 0 / 7 | 3.3 GHz |
| 5 | Turbo off altogether, for comparison | 26 / 0 / 14 | 2.6 GHz |

Step 3 makes the claim: the load has changed from a few cores to all, and the last column hasn't. Step 2 is the cost. Whoever has a single long calculation now waits up to 18 percent longer for it.

## Components, builds and tour

- **Categories:** cores, base speed, speed with all cores, top speed, switch in the BIOS, licence, heat, answers, late answers.
- **Builds:** A trading program. A web server, for which the setting is a loss. A single long simulation on one core.
- **Signature step:** `the-load-changes-and-the-clock-does-not`
- **Question:** With Controlled Turbo the processor's top speed is lower than before. Why does a trading firm want that? A: it saves power. B: every answer takes about the same time. C: the average answer gets faster. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- With the setting on, the middle figure is zero under any load.
- The speed with the setting on is never above the all-core speed.
- With turbo off, the setting changes nothing.

## Open questions

- How large is the difference in answers, in microseconds? The whole benefit is there, and the twin has only the clock.
- Heat can push the all-core speed down too. Does the setting still hold it then, or does the row of beads break on a hot day?
- Does the licence still exist for the newest servers? The article on it lists many models, and the newest weren't checked.
