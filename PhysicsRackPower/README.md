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

## What we don't model

Transfer-time gaps (the few-millisecond line-interactive switchover — APC quotes 6 ms
typical, 10 ms maximum for Smart-UPS), harmonics
(including the triplen currents that add in the neutral), loads with
different power factors (the neutral current is the phasor sum of three
currents that share one power factor; in every other respect the phases are
three independent 230 V feeds), PDU metering electronics (~5 W), battery internal resistance
and depth-of-discharge limits, generator interaction, and per-outlet
switching sequences. Fade rates and trip curves are estimates — every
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
