# DCI-063 Where "battery health" comes from: calendar and cycle aging of a laptop pack under Dell's charge modes, so PhysicsClient's health slider becomes an output

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

`PhysicsClient` lets the reader drag a "Battery health" slider from 100 %
down to 50 %, and one lab asks them to pass with a pack at 80 %. Nothing in
the repo says how a pack gets to 80 %, or what a user can do about it.
`DellAlienware` explains Dell's charge modes (Standard, ExpressCharge,
Adaptive, Primarily AC Use, Custom) only as reasons a pack *stops
charging*, never as reasons it *lasts longer*. This item builds a
physically grounded, semi-empirical aging model of a lithium-ion laptop
pack: calendar fade driven by temperature (Arrhenius) and state of charge
(through the cell's open-circuit voltage), plus cycle fade driven by charge
throughput, depth of discharge and mean voltage, combined with a
virtual-time method so a day of mixed use can be integrated exactly. It
turns a usage profile and a charge mode into a capacity-fade trajectory,
and PhysicsClient's slider gains an "age this pack" builder that sets it.

## Motivation

- The lesson users most need about laptop batteries is counter-intuitive:
  a laptop that never leaves the dock, held at 100 % in a warm spot, can
  lose capacity as fast as one cycled daily, and Dell's Primarily AC Use
  mode exists for exactly that case. The twins mention the mode but never
  show what it buys.
- The health slider is an unexplained input. Making it an output of a
  model the reader can interrogate (why 80 %? after how long? at what
  temperature?) is the repo's own method: replace a guess with a mechanism.
- This is genuinely hard to do right: aging laws are power laws in time
  and charge, so they do not add across changing conditions; the
  temperature and voltage stresses must come from the cell chemistry; and
  the result must be honest about which constants are fitted from one
  laboratory study.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`; `main` has no client twin.

- `PhysicsClient/backend/app/models.py`: `battery_wh` and
  `battery_health_pct: int = Field(100, ge=50, le=100)`.
- `PhysicsClient/backend/app/engine.py` line 127:
  `capacity_wh = cfg.battery_wh * cfg.battery_health_pct / 100.0`; the
  pack is "just arithmetic" (runtime = Wh × η ÷ W).
- `PhysicsClient/backend/app/labs.py`: lab check `worn-pack`, "Battery
  health 80% or lower".
- `DellAlienware/backend/app/diagnostics.py`: `AC_USE_CAP_PCT = 80.0`
  from Dell KB 000123069 ("limits your battery charge to only 50-80%"),
  `TAPER_KNEE_PCT`, `PACK_CHARGE_LIMIT_C = 45.0`; the charge modes appear
  as diagnoses of a pack that will not charge to 100 %.
- `DellXPS14/backend/app/engine.py`: `BATTERY_WH_FULL = 70.0`, a day on
  battery with no aging.
- No `Arrhenius`, capacity-fade, calendar-aging or cycle-aging code exists
  on either branch. No DCI item covers batteries: DCI-028 is GPU solder
  fatigue, DCI-055 is carbon break-even, and the `future_enhancements/`
  list has no battery spec.

## Proposed design

### 1. The physics, in brief

Capacity fade in a graphite-anode lithium-ion cell is dominated by loss of
cyclable lithium into the solid–electrolyte interphase (SEI) on the anode.
Two observations give the model its shape:

- **Calendar fade** grows with storage time even with no current. SEI
  growth is limited by diffusion through the existing layer, so thickness
  grows roughly as `t^z` with `z` between 0.5 (pure diffusion) and 1; field
  fits on NMC cells give `z ≈ 0.75`. The rate rises with temperature
  (Arrhenius) and with state of charge, because a fuller cell holds the
  anode at a lower potential, where electrolyte reduction is faster.
  Open-circuit voltage is a better stress variable than SOC because it is
  closer to the anode potential that drives the reaction.
- **Cycle fade** grows with charge passed through the cell. Cracking and
  re-forming of the SEI as particles swell and shrink scales with depth of
  discharge; mean voltage over the cycle adds the same potential stress as
  storage. Fits give fade proportional to `Q^0.5` in charge throughput `Q`.

The model superposes the two (`fade = cal + cyc`), the standard
semi-empirical form; the risks section says where that breaks down.

### 2. The equations

Following the functional form of Schmalstieg et al., "A holistic aging
model for Li(NiMnCo)O2 based 18650 lithium-ion batteries", Journal of
Power Sources 257 (2014) 325–334, which the implementer must re-read and
cite with page numbers before any constant is used:

```
calendar:  L_cal(t) = α(V, T) · t^0.75            t in days
           α(V, T)  = (a1·V − a0) · 1e6 · exp(−E/T)     V in volts, T in kelvin
cycle:     L_cyc(Q) = β(V̄, DOD) · Q^0.5          Q in Ah through one 2.05 Ah cell
           β(V̄, DOD) = b2·(V̄ − V0)^2 + b1 + b3·DOD
health     H = 1 − L_cal − L_cyc
```

The constants as remembered while writing this spec, **illustrative until
checked against the paper**: `a1 = 7.543`, `a0 = 23.75`, `E = 6976 K`,
`b2 = 7.348e-3`, `V0 = 3.667`, `b1 = 7.60e-4`, `b3 = 4.081e-3`.

Consequences worth checking in tests, independent of the exact constants:

- `E = 6976 K` is an activation energy of `E·R = 6976 × 8.314 = 58.0
  kJ/mol`; calendar fade roughly doubles per 10 °C near room temperature
  (`α(40 °C)/α(30 °C) = 2.09`).
- `α` is linear in `V` and vanishes at `V = a0/a1 = 3.149 V`, below any
  real storage voltage, so lowering the hold voltage from 4.20 V to 4.00 V
  cuts the calendar rate by `(7.543·4.00−23.75)/(7.543·4.20−23.75) = 0.83`.
- `β` is minimised at `V̄ = 3.667 V`, so shallow cycles around mid charge
  wear least.

### 3. Mapping a pack to the cell model

A laptop pack is several cells in series and parallel. The model works per
cell and maps the pack's use onto it:

- **Throughput** in cell terms: `Q_cell = (Ah through the pack / pack
  nominal Ah) × 2.05`, that is, equivalent full cycles times the
  reference cell's capacity. This assumes each cell sees the same relative
  current, true for a balanced pack.
- **Voltage** from SOC through an OCV table for the pack's chemistry
  (illustrative NMC values: 100 % → 4.20 V, 90 % → 4.08 V, 80 % → 4.00 V,
  60 % → 3.85 V, 50 % → 3.78 V, 20 % → 3.60 V), to be replaced by a
  published OCV curve.
- **Temperature** is the pack's, not the room's: PhysicsClient already
  computes internal heat and a skin temperature; the aging builder takes a
  pack temperature per segment, defaulting to the twin's own figures for
  docked, lid-closed and mobile use.

### 4. Integrating mixed use: the virtual-time method

Power laws do not add over changing conditions: one day at 30 °C and one
at 40 °C is not `α30·1^0.75 + α40·1^0.75`, because the second day starts
on a thicker SEI. The model therefore advances fade, not time. For a
segment of duration `Δt` at stress `α_i`, with fade so far `L`:

```
t_eq = (L / α_i)^(1/0.75)          the time at α_i that would give L
L'   = α_i · (t_eq + Δt)^0.75
```

and likewise for cycling with `Q_eq = (L_cyc / β_i)^2`. This is exact for
constant conditions (it reproduces the closed form) and is the usual
"cumulative damage" treatment for sub-linear aging laws. A day is a list of
segments (hours docked at a held SOC, hours mobile at a mean voltage,
cycles with a depth); the builder applies the day `days` times.

Checked while writing this spec: the stepped integration reproduces the
closed form to the printed precision (5.439 % after one year at 4.00 V and
30 °C, both ways).

### 5. Charge modes as segment generators

Each Dell charge mode maps to how the day's segments are generated, never
to new physics:

| Mode | Docked hold | Notes |
|---|---|---|
| Standard | 100 % | full charge, held while docked |
| ExpressCharge | 100 % | adds a higher C-rate on recharge; the model treats rate as out of scope (risk below) |
| Primarily AC Use | between 50 % and 80 % | Dell KB 000123069 as cited in `DellAlienware`; the builder lets the reader pick within Dell's range and defaults to 80 % |
| Adaptive | learns the routine | modelled as holding mid charge and topping to 100 % shortly before the usual unplug time; the builder states it is an approximation of Dell's undisclosed algorithm |
| Custom | user start/stop | hold at the stop threshold, cycle between the two |

### 6. Worked table (illustrative constants, computed while writing this spec)

Fade after one, three and five years, with calendar and cycle parts, for a
pack at 30 °C unless stated:

| Profile | 1 y | 3 y | 5 y | Reaches 80 % |
|---|---|---|---|---|
| A. Standard, docked 24/7 at 100 %, 50 shallow cycles a year | 91.6 % (6.7 + 1.7) | 81.7 % (15.3 + 2.9) | 73.7 % (22.5 + 3.8) | 3.4 y |
| B. Primarily AC Use, held at 80 % | 93.2 % (5.4 + 1.3) | 85.3 % (12.4 + 2.3) | 78.9 % (18.2 + 3.0) | 4.6 y |
| C. Primarily AC Use, held at 50 % | 94.9 % (4.0 + 1.1) | 88.9 % (9.2 + 1.9) | 84.0 % (13.5 + 2.5) | 6.9 y |
| D. Standard, docked lid closed at 40 °C | 84.3 % (14.0 + 1.7) | 65.1 % (31.9 + 2.9) | 49.4 % (46.8 + 3.8) | 1.4 y |
| E. Mobile: one 100→20 % cycle a day, 16 h at 100 % | 83.3 % (6.2 + 10.4) | 67.7 % (14.2 + 18.1) | 55.8 % (20.8 + 23.4) | 1.4 y |
| F. Mobile, Adaptive-style top-up just before unplug | 85.2 % (4.4 + 10.4) | 71.9 % (10.0 + 18.1) | 61.9 % (14.7 + 23.4) | 1.7 y |

The lessons the table carries, which the tests must pin as inequalities
rather than numbers (so they survive re-fitted constants):

1. Holding lower extends life for a docked laptop (C > B > A at every age).
2. Heat matters more than charge level: ten degrees (D against A) costs
   more than the whole gain from Primarily AC Use (B against A).
3. For a mobile user, cycling dominates and the charge mode saves a
   smaller share of the loss: at three years F loses 13 % less than E
   (28.1 against 32.3 points), while B loses 20 % less than A (14.7
   against 18.3 points).

### 7. Data model

```python
class AgingSegment(CamelModel):
    kind: Literal["hold", "cycle"]
    hours: float = 0           # hold
    soc_pct: float = 0         # hold
    temp_c: float = 25
    cycles: float = 0          # cycle, per day
    dod: float = 0             # 0-1
    mean_soc_pct: float = 50   # cycle, converted to V̄ through the OCV table

class AgingProfile(CamelModel):
    charge_mode: Literal["standard", "express", "primarily-ac", "adaptive", "custom"]
    days: int
    segments: list[AgingSegment]          # one representative day
    ac_hold_pct: float = 80               # Primarily AC Use, 50-80
    custom_start_pct: float | None = None
    custom_stop_pct: float | None = None

class AgingResult(CamelModel):
    health_pct: float
    calendar_loss_pct: float
    cycle_loss_pct: float
    monthly: list[float]                  # health at each month end
    years_to_80: float | None
```

`twinkit/battery_aging.py` holds the pure functions (`alpha`, `beta`,
`ocv`, `advance_calendar`, `advance_cycle`, `age_pack`) and a
`CELL_MODELS` dict keyed by source, so a second fitted model (for example
an LFP study) can be added as data.

### 8. Where it shows up

- `PhysicsClient`'s BuildPanel gets "Age this pack…": pick a profile and
  years; the result sets `battery_health_pct` (rounded, still bounded 50 to
  100) and shows the calendar and cycle split beside the slider.
- A lab: "Same laptop, two owners" (profiles A and B), with the question
  "how many more months to 80 %?".
- `DellAlienware`'s Primarily AC Use explanation links to the aging view,
  replacing "a battery-care mode" with the number of months it buys at the
  pack temperature the twin computes.

## Implementation steps

1. Write `docs/spec_battery_aging.md`: re-read Schmalstieg 2014 (and one
   independent study, such as Naumann et al. on LFP calendar and cycle
   aging) for the forms and constants with page references; choose and
   cite an OCV curve; settle how the reference cell's 2.05 Ah maps to a
   laptop pack.
2. Write `twinkit/battery_aging.py` with the virtual-time integrator and
   tests: closed form equals stepped form under constant conditions; fade
   is monotone non-decreasing; `α` doubles per about 10 °C; the three
   lesson inequalities.
3. Pin the worked table above with the re-checked constants (numbers will
   move; the inequalities must not).
4. Add `AgingProfile` and `/api/age` to PhysicsClient, the BuildPanel
   control and the lab.
5. Link DellAlienware's charge-mode diagnosis to it.
6. Add every constant to `sources.json` with its source and an "estimated"
   flag where it is.

## Acceptance criteria

- With constant conditions the integrator matches the closed form to 1e-9
  relative.
- Health is monotone non-increasing in days, temperature and hold SOC, and
  in cycles per day, for every profile the builder can make (property
  tests).
- The three lessons hold as inequalities with the cited constants.
- PhysicsClient's existing tests pass unchanged with the slider at its
  default; the "age this pack" path only sets the slider.
- Every constant shown in the UI names its source and says "fitted to one
  laboratory study of 18650 NMC cells" or its replacement.

## Effort estimate with reasoning

XL, about four days, **Deep reasoning (~400k to 700k tokens)**: the
derivation document needs the papers read closely, the constants re-checked,
the OCV curve chosen and the pack mapping argued (a day of careful reading
and arithmetic); the integrator and its property tests are small but must
be proven exact (half a day); calibrating the charge-mode generators and
pinning the table (half a day); PhysicsClient UI, lab and the DellAlienware
link (a day); review and source records (half a day). The token load is in
re-deriving and cross-checking, not typing.

## Risks

- **Fitted constants from one study.** The model's numbers describe one
  cell type in one laboratory. The UI must say so and the tests must pin
  lessons, not figures.
- **Superposition** of calendar and cycle fade ignores their interaction
  (cycling also ages by time); the paper accepts it, and the spec must say
  so.
- **Charge rate and low temperature** are out of scope: fast charging and
  charging below about 10 °C cause lithium plating, which this model cannot
  show. ExpressCharge therefore looks identical to Standard here; the UI
  must say that rate effects are not modelled rather than imply
  ExpressCharge is free.
- **Adaptive** is Dell's undisclosed algorithm; the model only approximates
  its intent and must label it.
- **Health reporting** in real laptops is a fuel-gauge estimate, not a
  measured capacity; the twin should not compare its output to a reader's
  own laptop reading without that caveat.
- The order of segments within a day changes the virtual-time result
  slightly; the spec should quantify it and fix one canonical order.

## Status history

- 2026-12-06: Proposed. PhysicsClient, DellAlienware and DellXPS14 read on
  `add-ai-factory-twins` at `dd881af`; the worked table and the closed-form
  check were computed while writing this spec with the illustrative
  constants above.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/aging.py and AgingPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
