"""In-flight batching for a model that generates tokens (DCI-119). Pure.

The trace engine (``app/engine.py``) teaches the dynamic batcher on requests
that are answered in one execution. A language model answers one token per
execution, for as many executions as its reply is long. This module runs two
schedulers over the same seeded requests and compares them:

* **run to completion**, this twin's reading of TensorRT-LLM's
  ``batching_strategy: V1`` ("to disable in-flight batching, set to V1";
  NVIDIA's page does not say how a V1 batch is formed or released): take up
  to ``triton_max_batch_size`` queued requests, run decode steps until every
  one has finished, then take the next batch. A finished sequence's slot
  stays empty;
* **in flight** (``inflight_fused_batching``): after every decode step,
  finished sequences leave and queued requests take their slots at once.

The step time is memory-bound decode: one step reads the weights once and
each live sequence's KV cache once::

    t_step = (W + kappa * sum(context)) / BW

``BW`` is NVIDIA's H100 SXM memory bandwidth (3.35 TB/s, the product page's
table). ``W`` (an 8B-parameter model at 16 bits), ``kappa`` (the KV bytes per
token of a Llama-3-8B-like shape: 2 x 32 layers x 8 KV heads x 128 x 2 bytes;
the model card was not read, it is gated), the 512-token prompt and the reply
lengths (uniform on 16 to 512 tokens) are illustrative. Prefill (the prompt's
own pass) is not modelled: every request's first decode step is its first
token, which flatters in-flight batching's time to first token, and a paused
sequence resumes at no cost, which flatters ``max_utilization``. ``app/prefill.py``
(DCI-303) prices both on a route of its own; nothing here changes.

With ``max_tokens_in_paged_kv_cache`` set, the cache bounds the live
sequences' context. ``guaranteed_no_evict`` admits a request only if its
largest possible context (prompt + ``max_tokens``) fits beside the started
requests' largest possible contexts, so a started request is never paused.
``max_utilization`` admits on current context and, when the next step would
not fit, pauses the most recently admitted sequence (it goes back to the
front of the queue with the tokens it has).

Sources read on 2026-12-10:
https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tensorrtllm_backend/docs/model_config.html
(the parameter names and meanings) and
https://www.nvidia.com/en-us/data-center/h100/ (3.35 TB/s for H100 SXM).

No FastAPI, no IO, no clock. The only randomness is ``random.Random(seed)``,
the same rule as ``app/frontier.py``.
"""

from __future__ import annotations

import math
import random
from collections import deque

from .leveling import L
from .models import (
    GenerateConfig,
    GenerateResponse,
    GenerateRun,
    KvRun,
    SlotSegment,
    SlotStrip,
)

# --- the model's inputs ---------------------------------------------------------

#: Weight bytes read per decode step: 8B parameters at 2 bytes. Illustrative.
WEIGHT_BYTES = 16_000_000_000
#: KV cache bytes per token of context: 2 (K and V) x 32 layers x 8 KV heads
#: x 128 dims x 2 bytes, the shape of a Llama-3-8B-class model. Estimate: the
#: model card (Hugging Face config.json) is gated and was not read.
KV_BYTES_PER_TOKEN = 2 * 32 * 8 * 128 * 2
#: H100 SXM GPU memory bandwidth, bytes per second (NVIDIA's H100 page).
HBM_BYTES_PER_S = 3_350_000_000_000
#: Prompt length and reply length range, in tokens. Illustrative.
PROMPT_TOKENS = 512
REPLY_MIN = 16
REPLY_MAX = 512
#: The request's ``max_tokens``: the most a reply may be. guaranteed_no_evict
#: reserves for it.
MAX_TOKENS = REPLY_MAX
MEAN_REPLY = (REPLY_MIN + REPLY_MAX) / 2
#: A short reply, for the latency column.
SHORT_REPLY = 64

V1 = "V1"
INFLIGHT = "inflight_fused_batching"
NO_EVICT = "guaranteed_no_evict"
MAX_UTIL = "max_utilization"
STRATEGIES = (V1, INFLIGHT)

#: Runs.
SATURATED_REQUESTS = 4_000
OPEN_LOOP_REQUESTS = 6_000
SATURATED_SEED = 1
OPEN_LOOP_SEED = 2
#: (batch size, load) pairs of the open-loop table. Load is a fraction of the
#: run-to-completion server's saturated capacity in requests per second.
OPEN_LOOP_CELLS = ((8, 0.5), (8, 0.85), (32, 0.85))
#: The tight-cache comparison: 32 slots in flight at 85% load with a cache of
#: 16,384 tokens, room for 16 requests at their largest possible context.
KV_BATCH = 32
KV_LOAD = 0.85
KV_TOKENS = 16_384
#: Decode steps drawn in the slot strip (saturated, batch 8).
STRIP_BATCH = 8
STRIP_STEPS = 1_000


def step_seconds(context_tokens: int) -> float:
    """One decode step over sequences whose contexts sum to ``context_tokens``."""
    return (WEIGHT_BYTES + KV_BYTES_PER_TOKEN * context_tokens) / HBM_BYTES_PER_S


def expected_occupancy(batch: int, a: int = REPLY_MIN, b: int = REPLY_MAX) -> float:
    """Run to completion's slot occupancy, E[L] / E[max of B], with the
    continuous approximation E[max] = a + (b - a) B / (B + 1)."""
    return ((a + b) / 2) / (a + (b - a) * batch / (batch + 1))


# --- requests ---------------------------------------------------------------------


def requests(n: int, rate_per_s: float, seed: int) -> list[tuple[float, int]]:
    """``(arrival_s, reply_tokens)``. Rate 0 means all arrive at once
    (saturated). Gaps are ``-log(1 - u) / rate``."""
    rng = random.Random(seed)
    t = 0.0
    out = []
    for _ in range(n):
        if rate_per_s:
            t += -math.log(1.0 - rng.random()) / rate_per_s
        out.append((t, rng.randint(REPLY_MIN, REPLY_MAX)))
    return out


# --- the scheduler ---------------------------------------------------------------------


def schedule(
    reqs: list[tuple[float, int]],
    batch: int,
    strategy: str = INFLIGHT,
    kv_tokens: int | None = None,
    policy: str = NO_EVICT,
    strip_steps: int = 0,
) -> dict:
    """Serve ``reqs`` with ``batch`` slots. Returns per-request finish and
    first-token times, the clock at the end, slot-steps used and offered,
    tokens served, pauses, cache use, and (``strip_steps`` > 0) the slot
    strip as per-slot segments of ``(start_step, steps, request)``."""
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown batching_strategy {strategy!r}")
    n = len(reqs)
    queue: deque[int] = deque()  # request ids waiting, front first
    nxt = 0  # next request not yet arrived
    gen = [0] * n
    finish = [0.0] * n
    first = [-1.0] * n
    slots: list[int | None] = [None] * batch
    admitted_order: list[int] = []  # live requests, oldest first
    t = 0.0
    steps = 0
    used = 0
    served = 0
    pauses = 0
    recomputed = 0
    cache_step_tokens = 0
    peak_cache = 0
    open_seg: list[list[int] | None] = [None] * batch
    segments: list[list[list[int]]] = [[] for _ in range(batch)]

    if kv_tokens is not None and kv_tokens < PROMPT_TOKENS + MAX_TOKENS + 1:
        raise ValueError("the cache must hold one request at its largest context")

    per_request = PROMPT_TOKENS + MAX_TOKENS
    context = 0  # sum of live sequences' contexts
    nlive = 0

    def held() -> int:
        """What the live requests hold against the cache: each one's largest
        possible context (no evict), or the contexts after the coming step."""
        return nlive * per_request if policy == NO_EVICT else context + nlive

    while nxt < n or queue or nlive:
        if not nlive and not queue and reqs[nxt][0] > t:
            t = reqs[nxt][0]
        while nxt < n and reqs[nxt][0] <= t:
            queue.append(nxt)
            nxt += 1
        if queue and nlive < batch and (strategy == INFLIGHT or not nlive):
            for k in range(batch):
                if slots[k] is not None:
                    continue
                if not queue:
                    break
                i = queue[0]
                need = per_request if policy == NO_EVICT else PROMPT_TOKENS + gen[i] + 1
                if kv_tokens is not None and held() + need > kv_tokens:
                    break
                queue.popleft()
                slots[k] = i
                admitted_order.append(i)
                context += PROMPT_TOKENS + gen[i]
                nlive += 1
        if kv_tokens is not None and policy == MAX_UTIL:
            # The step adds one token to every live sequence: pause the
            # newest until it fits.
            while context + nlive > kv_tokens:
                i = admitted_order.pop()
                slots[slots.index(i)] = None
                queue.appendleft(i)
                context -= PROMPT_TOKENS + gen[i]
                nlive -= 1
                pauses += 1
                recomputed += PROMPT_TOKENS + gen[i]
        if not nlive:
            continue
        cache_step_tokens += context
        if context > peak_cache:
            peak_cache = context
        if steps < strip_steps:
            for k, i in enumerate(slots):
                seg = open_seg[k]
                rid = -1 if i is None else i
                if seg is not None and seg[2] == rid:
                    seg[1] += 1
                else:
                    seg = [steps, 1, rid]
                    segments[k].append(seg)
                    open_seg[k] = seg
        t += step_seconds(context)
        steps += 1
        used += nlive
        served += nlive
        context += nlive
        for k, i in enumerate(slots):
            if i is None:
                continue
            g = gen[i] + 1
            gen[i] = g
            if g == 1:
                first[i] = t
            if g >= reqs[i][1]:
                finish[i] = t
                slots[k] = None
                admitted_order.remove(i)
                context -= PROMPT_TOKENS + g
                nlive -= 1
    return {
        "finish": finish,
        "first": first,
        "end": t,
        "steps": steps,
        "used": used,
        "offered": steps * batch,
        "served": served,
        "pauses": pauses,
        "recomputed": recomputed,
        "mean_cache": cache_step_tokens / steps if steps else 0.0,
        "peak_cache": peak_cache,
        "segments": segments,
    }


def _p(sorted_values: list[float], q: float) -> float:
    return sorted_values[int(q * (len(sorted_values) - 1))]


def summarise(reqs, run, batch, strategy, load) -> GenerateRun:
    e2e = sorted(f - a for f, (a, _) in zip(run["finish"], reqs))
    short = [f - a for f, (a, n) in zip(run["finish"], reqs) if n <= SHORT_REPLY]
    long_ = [f - a for f, (a, n) in zip(run["finish"], reqs) if n > REPLY_MAX - SHORT_REPLY]
    ttft = [f - a for f, (a, _) in zip(run["first"], reqs)]
    tokens = sum(n for _, n in reqs)
    return GenerateRun(
        batching_strategy=strategy,
        triton_max_batch_size=batch,
        load=load,
        requests=len(reqs),
        tokens=tokens,
        tokens_served=run["served"],
        requests_dropped=sum(1 for f in run["finish"] if f <= 0),
        occupancy=run["used"] / run["offered"],
        tokens_per_s=tokens / run["end"],
        mean_s=sum(e2e) / len(e2e),
        p99_s=_p(e2e, 0.99),
        mean_short_s=sum(short) / len(short),
        mean_long_s=sum(long_) / len(long_),
        mean_ttft_s=sum(ttft) / len(ttft),
    )


def saturated(batch: int, strategy: str) -> GenerateRun:
    reqs = requests(SATURATED_REQUESTS, 0, SATURATED_SEED)
    return summarise(reqs, schedule(reqs, batch, strategy), batch, strategy, 1.0)


def capacity_per_s(batch: int, run: GenerateRun | None = None) -> float:
    """Run to completion's saturated capacity in requests per second (pass
    the saturated V1 run to skip recomputing it)."""
    return (run or saturated(batch, V1)).tokens_per_s / MEAN_REPLY


def open_loop(batch: int, load: float, strategy: str, capacity: float | None = None) -> GenerateRun:
    rate = (capacity or capacity_per_s(batch)) * load
    reqs = requests(OPEN_LOOP_REQUESTS, rate, OPEN_LOOP_SEED)
    return summarise(reqs, schedule(reqs, batch, strategy), batch, strategy, load)


def kv_run(
    policy: str, kv_tokens: int | None = KV_TOKENS, capacity: float | None = None
) -> KvRun:
    reqs = requests(
        OPEN_LOOP_REQUESTS, (capacity or capacity_per_s(KV_BATCH)) * KV_LOAD, OPEN_LOOP_SEED
    )
    run = schedule(reqs, KV_BATCH, INFLIGHT, kv_tokens, policy)
    s = summarise(reqs, run, KV_BATCH, INFLIGHT, KV_LOAD)
    return KvRun(
        batch_scheduler_policy=policy,
        max_tokens_in_paged_kv_cache=kv_tokens or 0,
        run=s,
        mean_cache_tokens=round(run["mean_cache"]),
        peak_cache_tokens=run["peak_cache"],
        mean_live_sequences=run["used"] / run["steps"],
        pauses=run["pauses"],
        recomputed_tokens=run["recomputed"],
    )


def strip(strategy: str) -> SlotStrip:
    reqs = requests(SATURATED_REQUESTS, 0, SATURATED_SEED)
    run = schedule(reqs, STRIP_BATCH, strategy, strip_steps=STRIP_STEPS)
    rows = [
        [SlotSegment(start=s, steps=n, request=r) for s, n, r in row]
        for row in run["segments"]
    ]
    empty = sum(seg.steps for row in rows for seg in row if seg.request < 0)
    return SlotStrip(
        batching_strategy=strategy,
        triton_max_batch_size=STRIP_BATCH,
        steps=STRIP_STEPS,
        rows=rows,
        empty_cells=empty,
    )


NOTE = L(
    novice=(
        "A language model writes its answer one word-piece at a time, and "
        "each piece is one trip through the model. Some answers are 16 "
        "pieces long and some are 512. If the server starts a group of "
        "answers together and waits for the longest one before starting "
        "anything new, most seats in the group sit empty near the end, and "
        "a short answer waits in line behind other groups' long ones. "
        "In-flight batching lets a new request take a seat as soon as one "
        "is free. NVIDIA names the setting and its two values; the model "
        "size, prompt and answer lengths here are illustrative, and the "
        "time to read the prompt is left out."
    ),
    standard=(
        "For a model that writes, one request is many executions: one decode "
        "step per token. Held until its longest reply finishes, a batch of 8 "
        "uses 58% of its slot-steps and a short reply queues behind other "
        "batches' longest replies; with batching_strategy set to "
        "inflight_fused_batching, finished sequences leave and queued "
        "requests join at every step. The parameter names and meanings and "
        "the H100's 3.35 TB/s are NVIDIA's; the run-to-completion reading of "
        "V1, the 8B model size, the KV shape, the prompt and reply lengths "
        "are illustrative, and prefill is not modelled."
    ),
    expert=(
        "Decode-bound LLM serving: V1 (read as run to completion) ~58% slot "
        "occupancy at B=8; in-flight ~1.7x tokens/s. Prefill not modelled; "
        "model shape illustrative."
    ),
)


def generate_response() -> GenerateResponse:
    sat = [saturated(b, s) for b in (8, 32) for s in STRATEGIES]
    cap = {
        r.triton_max_batch_size: capacity_per_s(r.triton_max_batch_size, r)
        for r in sat
        if r.batching_strategy == V1
    }
    loop = [
        open_loop(b, load, s, cap[b]) for b, load in OPEN_LOOP_CELLS for s in STRATEGIES
    ]
    return GenerateResponse(
        note=NOTE,
        config=GenerateConfig(
            weight_bytes=WEIGHT_BYTES,
            kv_bytes_per_token=KV_BYTES_PER_TOKEN,
            hbm_bytes_per_s=HBM_BYTES_PER_S,
            prompt_tokens=PROMPT_TOKENS,
            reply_min=REPLY_MIN,
            reply_max=REPLY_MAX,
            max_tokens=MAX_TOKENS,
            short_reply=SHORT_REPLY,
            step_ms_8=step_seconds(8 * (PROMPT_TOKENS + int(MEAN_REPLY))) * 1000,
            step_ms_32=step_seconds(32 * (PROMPT_TOKENS + int(MEAN_REPLY))) * 1000,
            expected_occupancy_8=expected_occupancy(8),
            expected_occupancy_32=expected_occupancy(32),
            saturated_requests=SATURATED_REQUESTS,
            open_loop_requests=OPEN_LOOP_REQUESTS,
            kv_tokens=KV_TOKENS,
            kv_batch=KV_BATCH,
            kv_load=KV_LOAD,
        ),
        saturated=sat,
        open_loop=loop,
        kv=[kv_run(p, KV_TOKENS, cap[KV_BATCH]) for p in (NO_EVICT, MAX_UTIL)],
        strips=[strip(s) for s in STRATEGIES],
    )
