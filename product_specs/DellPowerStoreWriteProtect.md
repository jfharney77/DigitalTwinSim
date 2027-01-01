# PowerStore Write Protect Mode: stops every write when the last space is gone, and needs a little space before it can win any back

- **Twin:** [`DellPowerStoreWriteProtect/`](../DellPowerStoreWriteProtect/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsStorage` shows how a system gets slower as it fills. `DellPowerScaleSmartQuotas` promises more than there is. This one begins where both stop: on the day it is really full.

## The idea

A storage system promises its servers more space than it has, and most of the time it is right to. Then comes a day on which it is wrong. A disk in a laptop would report an error to the one who is writing. Here a hundred servers write at the same time, and what they write must not be lost halfway. So the system does the only safe thing. At a hundred percent it lets nobody write any more, on any volume, not even those who had used very little. Everything can still be read. One guest has eaten the last bread, and the kitchen closes for the whole house. The odd thing is the way out. Whoever deletes something in this moment doesn't get the space at once, for it has to be collected, and that takes hours. The collecting itself needs a bit of room to write down what it does. A system that is quite full has trouble with clearing up. This is why Dell begins to warn at 70 percent, when it still sounds silly.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| At 100% the appliance goes into Write Protect Mode. All volumes are read-only, and writes fail | read from Dell, summarised ([article 000193645](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts)) |
| To get out, it needs 16 GB free. For that a volume with at least so much data of its own has to go. Then one should go on down to 85% | read in the same article |
| Deleted space shows in the display soon, but collecting it can take hours | read in the same article |
| Dell recommends adding drives. Snapshots or volumes should be deleted one at a time, and all servers stopped first | read in the same article |
| Collecting needs some space for the system's own data. If that has run out as well, nothing may be deleted, and one has to call Dell | read in the same article |
| Warnings come at 70, 80, 90 and from 95% at each percent. Dell advises staying below 85% | read from Dell, summarised ([article 000123351](https://www.dell.com/support/kbdoc/en-pr/000123351/powerstore-alerts-capacity-utilization)) |
| An appliance with 100 TB, and a volume of 5 TB that can go | illustrative |

**Added up:** 100 TB with 85% used leaves 15 free, which is where one should be. A deleted volume of 5 TB is 300 times the 16 GB that are needed to get out. To be back at 85% three such volumes have to go.

## The picture

No address of a picture was seen. Use a drawing of a bathtub filled to the edge, with a small spoon beside it. Do not copy anything.

## The map

In the middle stands a large tank with marks on it: 70, 85, 95 and 100. **Pipes come in from many servers, and each has a valve. When the level touches the last mark, all valves close at the same moment.** Other pipes, for reading, stay open. **At the bottom sits a small workman who picks up what was thrown away and carries it out.** He needs a corner of the tank to put down his tools. **The corner is drawn in red, and when it is under water too, he can't begin.** Beside the tank lie crates marked "deleted", which still take up their room. **An empty second tank stands next to it. That is what Dell advises buying.** On the wall a bell has rung at every mark since 70. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `full`. **Ledger:** 100 TB: data, deleted and not yet collected, free. The total is 100 on every step.

| Step | What happens | Data / deleted / free (TB) | Who can write? |
|---|---|---|---|
| 1 | The highest level that Dell advises | 85 / 0 / 15 | all |
| 2 | The bell has rung eight times | 99 / 0 / 1 | all |
| 3 | The last space is gone | 100 / 0 / 0 | nobody |
| 4 | A volume of 5 TB is deleted | 95 / 5 / 0 | nobody |
| 5 | Hours later it has been collected | 95 / 0 / 5 | all |

Step 3 makes the claim: one server filled it, and all are stopped, so that no write is lost halfway. Step 4 is the cost. The right thing has been done, and for hours nothing changes.

## Components, builds and tour

- **Categories:** level, warnings, valves, reading, deleted space, collector, the system's own space, more drives.
- **Builds:** An appliance at which somebody reacts at 85%. One where nobody does. One where the system's own space has run out too, and deleting is forbidden.
- **Signature step:** `the-last-write-stops-them-all`
- **Question:** The appliance is full, and you have just deleted 5 TB. Why can your servers still not write? A: the deletion failed. B: the space has to be collected first, and that takes hours. C: they have to be restarted. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- At no free space, no volume takes a write, however empty it is itself.
- Reading works at every level.
- Writing begins again only when at least 16 GB are really free, not when they were deleted.

## Open questions

- With several appliances in a cluster, does only the full one stop? The article speaks of the appliance, and the twin shows a single one.
- Deleting a volume that shares its data with others wins back less than its size. The article asks for data of its own, and the twin should show both cases.
- How long do the hours last? That depends on the size and wasn't given.
