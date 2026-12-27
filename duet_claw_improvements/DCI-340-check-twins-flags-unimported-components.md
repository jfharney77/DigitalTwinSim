# DCI-340 Flag components nothing imports in tools/check_twins.py: of 923 component files across 119 frontends, exactly five are dead today, the identical ComparePanel.tsx in PhysicsData, PhysicsFabric, PhysicsFleet, PhysicsResilience and PhysicsStorage, whose backends already declare a foil preset for every A/B pair the panel would draw

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-15

## Summary

Add one rule to the cross-twin linter `tools/check_twins.py`: every file
in a twin's `frontend/src/components/` must be imported by another file in
that twin's `frontend/src/`. A scan of `add-ai-factory-twins` (`5f368ec`)
finds exactly five files that fail it, all copies of the same 89-line
`ComparePanel.tsx` (V8 "two runs, one screen" from
`physics_specs/VISUAL_IMPROVEMENTS.md`):

| Twin | `ComparePanel.tsx` imported? | Backend presets with `compare_preset_id` | `comparePresetId` in `types.ts` |
|---|---|---|---|
| PhysicsCompute | yes (`App.tsx` line 16) | yes | yes |
| PhysicsClient | yes | yes | yes |
| PhysicsLifecycle | yes | yes | yes |
| PhysicsData | **no** | yes (`pipeline-cpu` → `pipeline-gpu`, `console` → `console-touchy`, …) | no |
| PhysicsFabric | **no** | yes (`sn6000-static` → `sn6000-adaptive`, …) | no |
| PhysicsFleet | **no** | yes (`vxrail-8` ↔ `vxrail-manual`) | no |
| PhysicsResilience | **no** | yes (`vaulted` → `repo-only`, `detecting` → `blind`, `mdr` → `inhouse`) | no |
| PhysicsStorage | **no** | yes (`powerstore` → `powerflex`, `powermax` → `powerscale`, …) | no |

So five apps ship a compare panel that nothing renders, with the backend
half of the feature in place and the frontend half missing. The linter
rule makes that visible; this item does not decide whether to wire the
panels in or delete them.

## Motivation

Dead component files look like features to anyone reading the tree (a
reviewer, a new contributor, or a catalog run checking what is built),
and they drift: the five copies are identical to each other but differ
from PhysicsCompute's live copy (`e5d96be6` against `0a8ccf15` by content
hash), so someone has already fixed the live one without the others. The
linter already enforces the suite's other structural promises (scripts,
modules, ports, engine purity); this is the same kind of promise.

## Current state

- `tools/check_twins.py`: checks backend modules, lifecycle scripts,
  tests, impure imports and ports per twin; nothing about frontend
  imports.
- The five dead files arrived in `bf67a14f` (2026-12-05, "Failure
  scenarios for the NVIDIA twins; pilot visuals on every twin they fit").
- The same scan finds no other unimported component in the other 114
  frontends.

## Proposed design

- In `check_twin`, list `frontend/src/components/*.tsx`; for each base
  name `X`, look for an import whose module path ends in `/X` or is
  `./X` in any other `.ts` or `.tsx` file under `frontend/src/`
  (a regular expression on `from "…"` lines, as the scan used; no
  TypeScript toolchain needed).
- An allow-list file, `tools/unused_components.json`, maps
  `"Twin/Component"` to a reason, so a component kept on purpose (for
  example a page reached only by a deep link) can be listed with its
  reason instead of failing.
- Seed the allow-list with the five `ComparePanel` entries and the reason
  "backend foil presets exist; frontend wiring not built (see DCI-340)",
  so the linter passes on landing and the debt is listed in one place.
- A second rule fails when an allow-listed file has since been imported
  (the entry is stale) or deleted.

## Implementation steps

1. Add the rule and the allow-list loader to `tools/check_twins.py`.
2. Write `tools/unused_components.json` with the five entries.
3. Add two fixture tests (a twin with a dead component fails; with the
   allow-list entry it passes; an allow-listed but imported component
   fails as stale).
4. Run `python3 tools/check_twins.py` on the branch and confirm exit 0.
5. Ask John whether to wire the five panels (each app's headline series
   and deltas, as PhysicsCompute does) or delete them; either answer
   becomes its own item.

## Acceptance criteria

- Removing an import of a live component makes the linter fail with a
  message naming the twin and file.
- The five `ComparePanel` files are listed in the allow-list with their
  reason, and the linter exits 0.

## Effort estimate

S (about 1.5 hours): one rule in an existing linter, one JSON file, three
fixture tests.

## Risks

- A component imported only through a barrel file (`index.ts`
  re-export) would count as imported by the barrel; that is the right
  answer only if the barrel is itself imported. No twin uses barrels
  today; the rule can follow one level if that changes.

## Status history

- 2026-12-15: Proposed (catalog run, 12:00 ET slot). Scan run over a
  worktree of `add-ai-factory-twins` (`5f368ec`); content hashes and
  preset ids read from the same tree.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
