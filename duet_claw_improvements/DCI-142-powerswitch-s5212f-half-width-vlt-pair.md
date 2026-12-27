# DCI-142 PowerSwitch S5212F-ON twin: a half-width 25GbE switch with as much uplink as downlink, two of them in one rack unit as a VLT pair, and the third of the uplink the pair spends to stay up

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

A new twin, `DellPowerSwitchS5212F/`, for the **Dell PowerSwitch
S5212F-ON**: the smallest switch in Dell's S5200-ON 25/100GbE family, a
half-width 1U box with 12 SFP28 ports at 25 GbE and 3 QSFP28 ports at
100 GbE. It is the top-of-rack switch for a small room: a branch, a
two-node edge cluster, a lab.

The one idea: **a small switch can be non-blocking.** 12 × 25 = 300 Gb/s
of server ports against 3 × 100 = 300 Gb/s of uplink is 1:1, so on paper
nothing in the box is oversubscribed. The second idea is what redundancy
costs: two half-width switches share one rack unit in a tandem tray and
run as a VLT pair, so every server has a port on each, and the link that
ties the pair together comes out of the uplinks.

| Build | Down (Gb/s) | Up (Gb/s) | Oversubscription |
|---|---|---|---|
| One switch, all three 100G ports up | 300 | 300 | 1:1 |
| VLT pair, one 100G port per switch to the pair link | 300 per switch | 200 per switch | 1.5:1 |
| VLT pair with one switch failed | 300 (one port per server) | 200 | 1.5:1, and every server at half its bandwidth |
| VLT pair, two 100G ports per switch to the pair link | 300 per switch | 100 per switch | 3:1 |

How many 100G ports the pair link takes is a design choice (an estimate
the twin exposes as a control), not a Dell figure.

## Product facts (confirmed 2026-12-09)

From Dell's US product page (`dell.com/en-us/shop/ipovw/networking-s5212f-on`,
read 2026-12-09): "PowerSwitch S5212F-ON", "High-performance, open
networking 25GbE top-of-rack switch", "1RU, half-width fixed ports",
880 Mpps, 100–240 VAC, 0 °C to 45 °C, 5–90 % RH non-condensing, full L2/L3,
"Open Networking". The page lists no price, port count or power figures.

From Dell's PowerSwitch S5200-ON Series spec sheet (delltechnologies.com
asset, read 2026-12-09; the sheet shows no date or version): S5212F-ON
12 × SFP28 and 3 × QSFP28; switching capacity 1.08 Tbps; 440 Mpps; latency
906 ns; 32 MB packet buffer; typical 140 W, maximum 304 W; two AC or two
DC supplies, with "fixed power supply and fans on S5212F-ON"; airflow
either I/O-to-PSU or PSU-to-I/O; 20.9 × 49.0 × 4.1 cm, 4.5 kg; "will
utilize a tandem tray for mounting".

Two figures disagree and the twin must say so rather than pick one:

- **Packet rate:** the product page says 880 Mpps, the spec sheet 440
  Mpps. A factor of two usually means one counts both directions; neither
  source says which.
- **Switching capacity:** the sheet's 1.08 Tbps is not the 1.2 Tbps that
  600 Gb/s of ports would give counted both ways. The twin shows the port
  arithmetic and quotes Dell's figure beside it, labelled.

## Motivation

- The repo models large fabrics (`DellPowerSwitchZ9964F`,
  `DellPowerSwitchSN6000`, `PhysicsFabric`) and a campus switch
  (`DellPowerSwitchE3200`), and `DellPowerSwitchS5448F`, but no small
  25GbE top-of-rack switch, which is the one most customers buy first.
  `S5212` appears nowhere on either branch or in the catalog.
- It teaches three things the big fabric twins cannot: oversubscription
  as a ratio a reader can compute from the faceplate, redundancy that
  spends bandwidth, and a box whose fans and supplies are **fixed**, so a
  fan fault replaces the whole switch (the VLT pair is what keeps the
  room up while that happens).

## Current state

- No twin, catalog option or anatomy region names the S5212F-ON. Sibling
  structure to copy: `DellPowerSwitchE3200/` (boot-to-forwarding trace,
  `ChassisView.tsx`) and `DellPowerSwitchS5448F/`.
- `twinkit` provides the shared engine helpers, tour, levels and
  `golden.py`; `future_enhancements/50-a-generator-for-new-twins.md`
  describes the scaffold.

## Proposed design

- **Engine** (`backend/app/engine.py`, pure): phases `off → power → nos →
  ports → vlt → serve → burst → fail → serve-degraded → replace → steady`.
  Fields per step: `ports_up_25`, `ports_up_100`, `down_gbps`,
  `up_gbps`, `oversubscription`, `vlt_link_ports`, `servers_dual_homed`,
  `servers_single_homed`, `switch_watts` (between typical 140 and max 304,
  illustrative per load), `buffer_used_mb`, `burst_absorb_ms`.
- **Pure helpers, pinned by tests:**
  - `oversubscription(down, up)` = down / up.
  - `uplink_after_vlt(link_ports)` = (3 − link_ports) × 100.
  - `burst_absorb_ms(senders, port_gbps, buffer_mb)` = buffer × 8 /
    ((senders − 1) × port_gbps) in ms, the time an incast of `senders`
    full-rate ports into one port fills the buffer if the whole 32 MB
    were available to that port. 11 senders at 25 Gb/s into one: 32 MB ×
    8 / 250 Gb/s ≈ 1.02 ms. The shared-buffer assumption is labelled an
    upper bound.
- **The fail step:** one switch of the pair loses a fan; because fans are
  fixed, the remedy is a whole-switch swap. Every dual-homed server stays
  up on its other port, at 25 Gb/s instead of 50, and `servers_down`
  stays 0: the hero counter that exists to be zero.
- **Anatomy:** a 1U tandem tray drawn with two half-width switches side
  by side, each with 12 SFP28 and 3 QSFP28 cages, the pair link drawn
  between their QSFP28 ports, and twelve servers below with two cables
  each.
- **Sources:** `sources.json` with the two Dell documents above and their
  read dates; the two disagreements recorded as open questions.

## Implementation steps

1. Scaffold the twin from the generator (or copy `DellPowerSwitchE3200`'s
   layout), backend and frontend ports picked from the free range.
2. Write the three pure helpers with their tests, then the trace and the
   invariants: `up_gbps = uplink_after_vlt(vlt_link_ports)` on every
   step; `servers_down = 0` on every step; watts within 0–304.
3. Anatomy with the tandem tray and the photo pipeline's credit lines (a
   Dell image only if its licence allows, as the other twins do).
4. Catalog page: AC/DC supply option, airflow direction option,
   pair-link width option.
5. Tour with a signature step on the 1:1 arithmetic and one on the failed
   fan; golden digest; smoke and e2e routes.

## Acceptance criteria

- The trace's `oversubscription` is 1.0 on the single-switch step and 1.5
  on the default pair step, computed from the port counts, never typed.
- Every Dell number in the twin cites one of the two documents; both
  disagreements appear on the anatomy page as labelled open questions.
- `servers_down` is 0 on every step, including the failed-fan step.
- Backend tests, `npm run build`, golden digest and smoke pass.

## Effort estimate

L (one to two days): a full new twin following an established pattern,
with three small formulas. The research is done; the work is scaffolding,
anatomy geometry and copy at three reading levels.

## Risks

- Dell's two figures disagree; the twin must not "fix" either.
- Whether a VLT pair link must use 100G ports or may use 25G ports is a
  configuration choice; the twin presents it as a control with the
  arithmetic, not as Dell guidance.
- The shared-buffer burst time is an upper bound; real per-port buffer
  limits are lower and not published here.

## Status history

- 2026-12-09: Proposed (00:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
