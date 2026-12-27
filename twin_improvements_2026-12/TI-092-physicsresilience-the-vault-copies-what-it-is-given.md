# TI-092 PhysicsResilience: an air gap isolates copies, it does not inspect them, so the vault can fill with bad ones

- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The vault currently admits only clean copies, as if the sync knew which were corrupt. That removes the main danger of a slow, unnoticed
corruption: the clean copies age out of vault retention. A second fault makes the vault shelf count one backup several times.

## Current state
`PhysicsResilience/backend/app/engine.py`, vault sync block: `candidates = [c for c in repo_copies if c[1]]` then
`vault_copies.append(candidates[-1])`. `c[1]` is ground truth, so a corrupt copy never enters the vault, and once the repository is bad
the vault stops changing. Run today: slow incident at h1200, 20 GB/h, never contained, 2160 h run: the vault still holds 14 intact copies
at the end. No retention setting can ever lose a clean vault copy.
The same append runs even when no new backup exists: with `backup_every_h=168`, `vault_sync_every_h=24`, retention 14, the shelf shows
14 slots holding 3 distinct backups; with daily backups and 6 h sync it holds 4. The UI reports 14 "copies intact".

## Proposed design
Engine: the sync copies the newest repository copy, clean or not, and only if it is newer than the newest vault copy.
Detection (`detection` on and `detected`) is what may stop it: from the detection hour the sync is suspended and logged, which gives the
sensitivity knob a second job. Restore picks the newest clean copy the operator can identify, with the existing blind/detected branches
(a blind restore may now pull a corrupt vault copy and pay `failed_restore_penalty_h`).
UI: the vault shelf already hatches corrupt tiles, so no new drawing is needed. Add one validation line: "vault retention covers N days;
an incident unnoticed for longer leaves no clean copy", N = retention x max(sync, backup) / 24.
Default traces change (the `backups-arent-enough` incident spans a sync at h264 before containment at h280), so this is not byte-identical;
the current value is false, which is the reason to accept new digests.

## Implementation steps
1. Change the sync block; add the newer-than check.
2. Add the suspension on detection with a log line.
3. Add the coverage validation in `validation.py`.
4. Rework narration that quotes "0 / 9" if the count moves; rerun all three labs and retune thresholds where a reference solution fails.
5. Accept golden digests; run `pytest Learn` and `scripts/golden.py --check`.

## Acceptance criteria
- A slow incident left undetected for longer than retention x sync cadence ends with 0 clean vault copies.
- The same run with detection on keeps at least one clean vault copy.
- No shelf ever holds two copies with the same age.
- With backups weekly and sync daily, the vault gains exactly one copy per week.
- Every lab has a passing reference solution and the scope-boundary tests stay green.

## Sources to confirm
- Dell's Cyber Recovery documentation: that replication into the vault carries whatever production wrote, and that analysis runs inside the
  vault afterwards. Not read for this spec.
- Suspending sync on detection is a modelling choice; label it.

## Risks
- The headline scenario's "vault holds every clean copy" becomes "the vault's newest copy may be bad"; rewrite the prose at all levels.
- DCI-056 and DCI-090 build on these shelves; their tests (`test_shelves.py`, `test_restore.py`) must be re-read, not only re-run.
