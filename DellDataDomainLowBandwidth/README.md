# DellDataDomainLowBandwidth

A twin of Data Domain low-bandwidth optimization. Its one idea: **A setting for a very thin line between two backup stores: it finds a stored page that is nearly the same and sends only what changed, which halves the load on a thin line and costs time on a fast one.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainLowBandwidth.md`](../product_specs/DellDataDomainLowBandwidth.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainLowBandwidth        # backend :8393, frontend :5566
```

Trace endpoint: `GET /api/only-the-word` (7 steps, the last 5 of them the act, `only-the-word`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `send-only-the-word` (`#tour/send-only-the-word`); the beat before it, `only-what-is-new`, carries the question.

## The act

What becomes of tonight's backup, in GB. The rows add to the last column on every step.

| Step | Label | There already | Saved by comparing | Sent over the line | Tonight's backup |
|---|---|---|---|---|---|
| 2 | The very first copy | 0 | 0 | 1,000 | 1,000 |
| 3 | The next night, only what is new | 950 | 0 | 50 | 1,000 |
| 4 | The second clerk joins in | 950 | 25 | 25 | 1,000 |
| 5 | The branch gets a faster line | 950 | 25 | 25 | 1,000 |
| 6 | The second clerk goes home | 950 | 0 | 50 | 1,000 |

Under the map the reader sets "The line" (7 choices) and "There already" (4 choices) and "Smaller by comparing" (4 choices). The page looks up one of 112 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- It helps on lines with less than 6 Mb/s. Above that "it is unlikely that any gain in virtual throughput is realized". Dell also asks for data of which less than 96% is there already, and for two machines with work to spare. [Dell support, Data Domain best practices for directory and pool replication](https://www.dell.com/support/kbdoc/en-us/000012092/76082-best-practices-for-directory-and-pool-replication), read 2026-12-30.
- The dial, called Low-bw-optim, "should average 2.00 or more" over several weeks. If it doesn't, or if the line isn't used fully, the function should be turned off. [Dell support, Data Domain best practices for directory and pool replication](https://www.dell.com/support/kbdoc/en-us/000012092/76082-best-practices-for-directory-and-pool-replication), read 2026-12-30.
- It works with today's kind of copying, called MTree replication, on all Data Domain systems, and is set for each copy. On a normal or fast line it can make the copy slower. The article is from 27 March 2026 and gives no limit in Mb/s. [Dell support, How to use low-bandwidth optimization with MTree replication](https://www.dell.com/support/kbdoc/en-lv/000010913/79994-mtree-replication-support-of-low-bandwidth-optimization), read 2026-12-30.
- The older kind for which the 6 Mb/s were written, directory replication, isn't supported from version 7.7.1 on. [Dell support, Data Domain replication version compatibility matrix](https://www.dell.com/support/kbdoc/en-us/000228084/replication?lang=en), read 2026-12-30.
- An answer in Dell's forum describes a way round a first copy over a thin line: copy to a second machine on the spot, carry that machine to the other place, and go on from there. [Dell Community, DD Replication over WAN, initial synchronization](https://www.dell.com/community/Data-Domain/DD-Replication-over-WAN-How-to-make-initial-synchronization/td-p/7036013), read 2026-12-31.

**Read elsewhere**

- The engineers who built it write that the machines give each piece a short sketch, look for a stored piece with the same sketch and send the difference. Reading those old pieces is what costs the time. They advise it up to 6.3 Mb/s. Half of their customers got a further factor of more than 2. [Shilane and others, EMC, WAN optimized replication of backup datasets, FAST 2012](https://www.cs.princeton.edu/courses/archive/spring13/cos598C/shilane.pdf), read 2026-12-30.
- 5 Mb/s, the thin line of this story, is what Netflix asks for to show one film at home in 1080p. [Netflix-recommended internet speeds](https://help.netflix.com/en/node/306), read 2026-12-31.

**Worked out from those**

- 5% of 1,000 GB are 50. At 5 Mb/s that takes 22.2 hours, and 25 GB take 11.1. At 100 Mb/s 50 GB take 1.1 hours. Machines that manage 10 Mb/s while comparing need 5.6 hours for the 25 GB, five times as long.

**Chosen for this example**

- The backup of 1,000 GB with 95% already there, the lines of 5 and 100 Mb/s, and a night of 12 hours. That the machines send 10 Mb/s while they compare is an assumption. With it comparing would pay up to 20 Mb/s, and Dell puts the end at 6, so the assumption is kind to it.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question asks what can still be left out of 50 new GB, because the signature stop answers it. The spec's question about the faster line is answered on the last two stops.
- The way the similar piece is found was from memory in the spec. The builders' paper of 2012 says it, and gives 6.3 Mb/s as their own limit, so the limit is from that time.
- Directory replication, for which Dell's article gives the 6 Mb/s, is no longer supported from DD OS 7.7.1 on. The function lives on with MTree replication, and the facts say so.
- Still open: how fast a present machine compares. The 10 Mb/s are assumed, and the panel says where its answer differs from Dell's advice.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the backup is the total on every step
- the hours of the story
- comparing never sends more
- the time is the longer of two
- it helps on the thin line and hurts on the fast one
- below two the advice is always to turn it off
- the pile is drawn to scale

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
