# DCI-275 One 80 PLUS table in twinkit: eight twins carry their own supply-efficiency curves, and two of them disagree with their own labels (PhysicsClient's "Gold-class" curve is Platinum's 90 / 92 / 89 %, and PhysicsCompute's and PhysicsXR's "Titanium-class" curves give 94 % at full load where Titanium's 230 V redundant minimum is 91 %), so the grades become one cited table and each twin names a grade, an input voltage and its own light-load estimate

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-13

## Summary

Supply efficiency turns DC load into wall power in at least eight twins,
and each carries its own copy of the curve. Read on
`add-ai-factory-twins` (`5f368ec`):

| Twin | Where | Label | Certified points used | Below 20 % |
|---|---|---|---|---|
| DellPowerEdgeR760Thermal | `constants.py` | Titanium, 230 V redundant | 90 (10 %), 94, 96, 91 | 0 %: 85 (estimate) |
| DellIDRAC | `prognostics.py` | copied from R760Thermal | same | same |
| PhysicsMX7000 | `constants.py` | Platinum, 230 V | 90, 94, 91 | 0 %: 85, 10 %: 88 |
| DellPowerEdgeT160 | `engine.py` | Dell's Table 27, 115 V | Bronze 82, 85, 82; Platinum 90, 92, 89 | not modelled |
| DellProMaxTowerT2 | `engine.py` | Platinum, 115 V | 90, 92, 89 | 0 %: 70, 5 %: 78, 10 %: 85 |
| PhysicsClient | `constants.py` | "80 Plus Gold-class approximation" | 90, 92, 89 | 0 %: 80, 10 %: 87 |
| PhysicsCompute | `constants.py` | "Titanium-class approximation" | 94, 96, **94** | 0 %: 85, 10 %: 90 |
| PhysicsXR | `constants.py` | "Titanium-class approximation" | 94, 96, **94** | 0 %: 85, 10 %: 90 |

(Points are at 20, 50 and 100 % load unless marked. PhysicsDisplay uses
one 0.88 scalar for a monitor's internal board, which is a different
device and stays as it is.)

Three things are wrong or unexplained:

1. **PhysicsClient's label.** Its points (90 / 92 / 89) are the 80 PLUS
   Platinum 115 V internal minimums, which DellPowerEdgeT160 reads from
   Dell's own Table 27 and DellProMaxTowerT2 quotes. Gold at 115 V is
   usually quoted as 87 / 90 / 87 (to read from the programme's table in
   step 1). Either the label or the curve is wrong.
2. **The "Titanium" full-load point.** R760Thermal uses Titanium's
   230 V redundant minimum of 91 % at 100 % load; PhysicsCompute and
   PhysicsXR use 94 % for the same grade. A minimum cannot be
   approximated by a figure above it without saying the supply beats
   its certificate.
3. **Light load.** Below 20 % (the region the T2's idle step and every
   lightly loaded redundant pair live in) the eight curves give 70, 80
   or 85 % at zero load, all estimates, none cited.

This item replaces the copies with one table in `twinkit`, in the
pattern of DCI-125's coolant table: each twin names a grade, an input
(115 V internal, 230 V internal, 230 V redundant) and its own light-load
points with a source or an `estimated` flag, and a test fails when a
twin's certified points do not equal the table's row.

## Motivation

DCI-015 checks that the same product has the same number across twins;
nothing checks that the same **standard** has the same number. Wall
power, cooling load and carbon figures all pass through this curve, so a
mislabelled grade silently changes every downstream counter. The fix is
cheap, and it makes the next twin's supply a one-line choice instead of
a sixth hand-typed curve.

## Current state

See the table above. `twinkit/` has `units.py`, `models.py`,
`testing.py` and no supply module. `compose/executors.py` lists
`PSU_EFFICIENCY_CURVE` among estimated constants by name.

## Proposed design

`twinkit/psu.py` (pure):

```python
Grade = Literal["bronze", "silver", "gold", "platinum", "titanium"]
Input = Literal["115v-internal", "230v-internal", "230v-redundant"]

CERTIFIED: dict[tuple[Grade, Input], dict[float, float]]
# e.g. ("platinum", "115v-internal"): {0.20: 0.90, 0.50: 0.92, 1.00: 0.89}
#      ("titanium", "230v-redundant"): {0.10: 0.90, 0.20: 0.94, 0.50: 0.96, 1.00: 0.91}
SOURCE: str   # the 80 PLUS programme's published requirements table, with read date

class SupplyCurve(NamedTuple):
    grade: Grade
    input: Input
    light_load: tuple[tuple[float, float], ...]   # below the first certified point
    light_load_source: str
    light_load_estimated: bool
    above_minimum: dict[float, float] | None = None  # a twin that models a supply
                                                    # better than its certificate says so here

def efficiency(curve: SupplyCurve, load_fraction: float) -> float: ...
```

Each twin's curve becomes one `SupplyCurve(...)` line; its
`psu_efficiency` / `efficiency` function calls `twinkit.psu.efficiency`.
PhysicsCompute and PhysicsXR either drop to 91 % at full load or move
their 94 % into `above_minimum` with a reason; PhysicsClient either
relabels to Platinum or adopts Gold's row. Which one is a choice about
the twin's story, so the spec leaves it to the builder and the test only
demands that label and points agree.

## Implementation steps

1. Read the 80 PLUS programme's current requirements table (CLEAResult)
   for all five grades at the three inputs and record it in
   `twinkit/psu.py` with the read date. The rows quoted here are from
   Dell's T160 manual (Bronze and Platinum at 115 V) and from the twins'
   own comments; the rest are to be read, not recalled.
2. Write `twinkit/psu.py` and `twinkit/tests/test_psu.py`: interpolation
   matches each twin's current function on a 101-point grid where the
   twin is already right; the table's rows are monotone in grade.
3. Port the eight twins (R760Thermal, IDRAC, MX7000, T160, Tower T2,
   PhysicsClient, PhysicsCompute, PhysicsXR). For PhysicsClient,
   PhysicsCompute and PhysicsXR the golden digests change; record why
   in each twin's VERIFICATION or MODEL notes.
4. `twinkit/testing.py`: an `assert_supply_curve_certified` helper that
   every twin's test suite calls on its curve.
5. Add the light-load points to DCI-050's sensitivity sweep, since they
   are the estimates that most often decide idle wall power.

## Acceptance criteria

- No twin defines its own certified points; `git grep` for
  `PSU_EFFICIENCY_CURVE` finds only `SupplyCurve` declarations.
- Every twin's label equals its points, by test.
- Any point above the certified minimum lives in `above_minimum` with a
  source or a stated reason.
- Golden digests change only in the three twins named above, each with
  a note.

## Effort estimate with reasoning

M (about 5 to 6 hours): one small module, one table to read from the
source, and eight mechanical ports; the three twins whose numbers
change need their narration and goldens checked.

## Risks

- Changing PhysicsCompute's and PhysicsXR's full-load point moves their
  wall-power and cooling counters by about 3 % at full load; any copy
  that quotes those numbers must be re-read.
- 80 PLUS grade rows differ by input and by redundant versus
  non-redundant; picking the wrong input is the same error in a new
  place. The `Input` field makes the choice visible.

## Status history

- 2026-12-13: Proposed (08:00 ET slot). Curves read from the eight
  twins' source at `add-ai-factory-twins` (`5f368ec`). Gold's 115 V row
  (87 / 90 / 87) and Titanium's 115 V row are recalled, not read, and
  are listed as "to read" in step 1.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** Built on HarneyHome, with T160 and ProMaxSlim now on the shared table. Still missing: moving PhysicsClient, PhysicsCompute and PhysicsXR to it, which would change served numbers and waits on John. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** All eight twins read `twinkit/eightyplus.py`.
  PhysicsCompute and PhysicsXR gain `psuCurve: "certified"` (91 % at full load)
  and PhysicsClient `psuClass: "gold"` (87 / 90 / 87 % at 115 V), each off by
  default, and step 5 is built: the estimated light-load points are in the
  DCI-050 sweep. The defaults are decision 2 in `MERGE_SUMMARY.md` and are
  unchanged.
