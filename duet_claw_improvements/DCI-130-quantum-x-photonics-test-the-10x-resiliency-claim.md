# DCI-130 Test NVIDIA's "10x resiliency" in NvidiaQuantumXPhotonics: port-hours lost a year from the part counts, and the engine failure rate the claim needs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

The twin repeats NVIDIA's claim of ten times better network resiliency for
co-packaged optics and says, correctly, that it is "a vendor claim with no
published baseline". The twin already has every count needed to say what
the claim depends on: 18 laser modules (ELS) of 8 lasers, each failure 8
ports; 24 optical sub-assemblies (OSA) of 3 engines, each failure 6 ports
with no faceplate repair; against 72 twin-port pluggable modules of 8
lasers, each failure 2 ports.

This item adds one measure, **expected port-hours lost per switch per
year**, and a closed form for each design:

```
pluggable:  E_pl  = 72 · (8 λ_L + λ_e) · 2 (T_w + T_s)
CPO lasers: E_els = 144 λ_L (T_w + 8 T_s) + 18 λ_c · 8 (T_w + T_s)
CPO engines: E_osa = 72 λ_eng · (6 T_osa + 144 T_swap)
```

(failure rates per hour; λ_L per laser, λ_e the rest of a pluggable module,
λ_c an ELS's own electronics, λ_eng per engine; T_w the wait for a
technician, T_s a faceplate swap, T_osa the time six ports stay dark before
the switch is replaced, T_swap the time the whole switch is out). A failed
CPO laser darkens its own port until the swap and all eight of its module's
ports during the swap, which is why its term is T_w + 8 T_s.

With illustrative rates (λ_L 50 FIT, λ_c 50 FIT, T_w 4 h, T_s 0.5 h; one
FIT is one failure per 10⁹ hours), three findings:

1. **Lasers alone give about 4x, not 10x.** With λ_e = 150 FIT the laser
   terms give 3.12 against 0.79 port-hours a year, a ratio of 3.96. The
   claim needs the pluggable's non-laser electronics (the DSP and drivers
   CPO deletes) to fail about 1,000 FIT a module before the laser side
   alone reaches 10x (ratio 10.08).
2. **The engines decide.** If an OSA failure means six ports dark for 72
   hours and then the switch out for 2 hours (the twin's own assumption
   that the repair is not a faceplate job), each engine FIT costs 0.454
   port-hours a year. CPO is no better than pluggable above **5.1 FIT per
   engine** (λ_e 150), **15.8** (λ_e 1,000) or **28.3** (λ_e 2,000), and
   reaches 10x only below **1.3 FIT per engine** even with the least
   reliable pluggables here.
3. **What a repair policy is worth.** Cutting the dark wait from 72 h to
   24 h raises the parity line to 8.6, 26.3 and 47.1 FIT per engine.

So the claim is plausible only if co-packaged engines are about as
reliable as the board they sit on and pluggable electronics are not; the
twin can say exactly that, with a slider for each rate.

## Motivation

- The twin's steady step quotes "10x resiliency" and its fault steps show
  the two blast radii, but nothing connects them. The connection is
  arithmetic on counts the engine already pins.
- The finding that the claim lives or dies on the engine failure rate and
  the OSA repair policy is the kind of honest, checkable statement the
  suite's `VERIFICATION.md` files exist to make.
- It pairs with DCI-126, which draws the 8, 6 and 2 on the map.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaQuantumXPhotonics/backend/app/engine.py`: `ELS_MODULES = 18`,
  `LASERS_PER_ELS = 8`, `OSAS_PER_PACKAGE = 6`, `ASIC_PACKAGES = 4`,
  `ENGINES_PER_OSA = 3`, `PORTS_PER_MODULE = 2`, `CF_LASERS_PER_LANE = 1`;
  `ports_per_els()` 8, `ports_per_osa()` 6, `ports_lost(path, unit)`; the
  `laserswap` step (8 ports, faceplate FRU, at most 30 minutes with the
  slot empty, NVIDIA service) and the `enginefault` step (6 ports, the twin
  assumes the switch leaves service); the steady step's copy quotes 10x as
  NVIDIA's and unbaselined.
- `port_minutes_lost` exists on `LightState`; no rate, year or expectation
  is computed anywhere in the twin.
- DCI-033 (FEC cliff) is about one link's signal health, not about part
  failure; it does not overlap.

## Proposed design

1. **`NvidiaQuantumXPhotonics/backend/app/availability.py`** (pure):
   `Rates` (λ_L, λ_c, λ_e, λ_eng in FIT; T_w, T_s, T_osa, T_swap in hours),
   `expected_port_hours(path, rates)` built from the engine's own count
   functions (so the counts are never retyped), `ratio(rates)`,
   `engine_fit_for(target_ratio, rates)` (the break-even, linear in λ_eng),
   and `sensitivity(rates)` (each rate's share of E).
2. **Constants:** every rate and time is an estimate with its reason in
   `constants.py`; the module says so and the UI labels the result
   illustrative.
3. **Trace:** a `resiliency` step after `steady` with fields
   `portHoursPerYear`, `cfPortHoursPerYear`, `resiliencyRatio` and
   `engineFitForTenX`; the narration states finding 2 in one sentence.
4. **A use-case panel** with four sliders (λ_e, λ_eng, T_osa, T_w) and the
   ratio, drawing the parity and 10x lines on a λ_eng axis.

## Implementation steps

1. Look for published field failure rates (pluggable optics FIT, laser
   FIT, co-packaged engine reliability) and cite any found; otherwise keep
   the estimates and say so.
2. Write `availability.py` with tests: the closed forms against a
   brute-force sum over the engine's own unit lists; the four numbers in
   the summary (3.12, 0.79, 3.96, 10.08) and the break-even table to two
   decimals; ratio monotone decreasing in λ_eng.
3. Add the step with the twin's invariants and regenerate the golden
   digest with a note; add the panel.
4. Update `VERIFICATION.md`: the 10x claim is tested against a stated
   model, with the break-even engine rate.

## Acceptance criteria

- With the default estimates the twin shows E_pl 3.12, E_els 0.79 and the
  parity line 5.1 FIT per engine.
- Setting λ_eng to 0 and λ_e to 1,000 FIT shows a ratio of 10.1.
- Every count in the formulas comes from the engine's count functions.
- The step's copy names every rate as an estimate.

## Effort estimate

M (about 4 to 6 hours): the rate search (1.5 h), the module and tests
(1.5 h), the step and panel (2 h).

## Risks

- No primary source gives these failure rates; the item's value is the
  structure and the break-even, not the percentages.
- Port-hours treat every port alike; in a rail-optimised fabric eight ports
  dark at once on one switch may stall a job that two ports would not, so
  blast radius has a cost beyond its mean (a variance term, left for a
  later item).
- Laser failures in an ELS may be covered by raising the other lasers'
  output (The Register's report); NVIDIA's manual describes nothing of the
  kind, so the twin keeps the manual's reading.

## Status history

- 2026-12-08: Proposed (12:00 ET slot). Counts read on `8a5be8a`; tables
  from a script (in /tmp, not kept).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing availability.py, resiliency.py, constants.py and ResiliencyPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
