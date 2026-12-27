# IMP-016 Give every page a visible loading state and a plain error with Retry

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L
- **Scope:** packages/twin-ui (new AsyncState and ErrorBoundary), frontends' App.tsx

## Problem
Pages render their map only once data arrives (`{anatomy && <ChassisView .../>}` in `DellPowerStore/frontend/src/App.tsx`), so until then the card is blank. A failed request prints the raw JavaScript error: `setError(String(e))` over `throw new Error(`anatomy ${r.status}`)` gives "Error: anatomy 500" in small text, with no way to retry. Searching `*/frontend/src` and twin-ui for `ErrorBoundary` or `componentDidCatch` finds one only in `GPU`, so a render exception elsewhere leaves an empty white page.

## Proposed change
Loading: a dark placeholder of the map's aspect ratio with a centred "Loading the diagram" line; no spinner, and no shimmer. It appears after 200 ms so fast loads do not flash. Error: a panel in the same place saying what could not load, one sentence on what to do ("The twin's backend did not answer. Start it with scripts/dev.sh DellPowerStore, then retry."; on the static site, "Reload the page."), a Retry button, and the technical text in a closed "Details" line. Render crash: the same panel with Reload, keeping the header and tabs.

## Implementation steps
1. Add `MapPlaceholder`, `LoadError` and `ErrorBoundary` to twin-ui (move GPU's boundary there).
2. Wrap each frontend's root in the boundary from `main.tsx` (a mechanical edit).
3. Pilot placeholder and `LoadError` in DellPowerStore and DellDataLakehouse, then codemod the `an-error` sites.
4. Add an e2e check that stubs `/api/anatomy` to 500 and expects the panel and a working Retry.

## Acceptance criteria
- With the API blocked, each pilot page shows the panel, not a blank card, and Retry recovers once unblocked.
- A thrown render error leaves the header usable.
- Both states are readable in dark mode and announced to screen readers.

## Risks
`App.tsx` files differ, so the second half is partly manual. I did not observe the blank state in a browser; it follows from the code.
