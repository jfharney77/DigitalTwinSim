# TI-086 DellPowerProtect: encrypted source data does not deduplicate, so the night after an attack can cost more capacity than a month of backups
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin holds 500 TB logical in 25 TB. The first full of 100 TB stored 20 TB. If
ransomware encrypts a share of that estate and the schedule keeps running, the encrypted
part arrives as new, incompressible data: a quarter of the estate adds 25 TB and doubles
what is stored; all of it adds 100 TB. Locked copies cannot be deleted to make room. The
signal to stop or divert backups is the dedupe ratio collapsing.

## Current state
`DellPowerProtect/backend/app/engine.py` goes from `attack` straight to `recover`;
`stored_tb` stays 25. `catalog.py` (around lines 772 to 789) says in prose that
encrypted data does not deduplicate and is a ransomware tell. `cleaning.py` covers free
space after expiry, not after an attack. No DCI item models it (checked by search of the
catalog files).

## Proposed design
Add scenario `encrypted-nightly` in a new pure module: parameters `encryptedShare`
(default 0.25), `usableTb` and `nights`. Each night adds `share x primary` of
undeduplicable data once (new ciphertext) plus the normal unique trickle; a second
option re-encrypts nightly, adding it every night. State carries stored, logical, ratio,
free, and the night the appliance fills. Steps: `attack`, `night1`, `night2`, `full` or
`held`, ending with the operator pausing the policy for the affected clients. A ratio
trace shows the fall from 20:1. The vault is unaffected until the next gap opening, and
the copy says so.

## Implementation steps
1. Confirm Dell guidance on what happens to a full Data Domain and on dedupe of
   encrypted data; add to `VERIFICATION` notes in the README.
2. Write the module, tests, leveled copy and `#scenario=encrypted-nightly`.
3. Add `usableTb` slider; default chosen so one encrypted night fits and repeated ones
   do not, and labelled illustrative.

## Acceptance criteria
- Share 0.25 once: stored 25 to 50 TB plus the normal daily unique data.
- Share 1.0 once: stored 25 to 125 TB plus the same.
- Ratio is logical over stored on every step and falls after the attack.
- Locked data never decreases.
- The nominal and `cleaning-gc` traces are byte-identical.

## Sources to confirm
All sizes, shares and capacities are the twin's estimates. Whether incremental-forever
backups would re-send whole encrypted files or only changed blocks depends on the
client; confirm and state it, since it sets the size of the night.

## Risks
Some ransomware encrypts only parts of files, which dedupes partly. Offer the share as
the knob and do not claim a detection threshold.
