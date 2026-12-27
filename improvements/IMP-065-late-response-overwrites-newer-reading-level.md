# IMP-065 A slow old response can overwrite a newer reading level: add one latest-wins fetch hook

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** L
- **Scope:** `packages/twin-ui`, `*/frontend/src`

## Problem
Pages fetch in an effect keyed on the reading level and set state with whatever arrives. `DellPowerStore/frontend/src/components/AnatomyPage.tsx`:

```ts
useEffect(() => {
  fetchAnatomy().then(setAnatomy).catch((e) => setError(String(e)));
}, [level]);
```

Nothing discards the answer to a superseded request. Step the level control from 3 to 1 and on to 5: if the level 1 response lands last, the page shows level 1 prose while the control says 5. `PhysicsME5/frontend/src/App.tsx` does the same for anatomy, scenarios and labs. A pattern search over `.tsx` files found about 650 such effects with no cancel or stale flag, across all 142 frontends. `DellPowerStore/frontend/src/App.tsx` shows the correct form (`let stale = false`) in one place.

A second effect of the same code: `setError` is rarely cleared on success, so one failed request can leave an error on screen after a good one.

## Proposed change
A shared hook that owns the pattern, adopted page by page.

## Implementation steps
1. Add `useLatest<T>(load: () => Promise<T>, deps)` to `packages/twin-ui`, returning `{ data, error, loading }`. It ignores results from superseded runs and clears `error` on success.
2. Test it with two promises resolved out of order in `packages/twin-ui/test/dom`.
3. Migrate the shared-shape pages first (`AnatomyPage`, `CatalogPage`, `UseCasePage`) with a codemod, then the Physics apps' `App.tsx` by hand.
4. For POST simulate effects that already debounce, add the same sequence check to the `.then`.
5. Add `tools/fetch_effect_lint.py`, a ratchet that fails when the count of unguarded effects rises.

## Acceptance criteria
- A test with reversed response order shows the newest result.
- A failed request followed by a successful one leaves no error text.
- The lint count reaches zero for the three shared-shape pages.

## Risks
The count of 650 comes from a regular expression and may include effects that are safe for other reasons. The race needs uneven latency, so it is rare against a local backend; it is more plausible on the hosted build while Pyodide is loading. Not reproduced in a browser.
