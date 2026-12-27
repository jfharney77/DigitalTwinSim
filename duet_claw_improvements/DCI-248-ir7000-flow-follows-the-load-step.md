# DCI-248 When a job steps DellIR7000 from 60 to 264 kW in a second: with the flow held at 90 L/min the loop heads for a 44 K rise, a return-temperature PI controller alone overshoots to about 18 K and spends about 18 s above a 15 K limit, gains tuned for full load ring at light load, and feedforward from rack power telemetry holds the peak near 12 K (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-12

## Summary

The IR7000 twin ramps its IT load from 60 to 150 to 264 kW over three
steps, and on each step the flow is already right: 90, 225 and 395 L/min,
a rise of about 10 K throughout. That is the steady state. An AI training
job does not ramp politely: a rack of accelerators can go from idle to
full power in about a second. The loop's coolant flow cannot follow that
fast by itself, because the controller that sets the pump speed usually
watches the return temperature, and the return temperature only moves
after the extra heat has been absorbed and carried down the pipe to the
sensor.

This item builds a small, physically grounded transient model of the
rack loop and uses it to compare four ways to run the pumps through the
same 60 → 264 kW step. All constants not in the twin are labelled
estimates; the first-pass numbers below are from a deterministic scratch
simulation (Euler, 10 ms step) and must be recomputed by the tool the
item adds.

| Strategy | Peak rise | Time above 15 K | Settles to ±0.5 K | Pump power at 60 kW, vs full flow |
|---|---|---|---|---|
| Flow held at 90 L/min | heads for 44.2 K | unbounded | never | 1/85 |
| Feedback PI only, tuned at 60 kW | 18.3 K | 18.5 s | 173 s | 1/85 |
| Feedback PI only, tuned at 264 kW | 16.7 K | 5.6 s | 28 s | 1/85, but rings at light load |
| Feedforward from rack power (1 s telemetry) + PI trim | 12.3 K | 0 s | 11 s | 1/85 |
| Full flow (395 L/min) all the time | 10.0 K | 0 s | — | 1 (85 × more at 60 kW) |

The headline: a temperature-only controller is the wrong tool for a
load that steps, whatever its tuning; feeding the measured rack power
forward to the pump command is what keeps the coolant under its limit,
and it keeps the light-load pumping saving that full flow throws away.

## Motivation

- The twin's steady flows imply a controller it never shows. The step
  response is where liquid cooling for AI racks is actually hard, and
  it explains why Dell and others put rack power telemetry into the
  cooling controller.
- It complements, without repeating, three existing items: DCI-108
  (PhysicsCDU ride-through when the chillers stop: a supply-side loss),
  DCI-098 (the suite's fan controller as an integrator: air, constant
  gain) and DCI-018 (the CDU heat exchanger: steady state). Here the
  disturbance is the load, the medium is liquid, and the process gain,
  time constant and dead time all change four- to five-fold with flow.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellIR7000/backend/app/engine.py`: phases `off → fill → pump → verify
  → airdoor → load → balance → steady`; `flow_lpm` 80 L/min before load,
  then 90 / 225 / 395 at 60,000 / 150,000 / 264,000 W. The README says
  flow "tracks it_load_watts (~10 K rise)".
- `pagecopy.py`: `COOLANT_W_PER_LPM_K` from `twinkit.fluids`
  (DOWFROST 30 % v/v at 40 °C, 1,019.56 kg/m³ × 3.903 kJ/(kg·K) =
  3.979 kJ/(L·K), so c = 66.32 W per L/min per K). `twinkit/fluids.py`
  is imported but not committed on that branch (DCI-234).
- No transient, controller, telemetry delay or pump dynamics anywhere in
  the twin.

## Model

### State and energy balance

One well-mixed hot lump: the coolant in the rack's IT branches plus the
cold plates, at temperature rise x(t) above supply (supply held fixed by
the CDU heat exchanger, an assumption that DCI-108 relaxes elsewhere).

    C · dx/dt = Q(t) − c · F(t) · x(t)

- C: heat capacity of the lump, J/K. Estimate 180 kJ/K: about 40 L of
  coolant in the IT branches (159 kJ/K at 3.979 kJ/(L·K)) and about
  55 kg of copper in cold plates (21 kJ/K at 385 J/(kg·K)).
- c = 66.32 W per (L/min) per K (the twin's table).
- F: flow, L/min. Q: IT heat, W (liquid plus rear-door heat; both end in
  the same loop, as the twin says).

Steady state: x* = Q / (c F). At 264 kW and 90 L/min, x* = 44.2 K.

### Linearisation: why one tuning cannot fit

Around an operating point (Q₀, F₀) with x₀ = 10 K:

- process gain k = ∂x*/∂F = −Q₀ / (c F₀²): −0.112 K per L/min at
  60 kW, −0.045 at 150 kW, −0.026 at 264 kW (4.4 × range);
- time constant τ = C / (c F₀): 30.2 s, 12.1 s, 6.9 s;
- transport dead time θ_t = 60 · V_p / F₀ for V_p litres between the
  rack outlet and the return sensor (estimate V_p = 8 L): 5.3 s, 2.1 s,
  1.2 s;
- pump lag: first order, τ_p = 2 s (estimate), folded into dead time by
  the half rule (θ = θ_t + τ_p/2, τ₁ = τ + τ_p/2).

The loop gets faster and lower-gain as flow rises, so a fixed PI tuned
at one end is sluggish or oscillatory at the other.

### Controllers compared

1. **Feedback PI on the measured rise** x_m(t) = x(t − θ_t), with SIMC
   tuning (Skogestad 2003), τ_c = θ:
   K_c = τ₁ / (|k| (τ_c + θ)), τ_I = min(τ₁, 4 (τ_c + θ)).
   At 60 kW: K_c = 22.2 L/min per K, τ_I = 31.0 s. At 264 kW:
   K_c = 70.6, τ_I = 7.8 s. Anti-windup by clamping the integrator to
   the flow range 40 to 450 L/min (estimate).
2. **Feedforward plus trim:** F_cmd = Q_tel(t − d) / (c · x_set) + PI
   trim (60 kW tuning), with telemetry delay d = 1 s (estimate; swept
   0.1 to 5 s).
3. **Full flow:** F = 398 L/min always.
4. **No control:** F held at the pre-step flow (the twin's implicit
   assumption between steps).

Pump power is compared by the affinity laws, P ∝ F³, relative to full
flow: (90 / 395)³ = 1/85.

### First-pass results

Step: Q from 60 to 264 kW, linear over 1 s, at t = 10 s; set point 10 K;
limit 15 K (estimate); 300 s simulated.

| Case | Peak | > 15 K | Settle (±0.5 K) |
|---|---|---|---|
| PI @ 60 kW | 18.34 K | 18.5 s | 172.9 s |
| PI @ 264 kW | 16.70 K | 5.6 s | 28.3 s |
| FF (d = 0.1 s) + trim | 11.53 K | 0 | 9.6 s |
| FF (d = 1 s) + trim | 12.27 K | 0 | 10.9 s |
| FF (d = 5 s) + trim | 15.73 K | 3.4 s | 17.5 s |
| Full flow | 10.00 K | 0 | — |

Light-load check (step 60 → 75 kW): PI tuned at 60 kW peaks at 10.76 K
and settles in 28.8 s; PI tuned at 264 kW peaks at 13.24 K and has not
settled after 290 s (it rings). That is the case for gain scheduling on
flow, or for feedforward, which makes the trim's job small.

Sensitivity (peak rise, PI @ 60 kW vs FF d = 1 s):

| Varied | PI only | FF + trim |
|---|---|---|
| C = 90 kJ/K | 23.6 K (25.4 s > 15 K) | 13.9 K |
| C = 360 kJ/K | 14.9 K | 11.3 K |
| V_p = 4 L | 15.7 K | 12.2 K |
| V_p = 16 L | 22.6 K (47.8 s > 15 K) | 12.3 K |
| τ_p = 0.5 s | 17.0 K | 11.4 K |
| τ_p = 5 s | 20.0 K | 13.5 K |

Feedforward stays under 15 K across every case; feedback alone crosses
it in four of six. The reading survives the estimates; the exact peaks
do not, and the copy must say so.

### Two analytic checks for the implementation

- Upper bound with no flow change: x(t) → Q₁/(cF₀) with τ = 30.2 s, so
  in the first 5.3 s of dead time the rise grows by about
  (Q₁ − Q₀)/C × 5.3 s ≈ 6.0 K before the sensor sees anything. That
  alone takes 10 K to about 16 K and explains why no feedback tuning
  avoids the limit when V_p is large.
- Feedforward lower bound: with perfect telemetry, the overshoot is set
  by pump lag only, ≈ (Q₁ − Q₀) · τ_p / C ≈ 2.3 K, so about 12.3 K; the
  simulation's 11.5 K at d = 0.1 s is consistent (the lag is
  first-order, not a pure delay).

## Data model

- `backend/app/transient.py` (pure): `LoopConstants` (C, c, V_p, τ_p,
  flow range, set point, limit; each tagged `twin` or `estimate`),
  `simc(q0, f0)`, `simulate_step(strategy, q0, q1, ramp_s, tel_delay_s)
  -> list[TransientSample]` with `t`, `q_w`, `flow_lpm`, `rise_k`,
  `measured_rise_k`, and a `StepSummary` (peak, seconds above limit,
  settle seconds, relative pump power).
- `GET /api/transient?strategy=&telemetryDelay=` returning the samples
  and summary; the default `/api/thermal` trace is byte-identical.

## Implementation steps

1. Commit `twinkit/fluids.py` (prerequisite).
2. Write `DellIR7000/spec_transient.md`: the balance, the linearisation
   table, SIMC with the half rule, the two analytic checks, and every
   estimate with its reason.
3. Write `tools/ir7000_step_tables.py` (deterministic, fixed step) and
   regenerate both tables above; pin them in tests to 0.05 K.
4. Write `transient.py` and tests: energy conservation over the run
   (∫Q dt = ∫cFx dt + C Δx to 0.1 %), the two analytic bounds, the
   light-load ringing case, and monotonic peak in telemetry delay.
5. Add the endpoint and a "Load step" panel: strategy picker, delay
   slider, the rise and flow curves against the 15 K line.
6. Tour beat after `steady`: "the flow was right at every step; the
   step between them is the hard part".

## Acceptance criteria

- The steady-state trace and its invariants are unchanged.
- The panel reproduces the six-row table within 0.05 K and the
  sensitivity table's conclusions.
- Every constant not from the twin is labelled an estimate in the API
  and the copy; no claim about Dell's actual controller.

## Effort estimate with reasoning

XL, Deep reasoning (~400k to 700k tokens): the model is small, but
getting it right means deriving and checking the linearisation, the
tuning rule with a flow-dependent dead time, the two bounds, and a
sensitivity sweep, then explaining a control result in plain words
without overclaiming. Three to four days including the panel.

## Risks

- Dell does not publish the IR7000's loop volume, sensor placement, pump
  dynamics or controller; all are estimates, and the copy must not
  describe Dell's actual control.
- One well-mixed lump hides the spread between the first and last cold
  plate on a branch; a two-node or plug-flow variant may raise the
  peak. Note it, and keep the lump for the first version.
- The supply temperature is held fixed; a slower CDU heat exchanger
  would add to the peak (DCI-018, DCI-108 own that side).

## Status history

- 2026-12-12: Proposed (12:00 ET slot). Loads, flows and the coolant
  figure read from `DellIR7000` on `add-ai-factory-twins` `5f368ec`;
  C, V_p, τ_p, the flow range, the 15 K limit, the 1 s step and the
  telemetry delays are this item's own estimates; every table value is
  from this item's scratch simulation.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
