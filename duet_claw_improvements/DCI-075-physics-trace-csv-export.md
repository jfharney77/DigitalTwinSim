# DCI-075 Download the run: a CSV of any Physics twin's trace, with each column's unit in the header, from the shared frontend package

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

Every Physics twin computes a full `SimState[]` trace and then only lets the
reader look at it. A student writing up a lab, or an engineer who wants to
check a number in a spreadsheet, has no way to take the run away. This item
adds one "Download CSV" button, implemented once in `packages/twin-ui`, that
turns the trace the page already holds into a CSV: one row per tick, one
column per scalar field, and a header that carries each column's unit
(`fan_power_w [W]`, `shell_c [°C]`). The units come from the same
suffix-to-unit table the dimensional-analysis check (`twinkit/units.py`,
`OUTPUT_SUFFIXES`) already enforces, so the CSV cannot label a column with a
unit the engine was not checked against. It works on the static site
because it needs no server.

## Motivation

- Each Physics twin's `LabPanel` grades readers on what the trace shows;
  a CSV lets them show their working.
- It makes the twins checkable from outside the app: anyone can recompute a
  balance or plot a curve in their own tool, which is the strongest form of
  the repo's "numbers you can audit" stance.
- The only CSV in the repo today is the GPU twin's live CUPTI session
  export; none of the 16 Physics twins has one.

## Current state

All on `add-ai-factory-twins` at `8a5be8a`:

- `GPU/backend/app/main.py`: `GET /api/live/sessions/{id}/events.csv`, a
  server-side export of live GPU events only.
- `twinkit/units.py`: `OUTPUT_SUFFIXES` maps field-name suffixes to units
  (`_w` → W, `_c` → °C, `_pct` → %, `_cfm` → CFM, `_rpm` → 1/min and about
  90 more); `check_engine` checks each output field against the unit its
  name promises.
- `packages/twin-ui/src/staticApi.ts`: the static site runs each engine in
  the browser and returns the same JSON as the backend, so the frontend
  always holds the full trace.
- Physics twins keep their trace in `App.tsx` state (e.g. PhysicsXR,
  PhysicsResilience); none offers a download. `TWIN_IMPROVEMENTS.md` asks
  for SVG and stencil export of the drawings, a different feature.

## Proposed design

### Units on the frontend, generated from the one source

A script `tools/export_unit_suffixes.py` writes
`packages/twin-ui/src/unitSuffixes.json` from `OUTPUT_SUFFIXES`, converted
to the camelCase form the JSON uses (`_w` matches a key ending in `W`
after a lower-case letter, `_pct` matches `Pct`, and so on). A pytest fails
if the JSON is stale, so the two tables cannot drift.

### `traceToCsv` in twin-ui

```ts
export function traceToCsv(
  trace: Record<string, unknown>[],
  opts?: { columns?: string[]; meta?: Record<string, string> },
): string
```

- Columns: the union of scalar keys (number, boolean, string) in the first
  state, in the state's key order; nested objects such as `regionTemps`
  are flattened one level (`regionTemps.cpu-0`) and arrays are skipped with
  a note in the metadata.
- Header: `snake_case_name [unit]`, with the unit looked up by longest
  matching suffix; columns with no unit get no bracket.
- Metadata: leading `#` comment lines with the twin name, scenario id,
  engine version or commit, the page's reading level and the date; most
  spreadsheet tools skip or show them.
- Escaping per RFC 4180 (quotes doubled, fields with commas, quotes or
  newlines quoted); numbers written with `String(n)` so no precision is lost
  or invented; booleans as `true`/`false`.
- A `DownloadCsvButton` component that builds a `Blob` and triggers a save
  as `<twin>-<scenario>.csv`.

### Rollout

Add the button to each Physics twin's toolbar in one change (they share the
twin-ui shell), then to any other twin that returns a `SimState[]` trace.

## Implementation steps

1. `tools/export_unit_suffixes.py` and the JSON; pytest that regenerates
   and compares.
2. `traceToCsv` and `DownloadCsvButton` in `packages/twin-ui`, exported from
   `index.ts`.
3. Vitest: header units for `fanPowerW`, `cpuTempC`, `foulingPct`; RFC 4180
   escaping of a string with a comma and a quote; flattening of
   `regionTemps`; round trip of a 1,000-row trace parsed back to the same
   numbers; a field with no known suffix gets no unit.
4. Wire the button into the 16 Physics twins' toolbars; check bundle budgets
   (`budgets.json`) still pass.
5. One line in each twin's README and in the course's lab instructions.

## Acceptance criteria

- On PhysicsXR's default run, the downloaded file opens in a spreadsheet
  with one row per tick, `fan_power_w [W]` and `fouling_pct [%]` headers,
  and values equal to the trace's.
- Every unit in every header of every Physics twin's default CSV comes from
  `OUTPUT_SUFFIXES`; the staleness test passes.
- The button works on the static site with the backend stopped.
- Bundle budgets pass; no Physics engine file changes.

## Effort estimate with reasoning

**M (3 to 5 hours).** One small pure function with thorough tests, one
generated table with a staleness check, and a one-line toolbar change
repeated across twins that share a shell.

## Risks

- A suffix match can mislabel a field whose name happens to end like a unit
  (`..._m` for a count). The units check already forces names to mean what
  they say; any exceptions found during rollout get renamed or listed in an
  explicit override table with a test.
- Large traces (hundreds of thousands of rows) make large files; the button
  shows the row count and size before saving.

## Status history

- 2026-12-06: Proposed. `twinkit/units.py`, `packages/twin-ui/src/staticApi.ts`,
  `GPU/backend/app/main.py` and the Physics twins' frontends read on
  `add-ai-factory-twins` at `8a5be8a`; both branches searched for CSV and
  download code.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twin-ui src/csv.ts, components/runtools and tools/export_unit_suffixes.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
