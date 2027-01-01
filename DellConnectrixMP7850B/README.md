# DellConnectrixMP7850B

A twin of Connectrix MP-7850B. Its one idea: **A box at each end of a long storage line that answers "may I send" on the near side: a write to a city 1,000 km away takes one journey instead of two, and the second cannot be saved.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConnectrixMP7850B.md`](../product_specs/DellConnectrixMP7850B.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConnectrixMP7850B        # backend :8238, frontend :5411
```

Trace endpoint: `GET /api/distance` (7 steps, the last 5 of them the act, `distance`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-question-stays-home` (`#tour/the-question-stays-home`); the beat before it, `two-journeys`, carries the question.

## The act

Where the time of one write goes, in ms. The rows add to the last column on every step.

| Step | Label | The journey to ask | The journey with the data | The array stores it | Not spent | What the write takes with no help |
|---|---|---|---|---|---|---|
| 2 | Ask, wait, send, wait | 10 | 10 | 0.5 | 0 | 20.5 |
| 3 | The question stays at home | 0 | 10 | 0.5 | 10 | 20.5 |
| 4 | One of the two circuits is cut | 0 | 10 | 0.5 | 10 | 20.5 |
| 5 | The far array goes dark | 0 | 0 | 0 | 20.5 | 20.5 |
| 6 | A sender that needs no help | 0 | 10 | 0.5 | 10 | 20.5 |

Under the map the reader sets "Distance to the far array" (9 choices) and "Who saves the first journey" (3 choices) and "The far array" (2 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One rack unit, up to 24 Fibre Channel ports and 18 network ports, up to 64 Gb/s and 100 GbE. The smaller MP-7810B has up to 12 and 6, and up to 2.5 Gb/s over the line. [Dell, Connectrix SAN switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches), read 2026-12-30.
- The 18 network ports are sixteen of 1, 10 or 25 GbE and two of 100 GbE. Two power supplies and six fans. 366 W typical, 585 W at most. [Dell, Connectrix MP-7800B series specification sheet](https://www.delltechnologies.com/asset/en-hk/products/networking/technical-support/h16568-mp-7800b-switches-ss.pdf), read 2026-12-30.
- Dell lists it as the successor of the MP-7840. [Dell support, Connectrix MP-7850B](https://www.dell.com/support/product-details/en-us/product/connectrix-mp-7850b/overview), read 2026-12-27.
- "Fast Write (also known as Write Acceleration) removes one of the two round-trips on a write-request." A paper from 2008. [Dell learning site, Holbrook, Fibre Channel over IP, 2008](https://learning.dell.com/content/dam/dell-emc/documents/en-us/KS2008_Holbrook-fibre_channel_fcip_holbrook.pdf), read 2026-12-30.
- SRDF/S answers the ready signal locally by itself on links over 12 km, for writes of up to 32 KB. "Both should not be enabled simultaneously." One old answer on Dell's forum. [Dell Community, single roundtrip for remote transfers](https://www.dell.com/community/en/conversations/vplex/single-roundtrip-for-remote-transfers/647f2991f4ccf8a8dee4f37d), read 2026-12-30.

**Read elsewhere**

- FastWrite "accelerates SCSI write processing". The switch works up to 250 ms there and back, and gives "recovery of data lost in-flight when a link goes offline". Dell's MP-7850B is Broadcom's Brocade 7850. [Broadcom, Brocade 7850 Extension Switch product brief](https://docs.broadcom.com/doc/7850-Extension-PB), read 2026-12-30.
- How the trick is done, told for another maker's switch: the near switch answers the ready signal itself and holds the data on its way across. [Cisco Community, write acceleration and how it works](https://community.cisco.com/t5/storage-networking/write-accelaration-and-how-it-works/td-p/487567), read 2026-12-30.
- One tunnel can use several circuits, and FastWrite needs all its traffic to stay inside one tunnel. SRDF/S gets nothing from FastWrite because it saves the journey itself. "SRDF/A and SRDF/Adaptive Copy do benefit." Each pass through a switch adds about 0.075 ms. [Broadcom, Brocade Extension Design Guide](https://docs.broadcom.com/doc/Extension-Design-DG), read 2026-12-30.
- Light takes about 5 microseconds for a kilometre of glass fibre. [CommScope, latency in optical fiber systems](https://www.commscope.com/globalassets/digizuite/2799-latency-in-optical-fiber-systems-wp-111432-en.pdf), read 2026-12-31.

**Worked out from those**

- 1,000 km there and back is 2,000 km, or 10 ms. Two journeys and the array make 20.5 ms, one journey and the array 10.5 ms. A program that waits for each write before the next does 48 a second in the first case and 95 in the second.
- An 8 KB write needs 0.0064 ms to get onto a line of 10 Gb/s and 0.00064 ms at 100 Gb/s. The ledger leaves both out, and the 0.3 ms that four passes through the switches add.

**Chosen for this example**

- The story copies synchronously: a write counts as finished only when the far array that stores it has reported back.
- 1,000 km, writes of 8 KB, 0.5 ms for the array to store one, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's first step has a plain line with no switches. The twin has the switches there from the start with FastWrite off, so that the same map serves every step.
- The spec leaned on a paper of 2008 which says that FastWrite gets in the way of SRDF as a whole. Broadcom's design guide is newer and splits it: SRDF/S gains nothing, SRDF/A and Adaptive Copy do gain. The twin follows the guide, and only SRDF/S is shown as needing no help.
- The spec asked whether FastWrite may run over several circuits. The design guide allows it as long as they belong to one tunnel.
- How long the switch takes to notice a cut circuit is on no page read. The third step says that the interrupted write is late by that time and leaves it out of the sum.
- No picture is compared: the spec saw no address for Dell's picture of the switch.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the same unaided write
- the journey comes from the distance and not from the line speed
- fastwrite removes one journey and never the second
- no write is done without the far array
- every other step has its done from the far array
- a cut circuit loses no write
- fastwrite gives an array that helps itself nothing

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
