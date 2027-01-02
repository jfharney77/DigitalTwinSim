# PhysicsClient — client-device power & thermal simulator

First app of the physics suite (`physics_specs/07-client-devices.md`,
plan in `physics_specs/BUILD_PLAN.md`): the R760 thermal twin's engine
generalized to the machines that sit on desks and laps. Two product
personalities in one app — **Alienware** (laptop or desktop tower) and
the **Dell Pro Max Plus** mobile workstation with its optional discrete
NPU (the Qualcomm AI 100 PC Inference Card). On the shipping Dell Pro Max
16 Plus that card takes the discrete GPU's slot; the simulator keeps both so
the GPU-vs-NPU comparison runs on one chassis, and says so in the UI. The
promax presets use the real machine's 96 Wh pack and 280 W adapter.

The mechanics servers never meet, each asserted in the tests:

- **PL2 → PL1 burst-then-fade** (τ ≈ 28 s boost window) — the shape that
  defines laptop benchmarks; `fps_minute_1 > fps_minute_15` is a test.
- **The shared thermal budget** — laptop CPU/GPU/NPU share heat pipes;
  the allocator favors the GPU under game load and clips the CPU. The
  desktop tower is the control group: separate coolers, no budget state.
- **The skin cap** — a slow (τ ≈ 120 s) chassis zone with a hard 46 °C
  contact limit that overrides fan logic entirely. The cap acts on the
  surface temperature by default, or on what a hand feels when the build
  names a shell material (see "What the hand feels").
- **Battery arithmetic** — runtime = Wh × health × 0.92 ÷ W, verified
  against the readout; the undersized charger drains the pack while
  plugged in, and the tick-level supply identity
  (adapter + discharge = system + charge) holds in every regime.
- **Tokens per joule** — the LLM preset runs on CPU, GPU, or NPU;
  rate ranks GPU > NPU > CPU, efficiency ranks NPU > GPU > CPU.

## Run

```
./scripts/start_all.sh     # backend :8031 background, frontend :5204 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend unit tests: `cd frontend && npm test` (`node --test`, no browser)

## Watts on the map

The device map draws the three client mechanics as well as temperature
(`frontend/src/powerGlyphs.ts`, pure; drawn inside `DeviceView.tsx`):

- **The supply bar** under the map. The lower row is the sources (charger or
  PSU, and battery), the upper row the loads (base, fans, CPU, NPU, GPU,
  charging), on one watt scale that is fixed for the run: the largest rating
  the run uses, or the largest total if the load goes past it. The two rows
  are the same length on every tick. A white tick marks the charger's or
  PSU's rating. When the pack discharges with the wall connected its segment
  takes a warning colour and the words "battery helping the charger". The
  loads are coloured by the source paying for them; the wall's watts are
  assigned to base, fans, CPU, NPU and GPU in that order, which is a drawing
  convention (electrically it is one rail). A machine that is off draws an
  empty bar.
- **Engine watts** under the temperature in the CPU, GPU and NPU zones; a
  dash for an engine the build does not have.
- **The PL2 boost window** as a bar on the CPU zone's top edge, from the
  trace field `boostLeftS` and the response's `boostWindowS`. For three
  ticks after it empties the CPU's label shows the step, such as
  "88 → 55 W". The window (28 s) and the PL2 multiplier (1.6×) are
  estimates: `backend/app/constants.py`, `pl2_tau_s` and `pl2_multiplier`.

The node tests run on traces saved from the engine in
`frontend/test/fixtures/supply-traces.json`;
`backend/tests/test_frontend_fixture.py` fails when that file is stale and
says how to regenerate it.

## Fan noise (DCI-064)

Noise is the fan law for sound power plus the room, added as energy
(`engine.fan_noise_dba`, pure):

    L_fan = 52 + 50·log10(speed fraction)
    L     = 10·log10(10^(L_fan/10) + 10^(L_room/10))

Halving fan speed takes off 15.05 dB, two equal sources read 3.01 dB above
either, and the meter never reads below the room. A machine that is off
reads the room.

| Fan % | Fan alone | In the 20 dB(A) room | In a 35 dB(A) room |
|---|---|---|---|
| 20 (floor) | 17.1 | 21.8 | 35.1 |
| 40 | 32.1 | 32.4 | 36.8 |
| 55 (quiet cap) | 39.0 | 39.1 | 40.5 |
| 100 | 52.0 | 52.0 | 52.1 |

All three constants are estimates (`constants.py`: `fan_noise_k_db`,
`fan_noise_max_dba`, `room_dba`). The 50 dB-per-decade slope is the usual
fan-law figure for a fan of fixed size; it was seen only as excerpts in search
results, no handbook was opened, and real blowers run roughly 40 to 60. The
model is first-order: one source for all fans, and no account of how
A-weighting shifts as the blade-pass tone moves with speed. The room is a
scenario input (`environment.roomDba`, default 20; the Environment panel
offers 35 for an open office). The Instruments panel adds a loudness figure
beside the room by the 10 dB-per-doubling rule of thumb, and says it is one.

What the old quadratic got wrong, in this app's own scenario: `quiet-cost`
moves the fans from about 50% to about 40%, which is 37.1 to 32.4 dB(A), a
4.7 dB saving (the quadratic said 2.5). The quiet cap itself (55%) is 13 dB
below full speed, not the 19.5 dB the quadratic gave.

## What the hand feels (DCI-105)

A surface and the skin that touches it settle at once to the mean of their
temperatures weighted by thermal effusivity, `e = √(kρc)`
(`engine.contact_temp_c`, pure):

    T_contact = (e_shell·T_surface + e_skin·T_skin) / (e_shell + e_skin)

With skin at 33 °C (`skin_ref_c`, an estimate), a 46 °C surface feels like
45.4 °C in aluminium, 44.9 °C in a magnesium alloy, 40.2 °C in glass and
36.9 °C in ABS. The formula is for a touch of seconds to a few minutes. Over a
long contact the interface drifts to the surface temperature, so the trace
carries both: `skinContactC` (short touch; null when the material is not
stated) and `skinContactLongC` (equal to `skinTempC`). The surface in question
is the palm rest on a desk and the underside on a lap (`onLap`).

- `DeviceConfig.shell` has a material for each of the two surfaces:
  `not-stated` (the default), `aluminium`, `magnesium-alloy`, `glass`, `abs`.
- `DeviceConfig.skinCapMode` is `surface` (the default, today's behaviour) or
  `contact`. In `contact` the 46 °C cap is compared with the short-touch
  temperature of the palm rest. On a lap, and when the palm rest's material is
  not stated, it is compared with the surface temperature, as in `surface`.
- The guided scenario `same-heat-different-hand` runs one AAA load at 28 °C on
  two hypothetical shells. The traces are identical until t=238 s (surface
  46.65 °C on both); there the aluminium palm rest feels like 46.0 °C and its
  governor clamps, while the ABS one feels like 37.1 °C and runs on at full
  power to a 49.5 °C surface.

What is sourced and what is not:

- **Read:** the contact formula and the definition of effusivity (Wikipedia,
  "Thermal effusivity"); aluminium's conductivity, density and heat capacity
  (Wikipedia, "Aluminium"; the pure metal).
- **Estimates:** the magnesium-alloy, glass, ABS and skin properties
  (textbook-order values, not re-read), the 33 °C skin temperature, and skin's
  effusivity, which varies from roughly 1,000 to 1,800 with site and blood
  flow.
- **Not stated by Dell on the pages read:** any palm-rest or underside
  material for these machines. Dell's Alienware laptop page names "anodized
  aluminum and magnesium alloy" for the range without assigning them to parts.
  Every product preset keeps `not-stated`; the two presets that name a
  material are called illustrative.
- **Touch-temperature limits are not applied.** IEC 62368-1 and ISO 13732-1
  were not opened. A UL technical brief on IEC 62368-1 (2010) was, and its
  abridged table is served at `/api/constants` (`touchLimitsTs1`) for
  reference: 48 °C for metal and plastic alike held longer than a minute,
  51 against 60 °C for 10 s to 1 min. Those are surface temperatures, with the
  material already folded in, so they are not limits on a contact temperature.
  `contact` mode therefore uses this model's single 46 °C and says so in a
  configuration rule.

## Where battery health comes from (DCI-063)

The build panel's battery-health slider was an unexplained input. **Age this
pack…** under it turns a use pattern, a Dell charge mode, a pack temperature
and a number of years into a capacity loss, split into calendar fade (time
held at a charge level, Arrhenius in temperature, linear in open-circuit
voltage) and cycle fade (square root of charge throughput, with depth of
discharge and mean voltage), and one button puts the result on the slider.
Nothing else in the simulator reads it; the default scenario still runs at
100 %.

- Model: `twinkit/battery_aging.py` (pure, `math` only): the virtual-time
  integrator, the charge modes as segment generators, `CELL_MODELS` keyed by
  source. Tests: `twinkit/tests/test_battery_aging.py`. Derivation and
  caveats: [`MODEL_battery_aging.md`](MODEL_battery_aging.md).
- App: `backend/app/aging.py` (six worked profiles), `GET /api/aging`
  (leveled), `POST /api/age` (422 for a day the mode cannot run, such as an
  80 % discharge from a 60 % hold). Frontend: `components/AgingPanel.tsx`.
  The slider now runs 50 to 100 in steps of 1 so it can show the result.
- The lessons are tested as inequalities: holding lower extends a docked
  pack's life; ten degrees costs more than Primarily AC Use saves; a mobile
  user saves a smaller share. With the constants as written: docked at 100 %
  reaches 80 % after 3.4 years, at 80 % after 4.6 years (14.5 months more).

Sources. Dell's charge modes, read 2026-12-10 in Dell KB 000123069
(https://www.dell.com/support/kbdoc/en-us/000123069/how-to-troubleshoot-dell-laptop-battery-issues):
Standard charges to 100 %, Primarily AC Use limits charge to 50 to 80 %,
Adaptive learns usage patterns, ExpressCharge charges to 80 % in about an
hour, Custom stops at a set limit. The aging law's form is Schmalstieg et
al., J. Power Sources 257 (2014) 325-334
(https://doi.org/10.1016/j.jpowsour.2014.02.012), known only from
its abstract: the paper is paywalled and no open copy was found, so its constants are the
values DCI-063 wrote down from memory and are carried as estimates. The
open-circuit voltage table, the Adaptive approximation and the pack
temperatures are estimates too.

## Dell Pro Max 14 (DCI-157)

Two presets, `pm14-100w` and `pm14-130w`, that differ only in the adapter,
and a guided scenario, `pm14-burst` (`#scenario=pm14-burst`, stress load on
the 100 W adapter, compare preset the 130 W one). `GET /api/pm14` serves every
figure with its source, the burst arithmetic on both adapters, and the
scenario's three counters (adapter W, battery assist W, minutes to the
shutdown floor) at the burst and at the sustained point. Code:
`backend/app/pm14.py`; tests: `backend/tests/test_pm14.py`.

- The arithmetic, with the vendors' ceilings: 115 W (Intel's maximum turbo)
  + 75 W (NVIDIA's top) + 15 W (estimate) = 205 W; the battery supplies 105 W
  of a burst on the 100 W adapter and 75 W on the 130 W one (65 to 105 W and
  35 to 75 W across NVIDIA's whole GPU range). Sustained 45 + 50 + 15 = 110 W:
  10 W from the pack on 100 W (7.2 h to empty), 20 W spare on 130 W.
- The simulator's own run is smaller: its burst is the generic 1.6 x the
  sustained limit (72 W, not 115 W). On 100 W the pack supplies about 48 W in
  the burst and 13 W at the sustained point; on 130 W it helps in the burst
  only and then charges.
- Sources read 2026-12-10: Intel's 265H page
  (https://www.intel.com/content/www/us/en/products/sku/241750/intel-core-ultra-7-processor-265h-24m-cache-up-to-5-30-ghz/specifications.html):
  28 W base, 115 W maximum turbo. NVIDIA's comparison
  (https://www.nvidia.com/en-gb/products/workstations/professional-laptops/compare/):
  RTX PRO 500 Blackwell 35-75 W including Dynamic Boost. dell.com's product
  page (https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-max-mc14250-laptop),
  marked Unavailable: 72 Whr, 1.79 kg, 313.00 x 227.30 mm, "45W" on the 265H
  line, no adapter wattage. The 100 W and 130 W adapters are DCI-157's reading
  of Dell's Swedish spec sheet, which returned 403 here, so they are carried
  as estimates. The sustained CPU (45 W) and configured GPU (50 W) are
  estimates; Dell publishes neither.
- Not done: the 14-inch skin ceiling. No 16-inch footprint was read to scale
  from, and the engine's chassis budget and skin model are 16-inch ones, so
  the preset runs on them and the README says so.

## Dell Pro 24 All-in-One (DCI-162)

A third form factor, `aio`: no battery, an internal supply (`psuClass`
bronze or platinum) and a panel (`panelW`) that draws from that supply
whenever the machine is on. Presets `pro24-aio` and `pro24-aio-240`, guided
scenario `#scenario=label-says-65w`, lab `#lab=the-label-says-65w`, device map
`aio`, figures and sources at `GET /api/pro24` (`backend/app/pro24.py`).

    P_wall x eta(load) = P_cpu + P_panel + P_platform (+ fan)

Under stress the CPU holds 121 W for the boost window (28 s, an estimate) and
65 W after it; the supply peaks at 151.5 W of 160 and settles at 93.6 W. The
wall draws 110.8 W on Bronze and 102.6 W on Platinum on the plateau.

- **Read 2026-12-11.** Dell's QC24250 owner's manual, power ratings: one
  supply, 160 W 80 PLUS Bronze
  (https://www.dell.com/support/manuals/en-ie/dell-pro-qc24250-aio/dell-pro-24-aio-low65-qc24250-owners-manual/power-ratings?guid=guid-6a7c038c-fdc3-45bf-bbe9-bc03a27ec594&lang=en-us).
  Operating environment: 10 to 35 °C
  (https://www.dell.com/support/manuals/en-ie/dell-pro-qc24250-aio/dell-pro-24-aio-low65-qc24250-owners-manual/operating-and-storage-environment?guid=guid-66716c57-d0fe-4f69-ab0b-1ed03be929ae&lang=en-us).
  Ports: a PowerShare port, no wattage stated, so USB loads are not modeled.
  80 PLUS thresholds, summarised: https://en.wikipedia.org/wiki/80_Plus
- **Taken from DCI-162, not re-read.** Intel's 65 W and 121 W, the panel's
  23.8 in and 250 nits, the 240 W Platinum supply in Dell's brochure.
- **Estimates.** Panel 15 W, platform about 15 W, the all-in-one's thermal
  resistances and preheat.
- **Pairing to confirm.** The 240 W preset is a what-if: the owner's manual
  lists only the 160 W supply for this model.
- Both efficiency curves are thresholds a badge requires, not measurements.

## Dell Pro Max 18 Plus (DCI-212)

Presets `promax18-165` and `promax18-280`, guided scenario
`#scenario=adapter-in-the-box`, figures at `GET /api/pm18`
(`backend/app/pm18.py`).

**The empty-pack rule** applies to every laptop: plugged in, short of power and
the pack at its 2 % reserve, CPU, GPU and NPU are scaled together so the
system draws no more than the adapter (`plState` `adapter-limited`). It is
this model's rule. On 165 W under stress the pack reaches 2 % at t=4,670 s and
the GPU then holds about 106 W of 175 and the CPU 33 W of 55; on 280 W the pack
never moves; unplugged the machine powers off at 1,316 s.

- **Read 2026-12-11.** Dell's owner's manual asks for 280 W with discrete
  graphics, says a smaller adapter charges more slowly and warns, and names
  90 W as the minimum
  (https://www.dell.com/support/manuals/en-us/dell-pro-max-mb18250-laptop/dell-pro-max-18-plus-mb18250-owners-manual/power-adapter-requirements-of-dell-pro-max-18-plus-mb18250?guid=guid-0c16b42c-281e-49a3-8778-bc65f3ad058a&lang=en-us).
  Its 280 W adapter delivers 48 V at 5.83 A
  (https://www.dell.com/support/manuals/en-us/dell-pro-max-mb18250-laptop/dell-pro-max-18-plus-mb18250-owners-manual/power-adapter?guid=guid-734fb61c-7d03-4130-b047-91788f27d9bd&lang=en-us).
  StorageReview, summarised: 175 W GPU limit, 3 h 39 min PCMark battery run
  (26.3 W average)
  (https://www.storagereview.com/review/dell-pro-max-18-plus-blackwell-rtx-pro-5000-performance-to-go).
- Dell documents a gentler scheme on older models, summarised: Hybrid Power
  draws at most about 5 % an hour and is off below 20 %
  (https://www.dell.com/support/kbdoc/en-us/000143915/). The MB18250 is not
  listed. The real machine may therefore cap far earlier than this model does.
- **Not stated** on any page read: GPU watts from Dell, or how firmware shares
  power on the 165 W adapter.
- The preset runs on the 16-inch chassis budget, skin model, fan resistance and
  two-fan map; three fans change only the fan power. The model is skin-limited
  from about five minutes on either adapter.

## Dust on the fins (TI-031)

A fan tachometer reports rotation, not airflow. `environment.dustPct` (0 to
60, default 0, absent from the wire at 0) is the share of airflow dust takes
away at any fan speed, `a = 1 - dust`. It does two things:

- multiplies the fan term of the die model (`0.35 + 0.65 * speed * a`), so the
  controller holds the clean temperature by spinning `1/a` times faster
  (4.85 dB at 20 % loss, by the fan law);
- multiplies a laptop's shared thermal budget by `a^0.8`.

A `clean-filter` event sets dust to 0. The summary of a dusty run carries
`extraNoiseDb` and `sustainedLostW`, both against the same scenario run clean,
over the last minute before cleaning. The guided scenario is
`#scenario=dusty-after-two-years` (30 %, cleaned at 600 s).

What to read with care:

- The budget is cut when the load exceeds the lowered ceiling, whether or not
  the fan is at full speed. On the default build at AAA load, 10 % dust only
  adds noise; 20 % also costs watts with the fan near 63 %.
- Above about 45 % dust the budget cut is so deep that the fans have less to
  remove, and a dusty machine can read quieter than a clean one. Real firmware
  would more likely hold the fans high.
- Towers and the all-in-one get louder but have no budget to lose. The skin
  zone does not depend on airflow in this model.
- The 0.8 exponent is that of turbulent forced convection
  (https://en.wikipedia.org/wiki/Nusselt_number, Dittus-Boelter) and is an
  estimate. Narrow laptop fins may run laminar, where it is lower.
- One factor only: a real clog also changes the fan's pressure curve.
- Nothing says how long dust takes to build up. Dell's overheating article
  (https://www.dell.com/support/kbdoc/en-us/000130867, read 2026-12-12) says
  to clean the air vents and names lint and dust on the cooling fins.

## Brand-map page (`#brands`)

The static explainer from `physics_specs/10-additional-products.md` §8:
Dell's January 2025 client rebrand — **Dell** (consumer, absorbing
XPS/Inspiron), **Dell Pro** (née Latitude/OptiPlex), **Dell Pro Max** (née
Precision), each with Base/Plus/Premium tiers, Alienware left unchanged —
the scheme that names both of this app's products ("Pro Max Plus" = the
workstation brand's Plus tier). Served leveled from `GET /api/brandmap`,
so the reading-level control applies to it like everything else. The 2026
course corrections are labeled by sourcing strength: the XPS revival
(CES 2026) and the return of Precision as "Dell Pro Precision" (Dell's
March 25, 2026 release, which also numbered the business notebooks Dell
Pro 3/5/7) are confirmed by Dell; the model-by-model mapping and any
retirement of the Pro Max name are marked *reported* — `tests/test_brandmap.py` enforces the labeling, the tier
ladder, the placement of "Pro Max Plus", and the twin cross-links.

## Graded labs (`#labs`, `#lab=<id>`)

Three labs on the `docs/LAB_PATTERN.md` recipe (`backend/app/labs.py`, pure;
`GET /api/labs`, `POST /api/labs/{id}/grade`; `tests/test_labs.py`). Every
constraint is a criterion measured from the trace, delivered work is a rate
averaged over the whole run (dark seconds count as zero), and the reference
solutions stay server-side. Work proxies and scores are illustrative. On the
static site the same `labs.py` grades in the browser under Pyodide.

| Lab | Difficulty | The lesson |
|---|---|---|
| `charge-while-you-play` | 1 | The pack only gets the charger's surplus over the system, and the opening PL2/GPU boost sets the peak the charger must cover. |
| `hour-of-tokens` | 2 | The battery divides by system watts, not engine watts: remove the passengers (idle GPU, spare RAM, background CPU), then run the NPU flat out. |
| `warm-lap-no-clamp` | 3 | On a lap the skin cap limits total internal heat, and a tenth of the charge power is heat: a right-sized charger hands watts back to the chips. |

## Companions

- `DellAlienware/` (:5176) — the same laptop's AC power path as a
  narrated trace (PSID handshake, hybrid power). This app is the
  continuous-physics side of that story.
- `DellProMaxPlus/` (:5186) — the NPU's data path (weights cross PCIe
  once, host idle during decode). This app prices the same inference in
  watts, dB(A), and tokens per joule.
- `DellPowerEdgeR760Thermal/` (:5203) — the engine this one extends.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## Fan loop (DCI-098)

The fan law here, `rpm += fan_kp × error` each tick, is an integral
controller, not the proportional one it was first called: its ringing
decays by √(1 − DT/τ) per tick whatever `fan_kp` is
([`docs/spec_fan_loop.md`](../docs/spec_fan_loop.md)). `DeviceConfig.fan_controller` selects
`"pi"` (a PI from `twinkit/fancontrol.py`, gain λ/ĝ with ĝ read from
`steady_air_c`, the tick's `ambient + preheat + P·R / cool` with rpm free, under the quiet-mode ceiling, at the speed where the loop will settle) or `"pi-fixed"` (one fixed
gain). The default stays `"integral"` and is left out of serialization, so
every existing trace and golden digest is unchanged. `quiet-cost` rings 27 times under the default law and once under the scheduled PI, and its 7 s of throttling go to 0. In the two skin-governed scenarios (`undersized-charger`, `same-heat-different-hand`) the governor's hysteresis lets the scheduled PI rest at a different clamp level and a higher fan speed, costing up to 11.5% more fan energy; the fixed-gain PI does not. The PI
constants are estimates and nothing here describes vendor firmware. The
option is reachable through the API only; this app's build panel has no
selector yet. Tests: `backend/tests/test_fan_loop.py`.

## Device rows (DCI-317, DCI-292, DCI-287)

Three products added as data. Each has a pure fact module exporting `SHEET`
(`app/d16p.py`, `app/pmp14.py`, `app/pv14.py`), one row in `app/devices.py`,
and a block appended to `CONFIG_PRESETS` and `GUIDED_SCENARIOS` in
`presets.py`. `GET /api/devices` serves every sheet: the facts with where each
came from, what Dell does not publish, and the row's arithmetic. The page shows
the sheet of the selected preset in one panel under the map. To add a row, write
the fact module, add it to `devices.py`, and append its presets; nothing else
in the engine needs to know the product.

Every new `DeviceConfig`, `Environment`, `SimEvent` and `SimState` field is
left off the wire while unset, so the earlier presets and scenarios answer byte
for byte as before.

**Dell 16 Plus 2-in-1 (DB06250), scenario `fold-it-back`.** A convertible has
a posture (`environment.posture`, or a `set-posture` event): desk, lap, tent,
stand, tablet held, tablet flat. Each posture is a row of `POSTURE_RULES` in
`constants.py`: a share of the desk budget, whether the intake is covered, and
which surface a person touches. The sustained processor watts are the share
times the 17 W desk budget: 17, 11.9 (lap and tablet flat) and 9.35 W (tablet
held). The trace names the `governing_limit` on every tick.

- Read on dell.com on 2026-12-19: $1,429.99, Core Ultra 5 226V, 64 Whr, 2.05 kg,
  aluminium LCD and base covers, a plastic palm rest (the plastic is not named,
  so the palm rest stays `not-stated`). Intel: 17 W base, 37 W turbo, 8 W
  minimum assured.
- Estimates: every posture share, the 65 W adapter, the 6 W for the rest of the
  system, and which postures cover the intake. No Dell manual was read, so the
  hinge range and vent positions are assumptions.
- The budget applies at once, so Intel's 37 W turbo never shows in this run,
  and the skin stays near room temperature: the posture budget, not the skin
  cap, is what holds the processor.

**Dell Pro Max 14 Premium (MA14250), scenario `same-watts-wider-chip`.** The
RTX PRO 2000 has 3,328 cores against the RTX PRO 1000's 2,560 (NVIDIA, read
2026-12-19). When power is the limit, clock goes as `(P / (N·w))^(1/α)` and
render rate as `N × clock`, so at equal watts the wider chip leads by
`1.3^(1 − 1/α)`: 1.17 at the model's α of 2.5, 1.14 at 2, 1.19 at 3, and 1.30
only when neither is held down. `shell_area_mm2` scales the skin resistance by
footprint: this shell is 92.8% of the Pro Max 14's.

- Read on dell.com: $5,032.00 as configured, the two cards $300 apart, 72 Whr,
  1.61 kg, 310.60 × 212.46 mm.
- Estimates: α, the watts a core takes at full clock, and the 50 W GPU draw
  (Dell publishes no GPU power for this chassis; both cards run at the same
  watts here).
- In a 22 °C room on a desk neither 14-inch shell reaches the 46 °C skin cap,
  so the scenario runs in a 35 °C room. There the MA14250 is skin-limited from
  266 s and the wider MC14250 shell from 419 s.

**Dell Pro 14 Essential (PV14250), scenario `charger-in-the-drawer`.** The UK
page says "Charger not included" and "This device charges at 27 - 53W".
`sink_min_w` and `sink_max_w` make that a window: the laptop takes
`min(charger, 53)` W, and nothing from a charger under 27 W. A 65 W and a
100 W charger give identical traces. From 10% on a 30 W charger in office work
the 54 Wh pack reaches 80% in about 108 minutes.

- Read on dell.com: UK £1,166.05 inc VAT as configured; US $1,349.00 and for
  sale, 54 Wh only. Intel Core 7 150U: 15 W base, 55 W turbo.
- Estimates: 5 W for the rest of the system. What the laptop does under 27 W is
  not published; taking nothing is this model's rule and is labelled so.
- In a turbo burst on a 100 W charger the engine has the pack supply 7.1 W.
  The spec's 12 W assumed 10 W for the rest of the system and is pinned as
  arithmetic beside the engine's figure in `tests/test_device_rows.py`.

## Charge curve, adapter heat, a small tower and the engine bars (DCI-305, DCI-282, DCI-297, DCI-286)

Four additions. The adapter, the tower and the bars are config fields left out
of the wire while unset. The charge rule was one too until 2026-12-30, when it
became every laptop's.

**Charging in pack-relative rates (DCI-305).** `twinkit/charge.py` holds one
charge rule: a constant rate that is a multiple of the pack's capacity, then a
taper whose current falls exponentially to 5 % of the constant rate and ends.
Every laptop here charges on it, in `express` mode unless
`DeviceConfig.charge_curve` names `standard` or `boost`; a build that names its
mode also carries `charge_stage`. Presets `charge-express-68wh` and
`charge-express-97wh`, scenario `an-hour-to-eighty`.

- The express (0.8 C) and boost (1.05 C to 35 %) rates are fitted to two times
  Dell states: Dell KB 000123069 and the AC16250 Owner's Manual, both read on
  2026-12-29. The standard rate (0.5 C), the 80 % knee, the 5 % termination
  share and the temperature window are estimates.
- **Regression note, 2026-12-30.** Until then every laptop took a fixed 90 W
  (`charge_rate_max_w`, now removed with `charge_taper_pct`) and tapered to
  zero. The charge watts, the battery level and what follows from them (wall
  draw, charging heat) moved wherever a pack charges:

| Pack | Watts before | Watts now | Empty to 80 % before | Now |
|---|---|---|---|---|
| 54 Wh | 90 | 43.2 | 28.8 min | 60 min |
| 68 Wh | 90 | 54.4 | 36.3 min | 60 min |
| 72 Wh | 90 | 57.6 | 38.4 min | 60 min |
| 90 Wh | 90 | 72.0 | 48.0 min | 60 min |
| 96 Wh | 90 | 76.8 | 51.2 min | 60 min |
| 97 Wh | 90 | 77.6 | 51.7 min | 60 min |

  An adapter with less than that to spare still sets the rate, as before.
- The lab `charge-while-you-play` asked for 30 to 75 % of a 90 Wh pack in half
  an hour, which needs 81 W and the pack now takes 72. Its target is 65 %.
- The preset `charge-fixed-68wh` is gone: it showed the rule this one replaced.
- The pack's temperature is not modeled here, so the module's charge-inhibit
  window never acts in this app.

**The adapter's own heat (DCI-282).** `app/adapter.py` gives a named adapter a
loss curve (`0.4 + 0.0402·P + 0.000428·P²` W), a wall draw and a one-lump
surface temperature (`rise = loss / (h·A)`, first-order lag `m·c / (h·A)`).
`DeviceConfig.adapter_id` and `adapter_placement` opt in; the trace carries
`adapter_loss_w`, `adapter_wall_w` and `adapter_surface_c`. Presets
`pm14-gan-desk` and `pm14-gan-cushion`, scenario `the-bricks-own-heat`.

- At 100 W out: 8.70 W lost, 108.7 W at the wall (the flat 0.90 reads 111.1).
  Rise 36.9 K with all faces free and 53.5 K on a desk; 13.1 and 18.9 K at
  45 W. Time constants 21 and 30 minutes.
- Nothing about the adapter was read from Dell: its product page redirected to
  the accessories category on 2026-12-19. Name, part, price, size, weight and
  ratings are quoted from the catalog item; the curve, the film coefficient,
  the specific heat and the no-load draw are estimates.
- The temperature is an energy balance, not a safety figure. No
  over-temperature protection is modeled, so the cushion's steady figure
  (about 128 °C at full load) is one a real adapter would not reach.

**Dell Pro Precision 7 T1 (DCI-297).** The catalog item wants this machine
inside `DellProMaxTowerT2`; this build could not edit that twin, so it is a
device row here: `app/pw7t1.py`, presets `t1-office`, `t1-cad`, `t1-ai-max`,
scenario `small-supply-holds-the-turbo`.

- The ledger (rating less card less rest) at a 90 W rest: 270, 125, 170 and
  25 W for the four supply and card pairs, so 57 W of the Core Ultra 9 285's
  182 W turbo is held on the 360 W supply with the 145 W card, and the 260 W
  supply with that card is refused. At a 50 W rest: 310, 165, 210 and 65 W.
- 150 W of DC load: 164.0 W at the wall on 360 W Platinum, 177.4 W on 260 W
  Bronze (80 PLUS minimums from `twinkit/eightyplus.py`), 26.8 kWh over 2,000
  hours.
- The simulator enforces no turbo limit from the supply. Its trace reads about
  380 W of DC load in the burst on the 360 W supply, because its own rest is
  about 31 W and its GPU bursts 15 % over its limit.
- Read on 2026-12-19: dell.com's product page (size, weight, slots, prices,
  65 W) and NVIDIA's pages (145 W, 70 W, 50 W). Quoted, not re-read: the two
  supplies (a reseller's copy of Dell's sheet) and Intel's 182 W.

**Bars on "Results by engine" (DCI-286).** `LegTable` draws a tokens-per-second
bar and a tokens-per-joule bar per row on one scale per column, hatches the
part of the efficiency bar spent outside the engine, and tags a finished row
another finished row beats on all four columns (`frontend/src/legGlyphs.ts`).
On `three-engines` the CPU row is beaten by the NPU; the platform takes 24 %
of the GPU's tokens per joule, 49 % of the NPU's and 38 % of the CPU's.

## The tower's supply (DCI-275)

The tower's default supply reads 90, 92 and 89% at 20, 50 and 100% load,
labelled Gold-class. In the 80 PLUS table that is Gold at 230 V only; Gold at
115 V is 87, 90 and 87%. `DeviceConfig.psuClass: "gold"` (the "PSU
efficiency" menu) runs the 115 V figures. The default is unchanged: which
outlet the label means is the owner's to settle.
