# spec: the fan wall as a network (DCI-298)

Status: built on 2026-12-19; zone-first control and the graded lab added on
2026-12-26. Opt-in: `ServerConfig.airflow_model = "network"`. With the
default, `"linear"`, the request, the engine's arithmetic and every existing
trace are unchanged.

## What it answers

When one fan stops, the linear rule takes away that fan's share of the air
and spreads the loss over the whole box. A real fan wall does something
else: the live fans keep the space behind them above the pressure in front,
and a stopped fan is a hole in that wall. Air runs back through it. The duct
behind the dead fan loses far more than its share, the other duct gains a
little, and what a technician does to the dead fan changes the answer.

## The model

One steady-flow network, solved by `twinkit/fannetwork.py` (pure).

- The inlet (filter, drives, bezel) is one resistance: `p_in = k_in Q|Q|`.
- Each zone is a duct behind its own fans: `p_z = k_z Q_z|Q_z|`.
- A live fan at speed `s` follows a quadratic curve,
  `dp = P0 (s² − (q/q_free)²)`, the affinity laws applied to one curve.
- A fan that is not turning lets air back: `q_r = sign(dp) sqrt(|dp| / k_d)`.
- Mass balance at the plenum and in each duct closes the system.

`design_wall` picks `P0`, `q_free`, `k_in` and each `k_z` so that the healthy
wall delivers exactly one unit of air in the shares the engine already uses.
Two numbers shape it: `alpha` = free-air flow over operating flow (1.7), and
the share of the system pressure dropped at the inlet (0.5). Because every
term is quadratic, flows scale linearly with a common fan speed, so the
engine solves the wall once at full speed for each set of fan states and
scales the answer (`backend/app/fanwall.py`).

Dead-fan resistances, in units where the healthy operating point is one unit
of flow at one unit of pressure per fan:

| State | `k_d` | Meaning |
|---|---|---|
| `flap` | 25 | back-flow flap closed, leaking |
| `stopped` | 1.0 | rotor stopped in its slot |
| `empty` | 0.3 | fan pulled, slot open |
| `blank` | infinite | blanking plate fitted |

All four, `alpha` and the inlet split are **estimates**. No vendor publishes
them for an XR sled, and Dell's XR8000 technical guide could not be opened
(403 on 2026-12-19).

One source was read for scale, not for a constant: Sanyo Denki's page for
the San Ace 40 9HV0412P3K001
(https://products.sanyodenki.com/en/sanace/dc/dc-fan/9HV0412P3K001/, opened
2026-12-19) gives a 40 x 28 mm, 12 V fan 18.3 W, 29.3 CFM in free air and
1,100 Pa at shut-off. That is two points of a curve, so it does not fix
`alpha`. With the engine's 16 CFM per fan at full speed it would put `alpha`
at 1.83, inside the swept range, and its 18.3 W sits beside the engine's own
18 W estimate.

## Results

Regenerate with `python3 tools/fan_network_tables.py` (add `--sweep`). The
tool is a second implementation that shares no code with `twinkit`: it
solves for pressures by regula falsi where the library solves for flows by
Newton's method. `twinkit/tests/test_fannetwork.py` holds the two within
1e-6 across every state combination and the sweep.

Symmetric zones, one fan dead, live fans at full speed. This is the catalog
item's table and it reproduces to the digit:

| Chassis, fan state | Near zone | Far zone | Total | Linear model | Recovers from (zone's fans) |
|---|---|---|---|---|---|
| 4 fans, flap | 61.1 % | 106.9 % | 84.0 % | 75.0 % | 65.5 % |
| 4 fans, stopped | 42.7 % | 109.7 % | 76.2 % | 75.0 % | 51.5 % |
| 4 fans, empty | 28.1 % | 111.7 % | 69.9 % | 75.0 % | 41.8 % |
| 4 fans, blank | 66.5 % | 106.0 % | 86.3 % | 75.0 % | 70.0 % |
| XR7620, 6 fans, flap | 77.3 % | 104.2 % | 90.7 % | 83.3 % | 80.6 % |
| XR7620, 6 fans, stopped | 64.4 % | 106.4 % | 85.4 % | 83.3 % | 70.0 % |
| XR7620, 6 fans, empty | 53.0 % | 108.2 % | 80.6 % | 83.3 % | 61.2 % |
| XR7620, 6 fans, blank | 80.8 % | 103.6 % | 92.2 % | 83.3 % | 83.6 % |

"Recovers from" is the lowest live-fan speed at which the zone's own
remaining fans, at 100%, can give the duct back the air it had.

The sled in the engine is not symmetric: it sends 65% of its air down the
processor lane. Its own figures, which are what the app shows:

| Dead fan, state | Near zone | Far zone | Total |
|---|---|---|---|
| processor lane, flap | 54.0 % | 110.5 % | 73.8 % |
| processor lane, stopped | 41.1 % | 112.8 % | 66.2 % |
| processor lane, empty | 30.4 % | 114.5 % | 59.9 % |
| processor lane, blank | 57.8 % | 109.8 % | 76.0 % |
| card lane, flap | 70.6 % | 103.6 % | 92.1 % |
| card lane, stopped | 46.3 % | 106.4 % | 85.3 % |
| card lane, empty | 26.3 % | 108.5 % | 79.7 % |
| card lane, blank | 77.6 % | 102.8 % | 94.0 % |

**What holds and what does not.** Across `alpha` 1.4 to 2.0 and a decade of
`k_d`, the near zone behind a stopped rotor in the four-fan sled keeps
between 22% and 58% of its air. The order never changes: blank, flap,
stopped, empty, from best to worst, and an open slot is always worse than
leaving the dead fan in. Quote the order. Do not quote the percentages as
measurements.

## The guided scenario

`leave-the-dead-fan-in`: a RAN load at 46 °C. Fan 1 stops at 120 s, is pulled
at 600 s, and a blank goes on at 900 s.

| Moment | Processor lane | Back-flow | Shortfall | Outcome |
|---|---|---|---|---|
| healthy | 28.8 CFM | 0 | 0 % | fans at 69.8% |
| fan stopped | 16.9 CFM | 7.8 CFM | 58.9 % | fans at 100%, CPU 93.2 °C |
| fan pulled | 12.5 CFM | 12.7 CFM | 69.6 % | throttles from t = 622 s |
| blank fitted | 23.8 CFM | 0 | 42.2 % | throttle released at t = 902 s, CPU 87.4 °C |

The linear rule on the same run: fans at 93.1%, 85 °C, no throttle.

## Differences from the catalog item

| The item says | Built | Why |
|---|---|---|
| Symmetric zones | Sled 65/35, XR7620 50/50 | The engine already splits the sled's air 65/35 and the network must agree with it when healthy |
| Fouling multiplies `k_in` by (1 + f) | Inlet resistance is scaled so the healthy wall loses exactly the fraction the linear rule takes | (1 + f) loses only 6% of the air at 42% fouling, so every dust lesson would have changed between the two models |
| Zone-first fan control | Opt-in `fan_zoning = "zone-first"`: temperature feedback per duct, not a bisection to the design airflow | See "Zone-first control" |
| Dead fans always stopped rotors | `fan_backflow` chooses `stopped` or `flap` for a fan that fails | The item's table has both rows and the build had no way to say which |
| A cross-duct leak resistance (optional) | Not built | No figure to set it from |
| — | `near_zone_shortfall_pct` is the worst duct against a healthy wall at the same speed and filter | Needed a definition that does not move with the controller |
| — | A duct whose flow reverses cools with the size of the flow | Generous; the alternative was a 0.5 CFM floor and an instant shutdown |
| — | The XR7620 reads out the hotter socket and clamps both together | The engine has one CPU read-out |
| — | An out-of-range fan index is ignored in network mode | The linear rule counts dead fans without looking at which |

## Zone-first control (built 2026-12-26)

`ServerConfig.fan_zoning = "zone-first"` (network model only; omitted from
the wire on `"common"`). Each duct gets its own speed and its own copy of the
engine's integral law, `rpm_z += kp × e_z`, clamped to the floor and 100 %:

- sled: lane A's loop watches the processor, lane B's the accelerator cards
  (a sled with no cards runs lane B at the fan floor);
- XR7620: each socket is drawn behind its own duct with its own thermal lag,
  and each socket's loop watches its socket and the card zone (the cards
  breathe the whole stream, so both loops answer them). The processor
  read-out is the hotter socket; one clamp for both, as before.

Each tick solves the network at the per-fan speeds as they are (flows no
longer scale with one number). Fan power is the sum over live fans of
`P_max × s_i³`. `SimState` gains `zoneRpmPct` and `zoneTempC`, present only
in this mode. The PI settings (DCI-098) are not combined with it: the
validation rule `fan-zoning` says the PI is ignored.

What it shows, sled at 46 °C, CPU 95 %, accelerators 60 %, fan 1 stopped at
t+120 s (lab `one-fan-down`):

| | Common speed | Zone-first |
|---|---|---|
| Lane A / lane B fan speed | 100 % / 100 % | 100 % / 62.3 % |
| Lane A air (end of run) | 16.9 CFM | 18.9 CFM |
| Back-flow | 7.8 CFM | 6.5 CFM |
| Mean fan power | 56.4 W | 30.0 W |
| Throttle seconds | 737 | 0 |

The starved lane gains although its own survivor is no faster: slowing lane
B lowers the suction in the plenum, so less air is pushed back through the
dead fan. The tool reproduces the direction from the outside:
`python3 tools/fan_network_tables.py --zone-first` (processor lane 41.1 % of
its healthy air with the card lane at 100 %, 47.3 % at 50 %; back-flow from
46.0 % to 31.2 % of the lane's flow). `tests/test_zone_first.py` re-solves
the engine's settled duct speeds with the tool and compares the duct split
(2 %) and the back-flow share (0.01).

The loops answer temperature, so a run settles at each part's target (or at
100 %), not at the duct's design airflow. A healthy wall is zoned too: with no
fan dead, each lane still asks only for its own air.

Every duct has to keep answering its own part after a failure. A variant
that held the healthy duct's fans at their speed whenever there were no
cards was tried: on the XR7620 (225 W, 45 °C, no GPU) a load step after the
failure starved the healthy socket and shut the server down. With one loop per
socket both settle at 85 °C, at 94.3 % and 66.1 % speed
(`tests/test_zone_first.py`).

Pulling the dead fan still loses under zone-first (the lab's reference run
throttles once the fan is pulled at t+300 s).

### Deviations

| The item says | Built | Why |
|---|---|---|
| The controller raises the dead zone's survivors first, then lets the clamp act | One integral loop per duct on its own part; nothing raises the other duct when the near one saturates | raising the other duct lowers the plenum and hurts the starved duct (the tool's table) |
| Recovery limits 52 / 66 / 42 % (sled) | 47.6 % stopped rotor, zone-only, on the engine's 65/35 sled (41.1 % with every fan) | the item's figures are for symmetric zones; those reproduce in the earlier table |
| `near_zone_shortfall_pct` against healthy at the same speed | against a healthy wall at the same per-fan speeds | with two speeds there is no single "same speed" |
| — | XR7620 sockets get their own thermal lags in this mode | the loops need a temperature each |

## Not built

- Windmilling (a dead rotor turned backwards by the flow) is treated as a
  stopped rotor.
- Cross-duct leakage.
- Zone-first with the PI law (the PI setting is ignored and `fan-zoning` says
  so).

## Graded lab (built 2026-12-26)

`one-fan-down`, difficulty 3: the start (common speed) fails on work and
throttling; zone-first passes at 30.0 W of fans against 56.4 W. Flaps,
blanks, a new fan, the linear rule, a cooler afternoon and a cards-lane
failure each fail on their own line (`tests/test_zone_first.py`). So do a
second dead fan and a move to the XR7620, whose six fans would otherwise pass
the lab at 2.4 W.

## Wire

Only in network mode: `SimState.zoneCfm` (by duct id), `backflowCfm`,
`nearZoneShortfallPct`. Events `pull-fan` and `fit-blank` (both need a dead
fan). Validation rule `airflow-network` warns that the model is an estimate.
With `fanZoning: "zone-first"`: `SimState.zoneRpmPct`, `zoneTempC`, and rule
`fan-zoning`.
