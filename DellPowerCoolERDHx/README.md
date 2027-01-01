# DellPowerCoolERDHx

A twin of Dell PowerCool eRDHx. Its one idea: **A rack that breathes its own air in a circle through a cooler in its door: the air may stay near 40 degrees, so water of 34 is cold enough, and there is no room to help out when the door stops.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerCoolERDHx.md`](../product_specs/DellPowerCoolERDHx.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerCoolERDHx        # backend :8265, frontend :5438
```

Trace endpoint: `GET /api/circle` (8 steps, the last 6 of them the act, `circle`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `warm-water-is-enough` (`#tour/warm-water-is-enough`); the beat before it, `warm-water-fails`, carries the question.

## The act

The heat of the servers, in kW. The rows add to the last column on every step.

| Step | Label | Carried off by the water | Given to the room | Switched off, nobody can take it | All servers together |
|---|---|---|---|---|---|
| 2 | An open rack in the hall | 0 | 16 | 48 | 64 |
| 3 | An ordinary door with cold water | 64 | 0 | 0 | 64 |
| 4 | The same door with warm water | 11 | 13 | 40 | 64 |
| 5 | The same water, and the rack is closed | 64 | 0 | 0 | 64 |
| 6 | A hot week | 64 | 0 | 0 | 64 |
| 7 | The fans stop | 0 | 0 | 64 | 64 |

Under the map the reader sets "The rack" (3 choices) and "Water" (8 choices) and "Servers of 8 kW" (4 choices). The page looks up one of 96 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Up to 80 kW from one rack, with water of 36 °C and air for the servers as class A3 allows. [Dell integrated rack scalable systems](https://www.dell.com/en-us/infohub/articles/dell-integrated-rack-scalable-systems-simplified-reliable-efficient-liquid-cooling-for-modern-data-centers), read 2026-12-30.
- The rack is "completely enclosed", and fans "recirculate that now-cooler air back to the front of the rack". [Dell integrated rack scalable systems](https://www.dell.com/en-us/infohub/articles/dell-integrated-rack-scalable-systems-simplified-reliable-efficient-liquid-cooling-for-modern-data-centers), read 2026-12-30.
- The water may be 32 to 36 °C and can come from a cooling tower. Ordinary rear doors rely on chillers for water of 20 °C. [Dell integrated rack scalable systems](https://www.dell.com/en-us/infohub/articles/dell-integrated-rack-scalable-systems-simplified-reliable-efficient-liquid-cooling-for-modern-data-centers), read 2026-12-30.
- Up to eight dense AI servers in a rack with this door, and two in a rack cooled by air. The blog names two dates for the start of sales, December 2025 and April 2026. [Dell, Cut AI cooling costs with Dell PowerCool eRDHx](https://www.dell.com/en-us/blog/cut-ai-cooling-costs-with-dell-powercool-erdhx/), read 2026-12-30.
- Dell's claim: up to 60 percent less energy for cooling. [Dell power and cooling for servers](https://www.dell.com/en-us/shop/servers/sf/poweredge-power-cooling-servers), read 2026-12-30.

**Read elsewhere**

- Class A3 allows air of 5 to 40 °C in front of a server. Class A2 stops at 35 °C. The page is from another maker, and the classes are the same for all. [Lenovo ThinkSystem SR655, ASHRAE class information](https://pubs.lenovo.com/sr655/thermal_info), read 2026-12-30.
- A cooling tower can't cool water below the wet-bulb temperature, which is high when the air is hot and damp. The water usually stays 2.8 to 5.5 degrees above it. In the guide's example it is 32.2 °C. [Bureau of Energy Efficiency, India, Cooling towers](https://www.beeindia.gov.in/sites/default/files/3Ch7.pdf), read 2026-12-31.
- A hair dryer uses 1,500 to 2,000 watts. [EnergySage, How many watts does a hair dryer use?](https://www.energysage.com/electricity/house-watts/how-many-watts-does-a-hair-dryer-use/), read 2026-12-31.

**Worked out from those**

- In the closed rack the air settles where the cooler takes out just what the servers put in. The cooler here brings hot air five sixths of the way towards the water. That figure was chosen so that Dell's limit comes out, water of 36 and air of 40. The air in front is then always 4 degrees warmer than the water: 38 °C with water of 34.
- The same cooler in an open door, with a room of 25 °C and water of 34 °C, takes 9.2 of the 20 degrees out, or 46 percent of the heat. With water of 20 °C it takes all of it.
- A server of 8 kW gives off as much heat as four hair dryers of 2 kW, and eight servers as much as 32.

**Chosen for this example**

- The eight servers of 8 kW, the 20 degrees by which they warm the air, the room at 25 °C that can take 16 kW, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec assumes a cooler that gets 80 percent of the way to the water, and then Dell's own limit of 36 °C water gives 41 °C air and not 40. The twin sets the cooler so that Dell's limit comes out. The air in front of the servers is now 38 °C with water of 34, and not 39. The open door catches 46 percent, and not 44.
- Added a step with a hot week, in which the tower's water rises to 36 °C and the rack is at its limit.
- The spec had no page for class A3. A maker's page now gives 5 to 40 °C.
- Open: whether the door has spare fans, and what the rack does when a fan or the water fails. The Dell pages that were read say nothing about it, so in the last step all fans stop.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the heat adds to 64 on every step
- the steps with the same water
- the air in the circle follows from the balance
- dells own limit comes out
- the closed rack gives the room nothing
- the open door catches all with cold water and half with warm
- the warmest water for eight servers
- every answer adds up to the servers chosen

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
