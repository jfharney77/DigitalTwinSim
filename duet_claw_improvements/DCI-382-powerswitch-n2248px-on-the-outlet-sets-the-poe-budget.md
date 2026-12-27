# DCI-382 Dell PowerSwitch N2248PX-ON twin: the wall outlet sets the PoE budget. One 1,600 W supply gives 1,274 W of PoE on a 200 to 240 V circuit but only 624 W on 100 to 120 V, two supplies reach the full 2,160 W only on the high line (1,479 W on the low line), so a closet on 120 V can reserve 60 W for just 10 of the 24 Type-3 ports on one supply, and losing a supply drops which ports by priority

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-17

## Summary

A 1U campus access switch with 48 multigigabit ports, half of them
802.3at (30 W) and half 802.3bt Type 3 (60 W), whose PoE budget is not
one number: Dell's installation guide gives it per supply count, per AC
line voltage and per external power shelf. The twin's one idea is that
**the outlet in the wiring closet decides how many cameras and access
points the switch can power**, and that a supply failure is a choice of
which ports go dark.

No twin or catalog item models the N2200-ON series. The repo's PoE
switch is `DellPowerSwitchE3200` (boot sequence; DCI-163 cable heat,
DCI-338 Wi-Fi 7 uplink speed), whose budget does not depend on line
voltage or supply count. This twin is that missing dimension.

## Product facts (Dell sources, read 2026-12-17)

- **dell.com (Canada) product page**, "Dell EMC PowerSwitch N2248PX-ON",
  read live 2026-12-17: featured at **CAD $7,959.00** with Add to Cart
  ("Purpose-built industry's first 24 and 48 port Multi-Gig and
  Multi-Gig 60W PoE switches"). The Australian and US pages returned no
  product content when read.
- **Dell N2200-ON spec sheet** (i.dell.com): N2248PX-ON has 24 ports
  10M/100M/1G/2.5G at 802.3at up to 30 W and 24 at 802.3bt Type-3 up to
  60 W, 4 × 25G SFP28, 2 × 40G QSFP+ stacking; ships with a 1600 W AC
  supply; max power draw **2,486 W**; 600 Gb/s switching, 833 Mpps;
  airflow I/O to PSU only on PX models; up to 12 units per stack.
- **Dell N2200-ON Warnings and Specifications** (dl.dell.com): total PoE
  budget N2248PX-ON **2,160 W**; maximum power without PoE **326 W**;
  thermal output without PoE 170 W; 0 to 45 °C, derate 1 °C per 125 m
  above 950 m; three fan modules; MPS-1S / MPS-3S external power shelf.
- **Dell N2200-ON Installation Guide**, "PoE Budget Specifications"
  (stored copy of the PDF on dl.dell.com, retrieved 2026-10-16; the
  dell.com HTML version of the guide lists the section): N2248PX-ON PoE
  budget **1,274 W** (one internal PSU, high line), **2,160 W** (two,
  high line), **624 W** (one, low line), **1,479 W** (two, low line);
  low line with the shelf: 2,096 W (two internal plus one MPS-1S PSU),
  2,160 W (one internal plus three MPS-3S, or two plus two). PSU output
  table: DPS-1600 gives 950 W on low line and 1,600 W on high line;
  DPS-1050 950 / 1,050 W; DPS-550 550 / 550 W. The guide states sharing
  derating factors of 0.9 (two internal) and 0.85 (with the shelf), and
  that the budget falls if one MPS-3S feeds more than one switch.
- **To confirm:** OS6's PoE allocation modes (class-based versus
  LLDP-negotiated) and port priority (critical / high / low) for the
  N2200 in the OS6 CLI guide; the US list price.

## Worked model (Dell's numbers, and where they come from)

The single-supply rows are the supply's output less the switch's own
326 W: 1,600 − 326 = **1,274 W**, 950 − 326 = **624 W**. The two-supply
high-line row is capped by the ports' own sum, 24 × 30 + 24 × 60 =
2,160 W, since 2 × 1,600 × 0.9 − 326 = 2,554 W. The two-supply low-line
row, 1,479 W, equals 2 × 950 × **0.95** − 326, not the guide's stated
0.9 (which gives 1,384 W): the twin pins Dell's 1,479 W and records the
factor that reproduces it as the twin's reading, to be re-read.

What the budget buys, reserving by class (30 W at the switch for a
Type 2 port, 60 W for Type 3):

| Feed | Budget | Type-3 ports at 60 W (alone) | Type-2 ports at 30 W (alone) | Both halves full (2,160 W) |
|---|---|---|---|---|
| 1 PSU, 120 V | 624 W | 10 of 24 | 20 of 24 | no |
| 2 PSU, 120 V | 1,479 W | 24 | 24 | no: 681 W short |
| 1 PSU, 240 V | 1,274 W | 21 | 24 | no: 886 W short |
| 2 PSU, 240 V | 2,160 W | 24 | 24 | yes |

Reserving by LLDP-negotiated draw instead (for example a Wi-Fi 7 access
point that asks for about 40 W on a Type-3 port, an estimate) fits 15
such access points on 624 W instead of 10.

The failure case: on 240 V with two supplies and every port loaded
(2,160 W), losing one supply leaves 1,274 W, so 886 W of devices must
shed. The twin sheds by priority, then by highest port number within a
priority (the common default, to confirm for OS6).

## Motivation

Campus closets are often on 120 V circuits, and the difference between
624 W and 2,160 W on the same switch is a site-survey question most
people only meet when cameras stay dark. The repo models data-hall power
in depth and has one PoE switch; it has nothing on how the feed shapes
the edge.

## Current state

- No `DellPowerSwitchN2200` directory on either branch; no catalog item
  names the N2200 series. `DellPowerSwitchE3200` is the template (a
  PoE edge switch with `poe-system`, two PSUs and three fans in its
  anatomy).
- `twinkit` has no PoE helper; DCI-163's spec proposes cable-loss maths
  for the E3200, which this twin can reuse for the cable term later.

## Proposed design

- `new_twin.py DellPowerSwitchN2200 --template DellPowerSwitchE3200`
  (next free port pair).
- `backend/app/budget.py` (pure): `BUDGET_W` keyed by (supplies, line,
  shelf) holding Dell's table verbatim; `explain(supplies, line)` giving
  the arithmetic above; `allocate(ports, budget, mode)` for class and
  LLDP modes returning powered ports, reserved and drawn watts;
  `shed(ports, new_budget)` returning the ports turned off in order.
- Trace: a closet on 120 V with one supply, 18 cameras and 14 access
  points plugged in (10 Type-3 ports power, the rest wait), a second
  supply added (all power), the circuit moved to 240 V, then a supply
  pulled under full load (886 W shed, by priority).
- Anatomy: port block split 24 / 24 by PoE type, two PSU bays, the
  MPS connector, three fans; a per-port glyph lit by power state.
- Counters: `poeBudgetW`, `poeReservedW`, `poeDrawnW`, `portsPowered`,
  `portsDenied`, `lineVoltage`, `suppliesInstalled`.

## Implementation steps

1. Re-read the installation guide's PoE Budget section from the live
   dell.com manual and the OS6 CLI guide's PoE commands; settle the
   0.9 / 0.95 question and the shed order.
2. Scaffold the twin; write `budget.py` with tests pinning 1,274 /
   2,160 / 624 / 1,479 / 2,096 W, 326 W, 2,486 W max draw, and the
   table above (10, 20, 21 ports).
3. Write the trace and anatomy; check `poeDrawnW + 326 ≤ supply output`
   on every step and `portsPowered` monotonic except at the shed step.
4. Catalog page (PSUs, MPS shelf, optics) and one use case (a school
   wing on 120 V).

## Acceptance criteria

- Dell's budget table is served verbatim and every derived row says
  which arithmetic produced it.
- No step's reserved PoE exceeds that step's budget.
- The shed step turns off exactly the lowest-priority ports needed to
  fit 1,274 W, and the test fails if the order changes.
- The page shows the dell.com price with its date and currency.

## Effort estimate

L (1 to 2 days): a new twin from the template, a small pure budget
module with Dell's table, a five-act trace and its anatomy.

## Risks

- The low-line two-supply row does not match the guide's stated factor;
  the twin pins Dell's number and labels the reading.
- OS6 shed order and allocation defaults are not yet read; until then
  the trace labels them as the twin's assumption.
- The 40 W access point is an estimate, used only for the LLDP contrast.

## Status history

- 2026-12-17: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Product page read live on dell.com (Canada); spec sheet and
  specification PDF read from Dell's document hosts; PoE budget rows
  from Dell's installation guide (stored copy, 2026-10-16).
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
