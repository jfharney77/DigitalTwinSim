# DCI-367 Dell Pro 7 Rechargeable Compact Keyboard and Mouse (KM746) twin: a keyboard that runs on a supercapacitor, where Dell's "3 months" and "five seconds for a full day" fix about 0.2 Wh in the cell, the five seconds hold only for a cell left at its cut-off (from 0 V the first 110 s or so go into reaching it), and the cell's own leakage takes about a sixth of the run time (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

Dell sells a keyboard and mouse pair that has no battery: each runs on a
rechargeable supercapacitor. Every client twin in the suite stores energy
in a lithium cell (or, in DCI-307's KM555, in primary AA and AAA cells),
where energy is capacity × a nearly flat voltage. A supercapacitor's
energy is ½CV², its voltage falls the whole way down, the electronics stop
at a cut-off voltage well above zero, and it leaks on its own. Those three
facts explain both of Dell's claims and the one case where the five-second
charge does nothing.

## Product facts (dell.com US product page, stored copy retrieved 2026-11-07, read 2026-12-16)

- Dell Pro 7 Rechargeable Compact Keyboard and Mouse, KM746 (mouse MS746),
  Dell Price $89.99, Add to Cart shown.
- "Battery Included: N.A (Supercapacitor Rechargeable)"; "the longest run
  time among rechargeable supercapacitor-powered keyboards and mice."
- Run time: keyboard up to 3 months; mouse 1.5 months in the marketing
  copy, 2 months in the spec table (the page disagrees with itself).
- "Turbo charge in just five seconds for a full day's use." Charging port
  USB Type-C. No full-charge time, no capacitance, no voltage, no current.
- Dell Secure Link USB receiver (WR3, USB-A) plus Bluetooth 6.0; 2.4 GHz.
- Mouse up to 6,000 dpi (400 minimum, 1,600 default), optical.
- Keyboard 512.5 g, 14.21 × 4.78 × 0.82 in; mouse 79.45 g.
- 71 % post-consumer recycled plastic; 3-year limited hardware warranty
  with Advanced Exchange.
- **To confirm:** the cell's capacitance and voltage window from the User's
  Guide or a teardown, the charge current, and which mouse figure is right.

## Worked model (scratch prototype; every constant an estimate)

Keyboard average draw. 0.6 mW while typing with the link up, 30 µW asleep
(estimates), typing 25 % of an 8-hour day five days a week: average
**63.9 µW**. Boost converter from the cell, 85 % (estimate). Cell window
2.7 V full to a 1.0 V cut-off (estimate for a single EDLC cell with a boost
converter). Leakage as a resistor, 10 µA at 2.7 V, so 270 kΩ (estimate).

- **Energy the claim needs.** Solving for the capacitance that gives
  exactly 90 days: about **223 F**, usable ½C(2.7² − 1.0²) ≈ **700 J
  (0.195 Wh)**. Without leakage the same cell would run 108 days, so the
  cell's own leakage costs about 18 days, **a sixth of the run time**.
- **The five-second claim.** One day of use is about 7.8 J (load and
  leakage). From the cut-off, 5 s at constant current I adds
  ½C((1.0 + 5I/C)² − 1.0²): **5.1 J at 1 A (0.65 day), 10.2 J at 2 A
  (1.31 days), 15.5 J at 3 A (2.0 days)**. So "a full day in five seconds"
  needs about 1.5 A or more into the cell, which USB-C at 5 V provides.
- **The exception.** A keyboard that stopped in use sits at its cut-off, so
  the five seconds work. One left unused drains through its leakage toward
  0 V (time constant RC ≈ 698 days in this model, so from 1.0 V to 0.1 V in
  about 4.4 years; real cells fall faster at first). From near 0 V, the
  first **C·1.0 V / I ≈ 112 s at 2 A** only lift the cell to its cut-off,
  and a 5-second charge yields nothing usable.
- **Full charge.** From the cut-off at 2 A: C(2.7 − 1.0)/I ≈ 3.2 minutes;
  from 0 V, 5.0 minutes (constant current, ignoring the taper near 2.7 V).
- **The mouse.** The optical sensor draws more (estimate 0.25 to 0.4 mW
  average). With the same window, Dell's 1.5 or 2 months implies a smaller
  cell or a higher draw; the twin shows both mouse figures and the
  capacitance each implies at a chosen draw.

The ½CV² curve is the teaching shape: the energy below the 1.0 V cut-off
is only 1.0²/2.7², about 14 % of a full cell, so the cut-off wastes little
energy, yet it takes 37 % of the full charge time (1.0 of 2.7 V at
constant current) to climb back to it from empty.

## Motivation

This is the suite's first device whose energy store is a capacitor, not a
battery, and Dell's two claims are exactly the two quantities the physics
separates: stored energy (months) and charge acceptance (seconds). It also
pairs with DCI-363 (PERC 13's supercapacitor ageing) as the consumer side
of the same component.

## Current state

- Not modeled on either branch: no KM746, MS746 or supercapacitor client
  device in any twin (searched `add-ai-factory-twins` at `5f368ec` and
  `main` at `651374e`).
- Closest: DCI-307 (KM555, primary cells, years of life) and DCI-305 (a
  shared lithium charge model in C-rate). Neither covers ½CV², a cut-off
  voltage or leakage.
- Template candidates: `DellProPlusEarbuds` (accessory twin, day
  trace) via `scripts/new_twin.py`.

## Proposed design

1. `DellProKM746/backend/app/cell.py` (pure): `usable_j(C, vmax, vmin)`,
   `runtime_days(C, load_w, eta, r_leak)` (closed form per step or a fixed
   10-minute integration), `turbo_j(C, v0, i, seconds)`,
   `time_to_cutoff_s(C, v0, vmin, i)`, `fit_capacitance(target_days, …)`.
2. `engine.py`: a trace of one keyboard's quarter: full charge, weeks of
   typing (voltage falling along ½CV²), the cut-off, a 5-second turbo and a
   day of typing, then a drawer for a year and a 5-second charge that
   gives nothing, then a full charge. Counters: cell volts, joules usable,
   days left at the current rate, joules lost to leakage so far, seconds to
   cut-off.
3. A claims panel: Dell's two claims, each with the constants it implies,
   and the mouse's two conflicting figures side by side.
4. Every constant in `CONSTANTS` with `estimated=True` and its reason;
   Dell's figures with the product-page source.

## Implementation steps

1. Re-read the KM746 page live and look for the User's Guide or spec sheet
   (capacitance, voltage, charge current, charge time); record in
   `sources.json`.
2. `new_twin.py DellProKM746 --template DellProPlusEarbuds`; write
   `cell.py` with tests pinning 223 F, 700 J, 108 / 90 days, 5.1 / 10.2 /
   15.5 J, 112 s and 3.2 / 5.0 minutes for the stated constants.
3. Engine, anatomy (cell, boost converter, receiver radio, key matrix),
   tour, use cases; register the twin.
4. If the guide gives real cell figures, re-pin with them and keep the
   fitted values as the "implied by the claim" row.

## Acceptance criteria

- `usable_j` and `runtime_days` reproduce the pinned values; runtime with
  zero leakage exceeds runtime with leakage on every input.
- The trace's 5-second charge from the cut-off adds more than one day's
  energy at the default current, and from 0.05 V adds zero usable joules.
- Every Dell figure cites the product page; every other number is marked
  estimated in the UI.

## Effort estimate

L (1 to 2 days): a new twin from a template with a small closed-form
energy module; most of the time is the anatomy, tour copy and the claims
panel.

## Risks

- Dell publishes no cell data; until the guide is found the twin shows
  capacitance implied by the claim, not a measured value, and says so.
- Real EDLC self-discharge is faster in the first days (charge
  redistribution) than a single resistor shows; the drawer step is
  labelled illustrative.
- The page's two mouse figures disagree; the twin shows both rather than
  picking one.

## Status history

- 2026-12-16: Proposed (catalog run, 12:00 ET slot, started from the
  channel). dell.com US page read through a stored copy retrieved
  2026-11-07; every computed figure from a scratch prototype of the
  formulas above with the stated estimated constants.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
