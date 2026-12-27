# DCI-380 A check that every twin's JSON keys match its frontend types: pydantic's camelizer writes `pLoss5Y` and `meanAmps60S` where PhysicsME5's and PhysicsRackPower's `types.ts` read `pLoss5y` and `meanAmps60s`, so seven fields reach their React panels as undefined today; `tools/check_wire_keys.py` finds them across 119 twins and fails CI on the next one

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-16

## Summary

`twinkit/models.py` carries the repo's one serialization rule:
`CamelModel` uses pydantic's `to_camel`, and "wherever `to_camel` would
guess wrong — embedded numbers and acronyms" a field needs an explicit
`camel(...)` alias. CLAUDE.md repeats the gotcha and says to "verify the
JSON key matches `frontend/src/types.ts` by hand". Nothing checks it.

A scratch script that applies pydantic 2.13's own `to_camel` to every
field of every `backend/app/models.py` and looks the result up in the
same twin's `types.ts` (13,674 fields in 119 twins) finds seven fields
where the two disagree only in case, which is exactly the gotcha:

| Twin | Field | Wire key (`to_camel`) | `types.ts` key |
|---|---|---|---|
| PhysicsME5 | `DurabilityOption.p_loss_5y` | `pLoss5Y` | `pLoss5y` |
| PhysicsME5 | `Durability.p_loss_1y` | `pLoss1Y` | `pLoss1y` |
| PhysicsME5 | `Durability.p_loss_5y` | `pLoss5Y` | `pLoss5y` |
| PhysicsME5 | `Durability.p_loss_1y_no_ure` | `pLoss1YNoUre` | `pLoss1yNoUre` |
| PhysicsME5 | `Durability.p_loss_5y_no_ure` | `pLoss5YNoUre` | `pLoss5yNoUre` |
| PhysicsRackPower | `mean_amps_60s` | `meanAmps60S` | `meanAmps60s` |
| PhysicsRackPower | `rms_amps_60s` | `rmsAmps60S` | `rmsAmps60s` |

`to_camel` title-cases the whole name before joining, so a letter after
a digit is capitalised (`5y` → `5Y`, `60s` → `60S`). Both twins serialise
by alias (`model_dump(by_alias=True)` in `main.py`, and
`twinkit/static_dispatch.py` for the static build), so the frontend
reads keys that are not there: `Instruments.tsx` in PhysicsME5 formats
`d.pLoss1y`, `d.pLoss5y` and the no-URE pair, and `PhaseMeters.tsx` in
PhysicsRackPower prints `s.meanAmps60s?.[p]` and `s.rmsAmps60s?.[p]`.
TypeScript cannot catch it because `types.ts` is hand-written.

## Motivation

The suite's purity and golden tests protect the engines; this is the one
seam between engine and renderer that no test covers, and it fails
silently (a blank or "undefined" readout). The convention already
exists; the check makes it enforceable in the same way DCI-340 and
DCI-325 did for dead components and README trace tables.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `twinkit/models.py`: `CamelModel`, `camel(alias)` helper, docstring
  on the gotcha.
- Explicit aliases already used where someone noticed (e.g.
  `DellAlienware` `minutes_to_80_pct`, `DellPowerEdgeR960`
  `accesses_per_10k`, `GPU` `units_per_sm`).
- `tools/check_twins.py` exists for repo-wide checks; no wire-key check.
- The seven fields above have no alias.

## Proposed design

1. `tools/check_wire_keys.py`: for each twin with both files, import
   the twin's `models` (so aliases, inheritance and `camel()` are real,
   not regexed), walk every `CamelModel` subclass's `model_fields`,
   take `field.alias or to_camel(name)`, and parse `types.ts` property
   names (a small tokenizer for `name:` and `name?:` inside interfaces
   and type literals).
2. Report two classes: **case mismatch** (same letters, different case;
   always an error) and **missing on the frontend** (warning only, since
   many fields are intentionally unused).
3. An allow-list file for deliberate differences, empty to start.
4. Run it in CI next to `check_twins.py`; fail on any case mismatch.

## Implementation steps

1. Write the tool and a test with a fixture twin that has one
   mismatched and one aliased field.
2. Fix the seven fields on the Python side with `camel("pLoss5y")`
   etc., so the wire matches the frontend that already reads it (no
   frontend change); re-run the golden suite, and if a digest covers
   these outputs, update it in the same commit with a note.
3. Add the CI step; add one line to CLAUDE.md's gotcha paragraph naming
   the tool instead of "verify by hand".

## Acceptance criteria

- On `5f368ec` the tool reports exactly the seven fields above as case
  mismatches; after the fix it reports none.
- PhysicsME5's durability readout and PhysicsRackPower's 60 s mean and
  RMS show numbers in the browser (smoke test against `/api`).
- CI fails when a fixture field `p_loss_9y` without an alias meets a
  `types.ts` key `pLoss9y`.

## Effort estimate

S (under 2 hours): the scratch version already runs in seconds; the
real tool swaps the regex for imports and adds a fixture test.

## Risks

- Importing every twin's models needs each backend's dependencies; the
  tool runs in the root test environment that already imports them
  (`scripts/gen_root_pytest.py`).
- A few `types.ts` files may declare keys through generics or mapped
  types the tokenizer misses; those show as "missing", a warning, not
  a failure.

## Status history

- 2026-12-16: Proposed (catalog run, 20:00 ET slot, started from the
  channel). Mismatches found by a scratch script using pydantic 2.13.5's
  `to_camel` over `add-ai-factory-twins` at `5f368ec`; usages read from
  `Instruments.tsx` and `PhaseMeters.tsx`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
