# DCI-060 Ask the twin: check that every number an answer quotes is in the step it cites

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-05

## Summary

`twinkit/ask.py` (spec 31, John's `dd881af`) checks an answer's citations
exist and warns when a figure is quoted without the word "illustrative".
It does not check that the figure is *right*: an answer can cite
`[step 7]` and quote a number step 7 does not contain, and pass. This item
adds a deterministic grounding check that reads each quoted quantity, finds
the steps or sources its sentence cites, converts units, and decides
whether the number is there, is a simple derivation of numbers that are
there (a difference, a ratio, a percentage), sits in a different step than
the one cited, or appears nowhere. The result becomes three new flag codes
in `check_answer`, and `scripts/eval_ask.py` reports them, so the live
evaluation John has not run yet measures accuracy as well as citation form.

## Motivation

- The commit message says "The live evaluation has not been run." When it
  is, the pass rule is "cites at least one existing step and no missing
  one". A fluent wrong number with a valid citation is the failure that
  matters most to a reader, and it is the one that rule cannot see.
- The data to check against is already in hand: `build_context()` walks
  every step's numeric figures to write the prompt. Keeping them as data
  costs nothing.
- The check is offline and deterministic, so it runs in CI with fixtures
  and no API key.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `twinkit/ask.py`: `AskContext(text, step_ids, step_labels, source_ids)`;
  `build_context()` writes each step as `figures (illustrative unless a
  source states them): key=value; ...` and then discards the values.
  `check_answer()` flags `unknown_step`, `unknown_source`, `no_citation` and
  `unlabelled_figure` (one regex, `_FIGURE`, for "a number with a unit
  somewhere").
- `scripts/eval_ask.py`: twelve questions over three pilots
  (`DellPowerStore`, `DellPowerEdgeR760`, `DellIR7000`); pass = a citation
  to an existing step and none to a missing id.
- `twinkit/tests/test_ask.py`: citation parsing and flag tests; no number
  checks.
- Not covered by any DCI item or future_enhancements spec (31 stops at
  citations).

## Proposed design

### Data kept

`AskContext` gains `step_figures: Mapping[int, tuple[Figure, ...]]` and
`source_figures: Mapping[str, tuple[Figure, ...]]`, built in the same loops
that write the prompt, where

```python
@dataclass(frozen=True)
class Figure:
    key: str          # "itLoadWatts", or "description" for prose numbers
    value: float      # in the base unit of `unit`
    unit: str | None  # "W", "s", "L/min", "%", "°C", "V", "A", "GB" or None
```

Units of trace fields come from a suffix table applied to the camelCase
key (`Watts`/`W` → W, `Kw` → kW, `Seconds`/`S` → s, `Ms` → ms, `Hours`/`H`
→ h, `Lpm` → L/min, `Pct`/`Percent` → %, `C` → °C, `Gb`/`Tb` → GB/TB,
`Volts`/`V`, `Amps`/`A`); a key with no known suffix keeps `unit=None` and
is matched on value alone. Numbers inside a step's description are parsed
with the same quantity reader as answers. Catalog and anatomy stats are
parsed the same way under their source ids.

### Reading the answer

1. Split into sentences on `.`, `!` or `?` followed by whitespace, not
   inside a number (`19.2`).
2. A sentence's evidence is the step and source citations in it; a
   sentence with none borrows the next citation in the same paragraph (the
   prompt asks for citations at the end of the sentence they support).
3. Quantities: `number (unit)?` where number is `\d{1,3}(,\d{3})+|\d+`
   with optional `.\d+`, and unit is from the normalisation table (W, kW,
   MW, %, ms, s, minutes, hours, L/min, lpm, °C, V, A, GB, TB, and their
   words). Skipped: numbers inside citation brackets, step labels quoted
   verbatim, years 1900 to 2099 with no unit, list markers.
4. Hedges (`about`, `roughly`, `around`, `~`, `nearly`) widen the
   tolerance as below.

### Deciding

For a quoted value `q` with `d` decimal places in unit `u`, and a candidate
figure `x` converted to `u`:

- **Exact within rounding:** `|x - q| <= 0.5 * 10^(-d)`. "19 kW" matches
  19,210 W; "19.2 kW" matches it; "19.3 kW" does not.
- **Hedged:** with a hedge word, also accept `|x - q| <= 0.02 * |q|`.
- Unitless quotes and unitless figures compare by value only; a unit
  mismatch that cannot convert (W against L/min) never matches.

Classification of each quantity, first rule that holds:

1. `grounded`: a figure of a cited step or source matches.
2. `derived` (information, not a fault): `q` matches `a - b`, `a + b`,
   `a / b` or `100 · a / b` for figures `a`, `b` of the cited steps (all
   ordered pairs; under 60 figures per step, so at most a few thousand
   checks).
3. `figure_in_other_step` (caution): it matches a figure of some other step
   of the trace. The answer cited the wrong step.
4. `figure_not_in_cited_step` (caution): nothing matches anywhere.

Only 3 and 4 become flags. A quantity in a sentence that calls it
illustrative and cites nothing is reported `unchecked`, not flagged.

### Worked example on `DellIR7000`'s trace

The default trace (computed while writing this spec) has, at step 5,
`itLoadWatts=60000, liquidWatts=55000, airWatts=5000, flowLpm=90`, and at
step 7, `itLoadWatts=264000, liquidWatts=240000, airWatts=24000,
flowLpm=395`. For the answer

> At full load the rack carries 264 kW [step 7]. About 91 % of it leaves
> through the liquid loop [step 7]. The rear door takes 26 kW of air heat
> [step 7]. The pumps reach 395 L/min as the load arrives [step 5].

the check gives: 264 kW grounded (`itLoadWatts`); 91 % derived
(100 × 240,000 / 264,000 = 90.9, inside the hedged and rounding windows);
26 kW `figure_not_in_cited_step` (24 kW is the air figure);
395 L/min `figure_in_other_step` (step 5 has 90 L/min; 395 is step 7).
These four sentences are the core test fixture.

### Reporting

- `check_answer()` returns the new flags with `detail` naming the quoted
  text and, for `figure_in_other_step`, the step that has it.
- `ask_twin()`'s response gains `figures: [{text, status, step?, key?}]` so
  the AskPanel can underline a flagged number (a later, optional UI step;
  the panel already lists flags).
- `eval_ask.py` prints, per twin, quantities checked, grounded, derived and
  flagged, and fails a question under `--strict` on any flag.

## Implementation steps

1. Add `Figure`, the suffix table and the quantity reader to `twinkit/ask.py`
   (or a sibling `ask_numbers.py` imported by it); keep `build_context()`'s
   prompt bytes identical, which `test_ask.py` can pin.
2. Write the classifier and wire it into `check_answer()`.
3. Tests: the four-sentence fixture above against `DellIR7000`'s real trace;
   unit conversions (W/kW/MW, ms/s/min/h, GB/TB); the rounding and hedge
   windows at their edges; derived pairs; years and step numbers ignored;
   a sentence that borrows the next citation.
4. Extend `eval_ask.py`'s report and `--strict` rule.
5. Run the dry-run evaluation to confirm requests are byte-identical.

## Acceptance criteria

- The worked example classifies exactly as stated.
- `build_context()`'s prompt text is unchanged for all three pilots
  (compare before and after).
- No new flag fires on any answer in `test_ask.py`'s existing fixtures
  unless the fixture's number is wrong, in which case the fixture is fixed
  and the commit says so.
- `eval_ask.py --dry-run` still needs no key and sends nothing.

## Effort estimate with reasoning

M, about 5 to 6 hours: the reader and the classifier are a page each, the
unit table is small, and the test fixture comes from a real trace. Most
time goes to edge cases in the number reader (thousands separators,
decimals at sentence ends, ranges such as "30 to 40 °C").

## Risks

- Ranges and approximations in prose ("between 30 and 40 °C") need both
  ends read; treat each end as its own quantity.
- A derived value can match by coincidence when a step has many figures.
  Report it as information, never as proof, and keep the pair list small.
- Field-name suffixes are a convention, not a contract; a key that breaks it
  falls back to value-only matching, which is looser but never wrong-unit.

## Status history

- 2026-12-05: Proposed after John's `dd881af` added Ask the twin. The
  worked example's figures were read from `DellIR7000`'s default trace on
  `add-ai-factory-twins` while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/ask_numbers.py (ground_answer) and its tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
