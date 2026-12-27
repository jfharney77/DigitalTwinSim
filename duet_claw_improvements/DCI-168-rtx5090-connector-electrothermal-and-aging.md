# DCI-168 The RTX 5090's six pins over time: an electro-thermal and aging model of the 12V-2x6 connector, where heat-driven wear evens the pins out, the whole plug can still run away, and only a near-open contact gives der8auer's 22 A

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

`NvidiaGeForceRTX5090/backend/app/engine.py` has a static current divider
(`pin_currents`): six contacts in parallel, current in proportion to
conductance, and two illustrative cases (six 6.0 mΩ contacts; two at 1 mΩ
and four at 11 mΩ). It leaves out the wire, the supply-end contact, the
ground return, temperature and time. This item replaces the single divider
with a coupled model and works out what it predicts:

1. **With the wire in the path, the twin's "uneven" case gives 10.7 A on
   the good pins, not 22 A.** A 0.6 m 16 AWG conductor is about 7.9 mΩ, so
   each path is contact + wire + supply-end contact, and the 1 mΩ / 11 mΩ
   spread is diluted. To reproduce der8auer's pattern (over 22 A in two
   wires) four paths must be nearly open. That is a statement about the
   failure: it is mechanical (contacts that barely touch), not a modest
   spread of good contacts.
2. **A single degrading contact cannot heat itself without limit.** With
   the total current fixed, a contact's own heat peaks when its resistance
   equals the other paths in parallel plus the rest of its own path,
   r* ≈ 17.9 mΩ here, at about 488 mW, 1.33 times its even-share 367 mW.
3. **Heat-driven aging evens the pins out rather than splitting them.**
   The terminal's temperature is set more by its wire than by its contact,
   and a worse contact carries less current, so its wire runs cooler. In the
   scratch model the worse pin's terminal rises 0.18 K per added mΩ and
   the others 0.54 K: the worse pin ages slower. Even sharing is a stable
   equilibrium of the aging dynamics.
4. **The whole plug can still run away together.** Uniform aging raises
   every contact's resistance, which raises heat, which speeds aging
   (Arrhenius). This positive feedback has a finite blow-up time, closed
   form below. The time depends on an uncalibrated rate constant, so the
   twin shows the shape and the sensitivity, never a date.
5. **Current crowding is what hurts, and the wire is where it shows.** With
   k of 6 paths open the others carry I/(6−k): 9.4, 11.7, 15.6, 23.5 A for
   k = 1 to 4. A 16 AWG wire in free air has a thermal-runaway current
   (its own resistance rises with temperature faster than it can shed heat)
   of about 40 A with the estimates below; with 5 paths open the last wire
   carries 46.9 A and has no steady state.

## Motivation

The twin's honest half says the card measures only the total, so uneven
pins are invisible. It shows a snapshot of unevenness but cannot say how a
connector gets there, whether it gets worse on its own, or what part of the
path gets hot. The public argument about this connector is exactly that
question, so a twin that answers it from physics, with its guesses
labelled, is worth the long design pass.

## Current state

- `engine.py`: `CARD_TGP_W = 575`, `SLOT_AT_FULL_W = 12` (illustrative),
  `RAIL_VOLTS = 12`, `POWER_PINS = 6`, `PIN_RATING_A = 9.2` (Intel ATX 3.1
  design guide), `PINS_MONITORED_INDIVIDUALLY = 0`; `pin_currents()` is
  the divider over contact milliohms only; `SHARING_CASES` holds "even"
  (6.0 × 6) and "uneven" (1, 1, 11, 11, 11, 11).
- `scenarios.py`: the half-seated plug (sense pins open, no power).
- `frontend/src/components/CardView.tsx`, `PowerCounters.tsx`: draw the six
  pins and the input plane; `sharing` is a table.
- No temperature, wire, aging or ground-return model anywhere in the twin;
  `twinkit/` has no contact model. DCI-163 (PoE cable heat) is a
  different twin and a bundle-of-cables problem.

## The model

### Network

Supply plane at 12 V, six 12 V paths, card plane; six ground paths back.
Path i on the 12 V side has resistance

  R_i = r_c,i(T_c,i) + r_w(T_w,i) + r_p,i

with card-end contact r_c, wire r_w = r′·ℓ (16 AWG: r′ = 13.17 mΩ/m at
20 °C, ℓ = 0.6 m, so 7.9 mΩ), supply-end contact r_p. Resistances rise
with temperature, r(T) = r₀(1 + α(T − 25 °C)), α = 0.00393 /K for copper
(contact constriction resistance scales with the metal's resistivity, so
the same α is a first approximation; to be checked for the terminal
alloy). The load draws I = 563/12 = 46.9 A (575 W card, 12 W through the
slot). The ground side is an independent divider of the same form with
its own contacts.

Currents: I_i = I · G_i / Σ_j G_j, G_i = 1/R_i.

### Heat

Contact heat P_c,i = I_i² r_c,i. Wire heat per metre q_i = I_i² r′(T_w,i).
Temperatures (lumped, all estimates to be bounded):

  T_w,i = T_a + θ_w q_i                         (θ_w ≈ 12 K·m/W, 16 AWG in free air)
  T_c,i = T_a + θ_s P_c,i + θ_m Σ_{j≠i} P_c,j + κ (T_w,i − T_a)

θ_s ≈ 20 K/W (terminal in its nylon cavity), θ_m ≈ 4 K/W (neighbour
coupling), κ ≈ 0.7 (share of the wire's rise that reaches the terminal by
conduction). T_a = 35 °C inside a case. Every constant here is an
estimate; step 3 of the implementation bounds each from a source or a
published measurement, and the sensitivity sweep (DCI-050's tool) reports
which conclusions survive their ranges.

### Aging

Each contact's resistance creeps by stress relaxation and film growth:

  dr_c,i/dt = A · exp(−E_a/k_B · (1/T_c,i − 1/T_ref))

with E_a in 0.5 to 0.9 eV (to be narrowed from the terminal maker's data or
the literature on tin and gold over nickel contacts), T_ref = 60 °C, and A
uncalibrated. Mating cycles add a step increase per insertion (the
connector's rated mating cycles, to be read from the PCIe CEM / ATX 3.1
text).

## Results to derive and prove

**Lemma 1 (peak self-heating).** Fix the total current I and all paths but
i. Let G_o be the other paths' total conductance and R′ the rest of path
i (wire plus supply-end contact). Then P_c,i(r) = r I² / (1 + G_o(r +
R′))² is maximised at r* = 1/G_o + R′ with P_max = I² / (4 G_o (1 + G_o
R′)). Proof: differentiate; the numerator of dP/dr is 1 + G_o(R′ − r).
With five even paths of 6 + 7.9 + 6 = 19.9 mΩ, G_o = 0.251 /mΩ, R′ =
13.9 mΩ: r* = 17.9 mΩ, P_max = 488 mW, against 367 mW at the even share.

**Lemma 2 (crowding).** If k paths open, each remaining equal path carries
I/(6 − k). Wire rise with self-heating: ΔT = θ_w q₀ / (1 − α θ_w q₀),
q₀ = (I/(6−k))² r′. No steady state when α θ_w q₀ ≥ 1, i.e. above
I_run = (α θ_w r′)^(−1/2) ≈ 40.1 A per wire. Table (estimates as above):

| paths open | current per remaining wire | wire rise |
|---|---|---|
| 1 | 9.4 A | 15 K |
| 2 | 11.7 A | 24 K |
| 3 | 15.6 A | 46 K |
| 4 | 23.5 A | 132 K |
| 5 | 46.9 A | none (runaway) |

**Theorem 1 (the electro-thermal fixed point exists and is unique below
I_run).** The map T ↦ T_a + Θ·P(R(T)) is a contraction when
the loop gain α(θ_w q_i + θ_s P_c,i + θ_m Σ_{j≠i} P_c,j) < 1 for every
i (to be proved with the explicit Jacobian, including the current
redistribution terms), show positive temperature coefficients
push current towards cooler paths (∂I_i/∂T_i < 0), and give the
iteration count for 10⁻⁶ K tolerance.

**Theorem 2 (even sharing is stable under thermal aging when the wire
dominates the terminal's heat).** Linearise the aging ODE at equal r. A
contact slightly worse than the rest loses current, so its contact heat
rises by ∂P_c/∂r (positive below r*) while its wire heat falls. The
spread decays exactly when

  θ_s ∂P_c,i/∂r_i + κ θ_w ∂q_i/∂r_i < θ_s ∂P_c,j/∂r_i + θ_m (...) + κ θ_w ∂q_j/∂r_i,

i.e. the worse pin's terminal warms less than the others'. With the
estimates the scratch model gives dT_c,worse/dr = 0.18 K/mΩ against
0.54 K/mΩ for the others: stable. Find the boundary in (θ_s, κθ_w) and
say which side published measurements put the real connector on.

**Theorem 3 (collective blow-up).** With all contacts equal at r(t), T =
T₀ + β r with β = θ_s I²/36 + 5θ_m I²/36 (contact share) and linearised
Arrhenius γ = E_a/(k_B T_ref²): dr/dt = A′ e^{γβ r}, so
r(t) = −(1/γβ) ln(e^{−γβ r₀} − γβ A′ t) and the blow-up time is
t* = e^{−γβ r₀} / (γβ A′). The scratch run (A chosen only so that a
6 mΩ contact gains 6 mΩ in five years at 60 °C) diverges after about
5.6, 4.1 and 3.2 years for E_a = 0.5, 0.7 and 0.9 eV. These dates mean
nothing until A is calibrated; the ratio t*(E_a)/t*(0.7 eV) and the
dependence on I² are the result.

**Corollary (what the uneven pattern needs).** With the wire included,
two paths at 1 + 7.9 + 6 mΩ and four at 11 + 7.9 + 6 mΩ give 10.7 A and
6.4 A. In a divider the ratio of currents is the inverse ratio of path
resistances, so 22 A against about 2 A needs the bad paths about 11 times
the good ones: with good paths near 15 mΩ, roughly 160 mΩ or more, against
the twin's 11 mΩ contacts. That is a contact that barely touches. Pin it
as a table over the good path's resistance.

## Data model

```python
class PinPath(BaseModel):
    pin: int
    card_contact_mohm: float
    supply_contact_mohm: float
    wire_mohm: float
    amps: float
    contact_watts: float
    wire_watts_per_m: float
    terminal_c: float
    wire_c: float

class ConnectorState(BaseModel):      # one per aging sample
    years: float
    paths: list[PinPath]              # 12 V side; ground side mirrored
    max_pin_amps: float
    pins_over_rating: int
    runaway: bool                     # no fixed point
    assumptions: list[str]            # every estimate and its range

class AgingCase(BaseModel):
    id: Literal["even", "one-worn", "reseated-badly", "uniform-hot"]
    ea_ev: float
    samples: list[ConnectorState]
```

## Algorithm

1. `solve(paths, I, T_a)`: damped fixed-point iteration on temperatures;
   report `runaway` when an iterate exceeds a bound or the contraction
   test fails (Theorem 1 gives the test).
2. `age(case, years, dt)`: explicit Euler on dr/dt with the solved
   temperatures each step; step size from the stiffness estimate; stop at
   `runaway`.
3. `sweep()`: E_a, θ_s, θ_w, κ over their ranges; report which of results
   1 to 5 hold across the whole box.

All pure, seeded, no IO, in `NvidiaGeForceRTX5090/backend/app/contact.py`,
with the existing `pin_currents()` kept for the trace so every digest stays
unchanged; the new tables ride in the response as `connector`.

## Implementation steps

1. Write `NvidiaGeForceRTX5090/spec_contact.md` with Lemmas 1 and 2,
   Theorems 1 to 3 and the corollary, each proved, and every table
   re-computed by an independent `tools/rtx5090_contact_tables.py`.
2. Read the PCIe CEM 5.1 / ATX 3.1 text for contact resistance limits, the
   temperature-rise test (30 K?) and rated mating cycles; read one
   terminal maker's datasheet (Molex Micro-Fit+ or Amphenol Minitek
   Pwr) for plating and contact resistance.
3. Bound θ_s, θ_w and κ from one published thermal measurement of the
   connector at known current (der8auer's and Igor's Lab's are the
   candidates) and the NEC/chassis-wiring ampacity of 16 AWG; narrow E_a
   from contact-aging literature; record each with page or figure numbers.
4. Implement `contact.py`, the four aging cases and the sweep; property
   tests: currents sum to I; ∂I_i/∂r_i < 0; Lemma 1's maximiser matches a
   grid search; runaway exactly above the closed-form I_run with no
   contact terms.
5. Add a "Pins over time" panel to the use-case page: a small multiple of
   pin currents and terminal temperatures against years, with the
   assumptions list always visible, behind an unchanged trace.

## Acceptance criteria

- Every number on the panel traces to the spec, a cited source, or an
  assumption listed beside it.
- The four results hold in tests; the sweep's table says which survive
  the whole parameter box.
- `wattsDrawnAboveSensedLimit` and `pinsMonitoredIndividually` are
  unchanged on every step; golden digests of the trace unchanged.

## Effort estimate with reasoning

XL, deep reasoning. The code is a few hundred lines; the work is proving
the fixed-point and stability results, deciding which side of Theorem 2's
boundary the real connector sits on from scarce measurements, and keeping
uncalibrated aging rates from turning into false dates. Expect long
derive-and-check passes (~400k to 700k tokens).

## Risks

- Contact heat is dominated by constants nobody publishes per pin; the
  twin can only claim what survives the sweep.
- A failed connector involves melting plastic, spring loss and arcing
  that this model does not capture; it stops at `runaway`.
- Results 1 and 3 change the story of the existing `sharing` table, so the
  README's honest half needs rewording with the owner's agreement.

## Status history

- 2026-12-09: Proposed (20:00 ET slot). `engine.py` and `scenarios.py`
  read on `5a22ed8`; every table from a scratch script under the stated
  estimates; Lemma 1 and the crowding table are closed forms; the aging
  dates are uncalibrated and flagged.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
