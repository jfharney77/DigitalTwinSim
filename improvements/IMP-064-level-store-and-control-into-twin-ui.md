# IMP-064 Move level.ts and LevelControl.tsx, copied 142 times each, into packages/twin-ui

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `packages/twin-ui`, `*/frontend/src`, `scripts/new_twin.py`, `tools/check_twins.py`

## Problem
`*/frontend/src/level.ts` exists 142 times with one distinct content (11,644 lines in total). `src/components/LevelControl.tsx` is the same: 142 identical copies, 5,112 lines. The header of `level.ts` says "if you change one, change them all", and `tools/check_twins.py` checks only that the files exist, not that they match.

`DEFERRED_ACTIONS.md` item 1 described this move when there were 42 frontends and left it undone under a "stage, don't destroy" rule. The copy count has more than tripled since. The backend half was already solved: each `leveling.py` is now a thin binding to `twinkit.leveling`.

## Proposed change
One store and one control exported from `@twinsim/twin-ui`; the copies removed.

## Implementation steps
1. Get the owner's agreement to delete files, since the earlier pass deferred for that reason.
2. Copy the two files into `packages/twin-ui/src/level/`, export `getLevel`, `setLevel`, `useLevel`, `LEVELS` and `LevelControl` from `index.ts`, and add the control's CSS there if any lives in per-app `styles.css`.
3. Codemod the imports in `App.tsx`, `api.ts` and the page components. Keep the `localStorage` key `twin-reading-level`, which `CustomerSetup/shared/setup.js` also reads.
4. Delete the 284 copies.
5. Update `tools/check_twins.py` to reject a local `level.ts` instead of requiring one, and check `scripts/new_twin.py`.
6. Add a `node --test` for persistence and subscription in `packages/twin-ui/test`.
7. Run `scripts/build_frontends.sh`, update `budgets.json` if needed, and smoke a handful of twins.

## Acceptance criteria
- `ls */frontend/src/level.ts` returns nothing.
- All frontends build.
- Choosing level 1 on one twin's anatomy page still applies on its other pages and after a reload.

## Risks
A very wide diff that collides with uncommitted work in the tree; do it on a clean tree. Any vite config without the twin-ui alias would fail to resolve, which the full build catches.
