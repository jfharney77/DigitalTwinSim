# DCI-403 What still reaches the room from DellPowerEdgeXE8812's fanless rack: the trays' air term stays 0, but a rack boundary that includes the power shelves, the busbar and the warm outer surfaces puts about 0.3 to 0.9 kW into the room from surfaces and busbar alone, and 6 to 12.5 kW more if the shelves are air-cooled, so one unpublished fact (how the shelves are cooled) decides whether the room sees 0.3 % or 4 % of the rack's 300 kW (estimates where marked)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 500k tokens)
- **Added:** 2026-12-17

## Summary

`DellPowerEdgeXE8812` teaches an absence: no fans, so the heat ledger has
one exit. `heat_ledger()` routes every component's heat to a cold-plate
branch, `air_watts` is 0 on every step, and `liquid_watts == it_watts`
exactly. The twin is honest about its boundary: its catalog entry for the
power shelves says "the power-shelf design and its conversion efficiency
are not published, so this twin's heat ledger counts the load delivered to
the trays and leaves shelf losses outside the boundary, saying so."

This item draws the second boundary, around the rack, and works out what
crosses it into the room. Three terms do, and none of them is a component
on a tray, so the twin's one idea survives intact:

1. **Power conversion in the shelves.** The trays draw 299,880 W at full
   load (the twin's `_FULL` budget, 8,330 W a board × 36). A shelf at
   efficiency η draws P / η, so it dissipates P (1/η − 1): 6,120 W at
   98 %, 7,689 W at 97.5 %, 12,495 W at 96 % (efficiencies are estimates;
   Dell does not publish them). Whether that heat goes to air or to liquid
   depends on how the shelves are cooled, which Dell has not published for
   this rack.
2. **Busbar I²R.** At a 50 V class busbar the trays pull 5,998 A. With an
   estimated 20 µΩ end-to-end resistance and 36 evenly spaced taps fed from
   one end, the loss is 0.347 I²R = 250 W (Lemma 3); fed from the middle,
   65 W. At an 800 V class busbar the same resistance loses under 1 W,
   because the loss scales as 1 / V².
3. **Warm outer surfaces.** Sheet metal and manifolds coupled to coolant at
   35 to 50 °C lose heat to a 25 °C room by natural convection and
   radiation. Bounded above by putting every exposed surface at the mean
   coolant temperature (Lemma 2), an in-row rack loses 372 W at 32 °C
   supply and 672 W at 40 °C supply; an end-of-row rack, with one side
   exposed, 659 and 1,188 W. With a loose coupling (an estimated
   5 W/m²K from coolant to skin) the same surfaces lose 126 and 213 W.

| Case (full load, 299,880 W at the trays) | Room heat | Share of facility power |
|---|---|---|
| Shelves liquid-cooled, 40 °C supply, in-row, upper bound surfaces, 50 V busbar end-fed | 672 + 250 = 922 W | 0.30 % |
| Same, loose coupling | 213 + 250 = 463 W | 0.15 % |
| Shelves air-cooled at 97.5 %, otherwise the first row | 7,689 + 922 = 8,611 W | 2.80 % |
| Shelves air-cooled at 96 %, end-of-row, 40 °C supply | 12,495 + 1,188 + 250 = 13,933 W | 4.46 % |

Shares are of facility power (trays plus shelf and busbar losses, at
97.5 % for the first three rows and 96 % for the last).

So the room-side answer is dominated by one fact the twin does not have,
and every other term is small and bounded. The item makes that visible:
the trays' `air_watts` stays 0 (the twin's hero), and a new rack-level
`room_watts` carries the three terms with a range and a label on each.

## Motivation

- A facility engineer reading "fanless, 100 % liquid" sizes the room's air
  handling at zero for this rack. The honest number is "small, bounded,
  and set by the shelves": 0.5 to 14 kW per rack across the cases above.
  Across a 10-rack row that is 5 to 140 kW of room cooling, which is not
  zero.
- The twin's own text already names the gap. Closing it with a model whose
  every input is labelled turns "outside the boundary" into a number with
  a range, without inventing a Dell specification.
- If the shelves turn out to be air-cooled, they have fans, so
  `fans_installed = 0` describes the trays and not the rack. The twin
  should say which.
- The math (natural-convection regimes, a monotone surface-temperature
  solve, a distributed-load busbar) is reusable: `DellIR7000`,
  `DellPowerEdgeM9825`, `DellPowerEdgeXE9712` and `NvidiaKyber800VDC` all
  carry liquid-heavy ledgers with the same open boundary.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerEdgeXE8812/backend/app/engine.py`: `heat_ledger(per_board)`
  returns `(it, liquid, air)` with `air` the heat of components "with no
  branch under them, and there are none"; per-board budgets `_STANDBY`
  80 W up to `_FULL` = {standby 80, cpu 1,100, gpu 6,800, nic 350} =
  8,330 W; `BOARDS_PER_RACK = 36`; `coolant_rise_c()` from
  Q = ṁ c_p ΔT on `twinkit.fluids.DOWFROST_30V` at 40 °C and
  `DESIGN_FLOW_LPM = 450` (10.3 °C at full load). No supply temperature
  is stated anywhere in the twin.
- `models.py`: `PowerOnState` has `it_watts`, `liquid_watts`,
  `air_watts`, `fans_installed`, `flow_lpm`, `coolant_rise_c`.
- `anatomy.py`: region `power-shelves` ("Power shelves + busbar"),
  `supply-manifold`, `return-manifold`.
- `catalog.py`: the power-shelf entry quoted above (shelf losses outside
  the boundary).
- `frontend/src/components/RackView.tsx` and `PowerOnCounters.tsx` show
  the ledger. DCI-221 (Approved) adds coolant-rise tints and an air chute
  glyph to `RackView`; this item adds data, not drawing, and only one
  counter.
- No twin in the repo has a natural-convection or radiation model.
  `twinkit` has `fluids` (coolant properties) but no air properties.

## Proposed design

### Boundaries

Two control volumes, both closed exactly:

- **Tray boundary (unchanged):** `it_watts = liquid_watts + air_watts`,
  with `air_watts = 0` by construction. This is the twin's one idea and
  stays pinned.
- **Rack boundary (new):** facility power in equals heat out:

  `facility_watts = it_watts + shelf_loss_watts + busbar_loss_watts`

  `facility_watts = liquid_out_watts + room_watts`

  where `liquid_out_watts = it_watts − surface_watts + shelf_loss_liquid`
  (heat the CDU actually receives) and
  `room_watts = surface_watts + busbar_loss_watts + shelf_loss_air`.
  `shelf_loss_air + shelf_loss_liquid = shelf_loss_watts`, split by
  `shelf_cooling ∈ {"air", "liquid", "unknown"}`; for `"unknown"` the
  engine reports the range, not a point.

### Lemma 1 (shelf loss)

A converter delivering P at efficiency η draws P / η and dissipates
L(P) = P (1/η(P) − 1). With η a function of load fraction x = P / P_rated
(a published curve when one exists; otherwise a flat estimate with its
source stated), L is evaluated per step. At the twin's standby step
(36 × 80 = 2,880 W) a flat η overstates nothing useful, so the curve
matters only for the low steps; the spec carries a three-point curve
(10 %, 50 %, 100 %) as an estimate until a shelf datasheet is found.

### Lemma 2 (surface temperature, existence, uniqueness and the bound)

Model a surface patch of area A coupled to coolant at T_c through a
conductance G (W/m²K) and losing heat to room air at T_a:

  G (T_c − T_s) = [h_c(T_s) + h_r(T_s)] (T_s − T_a).

Define f(T_s) = G (T_c − T_s) − [h_c(T_s) + h_r(T_s)] (T_s − T_a) on
[T_a, T_c]. Then f(T_a) = G (T_c − T_a) ≥ 0 and
f(T_c) = −[h_c + h_r](T_c − T_a) ≤ 0. Both h_c (∝ ΔT^{1/4} laminar,
∝ ΔT^{1/3} turbulent) and h_r = ε σ (T_s² + T_a²)(T_s + T_a) are
non-decreasing in T_s, and (T_s − T_a) is increasing, so the second term
is strictly increasing and f is strictly decreasing: exactly one root,
found by bisection to 1 mK in under 40 iterations. The patch loss
q = G (T_c − T_s) A is increasing in G (the root moves toward T_c), and as
G → ∞ the root goes to T_c. **So q(∞), the loss with the skin at coolant
temperature, is a strict upper bound whatever the true coupling**, and
the twin can show the bound without knowing G.

### Natural-convection correlations (with a regime check)

Air properties at the film temperature T_f = (T_s + T_a)/2 (ν, k from a
short table, Pr = 0.71, β = 1/T_f). Rayleigh number
Ra_L = g β ΔT L³ Pr / ν².

- Vertical surfaces: Churchill–Chu,
  Nu = {0.825 + 0.387 Ra^{1/6} / [1 + (0.492/Pr)^{9/16}]^{8/27}}², valid
  for all Ra. For a 2.2 m tall face at ΔT = 12 to 20 K, Ra ≈ 1.2 × 10¹⁰
  to 1.8 × 10¹⁰, turbulent; h_c = Nu k / L ≈ 3.2 to 3.7 W/m²K.
- Hot surface facing up (rack top): Nu = 0.54 Ra^{1/4} for Ra < 10⁷,
  0.15 Ra^{1/3} above; h_c ≈ 4.1 to 4.8 W/m²K at L = 0.4 m.
- Radiation: h_r = ε σ (T_s² + T_a²)(T_s + T_a) ≈ 5.8 to 6.0 W/m²K at
  ε = 0.9 (painted steel, estimate) to surroundings at room temperature.
  Radiation is about 60 % of the surface loss, so ε matters more than the
  convection correlation; bare stainless (ε ≈ 0.15) cuts a manifold's loss
  roughly in half.

Worked values (scratch script, 25 °C room, ε = 0.9; surface areas are
estimates: front and rear 1.32 m² each, top 0.72 m², an exposed side
2.64 m²):

| Supply / mean coolant | Face, G = ∞ | Top, G = ∞ | Face, G = 5 | Top, G = 5 |
|---|---|---|---|---|
| 32 / 37.15 °C | 108.6 W/m² (143 W) | 119.5 W/m² (86 W) | 37.2 W/m² (49 W, skin 29.7 °C) | 38.2 W/m² (28 W) |
| 40 / 45.15 °C | 195.3 W/m² (258 W) | 217.3 W/m² (156 W) | 63.1 W/m² (83 W, skin 32.5 °C) | 64.9 W/m² (47 W) |

The manifolds sit inside the rear of the rack, so their loss is part of
the rear face's, not added to it; standalone, a 2 m × 80 mm return
manifold at 50.3 °C would lose 129 W painted and 64 W bare.

### Lemma 3 (busbar with distributed taps)

A busbar of end-to-end resistance R fed at one end with N equal taps at
positions k ℓ / N carries I (N − j + 1) / N in segment j, so

  P_bus = (R / N) Σ_{m=1}^{N} (I m / N)² = I² R (N + 1)(2N + 1) / (6 N²),

which tends to I² R / 3 from above. For N = 36: 37 · 73 / 7,776 =
0.3474, so 5,997.6² × 20 µΩ × 0.3474 = 249.9 W. Fed from the middle,
each half carries I/2 through R/2 with n = N/2 taps, so
P = 2 (I/2)² (R/2) (n + 1)(2n + 1) / (6 n²) = (I² R / 4) · 703 / 1,944
= 0.0904 I² R = 65.0 W. At
800 V the current is 374.9 A and the end-fed loss 0.98 W. R is an
estimate (copper bar of roughly 1,000 mm² over 2 m is about 34 µΩ, so
20 µΩ assumes a doubled bar); the spec states the cross-section it uses.

### Lemma 4 (the coolant rise barely moves)

Surface heat leaves the liquid before the CDU sees it, so
ΔT = (it_watts − surface_watts_from_liquid) / (ṁ c_p). At the upper bound
of 672 W on 299,880 W, ΔT falls by 0.22 % (10.30 to 10.28 °C), below the
one-decimal rounding of `coolant_rise_c`. The existing goldens therefore
cannot change, and a test pins that.

### Data model

`backend/app/room.py` (pure):

- `SurfaceSpec(id, area_m2, height_m, orientation: "vertical" | "up",
  emissivity, coupling_w_per_m2k | None, coolant: "supply" | "return" |
  "mean", source)`, with `None` meaning "upper bound (skin at coolant)".
- `ShelfSpec(rated_w, efficiency_curve: tuple[(x, eta)], cooling: "air" |
  "liquid" | "unknown", source)`.
- `BusbarSpec(volts, resistance_uohm, taps, feed: "end" | "middle",
  source)`.
- `RoomCase(supply_c, room_c, position: "in-row" | "end-of-row")`.
- `room_ledger(it_watts, flow_lpm, case, surfaces, shelf, busbar) ->
  RoomLedger(facility_watts, shelf_loss_watts, shelf_loss_air,
  busbar_loss_watts, surface_watts, room_watts_low, room_watts_high,
  liquid_out_watts)`.
- `PowerOnState` gains `room_watts_low`, `room_watts_high` and
  `facility_watts` (all optional, default `None`, so existing goldens are
  untouched); `air_watts` keeps its meaning and its 0.

### Algorithm

Per step: compute supply and return from the chosen supply temperature
and the step's own `coolant_rise_c`; for each surface solve Lemma 2 by
bisection (or take T_c when coupling is `None`); sum; add Lemma 1 and
Lemma 3; split shelf loss by cooling; report low and high when cooling is
`"unknown"`. Deterministic, no iteration across steps.

## Implementation steps

1. Look for Dell's PowerRack 9100 (or XE8812) site-planning material: shelf
   rating and cooling, busbar voltage, rack dimensions, maximum supply
   temperature. Record each in `sources.json`; anything not found stays an
   estimate with its basis.
2. Write `DellPowerEdgeXE8812/spec_room.md` with Lemmas 1 to 4 and the
   correlation choices, and an independent `tools/xe8812_room_tables.py`
   (its own air-property table, its own root finder) that regenerates
   every table in this spec.
3. Add an air-property table to `twinkit` (`twinkit/air.py`: ν, k, Pr at
   0 to 80 °C from one cited table) with tests against three printed rows.
4. Write `backend/app/room.py` and `tests/test_room.py` pinning: the
   uniqueness property (f strictly decreasing on a grid), q(G) monotone in
   G and q(∞) as the bound, the four table cells above to ±1 W,
   Lemma 3's 249.9 / 65.0 / 0.98 W, and the four case totals.
5. Thread the optional fields through `simulate()` with
   `shelf_cooling="unknown"` by default; add a test that `air_watts == 0`
   and `liquid_watts == it_watts` still hold on every step and that the
   golden trace is byte-identical when the new fields are excluded.
6. Show `room_watts` as a range in `PowerOnCounters` ("to the room: 0.5 to
   8.6 kW, set by how the shelves are cooled") and update the catalog's
   power-shelf entry to point at the new counter.

## Acceptance criteria

- Both ledgers close exactly on every step (tray: to the watt; rack: to
  floating-point tolerance) and `air_watts` is 0 on every step.
- The four case totals (922, 463, 8,611 and 13,933 W) and Lemma 3's three
  numbers are pinned, and regenerate identically from the independent
  tool.
- Every input that is not from a Dell document is labelled as an estimate
  in `spec_room.md` and in the counter's tooltip.
- `coolant_rise_c` is unchanged on every step (Lemma 4).

## Effort estimate

XL, deep reasoning. The arithmetic is short once settled; the cost is in
choosing and justifying correlations and their validity ranges, proving
the bound so the twin can show a number without knowing the coupling,
checking two implementations against each other, and the source hunt for
the shelves. Expect three to four days and roughly 300k to 500k tokens of
derivation and verification passes.

## Risks

- If Dell publishes that the shelves are liquid-cooled, the dominant term
  vanishes and the item's headline becomes "about 0.5 to 1 kW"; the
  design handles that by changing one field.
- Rack geometry, emissivity and the coupling conductance are estimates;
  the upper bound removes the coupling from the headline, but area and ε
  still scale it linearly.
- The busbar resistance is an order-of-magnitude estimate; at 800 V the
  term is negligible either way.
- Room air in a real hall moves (forced by neighbouring air-cooled racks),
  which raises h_c above natural convection; the spec should state that
  the model is for still air and give the forced-convection factor as a
  sensitivity.

## Status history

- 2026-12-17: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Engine figures read on `5f368ec`; convection, radiation and
  busbar tables computed by a scratch script (Churchill–Chu, upward-plate
  correlation, ε = 0.9, 25 °C room). Shelf efficiencies, areas, coupling
  and busbar resistance are estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
