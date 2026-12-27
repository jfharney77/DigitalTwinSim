# DCI-387 Dell PowerSwitch Z9432F-ON twin: in 1U, the air's direction decides which optics fit. Dell allows 15 W in all 32 QSFP56-DD ports and four 20 W ports only with I/O-to-PSU airflow (reverse airflow takes no high-power optics), so the plugged optics alone can reach 480 to 500 W of a 1,404 W maximum; and 5.2 Bpps over 32 × 400 GbE holds line rate only from about 288-byte frames up (estimate)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-17

## Summary

The repo names the Z9432F-ON only in prose: `DellDataLakehouse`'s
anatomy says its S5248F-ON leaves sit under Z9432F-ON spines, and
DCI-232 repeats that. No twin models it. It is Dell's current 1U 400 GbE
spine: dell.com's Z-series page (Canada, stored copy of 2026-11-17)
lists it beside the Z9664F-ON and Z9864F-ON with Contact Sales, and the
US product page (stored copy of 2026-10-15) gives "1RU Fixed ports",
"Up to 5.2 Bpps", 100 to 240 VAC and 0 to 45 °C. The older 1U
Z9332F-ON is not on that page, so this item models the Z9432F-ON only.

Facts from Dell's specification sheet (read 2026-12-17):

- 32 × 400 GbE QSFP56-DD plus 2 × 10 GbE SFP+; breakout to up to 128 ×
  100 GbE or 144 × 10/25/50 GbE.
- 12.8 Tbps half duplex, non-blocking; 5.2 Bpps; sub-850 ns latency;
  132 MB packet buffer.
- Intel C3758 (8 cores, 2.2 GHz), 32 GB DDR4 ECC.
- 1404 W maximum, 900 W typical; two hot-swap supplies, 1+1; "the
  100-127V lowline solution is non-redundant"; supply wattage not
  stated.
- Seven hot-swap fans, 6+1; airflow I/O to PSU or PSU to I/O.
- "Up to four ports of 20W optics when airflow is in the IO/PSU
  direction", "Up to 15W optics in all QSFP56-DD ports".
- 1RU, 43 × 438 × 550 mm, 9.98 kg; 0 to 45 °C.

Dell's installation guide (stored copy of 2026-09-29) adds: "Reverse
airflow switches do not support high-power cables or optics" and "400
GbE transceivers and active cables may exceed the supported threshold".

## The one idea

**In a 1U spine the optics are a power budget, and the fans' direction
sets it.** Thirty-two ports at Dell's 15 W ceiling are 480 W; with the
four 20 W ports that normal airflow allows, 500 W. That is about a third
of the 1,404 W maximum, in a box 43 mm tall, and the air that cools the
optics has either just entered (I/O-to-PSU: optics at the intake) or has
already crossed the ASIC and supplies (PSU-to-I/O: optics at the
exhaust). The twin makes the choice of airflow visible as a choice of
which optics may go where.

## The model

Port power check, per port `p` with an optic of class `w_p` watts (the
class read from Dell's optics specification sheet in step 1, never
assumed):

- every port: `w_p ≤ 15 W`, except
- normal airflow: up to four ports may hold `15 < w_p ≤ 20 W`;
- reverse airflow: no "high-power" optic. Dell does not state the
  reverse-airflow threshold numerically in either document read; the
  twin treats it as an open constant, shown as "Dell: no high-power
  optics" until step 1 finds the number.

Optics total: `P_opt = Σ w_p`. Ceiling cases: 32 × 15 = **480 W**;
4 × 20 + 28 × 15 = **500 W**.

What the rest of the box draws: if Dell's 1,404 W maximum assumes every
port at its ceiling (an inference the sheet does not state), the chassis
without optics peaks near 1,404 − 480 = **about 924 W**. The twin shows
this as an estimate with that assumption printed beside it.

Forwarding: reading 5.2 Bpps as packets in one direction across all 32
ports gives 162.5 Mpps per port. A 400 GbE port carries
`400 × 10⁹ / ((L + 20) × 8)` frames a second for frames of `L` bytes
(20 bytes of preamble and inter-frame gap), so the port is at line rate
only when `L + 20 ≥ 307.7`, that is **frames of about 288 bytes and up**
(estimate). At 64-byte frames line rate would need 595 Mpps a port, 19.0
Bpps for the box. If Dell counts both directions, the floor moves to
about 595 bytes; step 1 checks Dell's or Tolly's test report for which.

Supplies: on 200 to 240 V the two supplies are 1+1; on 100 to 127 V the
switch runs non-redundant, so pulling a supply in a low-line closet is a
power-off. The twin carries both and says which the trace uses.

Fans: 6+1, so one fan can fail at full load; a second failure is the
twin's thermal-fault step.

## Motivation

The repo's network twins prove losslessness (SN6000), radix (Z9964F),
campus boot (E3200), PoE budgets (DCI-382) and upgrade timing (S5448F).
None shows the constraint every 400 GbE spine buyer meets first: which
optics the box will accept, and that the choice of hot- or cold-aisle
orientation, made once at installation, decides it. The DellDataLakehouse
twin already names this switch, so a twin closes that reference.

## Current state

- Not modeled on `main` (`651374e`) or `add-ai-factory-twins`
  (`5f368ec`); named only in `DellDataLakehouse/backend/app/anatomy.py`
  and DCI-232's spec.
- Sibling scaffolds: `DellPowerSwitchS5448F` (also a 1U Dell switch with
  an optics-power note in its catalog prose), `DellPowerSwitchZ9964F`
  and `DellPowerSwitchE3200`, each with `models`, `anatomy`, `engine`,
  `catalog`, `usecases`, `leveling`, `tour` and the matching frontend.

## Proposed design

New twin `DellPowerSwitchZ9432F` from the S5448F scaffold:

- `engine.py`: phases `off → standby → boot → optics → links → traffic →
  fanfault → psufault → steady`. Each state carries `portOptics` (32
  entries: class, watts, allowed flag), `opticsWatts`, `chassisWatts`
  (estimate), `airflow` (`io-to-psu` or `psu-to-io`), `fansOk` (of 7),
  `psusOk` (of 2), `lineVoltage`, `rejectedOptics`, and the forwarding
  arithmetic (`ppsPerPort`, `lineRateFloorBytes`).
- Hero counters, computed from the ledger: `opticsOverBudget` (exists to
  be 0 in the trace's normal-airflow build) and the same function on the
  reverse-airflow build of the same port map, which is not 0 once a
  20 W optic is plugged.
- `anatomy.py`: front panel of 32 cages in two rows, the 2 SFP+ ports,
  seven fan modules and two supplies, with the airflow arrow drawn from
  the build's direction.
- Frontend `PortView`: each cage tinted by its optic's watts against its
  allowed ceiling; the four 20 W slots outlined on normal airflow.

## Implementation steps

1. Re-read Dell's Z9432F-ON specification sheet and installation guide
   live, then look for Dell's "PowerSwitch with High-Power Optics" guide
   (named in the installation guide) for the reverse-airflow threshold
   and which four ports may take 20 W, and for each 400 GbE optic's
   class on Dell's optics sheet. Read the Tolly 2021 Z9332F/Z9432F
   report for how 5.2 Bpps is counted. Record each in `sources.json`.
2. `new_twin.py DellPowerSwitchZ9432F` from the S5448F scaffold; engine
   with tests pinning 480 W, 500 W, 162.5 Mpps, the 288-byte floor (or
   the corrected one), 6+1 fans and the low-line non-redundant rule.
3. Anatomy, catalog (Z9432F-ON, its S5248F-ON leaves), use cases (spine
   for the lakehouse's leaves), tour, leveling.
4. Frontend `PortView` and counters; register in the landing page.

## Acceptance criteria

- Every number on the page is Dell's (cited) or labelled estimate; the
  924 W chassis figure carries its assumption.
- The port check rejects a fifth 20 W optic on normal airflow and every
  high-power optic on reverse airflow, with a test for each.
- The low-line build's supply fault powers the switch off; the high-line
  build's does not.

## Effort estimate

L (1 to 2 days): a new twin from an existing switch scaffold, with one
research pass for the optics guide and the pps convention.

## Risks

- Dell does not publish the reverse-airflow threshold in the two
  documents read; if the optics guide does not either, the twin keeps it
  as Dell's words, not a number.
- Which four ports take 20 W may be specific; until read, the twin lets
  any four and says so.

## Status history

- 2026-12-17: Proposed (catalog run, 04:00 ET slot, started from the
  channel). dell.com Canada Z-series page (stored copy 2026-11-17) and US
  Z9432F-ON page (stored copy 2026-10-15) read; specification sheet read
  2026-12-17; installation guide configurations page (stored copy
  2026-09-29). Arithmetic by hand.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
