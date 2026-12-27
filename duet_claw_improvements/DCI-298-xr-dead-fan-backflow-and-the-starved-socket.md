# DCI-298 What a dead fan really costs in PhysicsXR: fan curves meeting the chassis's resistance, air flowing backwards through the stopped fan, and the starved processor behind it, so one dead fan in the 1U XR8610t sled leaves the processor zone behind it about 43 % of its air (not the 75 % today's model gives everyone), pulling the dead fan without a blank leaves 28 %, and a back-flow flap keeps 61 % (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

PhysicsXR's `kill-fan` event removes a fan by scaling airflow with the
number of fans still turning: `cfm = per_fan x alive_fans x rpm x (1 -
penalty)` (`engine.py`, `_airflow_kgps`). Every component then sees the
same 3/4 (four-fan sled) or 5/6 (XR7620) of its air. The engine's own
docstring says why this is only a placeholder: "The airflow model is
linear in rpm with a resistance penalty, not a fan curve meeting a system
curve."

Real fan walls do not fail like that. A stopped fan is a hole between the
high-pressure side of the wall and the low-pressure side, so air flows
backwards through it and loops around the live fans; and in a ducted
chassis the loss lands on the component behind the dead fan, while the
far side gets slightly more air than before. This item replaces the
linear rule with a small flow network solved every tick:

- live fans on a quadratic fan curve scaled by the fan laws;
- the chassis as quadratic resistances (inlet, filter and drives in
  front of the wall; one duct per zone behind it);
- the dead fan as a reverse-flow loss whose size depends on its state:
  stopped rotor, a back-flow flap, or an empty slot after someone pulls
  the fan.

With estimated, normalized constants the network gives:

| Chassis, fan state | Near zone | Far zone | Total | Today's model |
|---|---|---|---|---|
| XR8610t, 4 fans, flap | 61 % | 107 % | 84 % | 75 % |
| XR8610t, stopped rotor | 43 % | 110 % | 76 % | 75 % |
| XR8610t, empty slot | 28 % | 112 % | 70 % | 75 % |
| XR7620, 6 fans, flap | 77 % | 104 % | 91 % | 83 % |
| XR7620, stopped rotor | 64 % | 106 % | 85 % | 83 % |
| XR7620, empty slot | 53 % | 108 % | 81 % | 83 % |

(Airflow with every live fan at full speed, as a share of the same zone's
airflow with all fans healthy at full speed.)

Three lessons follow, none of which today's model can show:

1. **The total barely moves; the near processor loses half its air.** The
   operator watching total CFM sees 76 % and thinks the box is fine.
2. **Pulling a dead fan without a blank makes things worse**: 28 % against
   43 % in the sled. The twin should say "leave the dead fan in, or fit a
   blank" when it sees an empty slot.
3. **Speeding up the zone's own fans only works up to a point.** The near
   zone recovers its design airflow only if the healthy design speed was at
   or below about 52 % (stopped rotor, sled), 66 % (flap) or 42 % (empty
   slot). Above that, more speed mostly pushes more air back through the
   dead fan, and the processor must throttle.

## Motivation

- PhysicsXR's story is the hostile edge site, where a dead fan cannot be
  hot-swapped ("Hot-swap fans are not supported", quoted in the twin's
  `xr7620_fan_count` source) and waits days for a truck roll. DCI-074's
  spares planner prices a "degraded day" by running the scenario with one
  fan dead; with today's rule it prices the wrong day.
- The same linear rule sits in the twins that copied the R760Thermal
  engine (PhysicsXR says it is "the R760Thermal engine with the
  environment unlocked"). A shared `twinkit` network fixes them together.
- Not a duplicate: DCI-078 solves fans against the aisle (row level, no
  failed fan); DCI-098 is the fan controller's stability; DCI-064 is fan
  noise; DCI-071 is filter dust watts; DCI-074 is spares. None models
  reverse flow through a failed fan or per-zone starvation (searched the
  catalog and `future_enhancements/` for "backflow", "back-flow",
  "windmill", "reverse flow", "fan fail").

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `PhysicsXR/backend/app/engine.py`: `fan_wall(cfg)` returns (count, W at
  100 %, CFM at 100 %); `_airflow_kgps` multiplies per-fan CFM by
  `alive_fans` and rpm; `kill-fan` adds an index to `dead_fans` and
  decrements `alive_fans`; `clean_filter_fan_power` uses the same linear
  law. Fan power is `alive_fans x fan_pmax_w x rpm^3`.
- `PhysicsXR/backend/app/constants.py`: `fan_count` 4 (XR8610t, cited),
  `xr7620_fan_count` 6 (cited), `fan_cfm`, `fan_pmax_w`,
  `xr7620_fan_cfm`, `xr7620_fan_pmax_w` (estimates),
  `drive_airflow_penalty`, fouling rates.
- The XR8610t is a one-socket sled with two airflow lanes; the XR7620 has
  two sockets and one front-to-back stream (engine docstring). The network
  below needs a zone map for each: which fans feed which duct.
- `twinkit/fancontrol.py` is imported by the engine but missing from
  `15ddf9c5` (the same missing-files problem as the In progress items).

## Proposed design

### 1. Fan curve and fan laws

Each fan i at normalized speed s_i (1 = full speed) obeys

    Δp_i = P0 (s_i² - (q_i / (α q_d))²),   q_i ≥ 0

where q_d is the fan's flow at the healthy design point at full speed, α
is the ratio of free-delivery flow to design flow (α q_d is the flow at
Δp = 0), and P0 is the shut-off pressure at full speed. The curve passes
through the design point (q_d, Δp_d) when

    P0 = Δp_d / (1 - 1/α²).

This is the standard quadratic fit of an axial fan's working range; the
fan laws enter through s² (pressure) and s (flow). Fan power stays
P = P_max s³ for a live fan, as today, so the extra watts of a faster
survivor come out of the same constant.

Inverting for the network: q_i(Δp, s) = α q_d sqrt(max(0, s² - Δp/P0)).

### 2. The chassis as a network

Nodes: the room (0), the plenum in front of the fan wall (p_u < 0), and one
duct per zone behind it (p_z > 0). Branches:

    inlet:  p_u = -k_in Q²              (bezel, filter, drives; Q = Σ Q_z)
    duct z: p_z =  k_z Q_z |Q_z|        (heat sinks, DIMMs, exit)
    live fan i in zone z: q_i = q(p_z - p_u, s_i)
    dead fan in zone z:   q_r = sign(p_z - p_u) sqrt(|p_z - p_u| / k_d)

Mass balance per duct: Σ_{live i in z} q_i = Q_z + q_r (the dead fan
returns q_r from the duct to the plenum). Filter fouling scales k_in by
(1 + f), replacing today's linear penalty.

k_d sets the failure mode:

| State | k_d (normalized, estimate) | Meaning |
|---|---|---|
| back-flow flap | 25 | a gravity or spring flap closes the dead fan |
| stopped rotor | 1.0 | the blades block part of the opening |
| empty slot | 0.3 | the fan was pulled and nothing fills the hole |
| healthy | ∞ | no reverse path |

Normalization: per-fan design flow q_d = 1, healthy design pressure Δp_d =
1, split half across the inlet and half across the ducts (k_in = 0.5 /
(n q_d)², k_z = 0.5 / (n_z q_d)²), α = 1.7. All five are estimates; step 1
looks for a published fan curve in the 40 to 60 mm server-fan class and a
Dell or fan-maker note on flap use in the XR fans to replace them.

### 3. Solving it

Unknowns: one flow per zone (two for both platforms). Residuals: each
zone's mass balance with the pressures written in terms of the flows.
Newton's method with a numeric 2 x 2 Jacobian and a 0.7 step damping
converges in under 30 iterations from the healthy solution scaled by the
current speed; the healthy case has the closed form Q_z = n_z q_d s.
Because every branch is quadratic, flows scale linearly with a common
speed, so the share table above is independent of the speed when all
fans share one speed. It is not independent of a zone-only speed-up,
which is the case that matters.

Guard rails: if the residual does not fall below 1e-10 in 60 iterations,
fall back to bisection on the plenum pressure (monotone, since every
branch flow is monotone in it). Determinism: no randomness, fixed
iteration order.

### 4. From air to the processor

The near zone's heat limit at an inlet temperature has two terms:

    T_case = T_in + P / (ṁ_z c_p) · β + P · R_hs0 (Q_z / Q_z0)^-0.8

(β is the share of the air temperature rise the heat sink sees, R_hs0 the
heat sink's resistance at design flow). If the air rise dominates, the
allowed watts scale with Q_z; if the heat sink dominates, with Q_z^0.8.
For the sled's stopped-rotor case the near processor's allowance falls to
between 43 % and 51 % of its healthy value (0.43 and 0.43^0.8); for the
XR7620, between 64 % and 70 %. The engine already has the zone arithmetic
(`steady_c`); the change is that it reads the zone's own flow.

### 5. The controller's choice

With zone control, the controller raises the dead zone's survivors first.
Recovery is possible only while the zone's survivors stay at or below full
speed; the bisection over the design speed gives the limits quoted in the
Summary (52 % stopped rotor, 66 % flap, 42 % empty slot for the sled; 70 %,
81 % and 61 % for the XR7620). Beyond them the twin reports
`near_zone_shortfall_pct` and lets the processor's clamp do the rest, which
the engine already models.

### 6. Data model

```python
class FanWallZone(CamelModel):
    id: str                 # "cpu", "rear-cards", "lane-a", ...
    fan_indices: list[int]
    duct_k: float           # normalized

class FanWall(CamelModel):
    zones: list[FanWallZone]
    inlet_k: float
    alpha: float            # free delivery / design flow
    dead_k: dict[str, float]  # "flap", "stopped", "empty"
```

New `SimEvent` actions: `pull-fan` (stopped becomes empty) and `fit-blank`
(empty becomes healthy-zero-flow, k_d = ∞). New `SimState` fields, dropped
from the wire at their defaults so goldens stay identical: `zone_cfm`
(per zone), `backflow_cfm`, `near_zone_shortfall_pct`.

## Implementation steps

1. Read a published curve for a 40 to 60 mm high-pressure server fan and
   fit α and the shape; look for Dell's statement on back-flow flaps in
   the XR8000 and XR7620 fans (technical guides). Record sources; keep
   every unread value flagged as an estimate.
2. Commit the missing `twinkit/fancontrol.py` if it has not landed.
3. Write `twinkit/fannetwork.py` (pure; curve, inversion, network,
   Newton with bisection fallback) with tests: the healthy closed form;
   mass balance to 1e-9 on every solve; the six-row share table within one
   percentage point; the recovery limits within one point; monotonicity of
   the near zone's flow in k_d.
4. Add the zone maps for the XR8610t sled and the XR7620 to PhysicsXR,
   behind `airflow_model = "network"` (default `"linear"` so every golden
   stays byte-identical).
5. Route `_airflow_kgps`, `steady_c` and `clean_filter_fan_power` through
   the network when it is on; add `pull-fan` and `fit-blank`.
6. Guided scenario "leave the dead fan in": one fan dies at t = 120 s, is
   pulled at 600 s and blanked at 900 s, with the near processor's clamp
   margin drawn against today's linear model.
7. A `spec_fan_network.md` in PhysicsXR with the derivation above and the
   tables regenerated by `tools/fan_network_tables.py`.

## Acceptance criteria

- With `airflow_model = "linear"`, every PhysicsXR golden is unchanged.
- With `"network"`, all fans healthy, the network reproduces today's
  airflow at every speed within 0.5 % (same design point by construction).
- The six-row table and the recovery limits reproduce within one point.
- Mass balance holds on every tick; the heat balance identity the engine
  already asserts still holds with the zone flows.
- The empty-slot state is always worse than the stopped-rotor state for
  the near zone, and a blank restores the healthy zone shares with one
  fewer fan.

## Effort estimate

**XL, 3 or more days, Deep reasoning (~400k to 700k tokens).** The
network itself is small, but it must be derived and checked carefully:
the fit of the fan curve, the reverse-flow loss, the convergence and
fallback, the coupling to the zone heat arithmetic, the controller's
zone-first behaviour, and two platforms' zone maps, each verified against
hand calculations and a property sweep. Most of the tokens go to the
derivation, the sweeps behind the tables and the review of every
estimate's sensitivity.

## Risks

- **Every constant above is an estimate.** The shares move with α, k_d
  and the pressure split; the spec's tool must sweep α from 1.4 to 2.0
  and k_d over a decade and show the band. The lesson ("the near zone,
  not the total") holds across the sweep; the percentages do not.
- **Ducting is assumed.** In a chassis with open space between zones the
  far side shares its air, and the near zone does better. The zone map
  should carry an optional cross-duct resistance.
- **Windmilling rotors** (free to spin backwards) behave between a stopped
  rotor and an empty slot; the twin treats them as stopped and says so.
- **Dependency on the missing `fancontrol.py`.**

## Status history

- 2026-12-14: Proposed (04:00 ET slot). Today's airflow rule read in
  `PhysicsXR/backend/app/engine.py` and `constants.py` at `5f368ec`. The
  tables come from solving the network above with the stated normalized
  constants (a short Newton solver run for this item); they are
  estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
