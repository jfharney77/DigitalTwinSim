# DCI-262 PowerSwitch S3248T-ON twin: the 1GbE management switch that keeps every iDRAC reachable when the data fabric is down, where Dell's own figures add up exactly (48 × 1 + 4 × 10 + 2 × 100 Gb/s = 288 Gb/s, twice that is the 576 Gb/s fabric), so ports run out long before bandwidth does, and one 550 W supply carries the 212 W maximum at 39 % load

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

Every server twin in the repo has an iDRAC, and `DellIDRAC` explains its
out-of-band links, but no twin models the network those links plug into.
Dell's current catalog sells the **PowerSwitch S3248T-ON** for exactly
that job; Dell's own blog presents it as the switch for out-of-band
management traffic in GenAI fabrics. The S3248T-ON is named nowhere on
either branch or in this catalog (searched: `S3248`, "out-of-band switch",
"management switch").

The twin's one idea: **the management network is sized by ports and by
survival, not by bandwidth.** Dell's published figures say:

| Figure (dell.com) | Value |
|---|---|
| Copper ports | 48 × RJ45 10M/100M/1G, line rate |
| Fibre ports | 4 × 10G SFP+ |
| Uplinks | 2 × 100GbE QSFP28, rear |
| Switch fabric (full duplex) | 576 Gb/s |
| Forwarding rate | 800 Mpps |
| Power, maximum | 212 W |
| Supplies | 550 W AC hot-swappable, two, IO-to-PSU or PSU-to-IO airflow, "80% or better in all operating modes" |
| Input | 100 to 240 V AC, 50/60 Hz |
| Operating temperature | 0 to 45 °C |
| Size, weight | 1U (43.5 × 434 × 400 mm), 6.99 kg |
| Network OS | Enterprise SONiC Distribution by Dell Technologies, or SmartFabric OS10 |

Arithmetic the twin pins from those figures alone:

- Port sum: 48 × 1 + 4 × 10 + 2 × 100 = **288 Gb/s** one way; full duplex
  is **576 Gb/s**, Dell's fabric figure exactly. Every port can run at line
  rate at once.
- Worst-case packet rate at 64-byte frames (84 bytes on the wire with
  preamble and gap): 288 × 10⁹ / (84 × 8) = **428.6 Mpps**, under Dell's
  800 Mpps.
- Downlink to uplink: 48 Gb/s of 1G copper against 200 Gb/s of 100G
  uplink, so the copper side is **under**subscribed about 4 to 1. No
  plausible amount of iDRAC traffic fills it.
- Power: one 550 W supply carries the 212 W maximum at **38.5 %** of its
  rating, at any input voltage in the 100 to 240 V range Dell lists, so
  1+1 holds everywhere (contrast DCI-252, where at 120 V no R860 supply
  can carry the box alone).

So the binding constraint is the **port count**: how many management
endpoints a row has. The twin makes that an input, with an illustrative
default (estimates, user-adjustable, not Dell figures):

| Per rack (illustrative) | Count |
|---|---|
| Servers, one iDRAC port each | 8 |
| Second BMC port per server (a DPU or a shared-LOM fallback), off by default | 0 |
| Data-fabric switches, one management port each | 2 |
| Rack PDUs with a network card | 2 |
| Rack controller or CDU | 1 |
| Total | 13 |

At 13 per rack, one S3248T-ON serves 3 racks (39 of 48) with 9 spare; with
a second BMC port per server it is 21 per rack and 2 racks (42 of 48).

## Sources (read for this item)

- dell.com, PowerSwitch S3248T-ON product page (en-us
  `shop/ipovw/networking-s3248t-on`, stored copy retrieved 2026-12-03,
  read 2026-12-13): every figure in the first table.
- Dell blog, "Dell PowerSwitch S3248T-ON: The Future of Out-of-Band
  Management" (stored copy retrieved 2026-12-05): the out-of-band role in
  GenAI fabrics, IO-to-PSU or PSU-to-IO airflow, dual hot-swappable
  supplies described as 80 PLUS Platinum, Enterprise SONiC 4.4.

Not found on the pages read, and marked to confirm: buffer size, MAC
table size, fan count, typical power, stacking. The product page gives
**349.06 BTU/hr** as maximum thermal output, which is about 102 W, not the
212 W maximum power on the same page (212 W is about 723 BTU/hr); the twin
shows both and flags the mismatch rather than choosing. The page says
"80% or better" efficiency while the blog says Platinum; the twin quotes
each with its source.

## Motivation

- Every hardware twin's failure story ends with "iDRAC still answers".
  That is only true if the management network survives what took the data
  fabric down; this twin is the piece that makes the claim checkable.
- It is the first 1GbE switch in the repo whose lesson is not PoE
  (`DellPowerSwitchE3200`) or bandwidth (`DellPowerSwitchZ9964F`,
  `SN6600`): it is a counting and survival problem, which suits novices.
- The fabric arithmetic is a rare case where Dell's own numbers close
  exactly; the twin can pin it as a test.

## Current state

- `DellPowerSwitchE3200/backend/app/engine.py`: the closest template, a
  boot-sequence engine (AC in, ONIE, NOS, ASIC programmed) with
  `BootState` and `cycle_cost` dwell.
- `DellIDRAC/backend/app/engine.py`: describes iDRAC's out-of-band links
  (dedicated port, shared LOM via NC-SI) that would plug into this switch.
- `DellPowerRack/backend/app/anatomy.py`: draws an `irc` management region
  per rack and a site network, but no management switch.
- `scripts/new_twin.py` scaffolds a twin from a template.

## Proposed design

Twin `DellPowerSwitchS3248T` from `--template DellPowerSwitchE3200`.

- `backend/app/budget.py` (pure):
  - `PORTS = {"rj45_1g": 48, "sfp_10g": 4, "qsfp28_100g": 2}` and
    `FABRIC_GBPS = 576`, `FORWARD_MPPS = 800`, `MAX_W = 212`,
    `PSU_W = 550`, each with a `source` string.
  - `port_sum_gbps()` returns 288; `min_frame_mpps()` returns 428.6;
    `oversubscription()` returns 0.24 (48 / 200).
  - `endpoints(rack: RackMgmt) -> int` and `racks_per_switch(rack)` for the
    illustrative table, with the second-BMC toggle.
  - `psu_load(n_supplies)` returns 0.385 for one supply.
- `backend/app/engine.py`: a nine-step trace, "the night the fabric goes
  dark": AC on one cord (ONIE or NOS boot, as the E3200 twin does), second
  supply joins, the 39 iDRAC and device ports link up rack by rack, both
  100G uplinks come up to the site management core, a data-fabric leaf
  reboots (its own management port drops and returns, every iDRAC stays
  reachable), one supply is pulled (212 W on 550 W), a copper port fails
  and its endpoint is re-patched to a spare, steady.
- Counters: `endpointsReachable`, `portsFree`, `supplyLoadPct`,
  `fabricDown` (bool), `uplinksUp`.
- Anatomy: front 48 RJ45 in two rows, 4 SFP+, management and console
  ports; rear 2 QSFP28 and two supplies, from Dell's photos.

## Implementation steps

1. Re-read the dell.com page and look for the S3248T-ON spec sheet and
   installation guide for typical power, fan count, buffer and the
   BTU/hr figure; record each with its source.
2. `scripts/new_twin.py DellPowerSwitchS3248T --template DellPowerSwitchE3200`.
3. Write `budget.py` with tests pinning 288 / 576, 428.6 < 800, 0.385,
   and the 13-per-rack and 21-per-rack examples (3 and 2 racks).
4. Write the trace with the invariants: `endpointsReachable` never drops
   while `fabricDown` is true; `supplyLoadPct` ≤ 100 at every step;
   `portsFree` = 48 − used.
5. Anatomy, catalog entry, tour and leveled prose; register the twin.

## Acceptance criteria

- `budget.py` reproduces 288 Gb/s, 576 Gb/s, 428.6 Mpps and 38.5 % from
  the constants, and every constant carries a dell.com source.
- The thermal-output mismatch is shown in the catalog stats, not silently
  resolved.
- The trace's fabric-down step keeps every iDRAC reachable; the supply
  pull keeps the switch up.
- Backend tests, golden and frontend build pass.

## Effort estimate with reasoning

L (1 to 2 days): a new twin from a close template (the E3200 boot story
carries over), a small budget module, a new anatomy drawing and leveled
prose. The research step is short because the main page already gives the
key figures.

## Risks

- The per-rack endpoint table is illustrative; the twin must say so and
  keep it an input.
- Dell's page and blog disagree on efficiency wording, and the BTU/hr
  figure disagrees with the watts; both are shown with sources.
- Some deployments put the 100G uplinks to use as a data path; the twin
  keeps to the out-of-band role Dell's blog describes.

## Status history

- 2026-12-13: Proposed (00:00 ET slot). Figures read on dell.com (product
  page and Dell blog, stored copies retrieved 2026-12-03 and 2026-12-05).
  Not modelled on `main` or `add-ai-factory-twins` (`5f368ec`).
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
