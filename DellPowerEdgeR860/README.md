# DellPowerEdgeR860

A digital twin of the Dell PowerEdge R860: four 4th Generation Xeon sockets and 64 DIMMs in 2U, on two power supplies. With two supplies, redundant means one of them carries the whole server alone. The twin adds up two builds part by part and compares each with one supply's output at the voltage the feed delivers. The full build fits one 2,400 W supply at 200 to 240 V. At 100 to 120 V the same supply gives 1,400 W, and the redundancy is gone with nothing in the server changed.

The R960 is the 4U server with the same sockets and DIMM slots and four supply bays; its twin, `DellPowerEdgeR960/`, is about memory placement. Spec: `duet_claw_improvements/DCI-252`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR860        # backend :8172, frontend :5345
```

Pages: the feed trace (`/`), the map (`#anatomy`), components and options (`#components`), use cases (`#usecases`) and the guided tour (`#tour`). `#phase=<name>` and `#step=N` open the trace at a step. The trace and the tables under it are one answer, `GET /api/feed?level=1..5`.

## The trace

| Step | Phase | Build on supplies | Feed | One supply gives | Result |
|---|---|---|---|---|---|
| 0 | `standby` | light on 2 x 1,400 W | 200 to 240 V | 1,400 W | iDRAC awake |
| 1 | `post` | light on 2 x 1,400 W | 200 to 240 V | 1,400 W | four processors out of reset |
| 2 | `light-build` | 1,226 W | 200 to 240 V | 1,400 W | 613 W each, 174 W spare on one |
| 3 | `light-pull` | 1,226 W | 200 to 240 V | 1,400 W | one supply carries it |
| 4 | `full-build` | 2,288 W on 2 x 2,400 W | 200 to 240 V | 2,400 W | 1,144 W each, 112 W spare on one |
| 5 | `full-pull-high` | 2,288 W | 200 to 240 V | 2,400 W | one supply carries it |
| 6 | `low-line` | 2,288 W | 100 to 120 V | 1,400 W | runs on both; one alone is 888 W short |
| 7 | `full-pull-low` | 2,288 W | 100 to 120 V | 1,400 W | 888 W has no supply |
| 8 | `restored` | 2,288 W | 200 to 240 V | 2,400 W | redundant again |

The tour's signature step is `redundancy-lost-at-the-wall`, pinned to step 6. The beat before it asks the reader what happens when the same server moves to the lower voltage.

## Invariants (all pytest, `backend/tests/`)

- **Two sums on every step.** Carried + spare = offered, and carried + shortfall = demand. No supply gives more than its rating at that voltage.
- **The verdict.** `redundant_at_this_voltage` is exactly `one supply's output >= the build's DC watts`, checked over every build, supply and voltage. Wall watts and peak ratings never enter it.
- **Only the feed moves** between steps 4 and 6: the build, the supplies and every part are the same.
- **No low-line rating, no verdict.** The 1,800 W and 2,800 W supplies are listed for 200 to 240 V only and read "not rated" at 100 to 120 V.
- **A build is the sum of its parts**, each tagged `source` or `estimate`, and the sourced and estimated shares add to the total.
- **How far the estimates could move.** `(supply - sourced) / estimated` is served for every cell. At 100 to 120 V four 350 W processors alone use all 1,400 W, so no estimate can bring 1+1 back for the full build.
- **Supply table.** Every cell equals Dell's Table 32 as read, and the thermal table keeps both of Dell's readings where its tables disagree.
- **Sourcing.** Every cited URL is in `sources.json` with how it was read; the one page that was not opened supports nothing; no price appears.
- **Tour and reading levels.** The shared invariants; trace steps and the overview at five levels, the tour at 1, 3 and 5; numbers identical at every level.

`npm test` in `frontend/` checks the supply bars, the gauge and the verdict table (`src/feedBars.ts`) against a fixture the backend keeps equal to the engine.

## Sourced, illustrative, unpublished

Read on 2026-12-19. `sources.json` has the claim-by-claim list.

**Sourced**

- Dell's [product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r860) and [specification sheet](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r860-spec-sheet.pdf): 2U, four sockets, 64 DIMM slots, the five supplies with class and input range, six fans, eight PCIe slots. Contact Sales only, so no price.
- Dell's [Technical Guide, Rev. A05](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r860-technical-guide.pdf): two supplies with 1+1 redundancy; output at high and low line (Table 32); peak output, with no duration; cords (Table 19); efficiency targets by load (Table 33); ten supported processors (Table 3); inlet limits (Tables 44, 46 and 47); no card above 25 W.
- Intel's pages for the [Platinum 8490H](https://www.intel.com/content/www/us/en/products/sku/231747/intel-xeon-platinum-8490h-processor-112-5m-cache-1-90-ghz/specifications.html) (60 cores, 350 W) and the [Gold 6418H](https://www.intel.com/content/www/us/en/products/sku/232390/intel-xeon-gold-6418h-processor-60m-cache-2-10-ghz/specifications.html) (24 cores, 185 W), and the two memory speeds.

**Estimates** (labelled in the UI)

- Every part but the processors: 8 W a DIMM, 12 W a drive, 25 W a card, 12 or 20 W a fan, 60 W for the board. They are 486 W of the light build and 888 W of the full one.
- The DIMM figure matters most. Dell prints 7.7 to 12 W for 64 GB modules in another server's manual. At 12 W the full build is 2,544 W, and only the 2,800 W supply carries it alone.
- TDP stands for a processor's planning watts. A processor can draw more for short periods.
- Wall watts and amps. High line uses Dell's efficiency targets, which name no voltage; low line uses the 80 PLUS minimum for a non-redundant 115 V supply of the same class. Amps are worked at 200 V and 120 V.

**Unpublished, so absent**: what the server does about a shortfall (the guide says only that performance may be reduced after a supply failure), how long a peak lasts, the power of a whole build, and any duration. Every step has the same dwell.

**Not opened**: the manual's PSU specifications page returned HTTP 403. Nothing rests on it.

**Where Dell disagrees with itself**: for processors of 330 W or more, Table 44 prints a 35 °C limit and Tables 46 and 47 a 30 °C one for the same chassis. The twin shows the lower and says so.

## Not done

- No photographs: none are licensed.
- No failure scenarios beside the trace; the two pulled-supply steps are part of it.
- No model of power capping after a supply is lost.
