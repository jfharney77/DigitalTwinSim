"""Prefill beside in-flight decode: whole, chunked or split (DCI-303). Pure.

``app/generate.py`` runs decode steps only: a request's first decode step is
its first token and a paused sequence resumes for nothing. This module adds
the prompt's own pass and asks what a server that batches in flight should do
with it: run the prompt whole inside one step, cut it into chunks that ride
along with decode steps (TensorRT-LLM's ``enable_chunked_context``), or send
it to other GPUs and ship the KV cache over (disaggregated serving). The
derivation, the assumptions and the differences from the catalog item are in
``NvidiaTriton/spec_prefill.md``.

One iteration that decodes ``n`` sequences whose contexts sum to ``ctx`` and
also runs ``C`` prompt tokens from prompts of length ``P`` costs::

    memory time   t_m = (W + kappa * ctx) / BW
    compute time  t_c = (n * 2N + C * (2N + 2 L d P)) / (mu * F_dense)
    step          t   = max(t_m, t_c)

``max`` is the overlap assumption (the arithmetic runs while the bytes
stream); ``t_m + t_c`` is the other bound and both are served.

Sourced (NVIDIA's H100 page, H100 SXM column, read 2026-12-19): 3.35 TB/s of
memory bandwidth, "BFLOAT16 Tensor Core * 1,979 teraFLOPS" with the footnote
"* With sparsity", and "NVIDIA NVLink: 900GB/s". Estimates, every one: the
dense rate as half the listed one (the page gives no dense figure),
``mu = 0.6``, the 8B model with 32 layers of width 4,096, 2 FLOP a parameter a
token, the 400 Gb/s link, and everything ``app/generate.py`` already calls
illustrative. No measurement of a real server is behind any number here.

Pages read on 2026-12-19:
https://www.nvidia.com/en-us/data-center/h100/ (the three figures above),
https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tensorrtllm_backend/docs/model_config.html
(``enable_chunked_context``, default false),
https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/legacy/advanced/gpt-attention.md
and
https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/features/long-sequence.md
(context chunks are batched with decode tokens), and
https://raw.githubusercontent.com/ai-dynamo/dynamo/main/README.md
(disaggregated prefill and decode pools). None gives a chunk size, a ratio
or a timing.

The closed forms are checked three ways: ``tools/triton_prefill_tables.py``
recomputes them in exact rationals with no code shared, the seeded event
simulation below runs the servers step by step, and the catalog item's own
table is pinned in ``tests/test_prefill.py``.

No FastAPI, no IO, no clock. The only randomness is ``random.Random(seed)``.
"""

from __future__ import annotations

import heapq
import math
import random
from collections import deque

from . import generate as gen
from .leveling import L
from .models import (
    KvRun,
    PrefillConfig,
    PrefillResponse,
    PrefillResume,
    PrefillRow,
    PrefillRun,
    PrefillSensitivity,
)

# --- inputs -------------------------------------------------------------------

#: Parameters. ``gen.WEIGHT_BYTES`` is these at 2 bytes each. Illustrative.
PARAMS = gen.WEIGHT_BYTES // 2
#: FLOP per parameter per token of a forward pass. The usual estimate.
FLOP_PER_PARAM = 2
#: NVIDIA's H100 page: "BFLOAT16 Tensor Core * 1,979 teraFLOPS", "* With sparsity".
LISTED_BF16_FLOPS = 1_979e12
#: Estimate: the dense rate is half the listed one. The page gives no dense figure.
DENSE_FLOPS = LISTED_BF16_FLOPS / 2
#: Estimate: the share of the dense rate a large prefill reaches.
MFU = 0.6
MFU_SWEEP = (0.4, 0.6, 0.8)
#: The model's shape, Llama-3-8B-like. Estimate (the model card is gated).
LAYERS = 32
D_MODEL = 4_096
#: Decoding sequences on one GPU.
BATCH = 32
#: Estimate: one 400 Gb/s port carrying a KV cache between servers.
KV_LINK_BYTES_PER_S = 50e9
#: NVIDIA's H100 page, interconnect row for H100 SXM.
NVLINK_BYTES_PER_S = 900e9
PROMPTS = (512, 1_024, 2_048, 4_096, 8_192)

WHOLE = "whole"
CHUNKED = "chunked"
SPLIT = "split"

#: Simulation sizes and seeds.
SIM_REQUESTS = 3_000
SIM_SEED = 3
SIM_LOAD = 0.7


# --- closed forms -------------------------------------------------------------------


def token_flop(prompt: int) -> float:
    """FLOP for one prompt token: the weights' pass, plus causal attention
    averaged over a ``prompt``-token prompt (2 L d P^2 in all)."""
    return FLOP_PER_PARAM * PARAMS + 2 * LAYERS * D_MODEL * prompt


def mean_context(prompt: int) -> float:
    return prompt + gen.MEAN_REPLY / 2


def memory_s(context_tokens: float) -> float:
    return (gen.WEIGHT_BYTES + gen.KV_BYTES_PER_TOKEN * context_tokens) / gen.HBM_BYTES_PER_S


def compute_s(live: float, chunk: float, prompt: int, mfu: float = MFU) -> float:
    return (live * FLOP_PER_PARAM * PARAMS + chunk * token_flop(prompt)) / (mfu * DENSE_FLOPS)


def need_tokens(prompt: int, batch: float = BATCH) -> float:
    """Prompt tokens a step that keep ``batch`` slots fed: requests finish
    at B / (R t) a second, each needs P tokens, a step lasts t."""
    return batch * prompt / gen.MEAN_REPLY


def free_tokens(prompt: int, live: float = BATCH, mfu: float = MFU, context: float | None = None) -> float:
    """Prompt tokens a step whose arithmetic fits under the memory time."""
    ctx = live * mean_context(prompt) if context is None else context
    spare = mfu * DENSE_FLOPS * memory_s(ctx) - live * FLOP_PER_PARAM * PARAMS
    return max(0.0, spare / token_flop(prompt))


def chunked_step_s(prompt: int, chunk: float | None = None, batch: int = BATCH, mfu: float = MFU) -> float:
    """The step at full decode load carrying ``chunk`` prompt tokens (default:
    the steady-state need)."""
    c = need_tokens(prompt, batch) if chunk is None else chunk
    return max(memory_s(batch * mean_context(prompt)), compute_s(batch, c, prompt, mfu))


def hidden_limit(batch: int = BATCH, mfu: float = MFU, frozen: bool = False) -> float:
    """The longest prompt whose steady-state chunk still fits under the
    memory time, by bisection. ``frozen`` holds the memory time at its
    512-token value: the mistake of forgetting that a longer prompt also
    lengthens the cache read it hides under."""

    def excess(p: float) -> float:
        ctx = batch * (mean_context(gen.PROMPT_TOKENS) if frozen else p + gen.MEAN_REPLY / 2)
        return compute_s(batch, batch * p / gen.MEAN_REPLY, p, mfu) - memory_s(ctx)

    lo, hi = 1.0, 1e6
    for _ in range(80):
        mid = (lo + hi) / 2
        if excess(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def prefill_s(prompt: int, mfu: float = MFU) -> float:
    """One prompt alone on a prefill GPU. The weights are read once, so the
    pass cannot beat their memory time."""
    return max(prompt * token_flop(prompt) / (mfu * DENSE_FLOPS), memory_s(prompt / 2))


def row(prompt: int, batch: int = BATCH, mfu: float = MFU) -> PrefillRow:
    tm = memory_s(batch * mean_context(prompt))
    need = need_tokens(prompt, batch)
    tc = compute_s(batch, need, prompt, mfu)
    step = max(tm, tc)
    # Decode alone is a roofline too: at B = 32 and mu = 0.6 it is the memory
    # time, but enough sequences or a low mu make it compute-bound.
    split_step = max(tm, compute_s(batch, 0, prompt, mfu))
    decode = batch / (gen.MEAN_REPLY * split_step)
    tp = prefill_s(prompt, mfu)
    ratio = decode * tp
    kv = prompt * gen.KV_BYTES_PER_TOKEN
    return PrefillRow(
        prompt_tokens=prompt,
        need_tokens_per_step=need,
        free_tokens_per_step=free_tokens(prompt, batch, mfu),
        memory_ms=tm * 1e3,
        chunked_step_ms=step * 1e3,
        additive_step_ms=(tm + tc) * 1e3,
        compute_bound=tc > tm,
        chunked_requests_per_s=batch / (gen.MEAN_REPLY * step),
        whole_step_ms=max(tm, compute_s(batch, prompt, prompt, mfu)) * 1e3,
        split_step_ms=split_step * 1e3,
        split_prefill_ms=tp * 1e3,
        prefill_gpus_per_decode_gpu=ratio,
        split_requests_per_s_per_gpu=decode / (1 + ratio),
        kv_bytes=kv,
        kv_link_ms=kv / KV_LINK_BYTES_PER_S * 1e3,
        kv_nvlink_ms=kv / NVLINK_BYTES_PER_S * 1e3,
    )


def live_at(rate_per_s: float, prompt: int) -> float:
    """Mean decoding sequences at an arrival rate below capacity, with the
    step memory-bound: n = rate * R * t_m(n)."""
    a = rate_per_s * gen.MEAN_REPLY / gen.HBM_BYTES_PER_S
    return a * gen.WEIGHT_BYTES / (1 - a * mean_context(prompt) * gen.KV_BYTES_PER_TOKEN)


def chunked_ttft_s(prompt: int, rate_per_s: float, chunk: float | None = None, mfu: float = MFU) -> float:
    """Mean time to first token, chunked, Poisson arrivals. The chunk budget
    is a server of ``C / t`` tokens a second and each prompt a job of ``P``
    tokens (M/D/1). A prompt also waits half a step for the next iteration
    to begin, and finishes on a step boundary."""
    n = live_at(rate_per_s, prompt)
    tm = memory_s(n * mean_context(prompt))
    free = free_tokens(prompt, n, mfu)
    c = free if chunk is None else chunk
    # A step that carries a full chunk; past the free budget it is compute-bound.
    step = max(tm, compute_s(n, c, prompt, mfu))
    service = prompt / c * step
    rho = rate_per_s * service
    if rho >= 1:
        return math.inf
    return tm / 2 + rho * service / (2 * (1 - rho)) + math.ceil(prompt / c) * step


def erlang_c(servers: int, offered: float) -> float:
    """Probability an arrival waits, M/M/c."""
    if offered >= servers:
        return 1.0
    term = 1.0
    total = 1.0
    for k in range(1, servers):
        term *= offered / k
        total += term
    last = term * offered / servers / (1 - offered / servers)
    return last / (total + last)


def split_ttft_s(
    prompt: int, rate_per_s: float, prefill_gpus: int, link: float = KV_LINK_BYTES_PER_S, mfu: float = MFU
) -> float:
    """Mean time to first token, split: queue for a prefill GPU (half the
    M/M/c wait, the usual correction for a fixed service time), the pass,
    and the cache's trip, which overlaps with nothing."""
    tp = prefill_s(prompt, mfu)
    offered = rate_per_s * tp
    if offered >= prefill_gpus:
        return math.inf
    wait = erlang_c(prefill_gpus, offered) * tp / (prefill_gpus - offered) / 2
    return wait + tp + prompt * gen.KV_BYTES_PER_TOKEN / link


def split_pool_requests_per_s(prompt: int, decode_gpus: int, prefill_gpus: int, mfu: float = MFU) -> float:
    """A pool of whole GPUs, saturated: the slower side sets the rate."""
    step = max(memory_s(BATCH * mean_context(prompt)), compute_s(BATCH, 0, prompt, mfu))
    decode = decode_gpus * BATCH / (gen.MEAN_REPLY * step)
    return min(decode, prefill_gpus / prefill_s(prompt, mfu))


# --- the event simulation ----------------------------------------------------------


def serve(
    reqs: list[tuple[float, int]],
    prompt: int,
    chunk: int | None = None,
    batch: int = BATCH,
    mfu: float = MFU,
    prefilled: bool = False,
) -> dict:
    """One GPU, stepped by iterations. ``reqs`` is ``(arrival_s, reply)``.

    Each iteration decodes every live sequence one token and runs up to the
    chunk budget of prompt tokens, first come first served. ``chunk=None``
    runs the larger of what fits under this step's memory time and the
    steady-state need; ``chunk=prompt`` is one whole prompt a step. The last
    chunk of a prompt yields its first token; the reply's other tokens are
    decode steps. A prefilled prompt waits for a slot with its cache ready,
    and prefill does not run more than ``batch`` prompts ahead of the slots.
    ``prefilled`` requests arrive with their cache (the split decode pool).

    The memory time reads the weights, every live sequence's cache and the
    cache of the prompt being chunked.
    """
    n = len(reqs)
    flop_rate = mfu * DENSE_FLOPS
    q = token_flop(prompt)
    w2 = FLOP_PER_PARAM * PARAMS
    # A request is one prefill and R - 1 decode steps here, so the slots
    # empty a little faster than B / R a step.
    need = math.ceil(batch * prompt / (gen.MEAN_REPLY - 1))
    pending: deque[list[int]] = deque()  # [request, prompt tokens left]
    ready: deque[int] = deque()
    live: dict[int, int] = {}  # request -> tokens made
    first = [0.0] * n
    finish = [0.0] * n
    nxt = 0
    t = 0.0
    steps = 0
    context = 0
    live_steps = 0
    chunk_sum = 0
    gaps: list[tuple[float, int]] = []
    while nxt < n or pending or ready or live:
        if not pending and not ready and not live and reqs[nxt][0] > t:
            t = reqs[nxt][0]
        while nxt < n and reqs[nxt][0] <= t:
            if prefilled:
                first[nxt] = reqs[nxt][0]
                ready.append(nxt)
            else:
                pending.append([nxt, prompt])
            nxt += 1
        while ready and len(live) < batch:
            i = ready.popleft()
            live[i] = 1
            context += prompt + 1
        nlive = len(live)
        head_cache = prompt - pending[0][1] if pending else 0
        tm = memory_s(context + head_cache)
        if chunk is None:
            budget = max(int((flop_rate * tm - nlive * w2) / q), need)
        else:
            budget = chunk
        done_now: list[int] = []
        used = 0
        while pending and used < budget and len(ready) + len(done_now) < batch:
            head = pending[0]
            take = min(head[1], budget - used)
            head[1] -= take
            used += take
            if head[1] == 0:
                done_now.append(head[0])
                pending.popleft()
        if not nlive and not used:
            # Nothing to do this iteration (the ready buffer is full and no
            # slot is free cannot happen with no live sequence).
            continue
        step = max(tm, (nlive * w2 + used * q) / flop_rate)
        t += step
        steps += 1
        live_steps += nlive
        chunk_sum += used
        if nlive:
            gaps.append((step, nlive))
        context += nlive
        for i in [i for i, g in live.items() if g + 1 >= reqs[i][1]]:
            finish[i] = t
            context -= prompt + live.pop(i) + 1
        for i in live:
            live[i] += 1
        for i in done_now:
            first[i] = t
            ready.append(i)
    return {
        "first": first,
        "finish": finish,
        "end": t,
        "steps": steps,
        "mean_live": live_steps / steps,
        "mean_chunk": chunk_sum / steps,
        "gaps": gaps,
        "decode_tokens_per_s": _steady_tokens_per_s(gaps),
    }


def _quantile(sorted_values: list[float], q: float) -> float:
    return sorted_values[int(q * (len(sorted_values) - 1))]


def _steady_tokens_per_s(gaps: list[tuple[float, int]]) -> float:
    """Decode tokens a second over the middle of the run (steps 15% to 85%):
    past the cold start, before the queue runs dry."""
    mid = gaps[len(gaps) * 3 // 20 : len(gaps) * 17 // 20]
    return sum(k for _, k in mid) / sum(s for s, _ in mid)


def _offered_per_s(reqs: list[tuple[float, int]]) -> float:
    """The arrival rate the seed actually drew."""
    return (len(reqs) - 1) / reqs[-1][0]


def _gap_stats(gaps: list[tuple[float, int]]) -> tuple[float, float]:
    """Mean and 99th-percentile time between a sequence's tokens, weighted by
    the sequences that waited through each step."""
    total = sum(k for _, k in gaps)
    mean = sum(s * k for s, k in gaps) / total
    acc = 0
    for s, k in sorted(gaps):
        acc += k
        if acc >= 0.99 * total:
            return mean, s
    return mean, gaps[-1][0]


def simulate_chunked(
    prompt: int,
    load: float,
    mode: str = CHUNKED,
    chunk: int | None = None,
    requests: int = SIM_REQUESTS,
    seed: int = SIM_SEED,
) -> PrefillRun:
    """One GPU doing both. ``load`` 1.0 is saturated (every request queued at
    the start); below that, Poisson arrivals at that share of the closed
    form's capacity."""
    closed_rate = BATCH / (gen.MEAN_REPLY * chunked_step_s(prompt))
    rate = 0.0 if load >= 1 else load * closed_rate
    if mode == WHOLE:
        chunk = prompt
    reqs = gen.requests(requests, rate, seed)
    run = serve(reqs, prompt, chunk)
    ttft = sorted(f - a for f, (a, _) in zip(run["first"], reqs))
    gap, gap99 = _gap_stats(run["gaps"])
    saturated = rate == 0.0
    closed_ttft = closed_gap = None
    if saturated:
        # Each request is one prefill and R - 1 decode steps.
        served = run["decode_tokens_per_s"] / (gen.MEAN_REPLY - 1)
        if mode != WHOLE:
            closed_gap = chunked_step_s(prompt) * 1e3
    else:
        served = _offered_per_s(reqs)
        n = live_at(served, prompt)
        if (chunk or 0) <= free_tokens(prompt, n):
            # The closed forms hold inside the free budget only.
            closed_ttft = chunked_ttft_s(prompt, served, chunk) * 1e3
            closed_gap = memory_s(n * mean_context(prompt)) * 1e3
            if not math.isfinite(closed_ttft):
                closed_ttft = None
    return PrefillRun(
        mode=mode,
        prompt_tokens=prompt,
        load=load,
        requests=requests,
        decode_gpus=1,
        prefill_gpus=0,
        chunk_tokens=run["mean_chunk"],
        chunk_budget=chunk,
        mean_live_sequences=run["mean_live"],
        requests_per_s_per_gpu=served,
        closed_requests_per_s_per_gpu=closed_rate if saturated else rate,
        tpot_ms=gap * 1e3,
        p99_gap_ms=gap99 * 1e3,
        closed_tpot_ms=closed_gap,
        mean_ttft_ms=None if saturated else sum(ttft) / len(ttft) * 1e3,
        p99_ttft_ms=None if saturated else _quantile(ttft, 0.99) * 1e3,
        closed_mean_ttft_ms=closed_ttft,
        requests_unfinished=sum(1 for f in run["finish"] if f <= 0),
    )


def simulate_split(
    prompt: int,
    load: float,
    decode_gpus: int,
    prefill_gpus: int,
    link: float = KV_LINK_BYTES_PER_S,
    requests: int = SIM_REQUESTS,
    seed: int = SIM_SEED,
) -> PrefillRun:
    """A pool: ``prefill_gpus`` take prompts one at a time, first come first
    served, the cache crosses the link, and ``decode_gpus`` decode it (dealt
    round robin), never interrupted. The first token is counted when the
    cache has arrived."""
    closed_pool = split_pool_requests_per_s(prompt, decode_gpus, prefill_gpus)
    rate = 0.0 if load >= 1 else load * closed_pool
    reqs = gen.requests(requests, rate, seed)
    tp = prefill_s(prompt)
    trip = prompt * gen.KV_BYTES_PER_TOKEN / link
    free_at = [0.0] * prefill_gpus
    heapq.heapify(free_at)
    arrive: list[tuple[float, int, int]] = []
    for i, (a, reply) in enumerate(reqs):
        start = max(a, heapq.heappop(free_at))
        heapq.heappush(free_at, start + tp)
        arrive.append((start + tp + trip, reply, i))
    arrive.sort()
    finish = [0.0] * requests
    ttft = sorted(arrive[j][0] - reqs[arrive[j][2]][0] for j in range(requests))
    gaps: list[tuple[float, int]] = []
    live = 0.0
    tokens_per_s = 0.0
    for g in range(decode_gpus):
        mine = arrive[g::decode_gpus]
        run = serve([(a, reply) for a, reply, _ in mine], prompt, prefilled=True)
        for (_, _, i), f in zip(mine, run["finish"]):
            finish[i] = f
        gaps += run["gaps"]
        tokens_per_s += run["decode_tokens_per_s"]
        live += run["mean_live"] / decode_gpus
    gap, gap99 = _gap_stats(gaps)
    gpus = decode_gpus + prefill_gpus
    saturated = rate == 0.0
    served = tokens_per_s / (gen.MEAN_REPLY - 1) if saturated else _offered_per_s(reqs)
    offered = closed_pool if saturated else served
    closed_ttft = None if saturated else split_ttft_s(prompt, served, prefill_gpus, link) * 1e3
    # A pool short of prefill GPUs keeps fewer than B sequences decoding.
    closed_live = min(BATCH, live_at(offered / decode_gpus, prompt))
    closed_gap = memory_s(closed_live * mean_context(prompt))
    return PrefillRun(
        mode=SPLIT,
        prompt_tokens=prompt,
        load=load,
        requests=requests,
        decode_gpus=decode_gpus,
        prefill_gpus=prefill_gpus,
        chunk_tokens=0.0,
        chunk_budget=None,
        mean_live_sequences=live,
        requests_per_s_per_gpu=served / gpus,
        closed_requests_per_s_per_gpu=(closed_pool if saturated else rate) / gpus,
        tpot_ms=gap * 1e3,
        p99_gap_ms=gap99 * 1e3,
        closed_tpot_ms=closed_gap * 1e3,
        mean_ttft_ms=None if saturated else sum(ttft) / len(ttft) * 1e3,
        p99_ttft_ms=None if saturated else _quantile(ttft, 0.99) * 1e3,
        closed_mean_ttft_ms=closed_ttft,
        requests_unfinished=sum(1 for f in finish if f <= 0),
    )


# --- what a resume costs --------------------------------------------------------------


def resume(kv: KvRun) -> PrefillResume:
    """``max_utilization`` pauses a sequence and drops its cache; resuming is
    a prefill of the context it had. ``app/generate.py`` counts those tokens
    and charges nothing. This prices them at the prefill rate, taking every
    paused context at the mean length (the attention term is quadratic, so
    this slightly understates a spread of lengths)."""
    if not kv.pauses:
        return PrefillResume(
            batch_scheduler_policy=kv.batch_scheduler_policy,
            pauses=0, recomputed_tokens=0, mean_context_tokens=0.0,
            resume_ms=0.0, total_s=0.0, share_of_run=0.0,
        )
    mean_ctx = kv.recomputed_tokens / kv.pauses
    each = mean_ctx * token_flop(mean_ctx) / (MFU * DENSE_FLOPS)
    run_s = kv.run.tokens / kv.run.tokens_per_s
    return PrefillResume(
        batch_scheduler_policy=kv.batch_scheduler_policy,
        pauses=kv.pauses,
        recomputed_tokens=kv.recomputed_tokens,
        mean_context_tokens=mean_ctx,
        resume_ms=each * 1e3,
        total_s=each * kv.pauses,
        share_of_run=each * kv.pauses / run_s,
    )


# --- the answer ----------------------------------------------------------------------

NOTE = L(
    novice=(
        "Before a language model can write its first word-piece it has to "
        "read the whole question. That reading is called prefill, and it is "
        "heavy arithmetic. While it runs, everyone else who is mid-answer on "
        "the same GPU waits. A server has three choices. It can read the "
        "question in one go and make everyone wait. It can read it a slice "
        "at a time, tucked into the work it was doing anyway. Or it can hand "
        "the reading to a different GPU and copy the result across. Each "
        "step of writing already spends about 5.6 thousandths of a second "
        "fetching the model from memory, and during that time the GPU's "
        "arithmetic is mostly idle: about 174 word-pieces of a question fit "
        "in that idle time for nothing. Every number on this part of the "
        "page is an estimate from a simple model, not a measurement."
    ),
    plain=(
        "A model reads the prompt before it writes: that pass is prefill. "
        "Writing a token is limited by how fast the GPU can fetch the model "
        "from memory, about 5.6 ms a step here, and the GPU's arithmetic is "
        "mostly idle while it does. Reading a prompt is limited by "
        "arithmetic instead. So a slice of a prompt, about 174 tokens here, "
        "can ride along with each writing step at no cost to anyone. "
        "Prompts of 512 tokens need only 62 a step, so they are free; past "
        "about 1,900 tokens the prompts set the pace and every user's "
        "tokens come slower. Moving prefill to other GPUs keeps the pace "
        "but uses more GPUs for the same work. All of it is an estimate."
    ),
    standard=(
        "A decode step is memory-bound: 5.58 ms to read the weights and 32 "
        "caches, with the arithmetic mostly idle. Prefill is compute-bound. "
        "So about 174 prompt tokens of arithmetic fit under each step's "
        "memory time, and 32 slots of 512-token prompts need only 62 a "
        "step: chunked, they cost nothing. The need grows with the prompt "
        "faster than the room does, and from about 1,930 tokens the prompts "
        "set the step. At 4,096 tokens one GPU doing both serves 8.0 "
        "requests a second with 15.1 ms between tokens; a split pool serves "
        "5.0 a GPU at 10.1 ms. Splitting buys the token gap, not "
        "throughput. Estimates throughout: NVIDIA publishes the 3.35 TB/s "
        "and a BFLOAT16 rate with sparsity; the dense rate (half of it), "
        "the 60% of it a prefill reaches, the model's shape and the 400 "
        "Gb/s link are this twin's."
    ),
    technical=(
        "Roofline per iteration: t = max(t_m, t_c), t_m = (W + B c kappa) / "
        "BW, t_c = (B 2N + C (2N + 2 L d P)) / (mu F). Steady state needs C* "
        "= B P / R prompt tokens a step, independent of t; the step hides "
        "(mu F t_m - B 2N) / (2N + 2 L d P) of them, 174 at P = 512 against "
        "a need of 62. The two meet at P = 1,926 (t_m evaluated at the "
        "longer cache; 1,412 if it is wrongly frozen). Past that the "
        "chunked step is compute-bound: 15.1 ms at 4,096 tokens, 8.0 "
        "requests a second a GPU. Split: decode stays at t_m = 10.1 ms, "
        "prefill takes 118 ms a prompt, 1.42 prefill GPUs per decode GPU, "
        "5.0 requests a second a GPU, and 537 MB of cache a request to "
        "move. mu = 0.6, dense BF16 as half NVIDIA's with-sparsity figure, "
        "the overlap model and the link are estimates."
    ),
    expert=(
        "Chunked prefill is free while C* = BP/R fits the compute slack "
        "under t_m: 62 of 174 tokens at P = 512, break-even P = 1,926. "
        "Beyond it the step goes compute-bound (15.1 ms at 4k). P/D split "
        "holds TPOT at t_m but loses on requests per GPU at every length. "
        "All estimates; mu = 0.6."
    ),
)

FINDING = L(
    novice=(
        "Giving the reading to separate GPUs never serves more people per "
        "GPU in this model. What it buys is a steadier pace of words for "
        "people already being answered. So the choice depends on the "
        "promise you made about pace: if slices keep the pace you promised, "
        "use slices; if they cannot, use separate GPUs and pay for them."
    ),
    plain=(
        "Splitting never wins on requests per GPU here: the prefill GPUs do "
        "nothing else, while the shared GPU gets its first 174 tokens a "
        "step for free. Splitting wins on the gap between tokens once "
        "prompts are long. Pick by the gap you promised: chunk if the "
        "chunked step meets it, split if only the memory time does."
    ),
    standard=(
        "Under the overlap model a split pool never beats one GPU doing "
        "both on requests per GPU: it pays for prefill on GPUs that do "
        "nothing else, while the chunked server hides the first 174 tokens "
        "a step and pays the same arithmetic for the rest. What splitting "
        "buys is the token gap. The rule is a service-level one: if the "
        "target is at or above the chunked step, chunk at the top of the "
        "free budget; if it is between the memory time and the chunked "
        "step, split and buy the prefill GPUs the table gives; below the "
        "memory time neither meets it at 32 slots."
    ),
    technical=(
        "Split requests per GPU = B / (R t_m + B P q / mu F); chunked = B / "
        "max(R t_m, (B 2N R + B P q) / mu F). The split denominator is at "
        "least either branch of the max, so split <= chunked at every P. "
        "TPOT: split holds t_m, chunked rises to t_c past P = 1,926. "
        "Decide on TPOT: chunk if target >= chunked step, split if t_m <= "
        "target < chunked step, otherwise cut B."
    ),
    expert=(
        "Split <= chunked on requests/GPU at every P (overlap model); "
        "split wins TPOT only past the 1,926-token break-even. SLO rule: "
        "chunk if TPOT target >= chunked step, split if t_m <= target, "
        "else reduce B."
    ),
)


def sensitivity(mfu: float) -> PrefillSensitivity:
    r = row(4_096, BATCH, mfu)
    return PrefillSensitivity(
        mfu=mfu,
        free_tokens_at_512=free_tokens(gen.PROMPT_TOKENS, BATCH, mfu),
        hidden_limit_tokens=hidden_limit(BATCH, mfu),
        chunked_step_ms_at_4096=r.chunked_step_ms,
        chunked_requests_per_s_at_4096=r.chunked_requests_per_s,
        split_requests_per_s_per_gpu_at_4096=r.split_requests_per_s_per_gpu,
    )


def runs() -> list[PrefillRun]:
    need = math.ceil(need_tokens(gen.PROMPT_TOKENS))
    return [
        simulate_chunked(512, 1.0),
        simulate_chunked(4_096, 1.0),
        simulate_split(512, 1.0, 3, 1),
        simulate_split(4_096, 1.0, 2, 3),
        simulate_chunked(512, SIM_LOAD),
        simulate_chunked(512, SIM_LOAD, chunk=need),
        simulate_chunked(512, SIM_LOAD, mode=WHOLE),
        simulate_split(512, SIM_LOAD, 3, 1),
        simulate_split(512, SIM_LOAD, 3, 1, link=NVLINK_BYTES_PER_S),
    ]


def prefill_response(kv: KvRun | None = None) -> PrefillResponse:
    """``kv`` is the ``max_utilization`` run of ``app/generate.py`` (computed
    here when not handed in)."""
    kv = kv or gen.kv_run(gen.MAX_UTIL)
    return PrefillResponse(
        note=NOTE,
        finding=FINDING,
        config=PrefillConfig(
            params=PARAMS,
            flop_per_param=FLOP_PER_PARAM,
            listed_flops=LISTED_BF16_FLOPS,
            dense_flops=DENSE_FLOPS,
            mfu=MFU,
            layers=LAYERS,
            d_model=D_MODEL,
            batch=BATCH,
            mean_reply=gen.MEAN_REPLY,
            kv_bytes_per_token=gen.KV_BYTES_PER_TOKEN,
            hbm_bytes_per_s=gen.HBM_BYTES_PER_S,
            kv_link_bytes_per_s=KV_LINK_BYTES_PER_S,
            nvlink_bytes_per_s=NVLINK_BYTES_PER_S,
            hidden_limit_tokens=hidden_limit(),
            hidden_limit_frozen_tokens=hidden_limit(frozen=True),
            sim_requests=SIM_REQUESTS,
            sim_load=SIM_LOAD,
        ),
        rows=[row(p) for p in PROMPTS],
        sensitivity=[sensitivity(m) for m in MFU_SWEEP],
        runs=runs(),
        resume=resume(kv),
    )
