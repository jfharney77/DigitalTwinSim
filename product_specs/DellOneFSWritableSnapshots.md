# OneFS writable snapshots: give ten testers ten terabytes each out of the same ten, and hold on to the old state until the last has gone

- **Twin:** [`DellOneFSWritableSnapshots/`](../DellOneFSWritableSnapshots/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPowerScaleSnapshotIQ` keeps what somebody deleted, and nobody may touch it. The one for `DellAppSync` makes copies of a database. `DellPowerScale` shows how one file is spread over the nodes. Here ten people scribble in the same book, and each sees only their own notes.

## The idea

Ten people want to test a new program, each with real data, and the data are ten terabytes. The honest way is to copy it ten times. That takes days and a hundred terabytes, and most of it will never be looked at. So each gets a folder that looks like a full copy and is empty. If someone opens a file, it is read from a frozen state of the original. If someone changes a page in it, only this page is put down in their own folder. The next time they see their page and the old rest. Everybody has a whole library, and together they own a few sheets of paper. It works well, and it is quick to make. What is forgotten easily is the frozen state in the middle. It belongs to nobody and must not go as long as a single one of the ten still has a folder. The real data move on, and after some weeks the old state is a second full copy that nobody ordered. And nobody can bring it up to date. One has to throw away the folder and take a new one.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Making one copies nothing and is very quick. It needs an existing snapshot and a new, empty place | read from Dell, summarised ([paper on writable snapshots](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots)) |
| What hasn't been changed is read from the snapshot. A write puts down only the changed block | read in the same paper. In its example a file of 18,019 blocks takes up 5 |
| The names and properties of all files are written in full as they are looked at, and this doesn't save anything | read in the same paper |
| The snapshot beneath is locked as long as there is one of these on it | read in the same paper |
| It can't be brought up to a newer state, can't be copied again and can't be backed up | read in the same paper |
| There can be 30 at a time. In another place the paper gives 1,024, and it advises against changing the limit | read in the same paper |
| From OneFS 9.3, and at first only by command and not in the web page | read in the same paper |
| A folder of 10 TB, ten testers who each change 3% of it, and an original in which everything is new after some weeks | illustrative |

**Added up:** Ten times 10 TB are 100 TB that the testers see. 3% of that are 3 TB that are really theirs. With the original that is 13 TB on the disks instead of 110. When all of the original has been rewritten, the frozen 10 TB are extra, and it is 23.

## The picture

No address of a picture was seen. Use a drawing of a book with ten transparent sheets laid over it. Do not copy anything.

## The map

In the middle lies a thick book, closed with a clasp. **Around it sit ten people, and each has a thin glass sheet over the book. They write on the glass and read through it.** On the glass are only a few lines. **Beside the book stands a lock with ten keyholes, and as long as one key is in it the book can't be taken away.** At the back is the real book, in which people are writing all the time, and it gets more and more different. **A line between the two says how far they have drifted apart.** A scale at the side weighs what is really on the disks. **A notice on the wall says: 30 places.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ten-readers`. **Ledger:** the 100 TB that ten testers see: copied in full, written by themselves, borrowed. The total is 100 on every step.

| Step | What happens | Copied / their own / borrowed (TB) | On the disks in all (TB) |
|---|---|---|---|
| 1 | Ten real copies | 100 / 0 / 0 | 110 |
| 2 | Ten writable snapshots instead | 0 / 0 / 100 | 10 |
| 3 | Each has changed 3% | 0 / 3 / 97 | 13 |
| 4 | Weeks later the original has been rewritten | 0 / 3 / 97 | 23 |
| 5 | All are thrown away and made anew from today's state | 0 / 0 / 100 | 10 |

Step 3 makes the claim: ten people work on 100 TB, and 3 of them exist. Step 4 is the cost. Nobody has written more, and the disks have filled by 10 TB, because an old state is being held for people who may have finished long ago.

## Components, builds and tour

- **Categories:** original, frozen state, own changes, borrowed blocks, names and properties, lock, limit, throwing away.
- **Builds:** Ten testers for a week. One tester who never clears up. A folder with a hundred million tiny files, where the names weigh more than the changes.
- **Signature step:** `a-whole-library-and-three-sheets`
- **Question:** A tester wants the data as they are today, and has a writable snapshot from last month. What has to be done? A: press refresh. B: make a new one from a new snapshot. C: wait until it updates itself. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- What one tester writes is never seen by another, nor in the original.
- The frozen state can't be deleted as long as one tester's folder is on it.
- The space on the disks never falls because a tester writes something.

## Open questions

- How much do the names and properties weigh? The paper says that they are written in full, and gives no figure for a whole folder.
- Which limit holds, 30 or 1,024? The paper has both, for different versions or different settings.
- Can newer versions do it on a schedule and in the web page? The paper names 9.3 "and later", and it may have been overtaken.
