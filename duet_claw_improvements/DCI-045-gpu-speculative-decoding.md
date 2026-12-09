# DCI-045 Speculative decoding in the GPU twin: a small draft model buys tokens with idle arithmetic, and the acceptance rate sets the price

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

The GPU twin's decode workload (spec_26) teaches that generating one token
reads every weight once for a handful of arithmetic, so decode is memory-bound
and the arithmetic units sit mostly idle. Speculative decoding spends that
idle arithmetic: a small draft model proposes `k` tokens cheaply, the large
model checks all `k` in one pass (the same weight read, `k + 1` rows of
work, prefill-shaped), and keeps the longest prefix it agrees with plus one
token of its own. This item adds a `speculative` option to the LLM workload
that runs exactly that, with real numerics, and a Summary that reports
expected tokens per pass, time per accepted token and the best `k` for a
given acceptance rate. It answers the question users actually ask: when does
a draft model help, and how long should its guesses be?

## Motivation

- It follows directly from the twin's existing intensity arithmetic: one
  verification pass of `k + 1` tokens reads the weights once, so its cost is
  close to one decode step until the arithmetic catches up with memory. The
  roofline the twin already draws (spec_15, DCI-016) is the reason it works.
- The math is short and exact under a standard assumption (each draft token
  is accepted independently with probability α), and the result surprises:
  the best `k` grows quickly with α, and a poor draft (α = 0.6) still
  roughly doubles speed at the right `k` but loses it at large `k`.
- Searched both branches for "speculative" and "draft model": none.
  Distinct from DCI-034 (Triton's batching delay), DCI-039 (NIM KV cache),
  DCI-044 (fused attention; complementary, it changes prefill and the
  verification pass's attention cost, not the acceptance arithmetic).

## Current state

All paths on `add-ai-factory-twins`.

- `GPU/backend/app/llm.py`: `simulate_llm()` with `prefill: bool`; decode
  appends one K/V row per token and runs ops a1 to a10; prefill runs the
  same op list over an N-token block. `llm_intensity(n, s, b)` per token.
  `mac_total_decode` and `mac_total_prefill` exist.
- `GPU/backend/app/models.py` `Workload`: `kv_len`, `prefill`, `steps`
  (tokens in decode), `dtype`. Summary has per-token `intensity`.
- `GPU/spec_26_llm_decode_workload.md`: "Not an accurate transformer — one
  block"; the numerics are real (softmax rows sum to 1).
- No second model, no acceptance test, no notion of a token being proposed
  and rejected.

## Proposed design

### The arithmetic

Let `α` be the probability that the target model accepts a draft token
(independent per position), `k` the draft length, `c` the draft model's cost
per token relative to one target decode step, and the target's verification
of `k + 1` positions cost `v(k) ≈ 1 + (k + 1)·ε` decode steps, where `ε` is
the extra cost per row while the pass is still memory-bound. The table below
uses a constant `ε`; the engine instead takes `v(k)` from the actual cycle
count of the `k + 1`-row pass, so `v(k)` bends upward once the pass's
intensity crosses the profile's ridge point.

Tokens produced per pass (accepted prefix plus the target's own token):

```
E[tokens] = Σ_{i=0..k} α^i = (1 − α^{k+1}) / (1 − α)
time per pass = k·c + v(k)
speedup S(k) = E[tokens] / (k·c + v(k))
```

Worked, `c = 0.05`, `ε = 0.02` (illustrative, computed while writing this
spec):

| α | k = 1 | k = 2 | k = 4 | k = 8 | best k (≤ 8) | E[tokens] at best |
|---|---|---|---|---|---|---|
| 0.6 | 1.47 | 1.69 | 1.77 | 1.57 | 3 or 4 (1.77) | 2.31 |
| 0.8 | 1.65 | 2.10 | 2.59 | 2.74 | 7 (2.76) | 4.16 |
| 0.9 | 1.74 | 2.34 | 3.15 | 3.88 | 8 (3.88) | 6.13 |

### Real numerics in the twin

The twin cannot load a real draft model; it does not need to. The draft is
the same one-block network with **perturbed weights** (target weights plus
seeded noise of scale σ), which is exactly what makes its proposals sometimes
wrong. Acceptance uses the standard rejection rule on the two softmax
distributions (accept token x with probability `min(1, p(x)/q(x))`, on a
reject sample from the normalised `max(0, p − q)`), seeded, so the output
distribution equals the target's, which a test checks by frequency over many
seeded runs. The **measured** α for a given σ is reported and compared with
the closed form's prediction, so the table's assumption is tested, not
asserted.

### Trace

Per pass: `k` draft decode states (drawn small, on a lighter lane colour),
one verification state group shaped like prefill over `k + 1` rows, then an
`accept` pointwise state showing which of the `k` proposals were kept (a row
of ticks and one cross) and the target's bonus token. `macDone` counts both
models' MACs; `macTotal` is computed from the seeded run so the existing
`macDone == macTotal` invariant still holds at `done`.

### Workload and Summary fields

- `Workload.speculative_k: int = 0` (0 = off; camelCase `speculativeK`, check
  by hand) and `Workload.draft_noise: float = 0.1`.
- Summary: `measured_alpha`, `tokens_per_pass`, `cycles_per_token`,
  `speedup_vs_plain_decode`, and `best_k` from the closed form at the
  measured α over `k ∈ 1..8`.

## Implementation steps

1. Write `GPU/spec_32_speculative_decoding.md` (or the next free number; DCI-040
   also proposes a spec_32, so take whichever is free when building) with the
   closed form and the rejection rule.
2. Pure helpers in `GPU/backend/app/spec_decode.py`: `expected_tokens`,
   `speedup`, `best_k`, `accept_or_resample` (seeded); tests pin the table.
3. Extend `simulate_llm()` behind `speculative_k > 0`; reuse the prefill
   path for the verification pass.
4. Distribution test: over 2,000 seeded passes, token frequencies with
   speculation match the target's sampling to a chi-square threshold.
5. Frontend: `Draft length` slider (0 to 8) and `Draft quality` slider beside
   `Prefill`; the accept row in the op strip; Summary cards.

## Acceptance criteria

- `speculative_k = 0` leaves every existing trace byte-identical.
- The table above is reproduced by `speedup()` for the stated `c` and `ε`.
- Measured α falls as `draft_noise` rises, and `tokens_per_pass` from the
  trace is within sampling error of `(1 − α^{k+1})/(1 − α)` at the measured α.
- The output-distribution test passes.

## Effort estimate with reasoning

L (1 to 2 days). The closed form is a few lines; the work is the seeded
rejection sampler with a distribution test, threading two models through the
trace without breaking the MAC invariants, and the verification pass's cost
coming from the engine rather than a constant.

## Risks

- Real acceptance is not independent per position (it falls after the first
  disagreement in practice, and depends on context). The closed form is
  labelled as the independence model; the measured α from the twin's own
  draft is shown beside it.
- A perturbed copy of the target is a kinder draft than a real smaller model
  (same architecture, same tokenizer). The page says so.

## Status history

- 2026-12-05: Proposed. Speedup table computed while writing the spec.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/spec_decode.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Default draft noise 1.0, not 0.1. Draft cost is illustrative.
