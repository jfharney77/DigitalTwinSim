# OneFS SmartFlash: remembers what the memory has just forgotten, so on its first day it knows nothing

- **Twin:** [`DellOneFSSmartFlash/`](../DellOneFSSmartFlash/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleH710` has flash for this in its nodes and says that it isn't in its figures. The spec for `DellME5AutoTiering` moves the data itself to faster disks. Here nothing is moved, and a second memory lives on what the first throws away.

## The idea

A storage node has a memory, and what lies in it is there at once. It is small. When something new comes, something old must go, and until now it was simply gone and had to be fetched from the disk the next time. SmartFlash puts a basket under the edge of the table. What falls off the table lands on flash, which is a little slower than memory and very much faster than a disk. That is all, and it has three odd consequences. The basket is empty when it is new. Whoever has just bought it and measures at once will find that nothing has got faster. Then, it looks at what falls in. A film that is read from beginning to end isn't kept, since a disk is good at that anyway. And when the node restarts, the table is bare, but the basket is still full. So it is of no use on the first day, and of the most use on the morning after a restart.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It is filled only with blocks that age out of the memory (Dell calls that L2, and the flash L3) | read in Dell's paper on SmartFlash, summarised ([paper](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf)) |
| A filter decides what is kept. Notes about files come before the files themselves, and scattered reads are always kept | read in the same paper |
| 16 or more blocks in a row, which is 128 KB, aren't kept. A stream is read directly from the disks | read in the same paper |
| About 100 µs from memory, 200 µs from the flash, 1 to 10 ms from a disk | read in the same paper |
| It stays warm over a restart. But what was in memory at that moment isn't saved into it | read in the same paper |
| If one of its flash drives fails, nothing has to be rebuilt. It only has to fill again | read in the same paper |
| Memory and flash together should hold at least one and a half times what is in daily use | read from Dell, summarised ([article 000321641](https://www.dell.com/support/kbdoc/en-bg/000321641/powerscale-understanding-l3-cache-and-metadata-strategies)) |
| It is on by default for a new pool with flash | in the notes of `DellPowerScaleH710`, from Dell's SmartPools paper |
| If it is switched on later, whatever lies on the flash must first be moved off it. On archive nodes it can keep the notes about files only | read in article 000321641 |
| A walk through all files fills it too, and if it is small, that pushes out what people need | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Isilon/Enabling-L3-Cache-and-populating-it/m-p/7073824)) |
| 100 scattered reads, 20 of them from memory. A disk takes 5 ms | illustrative |

**Added up:** With 20 from memory and 80 from the disk, a read takes 4.02 ms on average. With 20, 60 and 20 it is 1.14 ms, about three and a half times as fast. The disks still make up 1.00 of the 1.14.

## The picture

No address of a picture was seen. Use a drawing of a small table with a basket under its edge. Do not copy anything.

## The map

In the middle stands a small table with papers on it. That is the memory. **Under its edge hangs a large basket. Whenever a new sheet is laid on the table, the oldest slides over the edge and falls in.** Far behind, down a long corridor, is the archive with the disks. **When somebody asks for a sheet, a clerk looks on the table, then in the basket, and only then goes down the corridor.** At the basket stands a small sieve. **A whole ring binder that comes sliding along is turned away and goes back to the archive.** **On the first day the basket is empty and the clerk walks as he always did.** At the side hangs a switch, "restart". If it is pressed, the table is swept clean, and the basket stays as it is. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `basket`. **Ledger:** 100 reads: from memory, from the flash, from a disk. The total is 100 on every step.

| Step | What happens | Memory / flash / disk | Average wait |
|---|---|---|---|
| 1 | A node without it | 20 / 0 / 80 | 4.02 ms |
| 2 | It is switched on, first hour | 20 / 0 / 80 | 4.02 ms |
| 3 | After some days of ordinary work | 20 / 60 / 20 | 1.14 ms |
| 4 | Someone copies films, in long rows | 0 / 0 / 100 | not counted, the disks read ahead |
| 5 | The node has just restarted | 0 / 60 / 40 | 2.12 ms |

Step 2 makes the claim: it is paid for, fitted and switched on, and nothing is different. Step 5 shows what one has bought, for without it there would be 100 trips to the disk. Step 4 is no fault. Whoever has only films has paid for a basket that stays empty.

## Components, builds and tour

- **Categories:** table, basket, sieve, clerk, corridor, disk, stream, restart.
- **Builds:** No basket. A large basket. One that is too small, on the night of the big file walk.
- **Signature step:** `empty-on-the-first-day`
- **Question:** The flash went in this morning. At noon someone measures and finds no difference. What do you say? A: it is broken. B: it is too small. C: ask again in a few days. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Nothing reaches the flash that wasn't in memory before.
- A row of 16 blocks or more never lands in the basket.
- A restart empties the table and not the basket.

## Open questions

- How long does it take until it is warm? It depends on the work, and no figure was read. "Some days" in step 3 is an assumption.
- All the shares are assumed. The three times are Dell's, and the twin should let the visitor move the shares and see that the disk column rules everything.
- On nodes with flash only there is nothing to win. Whether OneFS offers the setting there wasn't read.
