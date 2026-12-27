# TI-088 DellPowerScaleCybersecurity: locking a user does not protect the snapshots from an administrator, and the restore depends on them
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The incident recovers 640 files because two snapshots exist. The same attack by an
account that can delete snapshots takes the restore source first. The scenario runs both
settings: without approval controls the snapshots go and recovery falls back to the
vault or a disaster-recovery copy of older age; with Multi-Party Authorization on, the
delete waits for a second person and fails.

## Current state
`DellPowerScaleCybersecurity/backend/app/engine.py` restores 480 files from a 6-hour-old
scheduled snapshot and 160 from the protective one. The README and the final step say a
stolen administrator is what the suite does not cover; Multi-Party Authorization (OneFS
9.12, off by default, two approvers) appears in `catalog.py` and prose only. `slow*.py`
(DCI-228) covers pacing under the threshold, by a user.

## Proposed design
Add `admin.py` with scenario `stolen-admin` and `?mpa=off|on`: `steady`, `intrusion`
(admin credential), `delete-snapshots`, `encrypt`, `signal`, `lockout`, `triage`,
`restore`. The ledger reuses `files_encrypted_at` and tracks which restore sources
exist. With MPA off: snapshot sources are empty, so restore comes from the vault copy,
whose age is a parameter (default 24 h, estimate), and edits since it are lost. With MPA
on: the request is pending, sources remain, figures match the base incident.
`unaffectedUsersInterrupted` stays 0. The detector does not see the delete (it is not a
file-behaviour event) unless the docs say otherwise.

## Implementation steps
1. Read Dell's OneFS 9.12 material on which operations Multi-Party Authorization guards
   and on SmartLock or snapshot locks; record what was read.
2. If MPA does not guard snapshot deletion, use the control that does, or say none was
   found.
3. Write the scenario, leveled copy, tests, `#scenario=stolen-admin`.

## Acceptance criteria
- MPA off: files restored from snapshots is 0 and the recovery point is the vault's age.
- MPA on: restore figures equal the base incident's 480 and 160.
- Files are never restored from a source the step says was deleted.
- The vault is never opened while a threat is active.
- Default and slow-attacker responses are byte-identical.

## Sources to confirm
To confirm: MPA's guarded operations and approver rules; whether administrator actions
raise events. The 24 h vault age, rates and timings are illustrative.

## Risks
The claim that MPA blocks this attack is the load-bearing one and is unverified here. Do
not ship the `on` branch without the source.
