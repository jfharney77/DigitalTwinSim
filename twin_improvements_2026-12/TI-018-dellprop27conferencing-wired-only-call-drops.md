# TI-018 DellProP27Conferencing: if the laptop's network is the monitor's Ethernet port, switching the monitor drops the call itself

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The trace moves five USB devices at the switch and counts three lost to the call. One of the five is the network adapter. The trace keeps the call active throughout, which assumes the laptop has another path, such as Wi-Fi. A one-cable hot desk may not.

## Current state
- `DellProP27Conferencing/backend/app/engine.py`: `DEVICES` includes `ethernet`; on the `kvm` step it moves to the desktop and `call_active` stays true.
- No field says how the call reaches the network. The `hot-desk` use case sells "a wired network through the same cable".
- `main.py` has one trace; DCI-022 built the twin without a network path.

## Proposed design
- A setting `laptopNetwork: "wifi-fallback" | "wired-only"`, default `wifi-fallback`, which is what today's trace assumes; state it on the step.
- Scenario `wired-only`: at the switch, `callActive` false, reason "network left with the hub". On switching back, the adapter enumerates, the address is obtained, the application reconnects or the person rejoins, then reselects devices.
- State fields: `networkPath: "monitor-ethernet" | "wifi" | "none"`, `callState: "active" | "reconnecting" | "dropped"`.
- A two-row comparison on the page: what each setting loses at the switch.
- The fix a reader can apply: join Wi-Fi, or switch only between calls. The desktop also gains the wired connection, which the map already shows.
- The default trace is unchanged; the new fields appear only in the scenario response.

## Implementation steps
1. Re-read the user's guide section on RJ45 behaviour with USB upstream switching, and MAC address pass-through.
2. `GET /api/desk?scenario=` with `GET /api/scenarios` and 404.
3. Script steps and prose at five levels.
4. Network line on the map for the scenario; `#scenario=wired-only`.

## Acceptance criteria
- `GET /api/desk` is byte-identical.
- In `wired-only`, any step with `usbHost != laptop` has `networkPath == none` and `callState != active`.
- `devicesSplit` stays 0.
- After switch-back the call is not active until a rejoin step, and devices are not in use until reselected.
- The comparison reports 3 devices lost with fallback and the call lost without it.

## Sources to confirm
- The guide's statement that RJ45 needs a USB upstream (already cited by the twin).
- How long Teams or Zoom hold a call across a network loss; do not quote a number without a source. Step timings are illustrative.

## Risks
- Calling applications often reconnect by themselves within seconds once the link returns. Present "reconnecting" and leave the hold time unstated.
- That Ethernet follows the upstream port is the twin's reading of the guide; keep its existing label.
