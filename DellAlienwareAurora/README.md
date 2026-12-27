# DellAlienwareAurora

The Alienware Aurora Gaming Desktop (ACT1250) as a power budget. Dell lists a
500 W 80 PLUS Platinum supply with the RTX 5060 Ti build. NVIDIA's page asks
for 600 W with that card. The twin adds up what the known parts can draw and
shows the build closing at 422 W of the 500, on estimates that are named as
estimates. Dell lists five other builds on the page and a supply for none of
them.

```bash
scripts/dev.sh DellAlienwareAurora        # backend :8164, frontend :5337
```

Pages: the budget trace (`/`, `#step=N`, `#phase=<name>`), the map (`#anatomy`),
parts (`#components`), three buyers (`#usecases`), the supply against the
card's millisecond spikes (`#supply`), and the tour (`#tour`). The signature
tour step is `a-known-build-closes-the-budget`. The trace route is
`GET /api/budget`. There are no failure scenarios.

## The sum

    processor rail = round(package watts / 0.90)
    DC load        = processor rail + graphics card + everything else
    headroom       = 500 - DC load
    wall           = DC load / efficiency(load)

| Step | Rail | Card | Rest | DC load | Headroom | Wall | Supply heat |
|---|---|---|---|---|---|---|---|
| A game running | 100 | 180 | 40 | 320 W (64.0%) | 180 W | 351.0 W | 31.0 W |
| Processor at its limit, card idle | 202 | 45 | 40 | 287 W | 213 W | 313.5 W | 26.5 W |
| Both at their limits | 202 | 180 | 40 | 422 W (84.4%) | 78 W | 469.2 W | 47.2 W |

The same sum for the other pairings on Dell's page, both parts at their
limits: RTX 5070 with the 265F, 492 W (8 W inside 500, which is less than the
error in the estimates); RTX 5080 with the 265F, 602 W; RTX 5080 with the
285K, 678 W. These rows are counted on the budget page and never played by
the trace.

## Invariants (pytest)

- `cpu_rail + gpu + rest == dc_load` and `dc_load + headroom == 500` on every step, in whole watts.
- Headroom is never negative on the shipped build, and the wire model refuses an over-budget value above zero.
- Wall watts are the DC load over the Platinum minimum at that load; supply heat is the difference.
- No step draws more than a published limit: 182 W at the processor's package, 180 W at the card.
- The "rest" is the sum of its five named parts.
- The headroom stays positive across regulators at 85 to 95% and a rest of 30 to 60 W (46 to 98 W).
- The supply page's steady figures are the trace's, and its trip rates agree with `tools/psu_tables.py`, which shares no code with `twinkit/psu.py`.
- A spike inside PCI-SIG's ceiling for a 180 W card cannot trip a supply that passes Intel's excursion test: the rate is exactly zero at every such trip point.
- The trace does not read the supply module: `/api/budget` is the same with or without it.
- The usual trace, tour, leveling and wire-key checks from `twinkit.testing`.

## Sourced

All read on 2026-12-19; `sources.json` has the detail.

- Dell's product page: model ACT1250, the six listed builds, the 500 W Platinum supply on the RTX 5060 Ti build, the air cooler on that build, the 240 mm liquid option, 12-phase regulation, Z890, the vents, the outside dimensions and weight, and "up to 53% smaller than the Area-51".
- NVIDIA's pages: 180 W and 600 W for the RTX 5060 Ti, 250 W and 650 W for the RTX 5070, 360 W and 850 W for the RTX 5080, and the footnote that the 600 W assumes a Ryzen 9 9950X system.
- CLEAResult: the 80 PLUS Platinum minimums (90, 92, 89% at 20, 50, 100% load).
- Intel's ATX12VO design guide 2.0: both columns of the supply excursion table, PCI-SIG's ceiling on what a card may draw, and the 17 ms hold-up requirement.

## Quoted, not re-read

- The processors' limits (265F: 65 W base, 182 W turbo; 285K: 125 W, 250 W) are Intel's figures read from Wikipedia's Arrow Lake table. Intel's own pages returned 403.

## Estimates, labelled in code and on screen

- The processor's regulators at 90% efficiency.
- 40 W for everything else: board 10, memory 8, drive 6, fans and cooler 8, USB and lighting 8.
- Every draw below the two limits: 90 W at the package in a game, the self-test, the idle desktop and standby rows.
- Efficiency below 20% load, held flat at 90%. Nothing is certified there and a real supply is worse.
- All timings.
- On the supply page: the spike statistics (two sets), the filter time constants, the 5 W the supply spends before a spike, and the bulk capacitor, which is sized to meet Intel's 17 ms at full load (288 µF) with the 390 µF the catalog item assumed shown beside it.

## Unpublished

- The supply for the RTX 5070 and RTX 5080 builds. Dell's page shows a supply only in the Tech Specs of the selected build, and names no other wattage anywhere.
- The supply's form factor, its over-power trip point, its filter and its capacitors, and whether it carries the 16-pin connector. Because the connector is unknown, the supply page shows both columns of Intel's table.
- Fan count, sizes and speeds. The map has vents and no fan regions.
- Real draw of any part in any game. No measurement of this machine was read.

## Things that disagree

- Dell's Tech Specs for the modelled build say "Air Cooler". The page's own review summary speaks of "quiet liquid-cooled operation", and the feature text describes the 240 mm liquid option. The twin models the air cooler and lists the liquid one as an option.
- NVIDIA asks for 600 W and Dell ships 500 W. Both can be right: NVIDIA's figure assumes a 170 W-class processor it names and a supply of unknown quality; Dell knows every part in the box.
- The catalog item's trip rates for this build (0.15 an hour and smaller) come from the upper tail of a log-normal spike estimate, above what PCI-SIG lets a card draw. Kept inside that ceiling the rate is zero. The page serves both and says which is which.

## Differences from the catalog item (DCI-332)

- The page listed six builds on 2026-12-19, not three, and four of them (on two cards) show no supply. The counter reads 4 of 6.
- The RTX 5070 build budgets at 492 W, inside 500 W by 8 W. The item implied neither larger card fits; only the RTX 5080 is clearly over.
- Prices and the listed build's memory have changed since the item was written. The twin serves no prices.
- Intel's ARK pages were not read (403), so the 285K rows rest on the mirror.

## Related twins

- `DellAlienwareArea51`: the larger sibling. Its supply page asks the same spike question of an 850 W and a 1,500 W supply; Dell's "up to 53% smaller" matches 37.7 L here against its 80 L.
- `DellProMaxTowerT2`, `DellProMaxSlim`, `DellProPrecision9T2`: other twins where the supply's rating is the budget.
- `NvidiaGeForceRTX5090`: what the 16-pin connector's sense pins say before a card draws.
