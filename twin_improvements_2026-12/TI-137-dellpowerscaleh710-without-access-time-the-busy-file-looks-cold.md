# TI-137 DellPowerScaleH710: an "unread for 180 days" rule only works if the cluster records reads, and with access-time tracking off a file in daily use is demoted
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's second policy rule depends on an access time that the file system
must be told to keep. Show the same file and policy on a cluster that does not
keep it, and what that costs in read ceiling.

## Current state
- `DellPowerScaleH710/backend/app/engine.py`: `target_pool(age_days,
  days_since_access)` and the rule "not accessed for 180 days" to `a310`.
- The trace always knows the true last read; step 3 says access time is one of
  the file attributes Dell lists as a policy criterion.
- No file in `backend/app` mentions whether access-time tracking is enabled
  (searched 2026-12-12 for `atime` and "access time").

## Proposed design
- A scenario `GET` variant `?scenario=atime-off`; default byte-identical.
- The file is read 12 times a day throughout. The cluster's recorded access
  time stays at creation, so `recorded_days_since_access` equals the age while
  the true value stays 0 or 1.
- At day 215 the job moves a busy file to the A310 pool; its ceiling falls from
  12,000 to 8,000 MB/s with the processor as the limit. Each later job run
  keeps it there.
- State fields, scenario only: `recorded_days_since_access`,
  `true_days_since_access`.
- `target_pool` is unchanged: the policy is right about what it is told.
- A toggle on the trace page, "access time tracking: on / off", and both values
  in the counters.
- Catalog entry for the setting, stating its cost (extra metadata writes) as
  the reason it is not automatic.

## Implementation steps
1. Confirm the default and the setting from Dell's documentation first.
2. Add the scenario trace and the two fields.
3. Add `GET /api/scenarios`, 404, `#scenario=atime-off`, and levels 1, 3, 5.
4. Add one sentence to the default step 3 saying tracking must be on, at all
   levels, and accept that prose-only golden change.

## Acceptance criteria
- In the scenario every state has `true_days_since_access <= 1` after ingest
  and the file still reaches `a310`.
- `target_pool` called with the true value never returns `a310` on any step.
- `pathChanges` is 0 in both runs.
- Numeric fields of the default trace are unchanged.

## Sources to confirm
- That OneFS access-time tracking is off by default, its setting name and its
  precision option. This is recalled, not read; the item should be dropped if
  the default is on.
- What a SmartPools accessed-time rule does when tracking is off: the model
  assumes access time stays at creation; it may instead follow another stamp.

## Risks
- Precision settings (for example coarse daily granularity) change the story
  only slightly; do not add a dial for it.
- The `DellPowerScaleMetadataIQ` use case on cold data has the same dependency;
  if confirmed, note it there too.
