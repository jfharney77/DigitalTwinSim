# PhysicsRackPower — rack PDUs & UPS, the power layer under every rack

Product #6 of `physics_specs/10-additional-products.md` (Archetype A/F):
Dell-branded rack power accessories — today, resold APC NetShelter
metered/switched PDUs plus rack UPS units — as an interactive physics
simulator in the `DellPowerEdgeR760Thermal/` mold: **`POST /api/simulate`**
takes a Scenario (eight rack loads assigned to three phase feeds, per-phase
breaker ratings, a UPS battery with a chemistry and an age, timed events)
and returns Validation[] + a deterministic SimState[] trace + LogEntry[] +
Summary. The engine is pure (AST-checked); the playback clock lives in the
frontend.

## The one idea

Three lessons share one rack:

1. **Balance the phases.** Three feeds share the load only if you assign
   it evenly. Moving a server between phases never creates or destroys a
   watt — conservation is asserted per tick — but it converts a stranded
   breaker limit into headroom.
2. **Breaker math.** The NEC 80% continuous-load rule is drawn on every
   meter; ignore it and a simplified thermal-magnetic I²t curve trips the
   breaker on a delay proportional to the overload — taking every load on
   the phase down at once. Warn, don't block; then simulate the consequence.
3. **The battery truth gap.** UPS runtime = usable Wh × inverter η ÷ load W
   — but the front panel computes it from *nameplate* Wh until a self-test
   measures the fade that age and room temperature inflicted (VRLA ~6%/yr,
   aging ~2× per +10 °C; lithium far gentler — all labeled estimates). The
   engine discharges the *faded* Wh, so predicted/actual runtime differ by
   exactly the capacity fraction. The gap is the hero instrument, and the
   classic outage post-mortem, simulated.

## Run

```
./scripts/start_all.sh     # backend :8044 background, frontend :5217 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
(84 tests). Frontend: `cd frontend && npm run build`.

## Neutral current

The feed is the 230 V line-to-neutral branch of a 400 V three-phase supply
(`phase_voltage_v` in `constants.py`), which is a wye: the three phases share
one neutral conductor. The engine reports the current in it as `neutralAmps`
on every tick, and the phasor rose beside the phase meters draws it.

Derivation. The three phase voltages are 120° apart. Every load in this model
has the same power factor, so each phase current lags its own voltage by the
same angle φ = acos(PF). Write the currents as phasors with magnitudes
I_A, I_B, I_C:

    I_N = e^(−jφ) · (I_A + I_B·e^(−j120°) + I_C·e^(+j120°))

The factor e^(−jφ) has length 1, so it drops out of the magnitude. With
e^(∓j120°) = −1/2 ∓ j·√3/2:

    Re = I_A − (I_B + I_C)/2        Im = (√3/2)·(I_C − I_B)
    I_N² = Re² + Im² = I_A² + I_B² + I_C² − I_A·I_B − I_B·I_C − I_C·I_A

The engine evaluates the same polynomial as
½·[(I_A−I_B)² + (I_B−I_C)² + (I_C−I_A)²] (`engine.neutral_current`). That
form is a sum of squares, so rounding cannot make it negative and three equal
currents give exactly zero. It uses the unrounded phase amps and rounds the
result to 0.01 A.

Limiting cases, all tested in `backend/tests/test_neutral.py`: equal phase
currents give 0; one live phase gives that phase's whole current; two equal
phases and one empty give one phase of current; the result never exceeds the
largest phase current, and it is the same whichever phase is called A.

Worked values at 230 V and PF 0.98 (1 A carries 225.4 W):

| Phase watts (A / B / C) | Phase amps | Neutral amps |
|---|---|---|
| 3000 / 3000 / 3000 | 13.31 / 13.31 / 13.31 | 0.00 |
| 4000 / 3000 / 2000 | 17.75 / 13.31 / 8.87 | 7.68 |
| 4000 / 4000 / 0 | 17.75 / 17.75 / 0 | 17.75 |
| 6000 / 0 / 0 | 26.62 / 0 / 0 | 26.62 |

The second row by hand: the currents step down by a = 1000 / 225.4 = 4.437 A,
so the differences are a, a and 2a, and I_N = √((a² + a² + 4a²)/2) = a·√3 =
7.68 A.

What this number is not:

- It is the fundamental (50 or 60 Hz) current only. Switch-mode power
  supplies also draw triplen harmonics (the 3rd, 9th and so on), which are in
  phase with each other on all three phases and add in the neutral where the
  fundamental cancels. Supplies with active power-factor correction keep them
  small. The twin does not model harmonics, so a balanced rack reads 0 A here
  and would read a little more on a real meter.
- It is not a trip limit. No breaker watches the neutral in this twin. The
  conductor is sized to carry the current; nothing opens because of it.
- It assumes one power factor for every load. Loads with different power
  factors would turn their arrows by different angles and the closed form
  above would no longer hold.
- The "Balanced rack" preset is 700 / 600 / 700 W, so it carries 0.44 A in
  the neutral, not zero. The rose draws anything under 0.5 A as a dot
  labelled "N ≈ 0"; that threshold is a drawing rule, not physics.

A fourth graded lab, "Move one server so the neutral arrow shrinks"
(`NEUTRAL_ARROW` in `backend/app/labs.py`), is authored and tested and is not
served: the course cites this app's three-lab test by name. The note above it
in `labs.py` says what serving it takes.

## The phase-balance planner

`POST /api/plan` takes the same `Scenario` body as `/api/simulate` and answers
which servers to move and how many moves are worth making
(`backend/app/planner.py`, pure like the engine). It tries every assignment of
the loaded slots to the three feeds (3^8 = 6,561 when all eight carry a load),
keeps those whose fullest phase is at or under the continuous-load line
(0.80 of the breaker rating, NEC 210.19/210.20), and returns a ladder:

- the first rung is the rack as it stands, feasible or not;
- each later rung is the smallest neutral current reachable in at most that
  many moves, and appears only if it is the first feasible rung or strictly
  better than the one before;
- ties go to the smaller fullest phase, then to fewer moves, then to the move
  list that sorts first, so the answer is deterministic.

Amps per watt is 1 / (230 V x 0.98); the 0.98 power factor is an estimate, as
everywhere in this twin. The neutral is `engine.neutral_current`, the function
the trace uses, so a rung applied as `move-load` events reads the rung's own
figures on the next tick (`tests/test_planner.py` checks this for every rung of
four presets, and checks every rung against a separate brute-force search).

| Preset | As it stands | 1 move | 2 moves | 3 moves | 4 moves |
|---|---|---|---|---|---|
| One heavy phase (4 x 800 W on A) | 14.20 A, fullest 88.7 %, over the line | 9.39 A, 66.5 % | 3.55 A, 44.4 % | no better | no better |
| Lopsided rack (2,000 W on A) | 8.87 A, 55.5 % | 6.40 A, 44.4 % | 3.55 A, 33.3 % | 1.93 A, 25.0 % | 0.44 A, 19.4 % |
| Balanced rack | 0.44 A, 19.4 % | no better | | | |

Four equal loads on three phases leave one phase doubled, so 3.55 A is the
floor for the heavy-phase rack. The lopsided rack's best plan uses exactly four
moves; the best plan with exactly five is worse (1.93 A), which is why a rung
means "at most".

**Peak, not now.** A slot's planning watts are the largest it reaches over the
scenario: its configured watts and every `set-load` event. In `breaker-math`
(four servers go from 800 W to 1,200 W at t = 120 s) a plan made from the 800 W
figures needs one move and is over the line after the surge; the planner asks
for two. The page sends the rack as it stands at the playback cursor with the
events still to come, and when a coming load change raises a slot it also shows
the ladder for the watts drawn now, without Apply buttons.

**In the page.** "Plan the moves" sits under the phase meters. Apply queues a
rung's moves as `move-load` events at the cursor. The panel is hidden while the
labs are open, because it would answer the phase-balance lab. The guided
scenario `plan-the-moves` walks the lopsided rack from 8.87 A to 3.55 A to
0.44 A.

**Limits.** A real move of a single-corded server is a power cycle; this
ladder is for one PDU (two PDUs are below). The planner reads no breaker state: a phase that has already
tripped is planned from the watts plugged into it. It minimises the fundamental
neutral current only (see "Neutral current" for what that leaves out). Scripted
`move-load` events later in a scenario still fire after a plan is applied.

## Two PDUs: the second feed is not spare (TI-046)

`RackConfig.secondFeed` adds PDU B beside PDU A, each with three phase
breakers of the same rating ("PDU A/B" are the two strips; A, B, C are still
the phases). It is off by default and every existing answer is unchanged.

- Each load has `cords: 2` (default: half on each PDU, same phase letter) or
  `cords: 1` with a `feed`. When one PDU's supply or phase breaker is gone, a
  two-cord load moves whole to the other; a one-cord load goes dark with its PDU.
- **The UPS backs PDU A only.** PDU B runs on the utility, so a utility failure
  also takes B and the battery gets every two-cord load. A kinetic-model
  generator that has taken the full load re-energises B (an assumption).
- Events `fail-feed` and `restore-feed` (with `feed`) lose a PDU downstream of
  the UPS. A tripped breaker stays tripped through a restore.
- Each tick carries `feeds.A` and `feeds.B`: watts, amps, percent, tripped
  phases, neutral and `failoverPct`, what each phase would carry if the other
  PDU died now. The top-level phase watts and amps are both PDUs' together; the
  phase percent is the higher breaker's; neutral, harmonic and thermal-breaker
  readouts are the worse PDU's.
- A `failover` rule warns above 80%. With two-cord loads that is 40% per PDU.
- `/api/plan` answers a two-PDU rack with the fewest servers to take off so that
  either PDU can be lost, once keeping phases and once allowing re-plugging.
  The neutral ladder is not offered there.
- The graded labs ignore the second PDU, which would otherwise halve every
  reading.

Worked case, guided scenario `the-second-feed-is-not-spare`: four two-cord
1,127 W servers on phase A are 2,254 W (10.0 A, 62.5% of 16 A) on each PDU.
PDU B fails at t = 60 s, PDU A carries 4,508 W (125%), and the i2t
accumulator, 1.25² − 1 = 0.5625 a second, trips it at t = 166 s. A round
2,300 W per PDU would be 63.8% at the twin's 0.98 power factor, 127.5% after
the failure, and a trip after 95 s.

**What is assumed.** Two supplies share the load evenly. Dell servers can be
set to hot spare, where one supply sleeps and the other carries almost all of
the load ([Dell, "PowerEdge: Power Settings"](https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings);
[a Dell owner's manual, "Hot spare feature"](https://www.manualslib.com/manual/2733760/Dell-7cx5t.html?page=82)).
The twin models hot spare off, which the first says to choose for an even
split. The iDRAC User's Guide itself was not read, and no default setting is
claimed. Efficiency differences between the two modes are not modelled.

**The 80% rule.** NEC 210.20(A) sizes a breaker at no less than the
non-continuous load plus 125% of the continuous load (three hours or more), so
a continuous load is at most 80% of the rating, unless the assembly is listed
for 100% ([IAEI Magazine](https://iaeimagazine.org/magazine/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/),
secondary; the NEC itself was not read). It is a US code, applied here as a
planning line to a 230 V feed.

**Lab candidate, not built.** "Lose either PDU": eight two-cord servers, both
PDUs, no server removed; keep every survivor under 80%.

## The battery truth gap, drawn

`UpsPanel` draws the gap between what the front panel believes and what the
pack holds (`frontend/src/components/UpsDrawings.tsx`; geometry in
`frontend/src/upsGlyph.ts`, tested under node with `npm test`). Nothing is
recomputed from the battery model: every number comes from the trace, the
summary and the config.

- **The pack.** An outline sized to nameplate Wh (the 2,000 Wh tier spans the
  drawing, so a 500 Wh pack is a quarter as wide), an inner block for the true
  capacity, and a fill for the charge left. The band between block and outline
  is hatched and labelled "believed, not there" until a self-test, then plain
  and labelled "measured".
- **The countdown.** Minutes left against minutes into the outage. The honest
  line falls one minute per minute. The front panel's line starts higher and
  falls faster, because it scales a larger belief by the same charge fraction,
  and both reach zero when the rack goes dark. Before the outage the chart
  shows only the two starting marks.

On `old-batteries` (500 Wh VRLA, four years, 25 °C, 2,000 W, utility fails at
t = 60 s):

| Outage elapsed | Panel predicts | Actual | Wh left | Charge |
|---|---|---|---|---|
| 0 s | 13.9 min | 10.6 min | 379.4 | 99.8 % |
| 2 min | 11.3 min | 8.6 min | 307.7 | 81.0 % |
| 5 min | 7.3 min | 5.6 min | 200.2 | 52.7 % |
| 10.6 min (dark at t = 696 s) | 0 | 0 | 0 | 0 % |

The caption quotes the ratio of the two readouts at the start of the outage
(13.9 / 10.6 = 1.31; lithium `chemistry-choice` gives 13.9 / 12.8 = 1.09). The
exact ratio is one over the capacity fraction (1 / 0.76 = 1.316); the readouts
are rounded to 0.1 min, so late in the outage the quotient of two small ones is
noise and is not used. `backend/tests/test_frontend_fixture.py` keeps the saved
frames the node tests read equal to the engine and pins the table above.

## Opt-in physics: harmonics, the kinetic battery, the thermal breaker

Three switches in `RackConfig`, each off by default so every existing trace,
golden digest and lab answer is unchanged. A field they add appears on the
wire only when its switch is on. The derivations, proofs, sources and every
worked table are in `spec_harmonics.md`, `spec_battery.md` and
`spec_breaker.md`; the tests reproduce the tables.

**`harmonics`** (DCI-088): `"pf-consistent"` spreads the distortion the twin's
own 0.98 power factor implies (THD 20.3% at a displacement factor of 1) over
the orders in IEC 61000-3-2 Class D's proportions; `"class-d-limit"` is the
most a compliant small supply may draw under that standard, as tabulated on
Wikipedia from the 2005+A1+A2 edition. Neither is any Dell supply's spectrum.
Triplen orders (3, 9, 15...) add in the neutral; every other order cancels
when the phases are balanced; pulses narrower than 60 degrees put
√3 × a phase current on the neutral. Phase amps stay W ÷ (V × PF), so meters
and breakers are unchanged. With harmonics on, the Balanced rack's neutral is
1.545 A RMS where the fundamental reads 0.44 A. New readouts:
`neutralRmsAmps`, `neutralFundamentalAmps`, `neutralTriplenAmps`, `thdPct`,
`displacementPf`, `truePf`, `kFactor`, `neutralVsPhase`. Guided scenario
`the-neutral-that-should-be-zero`.

**`battery_model = "kibam"`** (DCI-093): two charge wells (available and bound)
and a series resistance, solved at constant power. c and k are fitted to the
CSB HR1234W constant-current table (RMS error 3.5%); the resistance is read
from the same datasheet; open-circuit voltages, the 24-cell string and the
aging rise of resistance are estimates. The old-batteries rack at 2,000 W:
the front panel promises 13.9 min, the linear model 10.6, this model 4.43.
Above E²/4R per cell no current delivers the load and the pack collapses on
transfer. A lithium pack keeps the linear model (no fitted constants).
Optional `generator`: 10 s first-attempt start, three 15 s cranks with 15 s
rests (75 s, then lock-out), transfer and walk-in; `rideThroughMarginS` is the
battery's runtime minus that demand. Guided scenario
`will-it-last-until-the-generator`. Readouts: `cellVoltage`,
`batteryCurrentA`, `availableChargePct`, `boundChargePct`, `maxPowerW`,
`endReason`, `generatorState`.

**`breaker_model = "thermal"`** (DCI-113): a bimetal (40 s) on a housing
(1,200 s), tripping when their combined rise reaches 1.3². Inside IEC
60898-1's bands: 113% holds for an hour, 145% trips within one from cold or
hot. It remembers preload (`breaker_preload_pct`), and it heats on the square
of the current, so a pulsing load is judged by its RMS. `breaker-math` under
this model trips 2,376 s after the step, not 78 s; the default stays `"i2t"`
until the owner chooses. Readouts per phase: `breakerTheta`, `tripEtaS`,
`meanAmps60s`, `rmsAmps60s`. Guided scenario `pulsing-gpus`: a 60-second mean
of 14.20 A (89%) and an RMS of 15.16 A (95%).

## Which breaker opens on a short (DCI-389)

Off by default. `RackConfig.feed_breaker` (`{curve, amps}`) puts one breaker
upstream of the PDU, and a `short` event (`index` is the slot) shorts that
load's cord. The twin then asks which of the two breakers in series opens:
the phase breaker alone (one phase dark) or the feed breaker as well (the
whole PDU dark). The code is `backend/app/coordination.py` (pure, plain
numbers); the panel is `frontend/src/components/CoordStrip.tsx`, with its
geometry and wording in `frontend/src/coordStrip.ts`.

**The model.**

- Fault current: `I_f = U0 / (Z_source + 2 L rho / A)`. `U0` is the 230 V
  phase voltage. The cord is counted out and back.
- Each breaker has an instantaneous band from its curve type: below the band
  it does not trip instantly, inside it may, above it is sure to.
- The pair is selective for a fault below the feed breaker's band, so the
  limit is `I_s = lower multiple x feed rating`. Inside the band the feed
  breaker may trip; the twin plays that as the feed opening, and the log, the
  summary (`worstCasePlayed`) and the panel all say so.
- A fault under the phase breaker's own band is left to its existing thermal
  release, heated by the fault current.

**Sourced.**

- Bands: B 3 to 5, C 5 to 10, D 10 to 20 times rated current. Read on
  2026-12-18 in ABB's technical article "What you need to know about
  miniature circuit breaker trip curves" (https://library.e.abb.com/public/b5acf03b2a1f42e3b08ed2fc27672c30/What%20you%20need%20to%20know%20about%20MCB%20trip%20curves.pdf),
  which gives them as the standard's thresholds, and in Wikipedia's "Circuit
  breaker" (https://en.wikipedia.org/wiki/Circuit_breaker), which tables the same three for IEC 60898-1. The text of
  IEC 60898-1 itself was not read.
- Copper: 1.72e-8 ohm m at 20 C for annealed copper, Wikipedia's "Electrical
  resistivity and conductivity" (https://en.wikipedia.org/wiki/Electrical_resistivity_and_conductivity), so 0.0172 ohm mm2/m.

**Estimates, labelled in the UI.** Source impedance 0.35 ohm, cord 3 m of
2.5 mm2 copper, feed breaker tiers 32, 40, 50 and 63 A. The selectivity rule
is the twin's, built from the bands. No maker's selectivity table was read
(Schneider's and Siemens' pages returned 403), and those tables often give a
higher limit than the bands alone, because a small breaker limits the energy
it lets through.

**Worked values**, each pinned in `backend/tests/test_coordination.py`. The
phase breaker is C16 throughout and the source is 0.35 ohm.

| Feed | Cord | Fault | Feed band | Result |
|---|---|---|---|---|
| C32 | 3 m | 588 A | 160 to 320 A | both open, PDU dark |
| C32 | 10 m | 472 A | 160 to 320 A | both open, PDU dark |
| D32 | 3 m | 588 A | 320 to 640 A | may trip, played as PDU dark |
| C63 | 3 m | 588 A | 315 to 630 A | may trip, played as PDU dark |
| D63 | 3 m | 588 A | 630 to 1,260 A | selective, by 42 A |

C16 under C32 is selective only when the whole loop is 1.44 ohm or more
(230 V / 160 A). The spec this was built from used 0.0175 ohm mm2/m and so
wrote 587 A, 469 A and a 43 A margin; with the copper figure read here they
are 587.8 A, 471.7 A and 42.2 A. A source of 0.32 ohm instead of 0.35 puts
the fault at 637 A, inside the D63's band: the margin is thin.

Guided scenarios `short-in-a-cord` (C32: 2,000 W falls to 0 W) and
`selective-feed` (D63: 2,000 W falls to 1,300 W), Explain entry
`selectivity`, validation rules `selectivity`, `feed-breaker` and
`fault-source`.

**Not modelled.** The feed breaker is one device with linked poles, so it
takes all three phases; a feed protected phase by phase would lose one. The
fault current comes from the utility source as if the UPS were on bypass: a
UPS inverter limits fault current, often to a few times its rating, and may
not trip either breaker instantly. Also left out: the feed breaker's thermal
release, let-through energy and time selectivity, arc impedance, a short
between two phases, and UL 489 breakers on 120/208 V, whose trip bands are
set by the maker and not by a curve letter. With two PDUs a short takes the
shorted cord's PDU; dual-corded servers move to the other.

## Restart after an outage (DCI-300)

Opt-in: a load with a `powerOn` profile (`RackLoad.power_on`), and
`RackConfig.restart_plan` (`all-at-once` or `staggered`). With neither, a
restored load reappears at its steady watts, as it always did, and no shipped
trace moves. The transient is played when the utility returns to a rack that
went dark on an empty battery; a restore that finds the rack still up has
none.

- **Inrush against the instant trip.** At the instant a group of outlets is
  switched on, the engine adds the supplies' inrush ceilings on each phase
  breaker and opens the breaker if the sum exceeds 5 × its rating (80 A at
  16 A). The tick stays one second: this is a check, not a finer clock.
- **How many may start together.** `k = floor(I_mag ÷ (m × I_pk))` with
  m = 1.25:

  | I_pk per supply | 20 A | 25 A (Dell) | 30 A | 50 A | 55 A |
  |---|---|---|---|---|---|
  | k on a 16 A breaker | 3 | 2 | 2 | 1 | 1 |

- **The boot surge.** From its switch-on a server draws 1.3 × its steady
  watts for 90 s. The I²t breaker trips when (L² − 1) × T reaches 60, so a
  90 s boot needs L ≥ √(1 + 60 ÷ 90) = 1.291 × rating: a phase at 99.3% of
  its rating or more in steady state. The thermal breaker (DCI-113) is
  slower: a phase at 100% of rating boots at 130% for 90 s and reaches 0.70
  of its trip line (0.40 from cold) and does not trip.
- **The schedule** (`backend/app/restart.py`, pure): per phase breaker,
  groups of k one second apart, network first, then storage, then compute
  (read from the load's label), heavier boxes first. The busiest phase is
  back after `(ceil(n ÷ k) − 1) × gap`: eight supplies at k = 2 take 3 s.
  `Summary.restart` carries the schedule and each breaker's worst group;
  `frontend/src/components/RestartStrip.tsx` draws it.

Guided scenarios `the-restore-not-the-outage` (five supplies on phase A,
125 A, trips; three on phase B, 75 A, holds) and `staggered-restore` (the same
rack back in 2 s, worst group 50 A), Explain entry `restore-inrush`.

Sourced: 25 A per power supply for 10 ms or less, from Dell's PowerEdge T710
information update
(https://dl.dell.com/manuals/all-products/esuprt_ser_stor_net/esuprt_poweredge/poweredge-t710_user%27s%20guide6_en-us.pdf),
a 2012 tower standing in for current servers, whose manuals returned 403;
a per-outlet Power On Delay and "power sequencing to avoid inrush current",
from APC's Switched Rack PDU Installation and Quick-Start Manual
(https://download.schneider-electric.com/files?p_Doc_Ref=SPD_ASTE-6Z6K56_EN&p_enDocType=User+guide&p_File_Name=ASTE-6Z6K56_R0_EN.pdf).
Both read 2026-12-19. Estimates: the 5 × instant trip, the 1.25 margin, the
one-second gap (the smallest delay APC accepts was not read), the boot
multiple and the boot length. The 55 A in the what-if list is reported for
older Dell supplies and was not re-read. Not checked: that the switched PDUs
Dell lists today are this APC family. Not modelled: a restart within seconds
(an inrush limiter that has not reset), supplies whose peaks do not coincide,
the 5 to 10 × spread of a real C curve, a generator repowering a dark rack,
and a PDU B that returns while PDU A never dropped.

## What we don't model

Transfer-time gaps (the few-millisecond line-interactive switchover — APC quotes 6 ms
typical, 10 ms maximum for Smart-UPS), harmonics with the switch off (the
default; see above), mixed supply types on one phase, loads with
different power factors (the neutral current is the phasor sum of three
currents that share one power factor; in every other respect the phases are
three independent 230 V feeds), PDU metering electronics (~5 W), battery
internal resistance and the generator unless `battery_model = "kibam"`,
lithium's rate effect, the coup de fouet, temperature's short-term effect on
capacity, breaker ambient derating, and per-outlet switching sequences. Fade rates and trip curves are estimates — every
constant in `backend/app/constants.py` carries units and a source, and the
UI badges estimate-derived readouts.

## Sources

- Dell's rack power lineup is resold APC NetShelter Rack PDU Advanced
  (switched, metered-by-outlet; 1- and 3-phase) — dell.com listings,
  checked 2026-08.
- NEC 210.19/210.20 — the 80% continuous-load rule.
- IEEE 1188 — the 80%-of-nameplate VRLA replacement line.
- Schneider Electric/APC FAQ FA158934 — VRLA batteries last 3–5 years and
  life halves per +8 °C; other vendors quote +10 °C, which the model
  applies as an exact doubling (labeled estimate).
- APC FAQ FA343797 — 8–10 year expected Li-ion life (vendor claim).
- Wikipedia, "IEC 61000-3-2" (https://en.wikipedia.org/wiki/IEC_61000-3-2) —
  Class D limits (2005+A1+A2 edition), and "K-factor (electrical
  engineering)" (https://en.wikipedia.org/wiki/K-factor_%28electrical_engineering%29)
  — the K-factor definition.
- CSB HR1234W datasheet, 2008
  (https://www.meditronik.com.pl/doc/plusik/hr1234w.pdf, a mirror) and the
  2026 revision
  (https://csb-battery.com/wp-content/uploads/2026/03/CSB-Datasheet-HR1234W-01312026.pdf)
  — constant-current and constant-power tables, internal resistance.
- ABB, "What you need to know about miniature circuit breaker trip curves"
  (https://library.e.abb.com/public/b5acf03b2a1f42e3b08ed2fc27672c30/What%20you%20need%20to%20know%20about%20MCB%20trip%20curves.pdf)
  and Wikipedia, "Circuit breaker" (https://en.wikipedia.org/wiki/Circuit_breaker) — the B, C and D instantaneous
  bands. Wikipedia, "Electrical resistivity and conductivity"
  (https://en.wikipedia.org/wiki/Electrical_resistivity_and_conductivity) — annealed copper. All read 2026-12-18.
- On NFPA 110, all secondary: Caterpillar EP News
  (https://www.cat.com/en_AU/by-industry/electric-power/Articles/ep-news/ep-news-nfpa-110-2016-design-considerations.html)
  and Cummins (https://www.cummins.com/sites/default/files/2019-04/FAQ_NFPA%20110%20Time%20to%20Readiness.pdf)
  for Type 10; UFGS 16263A
  (https://ufgscriteriadocreport.tpub.com/16263A/16263A0049.htm) for three
  15 s cranks with 15 s rests. NFPA 110 itself was not read.
- Schneider Electric FAQ FA369327 (https://www.se.com/au/en/faqs/FA369327/)
  — IEC 60898-1 conventional currents and time; Eaton MCB tripping
  characteristics
  (https://storage.electrika.com/flips/0266-eaton-ind-swgr-11-p6/files/assets/basic-html/page-512.html)
  — the 2.55 In annotation.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
