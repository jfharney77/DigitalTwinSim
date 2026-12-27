# DCI-166 Draw what each collective uses on DellPowerEdgeXE9785L's NodeView: one pair lights 1 of 28 links, one ring lights 8, and seven directed rings light all 28 in both directions

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`NodeView` draws the XE9785L's 28 Infinity Fabric links as one state: dim
and dashed before the `mesh` phase, all equally bright after it. The twin's
lesson is a trade (a pair talking alone gets one 153.6 GB/s link, a seventh
of the GPU's 1,075.2 GB/s), but the drawing never shows a pattern of traffic,
so every link looks equally used whatever the GPUs are doing.

This item adds a traffic-pattern picker to the trace view and draws, on the
existing mesh, which links a pattern uses and in which direction:

- **One pair:** 1 of 28 links lit, the other 27 drawn idle. Each of the two
  GPUs uses 1 of its 7 links: 14 % of its fabric.
- **One ring (the usual ring all-reduce):** 8 of 28 links lit, each carrying
  one direction only. Each GPU sends on 1 link and receives on 1: still
  1/7 of its fabric in each direction.
- **Three rings plus a matching:** K8 splits into 3 Hamiltonian cycles
  and 1 perfect matching (24 + 4 = 28 links). Three bidirectional rings
  use 24 links; the four matching links stay idle unless the pattern uses
  them as pairs.
- **Seven directed rings (all-to-all at full rate):** the complete
  directed graph on 8 GPUs splits into 7 directed Hamiltonian cycles
  (Tillson's theorem holds for every n except 4 and 6), so 7 rings, one per
  outgoing link, use all 56 directed arcs. Every GPU sends on all 7 links
  and receives on all 7: 1,075.2 GB/s.

A caption under the map states the GPU's share in each case, from the
engine's own `pairGbps` and `gpuFabricGbps`, so the trade the README states
in words is on the drawing.

## Motivation

The XE9785L twin exists to contrast a switchless full mesh with the XE9680's
NVSwitch. The reader learns the number (1/7) from a counter and the anatomy
text; the drawing, which is the twin's main surface, shows a uniformly lit
mesh. Colouring the links by use makes the counter's claim visible, and it
adds one real lesson the twin does not yet carry: a single ring wastes the
mesh, and the collective library has to decompose the mesh into several
rings to reach the full rate.

## Current state

- `DellPowerEdgeXE9785L/frontend/src/components/NodeView.tsx` (209 lines):
  draws `anatomy.links` as `<line>`s inside `<g className="mesh">`, stroke
  `var(--accent)` at 0.75 opacity when `meshLive`, else dashed `#3a4a5e`.
  No per-link state.
- `DellPowerEdgeXE9785L/backend/app/anatomy.py`: the 28 links as data
  (`links`, each with `id`, `a`, `b`); the GPUs on a ring (octagon) with an
  empty centre; stats "153.6 GB/s / 1,075.2 GB/s bidirectional (AMD)".
- `PowerOnState` carries `pairGbps` and `gpuFabricGbps` (153.6 / 1,075.2
  once meshed); tests assert `gpuFabricGbps == 7 × pairGbps`.
- Nothing in the backend names a traffic pattern. `main` has no XE9785L.

## Proposed design

Backend (pure, in a new `DellPowerEdgeXE9785L/backend/app/patterns.py`):

```python
class LinkUse(BaseModel):          # camelCase JSON like the rest
    link_id: str
    forward: bool                  # a -> b carries traffic
    backward: bool                 # b -> a carries traffic

class TrafficPattern(BaseModel):
    id: Literal["pair", "ring", "three-rings", "seven-rings"]
    label: str
    links_used: int                # distinct undirected links with any traffic
    arcs_used: int                 # directed arcs, out of 56
    gpu_egress_share: float        # egress links per GPU / 7 (max over GPUs)
    gpu_egress_gbps: float         # share x gpuFabricGbps / 2 per direction
    uses: list[LinkUse]
```

- `pair`: GPUs 0 and 1, both directions on one link.
- `ring`: the cycle 0→1→…→7→0, forward only.
- `three-rings`: the Walecki construction for K8 (fix GPU 7, rotate a
  zig-zag path on 0..6 three times), both directions; the 4 matching links
  idle.
- `seven-rings`: a directed Hamiltonian decomposition of K8*, built at
  import time by a small backtracking search over the 56 arcs (seeded, no
  randomness), with the result pinned in a test.

The engine is unchanged; `GET /api/poweron` gains `patterns:
list[TrafficPattern]` beside the trace, so goldens of the trace itself do
not move (the response digest gets one `--accept` with this reason).

Frontend:

- `PowerOnControls.tsx`: a four-way segmented picker, shown from the `mesh`
  step on (before it, the links are not trained and the picker is disabled
  with its reason).
- `NodeView.tsx`: new optional prop `linkUse?: Map<string, LinkUse>`. A used
  link draws at full accent with an arrowhead per used direction (a
  `<marker>` at the 0.6 and 0.4 points of the line, so both directions fit);
  an unused link draws at 0.2 opacity. Without the prop the map draws
  exactly as now, so tours and goldens of the drawing are unchanged.
- A one-line caption under the map: "One ring: 8 of 28 links, each GPU
  sends on 1 of 7 (76.8 of 537.6 GB/s each way)." Numbers come from the
  pattern, never typed in the component.
- Colours from the shared palette; arrowheads also differ in shape, not
  only colour, for the contrast check (`e2e/svg_contrast.json`).

## Implementation steps

1. Write `patterns.py` with the four constructions and `TrafficPattern`;
   confirm against the anatomy that every `LinkUse.link_id` exists and
   that a pattern's arcs never repeat.
2. Tests (`tests/test_patterns.py`): pair uses 1 link; ring uses 8 arcs on
   8 distinct links, each GPU out-degree 1; three-rings uses 24 links and
   leaves a perfect matching of 4; seven-rings uses all 56 arcs exactly
   once, each a single 8-cycle; `gpu_egress_gbps` equals
   `out_degree / 7 × gpuFabricGbps / 2` for every pattern.
3. Add `patterns` to the response model and `types.ts`; check the
   camelCase keys by hand (`linksUsed`, `arcsUsed`, `gpuEgressShare`).
4. Add the picker and the `linkUse` prop; keep the tour's camera and layer
   peel working (a pattern only changes stroke and markers).
5. Run the root `pytest`, `scripts/golden.py --check` (accept the response
   digest with this item's reason), `npm run build` and the contrast check.

## Acceptance criteria

- Picking "One ring" lights exactly 8 links with one arrow each; "Seven
  rings" lights all 28 with two arrows each; "One pair" lights 1.
- The caption's numbers equal the pattern's fields, which the tests tie to
  `pairGbps` and `gpuFabricGbps`.
- With no pattern picked, the SVG is byte-identical to today's (snapshot
  test).
- The picker is disabled before `mesh`, with a reason, so the drawing never
  shows traffic on untrained links.

## Effort estimate with reasoning

M (about 4 to 5 hours). The constructions are small and testable; the
directed decomposition needs a short search and a pinned result. The
frontend change is one prop, one picker and a marker definition.

## Risks

- AMD's 153.6 GB/s is bidirectional; the per-direction figure (76.8 GB/s)
  is the twin's arithmetic, stated as such in the caption's tooltip.
- Real collective libraries choose their own ring sets and may not use all
  seven directed rings; the caption says what the mesh allows, not what a
  given library achieves.
- Arrowheads at map scale may crowd near the octagon's centre; the 0.6/0.4
  placement keeps them off the GPU blocks, and the snapshot test catches
  overlap regressions only by eye, so check the build visually.

## Status history

- 2026-12-09: Proposed (20:00 ET slot). `NodeView.tsx` and `anatomy.py`
  read on `add-ai-factory-twins` (`5a22ed8`); link counts and the K8
  decompositions are standard graph facts; per-link figures are the
  twin's own.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
