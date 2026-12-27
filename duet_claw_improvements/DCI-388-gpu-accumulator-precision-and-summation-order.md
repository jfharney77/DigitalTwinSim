# DCI-388 What the GPU twin's dtype does to the answer: round every product and partial sum in the trace's own order, so the C panel shows the numbers a bf16 accumulator really produces (on the twin's own operands 919 of 1,024 cells wrong at N = 32, worst 1.3 %, and 4,047 of 4,096 at N = 64, worst 2.7 %, while an fp16 accumulator stays exact below 2,048), prove that K-tiling alone does not change the error because C stays live across k-tiles, and show the √K blocking that does (relative error 7.3 % against 0.034 % at K = 4,096 in fp16, estimates from a seeded prototype)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-17

## Summary

The GPU twin has a `dtype` on every workload (`fp32`, `fp16`, `bf16`,
`int8`, `fp8`, `fp4`) and uses it for bytes (`DTYPE_BITS`) and, on the
tensor path, for the throughput multiplier. It never uses it for
numbers: `MatrixPanels` computes every C cell as an exact integer sum of
the seeded single-digit operands, and spec_23 says so ("fp4
accumulation numerics are not modeled"). So a student who switches to
`bf16` sees the same C as in `fp32`, and the panel's lesson ("lower
precision is faster") has no cost attached.

This item adds a numerics layer that replays the trace's own summation
order with correctly rounded arithmetic in a chosen input format and a
chosen accumulator format, and reports, per cell and per state, the
computed value, the exact value and the error, together with the
classical bounds. It changes no existing trace when the new option is
off.

## The questions it answers

1. On the twin's own operands, which accumulator formats change the
   numbers on screen, and at what N?
2. Does the twin's tile size change the error? (In the twin's schedule,
   no; this is the surprising part, derived below.)
3. What does change it: accumulating each k-tile, or each MMA chunk, in
   its own partial sum before adding (blocking), or splitting K across
   workers and reducing (split-K)?
4. Why does a long fp16 or bf16 running sum stall, and from which value?

## Notation and the model

Formats (round to nearest, ties to even; `u` is the unit roundoff):

| Format | Significand bits | `u` | Largest finite |
|---|---|---|---|
| fp32 | 24 | 2⁻²⁴ ≈ 5.96e−8 | 3.4e38 |
| fp16 | 11 | 2⁻¹¹ ≈ 4.88e−4 | 65,504 |
| bf16 | 8 | 2⁻⁸ ≈ 3.91e−3 | 3.4e38 |

For a cell `C[i][j] = Σ_{k<K} a_ik b_kj`, inputs are first rounded to the
input format, `â = fl_in(a)`. Each product of two 8- or 11-bit
significands has at most 22 significant bits, so it is exact in fp32;
the model takes products exact in fp32 (true for fp16 and bf16 inputs)
and rounds only the additions. Let `x_k = â_ik b̂_kj`.

**Running order (the twin's schedule).** The engine visits a C tile,
then its k-tiles `tk = 0, 1, …` in order, and inside each the ranks
`k0..k1` in order (`_simulate` and `_simulate_pipelined` both). The C
accumulator is one value per cell that lives across k-tiles. So the
computed value is the recursive sum

    s_0 = 0,  s_{k+1} = fl_acc(s_k + x_k)

**whatever the tile size**. This is the result behind question 2: K-tiling
changes which bytes move and when, never the order of additions, so it
cannot change the answer. The twin can show this as an identity: the
`numerics` digest of a trace is the same at every tile size.

**Chunked order (an MMA option).** If each step's `r = ranksPerStep`
products are summed in fp32 and the chunk sum is then added to the
accumulator in the accumulator format,

    s_{c+1} = fl_acc(s_c + fl_32(Σ_{k∈chunk c} x_k))

the sum is blocked with block `b = r`. Whether a given machine does this
is hardware-specific and not claimed here; the twin offers it as a
switch named for what it does ("sum each step's ranks first").

**Split-K.** `P` workers each run a recursive sum over `K/P` terms in the
accumulator format; the `P` partials are added in fp32.

### Error bounds (worst case)

Recursive summation of `n` terms (Higham, *Accuracy and Stability of
Numerical Algorithms*, §4.2):

    |ŝ − s| ≤ γ_{n−1} Σ|x_k|,  γ_n = n u / (1 − n u)

Blocked with block `b` (each block summed recursively, then the `K/b`
block sums summed recursively), to first order:

    |ŝ − s| ≤ ((b − 1) + (K/b − 1)) u Σ|x_k|,

minimised at `b = √K`, where it is about `2 √K u`. Split-K with an fp32
reduction gives `≈ (K/P − 1) u_acc + (P − 1) u_32` per unit of `Σ|x|`.

| K | fp16 running `(K−1)u` | fp16 blocked at √K `2√K u` | fp32 running |
|---|---|---|---|
| 64 | 3.1e−2 | 7.8e−3 | 3.8e−6 |
| 256 | 1.25e−1 | 1.6e−2 | 1.5e−5 |
| 1,024 | 0.50 | 3.1e−2 | 6.1e−5 |
| 4,096 | 2.0 (vacuous) | 6.3e−2 | 2.4e−4 |

Typical errors are far below these. With independent rounding errors the
typical growth is about `u √K` (Higham and Mary, "A New Approach to
Probabilistic Rounding Error Analysis", SIAM J. Sci. Comput., 2019), which
is what the prototype below sees for zero-mean data.

### Stagnation: where a running sum stops growing

A sum `S` in `[2^e, 2^(e+1))` is a multiple of the format's spacing
`Δ = 2^(e − p + 1)` (`p` significand bits). An addend `x < Δ/2` is
rounded away completely. For the twin's positive data this is the
mechanism that dominates, and it can be computed exactly.

Worked case, fp16, products `x = UV` with `U, V ~ Uniform(0, 1)` (mean
1/4, `P(x < t) = t − t ln t`):

- In `[512, 1024)`, `Δ = 0.5`. Addends below 0.25 vanish:
  `P = 0.25 + 0.25 ln 4 = 0.597`. Those in `(0.25, 0.75)` add 0.5 and
  those above 0.75 add 1. Expected increment `0.5 × 0.369 + 1 × 0.034 =
  0.219` against the true 0.25: the sum drifts 12.5 % low per term.
- In `[1024, 2048)`, `Δ = 1`: `P(x < 0.5) = 0.847`; expected increment
  `0.153`, 39 % low.

So at K = 4,096 (true sum about 1,024) the running sum reaches 512 near
term 2,048 and then gains about 0.219 a term, ending near 960: about
6 % low. The prototype measures 7.3 %, the gap being the smaller losses
in `[256, 512)`.

For bf16 (8 bits) the same happens 8 times earlier in value: spacing 0.5
from 64, 1 from 128. The running bf16 sum of the same data stalls in the
low hundreds, 75 % low at K = 4,096.

## Prototype results (seeded scratch script, not in the repo)

A NumPy script (seed 386) rounds inputs to bf16, takes products exact,
and accumulates in each format and order; errors are `|ŝ − s| / Σ|x|`,
averaged over 20 to 200 trials. All are estimates of typical behaviour.

Positive data, `U(0,1) × U(0,1)`:

| K | fp32 run | fp16 run | bf16 run | fp16 blocked b=16 | fp16 blocked b=√K | fp16 split 16 → fp32 |
|---|---|---|---|---|---|---|
| 16 | 9.0e−9 | 3.8e−4 | 3.0e−3 | 3.8e−4 | 2.9e−4 | 5.6e−5 |
| 64 | 3.5e−8 | 6.2e−4 | 5.6e−3 | 2.5e−4 | 3.2e−4 | 5.7e−5 |
| 1,024 | 2.5e−7 | 7.6e−3 | 0.215 | 6.9e−4 | 5.0e−4 | 1.8e−4 |
| 4,096 | 9.2e−7 | 7.3e−2 | 0.749 | 1.9e−3 | 3.4e−4 | 6.6e−4 |

Zero-mean data, `N(0,1) × N(0,1)`, K = 4,096: fp16 running 1.5e−4,
blocked at √K 2.8e−5, bf16 running 8.3e−4. No stagnation, because the
partial sums do not grow.

The twin's own operands (`make_operands(n)`, seed 0, values 1 to 9, so
every product ≤ 81 is exact in both 16-bit formats), running order:

| N | fp16 accumulator | bf16 accumulator |
|---|---|---|
| 8 | 0 of 64 cells wrong | 0 of 64 |
| 16 | 0 of 256 | 210 of 256, worst 0.80 % (C[2][5]: 500 → 496) |
| 32 | 0 of 1,024 | 919 of 1,024, worst 1.29 % (C[8][4]: 695 → 704) |
| 64 | 0 of 4,096 | 4,047 of 4,096, worst 2.74 % (C[1][2]: 1,791 → 1,840) |

fp16 is exact here because every partial sum is an integer below 2,048,
where fp16's spacing is at most 1. The first fp16 error would appear when
a cell passes 2,048, which needs K above the twin's N ≤ 64 limit with
these operands.

These three tables are the lesson the twin can now teach in its own
grids: bf16 is wrong on screen from N = 16, fp16 is not at this size,
the tile-size slider changes nothing, and the "sum each step's ranks
first" switch does.

## Data model

Backend, `GPU/backend/app/models.py` (all opt-in, dropped from the wire
at their defaults so existing traces and golden digests stay
byte-identical):

```python
Numerics = Literal["exact", "rounded"]
class Workload:
    numerics: Numerics = "exact"
    acc_dtype: Literal["fp32", "fp16", "bf16"] = "fp32"
    chunk_sum: bool = False      # sum each step's ranks in fp32 first
    split_k: int = Field(default=1, ge=1, le=16)  # analysis only, see below
```

`dtype` stays the input format (`fp32`, `fp16`, `bf16`; `int8`, `fp8`,
`fp4` stay out of scope in this item and keep `exact`).

Response additions when `numerics == "rounded"`:

- `cRounded: number[][]` and `cExact: number[][]` for the final matrix;
- per state: `numericsMaxRelErr` (max over cells written so far of
  `|ŝ − s| / Σ|x|`), `numericsWrongCells` (cells whose rounded value
  differs from exact), `stalledAdds` (additions on this step that left the
  accumulator unchanged although the addend was nonzero).

`Summary` gains `numericsBound` (`γ_{K−1}` for running, the blocked bound
for `chunk_sum`, both in the accumulator's `u`) and `splitKError` (the
split-K estimate computed off-trace, since split-K is not a schedule the
engine emits).

## Algorithm

`GPU/backend/app/numerics.py`, pure Python, no NumPy:

- `round_to(x: float, fmt) -> float`: fp32 via `struct.pack('<f', x)`,
  fp16 via `struct.pack('<e', x)` (round-half-even, raises on overflow;
  the module maps overflow to ±inf and counts it), bf16 by taking the
  fp32 bit pattern and rounding the low 16 bits half-to-even.
- `replay(trace, a, b, fmt_in, fmt_acc, chunk_sum) -> NumericsResult`:
  one accumulator per C cell; for each compute state, for each cell in
  `cells`, take the ranks `[k − r, k)` in order; either add each product
  with `round_to(s + x, acc)` or sum the chunk with `round_to(…, fp32)`
  first. Writeback stores the cell. Complexity `O(M·N·K)`, at most
  262,144 roundings at N = 64, well inside a request.
- `bounds(K, fmt_acc, chunk)`: the closed forms above.
- `stagnation_point(fmt_acc, x_typical)`: the smallest power of two at
  which `x_typical < Δ/2`, for the page's sentence ("from 512, a 0.25
  addend is rounded away").

Identity tests the module must pass:

1. `numerics="exact"` leaves every existing trace, `analyze` result and
   golden digest unchanged (DCI-025).
2. With `acc = fp32` and the twin's operands, `cRounded == cExact` for
   all N ≤ 64.
3. The running-order result is the same for every `tile_size` and for
   `double_buffer` on or off (the theorem of question 2).
4. The four rows of the twin's-operand table above, exactly.
5. Blocked error ≤ running error on the positive-data prototype seed at
   K = 1,024, and both under their bounds.
6. `round_to` agrees with NumPy's `float16` and a bf16 reference on
   100,000 random fp32 values (test-only dependency, skipped if absent).

## Implementation steps

1. Read spec_04, spec_22 and spec_23 for the dtype rules, and decide
   with John whether `numerics` lives on the matmul workload only or also
   on `mlp_step` (whose operands are small floats and where rounding
   would change the loss curve; probably a second step).
2. Write `numerics.py` and its tests (identities 1 to 6), re-deriving the
   stagnation numbers independently of this spec.
3. Add the opt-in fields and the response additions; pin the
   twin's-operand table.
4. Frontend: a "Numerics" toggle beside dtype; when on, C cells show the
   rounded value, wrong cells get a red corner and a title "exact 1,791,
   bf16 accumulator gives 1,840"; Counters shows max error against the
   bound and the stalled-add count.
5. A tour step: "Change the tile size. The answer does not change. Now
   tick 'sum each step's ranks first'."

## Acceptance criteria

- All six identities pass; existing GPU tests and golden digests
  unchanged.
- Every number on the page is labelled computed (from the replay) or
  bound (from the formula); the hardware behaviour of chunk summation is
  not attributed to any vendor.
- The page states that the twin's operands are integers and why fp16 is
  exact on them.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens): the arithmetic is short, but
getting it right needs an independent re-derivation of the ordering
argument against both engine paths, careful rounding code checked
against references, bounds that match the code's exact order, and a
decision on how far into `mlp_step` and `llm_decode` the replay should
reach, each of which has its own order of operations.

## Risks

- Real hardware accumulators may use wider internal formats or different
  chunking; the twin must present `chunk_sum` as a modelling switch, not
  a claim about a product.
- fp8 and fp4 need saturation and scaling rules that this item
  deliberately leaves out.
- Showing wrong numbers in C could confuse the existing lessons; the
  toggle is off by default and the page says why the numbers changed.

## Status history

- 2026-12-17: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Engine order read from `engine.py` on `5f368ec`; prototype
  run in a scratch directory (seed 386); bounds from Higham's text and
  Higham and Mary (2019).
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
