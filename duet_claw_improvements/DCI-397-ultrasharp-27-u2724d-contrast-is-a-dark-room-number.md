# DCI-397 Dell UltraSharp 27 Monitor (U2724D) in PhysicsDisplay: a QHD 120 Hz IPS Black panel on 23.9 W, and the contrast the viewer actually sees, so Dell's 2,000:1 is a dark-room number that the room's light cuts to about 310:1 at 300 lux, where ordinary IPS would show about 270:1 (the screen's reflectance is an estimate)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-17

## Summary

Add the Dell UltraSharp 27 Monitor (U2724D) to `PhysicsDisplay` as a panel
class, `ipsblack-27qhd`, and with it the twin's first model of **what the
viewer sees** rather than what the monitor draws: the contrast of the image
in the room's light.

The product is current on dell.com: the US product page ("Dell UltraSharp
27 Inch Monitor - U2724D", manufacturer part 6WJY0) was read on 2026-12-17
and shows a Dell price of $439.99 with Add to Cart. Figures from that page,
quoted as listed:

| Item | Dell's figure |
|---|---|
| Resolution, refresh | 2560 × 1440 (QHD), 120 Hz |
| Panel | IPS Black, 2,000:1 native contrast |
| Brightness | 350 nit |
| Colour | 100 % sRGB, 100 % BT.709, 98 % DCI-P3, 1.07 billion colours, Delta E < 2 |
| Response | 5 ms GtG (Fast), 8 ms GtG |
| Surface | Anti-glare, 3H hardness (haze not listed) |
| Pixel pitch | 0.2331 mm |
| HDR | No |
| Power | Operating 23.90 W, maximum 85 W, standby 0.5 W, off 0.3 W, 54.4 kWh per year, ENERGY STAR (8.0) |
| Power to a laptop | None (USB-C upstream is data only; one USB-C downstream port charges at 15 W) |
| Video in | DisplayPort 1.4, HDMI 2.1 (up to QHD 120 Hz), plus DisplayPort out |

Two lessons come with it:

1. **The cheap 27-inch draws less than the twin's other 27-inch.** The
   twin's `edge-27` (U2723QE class, 4K) carries 9 W of electronics and a
   29 W backlight; this class is QHD with no power delivery to a laptop, so
   its maximum (85 W) is well under half of `edge-27`'s 220 W and its
   operating figure is 23.9 W. The class sits beside `edge-27` as the "same panel
   technology, fewer pixels, no hub" comparison.
2. **Contrast is a dark-room number.** IPS Black doubles native contrast
   (2,000:1 against about 1,000:1 for ordinary IPS), which halves the black
   level. But the room adds light to both white and black by reflection off
   the screen, and that added light swamps a 0.175-nit black very quickly.

## The contrast law (what the twin computes)

For a screen of white luminance L_w, native contrast C, diffuse reflectance
R_d under room illuminance E (lux), the reflected luminance is
L_r = R_d · E / π (a Lambertian approximation), and the contrast the viewer
sees is

  C_amb = (L_w + L_r) / (L_w / C + L_r).

Dell lists 350 nit and 2,000:1, so the native black is 0.175 nit. Dell does
not list reflectance; the twin uses R_d = 1 % as an estimate for a matte
anti-glare LCD, flagged wherever it appears, with 0.5 % and 2 % as the
sensitivity band. At full white (350 nit):

| Room | E (lux) | IPS Black (2,000:1) | Ordinary IPS (1,000:1) | Advantage |
|---|---|---|---|---|
| Dark room | 0 | 2,000:1 | 1,000:1 | 2.00× |
| Dim | 10 | 1,692:1 | 917:1 | 1.85× |
| Half-way point | 55 | 1,000:1 | 667:1 | 1.50× |
| Typical office | 300 | 311:1 | 269:1 | 1.16× |
| Bright office | 500 | 199:1 | 181:1 | 1.10× |

The advantage halves where L_r equals the IPS Black panel's own black,
0.175 nit, which is at E = 0.175 π / R_d: about 55 lux at R_d = 1 %
(110 lux at 0.5 %, 27 lux at 2 %). Above that, the room, not the panel,
sets the black. That is the honest version of the spec-sheet figure, and
the same law tells the reader why OLED's "infinite" contrast also stops
mattering in a lit office.

## Motivation

- PhysicsDisplay models watts and nothing the eye receives. Contrast is the
  figure people buy IPS Black for, and it has no model anywhere in the
  suite.
- DCI-132 (U2725QE) makes the backlight follow the room's light; this item
  is the other half of "the room matters": the room's light also lands on
  the black. The two compose: Auto Brightness raises L_w with E, and the
  law above says how much contrast that buys back.
- The U2724D is a current, mid-priced UltraSharp ($439.99 on dell.com on
  2026-12-17), a panel a reader may well have on their desk.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `PhysicsDisplay/backend/app/constants.py`: panel classes `edge-27`
  (U2723QE class: 9.0 W electronics, 29.0 W backlight, 220 W max),
  `miniled-32` (UP3221Q class: 15.0 W, 55.0 W, 2,000 zones) and
  `ipsblack-40` (U4025QW, DCI-062: 39.5 W operating, 12.0 W electronics,
  30.4 W backlight, 380 W max, 0.4 W standby, 140 W hub). No contrast,
  reflectance or illuminance constant exists.
- `engine.py`, `models.py`, `presets.py`: power per step from brightness,
  lit fraction and hub load; no "what the viewer sees" output.
- `frontend/src/components/MonitorView.tsx` draws the monitor and its
  zones; `Instruments.tsx` shows the power read-outs.
- Searched both branches and the catalog for `U2724`, "ambient contrast",
  "reflect" and "black level": no twin or item models them. DCI-062, DCI-237
  and DCI-272 quote IPS Black's 2,000:1 as a spec only.

## Proposed design

- `constants.py`: the `ipsblack-27qhd` class with Dell's figures above,
  each with `source` set to the dell.com page and its read date; the
  electronics/backlight split of 23.9 W is an estimate (flagged), chosen so
  the class's operating point at Dell's test brightness reproduces 23.9 W.
  New shared constants: `NATIVE_CONTRAST` per class (2,000 for both IPS
  Black classes, sourced; the `miniled-32` class gets its zone-dimmed
  figure only if Dell lists one, else none), `SCREEN_REFLECTANCE` 0.01
  (estimate, with the band), `ORDINARY_IPS_CONTRAST` 1,000 (estimate, used
  only for the comparison row).
- New pure module `backend/app/contrast.py`: `reflected_nits(E, R_d)`,
  `ambient_contrast(L_w, C, E, R_d)`, `half_advantage_lux(L_w, C, R_d)`,
  and `contrast_table(...)` producing the table above.
- Scenario gains an optional `ambient_lux` (default 0, which leaves every
  existing golden unchanged) and the state gains `contrastSeen` and
  `blackNits` per step. If DCI-132 has landed, reuse its `ambient_lux`
  field rather than adding a second one.
- Frontend: an `Instruments` read-out "Contrast you see: 311:1 (Dell lists
  2,000:1 in the dark)", and on `MonitorView` the black level drawn as a
  grey that lifts with the room's light.
- A preset `office-vs-dark-room` running the same image at 0 and 300 lux.

## Implementation steps

1. Re-read the U2724D product page live (price, power figures, part
   number) and look for its User's Guide for any reflectance, haze or
   test-brightness figure; record what is and is not listed.
2. Write `contrast.py` with tests pinning 2,000:1 at 0 lux, 310.6:1 and
   268.9:1 at 300 lux (R_d = 1 %), the 1.50× ratio at 55.0 lux, and the
   identity that the advantage tends to 1 as E grows.
3. Add the class constants with sources; a test that 23.9 W is reproduced
   at the class's reference brightness.
4. Thread `ambient_lux` through the scenario with default 0; confirm every
   existing golden trace is byte-identical.
5. Add the read-out and the black-level shading; the preset; README and
   `sources.json` entries.

## Acceptance criteria

- `ipsblack-27qhd` exists with every Dell figure sourced and every
  estimate flagged.
- `contrast.py` tests pass with the pinned values; existing goldens are
  unchanged with `ambient_lux = 0`.
- The `office-vs-dark-room` preset shows about 2,000:1 and about 311:1 for
  the same image, and the read-out says which part is an estimate.

## Effort estimate

L (about one day). The arithmetic is small; the work is sourcing (the
product page and the User's Guide), adding a class to a twin whose
constants all carry provenance, threading a new input without disturbing
goldens, and the two frontend read-outs.

## Risks

- Reflectance is the whole answer above about 50 lux and Dell does not
  publish it. The twin must show the band (0.5 % to 2 %), not one number.
- Real anti-glare screens also reflect specularly (a lamp's glare spot);
  the Lambertian term models diffuse room light only, and the README must
  say so.
- If DCI-132 lands first with a different ambient-light field, this item
  adopts it instead of adding another.
- Dell's 54.4 kWh per year rests on a duty cycle the page does not state;
  the twin carries it as listed and does not derive it.

## Status history

- 2026-12-17: Proposed (catalog run, 12:00 ET slot, started from the
  channel). dell.com US product page read 2026-12-17 ($439.99, Add to
  Cart shown); contrast table computed by script; reflectance is an
  estimate.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
