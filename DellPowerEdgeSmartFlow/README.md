# DellPowerEdgeSmartFlow

A twin of PowerEdge Smart Flow. Its one idea: **A server front that gives two of ten drive places to the air, so that two 350 W processors can run without liquid in a room of 30 °C: covering the two places is not enough, they have to be open.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeSmartFlow.md`](../product_specs/DellPowerEdgeSmartFlow.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeSmartFlow        # backend :8204, frontend :5377
```

Trace endpoint: `GET /api/front` (7 steps, the last 5 of them the act, `front`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-gap-is-the-part` (`#tour/the-gap-is-the-part`); the beat before it, `covers`, carries the question.

## The act

Ten places at the front, in places. The rows add to the last column on every step.

| Step | Label | Holding a drive | Open for air | Covered | Across the front |
|---|---|---|---|---|---|
| 2 | Ten drives and two hot processors | 10 | 0 | 0 | 10 |
| 3 | Two drives left out, the holes covered | 8 | 0 | 2 | 10 |
| 4 | A grille where the covers were | 8 | 2 | 0 | 10 |
| 5 | The room gets warmer | 8 | 2 | 0 | 10 |
| 6 | Two more drives, and no place for them | 8 | 2 | 0 | 10 |

Under the map the reader sets "Front of the server" (3 choices) and "Warmest the room gets" (3 choices) and "Each processor" (5 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Smart Flow servers "replace middle storage slots with centralized airflow inlets". Dell shows it on the R660, R760, R6625 and R7625. [Improved PowerEdge Server Thermal Capability with Smart Flow, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/improved-poweredge-server-thermal-capability-with-smart-flow), read 2026-12-29.
- R660 with ten 2.5-inch places at the front: processors above 270 W only up to 30 °C, and none above 300 W. In a room of up to 40 °C, none above 185 W. The largest memory modules or two drives at the back lower these limits further. [Dell PowerEdge R660 Technical Guide, thermal restrictions](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r660-technical-guide.pdf), read 2026-12-29.
- R660 with eight 2.5-inch places, a column Dell heads "Smart Flow" in the later of its two tables: above 300 W only up to 30 °C, and none above 350 W. Up to 40 °C, none above 205 W. [Dell PowerEdge R660 Technical Guide, thermal restrictions](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r660-technical-guide.pdf), read 2026-12-29.
- Four processor models (9480, 9470, 8470Q and 6458Q) are sold with liquid cooling only, whatever the front. [Dell PowerEdge R660 Technical Guide, thermal restrictions](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r660-technical-guide.pdf), read 2026-12-29.
- Up to four sets of fans, two processors, 32 memory slots, two supplies. At the back, three slots for cards, or fewer and two more drives. [Dell PowerEdge R660 Technical Guide, thermal restrictions](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r660-technical-guide.pdf), read 2026-12-29.
- "The selection of Smart Flow chassis is automatic based on system hardware configuration." The page was read in a copy from 2026-10-30. [Save money with innovative air cooling for your servers, Dell blog](https://www.dell.com/en-us/blog/save-money-with-innovative-air-cooling-for-your-servers/), read 2026-12-29.
- The model after the R660, the R670, still has a column for a SmartFlow front with eight drives. [Dell PowerEdge R670 Technical Guide](https://delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r670-technical-guide.pdf), read 2026-12-29.

**Read elsewhere**

- On the R660 the grille "occupies the space for two SFF drive bays". Two more drives can go into a cage at the back, in place of the middle card slots. [ITPro, Dell PowerEdge R660 review](https://www.itpro.com/hardware/dell-poweredge-r660-review-power-to-the-rack), read 2026-12-29.
- With the grille the full 8 TB of memory is allowed at the same limits, 300 W at 35 °C and 350 W at 30 °C. [ITPro, Dell PowerEdge R660 review](https://www.itpro.com/hardware/dell-poweredge-r660-review-power-to-the-rack), read 2026-12-29.
- Dell told the reviewer of 15% more air than with ten drives, and 20% less fan power than a standard R660 with eight. How that was measured isn't said. [ITPro, Dell PowerEdge R660 review](https://www.itpro.com/hardware/dell-poweredge-r660-review-power-to-the-rack), read 2026-12-29.
- On the R760 the grille takes the place of the whole middle cage of eight drives. [ITPro, Dell PowerEdge R760 review](https://www.itpro.com/infrastructure/server-storage/370368/dell-poweredge-r760-review), read 2026-12-29.

**Worked out from those**

- Two places of ten are a fifth of the drives. On the R760 it is eight of 24, a third. Two processors of 350 W make 700 W, and of 300 W make 600.
- Dell's tables go by the front that is fitted and have no row for a ten-place front with two places covered. The twin therefore keeps such a server at the limits of the ten-place front. That a covered place lets in hardly any air is inferred.

**Chosen for this example**

- The order, the warm summer and the two spare drives in the story, and the customers on the use-case page. How thick the air is drawn is a sketch, not a measurement.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open what the ordinary front allows. Dell's technical guide gives it: 300 W up to 30 °C and 270 W up to 35 °C with ten places. Steps 1 and 2 show those numbers in place of "less than 350 W".
- In step 5 the two extra drives have no place at the front, as in the spec. The twin adds that a cage at the back can take two, in exchange for card slots.
- The spec asked whether the front is still offered on the next models. Dell's guide for the R670 has a column for it. The R770 was not checked.
- Whether a server can be rebuilt from one front to the other later was not found. The twin says to decide at the order.
- The picture on Dell's blog was not looked at, so it is not shown.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- ten places on every step
- 350 watts on air needs two open places and a cool room
- covering a place never helps
- a warmer room never allows more
- the story shows dells limits
- never more than eight drives with the grille

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
