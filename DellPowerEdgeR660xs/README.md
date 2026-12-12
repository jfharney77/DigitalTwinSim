# Dell PowerEdge R660xs: altitude erases the class

A 1U two-socket Xeon server sold on price, whose manual rates some builds for
ASHRAE A3 (40 °C) and A4 (45 °C). The manual derates each class with its own
slope above 900 m: A2 by 1 °C per 300 m, A3 per 175 m, A4 per 125 m. The
steeper lines catch up. A3 meets A2 at 3,000 m and A4 meets A2 at 3,042.9 m,
so at the top of the server's range (3,048 m) the three ceilings are 27.84,
27.73 and 27.82 °C. The twin carries one build up that range and shows what
its extended rating is worth at each altitude.

```bash
scripts/dev.sh DellPowerEdgeR660xs        # backend :8137, frontend :5310
```

## The trace: `GET /api/climb` (and `POST /api/climb`)

| Step | Phase | Default build (8 x 2.5-inch SAS3, 150 W, rated to A3) |
|---|---|---|
| 0 | `build` | Table 1: 40 °C; the A3 list allows up to 150 W with a backplane |
| 1 | `sea-level` | A3 buys 5.00 °C over the same chassis at 165 W (A2 only) |
| 2 | `climb` | 900 m: derating starts |
| 3 | `climb` | 1,600 m: A2 32.67, A3 36.00 °C; worth 3.33 °C |
| 4 | `climb` | 2,400 m: worth 1.43 °C |
| 5 | `crossing` | A2 meets A3 at 3,000.0 m, 28.00 °C: worth 0 (signature step) |
| 6 | `crossing` | A2 meets A4 at 3,042.9 m |
| 7 | `top` | 3,048 m: 27.84 / 27.73 / 27.82 °C, 0.11 °C apart; the build keeps A2's line |

A build's own site altitude gets a step of its own. A refused build (4 x
3.5-inch at 225 W, marked *) is one step. `#build=<config>/<tdp>/<altitudeM>`
opens another build; an unknown id is a 404.

Tour signature step: `altitude-erases-the-class` (trace step 5).

## Invariants (pinned in `backend/tests/`)

- The classes and slopes are the manual's Tables 1 to 3, on the shared
  `twinkit.restrictions.Matrix`; every cell names its table.
- Every class line on every step is `max − max(0, h − 900) / slope`.
- The lines meet at 3,000 m, 3,042.9 m and 3,087.5 m (the last past the range).
- A4 only with no backplane and 135 W or less; A3 up to 185 W with no
  backplane and 150 W with one; rear drives hold every build to A2.
- What the extended rating buys over A2 is never negative: a build allowed A3
  is allowed A2, so above a crossing it keeps the higher A2 line.
- The 150 W to 165 W trade in the 8 x 2.5-inch cage: 5.00 °C at sea level,
  3.33 °C at 1,600 m, 0 at 3,000 m.
- Pure engine and rules (AST-checked), deterministic, every route golden.

## Sourced, summarised, interpreted

**Opened, 2026-12-10:** the manual's environmental specifications (classes,
slopes, 3,048 m) and the US product page (up to two 5th generation Xeon
Scalable, up to 28 cores; storage, risers, supplies, up to 7 fans; no price
shown).

**Summarised:** the manual's thermal restrictions page (Tables 1, 2 and 6 to
12) was read only through a summarising reader. Every cell from it is marked
"summarised" in its table field and in `sources.json`. The 225 W 4 x 3.5-inch
cells were marked "*" in the summary and are treated as not supported. Fan and
heat sink names are shown only where the summary gave them.

**The twin's readings, not Dell's words:**

- A configuration whose Table 1 or 2 maximum is below a class's (35 °C with
  rear drives, for example) is not given that class.
- A table maximum below the class (30 °C) is derated with the slope of the
  lowest class that reaches it, which is `twinkit.restrictions.slope_class`'s
  assumption.
- The build's ceiling is the best line over every class it is allowed. The
  shared `build_ceiling` takes the highest allowed class instead, which above
  3,000 m gives an A3 build a lower ceiling (27.73 °C at 3,048 m) than an A2
  build (27.84 °C). This twin does not use it for the ceiling; the owner may
  want the shared function to take the maximum.

## What it leaves out

Processor models (the tables rate by base TDP), GPUs, memory, power-supply
choice and the fan-count table beyond its mention.
