# OneFS Job Engine: has three places for housekeeping, and leaves two of them empty if the work is all of one kind

- **Twin:** `DellOneFSJobEngine` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerScaleMetadataIQ` has one job on this engine and names the rest in a line. `DellPowerScaleF910` moves data with another. The specs for `DellOneFSSmartDedupe` and `DellOneFSSmallFiles` are each about one job. This one is about the doorkeeper who decides which of them may work tonight.

## The idea

A large file system is never tidy. Something has to be moved to cheaper disks, something else checked for silent faults, something counted, something cleared away. Each of these is a job that wanders through millions of files, and so there are three places for them at night, and no more. One would think that three jobs can always work, then. But many of them do the same thing with their hands. They pick up blocks and lay them down elsewhere. If two did that at once, they would carry off each other's blocks. So the doorkeeper lets only one of that sort in. The other two stand outside, and inside two places are free all night long. And then there is one that never waits. If a disk dies, the repairer comes, and he goes past everybody. Nearly all the others lay down their brooms until he has finished. They don't lose anything by it. They go on where they stopped, only later.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to three jobs run at the same time | read in Dell's paper on the Job Engine, summarised ([paper](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1)) |
| There are two groups in which only one may run at a time: those that move blocks and those that mark them. Others, such as looking for doubles, belong to neither | read in the same paper |
| Moving are SmartPools, MediaScan, SetProtectPlus, AutoBalance and FlexProtect. Marking are Collect and IntegrityScan. MultiScan is both | read in Dell's forum, summarised, for OneFS 7.1 ([thread](https://www.dell.com/community/Isilon/OneFS-7-1-Multiple-simultaneous-jobs-in-job-engine/td-p/7038239)) |
| Priority goes from 1 to 10, and 1 is the highest. The repair, FlexProtect, has 1 | read in the paper |
| Most jobs don't run while the cluster isn't whole | read in the paper |
| A job that has been stopped goes on from its last mark | read in the paper |
| Most run with low impact, the repair with medium. Every 60 seconds the engine looks at how busy the nodes are and gives or takes workers | read in the paper |
| Since OneFS 9.7 several moving jobs can run side by side, if someone switches that on | read in the paper |
| A night of eight hours, and how long each job takes | illustrative |

**Added up:** Three places for eight hours are 24 hours of places. A tiering job of 8 hours, a clean-up of 4 and a search for doubles of 8 use 20 of them. Three moving jobs of 8 hours each want 24 and get 8, and so need three nights.

## The picture

No address of a picture was seen. Use a drawing of a warehouse at night with a doorkeeper and three hooks for keys. Do not copy anything.

## The map

A hall with a door, and beside the door three hooks with a key on each. **Before the door stand figures with tools. Some have a trolley, some a pencil, some a magnifying glass.** The doorkeeper gives out keys. **If somebody with a trolley is inside, he lets no second one in, even though two keys are still hanging there.** A pencil and a magnifying glass may go in at once. **Over the door hangs a red lamp. When a disk breaks, it comes on, someone in overalls runs past the queue, and the others come out and lean their tools on the wall. On each tool hangs a slip with the shelf at which they stopped.** Beside the hall a clock shows the night, and under it three bars show how long each key was in use. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `three-keys`. **Ledger:** 24 hours of places in one night: used by housekeeping, used by the repair, empty. The total is 24 on every step.

| Step | What happens | Housekeeping / repair / empty | Jobs still outside at 2 AM |
|---|---|---|---|
| 1 | Only one job was ordered | 8 / 0 / 16 | 0 |
| 2 | Three jobs were ordered, and all three move blocks | 8 / 0 / 16 | 2 |
| 3 | One moves for 8 hours, one marks for 4, one looks for doubles for 8, and a second mover waits | 20 / 0 / 4 | 1 |
| 4 | The same night, but at 2 AM a disk dies, and the repair takes 4 hours | 12 / 4 / 8 | 3 |
| 5 | One mover and two of neither group, for 8 hours each | 24 / 0 / 0 | 0 |

Step 2 makes the claim: three times the work was ordered, and the night looks like the first. Step 4 is the cost of safety. While the repair is on, two places stand empty, though work is waiting for them. In step 4 the marking job had just finished, so three are left outside.

## Components, builds and tour

- **Categories:** key, trolley, pencil, magnifying glass, doorkeeper, repairer, slip, night.
- **Builds:** All of one kind. A good mixture. The night with a dead disk.
- **Signature step:** `two-keys-on-the-hook-and-two-at-the-door`
- **Question:** Tiering and a check for silent faults were both ordered for tonight. In the morning only one has run. What happened? A: one crashed. B: both move blocks, so the second waited. C: there were too few nodes. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- There are never two trolleys in the hall, unless the setting for that is on.
- There are never more than three figures in the hall.
- No job begins again from the start because of the repair.

## Open questions

- Which job belongs to which group in today's OneFS? The full list comes from a thread on version 7.1. The newer paper confirms only some of the names.
- With the new setting from 9.7 the central rule is softer. The twin needs it as a switch, and Dell's reason for leaving it off should be read first.
- The times are invented. A real cluster shows them in its list of finished jobs.
