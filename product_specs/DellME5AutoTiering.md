# PowerVault ME5 automated tiering: carries what you use now to the fast discs, sixteen megabytes a second, and arrives the next morning

- **Twin:** [`DellME5AutoTiering/`](../DellME5AutoTiering/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsME5` leaves this function out on purpose. The spec for [`DellPowerScaleCloudPools`](DellPowerScaleCloudPools.md) moves files by their age. This one is about small pieces, what they were used for a moment ago, and how slowly they travel.

## The idea

Fast discs are dear and slow ones are cheap, so one buys a few of the first and many of the second. Then somebody has to decide what goes where. In the ME5 nobody does. The array cuts everything into pieces of four megabytes and watches which are read often. These it carries up to the fast discs, and when it gets tight there it carries cold ones down. It looks every five seconds, and that sounds like at once. But each time it takes at most 80 megabytes, so that the carrying doesn't disturb the work. That is 16 megabytes a second. For a database that is busy with the same tables day after day this is splendid, and after a week everything is where it belongs. For a project that begins on Monday morning it isn't. The array has understood by five past nine, and is still carrying when everyone has gone home.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Pieces of 4 MB. Three levels: SSDs, fast hard discs, large hard discs | read from Dell, summarised ([best practices for the ME5](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf)) |
| It runs every five seconds and moves no more than 80 MB each time | read in the same paper |
| Pieces go down only if room is needed for a better one above, and only when the upper level is 95 percent full | read in the same paper |
| Each piece exists once, either above or below | read in the same paper |
| A volume can be told to stay above or below as far as possible | read in the same paper |
| Dell advises two levels rather than three, and says that what is in use should fit on the SSDs | read in the same paper |
| What goes down counts towards the 80 MB | not known. The twin assumes that it doesn't |
| 2,000 GB of SSDs, full of last month, and a new project of 1,000 GB | illustrative |

**Added up:** 80 MB every five seconds are 16 MB a second, 57.6 GB an hour and 1.38 TB a day. 1,000 GB take 17.4 hours. Whoever begins at nine is done at half past two in the night.

## The picture

No address of a picture was seen. Use a drawing with two shelves and a porter. Do not copy anything.

## The map

Two shelves stand one above the other. **The upper one is short and bright, the lower one long and dim.** On both lie small equal boxes, and those that are being used glow. **On the lower shelf a whole block of boxes has just begun to glow.** **Between the shelves is a small lift, and at every beat of a clock it takes twenty boxes and never more.** Beside it a second lift goes down with grey ones. On the edge of the upper shelf there is a mark near the end, and only when the boxes pass it does the second lift start. On the wall hangs a clock with the time of day. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `carry`. **Ledger:** 2,000 GB of SSDs: the new project, older data, free. The total is 2,000 on every step.

| Step | What happens | New project / older / free | Of the project already fast |
|---|---|---|---|
| 1 | Nine o'clock. The project is opened, all of it on slow discs | 0 / 1,900 / 100 | 0% |
| 2 | Ten o'clock | 58 / 1,842 / 100 | 6% |
| 3 | Five in the afternoon. People go home | 461 / 1,439 / 100 | 46% |
| 4 | Half past two at night | 1,000 / 900 / 100 | 100% |
| 5 | The next day at nine, with everything fast | 1,000 / 900 / 100 | 100% |

Step 5 makes the claim. Nobody has moved a file, and what is in use lies on the fast discs. Step 3 is the cost. The whole first day was worked on something that was still slow by more than half.

## Components, builds and tour

- **Categories:** pieces, counter, SSDs, hard discs, lift upwards, lift downwards, the 95 percent mark, preference for a volume, working set.
- **Builds:** A database with the same hot tables for months. A film cutter with a new project each week. An array on which so much is in use that it doesn't fit above.
- **Signature step:** `fast-the-next-morning`
- **Question:** On Monday 1,000 GB that lay idle are suddenly needed. The array looks every five seconds. When is all of it on the fast discs? A: after five seconds. B: after about an hour. C: after more than half a day. Answer: C.

## Tests that only this twin has

- The three figures add to 2,000 on every step.
- In no five seconds does more than 80 MB go up.
- Nothing goes down as long as the upper level is less than 95 percent full.
- If more is in use than fits above, the share that is fast never reaches 100 percent.

## Open questions

- Does it move the hottest pieces first? Then the project would feel faster long before noon, since a few pieces usually get most of the reads.
- Does the way down count towards the 80 MB? Then everything takes twice as long.
- Is a new write put on the fast discs at once? In that case only what is read from old data has to wait.
