# DCI-143 How fast a static HUD really ages on the Alienware 39 OLED: a stretched-exponential emitter, aging that grows with brightness to the 1.7 power, a compensation that spends drive headroom, and the day burn-in becomes visible

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

`DellAlienwareOLED39` keeps a **linear** wear ledger: each zone books
nit-hours (luminance × hours), and a zone is "worn" at
`WEAR_BUDGET_NIT_HOURS = 3,000,000` (the engine's own illustrative "10,000
hours at 300 nits"). Linear wear says a 250-nit HUD ages 250/60 ≈ 4.2
times faster than a 60-nit scene, and that compensation (the dark-screen
cycle) resets an "uncompensated spread" without any cost.

Measured OLED aging is not linear in brightness, and compensation is not
free. This item replaces the ledger with a physically grounded model:

1. **Luminance decay at constant drive** follows a stretched exponential,

       L(t) / L₀ = exp(−(t / τ)^β),   0 < β ≤ 1,

   the form widely fitted to OLED lifetime data (β an estimate, 0.6 here).
2. **Brightness acceleration:** τ falls with drive as a power law,

       τ(L) = τ_ref · (L_ref / L)^n,

   with n an estimate (1.5 to 1.9 is the range usually reported; 1.7
   here). Temperature enters as an Arrhenius factor
   exp((E_a / k)(1/T − 1/T_ref)), E_a an estimate (0.4 eV).
3. **Variable stress** is handled by accumulating equivalent damage (the
   time-transformation principle): D = ∫ dt / τ(L(t), T(t)), with
   efficiency η = exp(−D^β). A zone's state is one number, D, and the
   order of bright and dim hours does not matter beyond it.
4. **Compensation** keeps the zone's luminance on target by raising its
   drive by 1/η. That extra drive is extra stress, so

       dD/dt = (1 / τ_ref) · (L_target / (L_ref · η(D)))^n,

   and the panel has a finite drive headroom h (an estimate, 15 %).
   Compensation is invisible until η falls to 1 / (1 + h), i.e. until
   D* = (ln(1 + h))^(1/β). After that the zone falls behind its
   neighbours, and burn-in becomes **visible** once its luminance deficit
   passes a contrast threshold c (an estimate, 2 % for a HUD edge on
   mid-grey).

For a zone held at constant L the compensated life has a closed form,

    T(L) = τ_ref · (L_ref / L)^n · ∫₀^{D*} exp(−n · D^β) dD,

so it scales exactly as L^(−n). Calibrating T(300 nits) = 10,000 h (the
twin's own budget, so the new model agrees with the old at that one point)
gives, at 40 °C panel temperature:

| Zone luminance | Linear ledger (today) | n = 1.7 | n = 1.5 | n = 1.9 |
|---|---|---|---|---|
| 60 nits (dark scene) | 50,000 h | 154,000 h | 112,000 h | 213,000 h |
| 250 nits (HUD) | 12,000 h | 13,600 h | 13,100 h | 14,100 h |
| 300 nits (full white) | 10,000 h | 10,000 h | 10,000 h | 10,000 h |
| 550 nits | 5,450 h | 3,570 h | 4,030 h | 3,160 h |
| 1,300 nits (HDR highlight) | 2,310 h | 830 h | 1,110 h | 620 h |

What the twin then says that the linear ledger cannot:

- **The HUD-to-scene gap is 11.3 times, not 4.2.** At 4 hours a day the
  HUD zone exhausts its compensation headroom in about 9.3 years; the
  scene zones around it would take about 106. Brightness differences are
  amplified, so the static bright element is what ages the panel unevenly.
- **Bright highlights are much costlier than nit-hours say.** A 1,300-nit
  highlight held in one place lives 830 h on this model against 2,310 on
  the ledger: the limiter that caps a large window at 300 nits is also a
  lifetime device.
- **Compensation has a cost.** With h = 15 %, β = 0.6, n = 1.7, the zone
  reaches its compensation limit after 0.864 of the time it would take to
  lose the same efficiency undriven (the integral above over D*). The
  cycle measures and corrects; the correction itself ages the pixel.
- **Visible is later than exhausted.** After headroom runs out the drive
  is pinned at (1 + h), and the deficit grows from 0 to 2 % in about
  3,100 more hours at 250 nits (785 days at 4 h a day), because β < 1
  makes late decay slow. The twin can show both dates: "compensation
  limit" and "visible".
- **Temperature matters.** A zone 5 °C warmer (45 °C against 40) has 0.79
  of the life, on E_a = 0.4 eV.
- **Why tandem panels last longer.** A two-stack tandem emitter makes the
  same nits with each stack at about half the current density, so on this
  model it lives about 2^n ≈ 3.2 times as long. The twin's README already
  names the panel as tandem; this is the arithmetic behind it.

Every constant (β, n, h, E_a, c, the calibration) is an estimate, labelled
as such; none is a Dell or LG Display figure.

## Motivation

- The twin's lesson is "an emitter ages with the light it has made", and
  its own docstring calls the wear rates illustrative. The linear ledger
  gets the direction right and the size wrong exactly where it matters to
  a buyer: bright, static content.
- Burn-in is the question every OLED buyer asks. A model that answers "how
  many years at my hours and my HUD brightness, and what do pixel shift,
  dark mode and a lower brightness buy" is a durability twin, the kind of
  physically grounded model the catalog's deep-reasoning slots exist for.
- No existing item, `TWIN_IMPROVEMENTS.md` entry or
  `future_enhancements/` spec models OLED aging; the twin itself appears
  nowhere in the catalog.

## Current state

- `DellAlienwareOLED39/backend/app/engine.py` (782 lines):
  `WEAR_BUDGET_NIT_HOURS = 3_000_000.0`; `zone_wear` (nit-hours per zone
  of a 3 × 4 grid), `lead_zone`, `uncompensated_spread` (max − min
  nit-hours since the last compensation), `pixel_shift_active`,
  `compensation_running`, `compensation_cycles` on `SimState`.
- Engine run (8a5be8a): after the 3-hour HUD step the HUD zone `px-r3c1`
  holds 862.7 nit-hours against 235 to 315 for the rest; spread 627.7;
  the compensate step sets the spread to 0 and leaves the ledger alone.
- `MonitorView.tsx` (227 lines) paints zones by `zone_nits` and marks the
  lead zone.

## Proposed design

### Data model

- New pure module `backend/app/aging.py`:
  - `AgingParams` (frozen dataclass): `beta`, `n`, `headroom`, `ea_ev`,
    `t_ref_c`, `l_ref_nits`, `calib_hours`, `visible_deficit`, each with a
    `source` string ("estimate", with the range used in the sensitivity
    sweep).
  - `ZoneAge`: `damage` (D, dimensionless), `drive` (multiplier ≥ 1),
    `efficiency` (η), `deficit` (fraction of target luminance missing).
  - `tau_ref(params)` solved once from the calibration by the closed form.
  - `step(zone: ZoneAge, nits, hours, panel_c, params) -> ZoneAge`:
    integrates dD/dt with the compensated drive (RK4 on D, step ≤ 1 % of
    D's scale), clamps drive at 1 + h, then lets the deficit grow.
  - `life_hours(nits, panel_c, params)`: the closed form above, for the
    tables and the tests.
  - `hours_to_visible(nits, panel_c, params)`: exhaustion time plus the
    post-exhaustion time to `visible_deficit`.
- `SimState` gains `zone_damage`, `zone_headroom_left` (fraction of h
  remaining), `zone_deficit`, `visible_burn_in` (bool, exists to be
  false on the session) and `years_to_limit` (for the lead zone at a
  stated daily-hours assumption).
- The old `zone_wear` nit-hours stay as the "light delivered" ledger:
  energy and light are still one number counted twice, as the README
  says. Only the "worn" judgement moves to `aging.py`.

### Algorithm notes

- Panel temperature per zone: the twin has no thermal field. Use one
  panel temperature per phase (estimate) plus an optional +5 °C for the
  bottom row near the electronics, both labelled; the Arrhenius factor
  multiplies the stress rate.
- Pixel shift: model as spreading a HUD edge's stress over a band 2s
  pixels wide (s = shift amplitude, estimate). This does not change a
  zone's D; it raises the visibility threshold for an edge, since a ramp
  is less visible than a step. Expose it as a multiplier on c with a
  stated estimate (e.g. 1.5 ×), not as a reduction in aging.
- Sub-pixel colour: an optional extension keeps D per primary with τ_ref
  multipliers (blue shortest, estimates) so white HUD aging shows as a
  colour shift. Out of the first cut unless the design pass finds it
  cheap.
- Property tests: D monotone non-decreasing; η in (0, 1]; drive in
  [1, 1 + h]; deficit zero while drive < 1 + h; life_hours exactly ∝
  L^(−n) at fixed T; the calibration point returns 10,000 h.

### Lessons and UI

- A new scenario `years-of-hud` that compresses years into steps
  (cycle_cost dwell), showing the HUD zone's headroom draining and the
  two dates.
- `MonitorView` gains a small headroom pip per zone (fill = headroom
  left), coloured by the shared palette.
- Counterfactual line in the counters: "linear ledger says X years".

## Implementation steps

1. Design pass: write `DellAlienwareOLED39/AGING.md` with the derivation
   above, the closed form, the post-exhaustion integral, and the
   parameter table with the literature ranges for β and n labelled
   "typical published range", re-computed by a script
   `tools/oled_aging_tables.py` that prints every table in this spec.
2. `aging.py` with the property tests and the pinned table rows (60, 250,
   300, 1,300 nits at n = 1.7).
3. Wire into the engine; keep the existing session's numbers for light,
   watts and nit-hours unchanged (golden digest note for the new fields).
4. The `years-of-hud` scenario and its tour step.
5. Sensitivity: add β, n, h, E_a to DCI-050's estimate sweep so the
   lesson "HUD gap ≫ linear" is shown robust across n in 1.5 to 1.9.
6. UI pips and counters.

## Acceptance criteria

- `life_hours(300) == 10,000` h at the reference temperature, and the 60,
  250 and 1,300-nit rows match the table to 1 %.
- The HUD-to-scene life ratio is (250/60)^n, asserted for n in {1.5, 1.7,
  1.9}.
- On the existing session `visible_burn_in` is false on every step and
  the old ledger's numbers are unchanged.
- In `years-of-hud`, the HUD zone reaches its compensation limit before
  any other zone, and `visible` comes after `limit` by the post-exhaustion
  time the closed form gives.
- Every new constant has a `source` of "estimate" and a sweep range.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens). The derivation, the variable-
stress formulation, the compensation feedback (an ODE whose rate depends
on its own state) and the post-exhaustion visibility each need careful
checking, and the parameter story must be honest about which numbers are
literature ranges and which are the twin's. Implementation after that is
about two days.

## Risks

- Manufacturers do not publish β, n or headroom for this panel; the twin
  must present the model as a mechanism with ranges, never as a burn-in
  date for the product.
- The calibration point (10,000 h at 300 nits) is the twin's own
  illustrative budget; moving it scales every date but not the ratios,
  which are the lesson. The copy must lead with ratios.
- Real panels also use logo detection, dimming of static regions and
  longer refresh cycles; these are mitigations the model can add later as
  stress multipliers, and should be named as left out.

## Status history

- 2026-12-09: Proposed (00:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing aging.py, years.py and AgingPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
