# IMP-067 Check the 142 hand-written types.ts files against what each backend serves

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** L
- **Scope:** `tools/`, `twinkit/`, `*/frontend/src/types.ts`

## Problem
Every frontend declares its wire types by hand in `src/types.ts` (142 files, about 33,000 lines). The backend declares the same shapes as pydantic models in `app/models.py` through `CamelModel` in `twinkit/models.py`, which derives the camelCase names. Nothing compares the two: no script mentions OpenAPI, and `api.ts` returns `r.json()` as the declared type unchecked. `tsc` therefore proves only that the UI agrees with its own copy.

A field renamed in `models.py` passes the backend tests after a golden accept and passes the frontend build. It then shows up as `undefined` or `NaN` on screen, which the smoke run notices only if it is text the manifest looks for.

## Proposed change
A check that validates the declared TypeScript names against the served JSON schema. Keep `types.ts` hand-written; do not generate over it.

## Implementation steps
1. Add `tools/types_drift.py`. For each component, import the app in-process (as `scripts/check_budgets.py` does) and collect the response models' JSON schemas, with wire names.
2. Parse the `export interface` and `export type` object declarations in `types.ts` with the TypeScript compiler API through a small Node helper, not a regular expression.
3. Match by name (`PowerState` to `PowerState`); report a TypeScript property the model lacks, a required model field the interface lacks (report only), and `?` mismatches for properties that can be `null`.
4. Keep an allowlist file with a reason per entry for UI-only types.
5. Run it from `twinkit/tests` as a ratchet: current findings recorded per component, new ones fail.
6. Fix whatever the first run shows to be a real defect.

## Acceptance criteria
- Renaming a field in a test copy of one `models.py` makes the check fail and name the component, interface and property.
- The run over all components finishes in a couple of minutes.
- The allowlist rejects entries that match nothing.

## Risks
Interfaces and models may not share names everywhere, so the first run may need many allowlist entries. Routes without a `response_model` have no schema and will be listed as unchecked. No actual drift has been confirmed yet.
