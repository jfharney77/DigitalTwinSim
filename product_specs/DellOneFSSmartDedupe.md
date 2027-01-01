# OneFS SmartDedupe: finds the doubles long after they were written, so the space comes back weeks later or not at all

- **Twin:** [`DellOneFSSmartDedupe/`](../DellOneFSSmartDedupe/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsDataDomain` recognises what it already has while it comes in and never writes it. The spec for `DellPowerMaxDataReduction` packs what lies still. The spec for `DellOneFSSmallFiles` puts small things into one box. This one lets everything be written first and comes round afterwards, at night, with a broom.

## The idea

A thousand people keep files on one system, and in a thousand folders lies the same presentation. A backup system notices that at the door. This system doesn't, and with good reason, since people are working on it and nobody wants to wait at a door. So it takes everything as it comes, and later a job goes through the folders. It puts on every piece a sort of fingerprint, and where two are alike it looks closely, keeps one and hangs a slip of paper in place of the other. It is slow. On four machines with a hundred terabytes it is nearly a month before it has been everywhere for the first time. That is all right, for space that comes in a month is still space. But there are two things it can't do. If a snapshot was taken before, the old pieces belong to the snapshot, and nothing is freed until that goes. And what people go on working on comes apart again, piece by piece.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It works after the writing, as a job that walks through chosen folders. Only one can run at a time | read in Dell's paper on SmartDedupe, summarised ([paper](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe)) |
| It compares pieces of 8 KB, looks first at one in sixteen, and checks byte by byte before it shares anything | read in the same paper |
| Files under 32 KB are left alone | read in the same paper |
| The single copies lie in hidden stores of about 2 GB, and one piece can serve up to 32,000 files | read in the same paper |
| About 1 TB a day for each node | read in the same paper |
| What is already in a snapshot isn't shared. It is better to run the job before the first snapshot | read in the same paper |
| Data that changes all the time saves little, because shared pieces come apart when they are written to | read in the same paper |
| After the first run, one every two weeks is enough for most | read in the same paper |
| A trial run estimates what would be saved. It needs no licence and changes nothing | read in the same paper |
| If the folder is copied to another cluster with SyncIQ, it arrives there in full size | read in the same paper |
| 100 TB on four nodes, 30 of them doubles, and 5 of the 30 in files that are too small | illustrative |

**Added up:** Four nodes do about 4 TB a day, so the first round over 100 TB takes 25 days. If it frees 25 TB, that is one terabyte for each day. The copy at the other site needs 100 TB all the same.

## The picture

No address of a picture was seen. Use a drawing of a library at night with one librarian and a trolley. Do not copy anything.

## The map

A long hall with shelves, and in it people who put books down where they like. **Many books are the same, and by day nobody cares.** At night a small lamp moves along the shelves. **Under it a librarian lays two books side by side, turns page after page, and if they are alike, takes one away and puts a slip in its place that says where the other stands.** Behind them a calendar shows that they have been going for 11 days and are not yet in the middle. **Some shelves are behind glass, with a date on it. Those are the snapshots. The librarian may look at them and not take anything.** By day a reader writes in a book of which there was only a slip. **Then a whole copy stands there again.** A counter at the door shows free places. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night-round`. **Ledger:** the 100 TB that people have written: kept once, still lying double, given back. The total is 100 on every step.

| Step | What happens | Once / double / given back (TB) | Day |
|---|---|---|---|
| 1 | Everything has been written | 70 / 30 / 0 | 0 |
| 2 | The trial run says that 25 could be had | 70 / 30 / 0 | 1 |
| 3 | The first round is finished | 70 / 5 / 25 | 26 |
| 4 | The same, but a snapshot from day 0 is being kept | 70 / 30 / 0 | 26 |
| 5 | From step 3 on, two weeks of ordinary work | 74 / 8 / 18 | 40 |

Step 3 makes the claim: a quarter is back, and it has taken 25 nights. Step 4 is the same work for nothing, for as long as the snapshot lives. Step 5 shows why the librarian never gets a holiday. Its figures are assumed.

## Components, builds and tour

- **Categories:** book, slip, librarian, lamp, glass case, calendar, counter, copy at the other site.
- **Builds:** An archive that nobody touches. A folder that everybody works in. One with old snapshots.
- **Signature step:** `back-after-twenty-five-nights`
- **Question:** The system is 95% full, and tomorrow 10 TB will come. Does it help to switch this on today? A: yes, at once. B: no, it is too slow for that. C: only for small files. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Nothing is given back on the day of writing.
- As long as a snapshot from before holds the pieces, nothing is given back.
- A file under 32 KB is never replaced by a slip.

## Open questions

- Today's flash nodes can also recognise doubles as they come in, and Dell has a paper of its own on that. The twin must say which nodes have which, or it paints too dark a picture.
- 1 TB a day for each node is a rule of thumb in the paper, and it wasn't seen for which node.
- Is it still a licence of its own in current OneFS? The paper says that the trial run needs none, which suggests that the rest does.
