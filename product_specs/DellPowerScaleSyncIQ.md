# PowerScale SyncIQ: copies a folder to another town so faithfully that it copies the mistakes too

- **Twin:** [`DellPowerScaleSyncIQ/`](../DellPowerScaleSyncIQ/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleAzure` uses the same program to carry a file system into the cloud, and its subject is how long the first copy takes. The spec [`DellSRDFAsynchronous`](DellSRDFAsynchronous.md) copies blocks and never lets them get out of order. Here the subject is what happens to a file that somebody deletes by accident.

## The idea

A company keeps its files in one town and a second copy in another, in case the first building burns down. SyncIQ looks at the folder at set times, finds what has changed, and brings the far copy into line. That is its whole job, and it does it well. If a file is new, it is made over there. If it was changed, it is changed over there. If it is gone, it is removed over there. The program can't know whether somebody cleared up or slipped. So after a fire everything is there, and after a slip nothing is, from the next run on. Many people think of the far copy as a backup. It is a mirror, and a mirror does not remember what stood in front of it an hour ago.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| There are two kinds of rule. "Synchronize" makes the target equal to the source, and what was deleted at the source is deleted at the target on the next run. "Copy" keeps it there | read from Dell, summarised ([paper H8224](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf)) |
| The target folder can only be read. Only its own rule writes there. To write to it, one breaks the link, and joining it again costs a new comparison | read in the same paper |
| By default nothing notes down what was deleted at the target | read in the same paper |
| Pictures of earlier states at the target are possible but not on by themselves, and they need a licence of their own | read in the same paper |
| A run can start by the clock, or whenever something changes, checked about every 10 seconds. That is still not a copy made in the same moment | read in the same paper |
| A warning can be set for the case that the last good run is too long ago | read in the same paper |
| After a disaster the target is opened for work. The way back needs a step of preparation | read in the same paper. The exact steps are in an appendix that was not read |
| 10,000 files, 400 deleted by mistake, one run an hour | illustrative |

**Added up:** 10,000 files less 400 are 9,600. With one run an hour, a slip can be undone from the far copy for 60 minutes at most, and for 30 on average. With a run at every change it is about 10 seconds. The better the copy keeps up, the less time is left to notice.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerScaleH710` twin for both clusters, if it is suitable, and a drawing of the two folders. Do not copy anything.

## The map

On the left stands a cabinet with a hundred drawers, and on the right, beyond a strip of country with a road, a second one just like it. **Between the two sits a clerk with a list, who looks only at the left cabinet.** Beside the clerk hangs a clock that says when to look next. **Each change goes over the road as a slip: new, changed, gone.** The right cabinet has a pane of glass in front, so that nobody but the clerk can reach in. **Where a drawer on the left is empty, the clerk empties the one on the right.** Under the right cabinet lies a box for old pictures. It is closed, and a price tag hangs on it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `mirror`. **Ledger:** 10,000 files: in both places, in one place only, nowhere. The total is 10,000 on every step.

| Step | What happens | Both / one / nowhere | Can the slip be undone? |
|---|---|---|---|
| 1 | The rule has been written and has not run yet | 0 / 10,000 / 0 | nothing has happened yet |
| 2 | The first run is done | 10,000 / 0 / 0 | nothing has happened yet |
| 3 | At 9:10 somebody deletes the wrong folder with 400 files | 9,600 / 400 / 0 | yes, until 10:00 |
| 4 | At 10:00 the next run brings the far copy into line | 9,600 / 0 / 400 | no |
| 5 | In the night the first building loses its power. The far copy is opened for work | 0 / 9,600 / 400 | no |

Step 4 makes the claim. Nothing has failed, and every light is green. Step 5 shows what the program is for, and that it is good at it: 9,600 files are at hand although a whole building is dark. The 400 were not lost by the power cut. They were lost at ten in the morning, by a job that did exactly what it was told.

## Components, builds and tour

- **Categories:** source folder, target folder, rule, timetable, list of changes, line, warning, pictures of earlier states, way back.
- **Builds:** An hourly mirror without pictures. The same with pictures at the target, where step 4 can be undone. A "copy" rule for an archive, where nothing is ever deleted over there and the target grows and grows.
- **Signature step:** `it-copies-the-deleting-too`
- **Question:** At 9:10 somebody deletes 400 files by mistake. The mirror runs every hour. Where are the files at 11:00? A: in the far copy. B: nowhere, unless somebody keeps pictures or a backup. C: in the list of deleted files at the target. Answer: B.

## Tests that only this twin has

- The three figures add to 10,000 on every step.
- With the "synchronize" rule a file that is missing at home is missing at the target after the next run.
- With the "copy" rule the target never loses a file.
- Nobody but the rule writes to the target as long as the link holds.

## Open questions

- Does the program warn when an unusual number of files is gone? That would be the natural help against step 4. Nothing of the kind was read.
- How many files or bytes does a run look at to find 400 deletions? The paper describes the comparison of two pictures, and the build could show it.
- The way back after step 5 is a subject of its own. If the twin is to include it, the appendix with the steps has to be read first.
