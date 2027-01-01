# PERC capacity expansion: adds a disk to an array that is in use, and has to move everything on it to do so

- **Twin:** [`DellPERCCapacityExpansion/`](../DellPERCCapacityExpansion/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsME5` rebuilds a disk that died, and `DellPERC13` protects a write with the card's memory. The spec for `DellPERCPatrolRead` reads everything once a week. Here nothing is broken, and everything is rewritten.

## The idea

The array is full, and there is an empty slot in the server. Put in a disk, press a button, and there is more room. That is true, and it happens without turning anything off. But a disk isn't a bucket that is put next to the others. In an array every piece of data is spread over all the disks, together with a sum that can replace any one of them. If there are four disks in place of three, every piece has to be laid out anew. So the card starts at the beginning, takes up what is there, and puts it down again over four disks, until it has gone through all of it. People go on working in the meantime. It is slower, and not only because the disks are busy. The card also stops using its fast memory for writing, so as not to lose track. Somebody in Dell's forum waited six hours for three small disks. With today's sizes that is days. And at the end there is one more surprise. The array has grown, and Windows still shows the old size.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Adding disks to an array without making it anew is possible, and so is changing its kind, for instance from RAID 5 to RAID 6 | read from Dell, summarised ([article 000116592](https://www.dell.com/support/kbdoc/000116592/how-reconfigure-a-virtual-disk-or-add-additional-hard-drives)) |
| Until it is finished, the card writes straight to the disks and doesn't use its memory for it. It is slower, and Dell advises doing it in a quiet time | read in the same article |
| It isn't possible with RAID 50 and 60, or when two arrays share the same disks | read in the same article |
| It doesn't destroy anything, but Dell asks for a tested backup first | read in the same article |
| One user needed about 6 hours to go from three to four disks of 300 GB | read in [Dell's forum](https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Add-a-disk-in-a-raid-5/td-p/4705241), summarised |
| Dell's moderator advises against restarting the server until it is done. The article says that one may start the operating system while it runs | read in the same places. The two don't quite agree |
| Afterwards the volume has to be extended in Windows as well | read in the forum |
| Three disks of 4 TB in RAID 5, full to the last byte, and a fourth | illustrative |

**Added up:** Four disks of 4 TB are 16 TB. With three in use, 8 are for files and 4 for protection. With four, 12 are for files and still only 4 for protection. The user in the forum moved 600 GB in 6 hours. At that speed 8,000 GB take 80 hours, or more than three days.

## The picture

No address of a picture was seen. Use a drawing of four bookshelves and a person carrying books. Do not copy anything.

## The map

Three disks stand side by side, filled with coloured stripes that run across all three. Beside them is a fourth, empty. **A line moves slowly down over all four. Above the line the stripes run across four disks, and below it still across three.** A counter shows how much has been carried. **Above the disks is the card, and its memory, a small bright field, is switched off for writing while the line is moving.** People at desks send in papers, and the papers wait longer than usual. **At the right a window shows what Windows sees, and this figure doesn't change, even when the line has arrived.** Only a click on it makes the bar longer. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `carry-everything`. **Ledger:** 16 TB of disk: files, protection for them, free, out of reach. The total is 16 on every step.

| Step | What happens | Files / protection / free / out of reach (TB) | Fast memory for writing |
|---|---|---|---|
| 1 | Three full disks and an empty one | 8 / 4 / 0 / 4 | in use |
| 2 | The work begins, and nothing has been carried yet | 8 / 4 / 0 / 4 | off |
| 3 | Half of it is done | 8 / 3.33 / 0 / 4.67 | off |
| 4 | All of it is done, and Windows still sees 8 TB | 8 / 4 / 0 / 4 | in use |
| 5 | The volume is extended | 8 / 4 / 4 / 0 | in use |

Step 5 makes the claim: a whole disk's worth of room was won, and it cost no extra protection. Steps 2 and 3 are the cost. For days everything written is slow, and for all that time nobody has a byte more.

## Components, builds and tour

- **Categories:** array, stripe, sum for protection, new disk, line of progress, fast memory, volume in Windows, backup.
- **Builds:** RAID 5 from three to four disks. RAID 5 to RAID 6 with one more disk, where the room stays the same and the safety grows. RAID 60, where it isn't possible.
- **Signature step:** `every-stripe-is-carried`
- **Question:** You added a disk to an array of three, and the card says that it is done. Windows still shows the old size. What went wrong? A: the disk is faulty. B: nothing, the volume has to be extended too. C: it takes a day until it shows. Answer: B.

## Tests that only this twin has

- The four figures add to 16 on every step.
- The files never get less, at whatever point one looks.
- As long as the line is moving, the fast memory isn't used for writing.
- For RAID 50 and 60, and for two arrays on the same disks, the work never begins.

## Open questions

- How long does it take with present disks and a present card? The only time that was read is from one user with small disks, and the three days are worked out from it.
- What happens if a disk dies while the line is halfway? The article speaks of risk in general and asks for a backup.
- In step 3 the protection is counted for the files alone. A real card also lays out the empty part, and the twin should say how it counts.
