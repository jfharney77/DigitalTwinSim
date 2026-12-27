# DCI-269 Where DellExascale's metadata server comes back into the path: throughput is the lesser of the data servers' 6 TB/s and files opened per second times file size, so at 500,000 opens a second files under 12 MB never reach the 6 TB/s, a 110 KB image dataset gets 55 GB/s (0.9 %), and packing the same billion samples into 256 MB shards makes an epoch take 18 s instead of 33 minutes (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

`DellExascale`'s one idea is that the metadata server answers **one**
question per file (where do this file's stripes live?) and then leaves
the data path, so throughput becomes the sum of the data servers. The
twin enforces it: the `metadata` region is active only in `mount` and
`layout`, and every bulk phase streams from all four data servers at
48,000 Gbps (Dell's ~6 TB/s per-rack claim). Its own use cases warn in
passing that "small file operations can slow the whole cluster", but the
trace reads one large dataset and the warning is never quantified.

The question "one question per file" leaves open is how many files. Each
file costs an open, a layout and a close at the metadata server before
any byte moves. With M files a second through the metadata service and
files of size s:

  **throughput = min(D, M × s)**, with D = 6 TB/s,

so the metadata server sets the pace for every file smaller than
**s\* = D / M**:

| Metadata rate M (files/s, estimate) | Crossover file size s\* |
|---|---|
| 100,000 | 60 MB |
| 500,000 | 12 MB |
| 2,000,000 | 3 MB |

At M = 500,000 files/s (an illustrative mid value; three operations per
file at 1.5 million operations a second):

| File size | Throughput | Share of 6 TB/s |
|---|---|---|
| 110 KB (a typical training image) | 55 GB/s | 0.92 % |
| 1 MB | 500 GB/s | 8.3 % |
| 12 MB | 6 TB/s | 100 % |
| 256 MB (a packed shard) | 6 TB/s | 100 % |
| 4 GB (a checkpoint shard) | 6 TB/s | 100 % |

A dataset of a billion 110 KB samples (110 TB) takes **33 minutes per
epoch** to open at 500,000 files/s, against **18.3 s** to stream at
6 TB/s. Packed into 256 MB shards it is 429,688 files, 0.86 s of opens,
and the epoch is data-bound again at 18.3 s. The twin's lesson extends
to: **the metadata server leaves the path only for files big enough to
pay for the question.**

Two refinements the twin states, without new figures:

- A client may keep layouts between epochs (pNFS layouts can be held
  until the server recalls them), which removes the layout request but
  not the open and close; the crossover moves by the share of operations
  saved.
- A file smaller than one stripe unit lives on one data server, so small
  files spread across servers only in aggregate; the "every server
  streams" invariant holds for the dataset, not for each file.

## Motivation

- The twin's central claim is right for the workload it draws and silent
  about the workload most likely to break it. A single min() makes the
  boundary visible and keeps the claim honest.
- It ties two existing items without repeating them: DCI-185 (Approved)
  compacts small files in a lakehouse table for query planning cost;
  this is the same shape on a parallel file system's metadata path, and
  the fix is packing at write time, not compaction.
- `TWIN_IMPROVEMENTS.md` lists per-server bars and a straggler scenario
  for this twin; neither touches the metadata rate.

## Current state

- `DellExascale/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`): `DATA_SERVERS = ["ds1" … "ds4"]`, `BULK_PHASES`, phases
  `idle → mount → layout → stripe → feed → checkpoint → tier → steady`,
  `throughput_gbps` reaching 48,000, `layout_held`.
- `DellExascale/backend/app/usecases.py` (about lines 195 and 209): the
  two sentences on small files slowing the cluster.
- `DellExascale/frontend/src/components/DataCounters.tsx` (about line
  68): the counter text that says the metadata server drops out of the
  path.

## Proposed design

- `backend/app/smallfiles.py` (pure): `throughput(file_bytes,
  meta_files_per_s, data_bytes_per_s=6e12)`, `crossover_bytes(...)`,
  `epoch_seconds(samples, sample_bytes, shard_bytes=None, ...)`, with
  `meta_files_per_s` an input whose default is labelled illustrative and
  `data_bytes_per_s` derived from the engine's 48,000 Gbps.
- `/api/smallfiles?metaFilesPerS=…` returning the two tables above.
- Frontend: a small "file size against throughput" panel on the trace
  page during `feed`: a log-x line with the flat 6 TB/s roof and the
  sloped metadata line meeting at s\*, a marker for 110 KB and one for
  256 MB, and a slider for M.
- Use case text: replace "can slow the whole cluster" with the computed
  sentence for the default M.

## Implementation steps

1. Look in Dell's Exascale and Lightning material and PowerScale OneFS
   9.15 pNFS documentation for any metadata operation rate, layout
   caching behaviour and recommended file sizes; cite what exists and
   leave the rest as an input.
2. Write `smallfiles.py` and `tests/test_smallfiles.py` pinning the
   crossover table, the five-row throughput table and the epoch figures
   (2,000 s, 18.3 s, 0.86 s).
3. Add the endpoint, the panel and the use case sentence.
4. Tour question on the `layout` step: "The client asks one question per
   file. What if there are a billion files?"

## Acceptance criteria

- `throughput` is exactly min(D, M × s); D comes from the engine's
  constant, not a new one.
- The crossover table and the throughput table match to the digits
  above for the default inputs.
- The epoch for a billion 110 KB samples is metadata-bound and for
  256 MB shards data-bound, and the panel says which.
- The default trace's golden digest is unchanged.

## Effort estimate with reasoning

M (about 3 to 4 hours): one closed-form module, a small chart and a
sentence. Most of the risk is finding a defensible metadata rate, and
the item treats it as an input.

## Risks

- No Dell figure for metadata operations per second was found for this
  item; the default is illustrative and the lesson is the crossover
  formula, not a number.
- The Lightning File System has distributed metadata, unlike the pNFS
  form the twin narrates; distributed metadata raises M with the number
  of metadata servers, and the panel should show M as a sum, not a
  single server's rate.
- 6 TB/s is Dell's claim and is labelled so in the twin already.

## Status history

- 2026-12-13: Proposed (04:00 ET slot). Twin constants read from
  `DellExascale` at `add-ai-factory-twins` (`5f368ec`); tables from a
  scratch calculation of min(D, M × s), with M an estimate.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
