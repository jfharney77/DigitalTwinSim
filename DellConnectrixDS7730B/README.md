# DellConnectrixDS7730B

A twin of Connectrix DS-7730B. Its one idea: **A Fibre Channel switch that carries 128 links through 112 holes, because sixteen holes take an optic with two links in it: more fits on the same front, and one repair darkens both.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConnectrixDS7730B.md`](../product_specs/DellConnectrixDS7730B.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConnectrixDS7730B        # backend :8247, frontend :5420
```

Trace endpoint: `GET /api/fill` (9 steps, the last 6 of them the act, `fill`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `two-links-one-hole` (`#tour/two-links-one-hole`); the beat before it, `no-way-out`, carries the question.

## The act

What the 128 links are doing, in links. The rows add to the last column on every step.

| Step | Label | Carrying data | Not paid for yet | Paid for and dark | All links |
|---|---|---|---|---|---|
| 3 | As it comes | 48 | 80 | 0 | 128 |
| 4 | Every ordinary hole is full | 96 | 32 | 0 | 128 |
| 5 | Ordinary optics in the double holes | 112 | 0 | 16 | 128 |
| 6 | The double optics go in | 128 | 0 | 0 | 128 |
| 7 | One link fails, and two go dark | 126 | 0 | 2 | 128 |
| 8 | The same repair, wired badly | 126 | 0 | 2 | 128 |

Under the map the reader sets "Links paid for" (6 choices) and "In the double holes" (2 choices) and "Being changed now" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 2U with 96 ordinary ports and 16 double ones that give 32 more, 128 links of 64G in all. 48 are paid for at the start. Two lots of 24 and one of 32 can be added "in any order and combination". [Connectrix DS-7730B spec sheet (H18424)](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18424-connectrix-b-series-ds-7700b-ss.pdf), read 2026-12-30.
- 969 W with all 128 links at 64G, 364 W with no optics. Two supplies that back each other up, three fan units, and air in either direction. [Connectrix DS-7730B spec sheet (H18424)](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18424-connectrix-b-series-ds-7700b-ss.pdf), read 2026-12-30.
- Two rack units, 48 ports and up to 128, up to 64 Gb/s. [Dell, Connectrix switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches), read 2026-12-30.

**Read elsewhere**

- "Each transceiver supports two independent connections of 64G Fibre Channel". It has two SN plugs and can be changed while the switch runs. It reaches up to 100 metres. [Broadcom, 64G SFP-DD transceiver product brief](https://docs.broadcom.com/doc/SFP-DD-64G-SWL-PB), read 2026-12-30.
- "Each SFP-DD port can accommodate SFP+ transceivers or SFP-DD transceivers." An ordinary optic in a double port gives one link and not two. The double optic "is deeper and cannot be installed into the regular SFP+ ports". [Broadcom, Gen 7 switch questions and answers](https://docs.broadcom.com/doc/Gen7-Switch-FAQ), read 2026-12-30.
- One of the two cables can be pulled out by itself: the optic "is locked into the cage and does not come out unless you pull the optic handle". To connect cables to an empty double optic, the guide has it taken out of the switch first. [Broadcom, High-Density Cabling Design Guide](https://docs.broadcom.com/doc/HD-Cabling-DG), read 2026-12-30.
- The small plugs need cables of their own, and a user reports that these do not come with the switch. [IBM community, Brocade Gen 7 SFP-DD ports](https://community.ibm.com/community/user/blogs/nezih-boyacioglu/2022/09/21/brocade-gen7-64g-san-switch-sfp-dd-ports), read 2026-12-30.

**Worked out from those**

- 96 + 16 is 112 holes. 96 + 2 x 16 is 128 links. 48 + 24 + 24 + 32 is 128.
- Pulling a double optic darkens both of its links, because it is one part and comes out as one. No page read says so in these words.

**Chosen for this example**

- The servers called A and B, where their cables go, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The ledger has three rows where the spec had two. "Not in use" is split into links not paid for and links paid for and dark, because the second kind is what steps 3 and 5 are about. The total is still 128.
- A sixth step was added to the act: the same repair when both paths of one server share the optic. The spec only mentions that case, and it is the one that hurts.
- The spec's question was about that last case. The question has to come just before the signature beat, which is about two links in one hole, so another one was written. The spec's case is the last stop of the tour.
- The spec asked whether one of the two plugs can be taken out alone. Broadcom's cabling guide says yes, so a broken cable costs one link and only a broken optic costs two.
- Still open: how the switch numbers the two links of one optic. None of the pages read says, so no port numbers are shown.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the holes and the links add up
- links and holes stay within the front for every order
- the same holes carry 16 links more with the right optic
- pulling a part darkens exactly what is in it
- only a server with both paths in the part is cut off
- a double hole with an ordinary optic shows every second square dark

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
