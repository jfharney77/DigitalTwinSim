# DCI-232 PowerSwitch S5232F-ON as the spine for a row of S5248F-ON leaf pairs: its 32 ports of 100 GbE hold 16 leaves on two spines or 32 on four at the same 3:1, losing one spine halves a leaf's uplink with two spines and takes a quarter with four, and Dell's two pages give 4.8 and 2.4 billion packets a second for the same switch

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-12

## Summary

A new twin, `DellPowerSwitchS5232F`, for the **Dell PowerSwitch
S5232F-ON**, a 1RU 100 GbE switch that Dell sells as part of its S-series
25/100 GbE family and that is commonly the spine above S5248F-ON leaves.
The repo models a leaf pair (`DellPowerSwitchS5448F`, 400 GbE uplinks), a
half-width leaf (DCI-142, Approved), an AI fabric (`DellPowerSwitchSN6000`)
and a 51.2 Tb/s switch (`DellPowerSwitchZ9964F`), but no 100 GbE spine and
no twin whose subject is **how many leaves a spine's port count allows,
and what losing a spine costs**.

**The one idea: a spine's port count is the size of the fabric, and the
number of spines is how much of it survives one failure.** Every leaf
spreads its four 100 GbE uplinks evenly over the spines. With two spines,
each spine gives every leaf two ports, so 32 ports hold 16 leaves (8 VLT
pairs, 768 server ports at 25 GbE); with four spines, one port per leaf,
32 leaves (16 pairs, 1,536 server ports). The leaf's ratio is the same
3:1 either way (48 × 25 = 1,200 Gb/s down, 4 × 100 = 400 Gb/s up). What
changes is one failure: with two spines a leaf drops to 200 Gb/s up
(6:1), with four to 300 Gb/s (4:1).

| Spines | Links per leaf per spine | Leaves (VLT pairs) | 25 GbE server ports | Leaf ratio | Ratio with one spine down | Spine power, typical |
|---|---|---|---|---|---|---|
| 2 | 2 | 16 (8) | 768 | 3:1 | 6:1 | 720 W |
| 4 | 1 | 32 (16) | 1,536 | 3:1 | 4:1 | 1,440 W |

(Computed from the spec-sheet port counts and 360 W typical per S5232F-ON;
the leaf design, all four QSFP28 ports as uplinks and the two QSFP28-DD
ports as the VLT interconnect, is the twin's illustration.)

**What Dell publishes, and where its pages disagree.** dell.com's S-series
page (read 2026-12-12, stored copy of 2026-12-04) lists the S5232F-ON as
1RU with fixed ports and **4.8 Bpps**, 100 to 240 VAC, 0 to 45 °C and 5 to
90 % humidity. Dell's S5200-ON spec sheet (delltechnologies.com, read
2026-12-12) gives **32 × QSFP28 and 2 × SFP+**, **3.2 Tbps** switching
capacity, **2.4 Bpps** throughput, a **32 MB** packet buffer, **877 ns**
latency, **360 W typical and 635 W maximum**, two AC supplies, four fan
modules, and both airflow directions. The two packet rates differ by
exactly two. The arithmetic the twin shows: 3.2 Tb/s of 64-byte frames
(84 bytes on the wire with preamble and gap) is 4.76 billion frames a
second, which is dell.com's 4.8 Bpps; 2.4 Bpps at 3.2 Tb/s is line rate
only for frames of about 147 bytes or more. The twin carries both figures
with their sources and does not pick one.

**The buffer, briefly.** 32 MB is shared by all ports. If a dynamic
threshold lets one congested queue hold half the free buffer (the factor
is an **estimate**; Dell's sheet gives only the total), four 100 GbE
senders into one 100 GbE port fill that half in about 0.43 ms, and the
whole 32 MB in about 0.85 ms. The twin shows this as one card: how long an
incast burst can last before the spine drops, not as a congestion model
(that is `DellPowerSwitchSN6000`'s subject).

## Motivation

- Required by the catalog's rule of one real Dell product per batch; the
  S5232F-ON is on dell.com today and in neither branch (no `S5232` in any
  file on `add-ai-factory-twins` or `main`; `DellDataLakehouse` names
  S5248F-ON leaves under Z9432F-ON spines as prose only).
- It completes a gap in the network family: leaves, AI fabrics and a
  51.2 Tb/s box exist, but no twin shows the 2-versus-4-spine choice that
  every leaf-spine design starts with.
- The packet-rate conflict is a good lesson in reading spec sheets: both
  numbers are defensible, and the twin shows why.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerSwitchS5448F/`: a VLT leaf pair (48 × 100 GbE, 8 × 400 GbE);
  the nearest template.
- `DellPowerSwitchSN6000/`: leaf/spine AI fabric proving losslessness.
- `DellPowerSwitchZ9964F/`: two tiers instead of three.
- `components.json` lists `DellPowerSwitchS5212F` (DCI-142) with no
  tracked directory yet; it is a half-width leaf, not a spine.
- No S5232F-ON or S5248F-ON model anywhere.

## Proposed design

- `python3 scripts/new_twin.py DellPowerSwitchS5232F --template
  DellPowerSwitchS5448F`, family `network`, trace endpoint `GET /api/row`.
- **Trace (about 10 steps):** rack the two spines → cable 8 leaf pairs
  (2 links per leaf per spine) → BGP sessions up → traffic at 3:1 → spine B
  reloads for an upgrade (every leaf at 6:1, no server loses a path) →
  spine B back → a third and fourth spine added, every leaf re-cabled to
  one link per spine → 16 more leaves join (32) → spine C fails (4:1) →
  repaired.
- **Counters:** `leaves`, `serverPorts`, `spinePortsUsed` of 32 per spine,
  `leafUplinkGbps`, `leafRatio` as a string (3:1), `pathsPerServer`
  (never 0, the hero invariant), `spineWatts` (typical, from the sheet).
- **`backend/app/fabric.py`** (pure): `max_leaves(spines, uplinks_per_leaf,
  ports_per_spine)`, `ratio(down_gbps, up_gbps)`, `ratio_after_loss(...)`,
  the table above as a test; `incast_ms(buffer_mb, share, senders,
  port_gbps)`.
- **`sources.json`:** the dell.com S-series page and the S5200-ON spec
  sheet, each with what was read; `status_watch.json` gets no entry
  (shipping product).
- Anatomy: a 1RU front with 32 QSFP28 cages and 2 SFP+, the rear with two
  supplies and four fan modules (region positions as a stylised mental
  model, like the other switch twins).

## Implementation steps

1. Re-read the S5200-ON spec sheet in full (not only the table) and the
   S5232F-ON installation guide for port groups, breakout rules and
   airflow SKUs; record anything that changes the table.
2. Scaffold the twin, write `fabric.py` with the two-row table and the
   incast card pinned, and the invariant tests: `pathsPerServer >= 1` on
   every step, `spinePortsUsed <= 32`, `leaves * links_per_leaf_per_spine
   == spinePortsUsed`.
3. Write the trace, tour (signature step `the-ports-size-the-fabric`) and
   leveled copy; the 4.8 versus 2.4 Bpps note in the catalog page.
4. Register ports, components and budgets; run the smoke and contrast
   checks.

## Acceptance criteria

- `max_leaves(2, 4, 32) == 16`, `max_leaves(4, 4, 32) == 32`; the ratio
  after one spine loss is 6:1 and 4:1.
- No step has a server with zero paths.
- Every Dell figure in the trace or catalog page names its source page,
  and the two packet rates appear together with the 64-byte arithmetic.
- The buffer-share factor is labelled an estimate wherever it appears.

## Effort estimate with reasoning

L (1 to 2 days): a new twin from a close template (S5448F), a small pure
fabric module, a 10-step trace with tour and anatomy, and the reading of
two Dell documents.

## Risks

- The S5232F-ON is an older generation than the S5448F-ON; check dell.com
  again for availability before building, and if it has gone, record that
  in `status_watch.json` rather than dropping the twin.
- The leaf design (S5248F-ON, all four QSFP28 as uplinks) is the twin's;
  Dell also sells the S5232F-ON as a leaf with breakouts. Say so on the
  catalog page.
- Do not model ECMP hashing or congestion; DCI-106 and DCI-109 do that in
  PhysicsFabric.

## Status history

- 2026-12-12: Proposed (00:00 ET slot). dell.com's S-series 25/100 GbE
  page (stored copy of 2026-12-04, read 2026-12-12) and Dell's S5200-ON
  spec sheet on delltechnologies.com read; the fabric table and incast
  times are computed from those figures and the twin's own leaf design,
  and the buffer-share factor is an estimate.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
