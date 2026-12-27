# DCI-332 Alienware Aurora (ACT1250) twin: Dell ships the RTX 5060 Ti build on a 500 W Platinum supply where NVIDIA asks for 600 W, and with the processor's own 182 W limit the budget closes at about 422 W, 84 % of the supply (estimate), while the RTX 5080 builds need about 602 W and cannot be on that supply

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-15

## Summary

The Alienware Aurora (model ACT1250) is Dell's current mid-size gaming
desktop, below the Area-51 tower that `DellAlienwareArea51` already
models. Neither branch models it: the only mention is a review quote in
`DellAlienwareArea51` comparing the Area-51 with "previous Aurora
desktops".

The twin's one idea: **a supply rating is a budget, and a known build can
close it where a card maker's generic figure cannot.** NVIDIA lists
"Required System Power" of 600 W for the RTX 5060 Ti, a figure for any
system it cannot see. Dell ships that card with a 500 W Platinum supply.
With the Core Ultra 7 265F's published 182 W maximum turbo power and the
card's 180 W total graphics power, the 12 V load at both limits is about
422 W (estimate), so the supply runs at about 84 % with about 78 W to
spare. The same arithmetic shows the RTX 5080 builds (360 W card) need
about 602 W, more than 500 W, so they must ship with a different supply,
which the page does not list.

## Sources (read 2026-12-15)

- **dell.com US product page**, "Alienware Aurora Gaming Desktop", model
  ACT1250 (dell.com stored copy dated 2026-12-09): starting at
  **$2,329.99**; Add to Cart and Buy Now present, with a "Sold Out" and a
  "technical issue" notice. Processors: Intel Core Ultra 7 265F (20
  cores, 1.8 to 5.3 GHz) or Core Ultra 9 285K (24 cores). Graphics:
  GeForce RTX 5060 Ti 16 GB GDDR7, RTX 5070 or RTX 5080. Base build:
  "500W Platinum Rated PSU & Clear Side Door", "Air Cooler", 16 GB
  (2 × 8 GB) DDR5 up to 5600 MT/s, 1 TB Gen4 QLC SSD. Dimensions
  418.00 × 197.00 × 458.40 mm (height × width × depth), maximum weight
  15.37 kg. Six listed builds from $2,329.99 to $4,679.99; only the base
  build has a full spec list, so no supply or cooler is given for the
  RTX 5070 and 5080 builds. The page's review summary mentions "liquid‑
  cooled operation" and a gallery file name contains "240mm", while the
  base build says "Air Cooler"; the twin models the base build's air
  cooler and records the conflict.
- **NVIDIA, GeForce RTX 5060 family page:** RTX 5060 Ti 16 GB, Total
  Graphics Power 180 W, Required System Power 600 W, one 8-pin or a 300 W
  12V-2x6 cable (Founders Edition or reference figures).
- **NVIDIA, GeForce RTX 5080 page:** Total Graphics Power 360 W, Required
  System Power 850 W.
- **Intel ARK, Core Ultra 7 265F:** Processor Base Power 65 W, Maximum
  Turbo Power 182 W, 20 cores, up to DDR5 6400 MT/s.
- **80 PLUS Platinum (115 V internal):** 90 % at 20 % load, 92 % at 50 %,
  89 % at 100 % (to re-read from the programme's table when building).

Not on any page read, so not modelled as fact: the Aurora's fan count
and sizes, the cooler's rating, the supply's form factor (ATX or
ATX12VO), its protection settings, and the Core Ultra 9 285K's power
figures (read Intel ARK before adding the 285K builds).

## Motivation

The suite has the Area-51 (850 W Gold or 1,500 W Platinum on ATX12VO, an
RTX 5090) at the top of the gaming range, and no mainstream desktop. The
Aurora is where a buyer meets the gap between a card maker's
"required system power" and a builder's chosen supply, a question every
desktop buyer asks. It also gives DCI-333 its first real supply to model.

## Current state

- No `DellAlienwareAurora` directory on `add-ai-factory-twins`
  (`5f368ec`) or `main` (`651374e`); no catalog item names the ACT1250.
- `DellAlienwareArea51/backend/app/engine.py` holds the nearest pattern:
  published limits as constants (`CPU_TDP_W`, `GPU_PEAK_W`), a
  `REST_PEAK_W = 75` marked illustrative, and an air-balance ledger.
- `twinkit` has no shared supply-efficiency helper; `twinkit/tests/
  test_sensitivity.py` perturbs a `psu_efficiency` fraction only.

## Proposed design

**Budget, on every step of the trace:**

```
cpu_12v   = cpu_package_w / vrm_eff          (vrm_eff 0.90, estimate)
dc_load   = cpu_12v + gpu_board_w + rest_w   (rest_w 40 W, estimate)
headroom  = psu_rated_w − dc_load            (hero counter, ≥ 0)
load_frac = dc_load / psu_rated_w
eta       = platinum(load_frac)              (piecewise linear, 3 points)
wall_w    = dc_load / eta
psu_heat  = wall_w − dc_load
```

`rest_w` = board and chipset 10, two DIMMs 8, SSD 6, fans 8, USB and
lighting 8 (all estimates, named in the engine).

**Worked numbers (estimates):**

| Case | CPU 12 V | GPU | Rest | DC load | Of 500 W | Efficiency | Wall | Supply heat |
|---|---|---|---|---|---|---|---|---|
| Gaming (CPU about 90 W package) | 100 | 180 | 40 | 320 W | 64 % | 91.2 % | 351 W | 31 W |
| Both at their limits | 202 | 180 | 40 | 422 W | 84 % | 89.9 % | 469 W | 47 W |
| RTX 5080 build at both limits | 202 | 360 | 40 | 602 W | 120 % | n/a | n/a | n/a |

So the twin can say plainly: 500 W covers the 5060 Ti build with about
78 W of sustained headroom (estimate); NVIDIA's 600 W keeps about 178 W
more for systems it cannot see; and a 5080 build at both limits is about
102 W over 500 W, so it needs another supply (the page does not say
which).

**Trace phases:** `off → standby → post → desktop → game-load →
cpu-burst → both-limits → done`, with the hero counter
`headroomWatts` (never negative on the shipped build) and a second
counter `buildsWithoutAListedSupply` (2: the RTX 5070 and 5080 builds,
because the page lists no supply for them).

**Views:** `TowerView` (the 418 × 197 × 458.4 mm case drawn to scale,
about 37.7 L as a bounding box, which is not Dell's volume figure),
a `BudgetBar` that closes CPU + GPU + rest + headroom to 500 W, and an
efficiency curve with the operating point riding it.

## Implementation steps

1. Re-read the dell.com page live (the copy read here is dated
   2026-12-09) and Dell's ACT1250 owner's manual or setup and
   specifications guide for the supply options per graphics card, the
   cooler, fans and the supply's form factor; read Intel ARK for the
   285K.
2. Scaffold `DellAlienwareAurora/` from the house template (pure engine,
   `twinkit` models, ports from `ports.json`).
3. Write `engine.py` with the budget above and the three-point Platinum
   curve; property tests: `dc_load == cpu_12v + gpu + rest` exactly,
   `wall == dc_load / eta`, headroom ≥ 0 on the shipped build, and the
   5080 case flagged as over a 500 W supply.
4. Write `anatomy.py` with sourced regions only and `sources.json`.
5. Frontend: `TowerView`, `BudgetBar`, efficiency curve; Learn and
   CustomerSetup links only if John wants them.

## Acceptance criteria

- Every published figure in the engine carries its source; every
  estimate is named as one.
- The trace's budget closes exactly on every step and the 422 W / 84 %
  / 469 W row is reproduced from the constants.
- The two builds without a listed supply are counted, not modelled.
- Tests and `npm run build` pass; the twin registers in `ports.json`.

## Effort estimate

L (1 to 2 days): a new twin with a small engine, anatomy and three views;
the time is mostly scaffolding, sourcing and the views, not the
arithmetic.

## Risks

- Dell may ship different supplies by region or build; the twin models
  the US base build only and says so.
- The 40 W rest and 90 % VRM figures move the headroom by tens of watts.
  The views label them as estimates, and DCI-333 adds the millisecond
  question the steady budget cannot answer.
- The page's own air-versus-liquid conflict: model the base build's air
  cooler and keep the conflict in the README.

## Status history

- 2026-12-15: Proposed (catalog run, 08:00 ET slot). dell.com page read
  through a stored copy dated 2026-12-09; NVIDIA and Intel pages read the
  same day. Budget computed with a scratch script.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
