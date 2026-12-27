# DCI-402 Dell Pro Dual Monitor Arm (MDA20) twin: a counterbalance, not a shelf. Each arm holds 2.2 to 10 kg because its spring's adjustable torque spans 4.55 to 1, a monitor stays where you leave it only within about ±0.4 kg of the tension setting at mid-height, and two 10 kg monitors at full reach put about 119 N·m on the desk clamp (estimates where marked); the suite's own U2724D at 4.49 kg fits, its 39-inch and 52-inch monitors do not

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-17

## Summary

The suite models a dozen Dell monitors and docks but nothing that holds a
monitor. The **Dell Pro Dual Monitor Arm – MDA20** is on Dell's current
US store (product page read 2026-12-17: $369.99 with Add to Cart, Dell
part GP1MK, order code 482-BBDH, 3-year limited warranty). Dell's
figures, from that page and from Dell knowledge article 000153027 ("The
features of the Dell Pro Dual Monitor Arm MDA20", last modified
2026-07-03, read 2026-12-17):

| Item | Dell's figure |
|---|---|
| Load per arm | 2.2 to 10 kg (4.8 to 22.0 lb); the store's table says 4.90 lb minimum |
| Monitor size | 19 to 34 in. (article and store description); 19 to 27 in. (store spec table) |
| VESA | 100 × 100 mm; Dell Quick Release and VESA adapter plates included |
| Height range | 266 mm (10.5 in.) |
| Depth range | 548 mm (21.6 in.) |
| Tilt / pivot / pan | −35° to +80° / ±90° / 180° |
| Desk mounting | C-clamp on desks up to 53 mm (2.1 in.) thick, or a grommet up to 50.8 mm (2 in.) |
| Cable management | slots in upper and lower arms for up to 10 cables |
| Arm weight | about 19 lb (store table) |

The one idea: **the arm is a counterbalance, so the weight range is a
spring range.** A height-adjustable arm does not hold a monitor up with
friction; a spring (a gas strut in most arms of this kind) supplies a
torque that cancels the monitor's weight torque, and the tension screw
moves the spring's anchor to set which weight it cancels. That gives the
twin three checks a buyer actually needs, each with a number:

1. **Range.** Weight torque at the arm's shoulder is m g L cos θ. With an
   ideal counterbalance (spring torque k a b cos θ, the zero-free-length
   arrangement) the balanced mass is m* = k a b / (g L), linear in the
   anchor offset b. Dell's 2.2 to 10 kg is therefore a 4.55 : 1 travel
   of b. Below 2.2 kg the weakest setting still lifts the monitor; above
   10 kg the strongest lets it sink.
2. **Drift band.** Joint friction τ_f holds a mismatch up to
   |m − m*| g L cos θ ≤ τ_f, tightest where the arm is level
   (cos θ = 1): Δm = τ_f / (g L). With an upper-arm length of 0.25 m and
   1 N·m of joint friction (both estimates, to be replaced from Dell's
   user guide drawing and a measurement), Δm ≈ 0.41 kg: a monitor more
   than about 0.4 kg off the setting creeps up or down at mid-height but
   may stay put near the ends of travel, which is exactly the complaint
   people make about arms. The 266 mm height range with L = 0.25 m
   implies about ±32° of upper-arm swing (sin span 1.064).
3. **The desk.** Two monitors at full reach, both forward, load the pole
   with M = 2 m g r + arm weight. At 10 kg each and an estimated
   0.55 m reach (from Dell's 548 mm depth range), plus an estimated 2 kg
   per arm at half reach: 2 × 98.1 × 0.55 + 2 × 19.6 × 0.275 =
   107.9 + 10.8 = 118.7 N·m. A clamp resists that with a couple across
   its top plate; over an estimated 0.10 m plate that is about 1.2 kN on
   the desk's edge. Two U2724D monitors (4.49 kg each, panel only, from
   Dell's U2724D datasheet) give 48.5 + 10.8 = 59.3 N·m.

Fit against the suite's own monitors (each weight to be read from its
Dell datasheet in step 1):

| Monitor twin | Size | Panel weight | Verdict |
|---|---|---|---|
| U2724D (DCI-397, PhysicsDisplay) | 27 in. | 4.49 kg (Dell datasheet) | fits: size, VESA 100, mid-range weight |
| UltraSharp 52 (`DellUltraSharp52`) | 51.5 in. | to read | out on size alone |
| Alienware 39 OLED (`DellAlienwareOLED39`) | 39 in. | to read | out on size alone |
| P2726DEB (`DellProP27Conferencing`) | 27 in. | to read | size fits; weight and VESA to check |

## Motivation

- A new category: every other Dell twin is electronics. The arm is
  mechanics with a clean, checkable model and a real buyer question
  ("will it hold my monitor, and will it drift?").
- It ties the suite together: the monitor twins have no weight or VESA
  data today, and the arm is the first consumer for it (DCI-405 adds the
  records; this twin can carry the U2724D row itself until then).
- Dell's own page disagrees with itself (27 against 34 in.), which the
  twin can show honestly rather than pick one.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- No twin models a mount, stand or arm; `git grep` finds no "monitor
  arm", "gas spring", "MDA20" or "MSA20" anywhere outside this catalog,
  and no monitor twin carries a weight or VESA pattern.
- Monitor twins that the fit table reads: `PhysicsDisplay`
  (DCI-397 adds the U2724D class), `DellUltraSharp52`,
  `DellAlienwareOLED39`, `DellProP27Conferencing`.
- `scripts/new_twin.py` scaffolds a twin from a template; the house
  pattern is a pure engine emitting a trace, an anatomy page, a catalog
  page and use cases.

## Proposed design

- `scripts/new_twin.py DellProMonitorArmMDA20 --template DellProPlusEarbuds`
  (a small accessory twin with the same page set).
- `backend/app/arm.py` (pure): `ArmSpec` (Dell's figures above with a
  source on each, plus labelled estimates `upper_arm_m`, `reach_m`,
  `arm_mass_kg`, `joint_friction_nm`, `clamp_plate_m`);
  `balanced_mass(setting)` (linear in the anchor offset from 2.2 to
  10 kg); `drift(m, setting, theta) -> "holds" | "rises" | "sinks"`;
  `hold_band_kg(theta)`; `pole_moment(m_left, m_right, reach_left,
  reach_right, directions)`; `clamp_force(moment)`;
  `fits(monitor) -> verdict with reasons` (size, VESA, weight, with both
  of Dell's size limits shown when they disagree).
- Trace (`simulate()`): clamp on a 30 mm desk → first arm, U2724D, wrong
  tension (it rises at level) → tension set → swing through ±32° (holds)
  → second U2724D → both arms full forward (59.3 N·m, the hero counter
  `poleMomentNm`) → swap in a 10 kg monitor at the old setting (sinks) →
  re-tension → a 39-inch monitor offered (refused on size). Hero counter
  that exists to be 0: `monitorsDrifting` on every settled step.
- `ArmView.tsx`: a side elevation with the parallelogram, the spring, the
  weight and spring torque curves over the swing, and the pole moment
  arrow; the tension dial shows the 2.2 to 10 kg band and the monitor's
  mass as a tick.

## Implementation steps

1. Re-read the dell.com page and knowledge article live, download the
   MDA20 user's guide (arm dimensions, tension adjustment, clamp plate
   size), and read panel-only weights and VESA patterns from the Dell
   datasheets of the four monitors in the fit table.
2. Scaffold the twin and write `arm.py` with tests pinning: 4.55 : 1
   range, Δm = 0.408 kg at L = 0.25 m and τ_f = 1 N·m, ±32.1° from
   266 mm, 118.7 N·m and 59.3 N·m, 1.19 kN at a 0.10 m plate, the U2724D
   "fits" verdict, and both size limits reported when they disagree.
3. Write the trace, `ArmView`, anatomy (pole, clamp, lower and upper arm,
   spring, tilt head, Quick Release plate) and catalog pages with Dell's
   figures and sources, every estimate labelled.
4. Register the twin and add it to the suite's index and smoke tests.

## Acceptance criteria

- Every Dell figure in the twin carries a dell.com or Dell document
  source; every other number is labelled as an estimate.
- The pinned values above hold; `monitorsDrifting` is 0 on every settled
  step and positive on the two deliberate wrong-tension steps.
- The fit table's verdicts follow from the data, and the 27 / 34 in.
  disagreement is shown, not resolved silently.

## Effort estimate

L (1 to 2 days): a new twin from a template with a small, closed-form
mechanics model, a new kind of view (side elevation with torque curves),
and a source pass over four monitor datasheets.

## Risks

- Dell does not publish the arm's internal geometry or spring type; the
  twin must present the counterbalance as the standard mechanism for this
  kind of arm, not as Dell's stated design, until the user's guide or a
  teardown confirms it.
- Joint friction and upper-arm length are estimates and set the drift
  band directly; the twin should show the band's formula next to the
  number.
- The desk-edge force depends on the clamp plate size and desk material;
  the twin should not claim a desk will or will not fail.

## Status history

- 2026-12-17: Proposed (catalog run, 16:00 ET slot, started from the
  channel). dell.com US product page read 2026-12-17 ($369.99, Add to
  Cart, GP1MK / 482-BBDH, 3-year warranty, 19 to 27 in. in the spec
  table); Dell knowledge article 000153027 read 2026-12-17 (19 to 34 in.,
  2.2 to 10 kg, 266 / 548 mm, 53 mm clamp, 50.8 mm grommet); U2724D
  datasheet read 2026-12-17 (4.49 kg panel only, VESA 100 × 100). Arm
  geometry, friction and clamp plate are estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
