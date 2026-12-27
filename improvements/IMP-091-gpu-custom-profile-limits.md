# IMP-091 Bound GPU's posted die profile and trace length

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `GPU/backend/app/models.py`, `GPU/backend/app/main.py`

## Problem
`SimulateRequest` carries a whole `GpuProfile`, so the caller describes the die. `SMGrid` has `ge=1` and no upper bound, and `Bandwidth.bytes_per_cycle` and `macs_per_cycle` are plain `int`s. Measured against `/api/simulate`:

- `bytesPerCycle: 0` or `macsPerCycle: 0` answers 500.
- `bytesPerCycle: -5` answers 200 with a full trace.
- `sm: {rows: 200, cols: 200}` with N=8 returns 54 MB.
- The default profile with `N: 64, tileSize: 1` returns 663 MB, 528,386 states, after 27 seconds.

The UI's N slider stops at 8 (`Controls.tsx`), but the API allows 64. `/api/tune` and `/api/moe` take the same posted profile.

## Proposed change
- `Bandwidth`: `Field(gt=0)` on both rates.
- `SMGrid`: upper bounds that fit every shipped die, plus a validator on `GpuProfile` capping total lanes (the largest entry in `profiles.py` sets the floor for the cap).
- Before simulating, estimate the number of states from M, K, N and tile size and answer 422 above a cap such as 20,000, saying which tile size would fit. N=16 with T=1 is 8,450 states and 10 MB, so that stays allowed.

## Implementation steps
1. Add the bounds in `models.py`.
2. Add `estimate_states(workload)` beside `resolve_dims` in `engine.py`, pure, and check it in `_simulate` and `post_tune`.
3. Test the estimate against real trace lengths over a small grid of workloads.
4. Add tests for each request above.

## Acceptance criteria
- None of the four requests answers 500 or returns more than 20 MB.
- Every profile in `profiles.py` and every existing test still passes.
- The estimate equals the true length for matmul, and is an upper bound for `mlp_step` and `llm_decode`.

## Risks
The cap must cover the chained workloads at their slider maxima, which I did not measure; take those lengths first and set the cap above them.
