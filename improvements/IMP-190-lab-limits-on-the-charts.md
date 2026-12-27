# IMP-190 Labs: draw each limit on the live chart it applies to, so a reader sees the run cross it before grading

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** twinkit/labs.py, the labs.py and LabPanel.tsx of apps with labs, their strip charts

## Problem
A lab states its limits as a list of sentences ("silicon at or below 85 degrees"), then the reader builds a scenario and watches a run. The instruments and strip charts below do not change when a lab is open. `e2e/artifacts/PhysicsCDU/labs.png` and `e2e/artifacts/PhysicsME5/labs.png` show the same charts as the ordinary page. The reader must hold three or four numbers in mind while the run plays, and only finds out which one failed after pressing "Run and grade".

`Lab.criteria` is already served with `metric`, `op`, `threshold` and `unit` (`twinkit/labs.py`), but `metric` is a key into the app's own `measure()` result, so a page cannot tell which chart a limit belongs to. IMP-041 improves the result after grading; this is about the run before it.

## Proposed change
While a lab is open:

- Every criterion that is a bound on a plotted series draws a dashed line at its threshold on that chart, labelled "lab limit 85 °C", with the forbidden side lightly hatched.
- The stretch of the curve beyond the limit is drawn thicker, so a brief excursion stays visible after it has passed.
- The goal list gains a small mark beside each criterion that has a line, and a hollow one beside criteria that are totals over the run ("graded at the end"), so nobody looks for a line that is not there.

Closing the lab removes all of it. The page still does not grade live: a mark shows a limit, not a pass.

## Implementation steps
1. Add an optional `chart` field to `Criterion`: the trace field it bounds, empty when it is a total.
2. Fill it in CDU and ME5 first; test that each named field exists in the trace and that its worst value over the reference run agrees with `measure()`.
3. Pass the limits to the app's strip chart component.
4. Extend the `#labs` smoke route to expect a limit line.

## Acceptance criteria
- In the pilots every criterion with `chart` shows one line at its threshold, and the others show the end-of-run mark.
- The limit is readable in greyscale.
- Grades and scores are identical to today's.

## Risks
The new field is served, so golden digests change. Some criteria bound a minimum or a count of seconds, where a line would mislead; leave those empty. If IMP-039's shared chart lands first, build the limit into it once and skip the local copies.
