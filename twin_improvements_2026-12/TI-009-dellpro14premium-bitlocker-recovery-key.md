# TI-009 DellPro14Premium: reaching the laptop is half the repair, because removing an update from Windows Recovery asks for the BitLocker key

- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A managed business laptop normally has its drive encrypted. Out-of-band KVM delivers a technician to the recovery screen, where changing the installed system asks for the 48-digit recovery key. If IT escrowed it, the repair takes a few more minutes. If not, the laptop is reachable and still cannot be repaired in place.

## Current state
- `DellPro14Premium/backend/app/engine.py` goes from consent to "uninstall latest quality update" to reboot with no drive unlock.
- No file under `backend/app/` mentions BitLocker or a recovery key (only encrypted network links).
- `reachable()` decides `devicesShipped`; it has no notion of access to the data.
- DCI-194 (fleet share) and DCI-222 (which builds are reachable) count reachability only.

## Proposed design
- Scenario `no-escrowed-key`, and a `unlock` step in the default story offered as `?scenario=escrowed-key` so the default stays unchanged until the owner decides.
- New state fields: `driveLocked`, `recoveryKeySource: "directory" | "user-printout" | "none"`.
- Step: WinRE asks for the key; the technician reads it from the directory and types it over KVM; the drive unlocks; the trace continues.
- Failure branch: no key. The technician can power the machine and see its screen, but cannot unlock it. Outcome: ship or reimage, with data loss stated for reimage.
- Fleet page (DCI-194): a `p_key_escrowed` slider; rescued = reachable share x escrow share. With the current 2,000-laptop example, show how many reachable laptops still ship.
- Map: the SSD gains a lock mark; `osHopsOnPath` stays 0.

## Implementation steps
1. Confirm from Microsoft's documentation exactly which WinRE actions prompt for the key.
2. Scenario support on `GET /api/repair` with `GET /api/scenarios` and a 404 for unknown ids.
3. Two scripted traces; prose at five levels.
4. Fleet slider with default 1.0 so today's numbers hold.

## Acceptance criteria
- `GET /api/repair` with no scenario is byte-identical.
- No step removes an update while `driveLocked` is true (engine refuses the script).
- The no-key trace ends with `devicesShipped == 1` while `reachable()` is still true.
- With `p_key_escrowed = 1` the fleet table equals today's.
- With 0.9 the rescued count is 90% of today's before the technician-time cap.

## Sources to confirm
- Microsoft Learn: BitLocker recovery from WinRE, and whether uninstalling a quality update needs the key. Read before building; if it does not prompt, narrow the scenario to actions that do.
- Dell's page or manual on device encryption being on by default for this model. Escrow share and minutes are illustrative.

## Risks
- Behaviour differs by Windows version and policy. Name the assumption (BitLocker on, TPM protector) in the scenario.
- Do not show or invent a real key format beyond its length.
