# IMP-066 141 of 142 frontends go blank on a render error: share GPU's ErrorBoundary

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `packages/twin-ui`, `*/frontend/src/main.tsx`, `GPU/frontend/src/components/ErrorBoundary.tsx`

## Problem
A search of every `frontend/src` for `ErrorBoundary` or `componentDidCatch` finds only `GPU/frontend/src/components/ErrorBoundary.tsx` and its use in GPU's `App.tsx`. The other frontends render `<App />` directly inside `React.StrictMode` (see `DellPowerStore/frontend/src/main.tsx`). In React 18 an uncaught render error unmounts the whole tree, so the reader gets an empty white page with no header, no tabs and nothing to click.

This matters most where the data can differ from what the component expects: the hosted build, where a snapshot can be stale or a deep link (`#run=`, `#phase=`, `#tour/<id>`) can carry a value the app no longer has. The smoke spec catches page errors on listed routes only.

## Proposed change
One boundary in the shared package that keeps the page usable and says what to do.

## Implementation steps
1. Move GPU's boundary into `packages/twin-ui/src/components/ErrorBoundary.tsx`. Its fallback shows the app title, one sentence ("This page hit an error."), the message in small text, and two buttons: "Reload" and "Start over" (clears the hash, then reloads). Use theme tokens so it works in dark mode.
2. Export it from `index.ts`.
3. Wrap `<App />` in every `main.tsx` with a codemod; 140 of the 142 files are identical today.
4. Reset the boundary on `hashchange` so choosing another tab by URL recovers.
5. Give the fallback the class `e2e/smoke.spec.ts` already treats as a visible error, so the smoke run still fails on it.
6. Add a DOM test: a child that throws shows the fallback; a hash change restores it.
7. Update `scripts/new_twin.py` expectations if it checks `main.tsx`.

## Acceptance criteria
- Forcing a throw in any one twin's map component leaves a visible message and working buttons.
- `scripts/smoke.sh` fails when the fallback appears.
- All frontends build, within `budgets.json`.

## Risks
A single root boundary replaces the whole page, not one panel; finer boundaries around maps can follow. It does not catch errors in event handlers or rejected promises.
