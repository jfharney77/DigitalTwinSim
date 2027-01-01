# DellPowerStore500T

A twin of PowerStore 500T. Its one idea: **The smallest PowerStore gives all 25 front slots to data: it keeps the newest writes in memory guarded by a battery, where its larger sisters spend four slots on special drives.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerStore500T.md`](../product_specs/DellPowerStore500T.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerStore500T        # backend :8330, frontend :5503
```

Trace endpoint: `GET /api/slots` (8 steps, the last 6 of them the act, `slots`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `all-twenty-five` (`#tour/all-twenty-five`); the beat before it, `the-same-twelve`, carries the question.

## The act

The 25 front slots of the array in question, in slots. The rows add to the last column on every step.

| Step | Label | With a data drive | Reserved for new writes | Empty | Slots at the front |
|---|---|---|---|---|---|
| 2 | The 1200T with its first 12 drives | 12 | 4 | 9 | 25 |
| 3 | The 1200T filled up | 21 | 4 | 0 | 25 |
| 4 | The 500T with the same 12 drives | 12 | 0 | 13 | 25 |
| 5 | The 500T filled up | 25 | 0 | 0 | 25 |
| 6 | The power fails | 25 | 0 | 0 | 25 |
| 7 | More speed is needed | 25 | 0 | 0 | 25 |

Under the map the reader sets "Array" (2 choices) and "Data drives" (9 choices) and "Size of each" (4 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On the models 1000 to 9200, "Slots 21 through 24 are reserved for NVMe NVRAM drives". On the 500, slots 0 through 24 take data drives. [Dell PowerStore: Introduction to the Platform, H18149, May 2024](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf), read 2026-12-30.
- The 1200T has two of these write-cache drives, in slots 23 and 24. The larger models have four. All of them keep four slots for the purpose. [Dell PowerStore: Introduction to the Platform, H18149, May 2024](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf), read 2026-12-30.
- The 500 keeps new writes in memory, and they are "mirrored to the peer node before the host is acknowledged". [Dell PowerStore: Introduction to the Platform, H18149, May 2024](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf), read 2026-12-30.
- When the power fails, a battery in each node keeps it running long enough to save the newest writes to a 240 GB module inside. The node then switches off. [Dell PowerStore: Introduction to Gen 1 and Gen 2 Platforms](https://www.dell.com/en-us/infohub/articles/dell-powerstore-introduction-to-gen-1-gen-2-platforms), read 2026-12-30.
- The 500 is a "dual-node, single-socket" machine, with one processor in each of its two nodes. [Dell PowerStore: Introduction to Gen 1 and Gen 2 Platforms](https://www.dell.com/en-us/infohub/articles/dell-powerstore-introduction-to-gen-1-gen-2-platforms), read 2026-12-30.
- The larger models have two processors in each node. [Dell PowerStore: Introduction to the Platform, H18149, May 2024](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf), read 2026-12-29.
- The same battery steps in when both nodes report that they are too hot. [Dell PowerStore: Persistent Data Availability](https://www.dell.com/en-us/infohub/articles/dell-powerstore-persistent-data-availability-2), read 2026-12-30.
- Models that can be given bigger nodes with the drives in place: 1200T to 3200T, 3200T to 5200T, 5200T to 9200T, and the older ones to their successors. The 500 is not in the list. The paper doesn't say that it is impossible. [Dell PowerStore: Introduction to the Platform, H18149, May 2024](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf), read 2026-12-30.
- The 500T takes up to 97 drives with three extra shelves of 24, in sizes from 1.92 to 15.36 TB, and up to 388 drives in a group of arrays. The page is up and names no end of sale. [Dell, PowerStore 500T product page](https://www.dell.com/en-us/shop/ipovw/powerstore-500t), read 2026-12-30.
- Up to four arrays can work as one group, and data can be moved from one to another while servers use it. A 500T can join only if it has an extra card with Ethernet sockets. [Dell PowerStore: Clustering and High Availability](https://www.dell.com/en-us/infohub/articles/dell-powerstore-clustering-and-high-availability), read 2026-12-31.

**Worked out from those**

- 25 slots less 4 are 21, so 16% of the front is reserved. With drives of 15.36 TB, 25 slots are 384 TB and 21 are 322.56 TB, before anything is taken off for protection. With three shelves of 24 it is 97 drives against 93.

**Chosen for this example**

- The first order of 12 drives, the years in the story, and the two customers. How long the battery lasts and how much lies in memory was not found.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added in which the power fails, because the battery is what pays for the four extra slots. The spec has it only in its facts.
- Dell's papers that could be read don't say how new writes are kept while one node is away for repair, so the twin leaves that open.
- The spec's list of upgrades is from a paper of May 2024. A newer edition lists one more, 3200Q to 5200Q, and still none for the 500.
- The spec names a second array in the same group as the way to grow. Dell's paper allows it, and only for a 500T that has an extra Ethernet card, so the options say so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- 25 slots on every step
- the steps say what the spec says
- the 500t never reserves a slot and the 1200t always does
- the 1200t fills only two of its four reserved slots
- a write lies in both memories
- terabytes are drives times the biggest size
- 97 drives against 93

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
