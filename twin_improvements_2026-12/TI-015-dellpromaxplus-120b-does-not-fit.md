# TI-015 DellProMaxPlus: by the twin's own size per weight, the "up to 120 billion" model does not fit in 64 GB

- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The card text gives Dell's ceiling of about 120 billion parameters at MXINT4, then says "by that arithmetic" a 109-billion model takes 61 GB. 61 GB for 109 billion is 4.48 bits a weight, and at that rate 120 billion takes 67 GB. Show what decides the ceiling: bits per weight, plus the room the cache and runtime need.

## Current state
- `DellProMaxPlus/backend/app/engine.py` sets `MODEL_GB = 61` and calls it "roughly four bits".
- `anatomy.py` (AI memory region), `catalog.py` (card and quantization options) and `tour.py` repeat 120B beside 61 GB. None computes 120B's size.
- `context.py` (DCI-164) sizes the KV cache in the 3 GB left beside 61 GB.

## Proposed design
- Pure `fit.py`: `weights_gb = params * bits / 8`; `max_params(bits, reserve_gb, cache_gb) = (64 - reserve - cache) * 8 / bits`.
- A table over 4.0, 4.25, 4.5, 6 (MXFP6) and 16 bits:

| Bits | 109B | 120B | Fits 64 GB |
|---|---|---|---|
| 4.0 | 54.5 | 60.0 | both |
| 4.25 | 57.9 | 63.75 | both, 120B with 0.25 GB left |
| 4.5 | 61.3 | 67.5 | 109B only |

- State which per-weight figure the twin uses and why (element bits plus the shared exponent per block).
- With the 0.5 GB runtime reserve `context.py` already uses, show the largest model that leaves room for an 8,192-token cache.
- Reword the four places: Dell's 120B is Dell's figure; this twin's estimate of size per weight does not reproduce it, or does with no room for a conversation.
- UI: the table on the components page. Trace unchanged.

## Implementation steps
1. Read Qualcomm's MXINT4 definition (element width, exponent width, block length) and Dell's brief wording.
2. Choose bits per weight from it; if 4.25, decide with the owner whether `MODEL_GB` moves from 61 to 58 (that changes DCI-164's numbers).
3. `fit.py`, endpoint, table, string edits, `L(...)` variants.

## Acceptance criteria
- `weights_gb(109e9, bits_used)` equals `MODEL_GB` within 1 GB.
- `weights_gb(120e9, 4.5) > 64`.
- A test fails if any served string says 120B fits without naming the bits and reserve.
- With `MODEL_GB` unchanged, every trace and context digest is unchanged.

## Sources to confirm
- Qualcomm's MX format documentation; OCP MX uses one 8-bit scale per 32 elements (4.25 bits), to be checked against what the AI 100 does.
- 61 GB is the twin's estimate, not a published file size.

## Risks
- Real containers mix precisions and add tables, so no single bits figure is exact. Present a range.
- Moving `MODEL_GB` touches context, tour and Learn pins; keep it a separate, approved change.
