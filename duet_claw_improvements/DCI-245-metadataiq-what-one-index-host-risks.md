# DCI-245 What one index host risks in DellPowerScaleMetadataIQ: 1,610 million documents are about 0.6 to 1.3 TB (estimate), 80 to 160 GB per shard on Dell's example 8 shards, and on a single host the replica has nowhere to go, so a lost disk means a 310-minute first build again unless the index was snapshotted (about 45 minutes to restore, estimate)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The MetadataIQ twin's catalog page is candid that Dell's paper runs
Elasticsearch in Docker on one Linux host, creates its example index
with 8 shards, and recommends 20 GB or more of disk, "a starting point,
not a sizing rule for hundreds of millions of documents". The twin's
own trace then puts 1,610 million documents from three clusters into
that index, and says running and backing up the host is the customer's
job. Nothing in the twin works out what that index needs or what
happens when its one host loses its disk.

This item adds a small, labelled sizing and recovery model:

| Quantity | Value | Basis |
|---|---|---|
| Documents | 1,610 M | the twin's three clusters (420 + 260 + 930 M) |
| Bytes per document on disk | 400 to 800 B | assumption (path, owner, sizes, times as keyword and numeric fields) |
| Primary index size | 0.64 to 1.29 TB | 1,610 M × 400 to 800 B |
| Per shard at Dell's example 8 shards | 80 to 161 GB | primary ÷ 8 |
| Shards to stay at or under 50 GB each | 13 to 26 | primary ÷ 50 GB, rounded up |
| Disk on one host | 0.91 to 1.82 TB | primary × 1.2 (merge and deleted-document room, assumed) ÷ 0.85 (Elasticsearch's default low disk watermark) |
| Daily changes | 21.6 M a day (1.3 % of documents) | the twin's 5 + 8 + 2 K changes a minute |

And the recovery question:

- **One host, one node:** Elasticsearch never puts a replica on the same
  node as its primary, so the index has no second copy. If the host's
  disk is lost, the index is gone until it is rebuilt from the clusters,
  and the rebuild is a new first build: at least the 310 minutes the
  twin gives the largest cluster (Singapore, 930 M entries), during which
  every question falls back to walking up to 60 M directories.
- **One host with a snapshot repository:** restoring 0.64 to 1.29 TB at
  an assumed 0.5 GB/s takes about 21 to 43 minutes, then the next
  scheduled cycle (30 minutes in the twin) brings it current.
- **Two hosts:** with one replica each host holds a full copy; a lost
  host costs nothing visible, and the surviving node rebuilds the
  replica when a second node returns.

The lesson for the twin: the index is off the cluster, which is the
point, but that makes it a second system with its own failure story,
and its single-host default has no copy.

## Motivation

- The twin's hero counter (`directoriesWalkedByQuery` = 0) holds only
  while the index exists. A failure scenario shows the counter's
  dependency honestly: lose the index and the 60 M-directory walk is
  back.
- The 20 GB recommendation versus a terabyte-scale index is the kind of
  gap a reader would otherwise carry into a real deployment.
- It does not overlap the schedule question (DCI-189 covers SyncIQ's
  interval, and the catalog has twice set aside a MetadataIQ interval
  item); this is about the index host.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerScaleMetadataIQ/backend/app/catalog.py`: the `elasticsearch`
  option (one Docker host, 8 shards in Dell's example, 20 GB or more of
  disk, "Running, securing and backing up this host is the customer's
  job").
- `engine.py`: the trace (first build 310 min for the largest cluster,
  786,135 batches of 2,048, 30-minute schedule, `indexAgeMinutes`,
  `docsInIndexK`, `changesNotInIndexK`).
- `counterfactual.py`: the tree walk the index replaces.
- No index size, shard size, disk figure or failure scenario.

## Proposed design

1. **`backend/app/indexhost.py`** (pure): `index_bytes(docs, bytes_per_doc)`,
   `per_shard_gb(index_bytes, shards)`, `shards_for(index_bytes,
   max_shard_gb=50)`, `host_disk_tb(index_bytes, overhead=1.2,
   watermark=0.85)`, `recovery_minutes(mode, ...)` for `rebuild`,
   `restore` and `replica`. Constants tagged `twin's`, `Elastic default`
   or `assumption`.
2. **Optional response block** `indexHost` on `/api/index`: the table
   above as a low-high pair per quantity.
3. **Scenario `index-lost`:** from steady state, the host's disk fails;
   steps show `docsInIndexK` at 0, the question falling back (the
   counterfactual's directory count), and then either the 310-minute
   rebuild or the restore-then-catch-up path. The default trace stays
   byte-identical.
4. **Catalog copy:** extend the `elasticsearch` option with the sizing
   table and the replica sentence, labelled as estimates.

## Implementation steps

1. Read Elastic's documentation for the shard-size guidance, the disk
   watermark defaults and replica allocation, and cite each in
   `sources.json` (the twin's rule: unpublished figures are said to be
   unpublished).
2. Write `indexhost.py` and tests: the table's low and high values, the
   replica rule (one node ⇒ zero replicas allocated), and monotonicity
   (more documents never need fewer shards or less disk).
3. Add the `index-lost` scenario with the invariants: the hero counter
   is non-zero exactly while the index is empty; after recovery it is 0
   again; the ledger closes on every step.
4. Add the block to the response, the copy to the catalog, and a tour
   beat on the scenario.

## Acceptance criteria

- Every number shown is a low-high pair from `indexhost.py`, and every
  assumed constant is named beside it.
- The default trace and its golden are unchanged.
- In `index-lost`, `directoriesWalkedByQuery` is non-zero only on the
  steps with an empty index, and the recovery path's duration matches
  `recovery_minutes`.

## Effort estimate with reasoning

M (about 4 to 6 hours): a small pure module, one scenario built from the
engine's existing steps and the counterfactual it already has, and
copy; most care goes into sourcing Elastic's defaults.

## Risks

- Bytes per document is the biggest unknown and moves every figure by
  2×; keep it a range and say so.
- Dell's paper may describe snapshot or multi-node practice this slot
  did not read; check it before writing the copy.
- The 310-minute figure is the twin's illustrative first build; read
  it from the engine so the scenario follows any change.

## Status history

- 2026-12-12: Proposed (08:00 ET slot). Document counts, batch size,
  first-build time and the host description from the MetadataIQ README
  and `catalog.py` on `add-ai-factory-twins` `5f368ec`; bytes per
  document, overhead and restore rate are this item's own assumptions,
  and the Elasticsearch defaults are to be confirmed in Elastic's
  documentation.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
