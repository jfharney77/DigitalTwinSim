# DCI-163 PoE heat in the cable, not just the budget, in DellPowerSwitchE3200: 48 ports at 90 W lose about 18 W each in the cable, warm a 48-cable bundle by about 11 K, and only the power shelf lets every port run Class 8 at once

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

The E3200 twin treats PoE as a budget that "leaves through the front
ports": its boot trace jumps from 250 W at step 9 to 900 W at step 10
("PoE delivered to devices"), and its catalog says the E3248PXE's 1600 W
supply often needs an external shelf, with Dell's installation guide
giving a 4,800 W PoE ceiling only with an MPS-3S. Two physical facts are
missing:

1. **Not all of the budget reaches the device.** Under 802.3bt Type 4,
   a Class 8 port sources 90 W and the powered device is guaranteed
   71.3 W; the difference, 18.7 W, is I²R heat in 100 m of cable. That
   identity closes exactly: 1.73 A through the channel's 6.25 Ω (two
   pair sets of 12.5 Ω loop in parallel) is 18.7 W.
2. **That heat collects in the bundle.** Cables leave the switch in
   bundles in a ceiling or tray. Their heat has to conduct out through
   the bundle and leave its surface, so a bundle's core runs warmer the
   more powered cables it holds, and copper's resistance rises with
   temperature, which raises the heat again.

This item adds a physically grounded PoE model and a port planner:
for each port's class, cable length and bundle, it predicts the
current, the watts lost in the cable, the bundle core temperature, and
which ports can run Class 8 under the cable's temperature rating and the
switch's budget, choosing Class 6 for the rest.

## Motivation

The twin's lesson ("most of this switch's wattage is the budget leaving
through the front") is right but stops at the faceplate. A network
planner's real questions are where the watts go and what limits them:
the supply, the cable rating, or the bundle. Today the twin cannot say
that one switch's 48 Class 8 ports at 100 m put about 850 W into the
ceiling, not the devices, or why bundle size (not the switch) decides
whether a hot plenum can carry 90 W per port.

## Current state

Read on `add-ai-factory-twins` (`8a5be8a`):

- `DellPowerSwitchE3200/backend/app/engine.py`: one boot trace;
  `power_watts` 250 at step 9, 900 at step 10, 880 and 860 at steps 11
  and 12; "Wattages and timings are illustrative". No per-port, class,
  cable or temperature state.
- `catalog.py`: E3248P 802.3at 30 W; E3248PXE 802.3bt Type 4 90 W;
  1600 W 80 PLUS Platinum AC supply on the PXE; 4,800 W PoE ceiling with
  the MPS-3S shelf "per Dell's installation guide" (the twin's reading).
- `anatomy.py`: `poe-system` region (PSE controllers), `access-ports`.
- No PoE topic in `TWIN_IMPROVEMENTS.md`, `future_enhancements/` or the
  catalog (searched "802.3bt", "bundle", "PoE").

## The physics

### 1. One port: a constant-power load at the end of a resistor

The powered device (PD) draws a constant power P from the voltage that
reaches it. With PSE voltage V and channel loop resistance R (both pair
sets in parallel for 4-pair powering):

    V·I − I²·R = P   ⇒   I = (V − √(V² − 4RP)) / (2R)

    P_cable = I²·R,   P_PSE = V·I

The solution exists only while P ≤ V²/(4R) (the maximum power transfer
limit; at R = 6.25 Ω and V = 52 V that is 108 W). At the standard's worst
case (V = 52 V, R = 6.25 Ω, P = 71.3 W) the formula gives I = 1.7315 A,
P_cable = 18.74 W and P_PSE = 90.0 W, matching the Type 4 numbers to the
watt. Class 6 (51.0 W at the PD) gives 1.136 A, 8.06 W lost, 59.1 W
sourced.

### 2. Copper warms, so R is a function of temperature

    R(T) = R_20 · (1 + α·(T − 20 °C)),   α = 0.00393 /K (annealed copper)

**Which reading of the 12.5 Ω is right decides the result.** If 12.5 Ω
per pair set is the 20 °C value (reading A), then a 100 m Class 8 link
whose cable sits at 40 °C needs 1.784 A and at 60 °C 1.844 A, above the
1.73 A the Type 4 budget assumes: the PSE would current-limit before the
device got its 71.3 W. If 12.5 Ω is already the hot (60 °C) worst case
(reading B, R_20 = 5.401 Ω for the pair), the budget holds up to the
cable's rating. The spec's first step is to read IEEE 802.3bt clause 145
and TIA TSB-184-A / ISO/IEC TS 29125 for which one they mean. The tables
below use **reading B**, the one under which the standard is
self-consistent; reading A's numbers are kept in the derivation file as
the failure case.

### 3. The bundle: a cylinder with uniform heat generation

Model a bundle of N cables (diameter d, packing fraction φ) as a solid
cylinder of radius r_b = (d/2)·√(N/φ), effective conductivity k_eff, with
uniform volumetric heat q''' and a surface coefficient h (natural
convection plus radiation). Total heat per metre Q' = Σ I_i²·R_i/L. The
classic solution for the core rise above ambient is:

    ΔT_core = Q'/(4π·k_eff) + Q'/(2π·r_b·h)

The first term (conduction inside the bundle) does not depend on the
bundle's size at all, only on its total heat per metre; the second
(the surface) falls as the bundle gets fatter. So ΔT grows almost
linearly in N, and a bundle of twice the cables runs about twice as warm.

Because R_i depends on T, the problem is a fixed point: start at T =
ambient, compute each port's I(R(T)), Q', ΔT, repeat. It converges in a
few iterations because dR/dT is small (the loop gain is
α·ΔT ≪ 1); the planner asserts convergence and stops if √(V²−4RP) turns
imaginary (a port that cannot be fed at that temperature).

### 4. Worked numbers (reading B; scratch script, d = 7.5 mm, φ = 0.9, k_eff = 0.15 W/m·K, h = 8 W/m²·K, all four estimates)

Class 8 at 100 m, every cable in the bundle powered:

| Ambient | 12 cables | 24 | 48 | 96 |
|---|---|---|---|---|
| 30 °C | +3.8 K, 16.1 W lost/port | +6.1 K | +10.1 K, 16.7 W | +17.5 K, 17.4 W |
| 40 °C | +4.1 K | +6.5 K | +10.7 K, 17.8 W | +18.6 K, 18.6 W |
| 45 °C | +4.2 K | +6.7 K | +11.0 K, 18.3 W | +19.3 K, 19.2 W |

Largest bundle that stays at or under a 60 °C cable rating:

| Ambient | Class 8 | Class 6 |
|---|---|---|
| 30 °C | 175 | 491 |
| 40 °C | 104 | 302 |
| 45 °C | 70 | 212 |
| 50 °C | 40 | 126 |

With a 15 K rise cap instead (a common installation rule; to confirm
against TSB-184-A's own table), the Class 8 limit is about 68 to 79
cables across 30 to 50 °C.

One switch's 48 ports in one bundle in a 50 °C plenum: all 48 at Class 8
reach 61.4 °C, so the planner lets **38 run Class 8 and puts 10 on
Class 6** to stay at 60 °C. At 40 and 45 °C all 48 fit.

Sensitivity at 48 cables, 40 °C: ΔT runs from 6.7 K (k_eff 0.25,
h 12) to 17.3 K (k_eff 0.10, h 5). The estimates move the answer by a
factor of about 2.6, which the UI must show as a band, not hide.

### 5. The switch side

Under reading B a Class 8 port sources up to 90 W at the PSE. The
1600 W supply less the switch's own 250 W (the twin's step 9) carries
**14 Class 8 ports** or **22 Class 6 ports**; 48 × 90 W = 4,320 W fits
under Dell's 4,800 W ceiling only with the MPS-3S shelf, as the twin's
catalog already says. 48 Class 8 ports at 100 m put about 48 × 17.8 ≈
850 W into the cable plant at 40 °C, about a fifth of what they source.

## Proposed design

### Data model

```python
class PortPlan(CamelModel):
    port: int                # 1..48
    requested_class: int     # 4, 6 or 8
    granted_class: int       # what the planner allows
    cable_m: float           # length, <= 100
    bundle: str              # bundle id
    current_a: float
    pse_w: float
    pd_w: float
    cable_loss_w: float
    limited_by: Literal["", "budget", "bundle", "current"]

class BundleState(CamelModel):
    id: str
    cables: int
    ambient_c: float
    core_c: float            # fixed point
    core_c_low: float        # estimate band (k_eff, h)
    core_c_high: float
    rating_c: float          # 60 by default

class PoePlan(CamelModel):
    reading: Literal["hot", "cold"]   # which 12.5 ohm reading
    budget_w: float          # supply + shelf - switch own
    pse_total_w: float
    pd_total_w: float
    cable_total_w: float     # pse_total - pd_total, always
    ports: list[PortPlan]
    bundles: list[BundleState]
```

### Algorithm (`twinkit/poe.py`, pure)

1. `port_current(P_pd, R)`: the closed form above; None if no root.
2. `bundle_fixed_point(ports, ambient, params)`: iterate T → R(T) → I →
   Q' → ΔT until |ΔT step| < 1e-6 K or 100 iterations (assert).
3. `plan(requests, bundles, budget_w, rating_c)`:
   - Start everyone at their requested class.
   - While any bundle is over its rating, demote the Class 8 port whose
     demotion cuts that bundle's Q' most per PD watt lost (greedy on
     ΔQ'/ΔP_pd; equal-length cables tie, broken by port number).
   - While Σ P_PSE > budget, demote the port with the largest P_PSE per
     PD watt (the longest cable first, because it loses most).
   - Return the plan with `limited_by` on each demoted port.
   The greedy is checked against brute force on 12-port cases (exact
   search over 3^12 classes in the test).
4. Wire one scenario into the engine as new optional trace fields
   behind a `poe_plan` event, leaving the default boot trace
   byte-identical: steps 10 to 12 gain `pd_total_w`, `cable_total_w`
   and `bundle_core_c`, and the narration says where the 650 W of PoE
   in today's trace goes (devices vs cable) under a stated cable-length
   mix.

### Invariants (tests)

- `pse_total_w == pd_total_w + cable_total_w` at every step (to 1e-9).
- `port_current(71.3, 6.25)` gives 1.7315 A and 18.74 W (pins the
  standard's identity).
- ΔT is monotone in N, in Q', and decreasing in k_eff and h.
- Halving every cable's length halves its loss at the same current and
  the fixed point never raises any port's class above its request.
- Greedy plan equals brute force on the 12-port fixtures.
- Default boot trace digest unchanged.

## Implementation steps

1. Read IEEE 802.3bt clause 145 (Type 3/4 currents, PSE voltage,
   channel resistance and whether it is a hot or 20 °C figure) and TIA
   TSB-184-A / ISO/IEC TS 29125 (bundle rise tables, the 15 K guidance
   and its test bundle sizes); write `DellPowerSwitchE3200/spec_poe.md`
   with the derivation, the reading chosen and its source.
2. Re-read Dell's E3200-ON installation guide for the PoE budget per
   supply, the MPS-3S ceiling and the per-port class limits; correct the
   twin's catalog if any differ.
3. Write `twinkit/poe.py` with the closed form, the fixed point and the
   planner, plus `tools/poe_tables.py` that regenerates this spec's
   tables; pin them.
4. Calibrate k_eff and h against TSB-184-A's published bundle rises (if
   the table is available); otherwise keep them as labelled estimates
   with the sensitivity band.
5. Engine event `poe_plan`, models, golden update for the new scenario
   only; a lab ("where do 90 W go") on the E3200 page.

## Acceptance criteria

- The Type 4 identity (90 = 71.3 + 18.7 W) is pinned by a test.
- The planner's tables regenerate from `tools/poe_tables.py` and match
  the spec (to 0.1 K and 0.1 W).
- The UI shows the core temperature with its estimate band and names
  which limit (budget, bundle, current) demoted each port.
- The default boot trace is unchanged.

## Effort estimate with reasoning

XL, deep reasoning. The arithmetic is small but the work is in getting
the physics right: deciding the 12.5 Ω reading from the standards,
proving the fixed point converges (and when it has no root), calibrating
or bounding two heat-transfer constants, verifying the greedy against
brute force, and keeping the twin's trace story intact. Expect long
read-and-verify passes (~400k to 700k tokens).

## Risks

- **The 12.5 Ω reading.** Under the cold reading every warm Class 8
  link at 100 m exceeds the Type 4 current; that would make the
  bundle model a current-limit model instead. The spec ships only after
  the standard is read.
- **Bundle constants are estimates.** k_eff and h move the answer by
  2.6×; the band must show.
- **Real bundles are not uniform.** Cables at the bundle's edge run
  cooler than the core; the model is conservative (core) by design.
- The twin is about one switch; a real ceiling mixes bundles from several
  switches. The planner takes bundles as input so a later multi-switch
  twin can reuse it.

## Status history

- 2026-12-09: Proposed (16:00 ET slot). `engine.py`, `catalog.py` and
  `anatomy.py` read on `8a5be8a`; every table cell from a scratch script
  under reading B; only the Type 4 class figures (90 / 71.3 W, 1.73 A,
  12.5 Ω), the 1600 W supply and the 4,800 W ceiling come from the twin's
  sources, and the bundle constants are estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
