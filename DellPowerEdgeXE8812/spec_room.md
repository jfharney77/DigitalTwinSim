# What still reaches the room: the XE8812's rack boundary (DCI-403)

The twin's ledger is drawn around the compute trays, where it has one exit:
`liquid_watts == it_watts` and `air_watts == 0` on every step. This document
draws a second boundary, around the whole rack, and works out what crosses it
into the room. `backend/app/room.py` is the model, `backend/tests/test_room.py`
holds it to the lemmas below, and `tools/xe8812_room_tables.py` recomputes
every table here without importing it (its own copy of the air rows, its own
correlations, regula falsi where the backend bisects). The test runs the tool
and compares the two; they agree to a milliwatt.

Three terms cross the rack boundary, and none is a component on a tray:

1. the power shelves' conversion loss, if the shelves are air-cooled;
2. the busbar's resistive loss;
3. heat lost by the rack's warm outer surfaces to the room.

At full load (299,880 W at the trays, 40 °C supply, a rack in a row, 25 °C
still air) the room takes **0.46 to 0.91 kW if the shelves are liquid-cooled
and 8.2 to 8.6 kW if they are air-cooled**. Dell has not said which, so the
twin shows 0.5 to 8.6 kW.

## Sourced and estimated

Nothing in the model is a Dell specification for this rack. What was read:

| Input | Value used | Where it comes from |
|---|---|---|
| Tray load, full | 299,880 W | the twin's engine: 8,330 W a board × 36 (illustrative, sized to Dell's "300kW+") |
| Coolant rise, full load | 10.0 °C | the engine, at 450 L/min on Dow's 30 % propylene glycol row at 40 °C (10.048 unrounded) |
| Air ν, k, Pr | table, 250 to 400 K | Engineering ToolBox, "Dry Air - Thermodynamic and Physical Properties", read 2026-12-17 (`twinkit/air.py`). The page names no underlying reference; its ν column is within 0.1 % of Sutherland's law over ideal-gas density at every row |
| Supply temperature | 32 and 40 °C | **estimate.** Dell: the PowerCool CDU C7000 supports "facility water inlet temperatures up to 40 degrees Celsius" (facility side, and written about NVL72). NVIDIA: Rubin-generation coolant "up to 45 degrees Celsius". Neither is this rack's supply temperature |
| Room air | 25 °C, still | **estimate** |
| Rack outline | 0.6 × 1.2 × 2.2 m | **estimate.** No PowerRack 9100 dimensions were found, and the Open Rack V3 base specification sets no outer dimensions. Dell's IR7000 (IR7044) is 750 × 1,200 × 2,286 mm; see Sensitivities |
| Emissivity | 0.9 | **estimate** (painted steel) |
| Coolant-to-skin coupling, low end | 5 W/(m²·K) | **estimate.** The high end needs no coupling (Lemma 2) |
| Busbar voltage | 50 V | **estimate.** Dell's IR7000 and IR9048 shelf "supplies up to 54 VDC"; OCP's Open Rack V3 shelf is 50 V. This rack's busbar voltage is not published |
| Busbar resistance | 20 µΩ end to end, 36 taps, fed from one end | **estimate.** Copper at 1.68 × 10⁻⁸ Ω·m, 2 m long: 33.6 µΩ for 1,000 mm², so 20 µΩ is about 1,700 mm² |
| Shelf efficiency | 97.5 % at full and half load, 94 % at a tenth; 96 % as the poor case | **estimate.** One vendor's Open Rack V3 5.5 kW supply (Advanced Energy): "Peak efficiency 97.5%", "96.5% from 30 to 100% load". The 10 % point is a guess |
| Shelf rating | 300 kW | **estimate** (Dell's rack figure). No shelf count or rating is published for this rack; the IR7000's shelf is 33 kW |
| Shelf cooling | unknown | **not published.** Every Open Rack or MGX shelf whose document was read is air-cooled by its own fans: OCP's HPR V2 72 kW shelf specification ("Airflow direction: Front-to-back", fan modules), Advanced Energy's supply ("Cooling via internal fan"), Flex's 110 kW shelf for Vera Rubin NVL72 ("variable-speed fans"). None of them is Dell's shelf for this rack |

Dell's data sheets most likely to settle the shelf question (the PowerRack
rack specifications sheet and the IR7000 specification sheet) answered 403 to
every fetch and were not read.

## The two boundaries

    tray:  it = liquid + air,   air = 0                        (unchanged)

    rack:  facility   = it + shelf_loss + busbar_loss
           facility   = liquid_out + room
           liquid_out = it − surface + shelf_loss_to_liquid
           room       = surface + busbar_loss + shelf_loss_to_air

The shelves deliver the tray load and the busbar's loss, so the shelf loss is
taken on `it + busbar_loss`. The busbar's loss is counted to the room in full.
That is the cautious side: the bar is inside the rack, and some of its heat
will find the coolant or leave through the same surfaces already counted.

## Lemma 1: shelf loss

A converter delivering P at efficiency η draws P/η and dissipates

    L = P (1/η − 1).

At one efficiency, on the tray load: 6,120 W at 98 %, 7,689 W at 97.5 %,
10,877 W at 96.5 %, 12,495 W at 96 %.

For the trace the loss is a curve, because the early steps load the shelves to
1 % and a flat efficiency is wrong there. The usual three-term loss model
(a fixed draw, a part in proportion to the load, a resistive part) is

    L / P_rated = a + b x + c x²,   x = P / P_rated,

and three (x, η) points fix a, b, c. With 94 % at 0.1, 97.5 % at 0.5 and
97.5 % at 1.0: a = 0.005304, b = 0.009729, c = 0.010608. All three are
positive, so the loss rises with load everywhere. (Joining the three
efficiencies with straight lines instead makes the loss fall as the load rises
from 40 % to 50 %, which no converter does; that was tried first and dropped.)

| Load fraction of 300 kW | Loss | Efficiency |
|---|---|---|
| 0.01 | 1,621 W | 64.9 % |
| 0.10 | 1,915 W | 94.0 % |
| 0.25 | 2,520 W | 96.75 % |
| 0.50 | 3,846 W | 97.5 % |
| 0.75 | 5,570 W | 97.58 % |
| 1.00 | 7,692 W | 97.5 % |

With nothing on the busbar the shelves are taken to be off (they are, in the
trace, until the busbar is energised), so the fixed 1.6 kW first appears at
the standby step.

## Lemma 2: the skin temperature, and a bound that needs no coupling

A patch of surface is fed from coolant at T_c through a conductance G
(W/(m²·K)) and loses heat to the room at T_a:

    G (T_c − T_s) = [h_c(T_s) + h_r(T_s)] (T_s − T_a).

Let f(T_s) = G (T_c − T_s) − q(T_s), with q(T_s) = [h_c + h_r](T_s − T_a) the
loss per square metre, on [T_a, T_c].

**One root.** f(T_a) = G (T_c − T_a) > 0 and f(T_c) = −q(T_c) < 0. The first
term falls with T_s. q rises with T_s:

- radiation: h_r (T_s − T_a) = ε σ (T_s⁴ − T_a⁴), increasing;
- convection: h_c ∝ ΔTⁿ with n = 1/4 to 1/3 at fixed properties, so
  h_c ΔT ∝ ΔT^(1+n). The properties are read at the film temperature and
  drift with it (Ra ∝ β/ν² falls about 0.75 % per kelvin of skin
  temperature, k rises about 0.13 %), which changes h_c by no more than
  −0.25 % per kelvin. So d(h_c ΔT)/dT_s = h_c (1 + n − 0.0025 ΔT) at worst,
  positive for any ΔT under 400 K.

So f is continuous and strictly decreasing and has exactly one root.
Bisection halves [T_a, T_c] forty times; from a 60 K gap that is 5 × 10⁻¹¹ K.
(1 mK takes 16.) The test checks the monotonicity on a 2,000-point grid for
both surfaces, five coolant temperatures and three couplings, and checks that
q has no jump.

**Monotone in G, and bounded.** For T_s < T_c, f rises with G, so the root
moves toward T_c as G grows; the loss q(T_s) rises with it; and as G → ∞ the
root tends to T_c. Therefore

    q(G) < q(∞) = [h_c(T_c) + h_r(T_c)] (T_c − T_a)   for every finite G.

The loss with the skin at coolant temperature is an upper bound whatever the
real coupling is, which is why the twin can show a high end without knowing G.

| G, W/(m²·K) | Face loss, W/m² | Skin, °C |
|---|---|---|
| 1 | 17.6 | 27.38 |
| 2 | 31.8 | 29.09 |
| 5 | 62.6 | 32.49 |
| 10 | 93.4 | 35.66 |
| 20 | 125.0 | 38.75 |
| 50 | 158.0 | 41.84 |
| 200 | 182.9 | 44.09 |
| 1,000 | 191.1 | 44.81 |
| ∞ | 193.3 | 45.00 |

(2.2 m face, coolant 45 °C, room 25 °C, ε = 0.9.) The low end of the twin's
range uses G = 5, which is an estimate and not a bound: a rack whose panels
are better insulated from the coolant loses less.

The bound is a bound on this model: surfaces no warmer than the mean coolant,
still air, surroundings at room temperature. Moving air raises it (below).

## Correlations and their ranges

Air properties at the film temperature (T_s + T_a)/2, β = 1/T_film,
Ra = g β ΔT L³ Pr / ν².

**Vertical faces: Churchill and Chu (1975),**

    Nu = {0.825 + 0.387 Ra^(1/6) / [1 + (0.492/Pr)^(9/16)]^(8/27)}²,

stated by its authors for all Ra, for an isothermal plate. L is the face
height, 2.2 m. Here Ra is 1.1 × 10¹⁰ to 1.8 × 10¹⁰ (turbulent) at the bound
and above 10⁹ at the loose skins.

**Top: a heated plate facing up,** L = area / perimeter = 0.2 m,

    Nu = max(0.54 Ra^(1/4), 0.15 Ra^(1/3)).

The textbook pair is 0.54 Ra^(1/4) for 10⁴ ≤ Ra ≤ 10⁷ and 0.15 Ra^(1/3) for
10⁷ ≤ Ra ≤ 10¹¹, which steps up 6.4 % at 10⁷. A step would leave Lemma 2
without a root when the balance fell inside it. The two branches cross at
Ra = 4.7 × 10⁶; taking the larger is the textbook pair everywhere except
between 4.7 × 10⁶ and 10⁷, where it is at most 6.4 % above it. The 32 °C
bound (Ra = 8.5 × 10⁶) is inside that window. On the Ra^(1/3) branch h does
not depend on L.

**Radiation:** h_r = ε σ (T_s² + T_a²)(T_s + T_a), exact for a small grey
surface in large surroundings at T_a. A rack in a row faces other racks
across the aisle; if they are warm too it radiates less than this.

| Mean coolant | Ra, face | h_c, face | Ra, top | h_c, top | h_r |
|---|---|---|---|---|---|
| 37.0 °C | 1.13 × 10¹⁰ | 3.16 | 8.5 × 10⁶ | 4.06 | 5.75 |
| 45.0 °C | 1.76 × 10¹⁰ | 3.68 | 1.33 × 10⁷ | 4.77 | 5.98 |

(W/(m²·K), skin at coolant.) Radiation is 56 to 65 % of the loss, so the
emissivity matters more than the choice of convection correlation.

## Worked values

Surfaces at the mean coolant temperature, supply + 5.0 °C. Areas: front and
rear 1.32 m² each, top 0.72 m², one exposed side 2.64 m² at the end of a row.
The manifolds are inside the rear of the rack, so their loss is part of the
rear face's and is not added.

| Supply / mean | Face, bound | Top, bound | Face, G = 5 | Top, G = 5 |
|---|---|---|---|---|
| 32 / 37.0 °C | 106.9 W/m² (141 W) | 117.6 W/m² (85 W) | 36.7 W/m² (49 W, skin 29.65 °C) | 37.9 W/m² (27 W, skin 29.43 °C) |
| 40 / 45.0 °C | 193.3 W/m² (255 W) | 215.0 W/m² (155 W) | 62.6 W/m² (83 W, skin 32.49 °C) | 64.4 W/m² (46 W, skin 32.12 °C) |

| Supply | Position | Surfaces, bound | Surfaces, G = 5 |
|---|---|---|---|
| 32 °C | in a row | 366.8 W | 124.3 W |
| 32 °C | end of a row | 648.9 W | 221.3 W |
| 40 °C | in a row | 665.0 W | 211.5 W |
| 40 °C | end of a row | 1,175.2 W | 376.6 W |

A return manifold standing on its own (2 m tall, 80 mm across, 50.0 °C) would
lose about 127 W painted and 63 W bare by the plate correlation. That is
low for so thin a cylinder: the plate form holds when D/L is above about
35 / Gr^(1/4) ≈ 0.09, and here D/L is 0.04.

## Lemma 3: a busbar with evenly spaced taps

A bar of end-to-end resistance R, fed at one end, with N equal taps at
k ℓ/N (k = 1..N), carries I (N − j + 1)/N in segment j, each segment R/N:

    P = (R/N) Σ_{m=1..N} (I m/N)² = I² R (N + 1)(2N + 1) / (6 N²),

which falls to I² R / 3 as N grows. For N = 36 the factor is
37 · 73 / 7,776 = 0.34735. Fed from the middle, each half carries I/2 through
R/2 with 18 taps: P = (I² R / 4) · 19 · 37 / 1,944 = 0.09041 I² R.

| Busbar | Current | Loss |
|---|---|---|
| 50 V, fed from one end | 5,997.6 A | 249.9 W |
| 50 V, fed from the middle | 5,997.6 A | 65.0 W |
| 54 V, fed from one end | 5,553.3 A | 214.2 W |
| 800 V, fed from one end | 374.85 A | 0.98 W |

The loss goes as 1/V². The tool also adds the 36 segments one by one and gets
the same 249.89 W.

## Lemma 4: the coolant rise barely moves

Surface heat leaves the liquid before the CDU sees it, so the rise across the
rack is (it − surface) / (ṁ c_p) and not it / (ṁ c_p). At full load the bound
takes 665 W of 299,880 W in a row (0.22 %) and 1,175 W at the end of one
(0.39 %): the rise goes from 10.048 °C to 10.026 °C or 10.009 °C. On every
step of the bring-up the printed decimal is the same either way.

The engine leaves `coolant_rise_c` as the tray load's rise and does not
subtract an estimate from it. One place that matters to the last digit: in
the board-leak scenario, with 35 boards, the rise is 9.769 °C and the bound's
665 W would take it to 9.747 °C, across the rounding at 9.75, so it would
print 9.7 where the twin prints 9.8. With the low estimate (212 W) it stays
9.8. The shift is under 0.04 °C on every step.

## The four cases

Full load, 299,880 W at the trays, 40 °C supply, 50 V busbar fed from one end.

| Case | Surfaces | Busbar | Shelf loss | To the room | Facility power | Share |
|---|---|---|---|---|---|---|
| Shelves liquid-cooled at 97.5 %, in a row, bound | 665.0 | 249.9 | 7,695.6 (to liquid) | 914.9 W | 307,825.5 W | 0.30 % |
| The same, loose coupling | 211.5 | 249.9 | 7,695.6 (to liquid) | 461.4 W | 307,825.5 W | 0.15 % |
| Shelves air-cooled at 97.5 %, in a row, bound | 665.0 | 249.9 | 7,695.6 | 8,610.5 W | 307,825.5 W | 2.80 % |
| Shelves air-cooled at 96 %, end of a row, bound | 1,175.2 | 249.9 | 12,505.4 | 13,930.5 W | 312,635.3 W | 4.46 % |

Both ledgers close on every row, to 10⁻¹¹ W.

## The trace

Shelf cooling unknown, the loss curve of Lemma 1, 40 °C supply, in a row. Low
is loose surfaces with the shelf loss in liquid; high is bound surfaces with
it in air.

| Step | Tray load | Facility power | To the room, low | To the room, high |
|---|---|---|---|---|
| off | 0 | 0 | 0 | 0 |
| fill | 0 | 0 | 157 | 475 |
| verify | 0 | 0 | 157 | 475 |
| power | 2,880 | 4,500 | 157 | 2,096 |
| boot | 35,280 | 37,262 | 167 | 2,479 |
| gpuinit | 143,280 | 147,049 | 240 | 4,334 |
| fuse | 150,480 | 154,400 | 247 | 4,489 |
| fabric | 161,280 | 165,434 | 258 | 4,730 |
| load, steady | 299,880 | 307,826 | 461 | 8,611 |
| one board out | 291,550 | 299,227 | 447 | 8,338 |

The coolant is taken to be at the supply temperature whenever it flows, so a
filled, idle rack already gives the room 0.2 to 0.5 kW; that heat comes from
the facility loop, and `liquid_out` is negative there. A dry rack loses
nothing.

## Sensitivities

Surface loss, first case (bound, in a row, 40 °C supply): 665 W.

| Change | Surface loss |
|---|---|
| Bare metal, ε = 0.15 | 330 W |
| Room at 20 °C | 846 W |
| Room at 30 °C | 488 W |
| IR7044 outline, 750 × 1,200 × 2,286 mm, in a row | 856 W |
| IR7044 outline, end of a row | 1,386 W |

**Moving air.** The model is for still air. A hall with air-cooled
neighbours moves air past the rack, and forced convection adds to natural.
For air along a 0.6 m face (flat plate, laminar below Re = 5 × 10⁵:
Nu = 0.664 Re^(1/2) Pr^(1/3)), combined with the natural value as
h = (h_forced³ + h_natural³)^(1/3):

| Air speed | Re | h forced | h combined | Face loss × |
|---|---|---|---|---|
| still | | | 3.68 | 1.00 |
| 0.5 m/s | 18,000 | 3.57 | 4.57 | 1.09 |
| 1.0 m/s | 36,000 | 5.05 | 5.64 | 1.20 |
| 2.0 m/s | 73,000 | 7.15 | 7.46 | 1.39 |
| 3.0 m/s | 109,000 | 8.75 | 8.96 | 1.55 |

Radiation does not change, which is why doubling the air speed does not
double the loss. At 2 m/s the 665 W bound becomes about 920 W. Free-stream
turbulence in a real aisle would raise the forced term further; this table is
a sensitivity, not a bound.

## Where this differs from the catalog item

The item's tables were computed by a scratch script before the build. Each
difference below is in `test_room.py`.

| Item | Catalog item | Here | Why |
|---|---|---|---|
| Coolant rise at full load | 10.3 °C | 10.0 °C | the engine reads Dow's table since DCI-125; 10.3 was from the figures it replaced |
| Mean coolant | supply + 5.15 | supply + 5.0 | follows from the rise |
| Top's characteristic length | 0.4 m | 0.2 m | area over perimeter is the length the correlation is defined on |
| Upward plate at the join | switch at 10⁷ | larger of the two branches | continuity, for Lemma 2 |
| Face / top, 32 °C bound | 108.6 / 119.5 W/m² | 106.9 / 117.6 | the three rows above (the tool reproduces 108.4 / 119.4 from the item's own inputs; the rest is the air table) |
| Face / top, 40 °C bound | 195.3 / 217.3 W/m² | 193.3 / 215.0 | the same |
| Surfaces in a row, 32 / 40 °C | 372 / 672 W | 367 / 665 W | the same |
| Surfaces at the end of a row | 659 / 1,188 W | 649 / 1,175 W | the same |
| Loose coupling | 126 / 213 W | 124 / 212 W | the same |
| Shelf loss at 97.5 % | 7,689 W | 7,696 W | the shelves also deliver the busbar's 250 W |
| Shelf loss at 96 % | 12,495 W | 12,505 W | the same |
| Case totals | 922 / 463 / 8,611 / 13,933 W | 915 / 461 / 8,611 / 13,931 W | all of the above; shares unchanged at 0.30 / 0.15 / 2.80 / 4.46 % |
| Lemma 4 | the shift is below the rise's rounding, 10.30 to 10.28 °C | 10.048 to 10.026 °C; below the rounding on the bring-up, not with one board out | 9.769 − 0.022 crosses 9.75 |
| Shelf efficiency curve | three points | a loss curve through the three points | straight lines between efficiencies make the loss fall as load rises |
| Lemma 3 | 249.9 / 65.0 / 0.98 W | the same | |
