# DCI-304 Fix the source, not the query, in DellDataLakehouse: rewriting the CSV `returns` table once as an Iceberg table partitioned by reason cuts what it ships per query from 90 GB to about 0.5 GB, the whole query from 138.3 GB to about 48.8 GB and from 70.5 s to about 27.6 s, and the one-time rewrite (about 90 GB read, 18 GB written) pays back on the second run, after which the Iceberg `orders` scan is the new limit (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The lakehouse twin's honest cost is the CSV source: "A source without
pushdown ships everything." `exports.legacy.returns` is 1.8 % of the bytes
at rest and 65 % of the bytes moved (90 of 138.32 GB), and its scan takes
43 of the query's 70.5 s, because CSV has no statistics, no partitions and
no columns to skip. The twin says what it costs but not what to do about
it.

The usual fix is to rewrite that one table into the lake's own format,
once, and keep the federated query. This item adds that counterfactual to
the engine, as data, and works out its payback:

| | Today (CSV) | After a rewrite (Iceberg, partitioned by `reason`) |
|---|---|---|
| Rows read from `returns` | 600 M | 60 M (the `damaged` partition) |
| Bytes a row that cross | 150 | about 8 (`order_id` only; `reason` comes from the partition) |
| `returns` moved | 90.0 GB | about 0.48 GB |
| Query total moved | 138.32 GB | about 48.80 GB (−65 %) |
| Rows discarded at the engine | 540 M | 0 |
| Query time (twin's own pace) | 70.5 s | about 27.6 s |
| `returns` at rest | 90 GB | about 18 GB (30 B a row in Parquet, estimate) |

The rewrite reads the 90 GB once (43 s at the twin's own CSV pace) and
writes about 18 GB; every later query saves about 89.5 GB of movement and
about 43 s, so it pays back during the second run.

After the rewrite the `orders` scan (48 GB, about 8.4 s) is most of what is
left, and the twin can say so: the next lever is a different one
(dynamic filtering on `order_id`, which only helps if the table is sorted
or bucketed by it), named but not modelled here.

## Motivation

- It turns the twin's "honest cost" into a decision with a price, which is
  what a reader with a legacy export actually faces.
- It keeps the twin's thesis honest too: the rewrite is a copy of one
  table inside the lake, not a warehouse load, and the ledger should show
  it as such (18 GB rewritten once) rather than hide it.
- Not a duplicate: DCI-185 is about compacting the Iceberg `orders` table's
  small files; nothing models converting the CSV source.

## Current state

On `add-ai-factory-twins` (`5f368ec`), `DellDataLakehouse/backend/app/engine.py`:

- `Source` dataclass with `rows_m`, `bytes_per_row`, `pushdown`,
  `keep_num/den`, `moved_bytes_per_row`, `engine_keep_num/den`.
- `RETURNS`: 600 M rows, 150 B a row, no pushdown, engine keeps 1 in 10.
- `simulate()` trace (run this slot): the CSV scan step runs from 12,000 to
  55,000 ms and moves 90 GB; the lake step moves 48 GB in 8,400 ms; total
  moved 138.32 GB; done at 70,500 ms.
- `ledger()`, `warehouse_copy_gb()` (4,910 GB), `copied_to_warehouse_gb`
  pinned to 0 by the model's `le=0`.

## Proposed design

### Data

A second `Source` for the rewritten table, `RETURNS_ICEBERG`, with
`pushdown=True`, `keep_num=1, keep_den=10` (partition pruning on `reason`),
`moved_bytes_per_row=8` and `engine_keep 1/1`, and a mechanism sentence.
`simulate(returns="csv" | "iceberg")`, default `"csv"`, so the golden is
unchanged.

### Timing

Scan time per source follows the twin's own pace: GB moved divided by the
source's observed rate (5.7 GB/s for the lake from today's 48 GB in 8.4 s;
2.1 GB/s for CSV from 90 GB in 43 s). The rewritten table scans at the lake
rate. The engine keeps its other step times.

### Rewrite cost and payback

```python
class Rewrite(CamelModel):
    read_gb: float          # 90.0
    write_gb: float         # 18.0, estimate
    seconds: float          # read at the CSV pace + write at an estimated 2 GB/s
    saved_gb_per_query: float
    saved_s_per_query: float
    payback_queries: float  # seconds / saved seconds
```

With the estimates above: 43 + 9 = 52 s, 42.9 s saved per query, payback
1.2 queries. A daily append (the export keeps landing CSV) is a parameter:
at 550 k rows a day (600 M over three years, estimate) the daily rewrite is
about 0.08 GB, negligible beside one query.

### UI

`QueryControls` gets a "returns as" switch (CSV / Iceberg); `QueryCounters`
shows the rewrite line and the payback, and the ledger table gains the
rewritten row.

## Implementation steps

1. Add `RETURNS_ICEBERG`, the `returns` argument and the pace-based scan
   time, with the CSV golden byte-identical.
2. Write `rewrite.py` with the table above pinned (0.48 GB, 48.80 GB,
   27.6 s ± 0.5, payback 1.2).
3. Read Starburst's and Trino's documentation on Hive-to-Iceberg migration
   and dynamic filtering, and Dell's Data Lakehouse material on table
   maintenance, for names and mechanisms only.
4. Switch, counters, and a tour beat: "Fix the source once".

## Acceptance criteria

- `simulate()` with defaults is unchanged; `copied_to_warehouse_gb` is 0 in
  both modes.
- In Iceberg mode, `rows_discarded_at_engine_m` is 0 and the CSV source
  disappears from the scan steps.
- The rewrite is shown as a one-time 18 GB write in the lake, labelled as an
  estimate, never as a warehouse copy.

## Effort estimate

M (about 4 hours): one new source, a pace model on numbers the trace
already has, a small payback module and a switch.

## Risks

- 8 bytes a row and 30 bytes a row in Parquet are estimates; they move the
  table, not the conclusion (two orders of magnitude between 150 and 8).
- The twin's step times are illustrative; deriving paces from them keeps
  the comparison internal and says so.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-first batch). Today's figures
  from running the engine on `5f368ec`; rewrite figures are estimates as
  listed.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
