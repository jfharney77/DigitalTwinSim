# DellOneFSSmartFlash

A twin of OneFS SmartFlash. Its one idea: **Flash in a storage node that catches what its memory has just dropped: on its first day it is empty and nothing is faster, after some days repeated reading is, and it outlives a restart that empties the memory.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSSmartFlash.md`](../product_specs/DellOneFSSmartFlash.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSSmartFlash        # backend :8418, frontend :5591
```

Trace endpoint: `GET /api/basket` (7 steps, the last 5 of them the act, `basket`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `empty-on-the-first-day` (`#tour/empty-on-the-first-day`); the beat before it, `before`, carries the question.

## The act

Where 100 reads found their answer, in reads. The rows add to the last column on every step.

| Step | Label | In memory | On the flash | On a disk | Reads asked for |
|---|---|---|---|---|---|
| 2 | A node without it | 20 | 0 | 80 | 100 |
| 3 | Switched on, and empty | 20 | 0 | 80 | 100 |
| 4 | After some days of ordinary work | 20 | 60 | 20 | 100 |
| 5 | Somebody copies films | 0 | 0 | 100 | 100 |
| 6 | The node has just restarted | 0 | 60 | 40 | 100 |

Under the map the reader sets "The basket" (5 choices) and "What people ask for" (4 choices) and "The machine" (2 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- SmartFlash is a cache on flash drives inside a storage node. A cache keeps copies of what was read, so that it needn't be fetched again. It is filled from the node's memory: "Blocks evicted from L2 cache are candidates for inclusion in L3 cache". L2 is Dell's name for the memory here, and L3 for the flash. [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- What goes out of memory first is what has gone unused for longest. [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- A filter decides what is kept. Notes about files come before the files themselves. A block that was read all by itself is always kept. A short row is kept if it has been read at least twice. A row "of 16 or more blocks (128 KB)" isn't kept, since a disk is good at reading in a row. [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- A read takes about 100 microseconds from memory, about 200 from the flash and 1 to 10 milliseconds from a disk. [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- The flash "is highly durable and persists across node reboots". What was in memory at that moment isn't moved over: "there is no automatic flushing of L2 cache blocks to L3 cache". [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- If one of its drives dies, nothing has to be rebuilt, since the originals are on the disks. After the drive is replaced it takes "some time" to fill again. [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- "All-flash nodes do not need an L3 cache because all data and metadata blocks already reside on SSDs." [Dell paper h13249, OneFS SmartFlash](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf), read 2027-01-01.
- Memory and flash together should hold at least 150% of what is in daily use. On archive nodes the flash can keep notes about files only. If SmartFlash is turned on later, whatever already lies on the flash drives has to be moved to the disks first. The article was last changed on May 16, 2025. [Dell article 000321641, PowerScale: understanding L3 cache and metadata strategies](https://www.dell.com/support/kbdoc/en-bg/000321641/powerscale-understanding-l3-cache-and-metadata-strategies), read 2027-01-01.
- The other way to use the flash in a node is to keep the notes about files on it, which Dell calls metadata read acceleration. Dell advises it where mostly such notes are read, and SmartFlash where there are many scattered reads. [Dell article 000321641, PowerScale: understanding L3 cache and metadata strategies](https://www.dell.com/support/kbdoc/en-bg/000321641/powerscale-understanding-l3-cache-and-metadata-strategies), read 2027-01-01.
- A program that walks through all files fills it too. If it is small, that pushes out what people need. A customer wrote it. [Dell Community, Isilon, enabling L3 cache and populating it](https://www.dell.com/community/Isilon/Enabling-L3-Cache-and-populating-it/m-p/7073824), read 2026-12-30.

**Worked out from those**

- 20 reads from memory and 80 from a disk take 4.02 ms on average. With 20, 60 and 20 it is 1.14 ms, three and a half times as fast. The 20 from a disk still make 1.00 of the 1.14.

**Chosen for this example**

- 100 reads, 20 of them found in memory, 60 more asked for before, and a disk that takes 5 ms. How long the flash takes to fill depends on the work, and no page gives a figure, so "some days later" is an assumption. The two customers are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether OneFS offers this on nodes with flash only. Dell's paper settles it: such nodes don't need it, because everything lies on flash already. The twin says so.
- The first step with the flash counts the first 100 reads after it was switched on and not its first hour. In an hour a little would already have landed in it.
- How long it takes to warm up is still open. Dell's paper says that it takes some time. The panel lets the reader choose how full it is and not after how many days.
- What comes from a disk passes through the memory on its way to whoever asked. The map draws it like that, because it is how things get into the memory and later into the flash.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a hundred reads are the total on every step
- new it changes nothing
- the figures of the story
- nothing reaches the flash that was not in memory
- a long row never lands in the basket
- a restart empties the table and not the basket
- the disks make up most of every wait

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
