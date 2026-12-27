# DCI-039 NIM's KV cache from tokens: how much shorter "a shorter context" is

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

The NvidiaNIM twin classifies each profile with NVIDIA's three words,
"compatible", "low memory" (fits "only with a shorter context length") and
"incompatible", but its KV cache is a flat `KV_CACHE_GB = 20`, so it can never
say how much shorter. Its docstring admits the stand-in: "The twin's stand-in
for 'with a shorter context' is the weights alone fitting." This item derives
the KV cache from the illustrative model's shape and a context length, then
answers the two questions the class names raise: **the longest context that
fits** on a low-memory profile, and **how many conversations of a given
length fit at once** on a compatible one. The existing classes and the
selected profiles stay exactly as they are.

## Motivation

- The twin's trace already explains that the KV cache is "working memory
  for the conversations" and that a low-memory profile needs "a shorter
  context", and `sources.json` cites NIM's environment-variable page that
  lists `NIM_MAX_MODEL_LEN`. The number a reader would want next, how short,
  is one division away and is missing.
- KV cache sizing is the arithmetic that decides real LLM deployments
  (concurrency per GPU, whether a long-context profile is usable), and it is
  exact, not an estimate, once the model's shape is fixed.
- The GPU twin's spec_26 (`GPU/backend/app/llm.py`) models KV traffic per
  token for one die's matmuls; it does not size a cache against GPU memory.
  DCI-034 is Triton's batching delay. Neither overlaps.

## Current state

All paths on `add-ai-factory-twins`.

- `NvidiaNIM/backend/app/engine.py`: `PARAMETERS_BILLION = 30`,
  `BYTES_PER_PARAMETER = {"bf16": 2, "fp8": 1}`, `KV_CACHE_GB = 20`,
  `ACTIVATIONS_GB = 2`, `OVERHEAD_GB_PER_GPU = 2`; `estimate_gb(precision,
  tp) = weights + KV + activations + overhead × tp`; `classify` returns
  low-memory when the per-GPU estimate exceeds GPU memory but the per-GPU
  weights fit. Hosts: A is 1 × 80 GB, B is 2 × 48 GB.
- `NvidiaNIM/backend/tests/test_engine.py` pins `estimate_gb("bf16", 1) ==
  84`, `estimate_gb("fp8", 1) == 54` and the per-GPU set `{84, 43, 54, 28}`.
- Today's verdicts: host A selects `fp8 tp1` (54 GB fits), lists `bf16 tp1`
  as low-memory (84 > 80); host B selects `bf16 tp2` (43 per GPU).
- `NvidiaNIM/backend/app/models.py` `ProfileVerdict`: description,
  precision, tensor_parallel, weights_gb, estimated_gb_per_gpu, fit,
  selected.

## Proposed design

### The arithmetic

For a decoder with L layers, H_kv key-value heads (grouped-query attention)
and head dimension d, each token stores one key and one value vector per
layer:

```
kv_bytes_per_token = 2 × L × H_kv × d × bytes_per_kv_element
kv_bytes(S, n)     = kv_bytes_per_token × S × n     # S tokens of context, n sequences
```

The twin's model is deliberately unnamed, so the spec fixes an illustrative
shape for a 30B GQA decoder and labels it so: **L = 48, H_kv = 8, d = 128**,
KV kept in bf16 (2 bytes) by default. Then kv_bytes_per_token = 196,608 B
(about 0.2 MB per token), and the twin's full context is set to
**S_max = 102,400 tokens**, where the cache is 20.13 GB: the twin's existing
"20 GB", now derived.

Free memory for the cache on a profile (summed over its tp GPUs, since the
cache shards with the model):

```
kv_free = gpu_memory × tp − weights − activations − overhead × tp
max_context = floor(kv_free / kv_bytes_per_token / 16) × 16     # paged blocks of 16 tokens
concurrent(S) = floor(kv_free / (kv_bytes_per_token × S))
```

The block size of 16 tokens is vLLM's default page size; the twin's
profiles are `vllm-…` per their descriptions. Mark it as such and re-check
against the vLLM documentation when building.

### Worked numbers (computed while writing this spec)

| Host, profile | Class today | KV free | Longest context that fits | Conversations at 102,400 | Conversations at 8,192 |
|---|---|---|---|---|---|
| A (1 × 80 GB), bf16 tp1 | low memory | 16 GB | **81,376 tokens** (79 % of full) | 0 | 9 |
| A, fp8 tp1 (selected) | compatible | 46 GB | 233,968 | 2 | 28 |
| B (2 × 48 GB), bf16 tp2 (selected) | compatible | 30 GB | 152,576 | 1 | 18 |

With fp8 KV elements (98,304 B per token), host A's low-memory bf16 profile
reaches 162,752 tokens, past the full context: the twin can show that a KV
precision switch, not only a weight precision switch, moves a profile from
low memory to compatible. That toggle is optional in v1 and off by default,
so no current verdict changes.

### Keeping today's pins

`estimate_gb` keeps returning whole gigabytes, `round(kv_bytes(S_max, 1) /
1e9)` = 20, so 84, 54 and `{84, 43, 54, 28}` stay true and every existing
class and selection is unchanged. The new figures are additional fields.

### Data model

```python
# engine.py
MODEL_SHAPE = {"layers": 48, "kv_heads": 8, "head_dim": 128}   # illustrative 30B GQA
MAX_MODEL_LEN = 102_400
KV_BLOCK_TOKENS = 16

def kv_bytes_per_token(kv_dtype: str = "bf16") -> int
def kv_free_bytes(precision: str, tp: int, host: dict) -> int
def max_context_tokens(precision: str, tp: int, host: dict, kv_dtype="bf16") -> int
def concurrent_sequences(precision, tp, host, context_tokens, kv_dtype="bf16") -> int
```

`ProfileVerdict` gains `max_context_tokens: int` and
`concurrent_at_full_context: int` (both camelize cleanly: `maxContextTokens`,
`concurrentAtFullContext`). `StartSummary` gains the selected profile's
`concurrent_at_8k`.

### What the reader sees

- The profile table shows, for a low-memory row, "fits up to 81,376 of
  102,400 tokens"; for an incompatible row, nothing new (weights do not fit).
- The ready step's explanation adds one sentence: how many 8k-token
  conversations the selected profile holds at once.
- An Explain entry shows the formula and the three numbers it multiplies.

## Implementation steps

1. Add the shape constants and the four pure functions with tests that pin
   the table above and the 20 GB rounding.
2. Add the two `ProfileVerdict` fields and the `StartSummary` field; mirror
   them in `frontend/src/types.ts` by hand (check the camelCase keys).
3. Show the new figures in the profile table and the ready step's text, at
   the reading levels the twin already uses (`leveling.py`).
4. Update `README.md` and `VERIFICATION.md` to say the shape is
   illustrative and the block size is vLLM's default.

## Acceptance criteria

- Existing tests pass unchanged; every class and selection is the same.
- `max_context_tokens` is a multiple of 16, never exceeds what fits,
  and grows by exactly 16 tokens per extra 3,145,728 bytes (16 × 196,608).
- For every compatible profile `max_context_tokens ≥ MAX_MODEL_LEN`; for
  every low-memory one it is below it and above zero.
- `concurrent_sequences(…, S) × S × kv_bytes_per_token ≤ kv_free`.
- The UI labels the model shape as illustrative.

## Effort estimate

M (2 to 6 hours): four small functions and their tests, three new fields,
and copy at each reading level.

## Risks

- A reader may take the illustrative shape for a real model. Keep "not a
  named NIM" next to every number, as the twin already does for its 30B.
- Real backends reserve memory differently (vLLM's
  `gpu_memory_utilization`, CUDA graphs, prefix caching). The twin's
  existing estimate already simplifies these; say so once in Explain rather
  than adding constants nobody can source.

## Status history

- 2026-12-05: Proposed. Checked `NvidiaNIM/backend/app/engine.py`
  (classify, estimate, the KV docstring), its tests' pins,
  `sources.json` (`NIM_MAX_MODEL_LEN` cited), `GPU/spec_26`, DCI-034 and
  `future_enhancements/`. Numbers computed in this session.
- 2026-12-05 04:00 ET check: still Proposed. `bf67a14` added the
  `no-profile-fits` failure scenario (`NvidiaNIM/backend/app/nofit.py`),
  built from the engine's `estimate_gb`, so it inherits the flat
  `KV_CACHE_GB = 20`, and its happy path is now pinned by digest in
  `tests/test_scenarios.py`. Building this item changes `estimate_gb`, so it
  must either keep the default context's 20 GB exactly (the spec's existing
  pins) or re-pin the scenario's digest on purpose; its docstring already
  says NIM does not shorten the context by itself, which this item makes
  quantitative.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `NvidiaNIM/backend/app/context.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Model shape is illustrative, not a named NIM.
