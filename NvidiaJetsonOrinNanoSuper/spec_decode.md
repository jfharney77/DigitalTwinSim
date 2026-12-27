# Where a token's time goes: the decode-time model (DCI-343)

Status: built on 2026-12-19 as a second reading beside the trace's line. No
trace number comes from it. Code: `backend/app/decode.py` (pure),
`GET /api/decode`, `frontend/src/decodeSplit.ts`,
`frontend/src/components/DecodeSplit.tsx`. Second implementation:
`tools/jetson_decode_fit.py`. Comparison: `backend/tests/test_decode.py`.

## The question

The trace gives Llama 3.2 3B 39.2 tokens/s in the 25 W row, a straight line
on the GPU clock between NVIDIA's two published rates (27.7 and 43.1). The
25 W row also raises the memory clock. A token cannot be written without
reading the weights, so a model that looks only at the GPU clock leaves out
the larger part.

## The model

```
t = E / B(M)  +  g / f_gpu  +  h / f_cpu        rate = 1 / t
```

| Symbol | Meaning | Value | Standing |
|---|---|---|---|
| `M`, `f_gpu`, `f_cpu` | clock caps of the row | NVIDIA's mode table | sourced |
| `B(M)` | peak bandwidth, `M x 2 x 16 bytes` | 68.3 GB/s at 2,133 MHz, 102.4 at 3,199 | arithmetic; NVIDIA rounds to 68 and 102 |
| `E` | bytes read per token | 1.807 GB, the weight files, times `bytes_scale` 1 | file size sourced; that all of it is read once at peak bandwidth is assumed |
| `g`, `h` | GPU and CPU work per token, s·MHz | fitted | estimate |
| `K(L)` | cache bytes read with `L` tokens of context | 114,688 B x `L` | shape sourced, 16-bit cache assumed |

`K` is keys and values in every layer and key-value head:
2 x 28 x 8 x 128 x 2 bytes.

The terms are added because a one-token decode step is a chain of dependent
kernels. The overlapped variant (`max` of the memory and GPU terms) is
worked below.

## Fitting two points

NVIDIA's post gives 27.7 tokens/s on the original configuration and 43.1 in
Super Mode, "measured with INT4 quantization using MLC API". This twin reads
them as the original 15 W row and MAXN SUPER. Two points cannot pin `E`, `g`
and `h`, so the fit is run for a range of `E` and the report is what holds
across it. For each `E`, `(g, h)` minimise the squared relative error of the
token time at the two points with both held at or above zero.

| `E`, GB | `g` | `h` | 15 W | 25 W | MAXN | residuals | 25 W / 15 W |
|---|---|---|---|---|---|---|---|
| 1.300 | 10.521 | 0.325 | 27.43 | 40.98 | 43.10 | 0, 0 | 1.4939 |
| 1.371 (exact fit) | 10.007 | 0 | 27.45 | 41.17 | 43.10 | 0, 0 | 1.4999 |
| 1.600 | 7.821 | 0 | 27.61 | 41.41 | 42.92 | +0.39%, -0.41% | 1.4998 |
| 1.807 (weight files) | 5.842 | 0 | 27.76 | 41.63 | 42.76 | +0.75%, -0.78% | 1.4998 |
| 2.000 | 4.005 | 0 | 27.90 | 41.84 | 42.62 | +1.09%, -1.12% | 1.4998 |

**Result 1: the ratio is 1.50 whatever the split.** The 25 W row multiplies
the memory clock by 3,199 / 2,133 = 1.4998 and the GPU clock by 918 / 612 =
1.5000. With no processor term both terms shrink by the same factor.

**Result 2: the processor term is at or near zero.** Above 1.371 GB the
unconstrained `h` is negative and is held at zero. Below it `h` is positive
and small: at 1.3 GB it is 0.24 ms of a 24 ms token in the 25 W row. The CPU
cap falling from 1,497.6 to 1,344 MHz costs almost nothing.

**Result 3: the 25 W rate is pinned to within a token per second.** The
admitted fits (both residuals under 1%) run from 1.371 to 1.933 GB and give
41.2 to 41.8 tokens/s at 25 W. `test_the_25_w_prediction_spans_less_than_one_token_per_second`
fails if a source update widens that.

**The tension.** Both points are met exactly only at 1.371 GB per token at
peak bandwidth. The weight files are 1.807 GB, 1.32 times that. Either fewer
bytes are read per token or the two figures were not measured alike. Two
points cannot tell which, and the twin says so (`TENSION`, five levels).

## The overlapped variant

With `t = max(E / B, g / f_gpu)` the only assignment the two points allow is
GPU-bound at the original row and memory-bound at MAXN SUPER: `g` = 22.55
s·MHz and `E` = 2.375 GB (the weight files at 76% of peak bandwidth). It
gives 27.1 tokens/s at 15 W and 40.7 at 25 W, ratio 1.500. So the ratio
survives the change of variant and the rate moves by about one token per
second.

## Attribution, context and energy

Shapley shares of ln(gain) between the memory-clock change and the GPU-clock
change, at 1.807 GB: 73% memory and 27% GPU from 15 W to 25 W; 71% memory
from the original row to MAXN SUPER (gain 1.532).

| Context | Bytes per token | 15 W | 25 W | MAXN SUPER |
|---|---|---|---|---|
| 0 | 1.807 GB | 27.8 | 41.6 | 42.8 |
| 1,024 | 1.925 GB | 26.5 | 39.7 | 40.8 |
| 4,096 | 2.277 GB | 23.3 | 35.0 | 35.7 |
| 8,192 | 2.747 GB | 20.1 | 30.1 | 30.7 |

On the trace's illustrative watts (14.5 and 24.0 W) a token costs 0.522 J at
15 W and 0.576 J at 25 W, 10.4% more. That is 24.0 / 14.5 / 1.50 and does
not depend on the fit. The trace's line gives 17.0% more.

## Checks against other figures

- NVIDIA's Table 4 lists seven models on this module. With `h = 0` the model
  allows a gain from the original row to MAXN SUPER between 1.50 (all
  memory) and 1.63 (all GPU). Five of the seven fall inside (1.53 to 1.63).
  Llama 3.1 8B (1.37 as printed) and Gemma 2 9B (1.28) fall below it. They
  are the two largest and nearly fill the 8 GB; the model does not explain
  them.
- The third-party llama.cpp run already in `sources.json` measured two 1B
  models at 15 W, 25 W and MAXN SUPER: 25 W over 15 W is 1.46 and 1.45. That
  is nearer this model's 1.50 than the line's 1.42, and a small model has a
  larger processor share, which pulls the ratio under 1.50. It is another
  runtime and other models, and settles nothing for the 3B.

## Where this differs from the catalog item

| Item said | Built | Why |
|---|---|---|
| Replace `token_rate`; change "1.4 times" in the trace, tour and README | The line and every "1.4 times" stay; the model is a second reading on its own route and under the trace page | The house rule keeps the default trace byte-identical, and the item's own risk note leaves this choice to the owner |
| Weights 1.6 GB | 1.807 GB drawn; 1.6 GB listed beside it | The weight files were read on 2026-12-19 and sum to 1,807,423,488 bytes |
| 25 W: about 41.3 tokens/s | 41.6 (41.2 to 41.8 across admitted fits); 41.4 at the item's 1.6 GB | The item used 68 and 102 GB/s and another least-squares weighting; the engine's bandwidths are 68.3 and 102.4 |
| `g` about 7.80 at 1.6 GB | 7.82 at 1.6 GB, 5.84 at 1.807 GB | as above |
| Memory share 65%, GPU 35% | 73% and 27%; 65% and 35% at 1.6 GB | follows the weights figure |
| Energy per token 11% higher at 25 W | 10.4% | The item divided the model's 25 W rate into the published 15 W rate; model against model it is the watt ratio over 1.50 |
| Envelope from W/η 1.3 to 1.6 GB | Admitted fits from the exact fit, 1.371, to 1.933 GB; 1.3 GB shown as a separate row | Below the exact fit fewer bytes than the files hold would be read; it is kept as a sensitivity row |
| `PowerState` gains `rateBreakdown` | `GET /api/decode` carries it | no served trace changes |
| KV sizes "as remembered" | Confirmed from config.json on a public mirror | Meta's own repository needs a sign-in |
