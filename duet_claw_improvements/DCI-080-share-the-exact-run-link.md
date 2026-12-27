# DCI-080 Share the exact run: a link that carries a Physics twin's own settings, events and moment

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

The Physics twins can be deep-linked only to a named guided scenario
(`#scenario=fan-bill`). A reader who builds their own case (four sleds, a
dead fan at minute three, a feed loss at minute five) and finds the moment
that teaches something cannot send it to anyone. This item adds a "Copy
link to this moment" button that puts the twin's whole request (config,
workload, environment, duration, events) and the playback cursor into the
URL hash, compressed. Opening the link re-runs the same pure engine with
the same body, so it reproduces the same trace, and jumps to the same tick.

## Motivation

The engines are deterministic and the trace is a pure function of the
request body, so a run is fully described by a small JSON object. Teachers
and the course pages (`docs/COURSE_DESIGN.md`, the labs) would use links to
specific moments; today they have to write "set X to Y, then add event Z"
in prose. The static build already runs the real engine in Pyodide for any
body that was not prebaked (`packages/twin-ui/src/staticApi.ts`), so shared
links work on the hosted site too, with no server.

## Current state

On `add-ai-factory-twins` at `8a5be8a`:

- Each Physics app's `App.tsx` reads only `#scenario=<id>` (for example
  `PhysicsMX7000/frontend/src/App.tsx`, `scenarioIdFromHash()` and
  `writeHash()` with `history.replaceState`), and `labs.ts` reads its own
  `#lab=` hashes. No code encodes a custom request into the address
  (searched for `btoa`, `encodeURIComponent(JSON`, "share link", "copy
  link", "permalink", 2026-12-06: none).
- Requests are pydantic `Scenario` models that validate ranges, for example
  `PhysicsMX7000/backend/app/models.py`: `Scenario(config, workload,
  environment, duration_s 10 to 7200, events)`.
- `staticApi.ts`: `POST /api/simulate` bodies that were not prebaked run
  the component's `engine.py` in a Pyodide worker; `bodyKey()` canonicalises
  JSON (sorted keys) and hashes it with FNV-1a.

## Proposed design

### Encoding

`packages/twin-ui/src/shareLink.ts`:

```ts
export interface SharedRun { v: 1; body: unknown; t?: number; sel?: string }
export async function encodeRun(run: SharedRun): Promise<string>;   // "#run=1.<base64url>"
export async function decodeRun(hash: string): Promise<SharedRun | null>;
```

- `JSON.stringify(canonical(body))` (reuse `staticApi`'s `canonical`), then
  `CompressionStream("deflate-raw")`, then base64url without padding.
  Prefix with the format version: `#run=1.<payload>`; cursor and selected
  region ride after it as `&t=<tick>&sel=<regionId>`.
- Limits, checked before any parsing: payload at most 8,192 characters,
  inflated JSON at most 65,536 bytes (inflate in chunks and stop at the
  cap), `t` a non-negative integer, `sel` matching `^[a-z0-9-]{1,40}$`.
- Anything malformed returns `null` and the app shows "This link could not
  be opened; showing the default run", never an exception.

### Safety

The hash is untrusted input. It is never evaluated, never inserted as
HTML, and only ever sent as the body of the twin's own `simulate` request,
where the pydantic model already rejects out-of-range values with a 422 (or
the Pyodide engine raises the same validation error). A rejected body falls
back to the default run with a one-line notice naming the version mismatch
when that is the cause. `sel` only selects a region id that exists in the
loaded anatomy.

### Hash precedence

`#scenario=<id>` keeps working and wins for its own links; `#run=` is
checked only when no `#scenario=` or `#lab=` is present. Loading a `#run`
link does not rewrite the hash until the reader changes something, so the
link they opened stays in the address bar.

### UI

A shared `ShareButton` in `twin-ui` ("Copy link to this moment") beside the
playback controls. It encodes the current request and cursor, writes it to
the clipboard, and shows the encoded length; if the body exceeds the cap
(very long event lists) it says so instead of producing a broken link.

### Rollout

PhysicsMX7000 and PhysicsCDU first (both already have the hash plumbing),
then a shared `useSharedRun()` hook so the other Physics apps adopt it with
a few lines each.

## Implementation steps

1. `shareLink.ts` with Vitest cases: round trip of each Physics app's
   default request; canonical order makes the same body give the same link;
   truncated, corrupted, oversize and wrong-version inputs return `null`; a
   deflate bomb (small payload inflating past 64 KB) stops at the cap.
2. `ShareButton` and `useSharedRun()` in `twin-ui`; unit tests for hash
   precedence.
3. Wire into PhysicsMX7000 and PhysicsCDU `App.tsx`: decode on load, send
   the body to `simulate`, seek to `t`, select `sel`.
4. Smoke entry per app: open a known `#run=` link and check a counter value
   at the shared tick.
5. Document the format in `docs/STATIC_HOSTING.md` and the course guide.

## Acceptance criteria

- A link copied from a custom MX7000 run with two events, opened in a fresh
  browser, shows the same counters at the same tick, in both the dev
  server and the static build.
- `#scenario=` and `#lab=` links behave exactly as before.
- Malformed, oversize and out-of-range links fall back to the default run
  with a notice and no console error.
- Vitest and smoke checks pass.

## Effort estimate with reasoning

**M (4 to 6 hours).** One encoder with careful limits, one button, one hook,
and wiring into two apps. The engines and the validation already exist, so
there is no backend work.

## Risks

- `CompressionStream("deflate-raw")` needs a current browser; where it is
  missing, fall back to uncompressed base64url under the same cap.
- Links outlive model changes: a field renamed later makes old links fail
  validation. The version prefix and the fallback notice make that visible;
  bump `v` when a request model changes incompatibly.
- Some chat and mail clients truncate very long URLs; the encoded length
  shown on the button warns the author.

## Status history

- 2026-12-06: Proposed. `PhysicsMX7000/frontend/src/App.tsx`,
  `PhysicsCDU/frontend/src/App.tsx`, `packages/twin-ui/src/staticApi.ts` and
  `PhysicsMX7000/backend/app/models.py` read on `add-ai-factory-twins` at
  `8a5be8a`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twin-ui src/shareLink.ts and components/runtools. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
