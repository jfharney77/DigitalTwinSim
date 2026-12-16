# IMP-025 DellPowerProtect: fill the two Data Domains with copies and open the air gap on screen

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** L
- **Scope:** `DellPowerProtect/frontend`

## Problem
In `e2e/artifacts/DellPowerProtect/tour-signature.png` and `lifecycle-step-last.png` the two largest things on the map, "Data Domain — production" and "Data Domain — vault", are tall empty rectangles, and "Air gap" is a small static box between them that looks the same whether the gap is open or closed. The trace has `logicalTb` (0, 100, 500, 520), `storedTb` (0, 20, 25, 26), `copiesScanned` and `copiesFlagged`, which appear only as text under the map and in telemetry.

## Proposed change
Production Data Domain: a column that fills from the bottom to the height of `storedTb`, beside a dashed outline column whose height is `logicalTb` on the same scale, clipped with a break mark when it passes the box. The tall ghost next to the short solid column is deduplication. Labels "protected 500 TB" and "stored 25 TB" sit at the column tops.

Vault: empty until the replicate step, then one solid block per vaulted copy. A scanned copy gains a tick; a flagged one a crossed corner.

Air gap: drawn as a bridge in two halves hinged on the vault side. Closed, a clear break separates them. At the replicate step the halves meet and a short block travels left to right; at the next step they part again. At the attack step, the attack's marker stops at the break. Under reduced motion the bridge is simply drawn open or closed and no block travels.

State is shown by shape; colour only repeats it.

## Implementation steps
1. In `SiteView.tsx`, accept a `ledger` prop (logical, stored, copies, gap open) built from the current step in `App.tsx`.
2. Derive gap-open from the step phase (`replicate` open, later phases closed), or add a boolean to the engine state if the phase mapping proves ambiguous in the other scenarios.
3. Draw the columns, copy blocks and bridge; keep region rectangles unchanged.
4. Add unit tests for column heights and the gap state.

## Acceptance criteria
- Solid column height over ghost height equals `storedTb / logicalTb` while the ghost is unclipped.
- The vault holds no blocks before the replicate step.
- The bridge is closed at every step except those where a copy is crossing.
- Scanned and flagged counts on the blocks equal `copiesScanned` and `copiesFlagged`.
- `scripts/smoke.sh DellPowerProtect` and `--keyboard` pass.

## Risks
The cleaning and encrypted scenarios use other state (capacity, locks); decide per scenario whether the columns apply, and draw nothing where they do not.
