# When the load steps: flow that follows the load (DCI-248)

The bring-up trace shows the rack at 60, 150 and 264 kW with the flow already
right at each: 90, 225 and 395 L/min, a rise of about 10 K. This document is
about the second between two of those steps. It derives what
`backend/app/transient.py` computes, gives the tuning rule and the two hand
checks the tests rely on, and lists where the DCI-248 spec's figures did not
survive being recomputed. Every table between `<!-- table:... -->` markers is
written by `tools/ir7000_step_tables.py`, an implementation that shares no
code with the backend (forward Euler at 2 ms where the backend integrates
each 10 ms step exactly; the whole history kept and bisected where the
backend walks a queue of parcels; Dow's printed row typed where the backend
reads `twinkit.fluids`). `backend/tests/test_transient.py` compares the two
and fails if a table here drifts:

    python3 tools/ir7000_step_tables.py --check
    python3 tools/ir7000_step_tables.py --write

Dell publishes no loop volume, sensor position, pump dynamics or control law
for the IR7000. Every such figure below is an estimate, and nothing here
describes Dell's controller. What is claimed is the mechanism and the order
of the strategies. Read from sources: the coolant's density and specific
heat, copper's specific heat, the SIMC tuning rule and its half rule, and the
affinity laws. From the twin: the loads and the flows.

## 1. The model

One well-mixed hot lump: the coolant in the rack's IT branches and the cold
plates' copper, at a rise `x` above the supply temperature. The supply is
held fixed, which is to say the CDU's heat exchanger and the facility water
are assumed to keep up.

    C dx/dt     = Q(t) − c F x
    τ_p dF/dt   = F_cmd − F
    x_m(t)      = x(s), where the litres pumped between s and t equal V_p

- `Q`: IT heat, W. Liquid and rear-door heat both end in this loop, as the
  twin says, so `Q` is the whole IT load.
- `F`: flow, L/min. `c` = 66.32 W per L/min per K: Dow's 30 % propylene
  glycol at 40 °C from the shared table (1,019.56 kg/m³ × 3.903 kJ/(kg·K)
  ÷ 60), the same figure the heat ledger uses.
- `C`: 40 L of coolant (159.2 kJ/K) and 55 kg of copper at 385 J/(kg·K)
  (21.2 kJ/K), 180.35 kJ/K. Both quantities are estimates.
- `τ_p` = 2 s: the pump and its drive, as a first-order lag. Estimate.
- `V_p` = 8 L between the rack outlet and the return sensor. Estimate. The
  delay is plug flow, so it is a volume, not a time: it shortens as the flow
  rises (5.3 s at 90 L/min, 1.2 s at 395).
- The load steps linearly over 1 s at t = 10 s; 300 s are simulated. The
  controller may ask for 40 to 450 L/min. Set point 10 K; the limit the runs
  are judged against is 15 K. All estimates.

Steady state is `x* = Q / (c F)`. With 264 kW into the pre-step 90 L/min
that is 44.23 K.

## 2. Why one tuning cannot fit

Linearise around an operating point `(Q₀, F₀)`:

- gain `k = ∂x*/∂F = −Q₀ / (c F₀²)`;
- time constant `τ = C / (c F₀)`;
- pipe dead time `θ_t = 60 V_p / F₀`.

All three fall as the flow rises: the gain as 1/F at a fixed rise, the other
two as 1/F. The loop at full load is 4.4 times lower in gain and 4.4 times
faster than the loop at 60 kW.

The pump lag is the largest neglected time constant, so Skogestad's half rule
splits it: `θ = θ_t + τ_p/2`, `τ₁ = τ + τ_p/2`. The SIMC PI settings with the
recommended closed-loop time constant `τ_c = θ` are

    K_c = τ₁ / (|k| (τ_c + θ)),    τ_I = min(τ₁, 4 (τ_c + θ)).

<!-- table:linear -->
| Point | Flow, L/min | Gain, K per L/min | τ, s | Pipe dead time, s | θ, s | τ₁, s | K_c, L/min per K | τ_I, s |
|---|---|---|---|---|---|---|---|---|
| 60 kW | 90 | −0.1117 | 30.21 | 5.33 | 6.33 | 31.21 | 22.1 | 31.21 |
| 150 kW | 225 | −0.0447 | 12.09 | 2.13 | 3.13 | 13.09 | 46.7 | 13.09 |
| 264 kW | 395 | −0.0255 | 6.88 | 1.22 | 2.22 | 7.88 | 69.8 | 7.88 |
<!-- /table -->

The controller is `F_cmd = F_bias + K_c (e + (1/τ_I) ∫e dt)` with
`e = x_m − 10 K` (more flow when the return runs warm), clamped to the flow
range. The integrator stops while the command sits on a stop and the error
would push it further.

## 3. The five strategies

1. **Flow held** at the trace's 90 L/min. The baseline: nothing reacts.
2. **Feedback, tuned at 60 kW**: the PI above with the first row's settings.
3. **Feedback, tuned at 264 kW**: the third row's.
4. **Feedforward plus trim**: `F_cmd = Q_tel(t − d) / (c · 10 K)` plus the
   60 kW PI as trim. `Q_tel` is the rack's measured power, `d` seconds late
   (1 s by default; 0.1 to 5 s swept).
5. **Full flow**: the trace's 395 L/min all the time.

The three controlled runs start at the set point exactly (10 K, 90.47 L/min);
the held run starts where the trace is (90 L/min, 10.05 K). That is why the
pump-power column differs slightly between them. Pump power is compared by
the affinity laws, power as the cube of flow at constant efficiency, which is
the same rule `PhysicsCDU` uses for its pumps.

<!-- table:main -->
| Strategy | Peak rise, K | Above 15 K | Within ±0.5 K of 10 K after | Pump power before the step, of full flow |
|---|---|---|---|---|
| Flow held at the pre-step 90 L/min | 44.23 at 300 s, heading for 44.23 | 284.8 s | not settled | 1/84.5 |
| Return-temperature PI, tuned at 60 kW | 18.80 | 19.1 s | 175.4 s | 1/83.2 |
| Return-temperature PI, tuned at 264 kW | 17.22 | 6.9 s | 30.1 s | 1/83.2 |
| Feedforward from rack power + PI trim | 12.31 | 0.0 s | 11.2 s | 1/83.2 |
| Full flow (395 L/min) all the time | 10.08 | 0.0 s | 18.4 s | 1/1.0 |
<!-- /table -->

These are converged figures. The page's backend steps at 10 ms and reads up to
0.01 K higher (18.81 where this table has 18.80), because it holds the pump
command for each step; at 1 ms it and the tool at 0.5 ms differ by less than
0.001 K in every run in this document. The tests hold the two to 0.01 K in
every peak and 0.05 s in every time, and repeat one run of each kind at finer
steps to show the gap closing.

"Within ±0.5 K" is measured from the start of the step to the last instant
the rise is outside 9.5 to 10.5 K. Full flow starts at 2.29 K and ends at
10.08 K, so its figure is the time to climb into the band, not a recovery.

Feedforward and the telemetry delay:

<!-- table:sweep -->
| Telemetry delay, s | Peak rise, K | Above 15 K | Within ±0.5 K after |
|---|---|---|---|
| 0.1 | 11.55 | 0.0 s | 9.8 s |
| 0.5 | 11.88 | 0.0 s | 10.4 s |
| 1 | 12.31 | 0.0 s | 11.2 s |
| 2 | 13.18 | 0.0 s | 13.2 s |
| 5 | 15.79 | 3.6 s | 18.1 s |
<!-- /table -->

The small step, 60 to 75 kW, is where the full-load settings fail. They are
three times too strong for a loop that is four times slower, and the flow
swings between the 40 L/min stop and well above the answer for the rest of
the run:

<!-- table:light -->
| Strategy, 60 → 75 kW | Peak rise, K | Within ±0.5 K after |
|---|---|---|
| Return-temperature PI, tuned at 60 kW | 10.77 | 29.3 s |
| Return-temperature PI, tuned at 264 kW | 12.83 | not settled |
| Feedforward from rack power + PI trim | 10.20 | 0.0 s |
<!-- /table -->

So neither fixed tuning is right. The remedy inside feedback is to schedule
the gain on flow; feedforward makes the trim's job small enough that the
cautious tuning is enough.

## 4. Two hand checks

**The dead time alone reaches the limit.** Until warm coolant has travelled
`V_p` the sensor reads 10 K and no feedback controller, whatever its gains,
has moved. In that time the lump warms as if the flow were held. A straight
line gives `(Q₁ − Q₀) θ_t / C`; the exact figure is the first-order response
`(x₁* − x₀)(1 − e^(−θ_t/τ))`. Starting from 10 K, and allowing for the 1 s
ramp, the rise is 15.05 K at the instant the sensor first moves. The tests
check that the two PI runs are the same run up to that instant.

**Feedforward is limited by the pump, not the pipe.** With instant telemetry
the command is right at once and the only shortfall is the pump's lag. If the
lag were a pure delay the lump would gain `(Q₁ − Q₀) τ_p / C`. A first-order
lag starts moving immediately, so the simulated overshoot with no delay and
no trim is smaller.

<!-- table:checks -->
| Check | Value |
|---|---|
| Heat capacity of the lump, C | 180.35 kJ/K |
| Coolant, W per L/min per K | 66.32 |
| Rise the held flow heads for | 44.23 K |
| Pipe dead time at 90 L/min | 5.33 s |
| Growth in that dead time, straight line (ΔQ·θ/C) | 6.03 K |
| Growth in that dead time, exact | 5.53 K |
| Feedforward overshoot bound, ΔQ·τ_p/C | 2.26 K |
| Simulated overshoot, no delay and no trim | 1.48 K |
| Pump power at 90 of 395 L/min, (90/395)³ | 1/84.5 |
<!-- /table -->

**Energy.** Over every run, heat in equals heat carried away plus heat stored
in the lump. The backend sums the heat carried away by the trapezoid rule,
separately from the update, and the residual is under one part in a million;
the tool's Euler sum closes to better than 0.1 %.

## 5. Sensitivity

Each estimate that sets the dynamics, one at a time: the heat capacity and the
pipe halved and doubled, the pump lag at 0.5 and 5 s.

<!-- table:sensitivity -->
| Varied | C, kJ/K | PI tuned at 60 kW: peak, K | above 15 K | PI tuned at 264 kW: peak, K | above 15 K | Feedforward + trim: peak, K | above 15 K |
|---|---|---|---|---|---|---|---|
| heat capacity halved | 90.2 | 24.14 | 26.1 s | 22.17 | 9.3 s | 13.96 | 0.0 s |
| heat capacity doubled | 360.7 | 15.14 | 3.8 s | 14.04 | 0.0 s | 11.28 | 0.0 s |
| pipe 4 L | 180.3 | 15.92 | 6.3 s | 14.66 | 0.0 s | 12.23 | 0.0 s |
| pipe 16 L | 180.3 | 23.33 | 49.4 s | 21.61 | 15.5 s | 12.32 | 0.0 s |
| pump lag 0.5 s | 180.3 | 17.69 | 16.1 s | 16.34 | 3.7 s | 11.45 | 0.0 s |
| pump lag 5 s | 180.3 | 20.28 | 25.4 s | 18.40 | 11.8 s | 13.49 | 0.0 s |
<!-- /table -->

Feedforward stays under 15 K in all six. Feedback tuned at 60 kW crosses it
in all six, and feedback tuned at 264 kW in four: with twice the heat capacity
or half the pipe its peak is just under the line. So "no feedback tuning can
hold the limit", which the spec's headline says, is true of the default
estimates and not of every plausible rack; those settings ring at light load
either way. What survives all six is the order of the five strategies by peak.
The exact peaks do not survive.

## 6. What the model leaves out

- One lump hides the spread between the first and last cold plate on a
  branch. A plug-flow or two-node rack would probably raise the peaks.
- The supply temperature is fixed. A CDU heat exchanger that lags the step
  adds to every peak. `PhysicsCDU` owns that side (its ride-through and its
  exchanger); this model does not import it.
- The pump is a lag with stops at 40 and 450 L/min. Whether a real pump can
  reach 450 L/min against this loop is a head-curve and suction-head
  question. `PhysicsCDU/spec_npsh.md` treats it for its own loop: head as
  flow squared, power as speed cubed, and a suction margin that shrinks as
  flow rises. The cube law here agrees with it; the flow range here is not
  checked against any pump curve.
- Sensor lag, valve authority, sampling and noise are left out. The
  controller is continuous.

## 7. Where the spec's figures moved

The spec's tables came from a scratch simulation whose code was not kept. Its
text gives the method away: it writes the measured rise as `x(t − θ_t)` with
`θ_t = 60 V_p / F`, so the delay is worked out from the flow at this instant,
and it clamps the integrator to the flow range. Rerunning that method gives the
spec's figures back:

<!-- table:scratch -->
| Run | Spec's figure, K | Delay from the flow now: peak, K | above 15 K | within ±0.5 K after | Plug flow, as served: peak, K |
|---|---|---|---|---|---|
| Return-temperature PI, tuned at 60 kW, 60 → 264 kW | 18.34 | 18.35 | 18.9 s | 175.1 s | 18.80 |
| Return-temperature PI, tuned at 264 kW, 60 → 264 kW | 16.70 | 16.70 | 5.6 s | 28.4 s | 17.22 |
| Return-temperature PI, tuned at 60 kW, 60 → 75 kW | 10.76 | 10.76 | 0.0 s | 29.2 s | 10.77 |
| Return-temperature PI, tuned at 264 kW, 60 → 75 kW | 13.24 | 13.23 | 0.0 s | not settled | 12.83 |
<!-- /table -->

That delay is wrong whenever the flow is changing. The coolant now at the
sensor spent most of its trip at the old, slow flow, so the moment the pumps
speed up the formula shortens a delay that has already been served, and the
controller hears of the heat too early. Following the litres instead is later
and gives a higher peak by about half a kelvin. This document follows the
litres. The difference is in the method, not in either implementation's
arithmetic, and it does not change the order. All recomputed figures:

| Item | Spec | Recomputed | Why |
|---|---|---|---|
| C | 180 kJ/K | 180.35 kJ/K | 40 L and 55 kg added from the table's figure, not rounded |
| K_c, τ_I at 60 kW | 22.2, 31.0 s | 22.1, 31.2 s | the spec's own rule, evaluated |
| K_c, τ_I at 264 kW | 70.6, 7.8 s | 69.8, 7.9 s | same |
| PI at 60 kW: peak, above 15 K, settled | 18.3 K, 18.5 s, 173 s | 18.8 K, 19.1 s, 175 s | plug flow by volume, above |
| PI at 264 kW | 16.7 K, 5.6 s, 28 s | 17.2 K, 6.9 s, 30 s | same |
| Feedforward, 1 s | 12.3 K, 0 s, 11 s | 12.3 K, 0 s, 11 s | agrees |
| Feedforward, 0.1 s and 5 s | 11.53 K; 15.73 K, 3.4 s | 11.55 K; 15.79 K, 3.6 s | same, smaller: the trim hears the sensor later |
| Light step, PI at 264 kW | 13.24 K, not settled | 12.83 K, not settled | anti-windup and the delay; same reading. A 1,500 s run still swings 40 to 293 L/min |
| Full flow | 398 L/min in one place, 395 in another; settle "—" | 395 L/min; in the band after 18.4 s | the trace's flow; the figure is reported, with what it means |
| Pump power at 60 kW | 1/85 | 1/84.5 held, 1/83.2 controlled | (90/395)³ and (90.47/395)³ |
| Sensitivity: feedback crossings | four of six (C doubled 14.9 K) | six of six (C doubled 15.1 K; 4 L pipe 15.9 K) | the spec's own table has five peaks over 15 K, and C doubled lands just over here |
| Dead-time growth | "about 6.0 K", so "about 16 K" | 6.03 K straight line, 5.53 K exact; 15.05 K with the ramp | the straight line is an upper bound |
| Feedforward bound | "about 2.3 K" | 2.26 K bound, 1.49 K simulated | agrees |
| Wire | `q_w`, one endpoint | `heatWatts`; `/api/transient` for a run and `/api/loadstep` for the tables and prose | a key with a digit or a bare unit letter does not camel-case safely; the prose is leveled and the curves are not |
| Telemetry delay | any value | five stops: 0.1, 0.5, 1, 2, 5 s | so the hosted build can answer every request from a file |

The spec's motivation says Dell puts rack power telemetry into the cooling
controller. No page read for this item says so, and the twin does not.

## 8. Sources

- Dow, DOWFROST technical data sheet, page 3 (through `twinkit/fluids.py`):
  density and specific heat at 40 °C.
- S. Skogestad, "Simple analytic rules for model reduction and PID controller
  tuning", J. Process Control 13 (2003) 291-309, read 2026-12-19: the SIMC PI
  settings (its eq. 23 and 24 with the integral-time modification of section
  3.2), the half rule (section 2.1) and the recommendation `τ_c = θ`.
- Wikipedia, "Affinity laws", read 2026-12-19: shaft power as the cube of
  speed at fixed diameter, flow as speed, assuming constant efficiency.
- Wikipedia, "Table of specific heat capacities", read 2026-12-19: copper,
  0.385 J/(g·K).
