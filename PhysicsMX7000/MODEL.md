# PhysicsMX7000: the fan bill

How `backend/app/fanbill.py` divides the chassis fan watts among the sleds,
where each equation comes from, what was checked, and what the bill does not
capture. The physics itself (sled power, airflow, temperatures, the fan
controller, the PSU pool) is described in `README.md` and in the docstring of
`backend/app/engine.py`; nothing in this file changes it. The bill reads the
engine's numbers and writes three new trace fields and two summary fields.

**The bill is an allocation, not a measurement, and it is this simulator's
rule.** It is not a Dell billing method, and nothing here describes how any
Dell product reports or charges for power.

## 1. Each sled's standalone need

The engine's steady-state temperature for an occupied bay is

```
T_i = T_inlet + P_i / (m_slot · c_p) + ΔT_i
```

- `P_i` is the sled's DC power on the tick (W), throttling included.
- `m_slot` is one slot's share of the fan wall's mass flow (kg/s). The engine
  splits the wall's flow evenly over the eight slots:
  `m_slot = fan_cfm · alive_fans · (rpm/100) · cfm_to_m3s · air_density / 8`.
- `ΔT_i` is the rise above the sled's local air: per-socket CPU watts times
  `sled_r_th` for a compute sled, the fixed `storage_rise_c` for a storage
  sled.

The shared controller integrates on the hottest sled's error, so in steady
state the hottest sled sits at `sled_target_c`. Ask the same of one sled on
its own: set `T_i = T_target` and solve for the flow.

```
budget_i = T_target − T_inlet − ΔT_i            (K the air may warm by)
m_i      = P_i / (c_p · budget_i)                (kg/s through the slot)
need_i   = clamp(100 · m_i / m_slot(100 %), floor, 100)     (% rpm)
```

Mass flow is linear in rpm in the engine, which is why the last line is a
ratio. `m_slot(100 %)` uses the fans alive on the tick, so a dead fan raises
every sled's need. If `budget_i ≤ 0` no airflow reaches the target and the
need is 100. An empty bay has no need and is never billed; the trace writes
0 for it.

## 2. The airport game

Fans are a shared cost with a special shape: whatever speed satisfies the
neediest sled satisfies every other sled for free. Serving a set `S` of sleds
costs the fan power at the largest need in `S`:

```
v(S) = F(max_{i∈S} need_i),   v(∅) = 0,   F(r) = alive_fans · fan_pmax_w · (r/100)³
```

`F` is the engine's own fan law. This is the airport game: a runway long
enough for the largest aircraft serves all the smaller ones. The Shapley
value of a cost game gives each player its marginal cost averaged over every
order in which the players could arrive. For the airport game that average
has a closed form (Littlechild and Owen, 1973; reference below):

1. Sort the needs upward: `d_(1) ≤ … ≤ d_(k)`, with `F(d_(0)) = 0`.
2. The step in cost `F(d_(j)) − F(d_(j−1))` is split equally among the
   `k − j + 1` sleds whose need is at least `d_(j)`.
3. A sled's share is the sum of its parts of every step up to its own.

Why the closed form holds: the marginal cost a sled adds in an ordering is
the part of the cost ladder between the largest need that arrived before it
and its own. The step `j` is paid by whichever sled with need at least
`d_(j)` arrives first among those sleds, and each of the `k − j + 1` of them
is first equally often.

What follows directly, and is tested:

- **Budget balance.** The shares sum to `F(max need)`.
- **Nobody pays for a need they do not have.** A sled at the fan floor pays
  only `F(floor)/k`.
- **Symmetry and monotonicity.** Equal needs pay equally; a sled with a
  larger need never pays less than one with a smaller; raising a sled's own
  need never lowers its share.

## 3. Scaling to the tick

The controller is dynamic. While it is still moving, the fan watts on a tick
(`fan_power_w`) are not `F(max need)`. The shares are scaled to what the
tick drew:

```
bill_i = share_i · fan_power_w / Σ share
```

so `Σ bill_i = fan_power_w` on every tick with an occupied bay. In steady
state the scale factor is 1. With no fan alive the fan watts are zero and so
is the bill. With no bay occupied there is nobody to bill: the bill is all
zeros and the floor-speed fan watts stay with the chassis.

`sled_fan_bill_by_power_w` is the comparison: the same `fan_power_w` split in
proportion to `sled_power_w`. `Summary.fan_bill_wh` and
`fan_bill_by_power_wh` are each bill summed over the run's ticks, in Wh.

## 4. Worked numbers

Eight dual-250 W sleds, 16 DIMMs at 50 % memory, two local drives at 20 %
storage, inlet 25 °C, all nine fans alive. Guided scenario `fan-bill` plays
the first row for ten minutes and then the second.

| Case | Needs (% rpm) | Fan W | Shapley, busy sled | Shapley, each quiet sled | By sled power, busy / quiet |
|---|---|---|---|---|---|
| 1 at 100 %, 7 at 30 % | 92.0, 20 | 315.7 | 312.9 | 0.4 | 80.6 / 33.6 |
| 2 at 100 %, 6 at 30 % | 92.0, 92.0, 20 | 315.7 | 156.6 each | 0.4 | 70.1 / 29.2 |
| 1 at 70 %, 7 at 30 % | 36.6, 20 | 19.8 | 17.0 | 0.4 | 3.9 / 2.3 |

The first row by hand. A sled at 100 %: each socket draws 250 W, so the sled
draws `2·250 + 16·(1.5 + 2.5·0.5) + 2·(2 + 2·0.2) + 45 = 593.8 W`.
`budget = 78 − 25 − 250·0.15 = 15.5 K`.
`m = 593.8 / (1005 · 15.5) = 0.03812 kg/s`.
`m_slot(100 %) = 9 · 65 · 0.000472 · 1.2 / 8 = 0.041418 kg/s`.
`need = 92.04 %`. `F(92.04) = 9 · 45 · 0.9204³ = 315.7 W`.
A sled at 30 % needs less than the floor, so its need is 20 %, and
`F(20) = 9 · 45 · 0.008 = 3.24 W`. The eight sleds split 3.24 W equally
(0.405 W each) and the busy sled alone pays the remaining 312.5 W:
`312.5 + 0.4 = 312.9 W`.

## 5. What was checked

All in `backend/tests/test_fanbill.py` unless noted.

- The three table rows to 0.1 W, from the engine's constants.
- The forward model agrees with the inversion: the first row run for 1800 s
  settles at the busy sled's need, with that sled at the target temperature.
- A hand calculation of one need that uses no engine helper.
- Limits of the need: empty bay, zero power, zero budget, more power than
  full airflow can carry, rising in power and inlet temperature.
- The closed form against the Shapley definition, three ways: the subset
  formula over all 2⁷ coalitions per sled for 200 seeded eight-sled need
  vectors; every one of the 720 arrival orders for 200 seeded six-sled
  vectors; and all 40,320 arrival orders for four seeded eight-sled vectors.
  (All 40,320 orders for 200 vectors is 64 million marginal costs, too slow
  for the suite. The subset formula is the same average with equal terms
  grouped, and the two brute forces are checked against each other.)
  Seeded vectors include ties and sleds on the floor.
- Budget balance, the floor bound, symmetry and monotonicity over 200 seeded
  vectors with one to eight occupied bays.
- `Σ bill = fan_power_w` within 0.1 W on every tick of the default scenario,
  every guided scenario and every config preset × workload preset, for both
  splits, and the run's Wh closing the same way.
- The same identity on every tick of 200 generated scenarios
  (`test_properties.py`), with dead fans, lost feeds, empty bays, throttling
  and shutdowns in the draw.
- `test_trace_pin.py`: every field the trace, log and summary had before the
  bill was added is byte-identical, by digest, on the default scenario and
  the five earlier guided scenarios.

## 6. What the bill does not capture

- **It is steady-state reasoning applied to a transient trace.** A sled's
  need is what it would require once settled. During a ramp the fans may be
  slower or faster than any need; the scaling step keeps the books balanced
  but the split during a transient is still the steady-state split.
- **The even airflow split is the engine's simplification.** Real bays do
  not get exactly an eighth of the flow each (section 7 changes the split
  only for a bay left open). With per-slot airflow the need
  inversion would change; the allocation rule would not.
- **Needs are capped at 100 %.** Two sleds that both cannot be held at
  target are billed equally, however far past the limit each is.
- **Throttling is taken as found.** A throttled sled's power and junction
  rise are the throttled ones, so throttling lowers its need and its bill.
- **Only fan watts are split.** PSU conversion loss, fabric and management
  power are also shared and are not allocated here. The extra PSU loss that
  fan watts cause is not attributed either.
- **Fairness is a choice.** The Shapley value is one principled split of a
  shared cost. Others exist and give different numbers. The split by sled
  power is shown beside it for that reason.
- **One fan wall.** The model folds the chassis's front and rear fans into
  one wall (see README), so the bill cannot say which fans a sled drove.

## 7. An open bay

This section is not about the bill; it is the one change to the airflow the
bill prices. `engine.slot_shares` gives every bay a conductance `g_i`: 1 for a
bay holding a sled or a blank, `g_open = 2.5` for an empty bay with no blank.
Bay `i` takes `g_i / Σg` of the wall's mass flow, and the open bays' shares
are the bypass (`bypassPct`).

`g_open` is an estimate. Dell's MX7000 Technical Guide (Rev. A09, population
rules) requires blanks in all empty slots "for proper cooling" and gives no
airflow figure. No document read for this work describes a flap or shutter
that closes a sled bay when the sled leaves; that the bay stays open is
therefore an assumption, consistent with Dell's requirement and its caution
against running without a blank (Installation and Service Manual, read on a
third-party mirror:
https://www.manualslib.com/manual/1498779/Dell-Emc-Poweredge-Mx7000.html?page=26 ).

With seven sleds and one open bay, `Σg = 7 + 2.5 = 9.5`, so each sled's share
falls from 1/8 to 1/9.5 and 2.5/9.5 = 26.3 % of the air goes through the
hole. The need of section 1 is inversely proportional to the share, so at the
same sled temperature the fan speed rises by

```
(1/8) / (1/9.5) = 9.5 / 8 = 1.1875
```

and fan power, cubic in speed, by `1.1875³ = 1.67`. Neither factor depends on
the temperatures. Both show only while the fans are between the floor and
100 %. In `pulled-without-a-blank` (eight dual-250 W sleds at full load,
22 °C inlet) the fans rest at about 77 % and 185 W with every bay filled and
about 92 % and 311 W with bay 4 open, although total sled power has fallen
from 4,750 W to 4,157 W.

Limits: a lumped conductance ignores that the pressure drop changes with fan
speed and that a hole beside a sled may matter more than one far from it. A
blank is given the same resistance as a sled, which keeps every earlier trace
unchanged; a real blank may well pass less. The exhaust temperature is the
mix of all the air, bypass included.

## Reference

S. C. Littlechild and G. Owen, "A Simple Expression for the Shapley Value in
a Special Case", *Management Science* 20(3), 1973, pp. 370–372. Cited as the
bibliographic source of the closed form. The paper was not re-read for this
work; the closed form is derived in section 2 above and verified against the
Shapley definition by brute force in the tests.
