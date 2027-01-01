# DellTransceiver10GBaseT

A twin of Dell SFP+ 10GBASE-T Transceiver. Its one idea: **A small module that gives a fibre switch an ordinary network socket: it looks like the one in the wall and carries 10 Gb/s over 30 m, where a socket built into a switch does 100.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTransceiver10GBaseT.md`](../product_specs/DellTransceiver10GBaseT.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTransceiver10GBaseT        # backend :8348, frontend :5521
```

Trace endpoint: `GET /api/reach` (7 steps, the last 5 of them the act, `reach`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `thirty-metres-not-a-hundred` (`#tour/thirty-metres-not-a-hundred`); the beat before it, `the-next-order`, carries the question.

## The act

What the 24 servers can count on, in servers. The rows add to the last column on every step.

| Step | Label | The full 10 Gb/s | Only 1 Gb/s is promised | Not connected | Servers with a copper socket |
|---|---|---|---|---|---|
| 2 | Nothing fits yet | 0 | 0 | 24 | 24 |
| 3 | A copper socket for the near ones | 14 | 0 | 10 | 24 |
| 4 | The same module for the far ones | 14 | 10 | 0 | 24 |
| 5 | Glass for the far ones | 24 | 0 | 0 | 24 |
| 6 | A rack moves, and four connections get worse | 20 | 4 | 0 | 24 |

Under the map the reader sets "Longest cable" (8 choices) and "Copper sockets" (2 choices) and "Farthest servers on glass" (5 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The module on sale is the "SFP+ Transceiver 1/10GBASE-T 30 m, rate-adaptive", 407-BDDF, at $1,019. The shop names one switch for it, the Z9864F-ON, and one server, the XE9785. [Dell, SFP+ Transceiver 1/10GBASE-T 30 m, rate-adaptive, 407-BDDF](https://www.dell.com/en-us/shop/transceivers/apd/407-bddf/wifi-and-networking), read 2026-12-30.
- An older one, 407-BCWZ, costs $1,089 and is only for the older switch software OS9. It too is made for 30 m. [Dell, Transceiver SFP+ 10GBASE-T 30m reach on CAT6a/7, 407-BCWZ](https://www.dell.com/en-us/shop/transceivers/apd/407-bcwz/wifi-and-networking), read 2026-12-30.
- A buyer asked Dell how many fit into one switch. The two answers were about 20 and 28, and neither was confirmed. [Dell Community, on SFP-10G-T modules in an S4128F-ON](https://dell.com/community/en/conversations/networking-general/max-sfp-1g-t-on-dell-s4128f-on-switches/667156c21097f472abbe4ee2), read 2026-12-30.
- Dell's short-range module for glass fibre "provides 10GbE connectivity up to 300 m", so any place in the hall is within its range. [Dell, Transceiver SFP+ 10GbE SR, 300 m, 407-BBPC](https://www.dell.com/en-us/shop/transceivers/apd/407-bbpc/wifi-and-networking), read 2026-12-31.

**Read elsewhere**

- Another version, Gen3.5, is no longer sold by one large shop since 20 November 2025. [CDW-G, a shop, on the Gen3.5 module 407-BDCY](https://www.cdwg.com/product/dell-networking-transceiver-sfp-10gbase-t-up-to-30-m-gen3.5/8424038), read 2026-12-30.
- Dell's sheet gives the module 30 m at 10 Gb/s on Cat 6A cable, and 100 m at 1 Gb/s. The rate-adaptive one draws 2.4 W and can settle with the other end on 10, 5, 2.5, 1 or 0.1 Gb/s. [Dell Networking Optics Spec Sheet, August 2025, at Andover Consulting Group](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf), read 2026-12-30.
- The same sheet lists the switches that take such a module. It doesn't list the S4348F-ON or the E3224F-ON, and it says that the number of modules in a switch "may be limited due to power constraints". [Dell Networking Optics Spec Sheet, August 2025, at Andover Consulting Group](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf), read 2026-12-30.
- Another maker, Extreme Networks, lets such modules fill at most every second cage of its switches, and calls 30 m "a nominal guide only". [Extreme Networks, 10GBASE-T Ethernet SFP+ Module](https://documentation.extremenetworks.com/pluggable/GUID-55346A3F-D21F-410C-B76F-E3083DD19982.shtml), read 2026-12-30.
- 10 Gb/s reach 100 m on Cat 6A cable, which is what a socket built into a switch is made for. [Wikipedia, Category 6 cable](https://en.wikipedia.org/wiki/Cat_6A), read 2026-12-30.

**Worked out from those**

- 14 servers within 30 m and 10 beyond make 24. 14 modules cost $14,266 and 24 cost $24,456, so the ten for the far servers cost $10,190. 24 modules draw up to 58 W.

**Chosen for this example**

- The hall, its 24 servers, the lengths of the cables, the switch with 48 cages, and the two buyers on the use-case page. The length is always that of the cable, which is longer than the way on foot.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open what happens at 60 m. Dell's sheet promises 1 Gb/s up to 100 m, so the middle row of the ledger is now "only 1 Gb/s is promised" and no longer just "too far away". What a given cable really does is still not known.
- The price is that of the module that is on sale now, $1,019, and not the older one's $1,089.
- The watts, unknown in the spec, were found: 2.4 W for the rate-adaptive module. A counter for them is on the map.
- The spec wanted circles round the switch. The map can't draw circles, so the hall is laid out along one line, to scale, with three bars for the reach.
- The switch in the story has no model name. The shop lists the current module only for the Z9864F-ON, which has two cages for it, while Dell's sheet of August 2025 lists many more switches. The page tells the reader to ask.
- Open: how many modules may sit in one switch. Dell says that there is a limit and gives no number that could be read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is counted once on every step
- no server beyond 30 metres counts on full speed with a module
- with built in sockets everything within 100 metres is safe
- the story is worked out from the lengths
- moving a rack changes the count though nothing was bought
- the ten far modules cost what the page says
- the panel can take the hall of the story
- a server has the colour of its speed and not of its cable
- the panel turns at 30 metres

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
