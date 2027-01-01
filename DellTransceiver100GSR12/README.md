# DellTransceiver100GSR12

A twin of Dell 100GbE SR1.2 transceiver. Its one idea: **A transceiver that sends light both ways through each of two fibres: twelve strands already in the building carry six 100G links, where the usual kind uses up all twelve for one.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTransceiver100GSR12.md`](../product_specs/DellTransceiver100GSR12.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTransceiver100GSR12        # backend :8336, frontend :5509
```

Trace endpoint: `GET /api/glass` (7 steps, the last 5 of them the act, `glass`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `six-links-in-the-same-glass` (`#tour/six-links-in-the-same-glass`); the beat before it, `through-one-fibre`, carries the question.

## The act

The fibres in the wall, in fibres. The rows add to the last column on every step.

| Step | Label | Carry data | Dark, and blocked | Free for the next link | The bundle |
|---|---|---|---|---|---|
| 2 | One link, the usual way | 8 | 4 | 0 | 12 |
| 3 | A second link is wanted | 8 | 4 | 0 | 12 |
| 4 | The same link through two fibres | 2 | 0 | 10 | 12 |
| 5 | Six links in the same wall | 12 | 0 | 0 | 12 |
| 6 | The wrong spare | 10 | 2 | 0 | 12 |

Under the map the reader sets "Links wanted" (7 choices) and "Transceiver" (2 choices) and "Distance and fibre" (4 choices). The page looks up one of 56 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The SR1.2 costs $1,782.00 and has a small plug with two fibres (duplex LC). It fits the MX9116n, S4300-ON and Z9664F-ON switches and a number of servers. [Dell's shop, 100GbE SR1.2 transceiver](https://www.dell.com/en-us/shop/p/APD/407-BCXH/), read 2026-12-30.
- The usual SR4 costs $1,500.00 and has a broad plug that holds a whole bundle (MPO-12). [Dell's shop, 100GbE SR4 transceiver](https://www.dell.com/en-us/shop/p/APD/407-BBWV/), read 2026-12-30.
- The BiDi costs $3,500.00 and has the same small plug as the SR1.2. [Dell's shop, 100GbE BiDi transceiver](https://dell.com/en-us/shop/networkingtransceiver100gbe-qsfp28-bidi-850-900nm-lc-duplex-mmf-customer-kit/apd/407-bbym/wifi-and-networking), read 2026-12-30.

**Read elsewhere**

- The SR1.2 uses light of 850 and 908 nanometres. It reaches 70 m on OM3 fibre, 100 m on OM4 and 150 m on OM5, and takes 3.5 W. [Dell EMC Networking Optics Spec Sheet 2025, a reseller's copy](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf), read 2026-12-30.
- The SR1.2 works only with another SR1.2, or as a quarter of a certain 400 Gb/s transceiver. It does not work with the BiDi. [Dell EMC Networking Optics Spec Sheet 2025, a reseller's copy](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf), read 2026-12-30.
- The SR4 reaches 70 m on OM3 and 100 m on OM4, also with 3.5 W. It can be split into four links of 25 Gb/s. For the SR1.2 no split is listed. [Dell EMC Networking Optics Spec Sheet 2025, a reseller's copy](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf), read 2026-12-30.
- A 100 Gb/s SR4 link uses 8 of the 12 fibres, four to send and four to receive. The other four are unused. [Fluke Networks, A closer look at 8-fiber MPO solutions](https://www.flukenetworks.com/blog/cabling-chronicles/closer-look-8-fiber-mpo-solutions), read 2026-12-30.
- A twelve-fibre bundle can be opened out into six pairs with small plugs. [FS, Base-8 and Base-12 cabling](https://community.fs.com/blog/base-8-vs-base-12-mtp-mpo-cabling-system.html), read 2026-12-30.
- Cisco sells the same kind: two streams of 50 Gb/s over two fibres. It says too that it doesn't work with the older BiDi. [Cisco, 100G SR1.2 BiDi transceiver at a glance](https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/100gbps-bidi-plug-transceiver-aag.html), read 2026-12-30.
- "Each fiber carries transmit and receive at two different wavelengths." Cisco says so of its two-way transceivers, the SR1.2 among them. [Cisco, best practices for two-way multimode transceivers](https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/best-practices-multimode-bidi-plug-transceiver-wp.html), read 2026-12-31.
- In a plug for twelve fibres of which eight are used, "the center 4 fiber locations (of the 12 fiber positions) are not used". [CommScope, MPO8 and MPO12/8](https://www.commscope.com/blog/2026/is-there-a-difference-between-mpo8-and-mpo128/), read 2026-12-31.

**Worked out from those**

- Twelve fibres are six pairs, so 6 links and 600 Gb/s. Two transceivers cost $3,564 for the SR1.2 and $3,000 for the SR4, a difference of $564 a link.

**Chosen for this example**

- The building, the twelve fibres in its wall, the failed transceiver, and the two customers. What the panels cost is not in the twin.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The twelve fibres are drawn as twelve rows, and a row in two colours is a fibre with light both ways. The spec has two pictures one above the other; here the same wall changes from step to step.
- The plugs of the usual kind use the four outer fibres on each side, and the four in the middle stay dark. The spec didn't say which, and CommScope's page does.
- The reach, the colours and what works with what still come from a reseller's copy of Dell's sheet. A guide on Dell's own site was read for it and doesn't name this transceiver.
- The spec asked what the switch shows when the wrong spare is put in. That was not found, so the twin says only that the link stays dark.
- The spec asked whether error correction must be on. Cisco says that its transceiver of the same kind uses it. Dell's sheet doesn't say, so it is an open point for a buyer.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- there are twelve fibres on every step
- the story in numbers
- a link takes two fibres or the whole bundle
- two different kinds hold their fibres and carry nothing
- no link is longer than the sheet allows
- what the prices come to
- the rows of the drawing are the fibres of the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
