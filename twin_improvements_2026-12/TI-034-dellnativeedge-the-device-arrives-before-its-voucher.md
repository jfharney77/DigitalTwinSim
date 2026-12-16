# TI-034 DellNativeEdge: zero touch depends on head office having registered ownership before the crate is opened, and a device that arrives first can only wait
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace mentions vouchers loaded centrally as "prior, uncounted" work. Under FIDO Device Onboard the device finds its owner through a rendezvous service where the owner has registered in advance. If the voucher for one serial was not loaded or registered, the device is genuine, powered and connected, and nobody claims it. No attestation fails, nothing is quarantined, and the shop manager sees a box with lights on. It retries until head office acts; then it onboards with no second site visit.

## Current state
- `DellNativeEdge/backend/app/engine.py`: vouchers are prose in the `crated` step; the word "rendezvous" appears in none of the app's Python files.
- `scenarios.py` serves `zero-touch` and the attestation failure. That failure is a bad identity; this one is a missing record.
- DCI-083 (staged rollout) and DCI-210 (two nodes and a witness) do not cover onboarding order.

## Proposed design
- Scenario `voucher-missing`: steps `crated`, `power`, `looking` (device contacts rendezvous, gets no owner), `waiting` (three of four onboard and serve), `registered` (head office loads the voucher), then the fourth attests, onboards and joins.
- Counters: `operatorActions` stays 1; a new optional `centralActions` rises to 1 at `registered`; `waitingDevices` 1 then 0.
- Map: a small `rendezvous` region between WAN and Orchestrator, lit only in scenarios so the default anatomy and trace bytes do not change (add it as scenario-only map data).
- The wait is illustrative hours; show the retry clock, not a promised interval.
- A two-row comparison with the attestation failure: what is wrong, who must act, whether the unit goes back.

## Implementation steps
1. Read the FDO specification's TO0, TO1 and TO2 sections and retry rules; read Dell's NativeEdge voucher-loading instructions.
2. Add the scenario and leveled prose; tests; `#scenario=`; smoke route.

## Acceptance criteria
- No step shows the fourth device with trust before `registered`, and it receives no blueprint or workload before then.
- `operatorActions` is 1 throughout; nothing is quarantined or returned.
- Three endpoints are online while one waits.
- The end state equals the happy path's end state in endpoints online and progress.
- Default trace golden digest unchanged; a 404 for an unknown id still holds.

## Sources to confirm
- That NativeEdge uses FDO is already stated by the twin. The rendezvous protocol steps come from the FDO specification, to be read.
- How NativeEdge surfaces an unclaimed device in its console is unknown; say so.

## Risks
- Dell may register vouchers automatically at order time, making this rare. If documented, keep the scenario and say when it still happens (replacement unit, wrong tenant).
- Adding a region touches anatomy tests; keep the default map's region list fixed.
