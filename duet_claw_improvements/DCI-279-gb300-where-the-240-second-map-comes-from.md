# DCI-279 Where DellProMaxGB300's 240-second model load comes from: 480 GB in 240 s is 2.0 GB/s, a page-fault loader's pace rather than the drives' (one Gen4 x4 drive reads it in about 69 s, four striped in about 17 s, estimates), so the twin names the loader and the drive layout as inputs, keeps 240 s as the default, and shows that with a parallel reader the 90 s boot, not the load, is the longest wait before the first token

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellProMaxGB300's trace says the model load ("map") is the longest stage
because "reading 480 gigabytes off even very fast drives takes minutes".
The trace gives it 240 s (from 165 s to 405 s), which is 2.0 GB/s. The
twin's own catalog says the machine has four 4 TB M.2 PCIe Gen4 x4
drives. One such drive streams at roughly 7 GB/s (estimate; a Gen4 x4
link tops out near 7.9 GB/s), so the drives are not what makes it 240 s.
How the software reads the file is.

| Loader path (estimates) | Rate | 480 GB takes | Longest stage before the first token |
|---|---|---|---|
| Memory-mapped file, weights faulted in page by page, one thread (today's 240 s) | ~2.0 GB/s | 240 s | the load |
| Parallel buffered reads, model on one drive | ~6.7 GB/s | ~72 s | the boot (90 s) |
| Parallel direct reads, model striped over four drives | ~26.6 GB/s | ~18 s | the boot (90 s) |

So the item turns one illustrative number into a small, honest model:
the load time is `model size / min(drive layout rate, loader rate)`, the
default stays 240 s so nothing in the trace moves, and a reader can see
that a parallel reader makes the load shorter than the boot (90 s), and
a parallel reader on a striped volume makes it shorter than the
power-on's memory training (72 s) as well.

It also adds the one capacity check the load raises. The 496 GB of
LPDDR5X must hold the 260 GB of weights placed there, plus whatever the
loader caches while it reads. A buffered loader that keeps the whole
480 GB file in the page cache while also placing 260 GB would need
about 756 GB with the system's own 16 GB, so it must drop pages as it goes or map the LPDDR half
straight from the cache. The twin shows which loaders fit.

## Motivation

- The twin teaches "coherence removes the copy, never the read". That
  lesson is right, but the trace currently implies the read is slow
  because of the drives, which it is not.
- People who buy this machine wait for the load every session. Telling
  them that the drives can do it in about a minute or less, and that the
  loader and volume layout decide, is advice they can act on.
- The stage times (3, 72, 90 and 240 s) are already in the trace; only
  the 240 s lacks a basis.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`), engine run unchanged:

- `DellProMaxGB300/backend/app/engine.py`: `MODEL_GB = 480` (220 GB in
  HBM, 260 GB in LPDDR5X), `HBM_BW_GBPS = 7100`, `LPDDR_BW_GBPS = 396`,
  `C2C_BW_GBPS = 900`; phase clocks `off 0, power 3, post 75, boot 165,
  map 405, prefill 407, decode 409, sustained 4009` seconds;
  `storage_read_gb` goes to 480 at the map step. No storage rate
  constant exists; the 240 s is written into the step.
- `DellProMaxGB300/backend/app/catalog.py`: storage option "4x 4 TB
  M.2 NVMe (16 TB), Gen4, self-encrypting": "Four 4 TB M.2 2280 PCIe
  Gen4 x4 TLC SSDs ... per Dell's configuration. A ~480 GB model takes
  minutes to read even from four drives".
- `anatomy.py` labels the drives "4x NVMe · 16 TB" (PCIe Gen4).
- DCI-154 (HBM placement by bytes read per token) changes what goes in
  HBM, not the load; DCI-165 (users per box) does not touch the load.

## Proposed design

### Constants (`DellProMaxGB300/backend/app/load.py`, pure)

| Name | Value | Source |
|---|---|---|
| `GEN4_X4_LINK_GBPS` | 7.88 | 16 GT/s x 4 lanes x 128/130, PCIe Gen4 arithmetic |
| `DRIVE_SEQ_READ_GBPS` | 7.0 | estimate; to read from the drive's datasheet if Dell names the model |
| `DRIVES` | 4 | twin's catalog (Dell's configuration) |
| `MMAP_FAULT_GBPS` | 2.0 | estimate chosen so the default reproduces today's 240 s |
| `BUFFERED_PARALLEL_EFF` | 0.95 | estimate |
| `DIRECT_STRIPED_EFF` | 0.95 | estimate |
| `OS_RESERVE_GB` | 16 | estimate |

### Model

```python
Loader = Literal["mmap-faults", "parallel-buffered", "parallel-direct"]
Layout = Literal["one-drive", "four-striped"]

def layout_gbps(layout: Layout) -> float:
    n = 1 if layout == "one-drive" else DRIVES
    return n * min(DRIVE_SEQ_READ_GBPS, GEN4_X4_LINK_GBPS)

def load_seconds(model_gb: float, loader: Loader, layout: Layout) -> float:
    if loader == "mmap-faults":
        rate = min(MMAP_FAULT_GBPS, layout_gbps(layout))
    elif loader == "parallel-buffered":
        rate = BUFFERED_PARALLEL_EFF * layout_gbps(layout)
    else:
        rate = DIRECT_STRIPED_EFF * layout_gbps(layout)
    return model_gb / rate + HBM_GB / C2C_BW_GBPS   # staging into HBM: 220 / 900 = 0.24 s

def lpddr_peak_gb(loader: Loader, drop_after_copy: bool) -> float:
    # weights placed in LPDDR5X, plus the page cache the loader holds at its peak
    if loader == "mmap-faults":       # the cache is the placement for the LPDDR half
        placed, cache = 0, (LPDDR_WEIGHTS_GB if drop_after_copy else MODEL_GB)
    elif loader == "parallel-buffered":
        placed, cache = LPDDR_WEIGHTS_GB, (0 if drop_after_copy else MODEL_GB)
    else:                             # direct reads bypass the cache
        placed, cache = LPDDR_WEIGHTS_GB, 0
    return OS_RESERVE_GB + placed + cache
```

`mmap-faults` maps the LPDDR half straight from the page cache, so its
peak is 16 + 480 GB of cache (the HBM half's pages until they are
copied and dropped) = 496 GB, exactly the pool, which is why the twin
also offers "drop after copy" as a flag that brings it to 276 GB.
`parallel-buffered` that keeps its cache peaks at 756 GB and does not
fit; with "drop after copy" it fits. `parallel-direct` bypasses the
cache and peaks at 276 GB. These are the twin's own numbers, derived
from its constants, and the table on the page shows them.

### Trace and UI

- `GET /api/inference?loader=...&layout=...&dropAfterCopy=...` (defaults
  `mmap-faults`, `one-drive`, `true`) shifts every clock after the map by
  `load_seconds - 240`. The default trace is byte-identical, so the
  golden digest holds.
- The map step's text cites the formula and the binding term ("the
  loader", "one drive's read rate", "four drives"), and the counters
  show `loadSeconds`, `loadBoundBy` and `lpddrPeakGb` against 496.
- A one-line comparison under the timeline: "longest wait before the
  first token: load 240 s / boot 90 s".

## Implementation steps

1. Look for the drive model in Dell's GB300 technical guide or spec
   sheet; if found, read its datasheet's sequential read and replace the
   estimate; otherwise keep the label.
2. Write `load.py` with tests: default `load_seconds` is 240.2 s (240 s
   plus the 0.24 s staging, rounded to 240 in the trace); one drive
   buffered about 72 s; four drives direct about 18 s; `lpddr_peak_gb`
   for each loader with and without dropping.
3. Thread the three query parameters through `simulate()` with the
   default reproducing the golden trace exactly.
4. Update the map step's three reading levels and the storage catalog
   entry so neither blames the drives.
5. Add the counters and the comparison line in the frontend.

## Acceptance criteria

- The default trace and golden digest are unchanged; `explicitCopiesGb`
  stays 0 on every path.
- With `parallel-direct` and `four-striped`, the map stage is shorter
  than both the POST (72 s) and the boot (90 s) stages.
- Every loader and layout pair reports a `loadBoundBy` and an LPDDR peak,
  and pairs whose peak exceeds 496 GB are marked as not fitting.
- No text says the drives make the load take minutes unless the chosen
  layout and loader make them the binding term.

## Effort estimate with reasoning

M (about 4 hours). One pure module of a few functions, a parameterised
offset to existing phase clocks, three text edits and two counters. The
only research is finding the drive model, which may not be published.

## Risks

- Drive model and read rate may not be published by Dell; the estimate
  is labelled and the lesson (the loader, not the drives) holds across
  any Gen4 x4 drive.
- Whether the four drives are striped by default is not known; the
  layout is an input, defaulting to one drive.
- The page-cache accounting is a simplification of Linux's behaviour;
  it is presented as a capacity check, not a prediction of eviction.

## Status history

- 2026-12-13: Proposed (12:00 ET slot). `engine.py`, `catalog.py` and
  `anatomy.py` read on `5f368ec`; phase clocks from running the
  unchanged engine.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
