# DCI-150 A maintenance-window planner for DellOpenManageEnterprise: let each group roll at its own pace instead of in lock-step waves (515 minutes become 407 on a 48-server fleet), take as many servers down per group as its load allows, and count the windows a baseline needs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`DellOpenManageEnterprise` stages firmware and applies it in planned
reboots. Its rolling rule (`engine.py`, the wave function) takes "the
k-th server holding staged updates of every group" as wave k, and the
next wave waits for the slowest server of the previous one. Each reboot
costs `REBOOT_BASE_MINUTES + REBOOT_MINUTES_PER_UPDATE × updates`
(8 + 9 per update, illustrative). On the twin's six servers this is
exactly right: Web 26 + 17 and Database 26 + 26 give 52 minutes either
way.

On a bigger fleet the lock-step rule is the expensive part, and the
twin has no way to show it. This item adds a planner with three ideas:

1. **Lock-step waves cost the sum of maxima; independent groups cost the
   maximum of sums.** A wave is as long as its slowest member, so groups
   that do not depend on each other should roll on their own clocks.
   Two groups with reboots (35, 17, 17) and (17, 35, 35) take 105
   minutes in waves and 87 rolling independently.
2. **How many may be down at once is a capacity rule, not "one per
   group".** A group of `n` servers at utilization `u` whose survivors
   may run at most `c` (90 % by default, an estimate) may lose
   `k = n − ⌈n·u/c⌉` at once. Sixteen web servers at 60 % may lose 5;
   at 80 %, 1; a pair at 40 %, 1; a pair at 50 %, none, which the
   planner reports as "this group cannot be patched without moving
   load".
3. **The schedule within a group is identical-machine scheduling.**
   With `k` lanes, longest-processing-time-first is within 4/3 of the
   optimum and the lower bound `max(Σt / k, max t)` is printed beside it;
   a window of length `W` holds whole reboots only, so the planner packs
   reboots into windows and reports how many windows the baseline needs.

A seeded 48-server example (three groups of 16, one to three updates
each; scratch run 2026-12-09, to re-compute):

| Rule | Longest group (minutes) | Windows of 120 minutes |
|---|---|---|
| Today's lock-step waves, one per group | 515 (all groups together) | not packable as waves |
| Independent groups, k = 1 | 407 (lower bound 407) | 4 |
| k = 2 | 208 (lower bound 204) | 2 |
| k = 3 | 147 (lower bound 136) | 2 |
| k = 4 | 104 (lower bound 102) | 1 |

## Motivation

- The twin's hero counter, `unplannedReboots`, exists to be 0, and
  staging is what makes it true. The next question an administrator
  asks is how many weekends the baseline takes, and the twin cannot
  answer it.
- The lock-step rule is a reasonable reading for six servers and a
  misleading one at fleet scale; the planner shows where it stops being
  harmless without changing today's trace.
- Capacity, not group membership, decides how many servers can go down.
  A pair at 50 % load is the case operators get wrong, and it is one
  line of arithmetic.

## Current state

- `DellOpenManageEnterprise/backend/app/engine.py` on
  `add-ai-factory-twins`: `_FLEET` six servers in Web, Database and
  Virtualization; `REBOOT_BASE_MINUTES = 8`,
  `REBOOT_MINUTES_PER_UPDATE = 9`; `_reboot()` counts staged
  components applied; the wave function builds "wave k is the k-th such
  server of every group"; `cycle_cost_for_downtime()` sets the dwell
  from server-minutes. The window step's prose gives 26 minutes for
  web-1 and db-1, 52 server-minutes, then 43 for the second wave.
- No utilization, capacity rule, window length or multi-window plan
  exists. `DCI-083` (PhysicsFleet staged rollouts) sizes release waves
  for catching a bad release; it does not schedule reboots under a
  capacity rule, and nothing in `TWIN_IMPROVEMENTS.md` does.

## Proposed design

`DellOpenManageEnterprise/backend/app/windows.py` (pure):

```python
@dataclass(frozen=True)
class Server: id: str; group: str; updates: int        # reboot-requiring
@dataclass(frozen=True)
class GroupLoad: group: str; utilization: float         # 0..1

def reboot_minutes(s) -> int                            # 8 + 9·updates
def down_allowed(n, u, c=0.9) -> int                     # n − ceil(n·u/c), floor 0
def lockstep_minutes(servers) -> int                     # today's rule
def group_schedule(jobs, k) -> list[list[int]]           # LPT lanes
def lower_bound(jobs, k) -> int
def windows(jobs, k, window_min) -> list[list[list[int]]]  # FFD, whole reboots
def plan(servers, loads, window_min, c=0.9) -> Plan
```

`Plan` carries, per group, `k`, the lanes, the makespan and its lower
bound, the windows, and a `blocked` reason when `k = 0`. Today's fleet,
with no `GroupLoad` given, uses `k = 1` for every group, which makes
`plan()` reproduce the trace's 52 minutes.

UI: a `PlanPanel` under the fleet table with a fleet-size preset (6
servers today, 48 seeded), utilization sliders per group, the survivor
ceiling `c`, and the window length; it draws each group's lanes as a
small Gantt strip and the windows as brackets. The trace is unchanged;
the panel reads the engine's own fleet and constants.

## Implementation steps

1. Read Dell's OpenManage Enterprise 4.8 user's guide on update jobs,
   staging and scheduling for whether it orders reboots by group, by
   wave or by a concurrency limit; record what it says and keep the
   planner's rule labelled as this twin's reading where it does not.
2. Write `windows.py` and its tests: the six-server fleet gives 52
   minutes under every rule; the two-group toy gives 105 and 87; the
   seeded 48-server table pinned with its seed; LPT never exceeds
   4/3 × the lower bound; `down_allowed(2, 0.5) == 0`.
3. Add `GET /api/plan` returning `Plan` for given inputs, with the
   engine's trace untouched.
4. Build `PlanPanel` and add a use-case card ("How many weekends does
   this baseline take?").

## Acceptance criteria

- Every golden digest is unchanged; the panel and endpoint are additive.
- `plan()` on today's fleet reports 52 minutes and 1 window of 120.
- The seeded table reproduces exactly; the 4/3 bound and the window
  packing (no reboot crosses a window end) hold in property tests.
- A group whose load leaves `k = 0` is shown as blocked with the reason,
  never scheduled.

## Effort estimate

M (about 5 hours). Six small functions with property tests, one
endpoint, one panel with a Gantt strip, and one guide to read for how
OME actually limits concurrent reboots.

## Risks

- OME may offer its own concurrency setting; if so the planner should
  model that setting by name rather than invent a rule.
- Reboot minutes are illustrative; the planner's lesson (sum of maxima
  against maximum of sums, capacity decides `k`) holds for any times.
- Some groups do depend on each other (a database before its app tier);
  the planner needs an optional order between groups, left out of the
  first version and stated as such.

## Status history

- 2026-12-09: Proposed (04:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/windows.py, PlanPanel.tsx and the window tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
