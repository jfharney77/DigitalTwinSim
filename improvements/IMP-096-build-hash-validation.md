# IMP-096 Validate #build= links before the page adopts them

- **Category:** Correctness
- **Visual:** no
- **Priority:** P3
- **Effort:** S (<2 h)
- **Scope:** `DellPowerEdgeR360`, `DellPowerEdgeR660xs`, `DellPowerEdgeR7625` frontends

## Problem
`buildHash.ts` in all three reads `^#build=(.+)$`, splits on `/` and maps `decodeURIComponent` over the parts. The only check is that the number of parts matches the number of option fields.

- `#build=%` (a link cut off by a mail client) throws `URIError`. In `DellPowerEdgeR360/frontend/src/App.tsx` the call sits in the `fetchOptions().then(...)` chain, where the error becomes the page's error line, and in the `hashchange` handler, where it is uncaught.
- A value the options do not list is accepted into state. The page then asks the backend for that build, gets 404 "unknown build", and shows a failed trace instead of the default build.

## Proposed change
`buildFromHash` returns `null` for anything it cannot decode or does not recognise: wrap the decode in `try`, and require each value to be one of the values `GET /api/options` offers for that field (or, for a numeric field, inside its stated range). When a `#build=` hash is rejected the page shows the default build with one quiet sentence, "That build link was not recognised. Showing the default build."

## Implementation steps
1. Check the shape of `Options.fields` in each twin's `types.ts` to see how allowed values are expressed.
2. Add the validation to the three `buildHash.ts` files.
3. Show the sentence near the build controls in each `App.tsx`.
4. Add a unit test per twin: truncated escape, unknown id, wrong part count, a good link.
5. Add `#build=%` to one smoke manifest route.

## Acceptance criteria
- `#build=%` loads the default build with no console error.
- An unknown value sends no request for that build.
- Every `#build=` link produced by the use-case page still opens its build.
- `scripts/test_frontends.sh` passes.

## Risks
If an options list is derived from other fields (a riser allowed only with two sockets), per-field checking will still pass an impossible combination; that case stays with the backend, which explains it today.
