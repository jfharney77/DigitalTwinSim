# DellPowerSwitchS4348T

A twin of PowerSwitch S4348T-ON. Its one idea: **A switch that gets ten gigabits out of the copper cables already in the walls: no hole is drilled, and a chip at each plug works hard all day, so it draws nearly twice what the fibre version does.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchS4348T.md`](../product_specs/DellPowerSwitchS4348T.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchS4348T        # backend :8304, frontend :5477
```

Trace endpoint: `GET /api/cabling` (7 steps, the last 5 of them the act, `cabling`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-hole-drilled` (`#tour/no-hole-drilled`); the beat before it, `the-usual-advice`, carries the question.

## The act

How the 48 places are connected, in places. The rows add to the last column on every step.

| Step | Label | Full speed on the old cable | Slower on the old cable | On a new cable | Places in the building |
|---|---|---|---|---|---|
| 2 | The fibre switch, and 48 new cables | 0 | 0 | 48 | 48 |
| 3 | The copper switch, and no new cable | 36 | 12 | 0 | 48 |
| 4 | Half of the computers can't take it | 18 | 30 | 0 | 48 |
| 5 | New computers, and six new cables | 36 | 6 | 6 | 48 |
| 6 | Four machines leave for fibre | 32 | 6 | 10 | 48 |

Under the map the reader sets "In the walls" (4 choices) and "Computers that can take 10 Gb/s" (3 choices) and "What you buy" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 48 copper ports for the ordinary clip-in plug and 6 ports of 100 Gb/s in one rack unit. The sister model S4348F-ON has 48 fibre ports in their place. Both have five fan modules and two supplies, for the mains or for direct current. [Dell PowerSwitch S4300-ON Series, Warnings and Specifications](https://www.dell.com/support/manuals/en-us/networking-s4348ft-on/s4300_on_warnings_pub), read 2026-12-30.
- In ordinary use, with every port half busy at 25 °C: 222 W for the copper model and 119 W for the fibre model. [Dell PowerSwitch S4300-ON Series, Warnings and Specifications](https://www.dell.com/support/manuals/en-us/networking-s4348ft-on/s4300_on_warnings_pub), read 2026-12-30.
- At most: 393 W for the copper model and 362 W for the fibre model. [Dell PowerSwitch S4300-ON Series, Warnings and Specifications](https://www.dell.com/support/manuals/en-us/networking-s4348ft-on/s4300_on_warnings_pub), read 2026-12-30.
- Dell calls it a "multi-rate switch with 10 Gigabit Ethernet". The page doesn't list the lower speeds. [Dell, PowerSwitch S4348T-ON product page](https://www.dell.com/en-us/shop/ipovw/networking-s4348t-on), read 2026-12-30.

**Read elsewhere**

- A shop writes that such a port "will happily run 1GbE and, in most implementations, 5G and 2.5G", and that the list depends on the release of the software. Ask Dell before you count on 2.5 or 5. [Enterasource, a shop, on the S4348T-ON](https://enterasource.com/dell-powerswitch-s4348t-on-switch), read 2026-12-30.
- A copper port takes 1.5 to 4 W, depending on the distance, and a fibre-type port less than 1 W. A copper link delays the signal by about 2.6 microseconds, a fibre-type link by about 0.3. The figures are from 2013. [Belden, SFP+ and 10GBASE-T compared, 2013](https://cn.belden.com/blog/sfp-10gbaset-face-off), read 2026-12-30.
- Ten gigabits reach 100 m on Cat 6A cable and 55 m on Cat 6. [Wikipedia, Category 6 cable](https://en.wikipedia.org/wiki/Cat_6A), read 2026-12-30.
- Ten gigabits over Cat 5e are "not supported", in Intel's table of cables. [Intel, cable requirements for its 10 Gb/s network cards](https://www.intel.com/content/www/us/en/support/articles/000007404.html), read 2026-12-31.
- Over 100 m, Cat 5e is good for 2.5 Gb/s and Cat 6 for 5 Gb/s. [trueCABLE, What is NBASE-T](https://www.truecable.com/blogs/cable-academy/what-is-nbase-t), read 2026-12-31.

**Worked out from those**

- 222 less 119 is 103 W, a little over 2 W for each of 48 ports, and about 900 kWh in a year.
- Of the 48 cables in the story 36 are good enough for full speed: 30 of Cat 6A and the 6 shorter ones of Cat 6.

**Chosen for this example**

- The building with 30 cables of Cat 6A, 12 of Cat 6 and 6 of Cat 5e, their lengths, the 18 computers without a ten-gigabit socket, and the four storage machines.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's page gives heat figures that are the other way round from its watts, 289 W for copper and 316 W for fibre. The twin uses the watts and leaves the heat out.
- No Dell page that was read names the speeds below ten gigabits for this model, so the map says "slower" and gives no number.
- The reach on Cat 6 had no source in the spec. It now has a page.
- No figure exists for a fibre switch with only four busy ports, so on the last step its meter says that it comes on top and shows no number.
- Dell gives no figure for a switch whose ports run slower or stand empty, so 222 W stays on every step with the copper switch. It would really be a little less.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for all 48 places
- a cable carries no more than its grade and length allow
- copper never takes less power than fibre
- a new cable is counted once and stays new
- the map shows the ledger
- a computer that cannot take it never makes a place faster
- with no good copper the switch gives nothing for its watts

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
