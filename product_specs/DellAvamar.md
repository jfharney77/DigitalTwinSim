# Dell Avamar: backs up everything every night and sends almost nothing, and has to send all of it when you want it back

- **Twin:** [`DellAvamar/`](../DellAvamar/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsDataDomain` works out how much room a store saves by keeping each piece once. The spec for `DellStorageDirect` leaves the backup server out of the way. Here the saving happens on the machine that is being saved, before anything reaches the line.

## The idea

A branch office has a server with a terabyte on it and a thin line to headquarters. A full copy over that line would take days. Avamar makes one every night all the same. A small program on the server first looks at a list of its own: which files are the same as yesterday? Nearly all are, and it doesn't even open them. It cuts the rest into pieces, works out a short number for each piece and asks headquarters: do you know this one? Usually the answer is yes, because some other machine has sent it already. What nobody has seen goes over the line. So a full backup every night costs a few minutes. On the day the server burns down there is no list to compare with, and the whole terabyte comes back over the same thin line.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two lists lie on the machine itself, one of files and one of pieces. A file found on the first is unchanged and isn't read | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-bb/000019552/avamar-client-backup-performance-behavior-and-theory)) |
| For pieces that aren't on the second list it asks the server with a number of 20 bytes. New pieces are "up to 64 KB in size" | read from the same article |
| Going through the files: about 1 million an hour. Reading and cutting: about 100 GB an hour | read from the same article |
| From nothing to 3% of the files change in a day | read from the same article |
| "Up to 99%" less traffic, and a daily full backup | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-za/products/data-protection/technical-support/h2568-emc-avamar-ds.pdf), October 2017) |
| Newest guides are for version 19.12, and support articles were updated in December 2026 | read from Dell, summarised ([list of guides](https://www.dell.com/support/kbdoc/en-us/000287523/dell-avamar-info-hub), [articles](https://www.dell.com/support/product-details/en-us/product/avamar-data-store-gen4t/resources/articles)) |
| In a restore the pieces come back whole over the line | from memory |
| A server with 1,000 GB, 20 GB of changed files a day, a line that carries 40 GB an hour | illustrative |

**Added up:** 2% of 1,000 GB is 20 GB. Of these, 18 are known at headquarters and 2 are new. 980 + 18 + 2 = 1,000. At 40 GB an hour the 2 GB take 3 minutes, and all 1,000 take 25 hours. Reading 20 GB takes 12 minutes and reading everything 10 hours.

## The picture

Dell's [support page](https://www.dell.com/support/product-details/en-us/product/avamar-data-store-gen4t/resources/articles) shows a box that was once sold with the software. It says nothing about the idea, and no picture address was seen. Use a drawing of the two lists, and say that it is drawn. Do not copy anything.

## The map

A server with a thousand boxes at the left, headquarters with its shelves at the right, a thin line between them. **At the server's door stands a clerk with two lists. Most boxes get a tick on the first and stay shut.** A few are opened, and **slips with short numbers go over the line, not the contents**. Back come slips with yes on them. One small parcel travels. At the edge a second picture of the same line on a bad day, with a thousand boxes queueing the other way. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `save`. **Ledger:** the 1,000 GB of the server: not opened, read and already known, over the line. The total is 1,000 on every step.

| Step | What happens | Not opened / known / over the line |
|---|---|---|
| 1 | The first night. Everything is read, and the operating system is known from other machines | 0 / 300 / 700 |
| 2 | The second night, another full backup | 980 / 18 / 2 |
| 3 | A colleague has sent a film of 1 GB to everybody, and headquarters has had it since the first copy | 979 / 20 / 1 |
| 4 | The server burns down. A new one is filled again | 0 / 0 / 1,000 |
| 5 | The next night. The two lists burned as well, so everything is read, and nothing needs to be sent | 0 / 1,000 / 0 |

Step 2 makes the claim: a full backup in three minutes of line. Step 4 is the other side, with 25 hours on the same line. That day decides whether a copy is needed near by.

## Components, builds and tour

- **Categories:** program on the machine, list of files, list of pieces, question, answer, line, store, restore.
- **Builds:** A chain of forty shops with thin lines and nearly equal servers. A film studio whose files are new every day, where the lists hardly ever help.
- **Signature step:** `do-you-know-this-one`
- **Question:** A full backup went over the line in three minutes. How long does it take to get everything back? A: three minutes. B: about an hour. C: as long as the whole terabyte needs. Answer: C.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- An unchanged file is never read while the first list exists.
- Nothing goes over the line that headquarters already has.
- A restore of the whole server always moves the whole server.

## Open questions

- Can the restore use what the new machine already has, such as the operating system? The twin assumes that it doesn't.
- Dell puts PowerProtect Data Manager first today. Is Avamar still offered to new customers? No end date was found.
- Do the two lists survive a change of the disk if they lie somewhere else?
