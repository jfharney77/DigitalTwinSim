# DellPowerSwitchS5296F

A twin of PowerSwitch S5296F-ON. Its one idea: **A 96-port switch that can serve two racks from one box: one thing to buy and to name, and one restart that silences both racks unless every server is also plugged into a second.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchS5296F.md`](../product_specs/DellPowerSwitchS5296F.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchS5296F        # backend :8319, frontend :5492
```

Trace endpoint: `GET /api/share` (8 steps, the last 6 of them the act, `share`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-neighbour-goes-dark-too` (`#tour/the-neighbour-goes-dark-too`); the beat before it, `a-busy-evening`, carries the question.

## The act

The 96 ports of the first switch, in ports. The rows add to the last column on every step.

| Step | Label | At work for the left rack | At work for the right rack | Silent | Ports on the switch |
|---|---|---|---|---|---|
| 2 | The left rack is plugged in | 40 | 0 | 56 | 96 |
| 3 | The rack next door joins | 40 | 40 | 16 | 96 |
| 4 | Everybody sends at once | 40 | 40 | 16 | 96 |
| 5 | New software, and both racks go dark | 0 | 0 | 96 | 96 |
| 6 | A second switch, and one cable moves | 20 | 20 | 56 | 96 |
| 7 | The next restart stops nobody | 0 | 0 | 96 | 96 |

Under the map the reader sets "Servers in each rack, two cables each" (5 choices) and "Switches" (3 choices) and "The moment" (2 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell still lists the S5296F-ON with its series, as a switch of two rack units, and says nothing about an end of sale. [Dell, S series 25 to 100GbE switches](https://www.dell.com/en-uk/shop/povw/networking-s-series-25-100gbe), read 2026-12-30.

**Read elsewhere**

- 96 ports of 25 Gb/s and eight of 100 Gb/s in two rack units. [ServeTheHome, Dell S5296F-ON review](https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/), read 2026-12-30.
- The eight fast ports can be split, for 128 ports of 25 Gb/s in all. Two supplies of 1,100 W and four fan modules that can be changed while it runs. [ServeTheHome, Dell S5296F-ON review](https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/), read 2026-12-30.
- Dell's sheet for the series recommends this model for "high-density Middle-of-Row deployments", which means one switch for several racks. It lists VLT, Dell's way of letting two switches work as a pair. [Dell EMC Networking S5200-ON series spec sheet, copy at Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/9c4645eaa99d4706aabe4f06ee36cf20/dell-networking-s5224f-on-switch-datenblatt-1), read 2026-12-30.
- 457 W typical and 893 W at most, by the same sheet. [Dell EMC Networking S5200-ON series spec sheet, copy at Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/9c4645eaa99d4706aabe4f06ee36cf20/dell-networking-s5224f-on-switch-datenblatt-1), read 2026-12-30.
- The reviewer measured about 350 W with some of the ports in use. [ServeTheHome, Dell S5296F-ON review, last part](https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/4), read 2026-12-29.
- After new software the switch has to be started again. The article is about the same system, OS10, on another Dell switch. [Virtualization Howto, Dell switch OS10 and ONIE firmware update](https://www.virtualizationhowto.com/2021/02/dell-switch-os10-and-onie-firmware-update), read 2026-12-31.

**Worked out from those**

- 96 ports of 25 Gb/s are 2,400 Gb/s, and eight of 100 are 800, which is three to one. 40 servers with two cables each use 80 ports and could ask for 2,000 Gb/s.

**Chosen for this example**

- That such a restart takes some minutes. No page that was read gives a time.
- Two racks of 20 servers with two cables each, and two fast ports on each switch to tie a pair together.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec only inferred that the switch is meant for more than one rack. Dell's own sheet, in a copy at a reseller, recommends it for the middle of a row, so the twin now cites that.
- A sixth step was added, in which one switch of the pair restarts, because that is what the second one is bought for.
- The pair gives up two fast ports on each switch for the link between them. That number is an example, and with it the pair sends out 1,200 Gb/s and not 1,600.
- Dell's pages give different packet rates for this model, 1.5 billion a second on the series page and 2.4 billion on the sheet, so the twin shows none.
- How long a copper cable to the next rack may be is left to the options page in words, because no page with a length was read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story in ports
- every arrangement fits on 96 ports
- with one switch a restart leaves nobody and with a pair everybody
- the servers on the right are dark in the step that says so
- never more than 800 gigabits leave one box
- 24 servers a rack is where the single switch is full

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
