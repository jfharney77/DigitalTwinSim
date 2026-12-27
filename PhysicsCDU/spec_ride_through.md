# Ride-through when the chillers stop (DCI-108)

A utility feed drops. The UPS carries the trays. The chillers are not on the
UPS and need minutes to come back. Until they do, a liquid-cooled rack has
only stored heat capacity between it and a thermal trip. This document
derives how long that lasts on this twin's `standard` rack, from the twin's
own constants, and what a controller should do with the time.

Every table here is computed by
[`tools/cdu_ridethrough_tables.py`](../tools/cdu_ridethrough_tables.py) and
written between the table markers by its `--write` flag;
`backend/tests/test_ridethrough.py` fails if a table in this file differs
from what the script computes. Each number is produced three ways: a closed
form (`backend/app/ridethrough.py`), an independent 50 ms simulation written
out in the script, and the engine's own 1 s trace.

The times are for this twin's estimated loop volume, plate resistance and
exchanger. They are not design numbers for a real hall.

## What did not survive the check

DCI-108 came with its own numbers and one proof sketch. Recomputing them
found the following. The rest of the spec's figures reproduce.

1. **The optimality claim is false as stated.** The spec claims that for any
   feasible cap trajectory, the constant cap that exactly spends the budget
   by the restart time does at least as much work. It does not: running a
   little above that cap and then riding the silicon limit down for the last
   stretch is feasible and does more work (389 against 377 full-load seconds
   at a 600 s restart). Section 8 gives the counter-example, proves what is
   true (the flat cap is the best policy that does not end below its own
   mean, and it is within 8% of an upper bound on every policy), and says
   why the sketch failed.
2. **"Hold 85 °C" does not always lose.** A controller that held settled
   silicon exactly on 85 °C would beat the flat cap at a 300 s restart (246
   against 238) and survive. It loses at 600 s and 900 s because it reaches
   the cap floor with the coolant already full. The engine's own controller
   is not that ideal one. Its gain (0.004 per K per second) is sized for
   slow facility upsets, and on a coolant-only outage it trips four of five
   banks 148 to 163 s after the chillers stop, at every restart time,
   including 300 s where the spec expected it to survive.
3. **"Trips at 471 s" is not a trip.** The spec's reactive row (full speed
   to 85 °C, then the floor) puts silicon back at the 85 °C target at 471 s.
   The 87 °C trip is at 508 s. Both use a floor of 43.6 kW, which assumes
   idle heat is not capped. The engine's cap scales the whole bank
   (`bank_heat_kw`), so its floor is 30 kW and the same policy reaches 85 °C
   at 677 s.
4. **A 15-minute restart is survivable.** The spec says the 900 s flat cap
   is below the floor. In the spec's power model it is (0.147 of the
   cappable share against a floor of 0.15). In the engine the 900 s cap is
   21.5% of bank heat, above the 15% floor, and the run survives. With no
   facility water at all the floor lasts 1,340 s.
5. **The corrected closed form is an asymptote, not an identity.** It
   differs from the exact path by a term that decays as e^(−λt). At these
   volumes the difference is under a millisecond, so the table is unchanged.
6. **The engine's node is the supply, not the loop mean.** Section 1
   explains why the two give the same answers here.

## 1. State, parameters and the equations

<!-- table:constants -->
| Symbol | Meaning | Value |
|---|---|---|
| Q | IT heat, five banks at full load | 200 kW |
| C_s | coolant inventory + plate pack | 814.7 kJ/K |
| ṁc_s | coolant capacity rate at 340 L/min | 22.52 kW/K |
| ṁc_f | facility capacity rate, valve wide open | 36.67 kW/K |
| ε | effectiveness at those rates | 0.765 |
| g = ε·C_min | wide-open transfer rate | 17.22 kW/K |
| a | silicon above supply per kW: 1/(2ṁc_s) + R/n | 0.12221 K/kW |
| T_sup,max | supply at which silicon is at 85 °C, full load | 60.56 °C |
| T_f,A | facility water at which the valve is wide open | 29.27 °C |
| C_bank | one bank's plates and silicon, τ_chip/R | 30 kJ/K |
<!-- /table -->

T_set = 32 °C (the default supply setpoint), T_f0 = 17 °C (the default
facility supply), T\* = 85 °C (`chip_target_c`), trip 87 °C. V_f is the
facility water that keeps circulating through this CDU after the chillers
stop, C_f = V_f × 0.998 kg/L × 4.186 kJ/(kg·K) = 4.178 kJ/K per litre.
The coolant's figures are Dow's 30 % propylene-glycol table read at T_set
(1.0238 kg/L, 3.881 kJ/(kg·K)). The engine reads that table every tick at
the supply temperature (DCI-125), so its heat capacity grows about 0.4 %
as the coolant warms to 60 °C, and its trace reaches each limit 1 to 2 s
after the closed forms here, which hold the outage-moment value.

The engine carries one coolant node, and it is the **supply** temperature
T_s: the inventory sits downstream of the exchanger (`MODEL.md` section 8).
The return is T_s + Q/ṁc_s. DCI-108 wrote the node as the loop's mean
temperature with the supply half a rise below it. At constant heat the two
differ by a constant, so every time in sections 3 to 7 is the same. They
differ when the heat changes, and the spec's own budget formula in its
section 8 (the supply limit rises as the heat falls) is the supply-node one.
This document uses the engine's node throughout.

The facility water is one well-mixed volume at T_f (section 6 treats a
layered tank). With the chillers stopped and the facility pumps running:

```
C_s · dT_s/dt = Q − q
C_f · dT_f/dt = q
q = 0                          valve shut
  = Q                          valve holding the setpoint
  = g · (T_s + Q/ṁc_s − T_f)   valve wide open,  g = ε·C_min
```

The valve is ideal: it holds T_s = T_set whenever some position can. C_min
is the coolant's rate (22.52 < 36.67). Settled silicon is

```
T_si = T_s + Q/(2·ṁc_s) + R·Q/n = T_s + a·Q
```

The engine's silicon reading lags this with τ_chip = 15 s. Every closed form
below is for settled silicon. On a steady ramp the lagged reading crosses a
level τ_chip later (a first-order lag trails a ramp by exactly its time
constant), so the reading the controller sees reaches 85 °C about 15 s after
the times here. That is in the safe direction and the engine's summary
reports the settled crossing, which is what the closed forms predict. The
lag is not charged to the heat ledger: the plates' 30 kJ/K per bank is extra
capacity the closed forms leave out.

Limits of the lumped facility node: a real hall's piping has transport
delay, so the first minutes deliver water at T_f0 whatever happens upstream.
The mixed model warms the inlet from the first second, which makes it
conservative for a safety answer.

## 2. The silicon budget

At full load the loop rise is Q/ṁc_s = 8.88 K and R·Q/n = 20 K, so silicon
settles at 32 + 4.44 + 20 = 56.44 °C. The supply may rise to

```
T_sup,max = T* − a·Q = 85 − 0.12221 × 200 = 60.56 °C
```

before silicon is at its target: 28.56 K of headroom. With no facility water
circulating that is the whole story: C_s × 28.56 K ÷ 200 kW = **116.3 s**.

## 3. Phase A: the valve opens

While the valve can hold 32 °C, q = Q and all the heat goes into the
facility water, which warms at Q/C_f. The valve is wide open when
g·(T_set + Q/ṁc_s − T_f) = Q:

```
T_f,A = T_set + Q/ṁc_s − Q/g = 32 + 8.88 − 11.61 = 29.27 °C
t_A   = C_f · (T_f,A − T_f0) / Q
```

## 4. Phase B: both loops warm

With the valve wide open the equations are linear. Let D = T_s + Q/ṁc_s −
T_f, the gap between the two streams entering the exchanger. Then

```
dD/dt = (Q − g·D)/C_s − g·D/C_f = Q/C_s − λ·D,    λ = g·(1/C_s + 1/C_f)
D(t)  = D∞ + (D₀ − D∞)·e^(−λt),                  D∞ = φ·Q/g,  φ = C_f/(C_s + C_f)
```

The total stored heat C_s·T_s + C_f·T_f rises at exactly Q (add the two
equations). Solving the pair for the two temperatures:

```
T_s(t) = T_s(0) + [ Q·t + C_f·(D(t) − D₀) ] / (C_s + C_f)
T_f(t) = T_f(0) + [ Q·t − C_s·(D(t) − D₀) ] / (C_s + C_f)
```

Phase B starts at D₀ = Q/g (the valve has just run out of travel) and D
falls toward φ·Q/g: the exchanger carries less than Q, because the coolant
is storing the rest, so the facility water closes on the coolant.

**The naive form** assumes D stays at Q/g, so both nodes rise together from
the start of phase B: t = t_A + (C_f + C_s)·(T_sup,max − T_set)/Q. It runs
0.4 to 0.8 min short.

**The corrected form** sets D = D∞ at the end. Total heat stored when
silicon reaches T\*, divided by Q:

```
approach_B = φ·Q/g − Q/ṁc_s
T_f,end    = T_sup,max − approach_B
t*         = [ C_f·(T_f,end − T_f0) + C_s·(T_sup,max − T_set) ] / Q
```

This covers phase A as well: it is an energy balance from the moment of the
outage, and in phase A every joule is in the facility water.

**The exact path** keeps the exponential. Setting T_s(t) = T_sup,max has no
closed solution in elementary functions, so `ridethrough.time_to_supply`
bisects it. It differs from the corrected form by

```
δt = C_f·(D₀ − D∞)·e^(−λ·t_B) / Q
```

where t_B is the time spent in phase B. At 0.25 m³, λ = 0.038 /s and t_B =
291 s, so δt is half a millisecond. The correction would matter only for a
volume so small that phase B ends within a few multiples of 1/λ (about 27 to
47 s here).

For C_f < 3.27·C_s (V_f under about 0.63 m³) approach_B is negative: the
facility water ends warmer than the coolant supply. That is not a
temperature cross. The supply node is the inventory, which lags; the coolant
actually leaving the plates is warmer than the facility water entering by
D·(1 − ε) > 0 on every tick.

<!-- table:volume -->
| V_f (m³) | naive (min) | corrected (min) | exact path (min) | 50 ms simulation (min) | engine trace | T_f at the end |
|---|---|---|---|---|---|---|
| 0 | 1.94 | 1.94 | 1.94 | 1.94 | 117 s (1.95) | none |
| 0.25 | 5.49 | 5.93 | 5.93 | 5.94 | 357 s (5.95) | 62.9 °C |
| 0.5 | 9.04 | 9.61 | 9.61 | 9.61 | 578 s (9.63) | 61.1 °C |
| 1 | 16.15 | 16.81 | 16.81 | 16.81 | 1010 s (16.83) | 59.7 °C |
| 2 | 30.36 | 31.08 | 31.08 | 31.08 | 1866 s (31.10) | 58.9 °C |
| 5 | 73.00 | 73.76 | 73.76 | 73.76 | 4427 s (73.78) | 58.3 °C |
<!-- /table -->

The engine's Euler step does not bias this. For the linear phase-B system
the explicit step has the same fixed point D∞, and the sum of its transient
(a geometric series) equals the integral of the continuous one, so after the
transient the 1 s trace sits on the exact path. The engine column is the
first whole second at or past the crossing.

Monotonicity, asserted in the tests: the ride-through time does not fall as
V_f rises (more capacity, same heat) and does not rise with Q (more heat,
and a lower T_sup,max).

## 5. The equipment's own limit comes first

The facility water in that table ends near 60 °C. Dell states the C7000
supports facility inlet water up to 40 °C (`c7000_max_facility_c`, a vendor
blog figure). T_f passes 40 °C in phase B, where T_f(t) is rising, so
`ridethrough.time_to_facility` bisects the exact T_f(t).

<!-- table:rated -->
| V_f (m³) | closed form (min) | 50 ms simulation (min) | engine trace | supply then (simulation) | supply then (engine) |
|---|---|---|---|---|---|
| 0.25 | 2.40 | 2.40 | 145 s (2.42) | 37.9 °C | 38.0 °C |
| 0.5 | 4.51 | 4.52 | 271 s (4.52) | 39.5 °C | 39.5 °C |
| 1 | 8.61 | 8.61 | 517 s (8.62) | 40.8 °C | 40.9 °C |
| 2 | 16.67 | 16.67 | 1001 s (16.68) | 41.7 °C | 41.7 °C |
| 5 | 40.73 | 40.74 | 2445 s (40.75) | 42.3 °C | 42.3 °C |
<!-- /table -->

The honest answer has two numbers: when the facility water leaves the CDU's
rated range, and when silicon reaches its target. The twin shows both, logs
which comes first, and does not claim that running between them is
supported.

A planning check, with the 40 °C limit binding: a minute at 1 kW is 60 kJ,
and a litre of water between 17 and 40 °C holds 96 kJ, so about **0.6 L of
circulating facility water per kW per minute**. For 200 kW and 10 minutes
that is 1.25 m³; the table's 1 m³ gives 8.6 min. The rule is a check, not a
replacement for the table.

## 6. A stratified tank

A tank that stays layered hands out water at T_f0 until the water that has
already been through the exchanger comes round. Until then the valve holds
the setpoint at its throttled position, the facility water returns at a
fixed T_ret,f, and the supply never moves:

```
t_first = V_f·ρc_p·(T_ret,f − T_f0) / Q
```

(each litre leaves once, carrying Q × its transit time). On 17 °C water at
full load the valve sits near 25% and the water returns at 38.7 °C. Then the
inlet steps from 17 to 38.7 °C in one tick, which is above T_f,A, so the
valve goes wide open at once and the tank turns over every V_f·ρc_p/ṁc_f
seconds (114 s per m³), each pass warmer than the last.

The engine carries the tank as a queue of layers. Each tick it takes the
valve's flow off the outlet end and returns it, warmed, to the far end; the
returned layer is given exactly the heat removed plus the heat added, so the
tank's stored heat rises by q·Δt whatever layers the draw spanned.

<!-- table:stratified -->
| V_f (m³) | first-pass return | setpoint held (closed form) | rated limit, mixed | rated limit, stratified | silicon target, mixed | silicon target, stratified | stratified read-outs at the stop (rated / silicon) |
|---|---|---|---|---|---|---|---|
| 1 | 38.7 °C | 453 s (7.55) | 517 s | 571 s | 1010 s | 1058 s | 567 s / 1009 s |
| 2 | 38.7 °C | 906 s (15.10) | 1001 s | 1138 s | 1866 s | 1959 s | 1134 s / 1865 s |
<!-- /table -->

For the same volume the layered tank keeps the CDU inside its rated range
longer (every litre is used at 17 °C once before any is reused) and reaches
the silicon target later, because its outlet is always its oldest and
coolest water. It ends abruptly: the inlet jumps 22 K in a second.

After the first pass there is no closed form (the tank is a transport
delay). The engine's read-outs for a layered tank are therefore estimates:
the exact first-pass time, then the mixed-tank forms from the tank's mean
temperature, with the rated time raised to the time the cooler layers ahead
need to leave. Both run short of the trace, never long, because a layered
tank's outlet is never warmer than its mean; the last column shows them.
`tank` defaults to `mixed` because layering depends on diffusers the twin
cannot see.

## 7. Pumps not on the UPS

If the CDU pumps stop, the coolant stops and each bank has only its cold
plates and silicon: C_bank = τ_chip/R = 15 s ÷ 0.5 K/kW = 30 kJ/K. At 40 kW
per bank silicon rises 1.33 K/s from 56.44 °C.

If only the facility pumps stop, the coolant still circulates and the loop's
815 kJ/K is the buffer: the 116.3 s of section 2. No water elsewhere in the
building helps in either case.

<!-- table:pumps -->
| Case | to 85 °C, closed form | to 85 °C, 50 ms simulation | to 85 °C, engine | past the 87 °C trip |
|---|---|---|---|---|
| Facility pumps dark, CDU pumps on the UPS (2 m³ in the building) | 116.3 s | 116.3 s | 117 s | n/a (see the policy table) |
| CDU pumps dark (2 m³ in the building) | 21.4 s | n/a | 22 s | 22.9 s closed form, 23 s engine |
<!-- /table -->

In the engine the banks power off on their existing trip timers (10 s past
87 °C for bank 1, 5 s more per bank), so the first bank goes dark 31 s after
the loss, not 23 s. The model stops following silicon at 95 °C.

Two parts of the engine behave differently with no coolant flow, and both
are kept: pumps failed one by one with `fail-pump` use the older rule
(silicon heads for 95 °C on its 15 s lag, about 20 s to 85 °C), and pumps
stopped by `utility-loss` use the adiabatic rule above. The older rule is
left alone so that no existing trace changes.

## 8. Spending a fixed heat budget

Take the hardest case: no facility circulation, a restart expected T
seconds after the chillers stop. The controller chooses the rack's heat
P(t), between a floor P_min and full load P_max. Work is done at the clock
rate

```
w(P) = [ (P − P_idle) / (P_max − P_idle) ]^(1/3)
```

an estimate (dynamic power as f·V² with V following f, so as the cube of the
clock; to be replaced by `twinkit/dvfs.py` if DCI-084 lands). In the engine
the cap scales the whole bank, P = cap × 200 kW at full utilisation, with
P_idle = 16 kW (the 8% idle share) and P_min = 30 kW (the 15% cap floor).

The physics is one state and one constraint. With B = T\* − T_s(0) = 53 K
and E(t) the heat made up to time t:

```
T_s(t)  = T_s(0) + E(t)/C_s
T_si(t) = T_s(t) + a·P(t) ≤ T*    ⇔    E(t)/C_s + a·P(t) ≤ B     for all t ≤ T     (1)
```

The end-point dependence the spec asked for is in (1): the heat the coolant
may hold at any moment depends on the heat being made at that moment. A rack
at low power may run with warmer coolant.

### The flat cap

A constant P satisfies (1) for all t exactly when it does at t = T, so the
largest feasible constant is

```
P_c = B / (T/C_s + a) = B·C_s / (T + a·C_s)
```

a·C_s = 99.6 s is the time constant that keeps appearing below. For T = 600
s, P_c = 53 × 814.7 / 699.6 = 61.7 kW. The engine finds the same number by
bisection on the ride-through time, which also handles circulating facility
water, where there is no such formula.

### What is true

**Theorem 1 (equal heat).** Among trajectories that store the same heat E
by T, the constant one does the most work, and any trajectory satisfies
W ≤ T·w(E/T).

*Proof.* w is concave and increasing on P ≥ P_idle (a cube root of an
increasing affine function). Jensen's inequality for the uniform measure on
[0, T] gives (1/T)∫w(P) dt ≤ w((1/T)∫P dt) = w(E/T), with equality when P is
constant. ∎

**Theorem 2 (the flat cap is best among policies that do not end low).**
Let P(·) be feasible with P(T) ≥ P̄, its own mean (every constant
trajectory, every non-decreasing one). Then W ≤ T·w(P_c).

*Proof.* (1) at t = T reads P̄·T/C_s + a·P(T) ≤ B. Since P(T) ≥ P̄,
P̄·(T/C_s + a) ≤ B, so P̄ ≤ P_c. By Theorem 1 and monotonicity of w,
W ≤ T·w(P̄) ≤ T·w(P_c). ∎

**Theorem 3 (an upper bound on every policy).** Every feasible P(·) with
P ≥ P_min satisfies

```
W ≤ T · w( min( C_s·(B − a·P_min)/T , P_max ) )
```

*Proof.* (1) at t = T with P(T) ≥ P_min gives E(T) ≤ C_s·(B − a·P_min).
Apply Theorem 1 and monotonicity of w. ∎

### What is false, and the counter-example

The spec's sketch says the constant trajectory "meets the budget with the
largest admissible mean". It does not. The admissible stored heat is
C_s·(B − a·P(T)), which is largest when the trajectory ends at low power,
and a trajectory that ends low can carry a higher mean than P_c. Jensen then
bounds its work by w of that higher mean, which is more than w(P_c), so the
sketch proves nothing about it.

**Proposition (the flat cap is not optimal).** For s > 0 let P_s(·) be
constant at P₁ = B·C_s/(T − s + a·C_s) on [0, T − s], then ride the limit:
E/C_s + a·P = B with equality on [T − s, T]. Differentiating the equality
gives a·dP/dt = −P/C_s, so P decays as e^(−t/(a·C_s)). It is feasible:
before T − s the left side of (1) is increasing and reaches B at T − s;
after, it equals B. Its work is

```
W(s) = (T − s)·w(P₁(s)) + ∫₀ˢ w(P₁(s)·e^(−u/(a·C_s))) du
dW/ds at s = 0  =  −w(P_c) + T·w'(P_c)·P_c/(T + a·C_s) + w(P_c)  =  T·w'(P_c)·P_c/(T + a·C_s)  >  0
```

So a short glide at the end always beats the flat cap, as long as the glide
stays above the floor. ∎

The intuition: the last joule of headroom is worth more at the end. Heat
made in the final seconds raises the silicon through a·P but has no time to
accumulate in the coolant, so dropping power at the end frees coolant
headroom that the earlier, longer stretch can spend at a higher clock.

The family P_s runs from the flat cap (s = 0) to the ideal "hold the
target" controller (P₁ = P_max, full speed until silicon is at 85 °C, then
ride the limit). The best member is in between.

<!-- table:bounds -->
| Restart time | flat cap | ideal hold-target (work, outcome) | flat, then ride the limit | upper bound on any policy | flat cap ÷ bound |
|---|---|---|---|---|---|
| 300 s | 238.2 | 246, survives (peak 85.0 °C) | 250.5 (flat at 149.8 kW) | 258.7 | 92.1% |
| 600 s | 377.2 | 272, then past 87 °C at 360 s | 389.1 (flat at 70.2 kW) | 391.2 | 96.4% |
| 900 s | 475.9 | 272, then past 87 °C at 360 s | 483.9 (flat at 45.0 kW) | 484.2 | 98.3% |
<!-- /table -->

"Ideal hold-target" is full speed, then exactly the heat that keeps settled
silicon on 85 °C, never below the floor; its work is counted up to the
moment it passes 87 °C. At 300 s it never reaches the floor and beats the
flat cap. At 600 s and 900 s it reaches the floor at 305 s with the coolant
at 81.3 °C, and 30 kW then takes silicon past 87 °C at 360 s. "Flat, then
ride the limit" is the best member of the family, found on a 0.1 kW grid.
The bound is Theorem 3.

So the flat cap is not the optimum, but it is within 8% of the best any
policy could do at 300 s and within 2% at 900 s, it needs no feedback, and
it cannot be fooled by a lagging sensor. That, not optimality, is the case
for it. Riding the limit at the end needs a controller the engine does not
have.

### What the engine does

<!-- table:policy -->
| Restart time | Flat cap: heat | dynamic share | clock | work, closed form (full-load s) | work, 50 ms simulation | work, engine flat-cap | work, engine hold-target | engine hold-target outcome |
|---|---|---|---|---|---|---|---|---|
| 300 s | 108.1 kW | 0.500 | 0.794 | 238 | 238 (peak 85.0 °C) | 238, survives | 180 | 4 banks trip, first past 87 °C at 141 s |
| 600 s | 61.7 kW | 0.248 | 0.629 | 377 | 377 (peak 85.0 °C) | 377, survives | 221 | 4 banks trip, first past 87 °C at 141 s |
| 900 s | 43.2 kW | 0.148 | 0.529 | 476 | 476 (peak 85.0 °C) | 476, survives | 250 | 4 banks trip, first past 87 °C at 141 s |
<!-- /table -->

`outage_policy = "flat-cap"`: at the outage the engine bisects for the
constant heat whose closed-form ride-through time equals the time left to
the expected restart, applies it to every bank on that tick, and holds it
until `chiller-restore`. Any event during the outage (a new restart
estimate, a utilisation change, a pump failure) re-sizes it from the present
state. If even the floor runs out early the log says so and gives the time.

`outage_policy = "hold-target"` (the default) leaves the existing
coordinated controller in charge. It starts cutting only once the lagged
reading is past 85.25 °C, at 0.004 per K per second, while the coolant is
warming silicon at 0.25 K/s. Four banks trip. That result is about this
controller's gain, and the ideal row above is what a better one would do.

A bank's own trip is hardware, so it is armed under the coordinated policy
once an outage has happened. Before this item the coordinated policy never
tripped a bank, and it still does not on a run with no outage, which keeps
every earlier trace as it was.

The spec's own reactive row, for the record:

<!-- table:spec-reactive -->
| Floor | floor heat | full speed until | silicon back at 85 °C | silicon past 87 °C | work to min(that 85 °C time, 600 s) |
|---|---|---|---|---|---|
| spec's floor, idle not capped | 43.6 kW | 116 s | 473 s | 511 s | 306 |
| engine's floor, cap scales the whole bank | 30.0 kW | 116 s | 680 s | 735 s | 321 |
<!-- /table -->

## What the engine reports

Per tick, only during an outage: `facility_water_c`, `facility_stored_kj`,
`ride_through_s` (closed form, settled silicon to its target at this tick's
heat), `rated_left_s` (facility water to 40 °C), `heat_budget_kj` (heat ×
`ride_through_s`), `work_full_s`, and the flags `facility_cooling` and
`facility_pumps_on`. In the summary: the two closed-form times at the moment
of the outage, the seconds after it at which the trace reached the rated
limit, the silicon target and the 87 °C trip, the work done, and whether any
bank tripped.

On `chiller-restore` the plant's supply water is back at once and the
warmed facility water is forgotten. A real plant would pull its loop down
over minutes; the twin does not model the recovery.

## Sources and what is estimated

- Every physical constant is the twin's own (`backend/app/constants.py`);
  the loop volume, plate mass, plate resistance, silicon limits, cap floor
  and exchanger conductance are estimates and say so there.
- 40 °C facility inlet: Dell PowerRack blog, May 2026 (vendor claim).
- Default restart estimate, 600 s: an estimate, bracketed by Trane's RTAC
  Rapid Restart sales sheet (RTAC-SLB001-EN, 07/04/2020), which charts the
  fourth compressor started 362 s after power returns and says other
  chillers can take up to 15 minutes. That sheet is sales literature read in
  December 2026, not a datasheet.
- The cube-root clock model is an estimate.
