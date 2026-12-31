# Data Domain fastcopy: makes a second copy of forty terabytes in moments, and it is the same forty terabytes

- **Twin:** `DellDataDomainFastcopy` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `PhysicsDataDomain` works out how much deduplication saves. The spec for `DellPowerScaleSnapshotIQ` keeps what is deleted. The spec for `DellDataDomainInstantAccess` starts machines out of the backup. This one is about a copy that has everything a copy has, except that it isn't one if something breaks.

## The idea

Somebody wants to try something out with last night's backup, and nothing may happen to the original. So it is copied. Forty terabytes would take hours, one would think, and need forty terabytes of room. With fastcopy it takes moments and hardly any room at all. The appliance doesn't copy the data. It copies the list of where they lie, and now two lists point to the same blocks. That is a fine thing for trying something out. If the copy is changed, only the changes are written, and the original stays as it was. But it looks so much like a second copy that people take it for one. If a block goes bad, it is bad in both. If the appliance burns, both burn. And whoever clears out the original to make room gets none, because the other list still points there. It protects against people, not against disks.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Fastcopy clones files to another place in the same appliance. It handles only the information about them, and "no physical backup data is read from or written to disk" | read from Dell, summarised ([article 000022663](https://www.dell.com/support/kbdoc/en-do/000022663/data-domain-spiegazione-dei-comandi-filesys-fastcopy-force-e-filesys-fastcopy-update-disponibili-su-data-domain-restorer-ddr?lang=en)) |
| The copies refer to the same data as the originals. The figures for compression can look too good afterwards | read in the same article |
| If something is already at the destination, it is removed and replaced. The appliance asks first and makes a snapshot, in the example one that lasts an hour | read in the same article |
| With `force` it doesn't ask and makes no snapshot. Then what was there can't be got back | read in the same article |
| With `update` the rest stays, but a file with the same name is overwritten without a word. The two can't be used together | read in the same article |
| It is also the way to bring files back from a snapshot, singly or by the directory | read from Dell, summarised ([article 000060023](https://www.dell.com/support/kbdoc/en-ae/000060023/how-to-restore-deleted-files-from-a-file-system-mtree-snapshot-on-a-data-domain-restorer-ddr)) |
| That a damaged block hits both, and that deleting one frees nothing | inferred from their sharing the data |
| Room is only free again after cleaning | from memory. Another twin, `DellPowerProtect`, shows the cleaning |
| An appliance of 100 TB with one backup of 40 TB | illustrative |

**Added up:** The original has 40 TB, the copy has 40, and together the names stand for 80. On the disks are 40. If 5 TB are changed in the copy, 45 are on the disks: 35 that both use, 5 that only the original uses and 5 that only the copy uses.

## The picture

No address of a picture was seen. Use a drawing of a library with one set of shelves and two catalogues. Do not copy anything.

## The map

A library is drawn with one long shelf. **At the entrance stands a cabinet with cards, and a thread runs from each card to a book.** Beside it stands an empty cabinet. **When the button is pressed, the cards are copied in a moment, and from the second cabinet threads run too, to the same books.** No book has moved. **If somebody changes a page through the second cabinet, a new book appears on the shelf, and one thread is moved to it.** Over the door is a sign with the number of books, counted by cards. **Below it, in small print, is the number counted on the shelf.** When a book gets wet, a card in both cabinets turns red. At the other end of the town stands a second library, and no thread leads there. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-lists-one-shelf`. **Ledger:** the 100 TB of the appliance: used by one name, used by two names, free. The total is 100 on every step.

| Step | What happens | One name / two names / free | What the names add up to |
|---|---|---|---|
| 1 | Last night's backup is there | 40 / 0 / 60 | 40 TB |
| 2 | It is copied with fastcopy | 0 / 40 / 60 | 80 TB |
| 3 | The testers change 5 TB in the copy | 10 / 35 / 55 | 80 TB |
| 4 | Somebody deletes the original to make room, and the appliance has been cleaned | 40 / 0 / 60 | 40 TB |
| 5 | Step 2 again, and then a block goes bad on the disk | 0 / 40 / 60 | 80 TB, and a hole in both |

Step 2 makes the claim: the names have doubled and the free room is the same. In step 4 forty terabytes are deleted, and only 5 come back. Step 5 is the cost of taking it for a backup. The sign over the door still says 80, and there is no whole copy left to go to.

## Components, builds and tour

- **Categories:** shelf, book, card, cabinet, thread, sign, small print, second library.
- **Builds:** A test with last night's data. A file brought back from a snapshot. A script with `force` and a wrong name.
- **Signature step:** `eighty-by-the-cards-forty-on-the-shelf`
- **Question:** You copy 40 TB with fastcopy on the same appliance. How many good copies do you have if a disk block is lost? A: two. B: one. C: perhaps none. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- A fastcopy never changes "free".
- Whatever is changed in the copy, the original reads as before.
- No thread leads to the second library.

## Open questions

- Dell writes that this handles only information about files, but not how long it takes for 40 TB or for millions of small files. "Moments" is assumed.
- How well does the appliance itself guard against a bad block? It has RAID and checks what it reads, so step 5 should be rare. The twin must say so, and Dell's own words on it should be read.
- Can the copy really be written to as in step 3, or does that take another feature? This wasn't read and changes the third step.
