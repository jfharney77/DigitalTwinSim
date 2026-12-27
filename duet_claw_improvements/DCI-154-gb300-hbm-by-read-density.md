# DCI-154 Fill DellProMaxGB300's HBM by bytes read per token, not by kind: the KV cache outranks every routed expert, so at 128k tokens of context keeping it in HBM gives 52 tokens/s and leaving it in LPDDR5X gives 14

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

DellProMaxGB300's engine places a ~480 GB mixture-of-experts model across
the GB300's two memories by hand: 220 GB in HBM3e ("attention, shared
layers and the most-used experts") and 260 GB in LPDDR5X, with each token
reading 12 GB from HBM and 3 GB from LPDDR5X. Decode speed is
`0.6 / (12/7100 + 3/396)` = 64 tokens/s. Two things are missing: why that
split, and where the KV cache goes. The KV cache is read in full on every
token, and it grows with the context.

The rule that answers both is short. Decode time per token is linear in
the bytes read from each pool, so the best placement fills HBM in order
of **read density**, the bytes read per token per byte stored: dense
layers and the KV cache have density 1, a routed expert has density equal
to how often the router picks it. This is a fractional knapsack, and the
greedy fill is optimal. It gives the twin three lessons:

1. The engine's 12 + 3 split is what a router whose popularity falls off
   like a Zipf law with exponent about 0.31 produces (45 % of the expert
   bytes carry 57 % of the expert reads).
2. The KV cache goes in HBM before any expert. At 128k tokens of context
   (an estimated 0.1 MB per token, 12.8 GB), keeping it in HBM and
   evicting the coldest 12.8 GB of experts gives 52.3 tokens/s; leaving it
   in LPDDR5X gives 14.4. At 320k tokens, 40.5 against 6.7.
3. The engine leaves 32 GB of HBM free of weights. With no context to
   hold, filling it with the next-hottest experts would give 72.5 tokens/s
   instead of 64.8; the free space is worth keeping only for the KV cache
   that a long context needs.

## Motivation

- The twin's one idea is one coherent memory: no explicit copies, and
  placement matters for speed, not for fit. Its README says so in words;
  the engine has no function that decides placement, so the twin cannot
  show *how much* placement matters or what moves when a prompt gets long.
- Long-context use is the main reason to buy a 748 GB deskside machine.
  The 3.6× gap at 128k is the number a buyer should see.
- No catalog item touches DellProMaxGB300. DCI-039 (NIM's KV cache from
  tokens) sizes a KV cache against a GPU's memory; it does not place one
  across two memories of different speed. DCI-145 (GB10 tensor or layer
  split) is about splitting across two machines.

## Current state

- `DellProMaxGB300/backend/app/engine.py`: `HBM_GB = 252`,
  `LPDDR_GB = 496`, `HBM_BW_GBPS = 7100`, `LPDDR_BW_GBPS = 396`,
  `WEIGHTS_HBM_GB = 220`, `WEIGHTS_LPDDR_GB = 260`,
  `HBM_GB_PER_TOKEN = 12.0`, `LPDDR_GB_PER_TOKEN = 3.0`,
  `ACHIEVED_FRACTION = 0.6`, `decode_rate()` gives 64 tokens/s;
  `DECODE_C2C_GBPS` is the LPDDR5X share at the token rate.
- No KV cache, no context length, no per-expert popularity.
- `visual_adoption.json`: ledger `storageReadGb = weightsHbmGb +
  weightsLpddrGb` (480 = 220 + 260) adopted; one C2C flow path adopted.

## Proposed design

- `DellProMaxGB300/backend/app/placement.py`:
  - `Item {name, gb, read_gb_per_token}` with density
    `read_gb_per_token / gb`.
  - `place(items, hbm_gb, reserve_gb) → (hbm_items, lpddr_items)`: sort
    by density, fill HBM greedily, split the boundary item fractionally
    (experts are many and small enough that a fraction stands for "some
    of the experts at that popularity").
  - `decode_tps(placement)`: the engine's `decode_rate` on the summed
    reads.
  - `model_items(context_tokens)`: dense part (estimate 8 GB, density 1),
    256 experts (472 GB in all, 7 GB read per token, Zipf popularity with
    exponent `s`), KV cache `kv_mb_per_token × context / 1000` GB with
    density 1.
- Calibration: `s` is fitted so that the engine's own split comes back
  (212 GB of experts in HBM carry 4 of the 7 GB expert reads); the fit
  gives s ≈ 0.312. All of 8 GB, 256, 7 GB, s and 0.1 MB per token are
  estimates and are labelled so.
- Worked table (scratch script, 32 GB kept free as in the engine):

  | Context | KV GB | Experts in HBM | HBM / LPDDR read per token | tokens/s, KV in HBM | tokens/s, KV in LPDDR |
  |---|---|---|---|---|---|
  | 0 | 0 | 212 GB | 12.0 / 3.0 | 64.8 | 64.8 |
  | 8k | 0.8 | 211.2 | 12.79 / 3.01 | 63.8 | 53.2 |
  | 32k | 3.2 | 208.8 | 15.16 / 3.04 | 61.1 | 34.6 |
  | 128k | 12.8 | 199.2 | 24.63 / 3.17 | 52.3 | 14.4 |
  | 320k | 32.0 | 180.0 | 43.57 / 3.43 | 40.5 | 6.7 |

  With no space kept free: 72.5 tokens/s at no context, 57.3 at 128k
  (KV in HBM) against 14.8 (KV in LPDDR5X).
- The marginal expert byte at the boundary carries about 0.013 GB of
  reads per token per GB, against 1 for the KV cache: that ratio, about
  75 to 1, is why the KV cache always wins the space.
- Trace: an additive `long-context` scenario (prefill a 128k prompt,
  then decode) with `kvCacheGb`, `kvInHbm`, `expertsInHbmGb` and the
  token rate; today's default trace keeps its digest (`context = 0` gives
  the engine's own numbers).
- Map: the existing HBM and LPDDR5X regions get a stacked fill (dense,
  hot experts, KV, cold experts) and a toggle "KV in LPDDR5X" that shows
  the slower rate, which also gives `CompareView` a real second case.

## Implementation steps

1. Look for the published per-token KV size and expert count of a model
   of this size class (the engine's model is illustrative; cite a real
   model card for the order of magnitude, or keep the estimate labelled).
2. Write `placement.py` with tests: greedy equals brute force on small
   random instances; `context = 0` reproduces 12.0 / 3.0 and 64 tokens/s;
   the table above pinned to 0.1 tokens/s; tokens/s nonincreasing in
   context; KV-in-HBM never slower than KV-in-LPDDR5X.
3. Add the scenario and fields behind defaults that keep every digest.
4. Draw the stacked fills and the toggle in `DeskView`; add the second
   case to `CompareView`.

## Acceptance criteria

- `place` is proved optimal by the brute-force test and reproduces the
  engine's split at zero context.
- The 128k row reads 52.3 and 14.4 tokens/s (±0.1) with the stated
  estimates, and the twin labels every estimate.
- The default trace's golden digest is unchanged.

## Effort estimate

M, about 4 to 6 hours. One pure module with a brute-force check, one
additive scenario, and two layers on an existing map. No new physics.

## Risks

- Real inference stacks page the KV cache and may not let a user pin
  it; the twin shows the best placement, which a runtime may or may not
  reach, and must say so.
- Expert popularity shifts with the prompt; a fixed Zipf law is a mean.
  A second scenario with a flatter router (s = 0) shows the worst case.
- `ACHIEVED_FRACTION` is applied to both pools alike; if LPDDR5X over
  NVLink-C2C achieves a different fraction, the gap grows or shrinks, and
  the spec should carry it as a second constant.

## Status history

- 2026-12-09: Proposed (08:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing placement.py and PlacementPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
