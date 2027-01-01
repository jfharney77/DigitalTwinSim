# DellPowerScalePA110

A twin of PowerScale PA110. Its one idea: **A box without drives that joins a storage cluster to answer from memory: it is quick with what somebody has asked for before, and only one more pair of hands with everything else.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScalePA110.md`](../product_specs/DellPowerScalePA110.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScalePA110        # backend :8289, frontend :5462
```

Trace endpoint: `GET /api/serve` (7 steps, the last 5 of them the act, `serve`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-underneath` (`#tour/nothing-underneath`); the beat before it, `the-new-box`, carries the question.

## The act

One second of requests, in requests. The rows add to the last column on every step.

| Step | Label | Answered from memory | Answered from drives | Still waiting | All that arrive in that second |
|---|---|---|---|---|---|
| 2 | Eight in the morning | 100 | 500 | 400 | 1,000 |
| 3 | The PA110 joins, with nothing in its memory | 100 | 600 | 300 | 1,000 |
| 4 | An hour later the shelf is full | 500 | 500 | 0 | 1,000 |
| 5 | At night every file is new | 0 | 600 | 400 | 1,000 |
| 6 | A full node for the night | 0 | 750 | 250 | 1,000 |

Under the map the reader sets "Requests for files opened before" (6 choices) and "What you add" (3 choices) and "Nodes with drives today" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The PA110 is one rack unit high, is "designed to tackle CPU bottlenecks" and is added one at a time. It follows the P100 and the B100 and adds network ports at the front. [Dell blog, Advancing the future of data centers with PowerScale innovations](https://www.dell.com/en-us/blog/futureproof-your-data-center-with-powerscale-innovations/), read 2026-12-30.
- Dell's support page carries the PA110 and gives no end of sale. [Dell support, PowerScale PA110](https://www.dell.com/support/product-details/en-us/product/powerscale-pa110/drivers), read 2026-12-30.
- The P100 before it has 20 cores and 384 or 768 GB of memory. It has no drives for data: all of it is fetched from the other nodes and kept in memory, and what was used longest ago goes first. [Dell InfoHub, PowerScale accelerator nodes: overview and general best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1), read 2026-12-30.
- It helps with reads that repeat, with one long stream, and with more ports at the front. Not on Dell's list for it: many people reading different files at once, and many writing at once. [Dell InfoHub, PowerScale accelerator nodes: overview and general best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1), read 2026-12-30.
- What it keeps in memory helps only people who are connected to this node. Dell doesn't advise it for larger clusters and suggests more storage nodes there. [Dell InfoHub, PowerScale accelerator nodes: overview and general best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1), read 2026-12-30.
- In Dell's own test, four F900 nodes and one P100 read a stream about 13% faster. [Dell InfoHub, PowerScale accelerator nodes: overview and general best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1), read 2026-12-30.
- Accelerator nodes "do not contain any local storage". A cluster can have up to 252 nodes. [Dell PowerScale accelerator nodes specification sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18936-ss-powerscale-accelerator-nodes.pdf), read 2026-12-30.

**Read elsewhere**

- A 2024 report on the same family names an accelerator node with Intel processors of the 4th generation and DDR5 memory, meant to replace the P100 and the B100. It gives no number of cores and no size of memory. [iThome, report on the 2024 PowerScale nodes](https://www.ithome.com.tw/review/168496), read 2026-12-30.

**Worked out from those**

- Four nodes at 150 are 600 requests a second, and five are 750. Of 1,000 requests in the morning 500 repeat, so 500 need drives, which is less than the 600 that four nodes can fetch.

**Chosen for this example**

- 1,000 requests a second. Each ordinary node manages 150 with its processor and 150 with its drives, and 25 repeats from its own memory. The PA110 manages 500 from memory. Dell gives no such figures, and its own measured gain is far smaller than this story's.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The PA110's own cores, memory and ports were looked for again and not found. Only the P100's are published where we could read them, so the page names the P100 beside every such figure.
- Dell's page advises against the older P100 in larger clusters. The spec doesn't mention it; it is in the facts, the options and the second customer.
- The spec's question was about a cluster where no request repeats. The question in the tour now asks what has to happen before the new node helps, because it stands directly before the step that answers it. The spec's question is answered by the two steps after that and by the panel.
- The ordinary nodes keep 100 of the morning's repeats in their own memory in the spec's first step. The model says 25 for each node, so that the panel can add nodes.
- Dell's InfoHub page, its sheet and its blog were served as stored copies, and the sheet is from 2022, before the PA110.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the five seconds are the specs and add to a thousand
- the room is the same before and after the pa110
- a first request is never answered from memory and drives keep their limit
- without repeats the pa110 changes nothing at four nodes
- the better box changes between a tenth and a quarter of repeats

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
