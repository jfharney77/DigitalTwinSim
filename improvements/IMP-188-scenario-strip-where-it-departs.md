# IMP-188 Failure scenarios (twin-ui): a shared picker that shows where the failure leaves the normal run

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L
- **Scope:** packages/twin-ui, the scenario control in the 65 twins that map a scenario list

## Problem
Twins with failure traces let the reader choose one in different ways. A scan of the frontends found 43 that fill a native `<select>` and 22 that use buttons; Kyber puts it under the title, VxRail in the Playback panel. In `e2e/artifacts/DellVxRail/scenario-two-node-node-lost.png` the 214 px select cuts the chosen title to "Two nodes: witness link lost" without "then a node", and the other scenarios are invisible until it is opened.

After choosing one, nothing on the page relates it to the normal run. The title changes and the trace is a different one, with its own phases. Where it stopped being the happy path is left to memory, although that moment is the lesson.

## Proposed change
A shared `ScenarioPicker`:

- A list of rows above the map: title and one-line summary in full, the normal run first, then failures. A small broken-line mark identifies failures as well as the wording. More than five rows collapse behind "Show all".
- For the chosen failure, two thin strips on a common left edge: the normal run on top, this run below, one segment per step with the app's timeline widths. Leading steps that are the same in both (equal `phase` and `label`) are joined as one shared bar; at the first difference the lower strip forks off with a gap and a label, "departs at step 4: node A fails". Clicking the fork moves the cursor there.
- When no leading step matches, the strips are omitted and one sentence says this scenario starts from a different situation.

The picker owns no state: it reads `/api/scenarios` and both traces and calls back with an id or step. Nothing moves.

## Implementation steps
1. Write a pure `departure(normal, failure)` helper with tests.
2. Build the component with a prop that accepts each twin's `title` or `name` field.
3. Pilot on XE9712, VxRail and PowerFlex, then convert the rest.
4. Keep the `#scenario=` hash and existing smoke selectors working.

## Acceptance criteria
- No scenario title is truncated at 1440 or 390 px.
- On each pilot the marked step equals the first index where phase or label differs.
- The normal run's payload is unchanged.

## Risks
Failure traces may be worded differently from step one, making the fork useless; check the pilots before rolling out. Fetching the normal trace beside the failure adds one request, and the hosted build must have that snapshot. Some twins' scenarios are alternative builds, not failures, and need neutral wording.
