# The six pins over time (DCI-168)

The model behind `backend/app/contact.py`, `GET /api/connector` and the
"Pins over time" panel on the use-case page. The trace and `pin_currents()`
are unchanged. Every table below is computed by
`tools/rtx5090_contact_tables.py`, which writes the model out a second time;
`--check` fails if a table and the script disagree, and
`backend/tests/test_contact.py` runs that check.

Nearly every constant is an estimate. The aging rate is not calibrated:
"model years" show a shape and a sensitivity and are not a forecast.

## Network, heat, wear

Six 12 V paths from the supply to the card's input plane,

    R_i = r_c,i(T_c,i) + r_w(T_w,i) + r_p,i(T_w,i)

card-end contact, wire, supply-end contact, with r(T) = r0 (1 + a (T - T0)),
a = 0.00393 per K. The load is I = 563/12 = 46.9 A and divides by
conductance: I_i = I s_i, s_i = G_i / sum G. The ground returns are taken as
a mirror of the 12 V side and are not solved.

    q_i   = I_i^2 r'(T_w,i)                       wire heat per metre
    P_i   = I_i^2 r_c,i(T_c,i)                    contact heat
    T_w,i = T_a + theta_w q_i
    T_c,i = T_a + theta_s P_i + theta_m sum_{j!=i} P_j + kappa (T_w,i - T_a)
    dr_i/dt = A exp(-(E_a/k_B) (1/T_c,i - 1/T_ref))       T_ref = 60 C

A is set so a contact held at 60 C gains 6 mOhm in five years. That number
is chosen, not measured.

## What the constants rest on

| constant | used (swept) | basis |
|---|---|---|
| wire | 16 AWG, 13.17 mOhm/m at 20 C | 16 AWG required on all twelve pins (Intel ATX 3.1 design guide, section 5.2.2.4, page 61); resistance from PowerStream's wire table, https://www.powerstream.com/Wire_Size.htm (13.17248 ohm/km), which also gives 22 A as a chassis-wiring rating |
| length | 0.6 m (0.45 to 0.75) | estimate |
| contact, each end | 6 mOhm (2 to 6) | estimate; the guide requires less than 6 mOhm new and after 30 insertions, and no pin more than 50% from its group's average (page 65) |
| theta_w | 12 K m/W (6 to 16) | estimate; a lone wire in open air would be near the low end, a sleeved bundle near the high end |
| theta_s, theta_m, kappa | 20 (10 to 30), 4 (2 to 6), 0.7 (0.4 to 0.9) | estimates; no published measurement separating them was found |
| E_a | 0.7 eV (0.5 to 0.9) | estimate; no source for this terminal was found |
| temperature coefficient | 0.00393 /K | copper's; the terminal alloy's was not found |
| wear per insertion | 0.1 mOhm | estimate |

What bounds them together: the guide limits temperature rise to 30 K at the
9.2 A rating with all twelve contacts energized (EIA 364-70, page 59). At
the nominal estimates, contacts at the 6 mOhm ceiling and only the 12 V side
heating, the model gives 33 K, slightly over. The sweep reports the box and
the part of it within 30 K separately.

Not read: the PCI-SIG CEM specification (not public); a terminal maker's
datasheet (Amphenol's returned 403 and Molex's and Mouser's did not answer
on 2026-12-11); any terminal thermal measurement at a known current per pin.
The published figures for a hot connector (over 150 C at the supply end, 90 C
at the card, after about four minutes; PCGamesN, https://www.pcgamesn.com/nvidia/cable-temperature, on der8auer's test) state no
ambient and are not steady state, so they bound nothing here.

## Lemma 1: one contact's own heat peaks

Fix I and every path but i. Let G_o be the other paths' total conductance
and R' the rest of path i. Then P(r) = r I^2 / (1 + G_o (r + R'))^2, and

    dP/dr = I^2 (1 + G_o (R' - r)) / (1 + G_o (r + R'))^3

which is positive below r* = 1/G_o + R', zero there and negative above.
So r* is the maximum and P_max = I^2 / (4 G_o (1 + G_o R')). (Resistances
held at their reference values.)

<!-- table:lemma1 -->
| quantity | closed form | grid search |
|---|---|---|
| r* (mOhm) | 17.88 | 17.88 |
| P_max (mW) | 488 | 488 |
| even share (mW) | 367 | - |
| ratio | 1.33 | - |
<!-- /table -->

The bound is on one contact alone. The others' heat rises as it gets worse,
and if the other paths are already bad, r* is large and the bound is loose.

## Corollary: what the uneven pattern needs

In a divider the ratio of two currents is the inverse ratio of the two path
resistances. The trace's "uneven" contacts, with the rest of the path added:

<!-- table:uneven -->
| 1 and 11 mOhm contacts | A on each good pin | A on each poor pin |
|---|---|---|
| contacts only (the trace's table) | 19.8 | 1.8 |
| with wire and supply end | 10.7 | 6.4 |
<!-- /table -->

For 22 A on each of two pins at 46.9 A, the other four share 2.9 A, so the
poor paths are 30 times the good ones:

<!-- table:needs -->
| good path (mOhm) | A left on each of four | bad path needed at 46.9 A | at the ratio 22 A : 2 A (needs 52 A) |
|---|---|---|---|
| 12.0 | 0.73 | 362 | 132 |
| 14.9 | 0.73 | 450 | 164 |
| 19.9 | 0.73 | 600 | 219 |
| 25.0 | 0.73 | 754 | 275 |
<!-- /table -->

The DCI-168 text reads "22 A against about 2 A" as a ratio of 11 (paths of
160 mOhm or more). Two wires at 22 A and four at 2 A sum to 52 A, about
625 W, more than the 563 W this twin puts on the connector. At the twin's
total the requirement is stricter. Either way the poor contacts barely touch,
against a design limit of 6 mOhm.

## Lemma 2: crowding, and the wire's own runaway

With k paths open each remaining equal path carries I/(6 - k). A wire alone
satisfies T - T_a = theta_w I^2 r'20 (1 + a (T - 20)), so

    T - T_a = theta_w q_a / (1 - a theta_w q20),   q_a = q20 (1 + a (T_a - 20))

with q20 = I^2 r'20. There is no positive solution when a theta_w q20 >= 1,
that is above I_run = (a theta_w r'20)^(-1/2).

<!-- table:crowding -->
| paths open | A per wire | rise, wire started at 20 C (K) | rise over 35 C air (K) |
|---|---|---|---|
| 1 | 9.4 | 15 | 16 |
| 2 | 11.7 | 24 | 25 |
| 3 | 15.6 | 46 | 48 |
| 4 | 23.5 | 132 | 140 |
| 5 | 46.9 | none | none |
<!-- /table -->

The DCI-168 text's table is the third column: it takes the wire's resistance
at 20 C although the air is at 35 C. The twin uses the fourth.

<!-- table:run -->
| theta_w (K m/W) | I_run (A) | 46.9 A runs away |
|---|---|---|
| 6 | 56.7 | no |
| 8 | 49.1 | no |
| 12 | 40.1 | yes |
| 16 | 34.7 | yes |
<!-- /table -->

So "the last wire has no steady state" depends on theta_w and does not hold
across its range.

## Theorem 1: a unique fixed point by contraction

Let F map the twelve temperatures to new ones through currents and heats, on
a box B = [T_a, T_max]^12 with F(B) inside B and T_a >= 25 C. Let dx be a
change of temperatures with sup norm d.

1. Every part of a path has d ln r / dT = a / (1 + a (T - T0)) <= a, and the
   parts' shares of R_i sum to 1, so |d ln R_i| <= a d.
2. d ln I_j = -(1 - s_j) d ln R_j + sum_{i!=j} s_i d ln R_i, so
   |d ln I_j| <= 2 (1 - s_j) a d.
3. q_j = I_j^2 r'_j and P_j = I_j^2 r_c,j, so |d ln q_j| and |d ln P_j| are
   at most a d (1 + 4 (1 - s_j)) =: a d L_j.
4. Hence |dF_w,j| <= a theta_w q_j L_j d and
   |dF_c,j| <= a d (theta_s P_j L_j + theta_m sum_{k!=j} P_k L_k
   + kappa theta_w q_j L_j).

If K = the largest of these coefficients over j and over B is below 1, then by
the mean value theorem |F(x) - F(y)| <= K |x - y| on the convex box, and
Banach gives one fixed point in B. From x0, after n steps the error is at most
K^n |x1 - x0| / (1 - K), so n >= ln(e (1 - K) / |x1 - x0|) / ln K gives
tolerance e. QED.

The condition in the DCI-168 text, a (theta_w q_i + theta_s P_i +
theta_m sum P_j) < 1, leaves out the factor L_j (between 1 and 5) that the
current redistribution brings, so it is not a proof. At two of the three
states here the numerical Jacobian's sup norm is above that figure, so it
does not bound the norm, although the spectral radius stays below it at all
three:

<!-- table:contraction -->
| state | gain without redistribution | spectral radius of J | sup norm of J | damped iterations to 1e-6 K |
|---|---|---|---|---|
| six at 6 mOhm | 0.107 | 0.058 | 0.148 | 28 |
| one at 16 mOhm | 0.123 | 0.067 | 0.164 | 29 |
| two at 1, four at 150 mOhm | 0.413 | 0.228 | 0.333 | 37 |
<!-- /table -->

The panel's `contractionBound` (0.41 at the even state) is K evaluated at the
solution, a local certificate. Uniqueness is proven for the six-path network
where K < 1 on a box. I_run above is the single-wire condition and is not a
uniqueness threshold for the network.

Heating a path lowers its share: dI_i/dT_i = -I_i (1 - s_i) d ln R_i/dT_i < 0.

## Theorem 2: when wear evens the pins out

Perturb equal contacts in the spread mode, r_i + d and every other r_j - d/5.
Then sum_j s_j dR_j = 0, the total current in the others is unchanged to
first order, and the temperature slope of pin i is a - b, where
a = dT_c,i/dr_i and b = dT_c,i/dr_j. Since dr_i/dt = f(T_c,i) with f' > 0,
the spread obeys d(spread)/dt = f'(T) (a - b) spread. **Even sharing is
stable under wear exactly when a - b < 0**, the worse pin's terminal warming
less than the others'.

Without temperature feedback, with R the path's resistance,
a - b = (theta_s - theta_m) I0^2 (1 - 2 r_c/R) - 2 kappa theta_w I0^2 r'/R,
so stability is (theta_s - theta_m) (R - 2 r_c) < 2 kappa theta_w r'. With
equal contacts at both ends R - 2 r_c is the wire, r' L, and r' cancels:

    (theta_s - theta_m) x length < 2 kappa theta_w.

The boundary in (theta_s, kappa theta_w) is that line. With feedback the
twin solves the linearised 2 x 2 system exactly (`spread_slope`), checked
against a central difference of the full solve.

<!-- table:stability -->
| quantity | value |
|---|---|
| dT of the worse pin (K per mOhm) | 0.24 |
| dT of each other pin (K per mOhm) | 0.54 |
| spread slope, worse minus other | -0.30 |
| (theta_s - theta_m) x length (without feedback) | 9.6 |
| 2 kappa theta_w (stable when larger) | 16.8 |
<!-- /table -->

(The DCI-168 scratch model gave 0.18 K for the worse pin.)

**Which side the real connector is on cannot be said.** It needs theta_s,
theta_m, kappa and theta_w separately, and no published measurement gives
them. The nominal estimates are on the stable side; about three points in ten
of the swept box are not (see the sweep).

## Theorem 3: the whole plug

With all contacts equal at r the currents stay I/6 (no contact can hand
current to a better one). The terminal temperature is

    T(r) = (B + Th I0^2 r (1 - 25 a)) / (1 - Th I0^2 r a),   Th = theta_s + 5 theta_m

so there is no steady state from r_crit = 1 / (Th I0^2 a), and T(r) rises
without bound towards it. The wear rate is positive and increasing in T, so
the time from r0 to r_crit, the integral of dr / f(T(r)), is finite. That is
the runaway.

The DCI-168 text's closed form linearises Arrhenius about 60 C and drops the
temperature coefficient: dr/dt = A' exp(gamma beta r), with
beta = Th I0^2, gamma = E_a / (k_B T_ref^2), giving
t* = exp(-gamma beta r0) / (gamma beta A'), here written from the solved
starting temperature. Its finite blow-up comes from the linearisation: the
exact Arrhenius factor tends to a constant as T grows, so with a
temperature rise linear in r there would be no blow-up at all. The finite
end in the exact model comes from the temperature coefficient of resistance.
The two times differ by about 20 per cent:

<!-- table:blowup -->
| E_a (eV) | linearised t* (model years) | t*/t*(0.7) | exact Arrhenius to 250 C |
|---|---|---|---|
| 0.5 | 6.8 | 1.37 | 5.5 |
| 0.7 | 5.0 | 1.00 | 4.1 |
| 0.9 | 3.9 | 0.79 | 3.2 |

Critical uniform contact resistance 104 mOhm; the terminals reach 250 C at 45 mOhm.
<!-- /table -->

The exact column reproduces the DCI-168 text's 5.6, 4.1 and 3.2 years to
within 0.1. Both depend on I^2 through beta. Neither is a date.

## Which results survive the sweep

Low, nominal and high of theta_w, theta_s, theta_m, kappa, length and contact
resistance (E_a changes no sign here).

<!-- table:sweep -->
| result | whole box | points within the 30 K limit | survives |
|---|---|---|---|
| R1 the wire dilutes the spread | 486 of 486 | 348 of 348 | yes |
| R2 one contact's heat peaks | 486 of 486 | 348 of 348 | yes |
| R3 even sharing is stable | 335 of 486 | 240 of 348 | no |
| R4 the whole plug can run away | 486 of 486 | 348 of 348 | yes |
| R5 the last wire runs away | 324 of 486 | 213 of 348 | no |

At the nominal estimates the rise at 9.2 A is 33.0 K.
<!-- /table -->

## The four aging cases

`even` six at 6 mOhm; `one-worn` one at 16 mOhm (100 insertions of wear over
the limit); `reseated-badly` two at 1 and four at 600 mOhm, which is what
22 A takes; `uniform-hot` six at 6 mOhm in 60 C air. A case stops where there
is no steady temperature or a terminal reaches 250 C.

<!-- table:cases -->
| case | largest pin at new (A) | hottest terminal at new (C) | stops at (model years) |
|---|---|---|---|
| even | 7.8 | 59 | 4.1 |
| one-worn | 8.3 | 63 | 3.1 |
| reseated-badly | 22.0 | 139 | 0.009 |
| uniform-hot | 7.8 | 86 | 0.7 |
<!-- /table -->

Evening out is visible in `one-worn` (the spread closes from 10 mOhm to about
3) and the plug still ends in a collective runaway. In `reseated-badly` the two
good pins reach the ceiling long before wear could move the current: their
alternatives are so bad that Lemma 1's peak is far away.
