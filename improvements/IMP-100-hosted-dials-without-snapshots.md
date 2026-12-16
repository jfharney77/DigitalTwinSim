# IMP-100 Fix hosted-site dials whose GET values have no snapshot and no engine

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `static.json` for five twins, `scripts/build_static.py`

## Problem
On the hosted site a GET is answered only from a prebuilt file. `staticFetch` in `packages/twin-ui/src/staticApi.ts` returns 404 "no static snapshot" when the file is missing and never tries the in-browser engine for a listed GET route. `build_static.py` writes a parameter that `static.json` does not enumerate "at its default only".

These `api.ts` files send a non-default value by GET that no `static.json` lists:

| Twin | Parameter |
|---|---|
| `NvidiaJetsonAGXThor` | `kernelMs` (reader's kernel length, a slider) |
| `DellPowerProtectOne` | `overlap_min` |
| `DellPowerScaleAzure` | `fixed_minutes`, `business_share` |
| `DellPowerScaleCybersecurity` | `vaultAgeHours` |
| `DellProMaxSlim` | `supply=260` |

Moving any of these on the hosted build should therefore produce the error line. The dev server answers them, so dev smoke runs never see it.

## Proposed change
For small value sets (`supply`, `vaultAgeHours` if the dial has few stops), list the values in `static.json`. For continuous or two-dimensional dials, follow what `DellCloudIQ/frontend/src/api.ts` already does: GET the default, POST a body for anything else, so the Pyodide engine computes it. Then make the builder fail when a frontend sends a parameter that is neither enumerated nor posted.

## Implementation steps
1. Confirm each case with a static build of that twin and a click in the browser.
2. Add `static.json` entries or POST routes per the rule above.
3. In `build_static.py`, scan `api.ts` for `&name=${` and error on an uncovered name, with an allow list.
4. Add one hosted interaction per twin to `scripts/smoke_static.sh` or its manifest.

## Acceptance criteria
- On the built site each dial changes its panel with no `/api` response of 400 or above.
- The builder exits non-zero when one of the new entries is removed.
- Size budgets still pass.

## Risks
I read this from the code and the configuration; I did not click the hosted pages, and the local `site/` directory is older than some of these routes. The scan of `api.ts` is textual and will miss parameters assembled another way (`PhysicsClient` builds `formFactor` and already works around it with `view`).
