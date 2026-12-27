# DCI-100 When the map's words make a claim about the trace, test it: "coolest", "hottest", "throttles first" and "sets the fans" checked against the engine's own runs

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-07

## Summary

Many twins' anatomy, tour and use-case text makes claims about what the
simulation will show: this seat gets the coolest air and throttles last,
that tray is the hottest, the hottest sled sets the fan speed for all.
Nothing checks those sentences against the engine, and at least one is
already wrong: PhysicsCompute's map calls GPU 5 "an early seat in the
airstream — coolest air, last to throttle", while the engine preheats it
by 4.4 °C and it is the fifth-coolest of eight cards. This item adds a
small, typed `Claim` next to such sentences and one shared test that runs
the named scenario and checks the claim on the trace, plus a lint that
lists superlatives in region text that carry no claim yet.

## Motivation

The twins teach through words on the map as much as through numbers.
DCI-015 checks that the same product has the same facts across twins and
DCI-060 checks that Ask-the-twin answers quote numbers that exist. Neither
checks that a sentence describing behaviour matches the behaviour. A
refactor of preheat order, a new controller (DCI-098) or a recalibration
can silently turn a true sentence false, and the reader trusts the
sentence.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- Ordering words ("coolest", "hottest", "first to throttle", "last to
  throttle", "throttles first") appear in the anatomy, tour, use-case or
  preset text of 13 backends, among them `PhysicsCompute`,
  `PhysicsMX7000`, `DellPowerEdgeC6600`, `DellPowerEdgeXE9685L`,
  `DellPowerEdgeXR9700`, `DellAlienwareArea51` and `DellIR7000`.
- Of those, the physics engines (`PhysicsCompute`, `PhysicsMX7000`) emit
  per-region temperatures and clocks, so their claims can be checked
  directly; the narrated twins' claims mostly paraphrase Dell's documents
  and are out of scope for a trace test.
- Example of a false claim: `PhysicsCompute/backend/app/anatomy.py`
  describes `i % 4 == 0` seats (GPU 1 and GPU 5) as early seats with the
  coolest air; `engine.py` sets `preheat = p × 1.1 °C` over all eight
  positions. In the `positional` guided scenario at t = 300 s, GPU 5 runs
  88.4 °C against GPU 1's 84.0 °C, and the two throttled cards are GPU 7
  and GPU 8.
- Example of a true claim worth pinning: `PhysicsMX7000`'s engine picks
  `hottest = max(occupied, key=t_sled)` for the fan controller, matching
  its anatomy text that the hottest sled sets the speed.
- `twinkit/testing.py` already provides `assert_trace_invariants`,
  `TraceProfile` and golden-digest helpers used by every engine's tests.

## Proposed design

1. **A claim type in `twinkit`.**

   ```python
   @dataclass(frozen=True)
   class Claim:
       kind: Literal["coolest", "hottest", "first_to_throttle",
                     "last_to_throttle", "sets_fans", "warmer_than"]
       subject: str                 # region id, e.g. "gpu-4"
       among: tuple[str, ...]       # comparison set, e.g. the eight GPUs
       scenario: str                # guided scenario id that shows it
       window: tuple[float, float]  # seconds (or ticks) over which it holds
       text_ref: str                # the region/tour id whose words it backs
   ```

   Regions and tour steps may carry `claims: list[Claim]`; the API does
   not change shape (claims are backend-only metadata, not sent to the
   frontend unless a later item wants to show "checked" badges).
2. **One shared test.** `twinkit.testing.assert_claims(anatomy, presets,
   simulate)` runs each claim's scenario once (cached per scenario),
   evaluates the predicate on `region_temps` and the clock or throttle
   fields over the window, and fails with the sentence, the scenario and
   the offending values.
3. **A lint, not a gate, at first.** `tools/claim_lint.py` lists every
   region, tour or use-case string containing an ordering word with no
   claim attached, with an allowlist for sentences that quote Dell rather
   than describe the trace. It prints a count in CI; it becomes a gate
   once the physics twins are clean.
4. **First claims.** PhysicsCompute: GPU 1 coolest and last to throttle,
   GPU 8 first to throttle (`positional`); supply-side tray coolest on the
   liquid rack. PhysicsMX7000: the hottest sled sets the fans. The GPU 5
   sentence is the first failure the test will report.

## Implementation steps

1. Add `Claim` and `assert_claims` to `twinkit/testing.py` with unit tests
   on a toy engine (one passing and one failing claim of each kind).
2. Write `tools/claim_lint.py` with its allowlist file and a test that the
   lint finds the known sentences.
3. Attach claims in `PhysicsCompute` and `PhysicsMX7000`; run the test;
   record the GPU 5 failure.
4. Fix the GPU 5 sentence (or the engine's preheat order, if John prefers;
   see DCI-096) in a separate commit, so the test goes green with a
   reviewed change rather than an edited test.
5. Extend to the other physics engines with per-region temperatures
   (R760Thermal, PhysicsXR, PhysicsCDU) as their text is reviewed.

## Acceptance criteria

- `assert_claims` fails on today's GPU 5 sentence with a message naming
  the sentence, the `positional` scenario, and GPU 5's 88.4 °C against
  GPU 1's 84.0 °C.
- Every ordering sentence in PhysicsCompute and PhysicsMX7000 region text
  either carries a passing claim or is on the allowlist with a reason.
- Claims add no field to any API response and change no trace or digest.
- The lint runs in CI and prints the remaining unclaimed sentences across
  the repo.

## Effort estimate with reasoning

M, about 4 to 6 hours: a dataclass, one predicate evaluator with six
kinds, a regex lint with an allowlist, and claims on two twins. Most of
the time is reading the sentences and choosing the window each claim
should hold over.

## Risks

- Claims tied to one scenario can pass while the sentence is false in
  another; the claim records which scenario and window it means, and the
  sentence should be worded to match.
- A lint over prose will have false hits ("the hottest class of room" in
  a Dell thermal rule); the allowlist must be cheap to extend.
- Do not let the test become a reason to soften the words; when a claim
  fails, decide whether the model or the sentence is wrong.

## Status history

- 2026-12-07: Proposed. Ordering words searched across every backend on
  `add-ai-factory-twins` at `8a5be8a`; PhysicsCompute's anatomy and engine
  and PhysicsMX7000's fan controller read; the GPU 5 figures come from
  running PhysicsCompute's `positional` guided scenario.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing tests/test_claims.py and tools/claim_lint.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
