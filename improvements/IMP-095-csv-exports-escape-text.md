# IMP-095 Quote GPU's recording CSV and neutralise formula text in both CSV exports

- **Category:** Security
- **Visual:** no
- **Priority:** P3
- **Effort:** S (<2 h)
- **Scope:** `GPU/backend/app/main.py`, `packages/twin-ui/src/csv.ts`

## Problem
`live_events_csv` builds each row with an f-string and writes `s.kernel` unquoted. The kernel name is free text from whoever posts the event or imports a recording.

Posting a launch whose kernel is `=HYPERLINK("http://x"),a` followed by a newline and `b` produced:

```
kernel,tMs,elapsedMs,occupancyPct,source
=HYPERLINK("http://x"),a
b,5.335,,,probe
```

The row is split in two, the columns shift, and a spreadsheet would evaluate the first cell as a formula. An ordinary C++ template name such as `matmul<float, 8>` also contains a comma and shifts the columns.

The shared exporter is better: `csvField` in `packages/twin-ui/src/csv.ts` quotes commas, quotes and line breaks. It does not treat a leading `=`, `+`, `-` or `@` in a text value specially.

## Proposed change
Build GPU's CSV with the standard `csv` module into a string buffer. In both exporters, prefix a single quote to a text cell that begins with `=`, `+`, `@`, tab or carriage return, or with `-` when the cell is not a number. Numbers are left alone, so negative values stay numeric.

## Implementation steps
1. Rewrite the row building in `live_events_csv`.
2. Add a tiny `safe_text` helper there.
3. Apply the same rule in `csv.ts` for string values only, leaving headers and numbers as they are.
4. Add a backend test with a comma, a quote, a newline and a leading `=`, and a TypeScript test beside the existing csv tests.
5. Reject control characters in `KernelLaunchEvent.kernel` and cap its length, since no real kernel name needs them.

## Acceptance criteria
- Python's `csv.reader` reads the export back into exactly five columns per row.
- The kernel cell for the case above starts with `'=`.
- A kernel named `matmul<float, 8>` round-trips as one cell.
- Existing exports of the 17 scenario apps are unchanged for their current data.

## Risks
A consumer that expects the raw name will see the added quote for the rare name beginning with these characters. Length and character limits on `kernel` would reject an old recording that breaks them, so apply the check at ingest, not at replay.
