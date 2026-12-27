# DCI-185 When to compact the Iceberg table in DellDataLakehouse: streaming writes leave small files that every query pays to plan and open, the best interval is a square-root rule (about 1.6 h in the worked case), and because new files land in the partition most queries read, pruning does not save you from them

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The DellDataLakehouse twin follows one federated query and shows partition
pruning and column projection on an Iceberg table. It treats the table as
a fixed set of files. Real Iceberg tables fed by streaming or frequent
batch writes gain many small data files (and manifests) between
maintenance runs, and every query that reads the affected partition pays a
planning and file-open charge per file. Compaction (rewriting small files
into large ones) removes the charge but costs a job.

This item adds that trade as a small model with an exact optimum:

- Files arrive in the hot partition at r per hour; queries arrive at q per
  hour, a share f of them read the hot partition; each extra file costs
  c worker-seconds per query; a compaction run costs K worker-seconds.
- Between runs the file count rises linearly from 0 to rT, so queries pay
  on average c·rT/2 extra. Cost per hour with interval T:

  **J(T) = K / T + a·T / 2, with a = q·f·c·r,**

  minimised at **T* = √(2K / a)**, where J(T*) = √(2Ka). This is the
  economic-order-quantity rule: maintenance cost and accumulated waste
  balance at the optimum (K/T* = aT*/2).
- The share f is the point pruning cannot fix: streaming writes go to the
  newest partition, and the newest partition is what most queries read, so
  f is high exactly when r is. A table where queries mostly read old
  months (f = 0.1) can wait about 4.6 h; the same table read hot (f = 1)
  should compact about every 1.4 h.

## Worked check (scratch script; every rate an estimate)

r = 240 small files/h (a commit a minute, four files each), q = 120
queries/h, f = 0.8, c = 0.02 worker-s per file, K = 600 worker-s per run,
so a = 460.8 and T* = 1.61 h.

| Interval T | Cost per hour (worker-s) | Files at peak | Mean extra per query |
|---|---|---|---|
| 15 min | 2,458 | 60 | 0.6 s |
| 30 min | 1,315 | 120 | 1.2 s |
| 1 h | 830 | 240 | 2.4 s |
| **1.61 h (T*)** | **744** | 387 | 3.9 s |
| 2 h | 761 | 480 | 4.8 s |
| 4 h | 1,072 | 960 | 9.6 s |
| 24 h (nightly) | 5,555 | 5,760 | 57.6 s |

The curve is flat near the optimum (1 to 2 h all within 12 % of it) and
steep far from it: a nightly job costs 7.5 times the optimum. Note what the
optimum does *not* minimise: a user's per-query delay. A latency target of
at most 2 s extra caps T at 2/(c·r/2) = 0.83 h, which is a constraint to
show beside the cost optimum, not to fold into it.

## Motivation

- "Small files" is the most common reason a lakehouse slows down after it
  goes live, and the twin's pruning lesson invites the wrong conclusion
  that partitioning alone keeps scans cheap.
- It extends the twin's one idea (the query travels to the data) with the
  cost the data's *layout* adds, in a twin that has had no item of its own.
- The square-root rule is exact, short, and easy to check by eye.

## Current state

On `add-ai-factory-twins` (head `5a22ed8`):

- `DellDataLakehouse/backend/app/engine.py`: the Iceberg source (24,000 M
  rows, 4,800 GB; "Partition pruning from Iceberg metadata: 3 of 36
  monthly partitions") as one of three sources in the boundary ledger;
  the CSV source with no pushdown; the PostgreSQL source with remote SQL.
- No file counts, manifests, writes over time or maintenance jobs. Nothing
  in the catalog, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`
  mentions compaction or small files.

## Proposed design

- `DellDataLakehouse/backend/app/compaction.py` (pure):

```python
@dataclass(frozen=True)
class TableLoad:
    files_per_h: float; queries_per_h: float; hot_share: float
    cost_per_file_s: float; compaction_cost_s: float
def cost_per_hour(T_h, load) -> float
def optimum(load) -> tuple[float, float]          # (T*, J(T*))
def latency_cap(load, max_extra_s) -> float       # largest T meeting the cap
def sawtooth(load, T_h, hours) -> list[int]       # file count over time
```

- A `small-files` scenario: the sawtooth of hot-partition file count over
  a day for the chosen T, the cost curve J(T) with T* and the latency cap
  marked, and sliders for r, f and K. The query trace's Iceberg row gains
  an optional note when the scenario is on ("this query also opened 387
  small files"), off by default.
- Copy: all rates are illustrative; real planning cost also grows with
  manifest count, which Iceberg's manifest rewrite handles separately.

## Implementation steps

1. Re-read the Iceberg maintenance documentation (rewrite data files,
   rewrite manifests, expire snapshots) and Starburst's / Trino's
   `optimize` procedure page to name the operations correctly.
2. Write `compaction.py` with tests: T* = 1.614 h and J = 743.6 for the
   worked case; K/T* = aT*/2 at the optimum; J convex; `latency_cap(2 s)`
   = 0.833 h; f = 0.1 gives T* = 4.56 h.
3. Scenario, panel, README paragraph; the default query trace and golden
   digest unchanged.

## Acceptance criteria

- The table above reproduced by `cost_per_hour` to one decimal.
- The default trace and golden digest unchanged; the scenario is opt-in.
- Every rate on screen is labelled illustrative.

## Effort estimate with reasoning

M (about 3 to 5 hours). A closed form, a sawtooth and a panel; the reading
in step 1 is short.

## Risks

- Compaction competes with queries for the same workers; if it runs on the
  query cluster, K should include the slowdown it causes, which raises T*.
- Merge-on-read deletes (positional delete files) add a second
  accumulating cost with its own rate; the model can take a second (r, c)
  pair, and the spec should say that the two optima are not independent if
  one job removes both.

## Status history

- 2026-12-10: Proposed (08:00 ET slot). Table from a scratch script;
  DellDataLakehouse engine read on `add-ai-factory-twins`; all rates
  estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
