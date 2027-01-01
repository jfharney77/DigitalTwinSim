# PERC Patrol Read: reads every disk once a week from end to end, because a bad spot is harmless until the day another disk dies

- **Twin:** [`DellPERCPatrolRead/`](../DellPERCPatrolRead/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPERC13` follows one write through the controller. `PhysicsStorage` has the rebuild after a dead disk and how long it takes. This one is about what was already broken before, and nobody knew.

## The idea

A hard disk holds things that nobody reads for years. In such a place a spot can go bad, and nothing happens. No one asks for it, so no one gets an error. In an array this would be no misfortune, because the other disks can work out what was there. But they can only do it as long as all of them are present. If one disk dies, every remaining one is needed to the last corner, and now for the first time somebody reads the forgotten places. If one is bad there, it can't be worked out any more, for the disk that would have helped is the dead one. So the controller goes for a walk. Once a week, when little is going on, it reads all the disks through, finds the bad spots and mends them from the others while they are all still well. It is dull work and hardly ever shows a result. One notices it only by what doesn't happen on the worst day.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It searches the disks for problems and mends them. By default it runs by itself every seven days on hard disks with SAS and SATA | read from Dell, summarised ([article SLN292303](https://www.dell.com/support/article/SLN292303)) |
| It reads disks that are part of a virtual disk, and hot spares. Others it leaves out | read in the same article |
| If the server has much to do, it takes less for itself | read in the same article |
| It can be set to automatic, manual or off | read in the same article |
| It doesn't run on a disk that is being rebuilt or checked in another way | read in the same article |
| On SSDs it is off, because it isn't needed there | read in the manual of an older controller, summarised ([page 21](https://www.manualslib.com/manual/692159/Dell-H310.html?page=21)) |
| That RAID 5 can't mend a second fault in the same place, and RAID 6 can | from memory. It follows from how they work |
| Eight disks in RAID 5, and twelve bad spots that have come about over three years | illustrative. The number is large on purpose |

**Added up:** Twelve spots in three years are one every three months. If the disks are read once a week, a spot is on average three and a half days old when it is found. Without the walk it would be a year and a half.

## The picture

No address of a picture was seen. Use a drawing of eight disks and a lantern. Do not copy anything.

## The map

Eight disks stand in a row, each drawn as a tall shelf. **At the top of each something is always being taken out and put back, and further down everything is grey with dust.** **In the dust there are a few dark spots, and no line leads to them.** **A small figure with a lantern goes along the shelves, from one to the next, down to the floor. Where it has been, the spots are gone.** On the wall hangs a calendar with a mark every seventh day. In a second picture one of the shelves is missing, and arrows lead from all the others into every corner. One of the arrows ends at a dark spot. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `walk`. **Ledger:** twelve bad spots: mended, still unknown, can't be mended any more. The total is 12 on every step.

| Step | What happens | Mended / unknown / lost | Oldest unknown spot |
|---|---|---|---|
| 1 | Three years without the walk | 0 / 12 / 0 | up to three years |
| 2 | One disk dies, and the array is rebuilt | 0 / 0 / 12 | none is unknown any more |
| 3 | The same three years with a walk each week | 11 / 1 / 0 | up to seven days |
| 4 | One disk dies | 11 / 0 / 1 | none |
| 5 | The same with RAID 6 | 12 / 0 / 0 | none |

Step 4 makes the claim: the same dead disk, and one spot lost in place of twelve. It is also the limit, for it isn't none. What came about since the last walk is still there. Step 5 needs one more disk, and not a better walk.

## Components, builds and tour

- **Categories:** disks, dust, bad spots, walk, calendar, hot spare, busy hours, rebuild, RAID 5, RAID 6.
- **Builds:** An archive of large hard disks that is hardly ever read. A server that is busy day and night. A server with SSDs, on which nobody walks.
- **Signature step:** `found-while-everyone-is-well`
- **Question:** An array of eight disks works without any fault. Why does the controller read all of them through every week? A: to make them faster. B: to find bad spots as long as the other disks can still mend them. C: to spread the wear. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- As long as no disk has died, the last figure is zero, with or without the walk.
- After a walk no spot is older than the time since the walk began.
- With RAID 5 and one dead disk, no spot that is found then can be mended.

## Open questions

- How long does a walk take over disks of 20 TB or more? If the server is busy and the walk keeps giving way, a week may not be enough for it.
- Does the newest PERC still do this as a default? The article is for the family in general, and the newest guide wasn't read.
- Does it report what it has mended? Many spots on one disk would be a good reason to change it in time.
