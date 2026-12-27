# DCI-213 Where a fanless thin client's heat goes, in DellThinClient: a 2 mm plastic shell spreads heat only about 6 mm from where it enters (8 % of the face does any work), so the box must be metal or vented; an aluminium top makes 88 % of it work and holds 7.7 W at a 48 °C touch limit in a 25 °C room but 3.6 W behind a warm monitor, long before the N150's 105 °C junction; and standing the vented box up cuts its air's temperature rise by 1.75 times

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

`DellThinClient` draws the Dell Pro Micro Thin Client (Q9M1260) as
"passively cooled" and "small enough to mount behind a monitor"
(`usecases.py`) and says nothing about what passive cooling allows. This
item gives the twin a physically grounded heat model of a 182 × 178 ×
36 mm fanless box (the twin's Notebookcheck dimensions) and answers three
questions a buyer actually has: how much sustained power the box can
shed, which limit binds first (a surface someone touches, or the chip),
and what mounting it behind a monitor or standing it on edge does.

The headline results, from a scratch script described below (every
material, contact and limit figure is a labelled estimate; geometry is
the twin's; Intel's figures are Intel's):

1. **The outside of the box is not the problem.** If the whole surface
   were at one temperature, 7 W would raise it only 7.9 K (flat, painted,
   ε 0.85), and radiation would carry 55 % of it.
2. **Spreading is the problem.** Heat enters the shell through a small
   contact (a 40 × 40 mm pad, estimate). In a shell of thickness t and
   conductivity k cooled at h, heat travels about 1/m = √(k t / h) before
   it is lost. Plastic (k 0.2, 2 mm): **6.3 mm**, so the face works at
   **8.1 %** of an isothermal face, and 6 W through it alone would need
   a rise of about 230 K. Aluminium (k 200, 1.5 mm): 173 mm, **88 %**.
   Steel (k 50, 0.8 mm): 52 %. A plastic fanless box has to be vented.
3. **The touch limit binds long before the junction.** Aluminium top,
   flat on a desk, 25 °C room: the hottest spot reaches a 48 °C touch
   limit at **7.7 W**; the N150's 105 °C junction (Intel) is reached at
   13.9 W with a 3 K/W die-to-shell path. In a 35 °C room, or behind a
   monitor that warms its own air by 10 K: **4.2 W flat, 3.6 W mounted
   vertically**. Intel lists the N150 at 6 W base power.
4. **Vents are a chimney, and orientation sets its height.** Stack-driven
   flow gives an outlet rise ΔT = (Q / (ρ c_p C_d A_eff))^(2/3) ·
   (T_a / (g H))^(1/3). Standing the box on edge raises the vent spacing
   from about 30 to 160 mm, which cuts the air's rise by
   (160/30)^(1/3) = **1.75 times** (57.3 to 32.0 K at 6 W and 10 cm² of
   vent in a 35 °C room).

## Motivation

Thin clients sit in closets, under desks and on the backs of monitors.
The twin's hero counter is "no user data on the device"; its weakest page
is the hardware one, where "passively cooled" is a label. No catalog item
models conduction spreading or a natural-draught chimney: DCI-072 (Rugged
12 tablet) uses natural convection and sun on a sealed shell, DCI-001 and
DCI-173 are die and heatsink networks with fans, DCI-188 is sun on a
server shell. Spreading resistance is the deciding physics for every
fanless product Dell sells, so the model should live in `twinkit` where
other twins can reuse it.

## Current state

- `DellThinClient/backend/app/anatomy.py`: form factor "182 x 178 x
  36 mm (Notebookcheck)", processors "up to 7 W (Notebookcheck)",
  "Passive · 65 W USB Type-C".
- `DellThinClient/backend/app/engine.py`: the session trace and
  `data_ledger()`; no power or temperature anywhere in the trace.
- Intel ARK (read 2026-12-11): Processor N150, 4 cores, up to 3.6 GHz,
  Processor Base Power 6 W, T_junction 105 °C. No turbo power is listed.
- Not known and not claimed: the shell material, the internal heatsink,
  the vent area and layout, the pad size, Dell's operating ambient for
  this model. Step 1 reads Dell's spec sheet and user guide for them.

## Proposed design

### Physics

**Outside surfaces.** For each face, convective h_c from standard
natural-convection correlations with air properties at the film
temperature (Incropera Table A.4, interpolated 300 to 350 K):

- vertical face, height L: Churchill and Chu,
  Nu = 0.68 + 0.670 Ra^¼ / [1 + (0.492/Pr)^(9/16)]^(4/9);
- hot face up, L = A/P: Nu = 0.54 Ra^¼ (Ra < 10^7), else 0.15 Ra^⅓;
- hot face down: Nu = 0.52 Ra^(1/5);

and radiative h_r = ε σ (T_s² + T_a²)(T_s + T_a). Both depend on T_s, so
the solve iterates (bisection on T_s for a given Q converges in about 40
steps).

**Spreading.** The top cover is an annular fin from the pad radius r₁
(equal-area disc, 22.6 mm for 40 × 40 mm) to the face's equal-area
radius r₂ (101.5 mm), with an adiabatic rim. With m = √(h / (k t)) and
θ the excess temperature, the closed form is

G_fin = 2π r₁ k t m · [K₁(m r₁) I₁(m r₂) − I₁(m r₁) K₁(m r₂)] /
[K₀(m r₁) I₁(m r₂) + I₀(m r₁) K₁(m r₂)],

plus the pad's own face h π r₁². h is iterated at the fin's mean
temperature (mean excess = η × base excess). The script checks the
Bessel closed form against a 4,000-cell finite-difference solve of
d/dr(r k t dθ/dr) = r h θ; they agree to four decimals for all four
shells.

| Shell (estimates) | 1/m | Works at, % of an isothermal face |
|---|---|---|
| PC/ABS plastic, k 0.2, 2.0 mm | 6.3 mm | 8.1 |
| steel, k 50, 0.8 mm | 63 mm | 52.2 |
| die-cast aluminium, k 96, 2.0 mm | 139 mm | 82.7 |
| aluminium, k 200, 1.5 mm | 173 mm | 88.1 |

(h = 10 W/m²K for the table.)

**Inside.** Die to pad: one resistance R_int (estimate 3 K/W, to be
replaced by a sourced or fitted figure). T_j = T_a + θ_pad + P R_int.

**Vents.** With two equal openings of area A_v in series, C_d 0.6,
A_eff = C_d A_v / √2, vertical spacing H, and mean inside excess ΔT/2:
V = A_eff √(2 g H (ΔT/2) / T_a) and Q = ρ c_p V ΔT, which gives the
closed form in the summary. The internal heatsink adds P / G_hs above the
mean air (G_hs estimate 0.35 W/K). Wall losses run in parallel and are
left out, so the vent figures are conservative.

**Transient.** One lumped capacitance C (estimate 210 J/K: a 1.5 mm
aluminium top of 131 g plus a 100 g internal heatsink) on the spreading
conductance gives τ = C / G ≈ 630 s at 6 W. A what-if burst of 15 W
(N150 turbo power is unpublished; 15 W is the twin's) from a 25 °C room
reaches the 48 °C touch limit after t = −τ ln(1 − ΔT_lim G / P) ≈
450 s, so a short burst is free and a sustained one is not.

### Results table (aluminium top, R_int 3 K/W)

| Room | Mounting | Sustained W at 48 °C hottest spot | Sustained W at T_j 105 °C |
|---|---|---|---|
| 25 °C | flat | 7.66 | 13.86 |
| 25 °C | vertical | 6.57 | 12.89 |
| 35 °C | flat | 4.16 | 12.19 |
| 35 °C | vertical | 3.62 | 11.39 |

Steel shell: 4.10, 3.73, 2.27 and 2.09 W at the touch limit. Behind a
monitor the twin treats the monitor's warmed air as a higher room
temperature (+10 K, estimate), so a 25 °C office behind a monitor reads
like the 35 °C row.

### Data model

`twinkit/thermal/passive.py` (pure):

- `Face(area_m2, orientation: "up" | "down" | "vertical", length_m,
  emissivity)`
- `Shell(k_w_mk, thickness_m, pad_radius_m, outer_radius_m)`
- `Vents(area_m2, spacing_m, discharge_coeff)`
- `PassiveBox(faces, shell, vents | None, r_int_k_w, g_hs_w_k,
  capacity_j_k)`
- `steady(box, power_w, room_c) -> {hotspot_c, mean_skin_c, junction_c,
  vent_outlet_c, split: {conv, rad, vent}}`
- `max_power(box, room_c, limit) -> W` (bisection on `steady`)
- `transient(box, power_w, room_c, t_s) -> hotspot_c`
- `bessel_i(n, x)`, `bessel_k(n, x)` by quadrature (no scipy), and
  `fin_conductance(...)` with the finite-difference check in tests.

`DellThinClient` gains `thermal.py` with three box profiles (plastic
vented, aluminium top, steel) until step 1 names the real one, and a
`/api/thermal?room=25&mount=flat|vertical|behind-monitor` endpoint.

### Algorithm for the page

For the chosen mounting and room, sweep P from 1 to 15 W, plot hotspot
and junction against P with the two limits as horizontal lines; the
binding limit is the first crossing. A second panel shows the spreading
profile θ(r) for plastic and aluminium on one axis, which is the picture
of the whole lesson.

## Implementation steps

1. Read Dell's Pro Micro Thin Client spec sheet, user guide and
   regulatory data for shell material, operating range, mounting options
   and vents; record in `sources.json`. Pick the box profile from them.
2. Write `twinkit/thermal/passive.py` with the correlations, the Bessel
   closed form and the finite-difference check; independent
   `tools/passive_tables.py` regenerates both tables above.
3. Tests: closed form against finite difference within 0.1 %; the four
   shell efficiencies (8.1, 52.2, 82.7, 88.1 % at h 10); the touch-limit
   table within 2 %; the chimney's H^(-1/3) scaling (1.75 for 160/30 mm);
   energy balance (conv + rad + vent = P) on every solve.
4. Add `thermal.py`, the endpoint and a "Where the heat goes" panel to
   the hardware page; the session trace and its golden digest stay
   unchanged.
5. Add a tour beat: "the touch limit, not the chip, sets the watts".

## Acceptance criteria

- Every number on the page is either Intel's (with source), the twin's
  geometry (Notebookcheck, as now) or an estimate labelled as one.
- `max_power` reproduces the results table to 2 % and the spreading
  table to 0.1 points.
- The behind-monitor case reads lower than flat in a 25 °C room.
- `twinkit` tests pass with no new third-party dependency.

## Effort estimate with reasoning

XL, deep reasoning: the correlations, the Bessel solution, its numerical
check, the chimney and the coupling of all three into one iterated solve
are each simple, but getting a model whose every term is sourced or
labelled, checking its limits (h depends on T, η depends on h) and
choosing honest estimates for the unknown internals takes long,
token-heavy design and verification passes. About 3 to 4 days, plus
reading Dell's documents.

## Risks

- The unknown internals (shell, pad, vents, R_int) dominate the answer.
  If Dell's documents do not name them, the page must show the three
  profiles side by side and say which is not known, not pick one.
- A 48 °C touch limit is the twin's estimate; replace it with the
  surface-temperature limit from IEC 62368-1 read from the standard, not
  from memory.
- Wall losses and internal radiation are left out of the vented case;
  they make the real box cooler, so the vented figures are conservative.

## Status history

- 2026-12-11: Proposed (08:00 ET slot). `DellThinClient` README,
  `anatomy.py`, `catalog.py`, `usecases.py` and `engine.py` read on
  `add-ai-factory-twins` 5a22ed8; Intel ARK for the N150 read 2026-12-11
  (stored copy). Tables from a deterministic scratch script (closed-form
  fin checked against finite differences). First thermal item for
  DellThinClient.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
