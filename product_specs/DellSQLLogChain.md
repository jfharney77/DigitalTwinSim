# Avamar and NetWorker log backups: a well-meant extra copy takes one link out of the chain, and the hours after it can't be brought back

- **Twin:** `DellSQLLogChain` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellRecoverPointForVMs` keeps a diary of its own, and nobody else can take a page from it. The spec for `DellAppSync` makes copies for people who want to work with them. `DellDataProtectionAdvisor` finds machines that nobody backs up. This one is about a database that two people back up.

## The idea

A large database isn't copied whole every hour. It is copied once, and after that only its diary is fetched, in which every change is written. Each hour the backup takes the pages since the last time, and the database then clears them away, because somebody has them now. From the copy and all the pages in a row one can go back to any minute. Now somebody is about to do something risky on the database. They are careful and make a copy of their own beforehand, by hand, on their own disk. With that they take the pages since nine o'clock. They were the right pages, and they are safe, and only the wrong person has them. An hour later the backup comes and finds that there is a gap between its last page and the first that is still there. Dell's programs do notice this. One of them leaves the database out, another makes a whole new copy in the middle of the day. Until that has happened there is nothing from nine o'clock on that fits together, and it came from somebody who wanted to be twice as safe.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If SQL Server's own log backup runs beside Avamar, Avamar's next one reports a gap in the log and skips the database. A full backup puts it right | read from Dell, summarised ([article 000214572](https://www.dell.com/support/kbdoc/en-in/000214572/avamar-impact-of-running-native-sql-incremental-backup-on-avamar-operations)) |
| NetWorker makes a full backup in place of the log when it finds that somebody else has backed up too. Dell's advice is to find the other one and turn it off | read from Dell, summarised ([article 000060466](https://www.dell.com/support/kbdoc/en-in/000060466/sql-transaction-log-backup-is-promoted-to-a-full-intermittently)) |
| Dell's cloud backup names the same cause, another program or SQL Server's own log backup, and points to copies of the kind "copy-only" | read from Dell, summarised ([article 000207849](https://www.dell.com/support/kbdoc/en-us/000207849/apex-backup-services-sql-transaction-log-backup-succeeds-with-errors)) |
| A copy-only log backup "doesn't affect the sequencing of regular log backups", and the log isn't cut after it | quoted from Microsoft ([page](https://learn.microsoft.com/sql/relational-databases/backup-restore/copy-only-backups-sql-server)) |
| That an ordinary log backup is followed by clearing what was copied, and that going back needs every page without a gap | read in part from Microsoft, summarised ([page](https://learn.microsoft.com/sv-se/sql/relational-databases/backup-restore/transaction-log-backups-sql-server)). The second half is from memory |
| The hours in the trace | illustrative |

**Added up:** full copy at midnight, diary every hour. Somebody takes the pages from eight to nine for themselves. Until the next full copy at 18:00 that makes 10 hours, from eight to six, that the backup can't bring back. The day has 24, so 14 are left.

## The picture

No address of a picture was seen. Use a drawing of a chain of paper links across a room. Do not copy anything.

## The map

Across a room hangs a chain of 24 paper links, one for each hour. **On the left it is fastened to a heavy book, and every link hangs on the one before it.** At the eighth hour there is a gap. **The ninth link lies on a desk in another room, smoothed out, in a folder with the words "just to be safe".** Whoever sits there is pleased with their work. **To the right of the gap ten links lie on the floor, whole and pretty and fastened to nothing.** Further to the right a second heavy book has been pushed in, and from there the chain hangs again. In front of it stands a helper with a ladder and a report on which there are 23 ticks and one small exclamation mark. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-link-in-the-wrong-drawer`. **Ledger:** the 24 hours of a day: the backup can go back to any minute of them, it can't, still to come. The total is 24 on every step.

| Step | What happens | Can / can't / still to come | The careful person |
|---|---|---|---|
| 1 | Full copy at midnight, and eight hours of diary | 8 / 0 / 16 | is asleep |
| 2 | At nine somebody makes a log backup of their own | 8 / 1 / 15 | has a file |
| 3 | At six in the evening the gap is still there | 8 / 10 / 6 | has gone home |
| 4 | A full copy is made, and the day ends | 14 / 10 / 0 | knows nothing |
| 5 | The same day, and the extra copy is of the copy-only kind | 24 / 0 / 0 | has a file |

Step 3 makes the claim: a second backup has made the first one worse. Step 5 costs one word more in the command, and the person gets the same file. NetWorker's way shortens step 3 to an hour, and pays for it with a full copy in the middle of the working day. The ten hours aren't lost in every case. If somebody finds the folder, the link can be hung in again by hand. For that they have to know that it exists.

## Components, builds and tour

- **Categories:** heavy book, link, gap, folder, links on the floor, ladder, report.
- **Builds:** One backup only. A second one by hand. A second program every night. A copy of the copy-only kind.
- **Signature step:** `twice-as-safe-and-ten-hours-gone`
- **Question:** A database is backed up every hour, and somebody would like one more copy before a risky change. What is the right way? A: an ordinary log backup to their own disk. B: a copy that is marked as copy-only. C: pause the hourly backup for the day. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- A copy-only backup never makes a gap.
- After a gap no hour counts as safe before a new full copy has been made.
- The pages that were taken are never destroyed. They lie somewhere else.

## Open questions

- Would an ordinary full copy by hand also break the chain? From memory it doesn't for the diary, but it upsets another kind of backup, and the page should say which.
- What does PowerProtect Data Manager do in this case? Only Avamar, NetWorker and the cloud service were read.
- Does Avamar skip the database every hour until the next full copy, or does it make one by itself? The article describes one round only, and step 3 depends on it.
- Can the loose link be hung in with Dell's programs, or only with SQL Server's own tools?
