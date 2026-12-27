# TI-090 DellSafeID: wiping the drive does not remove the fingerprint template, because it was never on the drive
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin's success has a handover consequence. Secrets kept off the host survive the
things that clean the host. A planner applies the usual retirement actions (reimage,
drive erase, TPM clear, ControlVault clear, firmware update) to the trace's holdings and
shows what a second-hand laptop still carries. After a reimage and drive erase alone,
the template and the chip's keys remain.

## Current state
`DellSafeID/backend/app/engine.py` keeps a ledger of holdings, each in a region:
template and device keys in ControlVault, the Windows Hello private key in the TPM,
image and tokens transient. The README notes that Talos showed a firmware implant
surviving a Windows reinstall. Nothing models enrolment removal or retirement; a grep
for "decommission" finds nothing.

## Proposed design
Add `retire.py`, pure: an action is a set of (holding, region) pairs it removes, over
the engine's end-of-trace holdings. `apply(actions)` returns what remains, with
credential and session bytes counted by the engine's own function. `GET
/api/retire?actions=reimage,erase&level=` and a checklist panel: tick actions, holdings
disappear from the map. The ReVault implant is one extra holding that only a firmware
update or reflash removes, labelled with the fixed versions already cited. The panel
ends with a suggested order. Trace unchanged.

## Implementation steps
1. Read Dell's documentation for how ControlVault is cleared (BIOS setting or utility),
   and Microsoft's for what a TPM clear and a reset remove. Each row's source goes in
   `sources.json`; a row with no source is marked the twin's reading.
2. Write `retire.py`, tests, route, panel and leveled copy.
3. Add a catalog line under management pointing at it.

## Acceptance criteria
- With no action, remaining holdings equal the trace's final ledger.
- Reimage plus drive erase leaves the template, device keys (and the Hello key unless
  the TPM is cleared).
- All actions leave no user credential; factory device identity, if any, is named.
- Every holding is removed by at least one action or listed as not removable.
- `GET` of the sign-in trace is byte-identical; `credentialBytesOnHost` stays 0.

## Sources to confirm
To confirm: what each action really clears, especially whether an operating system
reinstall or a BIOS reset touches ControlVault storage. No claim is made yet. Byte sizes
are the twin's.

## Risks
A wrong row would give unsafe retirement advice. Show the source state on each row and
do not present the order as Dell guidance.
