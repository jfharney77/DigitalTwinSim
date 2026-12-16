# TI-058 DellPowerSwitchE3200: On a PoE switch a software reload can be a power cut to every phone and access point on it
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin follows a cold boot. The decision an operator actually makes is when to reload for an upgrade, and what goes dark while it happens. Add a reload scenario that counts device downtime, including each powered device's own boot.

## Current state
- `DellPowerSwitchE3200/backend/app/engine.py` runs `off → standby → poweron → onie → nos → dataplane → ports → forwarding`. PoE appears at step 10, `elapsed_seconds` 220, when `power_watts` jumps from 250 to 900.
- The only scenario is `poe-plan`, which adds cable and device watts to the same steps.
- DCI-163 (cable heat and a port planner) covers how much power reaches devices, not when it stops.
- Nothing in the backend mentions a reload, a warm reboot or keeping PoE through one.

## Proposed design
- `GET /api/boot?scenario=reload`: `forwarding → image staged → reload → nos → dataplane → ports → PoE restored → devices booting → devices back`.
- New optional fields: `devicesPowered`, `devicesUp`, `deviceDarkSeconds`.
- Device boot times as a small table (phone, access point, camera), all estimates, chosen by the trace's device mix.
- Two branches, selected by a control, only after step 1 below:
  - PoE drops on reload: every device is dark for switch time to PoE plus its own boot.
  - PoE held through a warm reload (if the platform supports it): devices stay powered but lose the network for the forwarding gap.
- On the trace's own clock the first branch is up to about 220 s of switch time (an upper bound, since a reload skips standby) before any device even starts booting.
- A one-line planner: reload at 02:00 costs device-minutes × 0 users; the same at 09:00 costs the phones. State it as counts, not money.
- The default trace stays byte-identical.

## Implementation steps
1. Read Dell's OS10 and SONiC documentation for the E3200 on PoE behaviour across reload. If neither says PoE is held, ship only the first branch and say the second was not found.
2. Add the scenario and the three fields, defaulted.
3. Add the route check, `#scenario=reload`, and a device strip on `ChassisView` showing dark and booting ports.
4. Leveled prose; tests; `smoke.json`.

## Acceptance criteria
- Happy path and `poe-plan` answers unchanged.
- `devicesUp` is 0 from reload until PoE returns in the drop branch.
- `deviceDarkSeconds` for a device equals switch time to PoE plus that device's boot time.
- No device is counted up before the switch forwards.
- `power_watts` falls by the PoE share during the dark window.

## Sources to confirm
- PoE retention across warm reload or "perpetual PoE" on this series and NOS: unread; do not assert either way until read.
- Device boot times: estimates.
- The 220 s is the twin's illustrative boot clock, not a measured reload.

## Risks
- A real reload may be much faster than a cold boot. Give the reload its own illustrative timings and label them.
- A stack or a pair with devices dual-homed changes nothing for PoE, since a phone has one cable; check that sentence against the access-switch designs in `usecases.py`.
