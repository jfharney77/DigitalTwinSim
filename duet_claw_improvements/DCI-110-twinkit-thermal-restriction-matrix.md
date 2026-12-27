# DCI-110 One thermal-restriction matrix in twinkit: lift R6725's transcribed tables into a shared type, so six proposed server twins fill in a table instead of each writing a rule engine, and every cell carries its table number

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

Dell publishes the same kind of table for every PowerEdge server: which
processors, GPUs, drives, DIMMs and optics are supported at which ASHRAE or
edge class, with which fan or heat sink, and how far each class's ceiling
falls with altitude. `DellPowerEdgeR6725/backend/app/matrix.py` transcribes
one of these carefully (data plus a pure `verdict()`), and the R6715, T160,
T560, R570 and XE7740 twins each encode parts of their own in engine code.
Six items in this catalog (DCI-057 HS5610, DCI-067 R670, DCI-082 R470,
DCI-097 R760xd2, DCI-102 R360, DCI-107 XR7620) each plan "the rule table
first". This item lifts R6725's approach into `twinkit/restrictions.py`: one
typed matrix, one verdict function, per-class altitude slopes, and a test
helper that checks every cell has a source table and every preset build gets
a verdict. Each new server twin then transcribes a table and calls the
shared code.

## Motivation

- Six proposed twins will otherwise write six rule engines with six sets of
  bugs. The rules are the same shape: a part's ceiling by class, a class's
  range, an altitude slope, a fan tier, "not supported" and "not listed".
- Per-class slopes are easy to get wrong. The XR7620 technical guide gives
  four different slopes (1 °C per 300 m for A2, 175 m for A3, 125 m for A4,
  80 m for its edge classes). R6725's `matrix.py` applies one slope,
  `DERATE_M_PER_C = 300`, to A2, A3 and A4, citing its manual's Tables 27 to
  29. That may be what the R6725 manual says; it should be re-read, and a
  shared type makes the slope a per-class field that a reviewer must fill in
  rather than a single constant.
- A shared verdict lets a later view compare servers ("which of these boxes
  runs this GPU at 40 °C?"), which none of the per-twin encodings allow.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellPowerEdgeR6725/backend/app/matrix.py` (248 lines): `Cpu`, `Chassis`,
  `Ashrae` named tuples; `MATRIX` rows as fan-tier strings by processor
  group and storage configuration; five verdict kinds (standard, air
  restricted, liquid required, not supported, not listed); `verdict(cpu,
  chassis, ashrae)`, `class_limit`, `conditions`, `all_verdicts`;
  `DERATE_ABOVE_M = 900`, `DERATE_M_PER_C = 300`, `RESTRICTED_INLET_C = 30`;
  an AST purity check in `tests/test_matrix.py`; `sources.json` and
  `VERIFICATION.md`.
- `DellPowerEdgeR6715`, `DellPowerEdgeT160`, `DellPowerEdgeT560`,
  `DellPowerEdgeR570` and `DellPowerEdgeXE7740` mention ASHRAE classes or
  restrictions in their engine or catalog code (10, 21, 5, 3 and 4 matches);
  each has its own representation.
- `twinkit/` has shared models, testing helpers (`testing.py`), golden
  digests, labs, leveling and sources checks, but no restriction type.

## Proposed design

### Types (`twinkit/restrictions.py`, pure)

```python
class EnvClass(NamedTuple):
    id: str              # "A2", "A3", "A4", "Edge1", "Edge2", ...
    min_c: float
    max_c: float
    derate_above_m: int  # usually 900
    derate_m_per_c: int  # per class, from the manual
    table: str           # e.g. "Table 27"

class Cell(NamedTuple):
    verdict: str         # "std" | "fan:<tier>" | "heatsink:<kind>" | "air-restricted"
                         # | "liquid" | "max:<°C>" | "not-supported" | "not-listed"
    note: str            # conditions such as "CPU ≤ 185 W"
    table: str           # source table, required

class Matrix(NamedTuple):
    product: str
    source: str          # document title, revision, date
    classes: tuple[EnvClass, ...]
    parts: dict[str, dict[str, Cell]]   # part id -> class id -> cell
    ceilings: dict[str, Cell]           # part id -> "max:<°C>" cells
```

### Functions

- `class_max_c(cls, altitude_m)`: `max_c − max(0, alt − derate_above_m) /
  derate_m_per_c`.
- `build_verdict(matrix, parts, cls_id, altitude_m)`: the strictest cell
  over the build's parts, with the binding part and its table.
- `build_ceiling(matrix, parts, altitude_m)`: the highest class (or the
  lowest part ceiling) the build supports, derated, with the binding part.
  Where a part's ceiling is a temperature, the slope of the class whose
  range contains it is applied, and the result says so (the DCI-107
  assumption, in one place).

### Test helpers (`twinkit/testing.py`)

- `assert_matrix_sourced(matrix)`: every cell and class has a non-empty
  table; no cell outside the declared classes.
- `assert_presets_judged(matrix, presets)`: every preset build gets a
  verdict that is not "not-listed", or is listed in an allow-list with a
  reason.
- `assert_derate(matrix, cases)`: pinned (class, altitude, expected)
  triples.

### Migration

- R6725: express `MATRIX` as a `twinkit` `Matrix` behind its existing
  `verdict()` (the twin's API and every trace unchanged), with the per-class
  slopes re-read from its manual's Tables 27 to 29. If the manual does give
  300 m for all three, the test pins that; if not, the R6725 digest changes
  and the fix is recorded in its `VERIFICATION.md`.
- The other five existing twins are not migrated in this item; each gets a
  one-line pointer in its CLAUDE.md for the next change that touches its
  rules.
- DCI-107 (XR7620) is the first new consumer and the type's acceptance
  test: its six-row worked table comes out of `build_ceiling`.

## Implementation steps

1. Write `twinkit/restrictions.py` with the three types and three functions,
   AST-checked pure, with unit tests on a toy matrix (strictest cell wins;
   not-listed propagates; per-class slopes; altitude at 900 m gives no
   derate).
2. Add the three test helpers to `twinkit/testing.py` with negative tests
   (a cell without a table fails; a preset that is not listed fails).
3. Re-read the R6725 manual's Tables 27 to 29 for the slopes, then wrap
   R6725's `MATRIX` in a `Matrix`; keep `verdict()` as a thin adapter; run its
   suite and golden digest.
4. Document the type in `docs/` with the R6725 example and the rule that a
   cell without a table number is not allowed.
5. Add the CLAUDE.md pointers to the five other server twins.

## Acceptance criteria

- `twinkit` tests pass, including the negative tests.
- R6725's suite passes with its traces unchanged, or with a recorded,
  sourced change to the altitude slope.
- A toy XR7620 matrix with Table 51 and 54 cells reproduces DCI-107's
  sea-level ceilings.

## Effort estimate with reasoning

M (about 5 to 6 hours): a small pure module with tests, two test helpers and
one migration behind an unchanged API. Re-reading one manual table set is the
only external dependency.

## Risks

- Dell's tables are not perfectly regular (footnoted conditions, combined
  cells, separate front- and rear-accessed tables). The `note` field and
  allowing several matrices per product absorb that; the type should not try
  to model every footnote as logic.
- Migrating R6725 risks a silent change to a finished twin. The thin adapter
  and its existing golden digest guard that.
- Applying class slopes to part ceilings is an assumption. Putting it in one
  function makes it visible and easy to change when a manual says otherwise.

## Status history

- 2026-12-08: Proposed. `DellPowerEdgeR6725/backend/app/matrix.py`, its
  tests and engine read on `8a5be8a`; restriction-related code counted in
  five other server twins; the XR7620 slopes from its technical guide Rev.
  A03, read for DCI-107.
- 2026-12-08: Approved. John wrote "Approve DCI-106, 107 108 109 110" in
  the channel at 23:31 UTC; moved to P1 at the top of the build list.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/restrictions.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
