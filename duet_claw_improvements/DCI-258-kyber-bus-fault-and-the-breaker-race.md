# DCI-258 A short on NvidiaKyber800VDC's 800 V bus, and the race the breaker runs: the bus capacitors ring into the fault at V/L = 800 A per microsecond toward a first peak of about 40 kA at 90 µs, a solid-state breaker that trips at 2,500 A and opens 2 µs later stops it at about 4.1 kA with about 8 J in the loop's inductance whatever the capacitance, a breaker that takes milliseconds lets all 1,280 J out, and the 54 V bus's own capacitors cannot even reach twice its rated current (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens: deriving and checking the RLC closed forms, the trip-and-delay algebra, a sensitivity study over C, L, R and delay, an independent ODE check, and careful sourcing of what NVIDIA and OCP say about protection)
- **Added:** 2026-12-12

## Summary

The Kyber twin says, in its README and anatomy, that high-voltage DC's
honest cost is that "there is no current zero to help a breaker", and
that NVIDIA's 2026 white paper expects moulded-case circuit breakers
(MCCBs) first and solid-state circuit breakers (SSCBs) later. It never
shows *why* that matters. This item adds a **fault page** that answers
one question with a physically grounded model: when the 800 V bus is
shorted next to the rack, how much current and energy reach the fault
before each kind of breaker opens?

The answer comes from a series RLC circuit (the bus capacitance
discharging through the loop's inductance and resistance into a bolted
fault) and one observation: **an SSCB's opening current is set by the
rise rate V/L and its own delay, not by how much capacitance stands
behind it.** So an SSCB turns a kilojoule problem into a few-joule
problem, and a mechanical breaker that takes milliseconds does not.

Every circuit value below is an **estimate** (NVIDIA has published no
bus capacitance, loop inductance or breaker timing for Kyber); the twin
must say so, and the lesson holds across the sensitivity range.

## Motivation

- It explains the twin's own claim with numbers a reader can move.
- It connects two existing pieces: the swing page's capacitors (DCI-043),
  which store energy on purpose, and the protection stage on the map,
  which must survive that stored energy in a fault.
- It shows the counter-intuitive 54 V result: at 18,519 A of normal
  current, the low-voltage bus's capacitors cannot make a fault look
  bigger than a heavy load, which is a different protection problem.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaKyber800VDC/backend/app/engine.py`: the power path at the rated
  megawatt; `busbar_loss_watts`; `BUS_VOLTS` 800; busbar 1,250 A against
  18,518.5 A at 54 V; the insulation check and precharge as the longest
  stage.
- `backend/app/crosssection.py` (DCI-041): busbar loss 258 W against
  3,822 W at the megawatt, so the 800 V busbar's resistance at rated
  current is 258 / 1,250² = 0.165 mΩ.
- `backend/app/swing.py` and `swing_presets.py` (DCI-043): the capacitor
  layer (time constant 16 ms, estimate), a ±5 % bus window (estimate),
  and NVIDIA's 1,200 J of storage per supply as the twin's catalog
  states it.
- `backend/app/anatomy.py`: protection text (MCCBs first, SSCBs later,
  insulation and residual-current monitoring); no fault model, no
  breaker timing anywhere.

## Model

**Circuit.** At t = 0 a bolted fault closes across the bus at the rack.
The bus capacitance C, charged to V, discharges through the loop
inductance L and total resistance R (busway, connections, capacitor ESR,
fault). The rectifier behind it is current-limited and slower; it is
added as a separate term (below).

    L di/dt + R i + q/C = 0,  q(0) = C V,  i(0) = 0

With α = R / 2L, ω0 = 1/√(LC), ζ = α/ω0 = (R/2)√(C/L) and, for ζ < 1,
ωd = √(ω0² − α²):

    i(t) = (V / (ωd L)) e^(−αt) sin(ωd t)
    t_peak = atan(ωd / α) / ωd
    di/dt at t = 0 = V / L

The characteristic impedance Z0 = √(L/C) sets the undamped peak V/Z0.

**SSCB.** It trips when i reaches I_trip and interrupts after a delay
τ_d (detection filtering plus gate turn-off). While i ≪ the peak, i ≈
(V/L) t, so

    t_trip ≈ I_trip L / V
    I_open ≈ I_trip + (V / L) τ_d
    E_L = ½ L I_open²   (the energy the breaker's snubber or surge
                         arrester must absorb, plus a small part of ½CV²)

Neither expression contains C. That is the central result.

**Mechanical breaker (MCCB).** Opening takes milliseconds (estimate:
5 to 10 ms), many times the ring period 2π/ωd, so the capacitor's first
loop runs to completion. Energy delivered ≈ ½ C V² (less what is left
on C after the first loop), and I²t of the first loop ≈ ∫ i² dt over a
half period. The rectifier then feeds the fault at its current limit
I_lim until the breaker opens: I²t_rect ≈ I_lim² t_open.

**54 V counterfactual.** The same algebra with V = 54 V and the 54 V
bus's rated current. The question there is whether the capacitive peak
V/Z0 even exceeds the breaker's trip threshold.

## Results (estimates)

Base case: V = 800 V, C = 4 mF (1,280 J at 800 V, near NVIDIA's 1,200 J
per supply), L = 1 µH (a few metres of busway out and back), R = 5 mΩ,
I_trip = 2,500 A (twice the 1,250 A rated), τ_d = 2 µs. From a
deterministic Euler integration (10 ns step), checked against the
closed form:

- Rise rate 800 A/µs; Z0 = 15.8 mΩ, ζ = 0.16.
- Unprotected first peak **40.4 kA at 90 µs** (closed form 40.4 kA at
  90 µs); first-loop I²t about 162,000 A²s; 1,280 J in the capacitors.
- SSCB: trips at about 3.1 µs, opens at **5.2 µs at 4.08 kA**,
  ½ L I² = **8.3 J**, I²t about 29 A²s.
- MCCB at 10 ms: the full first loop (40 kA peak) plus rectifier
  follow-on at an estimated 1.5 × rated: about 35,000 A²s more.

Sensitivity over C and L (R = 5 mΩ, SSCB as above):

| C | L | Unprotected peak | at | SSCB opens at | I_open | ½LI² |
|---|---|---|---|---|---|---|
| 2 mF | 0.5 µH | 40.4 kA | 45 µs | 3.6 µs | 5.63 kA | 7.9 J |
| 2 mF | 1 µH | 30.4 kA | 66 µs | 5.2 µs | 4.07 kA | 8.3 J |
| 2 mF | 2 µH | 22.5 kA | 95 µs | 8.3 µs | 3.28 kA | 10.8 J |
| 4 mF | 0.5 µH | 52.6 kA | 62 µs | 3.6 µs | 5.64 kA | 7.9 J |
| 4 mF | 1 µH | 40.4 kA | 90 µs | 5.2 µs | 4.08 kA | 8.3 J |
| 4 mF | 2 µH | 30.4 kA | 131 µs | 8.3 µs | 3.29 kA | 10.8 J |
| 8 mF | 0.5 µH | 66.7 kA | 83 µs | 3.6 µs | 5.64 kA | 8.0 J |
| 8 mF | 1 µH | 52.6 kA | 123 µs | 5.2 µs | 4.08 kA | 8.3 J |
| 8 mF | 2 µH | 40.4 kA | 181 µs | 8.3 µs | 3.29 kA | 10.8 J |

Quadrupling C raises the unprotected peak by 30 to 80 % and the stored
energy fourfold, and leaves the SSCB's opening current unchanged to
three figures. More inductance lowers I_open (slower rise) but raises
½LI² slightly, because I_open falls more slowly than L rises.

Delay matters most (C = 4 mF, L = 1 µH):

| τ_d | Opens at | I_open | ½LI² |
|---|---|---|---|
| 1 µs | 4.2 µs | 3.30 kA | 5.4 J |
| 2 µs | 5.2 µs | 4.08 kA | 8.3 J |
| 5 µs | 8.2 µs | 6.39 kA | 20.4 J |
| 10 µs | 13.2 µs | 10.12 kA | 51.2 J |

54 V, same C and L: the capacitive first peak is only **2.7 kA**,
against a rated current of 18,519 A. An overcurrent trip at twice rated
(37 kA) never sees it; the fault current is whatever the 54 V shelves
deliver at their own current limit. At 54 V the capacitors store
(54/800)² = 0.46 % of the energy per farad, so the hazard is different
in kind: low energy, enormous normal current, and a fault that looks
like a load.

## Data model

- `FaultCircuit(volts, cap_f, loop_h, ohms)` with each field tagged
  `source`, `derived` or `estimate` (the busbar resistance part is
  derived from the twin's own 0.165 mΩ).
- `Breaker(kind: "sscb" | "mccb", trip_amps, delay_s)`.
- `FaultStep(t_s, amps, cap_volts, energy_to_fault_j, inductor_j)`.
- `FaultResponse(circuit, breaker, steps, peak_amps, peak_s, open_s,
  open_amps, inductor_j_at_open, i2t, energy_to_fault_j,
  counterfactual_54v)`.

## Algorithm

1. Closed form for i(t) and v_C(t) (underdamped branch; critically and
   over-damped branches implemented and tested for completeness).
2. Trip time: solve i(t) = I_trip by bisection on [0, t_peak] (i is
   monotonic there); open time t_trip + τ_d; I_open = i(t_open) from the
   closed form, not the linear approximation (the table above agrees
   with the approximation to within 1 %).
3. I²t by Simpson's rule on the closed form up to t_open (or the first
   current zero for the unprotected case).
4. Rectifier follow-on: I_lim² × (t_open − t_first_zero) when the breaker
   is slower than the first loop.
5. A test integrates the ODE independently (RK4, 10 ns) and requires
   agreement to 0.5 %.

## Implementation steps

1. Read NVIDIA's 800 VDC white paper (2026) and OCP's LVDC white paper
   v1.1.0 for any figure on bus capacitance, breaker type or timing,
   fault current or arc-fault detection; record what is found in
   `sources.json` and keep everything else as estimates.
2. Write `backend/app/fault.py` (pure) and `tests/test_fault.py`: the
   closed form against RK4; I_open independent of C to 0.1 %; E_L grows
   with τ_d; the 54 V peak below twice rated in the base case.
3. Add `GET /api/fault?cap=&loop=&delay=&breaker=` returning
   `FaultResponse`; presets `base`, `slow-sscb`, `mccb`, `54v`.
4. Frontend `FaultPage.tsx`: the current trace on a log time axis
   (1 µs to 10 ms), the trip threshold, the open marker, the energy
   ledger (capacitor, fault, inductor), and sliders for C, L and delay.
5. Tour beat: "the breaker's race is against V/L, not against the
   capacitor".

## Acceptance criteria

- Every circuit value shows its tag; no estimate is presented as
  NVIDIA's.
- The closed form and the independent integration agree to 0.5 % on
  every preset.
- The SSCB's opening current varies by less than 0.1 % when C is
  changed by a factor of four.
- The power-path trace and its golden are unchanged.

## Effort estimate with reasoning

XL (3 or more days): the physics is small but must be exact in all three
damping regimes, the sensitivity tables must be pinned and explained,
and the sourcing pass over NVIDIA's and OCP's protection text is slow.
Token-heavy because of the derivations and checks.

## Risks

- No published Kyber circuit values; the page rests on estimates and
  must lead with that.
- A real fault has an arc with its own voltage, which lowers the current;
  the bolted fault is the worst case and should be called that.
- SSCB behaviour (current limiting before opening, surge arrester
  clamping) is richer than a trip-plus-delay; the model is a lower bound
  on what the device must handle, and the copy says so.
- Safety: the page explains a hazard; it gives no procedure and says
  that real protection design follows the standards and the vendor.

## Status history

- 2026-12-12: Proposed (20:00 ET slot). Twin constants read from
  `NvidiaKyber800VDC` at `add-ai-factory-twins` (`5f368ec`): 800 V,
  1,250 A, busbar loss 258 W; NVIDIA's 1,200 J per supply as the twin's
  catalog states it. All circuit values and breaker timings are
  estimates; the tables come from a deterministic scratch integration
  checked against the closed form.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
