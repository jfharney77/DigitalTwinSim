# PowerEdge Logical Processor setting: gives every core two names, so a server that says half busy is nearly full

- **Twin:** `DellLogicalProcessor` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR7715` picks a processor by its licences and says that it leaves this setting out. The spec for `DellPowerEdgeR9815` lets you choose between more memory and faster. This one changes no part at all, only what the server says about itself.

## The idea

A core works on one thing, and very often it waits, for memory, for something that hasn't come. In that time another could use its tools. So somebody thought of telling the operating system that there are two cores where there is one. It gives each of the two something to do, and when one waits, the other works. It is a good trick, and it brings a tenth to a third more. But the server now has 64 processors, says the screen, and there are 32. If 32 jobs run, one on each core, everything is at work. The screen says 50 percent. Whoever plans by that believes that as much again will fit. It doesn't. A quarter will fit, and then it is over. There are jobs that never wait, long calculations, and to those the second name brings nothing at all. For them Dell's own guide says: switch it off.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In the BIOS it is called Logical Processor, and it is on if nobody changes it | read from Dell, summarised ([article on BIOS settings](https://www.dell.com/en-us/infohub/articles/bios-settings-for-optimized-performance-on-next-generation-dell-poweredge-servers)) |
| The operating system then sees two for each core | read in the same article |
| Dell recommends it for throughput and switches it off for high performance computing and where the shortest delay matters | read in the same article |
| It is off in several of the ready-made profiles for servers of the 16th generation, for example those for low latency | read from Dell, summarised ([tuning guide](https://www.dell.com/en-us/infohub/articles/poweredge-bios-performance-and-workload-tuning-guide-for-16g)) |
| Two threads share the tools of one core. Only certain parts exist twice. It can raise the use of the processor by about 10 to 30% | read from Intel, summarised ([article 000098959](https://www.intel.com/content/www/us/en/support/articles/000098959/processors.html)) |
| On a computer with 12 cores and 24 names, 12 jobs are shown as 50% busy | read in a blog, summarised ([Percona](https://www.percona.com/blog/hyper-threading-double-cpu-throughput/)) |
| A reader there measured 9.4 seconds with one thread, 0.86 with 12 and 0.55 with 24 | read in a comment to the same article. From 12 to 24 that is 1.56 times, in a test that suits the trick |
| 32 cores, and two jobs on one core do 1.25 times as much as one | illustrative, from the middle of Intel's range |

**Added up:** 32 cores with one job each do 32 parts of work. With two each they do 32 times 1.25, which is 40. So at 32 jobs, with the screen at 50%, four fifths of what is possible is already being done. At 64 jobs each one gets 0.625 of a core.

## The picture

No address of a picture was seen. Use a drawing of a workbench with two stools and one set of tools. Do not copy anything.

## The map

In a hall stand 32 workbenches. **At each there are two stools, and on the bench lies one set of tools.** If somebody sits alone, he takes a tool, lays it down, waits, takes the next. **If a second one sits down, he picks up what the first has just laid down, and now and then both reach for the same thing.** At the door hangs a board. **It counts stools and not benches. With one person at each bench it says "half empty".** Beside it is a second board that the visitor can uncover, and it counts what is finished. **From the 32nd person on, the first goes up as before and the second hardly at all.** On some benches lies work for which one needs all the tools all the time, and there the second person sits with his hands in his lap. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-stools`. **Ledger:** 40 parts of work, the most that the server can do in a second: done, still to be had, not to be had this way. The total is 40 on every step.

| Step | What happens | Done / still to be had / not to be had | What the screen says |
|---|---|---|---|
| 1 | One name for each core, 32 jobs | 32 / 0 / 8 | 100% |
| 2 | Two names for each core, 32 jobs | 32 / 8 / 0 | 50% |
| 3 | 48 jobs | 36 / 4 / 0 | 75% |
| 4 | 64 jobs | 40 / 0 / 0 | 100% |
| 5 | 64 jobs that never wait for anything | 32 / 0 / 8 | 100% |

Step 2 makes the claim: the screen says half, and four fifths are being done. Step 4 is the cost, for every single job now runs at not quite two thirds of its speed. Step 5 is the case in which one had better switch it off. It does as much as step 1, with twice as many jobs that each take twice as long.

## Components, builds and tour

- **Categories:** core, stool, tool, job, board, finished work, long calculation, setting.
- **Builds:** Switched off. Switched on for web servers. Switched on for calculations.
- **Signature step:** `half-empty-says-the-board`
- **Question:** A server shows 50% on all processors. How much more work will it take? A: as much again. B: about a quarter more. C: none. Answer: B, as long as the jobs sometimes wait.

## Tests that only this twin has

- The three figures add to 40 on every step.
- From 32 to 64 jobs, the finished work never doubles.
- With the setting off, the screen says 100% as soon as each core has a job.
- For jobs that never wait, on and off give the same finished work.

## Open questions

- 1.25 is an assumption. The reader's test gives 1.56, and with others it is almost nothing. The visitor should be able to move it, and the twin must show the range and not one figure.
- On AMD processors it has another name and the same setting in Dell's BIOS. Whether the gain is of the same size wasn't read.
- Some of Intel's processors with small cores don't have it at all. The twin should then leave the second stool out, and that has to be looked up for each processor.
