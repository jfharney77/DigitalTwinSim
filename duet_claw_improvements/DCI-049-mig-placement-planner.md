# DCI-049 A MIG placement planner: which tenant mixes fit, and the request order that strands a GPU

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

The NvidiaMIG twin already holds NVIDIA's profile table and the fixed start
positions each profile may use (`PROFILES`, `PLACEMENTS` in `anatomy.py`),
and its catalog says "placement is not free either". It never uses them to
decide anything: the trace draws one hand-picked layout. This item adds a
small pure planner that, given a list of instance requests, says whether
they fit, where each one goes, and what a naive allocator would have done
instead. The headline case is two requests: a `1g.10gb` then a `4g.40gb`.
First-fit puts the small one at position 0, and the `4g` (which may only
start at 0) is refused with seven of eight memory slices free. Placing the
small one high (position 6) fits both.

## Motivation

- MIG fragmentation is a real operational surprise: `nvidia-smi` refuses an
  instance although the free-slice count says it fits. The twin has every
  datum needed to explain it and currently only mentions it in prose.
- It turns the catalog's "Layouts and placement" section into something the
  reader can try, and it gives `future_enhancements/27`'s graded labs an
  obvious MIG lab (find an order that fits a mix) without building that lab
  here.
- Distinct from DCI-009 (balancing idle GPUs across an AI factory) and from
  `NvidiaRunAI` (job scheduling across GPUs); this is packing inside one GPU.

## Current state

All paths on `add-ai-factory-twins`.

- `NvidiaMIG/backend/app/anatomy.py`: `MEMORY_SLICES = 8`, `SM_SLICES = 7`,
  `PROFILES` (sm, mem, l2, engines, GB per profile), `PLACEMENTS` (start
  positions in memory slices, from the A100 `nvidia-smi mig -lgipp` listing,
  with a comment that NVIDIA prints none for the H100 and that Scaleway's
  documentation shows the same listing on an H100 PCIe), and the fixed
  `LAYOUT` the trace draws.
- `NvidiaMIG/backend/app/engine.py`: narrates "3x 2g.20gb created at
  placements 0, 2, 4" and "1g.20gb created at placement 6"; no validation of
  arbitrary layouts.
- `NvidiaMIG/backend/app/catalog.py`: "Layouts and placement" options
  (`l-mixed`, `l-seven`, …) as prose.

## Proposed design

### Pure module `NvidiaMIG/backend/app/planner.py`

```
Placement = tuple[str, int]        # (profile, start memory slice)

def fits(layout: list[Placement]) -> bool
    # each start is in PLACEMENTS[profile]; memory ranges
    # [start, start + mem) are disjoint and inside 0..7;
    # Σ sm ≤ SM_SLICES; and the mix is in SUPPORTED (below)

def first_fit(requests: list[str]) -> list[Placement | None]
    # lowest allowed start that fits, in request order (the naive rule)

def plan(requests: list[str]) -> list[Placement] | None
    # exact search over the request multiset: try profiles largest-first,
    # each at its allowed starts, backtrack; ≤ 7 instances, so at most a
    # few thousand nodes. Returns a fitting layout or None.

def stranded(layout) -> dict
    # free memory slices, free SM slices, and the profiles that could
    # still be created: shows "7 slices free, 4g.40gb still refused"
```

### The supported-combination list

Raw packing under the twin's table admits more mixes than NVIDIA supports.
Enumerated while writing this spec: 78 maximal layouts and 38 distinct
maximal profile mixes satisfy only the slice and placement rules. NVIDIA's
MIG user guide lists a fixed table of supported combinations per GPU, and
some raw mixes (for example `1g.10gb`
with `1g.20gb` side by side) may not be among them. So `fits` must also
check membership in a `SUPPORTED` list transcribed from NVIDIA's guide for
the H100 80 GB, with the source cited in `sources.json`, and the planner
must never present a mix outside it as valid. Settling that list is the
first implementation step.

### Worked cases (computed while writing this spec, slice rules only)

| Requests, in order | First-fit | Planner |
|---|---|---|
| 1g.10gb, 4g.40gb | 1g at 0; 4g refused | 1g at 6, 4g at 0 |
| 2g.20gb, 4g.40gb | 2g at 0; 4g refused | 2g at 4, 4g at 0 |
| 1g.20gb, 1g.20gb, 3g.40gb | 0, 2, then 3g at 4 | 6, 4, then 3g at 0 |
| 1g.10gb, 3g.40gb, 3g.40gb | 3g at 4, second 3g refused | also refused: the mix does not fit (two 3g use all 8 memory slices) |

The last row is the control: a planner cannot create room that is not there,
and the twin says which of the two cases the reader is in.

### Surfacing it

- A `POST /api/plan` endpoint (thin wrapper) and a "Try a layout" panel on
  the existing `SliceControls` page: pick up to seven profiles in order, see
  first-fit and the planner side by side on the existing lane drawing, with
  refused requests drawn as an outline that does not fit.
- A tour beat after `partition`: "seven slices free, and still no".

## Implementation steps

1. Transcribe NVIDIA's supported H100 80 GB combinations into
   `anatomy.SUPPORTED` with the guide's URL; reconcile with the existing
   `PLACEMENTS` comment.
2. `planner.py` with tests: the four worked cases; `fits(LAYOUT)` is true for
   the drawn layout; every layout `plan` returns satisfies `fits`; `plan`
   finds a layout whenever any permutation of the requests fits (checked by
   brute force over permutations for all multisets up to 4 requests).
3. Endpoint and panel; the AST purity check the twin's other modules use.
4. Tour beat and a catalog link from "Layouts and placement".

## Acceptance criteria

- `1g.10gb, 4g.40gb` shows first-fit refusing the `4g` with seven memory
  slices free, and the planner fitting both.
- No layout outside `SUPPORTED` is ever shown as valid.
- Backend tests pass; the frontend builds; the existing trace and its
  digest pin (from `bf67a14`) are unchanged.

## Effort estimate with reasoning

M (4 to 6 hours). The data exists; the search is tiny; most of the time is
transcribing and citing NVIDIA's supported list and the panel.

## Risks

- `PLACEMENTS` is the A100 listing applied to an H100 (the twin already says
  so). If the H100's real listing differs, the worked cases change; the
  tests pin them to whatever the cited source says.
- Real drivers also place compute instances inside GPU instances; this item
  stops at GPU instances and says so.

## Status history

- 2026-12-05: Proposed. Enumeration and worked cases computed under the
  twin's own `PROFILES` and `PLACEMENTS` while writing the spec.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `NvidiaMIG/backend/app/planner.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: The stranding shown is first-fit's, not necessarily the driver's.
