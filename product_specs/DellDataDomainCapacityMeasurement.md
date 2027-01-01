# Data Domain physical capacity measurement: gives each department a true bill, and the bills don't add up to the disk

- **Twin:** `DellDataDomainCapacityMeasurement` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellDataDomainCloudTier` moves 60 TB away and gets 15 back. The spec for `DellDataDomainFastcopy` makes copies that take no space. `PhysicsDataDomain` works out how much is stored once. This one asks who should pay for what is stored once and used twice.

## The idea

Two departments put their backups in the same store, and the store keeps every piece only once. That is its whole point. At the end of the year somebody wants to know how much room each department takes, so that the cost can be shared out. The store can measure that. It walks through all the files of the first department, counts every piece they need, and says three terabytes. Then it does the same for the second and says four. Both are right. Each would really need that much if it were alone. But the two bills together say seven, and the disk holds four. Three of them are the same three, looked at twice. And the bill misleads in a second way. If the first department deletes everything, it takes away a bill of three terabytes and not one byte comes free, because the other still needs them all.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The measurement walks through the files it is given and counts each different piece once. It shows the use at the moment it runs, where older figures were fixed when the data came in | read from Dell, summarised ([article 000058798](https://www.dell.com/support/kbdoc/en-us/000058798/physical-capacity-measurement-reporting-pcm-pcr-frequently-asked-questions?lang=en)) |
| Dell's own example: three files of 1 GB in one place, copied to a second, and one new file there. Measured singly the two show 3.2 and 4.2 GB, and measured together 4.2 | read in the same article |
| "This gives 7.4 GB, which is clearly not correct." | quoted from the same article |
| Added results could come to more than the whole system can hold | read in the same article |
| The cure is one measurement over both, for which the places are named together in one set | read in the same article |
| Data that is dead, or held only by a snapshot, isn't counted | read in the same article |
| Terabytes in place of Dell's gigabytes, and round numbers without the small extra | illustrative |
| The first department deletes everything and nothing comes free | inferred from the way the store works |

**Added up:** the first needs 3 TB and the second 4, and 3 of those are shared. So 3 + 4 = 7, 7 less the 3 counted twice is 4, and 4 is what the disk holds. In Dell's figures it is 3.2 + 4.2 = 7.4, against 4.2 measured together.

## The picture

No address of a picture was seen. Use a drawing of a shelf with four books and two reading lists. Do not copy anything.

## The map

A store room with a single shelf, and on it four large books. **Two readers stand before it, each with a list: the first needs books one, two and three, and the second needs all four.** Each list is complete and correct. At a desk sits a bookkeeper with a stamp. **When a list is worked through, each book on it gets a stamp on its back, and three of the books get two.** The bills lie on the desk side by side, and below them is a sum that is larger than the shelf. In a drawer lies a third form, which has room for both lists at once. **Worked through with that form, each book gets one stamp, and the sum is the shelf.** At the side is a door to the scrap paper, and it stays shut until no list names a book any more. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-lists-one-shelf`. **Ledger:** the 4 TB on the disk: not counted, counted once, counted twice. The total is 4 on every step.

| Step | What happens | Not / once / twice | Sum of the bills |
|---|---|---|---|
| 1 | Both departments have saved, and nobody has measured | 4 / 0 / 0 | none |
| 2 | The first is measured by itself: 3 TB | 1 / 3 / 0 | 3 TB |
| 3 | The second is measured by itself: 4 TB | 0 / 1 / 3 | 7 TB |
| 4 | One measurement over both | 0 / 4 / 0 | 4 TB |
| 5 | The first deletes everything it has, the store is cleaned, and the rest is measured | 0 / 4 / 0 | 4 TB |

Step 3 makes the claim: nothing was measured wrongly, and the sum is still nearly twice the disk. The mistake is the plus sign. Step 5 shows the other side of it. A bill of 3 TB has gone, and the disk is exactly as full as before. Step 4 has its price. The true total says nothing about who should pay how much, and no measurement can, because for a shared piece there is no true owner. The company has to agree on a rule, such as half each. It also takes a job of its own that reads through every file, for every set that somebody wants to know about.

## Components, builds and tour

- **Categories:** shelf, book, reader, list, stamp, bill, desk, scrap door.
- **Builds:** Two departments with nothing in common. Two with three parts in common. Two with everything in common. Four departments.
- **Signature step:** `both-bills-are-right-the-sum-is-not`
- **Question:** Measured singly, two departments use 3 and 4 TB. The disk holds 4 TB. What happened? A: one measurement is wrong. B: three terabytes belong to both and were counted twice. C: the disk is overfull. Answer: B.

## Tests that only this twin has

- The three figures add to 4 on every step.
- The sum of the bills is the part counted once plus twice the part counted twice.
- With nothing in common, the bills add up to the disk.
- Deleting a department frees only what no other list names.

## Open questions

- How long does such a measurement take on a large store, and does it slow the backups down? The article was read for the counting and not for the time.
- Does the management program for several stores add such bills up by itself? If so, a company may have met the wrong sum without knowing.
- In step 5 the space only counts as free after cleaning. The trace puts both into one step, and a longer version could part them.
- Dell's single results are a fifth of a gigabyte above the round figure. That is probably the store's own bookkeeping, and the article doesn't say so.
