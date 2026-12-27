# PoE heat in the cable: derivation (DCI-163)

Arithmetic: `twinkit/poe.py`. Twin binding: `backend/app/poe.py`. Tables:
`python3 tools/poe_tables.py` (from the repo root).

## What was read, and what was not

| Source | How it was read | Used for |
|---|---|---|
| IEEE P802.3bt draft, Annex 145C, November 2017 markup (`grouper.ieee.org/.../nov17/Annex_145C_markup.docx`) | text extracted from the file | the 12.5 ohm topology, 52 V, 71.3 W, the current table |
| DiMinico, "802.3bt 4PPOE Addendum TSB-184" slides (`ieee802.org/3/bt/public/cableadhoc/`) | text extracted | 15 K guidance, 60 C rating, current capacity of 100-cable bundles |
| US DOE, "Connected Lighting Systems Efficiency Study: PoE Cable Energy Losses, Part 2" (2018) | text extracted | TSB-184-A models 0.0938 ohm/m at 20 C; a 127-cable row |
| Dell N3200-ON/E3200-ON Warnings and Specifications, a reseller's copy (`sklep-dell.pl`) | text extracted | total PoE budget 4320 W and 1440 W; 325.72 W maximum without PoE |
| IEEE Std 802.3bt as published, clause 145 | **not read** (paywalled) | |
| TIA TSB-184-A, ISO/IEC TS 29125 | **not read** (paywalled) | |
| Dell E3200-ON installation guide, PoE budget page; E3200-ON spec sheet | **not read** (403) | |

## Which 12.5 ohm

Annex 145C builds it from 90 m of 24 AWG horizontal cable (0.0938 ohm/m at
20 C) raised to 65 C at 0.4 % per degree, 10 m of 26 AWG patch cord and four
connectors: 9.96 + 1.4 + 1.2 = 12.56 ohm. So 12.5 ohm is a **hot** figure. The
model (`HOT`) warms only the horizontal part:

    R_pairset(T) = 2.6 + 90 * 0.0938 * (1 + 0.004 (T - 20))   ohm per 100 m
    4-pair powering: two pairsets in parallel; 2-pair (Class 4): one

At 40 C a 100 m Class 8 port is below the worst case. The other reading
(`COLD`: 12.5 ohm at 20 C, everything warming) is kept as the failure case. At
40 C it needs 1.78 A where the class allows for 1.73 A, so every Class 8 port
exceeds its 90 W. This is the draft annex's topology; the published standard's
wording was not checked.

## One port

A constant-power device behind R: `V I - I^2 R = P`, so
`I = (V - sqrt(V^2 - 4 R P)) / 2R`. At 52 V, 6.25 ohm, 71.3 W: 1.7315 A,
18.74 W in the cable, 90.04 W sourced. No root above `P = V^2 / 4R`.

## The bundle

    dT_core = Q' / (4 pi k_eff) + Q' / (2 pi r_b h),   r_b = (d/2) sqrt(N / packing)

`Q'` is the heat per metre of every powered cable, using the horizontal cable's
own resistance at the core temperature. `T` and `R(T)` are iterated to a fixed
point (1e-6 K, at most 100 steps, asserted). The core temperature is applied to
each port's whole horizontal run, which is conservative.

**Calibration.** The TSB-184 table (as reproduced in the slides) gives 735 mA
per pair in a 100-cable Category 5e bundle for a 15 K rise: 10.13 W/m, or
1.48 K.m/W. Its other rows are the same resistance (current squared is
proportional to 60 C minus ambient). One equation cannot fix two constants, so
`h = 8` and `d = 5.2 mm`, packing 0.9 are assumed and `k_eff = 0.1055` is
fitted. Check: the DOE report's TSB-184-A row (127 cables, 0.3 A per
conductor) says 13.44 K; the model gives 12.0 K, 11 % low (that row is listed
with conduit). The band shown is k_eff 0.10 to 0.25 and h 5 to 12. The fitted
value sits near the pessimistic end of the k_eff range.

## Where this differs from the DCI-163 spec

The spec's tables reproduce exactly from its parameters (`tools/poe_tables.py`,
first set). The twin serves different ones:

| | spec | twin | why |
|---|---|---|---|
| resistance | 6.25 ohm at 60 C, all of it warming | annex topology, 65 C | the source above |
| bundle | d 7.5 mm, k_eff 0.15 | d 5.2 mm, k_eff fitted 0.1055 | a published point exists |
| 48 ports in one bundle at 50 C | 38 at Class 8 | 23 at Class 8 | the two rows above |
| largest Class 8 bundle, 40 C | 104 | 78 | same |
| E3248PXE PoE ceiling | 4800 W | 4320 W | Dell's specification document |

Also: at exactly 6.25 ohm a 1600 W supply less 250 W carries 14 Class 8 ports,
as the spec says (15 x 90.04 = 1350.5 W); below 60 C the loop is a little lower
and 15 fit.

## The planner

Every port starts at the class it asks for. A bundle over its rating steps
down, among its highest-class ports, the one that removes most heat per device
watt lost; then any port over its class allocation; then, over budget, the one
that saves most source power per device watt lost. Freed budget is then given
back, lowest class first. No port is switched off while another draws a higher
class. On 12-port cases with mixed lengths the result equals an exhaustive
search for "fewest Class 4, then most Class 8"
(`backend/tests/test_poe.py`). It is **not** the allocation with the most total
device watts: that would sometimes drop two ports to Class 4 to lift others to
Class 8. A real switch allocates by configured port priority, which is not
modelled.

## Estimates

k_eff, h, diameter, packing, the switch's own 250 W (Dell's maximum without PoE
is 325.72 W), and supplies counted at nameplate (Dell's per-supply PoE table
was not read, so real budgets are probably lower). The model is the steady
state: a bundle takes a while to warm. Every cable is assumed to be in the same
ambient, and edge cables run cooler than the core figure shown.
