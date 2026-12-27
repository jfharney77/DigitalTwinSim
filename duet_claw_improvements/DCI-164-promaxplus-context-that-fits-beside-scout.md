# DCI-164 How much context fits beside Llama 4 Scout on DellProMaxPlus's 64 GB card: the 3 GB left over holds about 15,000 tokens if every layer keeps its full cache, about 36,000 with Scout's chunked layers capped at 8,192, and decode slows from 22 to about 17 tokens/s at 32k

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The Pro Max 16 Plus twin loads 61 GB of Llama 4 Scout weights into the
Qualcomm AI 100 card's 64 GB (`MODEL_GB = 61`) and says the rest is
"headroom for the KV cache that grows as the context lengthens", without
saying how much context that is. This item makes the headroom a number
and the decode rate a function of context length.

KV cache per token per layer, with Scout's 8 key-value heads of
dimension 128 in 16-bit: 2 × 8 × 128 × 2 = 4,096 bytes. Over 48 layers,
196,608 bytes a token.

- **Every layer keeps its full cache:** 3 GB holds **15,258 tokens**
  (12,715 if 0.5 GB is kept back for activations and runtime).
- **Scout's chunked attention:** if 36 of the 48 layers attend only
  within 8,192-token chunks (their cache stops growing at 8,192) and 12
  are global, the same 3 GB holds **36,459 tokens** (26,286 with the
  0.5 GB reserve), and 8-bit KV gives **97,494**.
- **Decode slows with context.** Decode is bound by bytes read per token:
  about 9.5 GB of active weights (17B active × 61/109 bytes a parameter)
  plus the KV read. From the twin's 22 tokens/s at short context: 21.1 at
  2,048 tokens, 18.8 at 8,192, 17.0 at 32,768.

## Motivation

"Fits in 64 GB" is the twin's headline, and the honest follow-up is "with
how long a conversation?" A document-review use case that pastes a long
contract is exactly where an on-device model is chosen, and the answer
(tens of thousands of tokens, not Scout's advertised millions) changes
what a buyer can do with the card.

## Current state

Read on `add-ai-factory-twins` (`8a5be8a`):

- `DellProMaxPlus/backend/app/engine.py`: `MODEL_GB = 61`; trace fields
  `weights_resident_gb` (61), `tokens_per_second` (22 decode, 21
  sustained), `npu_watts`, `link_gbps`; narration "Resident: 61/64 GB, KV
  headroom remaining" and "Decode — memory-bandwidth-bound; per-token
  working set is the active expert set".
- `anatomy.py`: 2 NPUs, 32 GB LPDDR4x bank each ("64 GB dedicated AI
  memory").
- No context-length input, KV size or context-dependent rate anywhere.

## Sources

- Hugging Face Transformers `Llama4TextConfig` documentation (stored
  copy 2026-11-26), which says its defaults "will yield a similar
  configuration to" Llama-4-Scout-17B-16E: 48 layers, 40 attention
  heads, 8 key-value heads, head_dim 128, hidden 5,120,
  `attention_chunk_size` 8,192, a NoPE layer every 4 layers
  (`no_rope_layer_interval` 4), 16 experts, 1 per token.
- **To confirm:** that Scout's NoPE layers (1 in 4, so 12) are the global
  ones and the other 36 are chunked, from Meta's model card or
  `config.json` (`layer_types`), and whether the AI 100 runtime keeps a
  chunked cache at all (if it does not, only the all-global row applies).

## Proposed design

1. `DellProMaxPlus/backend/app/context.py` (pure):

```python
def kv_bytes(tokens, bytes_per_elem=2, global_layers=12, layers=48,
             kv_heads=8, head_dim=128, chunk=8192) -> int
def max_context(budget_bytes, **kw) -> int        # bisection
def decode_rate(tokens, base_tps=22, active_bytes=9.51e9, **kw) -> float
    # base_tps * active / (active + kv_bytes(tokens))
```

2. A `context_tokens` input on the twin's controls (default the trace's
   prompt), with three counters: KV GB, headroom left, decode tokens/s.
   A toggle for cache mode (full / chunked) and KV precision (16 / 8 bit).
3. A refusal line when the context exceeds `max_context`: "would not
   fit beside the weights; the runtime would have to evict or refuse"
   (the twin's "nothing is evicted" narration stays true by refusing).
4. Per-bank split: with the model split by layers across the two NPUs
   (24 + 24), each bank holds half the KV; the counter shows both banks so
   an uneven split shows the first bank to fill.

## Implementation steps

1. Confirm the layer pattern and the runtime's cache mode (Qualcomm
   Cloud AI SDK docs for chunked or sliding-window attention support);
   record both in `sources.json`.
2. Write `context.py` with tests pinning 196,608 B/token, 15,258 /
   36,459 / 97,494 tokens at 3 GB, and the decode table (21.1, 18.8,
   18.2 at 16,384, 17.0).
3. Add the control and counters; keep the default trace byte-identical.
4. Narration change at step 3: name the headroom in tokens for the
   selected mode.

## Acceptance criteria

- `max_context` and `decode_rate` match the pinned values.
- `kv_bytes` is linear past 8,192 tokens in chunked mode with slope
  12 × 4,096 B/token, and linear from zero with slope 196,608 in full mode.
- Default trace and golden digest unchanged.

## Effort estimate with reasoning

M (3 to 5 hours): one pure module with closed forms, a control and three
counters. The open facts are two lookups, not modelling work.

## Risks

- The 61 GB is the twin's figure for the quantized checkpoint; a
  different quantization changes both the headroom and the active bytes.
- The decode model ignores attention compute and treats KV reads as
  costing the same per byte as weight reads; at long context on a
  compute-light NPU that is a first-order estimate.
- If the card's runtime reserves more than 0.5 GB, the reserve row is the
  one to trust; the UI shows both.

## Status history

- 2026-12-09: Proposed (16:00 ET slot). `engine.py` and `anatomy.py` read
  on `8a5be8a`; Scout's shape from the Transformers config docs; every
  token count and rate from a scratch script; the 12-global / 36-chunked
  split and the 0.5 GB reserve are to confirm.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
