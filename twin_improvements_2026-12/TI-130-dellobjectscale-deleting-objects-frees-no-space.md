# TI-130 DellObjectScale: deleting a quarter of the objects at random frees no chunk at all, while deleting the oldest quarter frees 160 TB
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Objects share sealed chunks. A delete removes an index entry at once, but the
bytes stay until the whole chunk is dead or its survivors are copied out.
Whether capacity comes back depends on whether objects that die together were
written together.

## Current state
- `DellObjectScale/backend/app/engine.py`: `OBJECT_MB = 4`, `CHUNK_MB = 128`
  (32 objects a chunk), 120 million objects, 3,750,000 chunks, 480 TB logical,
  640 TB raw.
- The trace has put, encode, grow, list, search, rebalance and get. It has no
  delete, and no module in `backend/app` models reclamation (`readtail.py`
  mentions a garbage-collection pause only as a cause of a slow node).

## Proposed design
- A pure module `backend/app/reclaim.py`, served as `GET /api/reclaim` and
  shown on a use-case card beside the rebalance one. The trace is untouched.
- Inputs: fraction deleted, pattern (`random` or `oldest-first`), and a
  reclaim threshold (the share of a chunk that must be dead before its live
  objects are copied out).
- Random deletion of fraction p: dead objects per chunk are Binomial(32, p).
  Chunks fully dead = `chunks * p^32`; chunks above the threshold = the tail.
- Computed for this bucket with 25 % deleted at random: fully dead share
  5e-20, so zero chunks; share at least two thirds dead about 2.4e-7, about
  one chunk in 3.75 million. All 160 TB raw stays held.
- At 50 % random: share above two thirds is 2.5 %. At 75 %: 85 %.
- Oldest-first 25 %: 937,500 chunks empty, 160 TB raw released, nothing
  copied.
- Report: raw held, raw freed, bytes copied by reclamation, and the delay
  before capacity returns (from an illustrative copy rate).
- The card draws one chunk as 32 cells for each pattern.

## Implementation steps
1. Write `reclaim.py` with the closed forms.
2. Check them against a seeded simulation of 100,000 chunks (test only).
3. Add the endpoint, the card, and `apiFetch` wiring for static hosting.
4. Add the README paragraph with the sourced and estimated split.

## Acceptance criteria
- `p = 0` frees nothing and copies nothing; `p = 1` frees all 640 TB.
- The closed form matches the seeded simulation within three standard errors
  at p = 0.5 and 0.75.
- Oldest-first 25 % frees exactly 160 TB and copies 0 bytes.
- Freed plus held equals 640 TB in every row.
- `GET /api/object` is byte-identical to today.

## Sources to confirm
- Dell's ECS or ObjectScale documentation on garbage collection, partial
  chunk reclamation and its threshold. The two-thirds figure used above is an
  assumption for this spec, not a value read from a document.
- Whether small or large objects are placed differently (a 4 MB object may
  not share chunks the way the model assumes).
- The 4 MB object and 128 MB chunk are already the twin's values.

## Risks
- Real keys are not deleted independently at random; lifecycle rules often
  delete by age, which is the favourable case. Present both as ends of a
  range.
- Versioning and Object Lock keep deleted objects alive. State that the
  model assumes neither.
