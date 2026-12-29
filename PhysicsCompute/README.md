# PhysicsCompute — AI-compute power & thermal simulator

Second app of the physics suite (`physics_specs/01-gpu-compute-and-management.md`,
plan in `physics_specs/BUILD_PLAN.md`). Three system personalities on one
engine, plus the iDRAC closer:

- **XE7745** (4U, PCIe): positional thermal inequality — per-slot inlet
  preheat means the worst seat throttles first, and the 16-fan wall's
  cubic overhead runs to hundreds of watts.
- **XE9680** (6U, HGX): the shared-fate baseboard (all 8 SXM GPUs
  throttle together — `gpus_throttled ∈ {0, 8}` is a test) and the
  **data-starvation slider**: a starved GPU busy-waits at most of its fed
  power while tokens/s collapses; the wasted-GPU-hours ledger integrates
  the gap. Idle→full swing ~1 → 10+ kW.
- **XE9712 + IR7000** (one model, rack as the unit): the heat-split
  identity (liquid + air = DC, exact, ≥85% liquid), ΔT = Q/(ṁ·cp) with
  water's cp, pump/CDU/tray failure events, and the IR7000's
  budget-validation rules (shelf kW, manifold L/min, weight advisory) —
  at rack scale the rules are the product.
- **iDRAC tab**: the live SimState reshaped as the Redfish
  `/Chassis/…/Thermal` payload (`Oem.Dell.Simulated: true`) — swap the
  simulator for hardware behind the same query and you have the twin.

- **Pace and solder wear** (`MODEL.md`): an optional synchronous-training
  ledger where the slowest GPU sets the step (DCI-012), and a comparative
  solder-joint wear counter on every run (DCI-028), both with derivations,
  checks and limits written down.

## Run

```
./scripts/start_all.sh     # backend :8032 background, frontend :5205 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Frontend unit tests: `cd frontend && npm test` (`node --test`, no browser).
They run `src/seatGlyphs.ts` against frames saved from the `positional`
scenario; `backend/tests/test_frontend_fixture.py` fails if the saved frames
are not what the engine emits today.

## Each seat's air and headroom on the XE7745 map

Colour alone points at the wrong card. In the `positional` scenario seats 7
and 8 throttle, cool down, and paint cooler than seat 6, which is not
throttled. So each GPU card on the XE7745 map also draws:

- a column at its foot whose height is the preheat the seats before it added
  (0 to 10 °C over the bottom 30% of the card), labelled `+4.4°`;
- a tick at its die temperature on the colour ramp's 15 to 105 °C scale, a
  line rising to it from the column, and a dashed line at the 90 °C throttle
  threshold across each row of cards;
- the degrees left below that line (`1.6° left`), replaced by a corner notch
  and `−4% clock` when the seat's clock is below 1;
- chevrons from card to card in the order the engine preheats them.

The numbers are hidden at reading level 1 unless Explain mode is on; the
columns, ticks and notches stay. Each GPU region's accessible name carries
the same sentence ("breathes 34.4 °C air, 1.6 °C below the throttle line").
The XE9680 and the rack have no region per GPU position and draw as before.

The engine sends two fields per position for this, on all three products:
`seat_inlet_c` (room inlet plus preheat on the air servers, the supply water
temperature at every tray on the rack, whose trays are fed in parallel) and
`seat_headroom_c` (`gpu_throttle_c` minus the die temperature, negative above
the line). Adding the fields changed no physics. The rack's parallel coolant
path is described in [`MODEL.md`](MODEL.md) section 2.8; that the trays are
fed in parallel is an assumption from the manifold pair. The one page read
about the manifold (summarised, and silent on parallel or series) is
https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project .

Both constants behind the picture are estimates, not Dell figures: 1.1 °C of
preheat per slot (`positional_preheat_c`) and the 90 °C threshold
(`gpu_throttle_c`). The map's caption says "model estimate".

Open question: the engine preheats the eight positions in one sequence, so
GPU 5 breathes air 4.4 °C warmer than GPU 1. The anatomy text still calls
GPU 5 "an early seat in the airstream", which fits two parallel lanes of
four. The chevrons show the engine's order. Which airflow the XE7745 lesson
should teach is undecided; neither is sourced to Dell.

## Sourced facts

Checked against public documents in September 2026; everything else in
`constants.py` is a labeled estimate.

- XE7745: dual AMD EPYC 9005 (not Xeon), up to 8× 600 W double-wide
  GPUs, 24 DIMMs, eight 3200 W Titanium PSUs (2900 W on 200–220 V),
  twelve front fans plus four dual-fan mid-tray modules — Dell spec
  sheet, July 2025. The model budgets four PSUs (a 4+4 bank); that
  split is this app's assumption.
- XE9680: two Xeon Scalable sockets, 32 DIMMs, six PSUs, six mid-tray
  plus ten rear fans — Dell Installation and Service Manual.
- XE9712: 2 Grace + 4 GPUs per 1U sled, 33 kW power shelves, 30 kg
  sled, 1,590 kg cabinet wet weight, eight dual-rotor fans per sled
  (not modeled) — Dell spec sheet, April 2026, which now describes the
  GB300 generation on the IR9048 rack. The first GB200 racks shipped in
  IR7000 racks in late 2024 (Dell press release). Nine NVLink switch
  trays — NVIDIA technical blog.

## Companions

- `DellPowerEdgeXE9680/` (:5201) and `DellPowerEdgeXE9712/` (:5181) —
  the same machines' power-on narratives.
- `DellIR7000/` (:5182) — the cooling loop as its own subject; this
  app's verify-phase heat balance is that twin's identity, live.
- `DellIDRAC/` (:5177) — the controller behind the Redfish tab.
- `PhysicsStorage/` (when built) — the other end of the data-feed
  slider.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## Fan loop (DCI-098)

The fan law here, `rpm += fan_kp × error` each tick, is an integral
controller, not the proportional one it was first called: its ringing
decays by √(1 − DT/τ) per tick whatever `fan_kp` is
([`docs/spec_fan_loop.md`](../docs/spec_fan_loop.md)). `SystemConfig.fan_controller` (air products only; the liquid rack has no fan loop) selects
`"pi"` (a PI from `twinkit/fancontrol.py`, gain λ/ĝ with ĝ read from
`steady_air_c`, the tick's `seat_in + P·R / cool` with rpm free, for the hottest GPU seat or the CPUs, at the speed where the loop will settle) or `"pi-fixed"` (one fixed
gain). The default stays `"integral"` and is left out of serialization, so
every existing trace and golden digest is unchanged. `starved` rings 21 times under the default law and once under the scheduled PI, at the same resting speed. The scheduled PI pins the fans sooner on a hot board: up to 2.5% more fan energy (`power-plant`, 670.46 → 687.25 kJ) for fewer throttle seconds (`positional` 883 → 835 s). The fixed-gain PI spends less than the default in every scenario. The PI
constants are estimates and nothing here describes vendor firmware. The
option is reachable through the API only; this app's build panel has no
selector yet. Tests: `backend/tests/test_fan_loop.py`.

## The supply's curve (DCI-275)

The air servers' supply points are read from twinkit's 80 PLUS table
(`PSU_SUPPLY` in `constants.py`, Titanium, 230 V internal redundant). The 94%
at full load is above the certified 91% and has no source; it is kept so the
served numbers stay, and marked open. `SystemConfig.psuCurve: "certified"`
(the "Supply efficiency at full load" menu) runs the certified 91% instead:
same DC watts, same fans, more watts at the wall above half load. The liquid
rack's shelves do not read it.
