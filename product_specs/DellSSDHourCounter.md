# Micron drives in PowerEdge servers: slow down when their hour counter is full, and a server's drives are all full in the same hour

- **Twin:** `DellSSDHourCounter` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellMixedUseDrive` is about flash that wears with every write. The spec for `DellPERCReplaceMember` copies one drive that is about to fail. `DellSupportAssistBusiness` looks for bad signs in single disks. This one is about drives that are well and have only become old, and all on one day.

## The idea

A server gets twenty-four drives on one day, from one order. They are put in, switched on, and run day and night. Against a failure there is a rule that has held for thirty years: two drives don't die in the same hour. So one can be lost, and the others carry on. But each of these drives counts the hours it has been on, and it has room for a number of a certain size. 65,535 is the largest. That is seven and a half years. Nobody thought of it, or somebody did and was sure that by then the drive would be scrap. When the number is full the drive isn't broken. It begins to write down something about it, over and over, and is so busy with its diary that the work has to wait. And the other twenty-three do just the same, in the same hour, for they were switched on together. Protection against one failure is no help here. Nothing has failed. Everything is there, every byte, and it all comes slowly.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The Micron 5100, 5200 and 5400 can become slower in PowerEdge servers when they have been on for about 65,535 hours, roughly 7.5 years | read from Dell, summarised ([article 000464492](https://www.dell.com/support/kbdoc/en-us/000464492/poweredge-micron-5xxx-series-solid-state-drive-performance-degradation-after-65-535-poh?lang=en)) |
| The cause is a counter of 16 bits in the drive's own software. When it is at its end, the drive writes messages without a pause, and that takes its processor's time | read in the same article |
| It "affects performance only and does not result in data loss or drive failure" | quoted from the same article |
| New software for the drives puts it right. For the 5300 it was still being worked on when the article was read | read in the same article |
| How much slower they get isn't said, only that it can be noticeable | read in the same article |
| That drives from one order reach the number within the same hours | inferred. They were switched on together and run together |
| 24 drives, and what somebody does on the first evening | illustrative |

**Added up:** 16 places for a nought or a one give 65,536 numbers, and the largest is 65,535. Divided by 24 that is about 2,731 days, or close to 7.5 years. After seven years a drive stands at 61,320 hours, and 4,215 are left, a little under half a year.

## The picture

No address of a picture was seen. Use a drawing of a row of runners with pedometers. Do not copy anything.

## The map

A long track, and on it twenty-four runners side by side, all in step. **Each has a small counter at the belt with room for five digits, and on all of them stands the same number.** They carry parcels. **At one line on the ground the counters stop, and every runner takes out a notebook and a pencil and writes while running.** The parcels slow down, and none is dropped. **Behind the track a spare runner is waiting who is there in case one falls, and nobody has fallen.** At the edge stands a helper with a stopwatch who is looking at the ground for a stone. On a table lies a pile of thin booklets with new instructions, and they have been lying there for months. At the very end of the line, beside an empty place, a new runner ties their shoes, and their counter stands at nought. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `all-in-the-same-hour`. **Ledger:** the 24 drives: quick, slow, quick with new software. The total is 24 on every step.

| Step | What happens | Quick / slow / new software | Hours on the counter |
|---|---|---|---|
| 1 | The server is switched on for the first time | 24 / 0 / 0 | 0 |
| 2 | Seven years later all is as it was | 24 / 0 / 0 | 61,320 |
| 3 | Half a year after that, within one evening | 0 / 24 / 0 | 65,535 |
| 4 | Somebody takes two for the culprits and replaces them | 2 / 22 / 0 | 65,535, and two at 0 |
| 5 | All the drives get the new software | 0 / 0 / 24 | goes on counting |

Step 3 makes the claim: a fault that strikes all of them looks like a fault of the server and not like one of the drives. That is why step 4 is so tempting and so useless. Two new drives help two places out of twenty-four, and the array is only as quick as its slowest. The booklet costs a restart or an evening. It had been lying there for months. And with drives from two orders, half a year apart, only half of them would have stopped for breath at once.

## Components, builds and tour

- **Categories:** runner, counter, line on the ground, notebook, spare runner, booklets, new runner.
- **Builds:** One order, switched on together. Two orders, half a year apart. New software in good time. A server that was switched off at night for years.
- **Signature step:** `twenty-four-and-none-of-them-broken`
- **Question:** After seven and a half years all the drives of a server become slow on the same evening, and no data are missing. What is the likeliest reason? A: a virus. B: a counter in every drive has reached its end. C: the hall is too warm. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- No data are lost on any step.
- Drives that were switched on together become slow together.
- A drive with the new software doesn't become slow, whatever its counter says.

## Open questions

- Are the PowerEdge servers that have reached this age still in service? A drive from early 2019 gets there in the summer of 2026, so the question isn't an old one.
- How much slower do they really get? Without a figure the trace can only say slow, and it shouldn't show one.
- Does one have to restart the server for the new software? Nothing was read about it.
- Were there drives of other makers with such a number, where the data were lost at the end? From memory there were, and the page should only say so after somebody has read it.
