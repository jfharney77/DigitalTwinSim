# Battery aging: the model behind "Age this pack" (DCI-063)

Code: `twinkit/battery_aging.py`. App: `backend/app/aging.py`. Tests:
`twinkit/tests/test_battery_aging.py`, `backend/tests/test_aging.py`.

## The law

Semi-empirical form of Schmalstieg, Kabitz, Ecker and Sauer, J. Power Sources
257 (2014) 325-334, for 18650 NMC cells:

```
L_cal = alpha(V, T) * t^0.75,       alpha = (a1 V - a0) * 1e6 * exp(-E / T)   t in days, V volts, T kelvin
L_cyc = beta(Vm, DOD) * Q^0.5,      beta  = b2 (Vm - V0)^2 + b1 + b3 DOD       Q in Ah through one 2.05 Ah cell
H     = 1 - L_cal - L_cyc
```

Constants used: a1 = 7.543, a0 = 23.75, E = 6976 K, b2 = 7.348e-3, V0 =
3.667 V, b1 = 7.60e-4, b3 = 4.081e-3. **These are the values DCI-063 wrote
down from memory. The paper is paywalled; no copy was read for this build, so
none of them is checked and every one is an estimate.** The tests pin the
lessons as inequalities so that a re-fit moves numbers, not conclusions.

Consequences, computed: E times R = 58.0 kJ/mol; alpha(40 C) / alpha(30 C) =
2.09; alpha vanishes at a0/a1 = 3.149 V; 4.20 V to 4.00 V cuts the calendar
rate by a factor of **0.810** (DCI-063 printed 0.83, an arithmetic slip);
beta is least at 3.667 V.

## Mapping a pack to the cell

Per cell. Throughput Q is equivalent full cycles times the reference cell's
2.05 Ah (discharge throughput: `cycles x DOD x 2.05` per day), which assumes a
balanced pack. Voltage comes from SOC through an illustrative NMC OCV table
(0 % 3.30 V, 20 % 3.60, 50 % 3.78, 60 % 3.85, 80 % 4.00, 90 % 4.08, 100 %
4.20), linear between points; the 0 % point is this build's addition. Pack
temperature is an input; the worked profiles use 30 C (docked, mobile) and
40 C (lid closed), estimates, because the simulator computes component and
skin temperatures under load, not a pack temperature over a day.

## Virtual time

A segment of duration dt at stress alpha_i, with fade so far L: `t_eq =
(L / alpha_i)^(1/0.75)`, `L' = alpha_i (t_eq + dt)^0.75`; for cycling `Q_eq =
(L / beta_i)^2`. Exact under constant conditions (tested to 1e-9 against the
closed form; one year at 4.00 V and 30 C is 5.439 % both ways). Segments run
in the listed order, which is canonical; reversing the mobile day's two
segments moves three-year health by less than 0.05 points.

## Charge modes

From Dell KB 000123069 (read 2026-12-10): Standard charges to 100 %;
Primarily AC Use limits charge to 50 to 80 %; ExpressCharge charges to 80 % in
about an hour; Adaptive learns usage patterns; Custom stops at a set limit.
As segment generators: a `hold` sits at the mode's level (Standard and
ExpressCharge 100 %, Primarily AC Use its setting, Custom its stop threshold);
a `cycle` discharges by DOD from that level and spends its hours at
`start - 50 DOD`. Adaptive is approximated (Dell does not publish it): hold at
50 %, top up to 100 % in the last hour before a discharge, discharge from
full. A discharge deeper than the level the mode holds is refused (422), not
cut short. ExpressCharge ages exactly like Standard here: rate effects and
cold charging (lithium plating) are out of scope.

## Worked table (health %, 1 / 3 / 5 years)

| Profile | 1 y | 3 y | 5 y | 80 % at |
|---|---|---|---|---|
| A docked, Standard, 30 C | 91.6 | 81.8 | 73.8 | 3.43 y |
| B docked, Primarily AC Use 80 % | 93.3 | 85.4 | 78.9 | 4.64 y |
| C docked, Primarily AC Use 50 % | 94.9 | 88.9 | 84.0 | 6.87 y |
| D docked, lid closed, 40 C | 84.3 | 65.2 | 49.4 | 1.40 y |
| E mobile, Standard | 83.5 | 68.2 | 56.6 | 1.39 y |
| F mobile, Adaptive | 85.2 | 72.1 | 62.2 | 1.70 y |

A to D match DCI-063's table to 0.1 point; E and F differ by up to 0.8 point
because the spec did not say how its mobile day was split. Lessons: C > B > A
at every age; D's extra loss (16.6 points at 3 y) is larger than B's saving
(3.6); F saves 12 % of E's loss where B saves 20 % of A's.

## Monotonicity

Health never rises with days, temperature or cycles per day, and falls with
the Primarily AC Use hold level for a docked pack (property tests over the
builder's settings). For a mobile day the hold level is bounded below by the
discharge depth; monotonicity in the hold level is not tested there. It need
not hold in general: cycle stress is least at 3.667 V (about 26 % charge), so
raising the hold can lower the cycle part for a deep discharge.

## Left out

Calendar-cycle interaction (superposition, as the paper), resistance growth,
rate and temperature effects on cycling, lithium plating, the knee at end of
life, cell-to-cell spread, and how a laptop's fuel gauge estimates health.
