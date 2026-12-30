# The thermal-restriction matrix (`twinkit/restrictions.py`)

Dell prints the same kind of table for every PowerEdge server: which parts are supported at which ASHRAE or edge class, with which fan or heat sink, how hot a part may run, and how far each class's ceiling falls with altitude. A server twin transcribes those tables into one shared type and calls the functions below. It does not write its own rule engine. Added by DCI-110 on 2026-12-09.

## The type

| Name | What it holds |
|---|---|
| `EnvClass(id, min_c, max_c, derate_above_m, derate_m_per_c, table)` | One environmental class, its sea-level range, where derating starts, its own altitude slope, and the table it was read from |
| `Cell(verdict, note, table)` | One printed cell: `std`, an air restriction, `liquid`, `not-supported`, or a `max:<°C>` ceiling, with the manual's footnote as a note and the table it was read from |
| `Matrix(product, source, classes, parts, ceilings, fan_tiers)` | The product's tables: part → class → cell, plus per-part temperature ceilings |

## The functions

- `build_verdict(matrix, parts, class_id, altitude_m=0)` returns the strictest cell over a build's parts at one class, the part that binds, and its table.
- `build_ceiling(matrix, parts, altitude_m=0)` returns the highest inlet temperature the tables support for a build, and which part or class sets it. Each candidate is derated with its own slope before the lowest is taken, so the binding part can change with altitude.

## Two rules

1. **Every cell and every class names its source table.** An empty `table` is not allowed; `twinkit.testing.assert_matrix_sourced` fails on one. A figure that was not read from the manual does not go in a cell.
2. **The altitude slope is a field of the class, never one constant.** The R6725's manual gives 300 m per degree for all three classes. The XR7620's guide gives a different slope for each. The reviewer fills it in per class either way.

Footnotes are not modelled as logic. A condition such as "processors of 185 W or less" is the cell's `note`, and a product whose tables split by chassis side carries one matrix per side.

One assumption lives in `slope_class` and nowhere else: where a part's ceiling is a temperature and the manual gives altitude slopes only for classes, the ceiling is derated with the slope of the class it falls in, and the result is marked `assumed`.

## The worked example: PowerEdge R6725

`DellPowerEdgeR6725/backend/app/matrix.py` holds `RESTRICTIONS`, the twin's transcribed tables as a `Matrix`, and `verdict()` is an adapter over `build_verdict`. The twin's API and all 480 of its verdicts are what they were before the shared type (`test_every_one_of_the_480_verdicts_is_what_it_was_before_the_shared_type`). The altitude slopes were re-read from Tables 27 to 29 of the Rev. A06 manual in a mirror copy; Dell's own copy refuses automated readers.

## Tests a twin's suite should call

- `assert_matrix_sourced(matrix)`: no cell or class without a table.
- `assert_presets_judged(...)`: every preset build gets a verdict from the matrix.
- `assert_derate(matrix, cases)`: the altitude arithmetic at stated points.

Each has negative cases in `twinkit/tests/test_testing_negative.py`; a new rule in a shared helper needs one or the mutation test fails.

## Who uses it

- `DellPowerEdgeR6725` (migrated).
- `PhysicsXR`'s XR7620 platform (`backend/app/xr7620_rules.py`). The figures are the Installation and Service Manual's, read in a browser on 2026-12-29 with the merged cells as drawn; no cell is inferred any more.
- Built on it from the start (2026-12-10): `DellPowerEdgeR360`, `DellPowerEdgeR470`, `DellPowerEdgeR660xs`, `DellPowerEdgeR760xd2`, `DellPowerEdgeR760xs`, `DellPowerEdgeR7625` and `DellPowerEdgeXR5610`. Most read Dell's tables through the manual's web pages; each README says which cells were read by eye and which through a summarising fetch.
- Built on it from the start (2026-12-19): `DellPowerEdgeR860`. `DellPowerEdgeR6615` (2026-12-29), read in a browser with the merged cells as drawn.
- `DellPowerEdgeR6715`, `DellPowerEdgeT160`, `DellPowerEdgeT560`, `DellPowerEdgeR570` and `DellPowerEdgeXE7740` are not migrated. Each has a pointer in its `CLAUDE.md` for the next change that touches its thermal rules.
