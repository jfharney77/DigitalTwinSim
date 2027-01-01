# PowerEdge 512e drives: say that their pages are small although they are eight times as large, and pay for it with every note that is out of line

- **Twin:** `DellSector512e` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `PhysicsME5` counts the extra reads and writes that RAID needs for every small write. The spec for `DellPERCS160` has no cache in which small writes could wait. This one is about a single drive that has to do extra work long before RAID comes into it.

## The idea

For decades a disk was a book with pages of 512 bytes, and all programs were written for that. Then the makers began to print pages of 4,096 bytes, because more fits on a disk that way. The old programs wouldn't have understood it. So the drive tells a small lie. It says its pages have 512 bytes, and does the converting by itself. That is what the e in 512e stands for. When reading, nobody notices. But if someone wants to write one small page, the drive can't do that. It has to read the large one, change an eighth of it, and write all of it back. And even he who always writes large pages isn't safe. If his pages begin one small page too late, each of them lies across two large ones, and every write becomes two reads and two writes. The remedy costs nothing and has to come on the first day. The partition must begin at a place that can be divided by eight.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 512e means sectors of 512 bytes to the outside and 4,096 inside. With 4Kn it is 4,096 in both places | read from Dell, summarised ([article 000467282](https://www.dell.com/support/kbdoc/en-us/000467282/)) |
| Eight small sectors lie in one large one. Partitions that don't start at the edge cause a cycle of reading, changing and writing. With aligned ones there is no penalty | read in a copy of a Dell paper, summarised ([512e and 4Kn disk formats, page 8](https://www.manualowl.com/m/Dell/PowerEdge-R930/Manual/453783?page=8)) |
| Badly placed random writes can cost about half the speed | read in a copy of a Dell FAQ of 2014, summarised ([4K sector FAQ, page 4](https://www.manualowl.com/m/Dell/PowerEdge-R530/Manual/441892?page=4)) |
| If the power goes during such a cycle, neighbouring small sectors can be damaged on simple drives. Drives for servers have a safe store against it | read in the same FAQ |
| Newer operating systems know about it and place things right | read in the same FAQ |
| 512 and 512e may be mixed in one virtual disk, and 4Kn may not be mixed with them | read in Dell's forum, summarised, an answer by Dell ([thread](https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Mixing-512e-and-4kn-drives-in-R730/td-p/7394491)) |
| PERC 12 and later present every virtual disk as 4Kn, whatever the drives are | read in article 000467282 |
| One can start from a 4Kn disk only in UEFI mode | read from Dell, summarised ([article 000146908](https://www.dell.com/support/kbdoc/en-us/000146908/why-4k-drive-recommended-for-os-installation)) |
| 100 movements a second for one hard disk | illustrative |

**Added up:** A write of 4,096 bytes in the right place is one movement. If it lies across two large sectors, both must be read and both written. Reading them is one movement and writing them another, so there are two, and the speed is halved. That fits Dell's figure.

## The picture

No address of a picture was seen. Use a drawing of a book with large pages and dotted lines. Do not copy anything.

## The map

A large open book lies on a desk. **Each page is one block, and seven dotted lines divide it into eight strips.** Before the desk stands a customer who knows only strips. **Between them sits a clerk who nods to every order for a strip.** If somebody wants to read, he holds a mask over the page. **If somebody wants to write one strip, he copies the whole page, changes the strip, and lays the page in anew.** On the right a second customer comes with whole pages. **His first page was begun one strip too low, and since then everything he brings lies across the fold.** Over the desk hangs a counter for the movements in this second. At the front of the book is a bookmark for the beginning. **It can only be set while the book is empty.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `across-the-fold`. **Ledger:** 100 movements that a hard disk can make in a second: for what was ordered, only because of the conversion, idle. The total is 100 on every step.

| Step | What happens | Ordered / conversion / idle | Orders finished in this second |
|---|---|---|---|
| 1 | Quiet. 30 orders of 4,096 bytes, in the right place | 30 / 0 / 70 | 30 |
| 2 | Busy, all in the right place | 100 / 0 / 0 | 100 |
| 3 | Just as busy, but the partition begins one strip too low | 50 / 50 / 0 | 50 |
| 4 | Aligned, but an old program writes strips of 512 bytes, each on another page | 50 / 50 / 0 | 50 |
| 5 | Quiet again, and still out of line | 30 / 30 / 40 | 30 |

Step 3 makes the claim: the same drive, the same orders and half as many finished, because of a beginning that is 512 bytes out. Step 5 is why hardly anybody finds it. As long as it is quiet, everything is finished in time, and nothing says that the disk is working twice. The cost of the remedy is that it comes too late for a disk that is already full. It has to be copied away and set up anew.

## Components, builds and tour

- **Categories:** book, page, strip, clerk, mask, bookmark, counter, safe store.
- **Builds:** An aligned disk. One moved over from an old server. A 4Kn disk with a program that knows only strips.
- **Signature step:** `one-strip-too-low`
- **Question:** A 512e disk writes half as fast as its twin in the next server. Both are healthy. What do you look at? A: where the partition begins. B: the colour of the cable. C: the temperature. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Reading never causes conversion.
- With orders of 4,096 bytes and a beginning divisible by eight, conversion is 0.
- Moving the bookmark in a full book isn't possible in the twin.

## Open questions

- The papers read are copies from about 2014. Dell's originals couldn't be opened. The principle hasn't changed, but how much a drive of today hides with its cache should be read.
- What does a solid-state drive do that calls itself 512e? It has no movements to count, and the twin needs another unit for it.
- How do four of the eight possible beginnings behave that lie between? They should all cost the same, but this is inferred.
