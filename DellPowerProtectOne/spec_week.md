# Which night each weekly full runs on (DCI-373)

The model behind `backend/app/week.py` and `GET /api/week`: the inputs, the
bounds with their proofs, the results, how the optimum is established, and
where all of this differs from the catalog spec. Every number is pinned in
`backend/tests/test_week.py` and recomputed by `tools/ppo_week_tables.py`, which
shares no code with the backend.

Units: work in whole megabytes (1 GB = 1,000 MB), so every comparison and tie
is exact. Hours appear only when a figure is divided by the stream rate.

## Inputs

| Input | Value | From |
|---|---|---|
| Assets | 180 virtual machines, 40 databases, 20 NAS shares | engine (`ASSETS = 240`) |
| Sizes | lognormal: mean 100 GB CV 0.8, mean 500 GB CV 0.6, mean 1,500 GB CV 0.7 | estimate, `random.Random(371)`, frozen in `week.py` |
| Daily change | 3%, 5%, 1% of size | estimate |
| Streams `S` | 16 | estimate |
| One stream `r` | 468 GB/h (130 MB/s) | estimate |
| Window | 8 h | estimate |
| NAS slice | 200 GB | Dell, read 2026-12-18 |

The seed gives 63.761 TB in all: 18.5 TB of virtual machines, 20.9 TB of
databases, 24.3 TB of NAS shares. The largest jobs are NAS shares of 2,759,
2,332 and 1,894 GB and a database of 1,242 GB. Nightly incrementals of the whole
estate come to 1.844 TB.

## What is Dell's and what is the twin's

Read on 2026-12-18:

- Dell's white paper *PowerProtect Data Manager: Dynamic NAS Protection*
  (<https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-manager-dynamic-nas-protection-1>):
  "The default slice size is 200 GB or 1 million files (tolerance of 30%)";
  "Each slice is then serviced by an individual stream"; "By default, Data
  Manager allocates eight streams per NAS asset and can allocate from one to
  256 streams"; each Protection Engine "supports up to 24 concurrent streams";
  and the feature is "Forever incremental backup and no periodic full".
- Dell's white paper *PowerProtect Data Manager: virtual machine backup and
  recovery*
  (<https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1>):
  a backup after the first "will only read changes in the disks from the last
  backup. It will overlay those changes on a copy of the last backup to generate
  a new full backup (while moving only incremental changes)".

So by Dell's own description a weekly full of a NAS share or a virtual machine
moves no more than an incremental. The twin therefore serves three modes and
says which is which:

| Mode | Weekly fulls | Status |
|---|---|---|
| `every-asset` | all 240, one stream each | the spec's what-if |
| `nas-sliced` | all 240, NAS shares cut at 200 GB | what-if; the slicing is Dell's, the weekly NAS full is not |
| `databases-only` | the 40 databases | closest to Dell's papers; weekly database fulls are the twin's assumption |

Not read: Dell's support articles on stream counts per Data Domain model
(`dell.com/support/kbdoc/.../000315657` returned 403). `S` is an estimate and no
Data Domain limit is quoted. Nothing read says how a database agent splits a
job, so `splittable` is true for NAS shares only.

Not modelled: the 1-million-file limit, the 30% tolerance, the default of eight
streams for one share (the largest share would then need at least
2,759 / (8 x 468) = 0.74 h, still under the database floor), and Protection
Engine capacity.

## One night

A night runs the fulls assigned to it and an incremental of every other asset.
A job holds one stream from start to finish, so a night is P||Cmax on `S`
identical machines. For any schedule of jobs `p_1..p_n`:

- **Work bound.** `S` streams do at most `S * C` work in time `C`, so
  `C >= sum(p) / S`.
- **Longest-job bound.** The longest job runs on one stream without a break,
  so `C >= max(p)`.

Each night is scheduled longest job first (LPT), which Graham (1969) showed is
at most `4/3 - 1/(3S)` times the optimum: 1.3125 at `S = 16`.

The tool adds a third bound (of the `kS + 1` longest jobs some stream takes
`k + 1`, so `C` is at least the sum of the `k + 1` smallest of them) and an
upper bound from MULTIFIT (first-fit-decreasing under a bisected deadline).

## The week

Assign each full to one of seven nights; minimise the busiest night. For any
assignment:

- **Work part.** An asset with a weekly full runs it once and its incremental
  on the other six nights; an asset without one runs seven incrementals. The
  week's work `W` is fixed, so some night holds at least `W / 7` and lasts at
  least `W / (7S)`.
- **Longest-job part.** The longest job that has to run on some night sets
  that night.

`floor = max(ceil(W / 7S), longest job)`. A plan whose busiest night equals the
floor is optimal, and that is the only optimality the twin claims.

## Results

16 streams at 468 GB/h. Hours to four places.

| Mode | Schedule | Busiest | Quietest | Floor | At the floor |
|---|---|---|---|---|---|
| every-asset | all on Sunday | 8.5455 | 0.2473 | 5.8945 | no, and 0.55 h past the window |
| every-asset | even by bytes | 5.8945 | 3.1118 | 5.8945 | yes |
| every-asset | even by hours | 5.8945 | 3.6832 | 5.8945 | yes |
| nas-sliced | all on Sunday | 8.5469 | 0.2473 | 2.6530 | no |
| nas-sliced | even by bytes | 2.6530 | 1.9311 | 2.6530 | yes |
| nas-sliced | even by hours | 2.6530 | 2.3508 | 2.6530 | yes |
| databases-only | all on Sunday | 2.9468 | 0.2473 | 2.6530 | no |
| databases-only | even by bytes | 2.6530 | 1.8558 | 2.6530 | yes |
| databases-only | even by hours | 2.6530 | 1.9268 | 2.6530 | yes |

Floors: work part 1.4275 h in the first two modes and 0.6249 h in the third;
longest-job part 5.8945 h (NAS share `nas-003`, 2,759 GB) unsplit and 2.6530 h
(database `db-008`, 1,242 GB) otherwise.

1. Even bytes are not even hours: seven nights of 9.10 to 9.12 TB run from 3.11
   to 5.89 h.
2. No placement beats the longest job. Even by bytes already reaches the floor;
   even by hours only lifts the quiet nights (3.11 to 3.68 h).
3. Slicing NAS shares moves the floor to the largest database, 2.65 h, and the
   hour-aware schedule then holds every night between 2.35 and 2.65 h.
4. Taking Dell's papers at their word (databases only) gives the same 2.65 h
   floor, and even all 40 database fulls on Sunday fit the window at 2.95 h.

## How the optimum is established

A packing optimum is not asserted here. Three checks, all in `test_week.py`:

1. **The week, full estate.** The tool asks the dual question: at a deadline
   `T`, place each full (largest first) on the first night that still
   first-fit-decreasing packs into `S` bins of size `T`. At `T = floor` it
   succeeds in all three modes, and one megabyte lower Sunday no longer packs.
   The floor is a lower bound by the argument above and an explicit packing
   meets it, so the floor is the optimum. The backend's greedy reaches the same
   value by a different route, with no swap needed.
2. **Each night, full estate.** On the 63 nights of the nine plans, LPT equals
   the tool's lower bound on 36, which proves those optimal. On the other 27 it
   is at most 23,448 MB (0.0501 h, three minutes) above the bound. The widest
   is all 40 database fulls on Sunday. All 240 fulls on one night is between
   8.5151 h (bound) and 8.5192 h (MULTIFIT); LPT gives 8.5455 h, so LPT is not
   optimal there and the twin's "about 8.5 h" is good to 0.03 h.
3. **Small estates, exhaustively.** 120 seeded estates of 4 to 7 assets on 2 or
   3 nights and 2 or 3 streams: every assignment tried, every night solved by
   branch and bound. Even by hours is optimal on 116 and at worst 2.69% over;
   even by bytes is optimal on 110 and at worst 15.72% over. On 400 seeded
   single nights LPT is optimal on 269 and at worst 12.64% over, inside
   Graham's factor every time.

When the work part binds (4 streams, NAS sliced) the swap search runs, stops on
its budget of 4,000 night evaluations, and the plan is reported as 0.0026 h
over the floor with no claim of optimality.

Change rates drawn at random (each asset's rate times a lognormal factor, mean
1, CV 0.5; 600 trials, tool only): with NAS sliced and the backend's
even-by-hours schedule no night passes a 2.75 h window. With the tool's own
packing, which fills Sunday to the floor, Sunday passes it once in 600.

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| `seed=` parameter | the seed-371 estate frozen as a table | a pure module cannot import `random`; the tool regenerates it and the test compares |
| Week work bound `(sum s / 7 + sum c s) / (S r)` = 1.46 h | `(sum s + 6 sum c s) / (7 S r)` = 1.4275 h | an asset's incremental does not run on the night of its full; the spec's form is not a valid lower bound |
| Two modes (split or not) | three, adding databases-only | Dell's papers say NAS and VM backups after the first move only changes |
| Floor column for "all on one night" 8.5 h | the week's floor (5.89 h); the night's own bracket 8.5151 to 8.5192 h is in the tests | one floor per mode is what the bars compare against |
| LPT "optimal or nearly so" | proved on 36 of 63 nights, within 0.0501 h on the rest | measured |
| `p_overrun` served per night | not served; Monte Carlo is in the tool and pinned in a test | no randomness in a pure module, and 600 trials are too slow for a request |
| `NightPlan.fulls` and `jobs_h` as lists | counts, plus one `assignment` list per plan and the asset list once | payload size |
| Local search "accept if the busiest falls" | first improving swap, capped at 4,000 night evaluations, stop reason reported | bounded time for any parameters |
| Splitting hours 2.65 / 2.35 | 2.6530 / 2.3508 | agrees |
| Quiet night 0.25 h | 0.2473 h | agrees (0.2463 h is the work bound) |
| Stream limits by Data Domain model | not sourced | Dell's support articles returned 403 |
