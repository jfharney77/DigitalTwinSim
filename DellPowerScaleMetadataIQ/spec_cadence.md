# How often to export, how stale the answer is, and what a burst does (DCI-328)

The model behind `backend/app/cadence.py`, `GET`/`POST /api/cadence` and the
`bulk-acl` scenario: the inputs, the derivations, the results, and where they
differ from the catalog spec. Every number is pinned in
`backend/tests/test_cadence.py` and recomputed by
`tools/metadataiq_cadence_tables.py`, which shares no code with the backend.

Units: minutes and thousands of entries. The planner is continuous. The trace
samples the same schedule at whole minutes, which is why its ages agree with the
main trace's rounded-up 4-minute cycle.

## Inputs

| Input | Value | From |
|---|---|---|
| Clusters | ams-prod 420,000 k entries, 5 k changes/min; aus-media 260,000 k, 8 k/min; sgp-archive 930,000 k, 2 k/min | engine, illustrative |
| Export rate `X` | 3,000 k entries/min | engine, illustrative; Dell publishes none |
| Fixed cost of a cycle `c0` | 3 min | engine, illustrative; Dell publishes none |
| New entries | 1 change in 5 | engine, illustrative |
| Hot set, ams-prod | 60% of changes on 500 k entries | estimate |
| Hot set, aus-media | 50% of changes on 2,000 k entries | estimate |
| Hot set, sgp-archive | 30% of changes on 50 k entries | estimate |
| Index host ingest `I` | 1,500 k documents/min | estimate |
| A tick that fires during a cycle | skipped | assumption, see below |
| The burst | every ams-prod entry once, halfway to the next tick | estimate |

## What Dell's papers say, and do not

Read on 2026-12-19:

- *Data Indexing and Discovery with PowerScale OneFS MetadataIQ*
  (<https://www.dell.com/en-us/infohub/articles/data-indexing-and-discovery-with-powerscale-onefs-metadataiq>).
  The Producer daemon runs a cycle "according to a configured schedule":
  snapshot, ChangelistCreate between the previous and the new snapshot, a
  Consumer checkpoint file, cleanup. "If there happens to be more than one CCP
  in the queue, the Consumer daemon will always select the file with the
  oldest snapshot." After repeated job failures, "job execution is withheld
  until the next scheduled MetadataIQ cycle run". "If a prior MetadataIQ
  execution cycle has not already completed, the old snapshot ID will
  automatically be set to HEAD (i.e.ID=0), and only the new snapshot will be
  used".
- *Dell PowerScale OneFS Job Engine*
  (<https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1>).
  "The OneFS Job Engine allows up to three jobs to be run simultaneously."
  ChangelistCreate is listed among the jobs in no exclusion set, at LOW impact,
  priority 5, schedule Manual. "If the system schedules two jobs of the same
  type and priority level to run simultaneously, the job that was queued first
  runs first."

Neither paper says what the Producer does when its schedule fires while its
previous cycle is still running. The line about several checkpoints waiting
shows that the transfer can fall behind the producer, which is closer to
queueing than to skipping; the HEAD sentence may mean an unfinished cycle is
followed by a full listing. Neither is enough to settle it. So the twin keeps
the spec's skip rule as a labelled assumption, and `run_schedule` takes
`on_busy="queue"` as the other rule. The planner shows both.

Dell publishes no export rate and no cycle cost, so `X` and `c0` stay the
twin's illustrative values. The lesson (`P_min` is about `c0 / beta`) holds
wherever the change rate is far below the export rate.

## Unique changes

A changelist holds entries that differ between two snapshots, not change
events. A share `h` of a cluster's `R` changes a minute falls on `H` hot
entries, each a Poisson process at rate `hR/H`, so the chance one changed at
least once in `T` minutes is `1 - exp(-hRT/H)`. The rest fall on entries that
are not hit twice.

    U(T) = H (1 - exp(-hRT/H)) + (1 - h) R T

`U(T) <= RT`, `U` is concave, and `U -> RT` as `H` grows. The tool checks the
formula by drawing every change event on a bitmap of the hot set (seed 7):
within 0.5% at 30 and 240 minutes on all three clusters.

Unique over raw:

| T (min) | ams-prod | aus-media | sgp-archive |
|---|---|---|---|
| 30 | 0.949 | 0.985 | 0.952 |
| 240 | 0.718 | 0.897 | 0.798 |
| 1,440 | 0.469 | 0.664 | 0.717 |

## One cluster: cycle, age, job share

`D(P) = c0 + U(P) / X`. While `D <= P` the index reflects the snapshot of the
last cycle that landed, so at a random moment the age is uniform on
`[D, D + P]`: mean `D + P/2`, worst `D + P`. The job runs `D / P` of the time.

| P (min) | D (min) | Mean age | Worst age | Job share |
|---|---|---|---|---|
| 5 | 3.00 to 3.01 | 5.5 | 8.0 | 60.1 to 60.3% |
| 15 | 3.01 to 3.04 | 10.5 | 18.0 | 20.1 to 20.3% |
| 30 | 3.02 to 3.08 | 18.0 to 18.1 | 33.0 to 33.1 | 10.1 to 10.3% |
| 60 | 3.04 to 3.16 | 33.0 to 33.2 | 63.0 to 63.2 | 5.1 to 5.3% |
| 120 | 3.07 to 3.30 | 63.1 to 63.3 | 123.1 to 123.3 | 2.6 to 2.8% |

**Budget.** `D(P)/P <= beta` exactly when `P >= c0 / (beta - U(P)/(PX))`.
`U(P)/P` falls as `P` grows, so there is one crossing; the backend bisects
and the tool iterates the right-hand side to a fixed point. `U(P)/(PX)` is at
most `8 / 3,000 = 0.0027`, so `P_min` is close to `c0 / beta`.

| beta | ams-prod | aus-media | sgp-archive | c0 / beta |
|---|---|---|---|---|
| 5% | 61.86 | 63.27 | 60.74 | 60 |
| 10% | 30.48 | 30.81 | 30.19 | 30 |
| 20% | 15.12 | 15.20 | 15.05 | 15 |

Dell's 30-minute example is the 10% line.

**Weight.** Minimise `mean age + w x job share = D + P/2 + w D / P`. Without
the change stream this is `P/2 + w c0 / P`, lowest at `sqrt(2 w c0)`. The
backend narrows a bracket on the full expression and the tool scans a
0.01-minute grid: 17.28 to 17.31 for `w = 50` (closed form 17.32), 29.93 to
29.99 for 150 (30.00), 51.86 to 51.95 for 450 (51.96).

## Three clusters, one answer

A question across the fleet is as old as its oldest part. With cluster `c`
ticking at phase `f_c`, its part's age at time `t` is
`D_c + ((t - f_c - D_c) mod P)`. Between two landings every part ages one
minute a minute, so the oldest does too, and the mean over one period is a sum
of midpoint values: exact. For independent phases, `P(max <= a)` is a product
of three ramps and the mean is the integral of one minus it, a cubic on each
piece, so Simpson's rule is exact.

| Schedules at P = 30 | Youngest | Mean | Worst | Equal-D closed form |
|---|---|---|---|---|
| Aligned | 3.08 | 18.08 | 33.08 | `D + P/2` = 18.08 |
| Independent | 3.08 | 25.55 | 33.08 | `D + 3P/4` = 25.58 |
| Staggered by P/3 | 23.02 | 28.05 | 33.08 | `D + 5P/6` = 28.08 |

The tool's sampled means (200,000 query times, seed 7) are 18.05, 25.56 and
28.05. Aligned is the lower bound and staggered the upper bound over any
phases (tested on random triples at six periods).

Aligned, `sum U_c(30) = 436.0 k` documents arrive together: 0.29 minutes at
the assumed ingest, a ratio of 0.0097 of what the host takes in a period. The
planner recommends aligning while that ratio is under 0.1.

## A burst and the ticks it swallows

A burst touches `B` entries between two snapshots. The changelist is not
`B + U`: entries users changed anyway are in the burst set already. Two bounds
hold, and the changelist is the smaller:

    differing = min(B + U(T), N + created(T)),   created(T) = R T / 5

For a burst on the whole path (`B = N`) the second is exact: every entry that
existed plus every entry created since.

`bulk-acl`: all 420,000 k ams-prod entries, 15 minutes after a snapshot,
`P = 30`. Minutes are counted from that snapshot.

| | Value |
|---|---|
| Changelist at the tick at 30 | 420,000 + 30 = 420,030 k |
| Cycle | 3 + 420,030 / 3,000 = 143.01 min |
| Lands at | 173.01 |
| Ticks that find the job busy (skip rule) | 60, 90, 120, 150: four |
| Next cycle | at 180, over 150 min: 596.7 k entries, 3.20 min, lands 183.2 |
| Oldest that part gets | 173.01 min, just before the landing |
| Missing at minute 173 | 420,000 + 173 = 420,173 k |
| Rate x age at minute 173 | 5 x 173 = 865 k: 485.7 times too few |
| Queue rule instead | same landing; 60 to 180 run late one after another; normal age at 188.25 |

A shorter period does not shorten the wait: `N / X` is 140 minutes whatever
the schedule. Under the queue rule the part is fresher between 176 and 183
(each queued changelist lands with a newer snapshot) and reaches its normal age
five minutes later, because five small cycles each pay `c0`.

The trace has nine steps, at 4, 15, 30, 34, 150, 173, 174, 180 and 184 minutes
after the snapshot (minute 390 of the main trace, whose last step is its
first). `indexAgeMinutes` is the oldest part's age; `changesNotInIndexK` stays
rate x age, summed over the clusters at their own ages;
`uniqueChangesNotInIndexK`, `skippedTicks` and `parts` are new and exist only
on this trace. The main trace and the three index-lost traces are unchanged.

## Deviations from the catalog spec

| Spec | Here | Why |
|---|---|---|
| Entries missing at the last step before the burst cycle lands: about 420,669 k (`420,000 + U(173)`) | 420,173 k | The spec adds the ordinary unique changes to a burst that already touched every entry. The union cannot exceed the entries that existed plus those created since. The test pins both figures. |
| "about 486 times too low" | 485.7 | Same cause; it still rounds to 486. |
| Burst changelist `420 M + U(30)` = 420,142 k, `D = 143.0` | 420,030 k, `D = 143.01` | Same cause. The landing is 173.01 either way to the spec's rounding. |
| Independent schedules: mean fleet age 25.5 min | 25.55 exact, 25.56 sampled | The spec's own closed form `D + 3P/4` gives 25.58; 25.5 was rounded down. |
| Job share at P = 5: 60% | 60.1 to 60.3% | Rounding. |
| `Cluster` gains `hot_share` and `hot_entries_k` | `cadence.HOT_SETS`, keyed by cluster id | Keeps every estimate in one module and leaves `engine.py` untouched. |
| `IndexState` gains optional fields | `CadenceState(IndexState)`, served only for `bulk-acl` | An optional field on `IndexState` would add a key to every step of the main trace, which must stay byte-identical. |
| `best_period` is `sqrt(2 w c0)` | minimises the full `D + P/2 + w D/P`; the closed form is served beside it | They differ by under 0.1 minute. |
| Skip rule "to be confirmed in step 1" | still an assumption; the queue rule is implemented beside it | Dell's papers, read 2026-12-19, do not say. |
| Frontend: an aligned / independent / staggered toggle "that shows the fleet max-age" | the toggle shows the fleet's youngest, mean and worst age as a band | The worst age is the same 33.08 under all three; the mean is what differs. |
| A tour beat | two sentences added to the existing `index-ages-between-cycles` beat (32 s, was 26 s) | A new beat would need a cursor into the burst trace; the tour drives the main trace. |

## Not modelled

- Zipf-shaped change streams. The two-class hot set is a stand-in with a
  closed form.
- The index host falling behind. The ingest rate is used only for the
  alignment ratio.
- The Job Engine's three-job limit and impact policies slowing
  ChangelistCreate when other jobs run.
- A burst on a cluster other than ams-prod, or on part of a path, in the
  trace. `differing_k` and `run_schedule` take any burst.
