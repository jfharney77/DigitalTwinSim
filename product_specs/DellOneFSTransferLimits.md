# PowerScale SmartPools transfer limits: stops clearing up when the archive is nine tenths full, and leaves the old files where they are in the way

- **Twin:** [`DellOneFSTransferLimits/`](../DellOneFSTransferLimits/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleF910` moves one directory by policy to a new group of nodes. The spec for [`DellPowerScaleCloudPools`](DellPowerScaleCloudPools.md) moves old files into the cloud. Both ask what moves. This one asks when to stop.

## The idea

In a PowerScale there are fast boxes and large slow ones, and at night a job carries old files from the first to the second. That goes well as long as there is room in the second. In former versions the job didn't look. If the archive was full, it went on carrying, and the files ended up somewhere, in a third group or back in a place where nobody would look for them. The rule said archive, and it wasn't true. Since version 9.5 there is a mark. If the archive is 90 percent full, the job stops and leaves the rest lying where it is. That is the more honest way. A file is now either where the rule wants it or where it was. But the old files are still on the dear fast disks, and nobody complains, for the job reports no error. It has done what it was told.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| New in OneFS 9.5. Above a set share of a group's space, the rules for files no longer move anything into it | read from Dell, summarised ([article on transfer limits](https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits)), in a copy from 2026-11-04 |
| 90 percent is the default, and it can be set for each group or turned off | read in the same article |
| Before, data spilled over into other groups if the target was full | read in the same article |
| The limit holds only for the jobs that carry out file rules. Whoever writes directly still fills the group up to 100 percent, and then it spills | read in the same article |
| The size of a file isn't looked at. A large one may go a little beyond the mark | read in the same article |
| With SSDs and hard disks in one group, both have to be below the mark | read in the same article |
| Whether the job says how much it has left lying | not known |
| An archive group of 500 TB with 400 in it, and 80 TB of old files on the fast boxes | illustrative |

**Added up:** 90 percent of 500 TB are 450. So 50 of the 80 find room, and 30 stay on the fast boxes. If somebody then copies 40 directly into the archive, it holds 490, and the mark had no say in it.

## The picture

No address of a picture was seen. Use a drawing with two shelves and a trolley. Do not copy anything.

## The map

On the left stands a small bright shelf with new and old boxes mixed. On the right is a large one, nearly full. **Between them runs a trolley that takes only the old ones.** **On the large shelf a line is drawn a little below the top, and as soon as the boxes touch it the trolley stops with its load and turns back.** On the bright shelf some old boxes are left, and they are grey among the coloured ones. **From above, somebody pushes boxes straight into the large shelf through a hatch, and for the hatch the line doesn't count.** To the side lies an older picture of the same room, in which the trolley has no line and there are boxes on the floor. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `mark`. **Ledger:** the 500 TB of the archive group: filled, still open to the job, kept back. The total is 500 on every step.

| Step | What happens | Filled / open to the job / kept back | Old files on the fast boxes |
|---|---|---|---|
| 1 | In the evening | 400 / 50 / 50 | 80 TB |
| 2 | The job runs until it reaches the mark | 450 / 0 / 50 | 30 TB |
| 3 | The next night it runs again | 450 / 0 / 50 | 30 TB |
| 4 | Somebody copies 40 TB straight into the archive | 490 / 0 / 10 | 30 TB |
| 5 | 70 TB are deleted there, and the job runs once more | 450 / 0 / 50 | none |

Step 2 makes the claim: the job stops in the middle, and every file is in a place that can be explained. Step 3 is the cost. Nothing is wrong, nothing has moved, and the last column stays as it was.

## Components, builds and tour

- **Categories:** fast group, archive group, rule, job, mark, hatch, spilling over, reserve for a failed disk, report.
- **Builds:** An archive with plenty of room, in which the mark is never seen. One that is always nearly full. An old version without a mark.
- **Signature step:** `stops-with-the-trolley-half-full`
- **Question:** The rule says that old files go to the archive. The archive is 91 percent full, and the job runs without an error. Where are the old files afterwards? A: in the archive. B: where they were before. C: in the cloud. Answer: B.

## Tests that only this twin has

- The three figures add to 500 on every step.
- The job never raises the first figure above 450, save by the last file.
- Direct writing isn't stopped by the mark.
- With the mark turned off, no old file stays behind, and some land in neither group.

## Open questions

- Does the job write down what it has left behind? If it does, step 3 is less quiet, and the title should be milder.
- In step 5 it takes 40 of the 70 TB only to get back below the mark. Does the job start again at once, or with the next night?
- Is 90 percent a good figure for a small group? Dell advises leaving more free there, for the case that a node fails.
