"""Pure scheduling engine for the NVIDIA Dynamo-Triton twin.

``simulate()`` returns the deterministic trace of 68 inference requests sent
to one model on one GPU and served two ways at once: by Triton's dynamic
batcher, and by the same model with batching off (one request per
execution). Same purity rule as every other twin in this repo: no FastAPI,
no IO, no timers, no randomness. The frontend owns the playback clock, and
each ``BatchState`` is plain data.

The one idea is a trade, so the trade is computed, not typed in. A small
discrete-event scheduler (``run_schedule``) works in whole microseconds:

* Arrivals are fixed arithmetic (``arrivals()``): four lone requests 20 ms
  apart, a stream of 48 at one every millisecond, and a burst of 16 at the
  same instant.
* One execution of a batch of ``b`` requests costs
  ``EXEC_BASE_US + EXEC_PER_ITEM_US * b`` microseconds: a fixed cost paid
  once per execution, plus a cost per request. Both figures are
  illustrative. The shape is the reason a batch is cheaper.
* The dynamic batcher follows the rules in Triton's documentation: a
  maximum-size batch is sent at once; a smaller one is held "as long as no
  request is delayed longer than the configured
  max_queue_delay_microseconds value", then sent as it is. When the model
  instance is busy, requests wait in the queue for it, and that wait is not
  the batcher's doing and is not bounded by the delay.

Every counter in the trace is read off the per-request records the
scheduler produces. ``requests_dropped`` is arrived minus everything
accounted for, and ``max_queue_delay_exceeded`` counts requests the batcher
held, with an instance free, for longer than the configured delay. Both
exist to be 0, and the tests show each can be non-zero under a different
configuration of the same scheduler.

Order of events at one instant is the twin's own reading: completions first,
then arrivals, then the batcher's decision. Triton's scheduler is
multi-threaded (enqueue threads, a batcher thread, instance threads) and
defines no order for simultaneous events. That the delay is measured from the
oldest request's enqueue time, and that a batch is formed only once an
instance slot is available, is from ``dynamic_batch_scheduler.cc`` in
``triton-inference-server/core`` (``GetDynamicBatch`` and
``WaitForPayloadSlotAvailable``), read 2026-11-27.

Every request in the trace has one input shape. ``run_schedule`` also takes a
shape per request (``app/shapes.py`` uses it): from the same function, read
2026-12-12, a request whose shape differs from the pending batch's sends that
batch as it is.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import BatchRecord, BatchState, ComparisonRow, ModelSettings

# --- the model configuration (illustrative values, real field names) --------

#: ``max_batch_size`` in the model configuration.
MAX_BATCH_SIZE = 8
#: ``dynamic_batching { max_queue_delay_microseconds }``.
MAX_QUEUE_DELAY_US = 2_000
#: ``instance_group { count }``. Triton's default is 1.
INSTANCE_COUNT = 1
#: Illustrative: the cost of one execution whatever its size (scheduling,
#: kernel launches, memory traffic for the weights).
EXEC_BASE_US = 2_000
#: Illustrative: the extra cost of each request in the batch.
EXEC_PER_ITEM_US = 500

CONFIG_TEXT = """\
name: "classifier"
max_batch_size: 8
instance_group [ { count: 1, kind: KIND_GPU } ]
dynamic_batching {
  max_queue_delay_microseconds: 2000
}"""

# --- the arrival sequence ----------------------------------------------------

LONE_COUNT = 4
LONE_START_US = 10_000
LONE_SPACING_US = 20_000
STREAM_COUNT = 48
STREAM_START_US = 100_000
STREAM_SPACING_US = 1_000
BURST_COUNT = 16
BURST_AT_US = 300_000


def arrivals() -> list[int]:
    """Arrival time of every request, in microseconds, in order."""
    lone = [LONE_START_US + i * LONE_SPACING_US for i in range(LONE_COUNT)]
    stream = [STREAM_START_US + i * STREAM_SPACING_US for i in range(STREAM_COUNT)]
    burst = [BURST_AT_US] * BURST_COUNT
    return lone + stream + burst


TOTAL_REQUESTS = LONE_COUNT + STREAM_COUNT + BURST_COUNT
LONE_IDS = range(0, LONE_COUNT)
STREAM_IDS = range(LONE_COUNT, LONE_COUNT + STREAM_COUNT)
BURST_IDS = range(LONE_COUNT + STREAM_COUNT, TOTAL_REQUESTS)


def exec_us(batch_size: int, padding_factor: float = 1.0) -> int:
    """Microseconds one execution of ``batch_size`` requests takes.

    ``padding_factor`` scales the per-request part only: inputs padded to a
    longer shape are more to compute per request, while the fixed cost of an
    execution does not change. 1.0 is the plain cost line.
    """
    return EXEC_BASE_US + round(EXEC_PER_ITEM_US * batch_size * padding_factor)


# --- the scheduler -----------------------------------------------------------


@dataclass(frozen=True)
class Request:
    """One request's line in the ledger. ``dispatch_us`` is -1 if rejected."""

    id: int
    arrival_us: int
    dispatch_us: int
    complete_us: int
    batch_id: int
    batch_size: int
    # Time spent queued while the instance was free: the batcher's own hold.
    hold_us: int
    dropped: bool = False

    @property
    def queue_wait_us(self) -> int:
        return self.dispatch_us - self.arrival_us

    @property
    def latency_us(self) -> int:
        return self.complete_us - self.arrival_us


@dataclass(frozen=True)
class Batch:
    id: int
    dispatch_us: int
    complete_us: int
    request_ids: tuple[int, ...]

    @property
    def size(self) -> int:
        return len(self.request_ids)


@dataclass(frozen=True)
class Schedule:
    requests: tuple[Request, ...]
    batches: tuple[Batch, ...]
    max_batch: int
    delay_us: int
    # One input shape per request, or None when every request has the same.
    shapes: tuple[str, ...] | None = None


def run_schedule(
    arrival_times: list[int],
    max_batch: int,
    delay_us: int,
    max_queue_size: int = 0,
    shapes: list[str] | None = None,
    padding_factor: float = 1.0,
) -> Schedule:
    """Serve ``arrival_times`` on one model instance.

    ``max_batch=1`` is the model with batching off: one request per
    execution, first come first served. ``max_batch>1`` is the dynamic
    batcher. ``max_queue_size=0`` means no limit, which is Triton's default;
    with a limit, a request that finds the queue full is rejected.

    ``shapes`` names each request's input shape. The batcher does not
    reorder: a batch is the run of equal-shape requests at the head of the
    queue, up to ``max_batch``, and a queued request of another shape behind
    that run sends it at once, without waiting for the delay (Triton's
    ``GetDynamicBatch``, for inputs without ``allow_ragged_batch``).
    ``None`` means every request has the same shape. ``padding_factor`` is
    passed to ``exec_us``.
    """
    n = len(arrival_times)
    if shapes is not None and len(shapes) != n:
        raise ValueError(f"{len(shapes)} shapes for {n} requests")
    dispatch = [-1] * n
    complete = [-1] * n
    batch_of = [-1] * n
    hold = [0] * n
    dropped = [False] * n
    batches: list[Batch] = []

    queue: list[int] = []
    nxt = 0            # next request not yet arrived
    free_at = 0        # when the instance last became (or becomes) free
    now = 0

    while nxt < n or queue:
        if not queue:
            now = max(now, arrival_times[nxt])
        # Arrivals at or before ``now`` join the queue (or are rejected).
        while nxt < n and arrival_times[nxt] <= now:
            if max_queue_size and len(queue) >= max_queue_size:
                dropped[nxt] = True
            else:
                queue.append(nxt)
            nxt += 1
        if not queue:
            continue
        if now < free_at:
            # Instance busy: nothing can be sent before it finishes.
            now = free_at
            continue
        oldest = arrival_times[queue[0]]
        size = min(len(queue), max_batch)
        mismatch = False
        if shapes is not None:
            run = 1
            while run < size and shapes[queue[run]] == shapes[queue[0]]:
                run += 1
            mismatch = run < size
            size = run
        full = size >= max_batch
        expired = now - oldest >= delay_us
        if not (full or expired or mismatch):
            # Hold: until the delay runs out or the next arrival, whichever
            # is first.
            deadline = oldest + delay_us
            if nxt < n and arrival_times[nxt] < deadline:
                now = arrival_times[nxt]
            else:
                now = deadline
            continue
        members = tuple(queue[:size])
        del queue[:size]
        done = now + exec_us(len(members), padding_factor)
        bid = len(batches)
        for rid in members:
            dispatch[rid] = now
            complete[rid] = done
            batch_of[rid] = bid
            hold[rid] = now - max(arrival_times[rid], free_at)
        batches.append(Batch(bid, now, done, members))
        free_at = done

    requests = tuple(
        Request(
            id=i,
            arrival_us=arrival_times[i],
            dispatch_us=dispatch[i],
            complete_us=complete[i],
            batch_id=batch_of[i],
            batch_size=batches[batch_of[i]].size if batch_of[i] >= 0 else 0,
            hold_us=hold[i],
            dropped=dropped[i],
        )
        for i in range(n)
    )
    return Schedule(
        requests, tuple(batches), max_batch, delay_us,
        None if shapes is None else tuple(shapes),
    )


def dynamic_run() -> Schedule:
    """The configured model: dynamic batching, 2,000 microsecond delay."""
    return run_schedule(arrivals(), MAX_BATCH_SIZE, MAX_QUEUE_DELAY_US)


def single_run() -> Schedule:
    """The same model with batching off: every execution is one request."""
    return run_schedule(arrivals(), 1, 0)


def no_delay_run() -> Schedule:
    """Dynamic batching with Triton's default delay of 0."""
    return run_schedule(arrivals(), MAX_BATCH_SIZE, 0)


# --- reading the ledger ------------------------------------------------------


def arrived_by(s: Schedule, t: int) -> int:
    return sum(1 for r in s.requests if r.arrival_us <= t)


def dropped_by(s: Schedule, t: int) -> int:
    return sum(1 for r in s.requests if r.dropped and r.arrival_us <= t)


def served_by(s: Schedule, t: int) -> int:
    return sum(1 for r in s.requests if not r.dropped and r.complete_us <= t)


def executing_at(s: Schedule, t: int) -> int:
    return sum(
        1 for r in s.requests
        if not r.dropped and r.dispatch_us <= t < r.complete_us
    )


def queued_at(s: Schedule, t: int) -> int:
    return sum(
        1 for r in s.requests
        if not r.dropped and r.arrival_us <= t < r.dispatch_us
    )


def unaccounted_at(s: Schedule, t: int) -> int:
    """Requests that arrived and are in none of the three places a request
    can be. With no queue limit this is 0; it is the hero counter."""
    return arrived_by(s, t) - served_by(s, t) - executing_at(s, t) - queued_at(s, t)


def batches_started_by(s: Schedule, t: int) -> int:
    return sum(1 for b in s.batches if b.dispatch_us <= t)


def gpu_busy_us_by(s: Schedule, t: int) -> int:
    """Microseconds the instance has spent executing, up to ``t``."""
    return sum(
        min(t, b.complete_us) - b.dispatch_us
        for b in s.batches if b.dispatch_us <= t
    )


def max_latency_us_by(s: Schedule, t: int, ids: range | None = None) -> int:
    done = [
        r.latency_us for r in s.requests
        if not r.dropped and r.complete_us <= t and (ids is None or r.id in ids)
    ]
    return max(done, default=0)


def max_queue_wait_us_by(s: Schedule, t: int) -> int:
    sent = [
        r.queue_wait_us for r in s.requests
        if not r.dropped and 0 <= r.dispatch_us <= t
    ]
    return max(sent, default=0)


def max_hold_us_by(s: Schedule, t: int) -> int:
    sent = [
        r.hold_us for r in s.requests
        if not r.dropped and 0 <= r.dispatch_us <= t
    ]
    return max(sent, default=0)


def held_past_delay(s: Schedule, delay_us: int, t: int | None = None) -> int:
    """Requests the batcher held, with the instance free, for longer than
    ``delay_us``. The second hero counter."""
    return sum(
        1 for r in s.requests
        if not r.dropped and r.dispatch_us >= 0
        and (t is None or r.dispatch_us <= t)
        and r.hold_us > delay_us
    )


def current_batch_size(s: Schedule, t: int) -> int:
    for b in s.batches:
        if b.dispatch_us <= t < b.complete_us:
            return b.size
    return 0


def end_us(s: Schedule) -> int:
    return max(b.complete_us for b in s.batches)


def stream_throughput_per_s(s: Schedule) -> float:
    """Requests per second over the stream: 48 requests divided by the time
    from the first one's arrival to the last one's answer."""
    rs = [s.requests[i] for i in STREAM_IDS]
    span = max(r.complete_us for r in rs) - min(r.arrival_us for r in rs)
    return round(len(rs) * 1_000_000 / span, 1)


def ceiling_per_s(batch_size: int) -> float:
    """The most one instance can serve at a fixed batch size."""
    return round(batch_size * 1_000_000 / exec_us(batch_size), 1)


# --- what the API serves beside the trace -----------------------------------

SETTINGS = ModelSettings(
    max_batch_size=MAX_BATCH_SIZE,
    max_queue_delay_us=MAX_QUEUE_DELAY_US,
    instance_count=INSTANCE_COUNT,
    exec_base_us=EXEC_BASE_US,
    exec_per_item_us=EXEC_PER_ITEM_US,
    lone_requests=LONE_COUNT,
    stream_requests=STREAM_COUNT,
    stream_spacing_us=STREAM_SPACING_US,
    burst_requests=BURST_COUNT,
    total_requests=TOTAL_REQUESTS,
)


def dispatch_reason(s: Schedule, b: Batch) -> str:
    """Why a batch left when it did, read back from the records."""
    if b.size >= s.max_batch:
        return "full"
    if s.shapes is not None:
        # The next request still queued when this batch left, if any.
        behind = next(
            (r for r in s.requests[b.request_ids[-1] + 1:] if not r.dropped),
            None,
        )
        if (
            behind is not None
            and behind.arrival_us <= b.dispatch_us
            and s.shapes[behind.id] != s.shapes[b.request_ids[0]]
        ):
            return "shape"
    oldest = s.requests[b.request_ids[0]]
    if oldest.hold_us == s.delay_us and oldest.queue_wait_us == s.delay_us:
        return "delay"
    return "instance-free"


def batch_records(s: Schedule) -> list[BatchRecord]:
    return [
        BatchRecord(
            id=b.id,
            dispatch_us=b.dispatch_us,
            size=b.size,
            exec_us=b.complete_us - b.dispatch_us,
            oldest_wait_us=b.dispatch_us - s.requests[b.request_ids[0]].arrival_us,
            reason=dispatch_reason(s, b),
        )
        for b in s.batches
    ]


def comparison_row(id: str, name: str, setting: str, s: Schedule) -> ComparisonRow:
    end = end_us(s)
    return ComparisonRow(
        id=id,
        name=name,
        setting=setting,
        served=served_by(s, end),
        dropped=unaccounted_at(s, end),
        executions=len(s.batches),
        gpu_busy_us=gpu_busy_us_by(s, end),
        lone_latency_us=max_latency_us_by(s, end, LONE_IDS),
        stream_max_latency_us=max_latency_us_by(s, end, STREAM_IDS),
        burst_max_latency_us=max_latency_us_by(s, end, BURST_IDS),
        stream_throughput_per_s=stream_throughput_per_s(s),
        max_batcher_hold_us=max_hold_us_by(s, end),
        max_queue_wait_us=max_queue_wait_us_by(s, end),
    )


def comparison() -> list[ComparisonRow]:
    return [
        comparison_row(
            "single", "Batching off", "one request per execution", single_run()
        ),
        comparison_row(
            "no-delay", "Dynamic batching, default delay",
            "max_queue_delay_microseconds: 0", no_delay_run(),
        ),
        comparison_row(
            "dynamic", "Dynamic batching, 2 ms delay",
            "max_queue_delay_microseconds: 2000", dynamic_run(),
        ),
    ]


# --- the trace ---------------------------------------------------------------

REQUEST_PATH = ["clients", "frontend", "queue", "batcher", "instance", "gpu"]
SINGLE_PATH = ["single-queue", "single-instance"]


def simulate() -> list[BatchState]:
    """Both configurations, read at thirteen instants."""
    dyn = dynamic_run()
    one = single_run()
    states: list[BatchState] = []

    def at(
        t: int,
        phase: str,
        label: str,
        description: str,
        active: list[str],
        cost: int = 1,
    ) -> None:
        states.append(
            BatchState(
                step=len(states),
                phase=phase,
                label=label,
                description=description,
                active_regions=active,
                arrived=arrived_by(dyn, t),
                served=served_by(dyn, t),
                executing=executing_at(dyn, t),
                queued=queued_at(dyn, t),
                requests_dropped=unaccounted_at(dyn, t),
                max_queue_delay_exceeded=held_past_delay(dyn, dyn.delay_us, t),
                batches_run=batches_started_by(dyn, t),
                batch_on_gpu=current_batch_size(dyn, t),
                gpu_busy_us=gpu_busy_us_by(dyn, t),
                max_latency_us=max_latency_us_by(dyn, t),
                max_queue_wait_us=max_queue_wait_us_by(dyn, t),
                max_batcher_hold_us=max_hold_us_by(dyn, t),
                single_served=served_by(one, t),
                single_executing=executing_at(one, t),
                single_queued=queued_at(one, t),
                single_requests_dropped=unaccounted_at(one, t),
                single_gpu_busy_us=gpu_busy_us_by(one, t),
                single_max_latency_us=max_latency_us_by(one, t),
                elapsed_us=t,
                elapsed_ms=t / 1000,
                cycle_cost=cost,
            )
        )

    at(
        0, "idle", "Server up, no requests yet",
        L(
            novice=(
                "A trained model is a program that takes an input, such as "
                "a photo, and returns an answer, such as what is in it. To "
                "let other programs use it, the model is placed on a server "
                "that waits for requests and sends back answers. Dynamo-"
                "Triton, which NVIDIA used to call Triton Inference Server, "
                "is that server. Here it is running with nothing to do yet. "
                "The map shows the same model set up twice on one graphics "
                "processor (GPU). The top lane lets requests wait briefly "
                "so that several can be handled in one go. The bottom lane, "
                "drawn dashed, handles them strictly one at a time. Both "
                "lanes will be sent exactly the same 68 requests at exactly "
                "the same moments, and every counter starts at zero."
            ),
            plain=(
                "The inference server is up and idle. One model is "
                "configured two ways on the same GPU: the top lane uses "
                "Triton's dynamic batcher, the dashed bottom lane runs the "
                "model with batching off, one request per execution. The "
                "same fixed sequence of 68 requests will be sent to both, "
                "so any difference in the counters comes from the "
                "scheduling alone. Nothing has arrived."
            ),
            standard=(
                "Dynamo-Triton, formerly Triton Inference Server, is "
                "running and idle. The trace serves one fixed arrival "
                "sequence of 68 requests to one model in two "
                "configurations at once: the dynamic batcher in the top "
                "lane, and the same model with batching off in the dashed "
                "lane below, where every execution carries one request. "
                "Both use one model instance on one GPU. Because the "
                "arrivals are identical, every difference between the two "
                "sets of counters is the scheduler's doing. All counters "
                "read 0."
            ),
            technical=(
                "Idle. One model, two configurations run against the same "
                "68 arrival timestamps: dynamic_batching with "
                "max_batch_size 8, and a batch-1 baseline (one request per "
                "execution, FIFO). instance_group count 1, KIND_GPU, in "
                "both. arrived = served = executing = queued = 0."
            ),
            expert="Idle. Same 68 arrivals to a dynamic-batched and a batch-1 copy. All zero.",
        ),
        [],
    )
    at(
        5_000, "load", "The model loads with a batch limit of 8 and a 2 ms delay",
        L(
            novice=(
                "The server reads a folder called the model repository. It "
                "holds the model's files and a short settings file. Two "
                "settings matter here. The first says the model can take up "
                "to 8 requests in one go; a group handled together is "
                "called a batch. The second says a request may be kept "
                "waiting for up to 2 milliseconds, two thousandths of a "
                "second, to give others time to turn up and share the "
                "batch. The server then loads the model onto the graphics "
                "processor, where it stays, ready. In this twin one run of "
                "the model costs 2 milliseconds however many requests are "
                "in it, plus half a millisecond for each request. Those "
                "two figures are made up for illustration, but the shape "
                "is real: most of the cost is paid once per run."
            ),
            plain=(
                "Triton loads the model from its model repository and "
                "reads its configuration: a maximum batch size of 8, and "
                "dynamic batching with a maximum queue delay of 2,000 "
                "microseconds (2 ms). One instance of the model is created "
                "on the GPU. In this twin an execution costs 2 ms plus "
                "0.5 ms per request in the batch, so one request takes "
                "2.5 ms and eight together take 6 ms. The timings are "
                "illustrative. No request has arrived."
            ),
            standard=(
                "Triton loads the model from the model repository and "
                "reads config.pbtxt: max_batch_size 8, and a "
                "dynamic_batching block with max_queue_delay_microseconds "
                "2000. That delay is the longest the batcher may hold a "
                "request back to wait for others; Triton's default is 0. "
                "One model instance is created on the GPU. The twin's cost "
                "model is illustrative: an execution takes 2 ms plus "
                "0.5 ms per request, so a batch of one takes 2.5 ms (a "
                "ceiling of 400 requests a second) and a batch of eight "
                "takes 6 ms (1,333 a second). The fixed part of each "
                "execution is what batching shares out."
            ),
            technical=(
                "Model load. config.pbtxt: max_batch_size 8, "
                "dynamic_batching { max_queue_delay_microseconds: 2000 }, "
                "instance_group count 1 KIND_GPU. Illustrative cost model "
                "exec(b) = 2,000 + 500 b microseconds: 400 req/s at b = 1, "
                "1,000 at b = 4, 1,333.3 at b = 8. No queue policy is set, "
                "so there is no timeout and no queue limit (Triton "
                "defaults)."
            ),
            expert="Load: max_batch_size 8, delay 2,000 us, 1 instance. exec(b) = 2,000 + 500 b us (illustrative).",
        ),
        ["model-repo", "instance", "single-instance", "gpu"],
    )
    at(
        10_500, "lone", "A lone request is held for companions that never come",
        L(
            novice=(
                "The first request arrives, and nothing else is on its "
                "way. In the bottom lane the model starts on it "
                "immediately. In the top lane the request is put in a "
                "queue and held. The batcher, the part that decides when a "
                "group leaves for the graphics processor, does not know "
                "that no one else is coming. Its instructions say to wait "
                "up to 2 milliseconds for company, so it waits, while the "
                "graphics processor sits free. This is the price of the "
                "whole idea, and it is paid whenever traffic is light: a "
                "request waits for companions who never turn up. The "
                "playback stays on this step the longest for that reason. "
                "Half a millisecond in, the top lane has one request "
                "waiting and nothing running."
            ),
            plain=(
                "The first of four widely spaced requests arrives. The "
                "unbatched copy starts executing it at once. The batched "
                "copy puts it in the queue and holds it, because a batch "
                "of 8 cannot be formed and the 2 ms delay has not run "
                "out. The model instance is idle while it waits. Half a "
                "millisecond after arrival: batched has 1 queued and 0 "
                "executing; unbatched has 1 executing. This hold is the "
                "honest cost of the delay, and it is the longest stage in "
                "the playback."
            ),
            standard=(
                "The first lone request arrives at 10 ms. With batching "
                "off, it goes straight to the model instance. With the "
                "dynamic batcher, it joins the scheduler queue and stays "
                "there: the batcher cannot form a maximum-size batch, and "
                "its rule is to delay sending as long as no request is "
                "held longer than the configured 2 ms. So it holds one "
                "request for companions while the instance sits free. Half "
                "a millisecond in, the batched copy has 1 queued and "
                "nothing executing, and the unbatched copy is already "
                "half a millisecond into the work. At low load the delay "
                "is pure cost. That is the stage the playback dwells on."
            ),
            technical=(
                "t = 10.5 ms. Request 0 arrived at 10.0 ms. Dynamic: "
                "queued 1, executing 0, instance idle; the batcher holds "
                "until oldest-arrival + 2,000 us = 12.0 ms since no "
                "max-size batch can form. Batch-1 baseline: dispatched at "
                "10.0 ms, 0.5 ms into a 2.5 ms execution. The hold is "
                "bounded by the delay and is not recovered. Max "
                "cycleCost."
            ),
            expert="t = 10.5 ms. Dynamic: 1 held, instance idle. Baseline: executing. The hold is the cost.",
        ),
        ["clients", "frontend", "queue", "batcher", "single-instance", "gpu"],
        cost=6,
    )
    at(
        12_500, "lone", "Unbatched has answered in 2.5 ms; the batched copy has just started",
        L(
            novice=(
                "Two and a half milliseconds after the request arrived, "
                "the bottom lane has finished and sent the answer back. "
                "The top lane is only now getting going. The batcher "
                "waited the full 2 milliseconds, nobody else came, and so "
                "it sent a batch of one. That batch has been running for "
                "half a millisecond and has 2 more to go. The top lane "
                "will answer 4.5 milliseconds after the request arrived: "
                "2 of waiting plus 2.5 of running. The wait did stop when "
                "it was supposed to. The counter for requests held longer "
                "than the limit still reads zero."
            ),
            plain=(
                "At 12.5 ms the unbatched copy has answered: 2.5 ms from "
                "arrival. The batched copy held the request for exactly "
                "2 ms, then sent it as a batch of one at 12.0 ms, and that "
                "execution is half a millisecond in. It will answer at "
                "14.5 ms, a latency of 4.5 ms: 2 ms of queue wait plus "
                "2.5 ms of execution. The hold ended exactly at the "
                "configured delay, so the held-past-the-delay counter is "
                "0."
            ),
            standard=(
                "At 12.5 ms the unbatched copy has returned its answer, "
                "2.5 ms after the request arrived. The batcher's delay "
                "ran out at 12.0 ms with one request in the queue, so it "
                "sent the batch as it was, which is what Triton's "
                "documentation says it does: a batch of one, now half a "
                "millisecond into a 2.5 ms execution. Its latency will be "
                "4.5 ms, and the sum is exact: queue wait 2.0 ms plus "
                "execution 2.5 ms. The longest batcher hold so far is "
                "2,000 microseconds, equal to the configured delay and "
                "not over it."
            ),
            technical=(
                "t = 12.5 ms. Baseline: served 1, latency 2,500 us. "
                "Dynamic: delay expired at 12.0 ms, batch of 1 "
                "dispatched, completes 14.5 ms; latency 4,500 = wait "
                "2,000 + exec(1) 2,500. maxBatcherHoldUs = 2,000 = "
                "max_queue_delay_microseconds; maxQueueDelayExceeded = 0."
            ),
            expert="t = 12.5 ms. Baseline answered (2.5 ms). Dynamic: batch of 1 sent at delay expiry; 4.5 ms.",
        ),
        ["batcher", "instance", "gpu", "single-instance", "clients"],
    )
    at(
        80_000, "lone", "Four lone requests: 4.5 ms each batched, 2.5 ms each unbatched",
        L(
            novice=(
                "Three more requests have come and gone, each one arriving "
                "20 milliseconds after the last, long after the previous "
                "one was finished. The same thing happened every time. "
                "The bottom lane answered in 2.5 milliseconds. The top "
                "lane held each request for 2 milliseconds, found nobody "
                "to pair it with, and answered in 4.5. The graphics "
                "processor did the same amount of work in both lanes, 10 "
                "milliseconds in total, so the waiting bought nothing at "
                "all. When requests are rare, the patient setting is "
                "simply slower. Everything is accounted for: 4 arrived, 4 "
                "answered, none lost, in both lanes."
            ),
            plain=(
                "All four lone requests are answered. Each took 2.5 ms "
                "unbatched and 4.5 ms batched: the batcher held every one "
                "for the full 2 ms and then ran a batch of one. GPU time "
                "is 10 ms in both copies, four executions of 2.5 ms, so "
                "the delay saved nothing here and cost 2 ms per request. "
                "Ledger for both: 4 arrived, 4 served, 0 queued, 0 "
                "dropped."
            ),
            standard=(
                "By 80 ms the four lone requests are done. They were 20 ms "
                "apart, so no two were ever in the queue together. "
                "Unbatched, each took 2.5 ms. Batched, each took 4.5 ms: "
                "a 2 ms hold, then a batch of one. Both copies ran four "
                "executions and used 10 ms of GPU time, so at this load "
                "the delay bought no efficiency and added 80% to latency. "
                "A lone request is slower batched than unbatched, by "
                "exactly the configured delay. Both ledgers balance: 4 "
                "arrived, 4 served, nothing queued, nothing dropped."
            ),
            technical=(
                "t = 80 ms. Lone segment complete: 4 arrivals at 20 ms "
                "spacing. Dynamic: 4 batches of 1, latency 4,500 us each, "
                "gpuBusyUs 10,000. Baseline: latency 2,500 us each, "
                "10,000 us busy. Delay cost 2,000 us per request, zero "
                "GPU saving. With the default delay of 0 the dynamic "
                "batcher would match the baseline here."
            ),
            expert="Lone x4: 4.5 ms dynamic, 2.5 ms baseline, GPU time equal. The delay is pure cost.",
        ),
        ["clients", "metrics"],
    )
    at(
        102_000, "stream", "Three requests inside one delay window leave as one batch",
        L(
            novice=(
                "Now requests start arriving quickly, one every "
                "millisecond. The first one waits in the top lane, as "
                "before. This time a second arrives one millisecond "
                "later, and a third just as the 2 milliseconds are up. "
                "The batcher sends all three to the graphics processor as "
                "one batch. Together they take 3.5 milliseconds. Run one "
                "at a time they would take 2.5 each, 7.5 in all. The "
                "first request waited 2 milliseconds so the other two "
                "could ride with it, and the three of them will be "
                "finished sooner than the third would have been on its "
                "own in the bottom lane. That is the idea of this twin. "
                "In the bottom lane, one of the three is running and two "
                "are already waiting behind it."
            ),
            plain=(
                "A stream begins at 100 ms: one request every millisecond. "
                "The batcher holds the first for 2 ms, and by then two "
                "more have arrived, so at 102 ms it sends a batch of "
                "three. One execution of 3.5 ms replaces three of 2.5 ms "
                "(7.5 ms). The first request waited the full delay, the "
                "second 1 ms, the third not at all. The unbatched copy has "
                "one of the three executing and two queued, and it is "
                "already falling behind: it can serve 400 a second and "
                "1,000 a second are arriving."
            ),
            standard=(
                "At 100 ms a stream starts: one request per millisecond, "
                "1,000 a second, which is more than the 400 a second one "
                "instance can serve one at a time. The batcher holds the "
                "first arrival for the configured 2 ms. Two more arrive "
                "inside that window, and at 102 ms all three leave as one "
                "batch. The first waited 2 ms, the second 1 ms, the third "
                "0. One execution of 3.5 ms does what three separate "
                "executions would have needed 7.5 ms for, because the "
                "2 ms fixed cost is paid once. The requests waited a "
                "little so that they could ride together. Unbatched, the "
                "same three are one executing and two queued."
            ),
            technical=(
                "t = 102 ms. Stream: arrivals at 100, 101, 102 ms (1,000 "
                "req/s against a batch-1 ceiling of 400). Delay for the "
                "oldest expires at 102.0 ms; batch of 3 dispatched, "
                "exec(3) = 3,500 us against 3 x exec(1) = 7,500 us. "
                "Holds 2,000 / 1,000 / 0 us. Dynamic: served 4, executing "
                "3, queued 0. Baseline: served 4, executing 1, queued 2."
            ),
            expert="t = 102 ms. First stream batch: 3 requests, one 3.5 ms execution, holds 2/1/0 ms.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "single-queue", "single-instance"],
    )
    at(
        125_000, "stream", "Batches of four keep pace with 1,000 requests a second",
        L(
            novice=(
                "The stream continues, and the top lane has found its "
                "rhythm. While the graphics processor is busy with one "
                "batch, four more requests arrive and wait. The moment it "
                "is free, those four go in together, and that run takes 4 "
                "milliseconds, during which another four arrive. Nobody "
                "is holding anything back on purpose any more: the "
                "requests wait only because the processor is busy, and "
                "the batches form by themselves. Thirty requests have "
                "arrived so far. The top lane has answered 26 and is "
                "working on the other 4. The bottom lane has answered 14, "
                "is working on 1, and has 15 waiting in a line that grows "
                "by three every five milliseconds."
            ),
            plain=(
                "The batched copy has settled into batches of four: each "
                "takes 4 ms, and four requests arrive in 4 ms, so it "
                "keeps pace with the stream. Requests now wait because "
                "the instance is busy, not because the batcher is holding "
                "them. Of 30 arrived, batched has 26 served and 4 "
                "executing. Unbatched has 14 served, 1 executing and 15 "
                "queued, and its queue is growing. The longest queue wait "
                "in the batched copy is 3 ms, which is more than the "
                "2 ms delay."
            ),
            standard=(
                "By 125 ms the batched copy runs in steady state. Each "
                "time the instance finishes, the oldest queued request "
                "has already waited longer than the delay, so the batcher "
                "sends what is there at once: four requests, 4 ms, "
                "during which four more arrive. Batch size has found the "
                "arrival rate by itself, 1,000 a second at a batch of "
                "four. Note what the delay does and does not bound. The "
                "longest queue wait is now 3 ms, above the 2 ms setting, "
                "because requests were waiting for a busy instance. The "
                "longest time the batcher itself held a request with the "
                "instance free is still 2 ms. Unbatched: 14 served, 15 "
                "queued and rising."
            ),
            technical=(
                "t = 125 ms. Dynamic steady state: batch 4 every 4,000 "
                "us = 1,000 req/s, matching arrivals. Dispatch reason is "
                "instance-free, not delay expiry. arrived 30 = served 26 "
                "+ executing 4 + queued 0. maxQueueWaitUs 3,000 > "
                "max_queue_delay 2,000; maxBatcherHoldUs 2,000; "
                "maxQueueDelayExceeded 0. Baseline: served 14, executing "
                "1, queued 15, queue growing at 600 req/s."
            ),
            expert="t = 125 ms. Dynamic at batch 4, 1,000 req/s, queue wait 3 ms > delay. Baseline queue 15 and growing.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "single-queue", "single-instance"],
    )
    at(
        152_000, "stream", "The stream is answered: 7 ms at worst, while 27 still wait unbatched",
        L(
            novice=(
                "The stream of 48 requests ended five milliseconds ago, "
                "and the top lane has just answered the last of them. The "
                "slowest request in that lane took 7 milliseconds from "
                "arriving to being answered. It needed 13 runs of the "
                "model for 48 requests, and 50 milliseconds of the "
                "graphics processor's time. The bottom lane is nowhere "
                "near done. It has answered 20 of the 48, is working on "
                "one, and has 27 standing in line. Each of those will "
                "wait for every request ahead of it. Nothing has been "
                "lost in either lane; the bottom lane's requests are "
                "simply late, and getting later."
            ),
            plain=(
                "At 152 ms the batched copy has answered all 48 stream "
                "requests in 13 executions, using 50 ms of GPU time, with "
                "a worst latency of 7 ms. Its throughput over the stream "
                "is 923 requests a second. The unbatched copy has "
                "answered 20 of the 48, with 1 executing and 27 queued. "
                "Both ledgers still balance, and neither has dropped a "
                "request: Triton's default queue has no size limit and no "
                "timeout."
            ),
            standard=(
                "At 152 ms the batched copy finishes the stream: 48 "
                "requests in 13 executions (two of three, ten of four, "
                "one of two), 50 ms of GPU time, worst latency 7 ms, 923 "
                "requests a second from first arrival to last answer. "
                "The unbatched copy has served 20 of the 48 and has 27 in "
                "its queue. It has not failed and it has not dropped "
                "anything; with Triton's default queue policy there is no "
                "queue limit and no timeout, so an overloaded model gets "
                "slower instead of refusing work. The ledger holds in "
                "both copies: 52 arrived equals served plus executing "
                "plus queued."
            ),
            technical=(
                "t = 152 ms. Dynamic: stream complete, 13 batches (3, 3, "
                "4 x 10, 2), 50,000 us busy, max latency 7,000 us, "
                "923.1 req/s over the segment. Baseline: 52 arrived = 24 "
                "served + 1 executing + 27 queued; ceiling 400 req/s. No "
                "ModelQueuePolicy set: max_queue_size 0, "
                "default_timeout_microseconds 0, so no rejections."
            ),
            expert="t = 152 ms. Dynamic: 48 in 13 batches, 7 ms max, 923 req/s. Baseline: 27 queued.",
        ),
        ["instance", "gpu", "metrics", "single-queue", "single-instance"],
    )
    at(
        220_000, "backlog", "The unbatched backlog clears: 73 ms for the last request",
        L(
            novice=(
                "Seventy milliseconds after the stream stopped, the "
                "bottom lane finally answers its last request. That "
                "request arrived at 147 milliseconds and was answered at "
                "220, a wait of 73 milliseconds for 2.5 milliseconds of "
                "work, because 47 others were ahead of it and each took "
                "its own full turn. The top lane's worst case for the "
                "same 48 requests was 7 milliseconds. The bottom lane "
                "used 120 milliseconds of the graphics processor for the "
                "stream; the top lane used 50. The top lane's processor "
                "has been free for 68 milliseconds, which is time another "
                "model could have used."
            ),
            plain=(
                "At 220 ms the unbatched copy clears its backlog. The "
                "last stream request waited 70.5 ms in the queue and took "
                "73 ms in all, against 7 ms at worst for the batched "
                "copy. Unbatched throughput over the stream was 400 "
                "requests a second, the ceiling for one request per "
                "execution; batched was 923. GPU time for the 48 "
                "requests: 120 ms unbatched, 50 ms batched."
            ),
            standard=(
                "The unbatched copy finishes the stream at 220 ms, 68 ms "
                "after the batched one. Its last request waited 70.5 ms "
                "behind 47 others and had a latency of 73 ms, more than "
                "ten times the batched copy's worst of 7 ms. Its "
                "throughput was 400 requests a second, exactly the "
                "ceiling at one request per 2.5 ms execution. Batching "
                "served the same 48 at 923 a second with 50 ms of GPU "
                "time in place of 120 ms. The GPU twin in this repo "
                "explains where that saving comes from: one larger "
                "execution spends more of its time computing and less "
                "re-reading weights and paying fixed overhead."
            ),
            technical=(
                "t = 220 ms. Baseline stream complete: last request "
                "arrived 147 ms, dispatched 217.5 ms, done 220 ms; max "
                "latency 73,000 us, max queue wait 70,500 us, 400.0 "
                "req/s, 120,000 us busy for the segment. Dynamic for the "
                "same segment: 7,000 us, 923.1 req/s, 50,000 us."
            ),
            expert="Baseline clears at 220 ms: 73 ms max, 400 req/s, 120 ms GPU. Dynamic: 7 ms, 923 req/s, 50 ms.",
        ),
        ["single-queue", "single-instance", "gpu", "metrics"],
    )
    at(
        300_000, "burst", "Sixteen at once: a full batch of eight leaves with no wait",
        L(
            novice=(
                "Sixteen requests arrive in the same instant. In the top "
                "lane the batcher has more than enough for a full batch "
                "of 8, the most the model accepts, so it does not wait at "
                "all. Eight go to the graphics processor immediately. The "
                "delay setting only applies when a batch is short of "
                "full; a full one never waits. The other eight stay in "
                "the queue, because the processor is now busy with the "
                "first eight. In the bottom lane one request is running "
                "and fifteen are queued behind it."
            ),
            plain=(
                "A burst of 16 requests arrives at 300 ms. The batcher "
                "can form a maximum-size batch straight away, so it sends "
                "8 immediately with no hold. The other 8 queue behind "
                "them because the single instance is busy. Batched: 8 "
                "executing, 8 queued. Unbatched: 1 executing, 15 queued."
            ),
            standard=(
                "At 300 ms sixteen requests arrive together. A "
                "maximum-size batch can be formed, and Triton sends such "
                "a batch immediately: the queue delay applies only when "
                "one cannot be made. Eight requests are dispatched with "
                "zero hold. The remaining eight wait in the queue, since "
                "the one instance is occupied for the next 6 ms. A "
                "second model instance would take them now, at the cost "
                "of more GPU memory; this twin keeps one. Unbatched, one "
                "request executes and fifteen wait."
            ),
            technical=(
                "t = 300 ms. Burst of 16. Dynamic: queue >= "
                "max_batch_size, so batch of 8 dispatched at arrival, "
                "hold 0, exec(8) = 6,000 us; 8 queued behind a busy "
                "instance (instance_group count 1). Baseline: executing "
                "1, queued 15."
            ),
            expert="Burst of 16. Dynamic: 8 dispatched at once (full), 8 queued. Baseline: 1 + 15.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "single-queue", "single-instance"],
    )
    at(
        306_000, "burst", "The second eight waited 6 ms for the GPU, not for the batcher",
        L(
            novice=(
                "Six milliseconds later the first eight are answered and "
                "the second eight go in. Those eight waited 6 "
                "milliseconds in the queue, three times the 2-millisecond "
                "setting. That is not the setting being broken. The "
                "setting limits how long the batcher may hold a request "
                "back on purpose while the processor is free. It says "
                "nothing about how long a request waits because the "
                "processor is busy. The counter for requests held past "
                "the limit still reads zero, and the longest deliberate "
                "hold is still 2 milliseconds. Anyone who needs a promise "
                "about total waiting time has to add a second processor "
                "copy of the model or set a separate time limit on the "
                "queue."
            ),
            plain=(
                "At 306 ms the first batch of 8 is answered and the "
                "second is dispatched. Those 8 waited 6 ms in the queue, "
                "three times the configured delay, because the instance "
                "was busy. The delay limits only the batcher's own hold, "
                "which for these requests was 0. Longest queue wait: "
                "6 ms. Longest batcher hold: 2 ms. Held past the delay: "
                "0. Unbatched has answered 2 of the 16."
            ),
            standard=(
                "At 306 ms the instance frees and the second eight leave "
                "at once. They spent 6 ms in the queue, three times "
                "max_queue_delay_microseconds, and the hero counter still "
                "reads 0. The two facts do not conflict. Triton's "
                "configuration defines the delay as the most a request "
                "is delayed in the scheduling queue to wait for "
                "additional requests for batching. Time spent waiting "
                "for a busy instance is a separate thing, and nothing "
                "bounds it by default. Bounding it takes more model "
                "instances, or a queue policy with a timeout, which "
                "rejects late requests. The documentation does not "
                "spell the case out; the scheduler's source code does: "
                "it compares the delay with the time since the oldest "
                "queued request arrived, and forms a batch only when an "
                "instance can take one."
            ),
            technical=(
                "t = 306 ms. Second batch of 8 dispatched on "
                "instance-free. queue wait 6,000 us > delay 2,000 us; "
                "hold (queued with the instance free) 0. maxQueueWaitUs "
                "6,000, maxBatcherHoldUs 2,000, maxQueueDelayExceeded 0. "
                "Total queue time is bounded only by instance count or "
                "ModelQueuePolicy (default_timeout_microseconds, "
                "timeout_action REJECT by default)."
            ),
            expert="t = 306 ms. Second 8: queue wait 6 ms, batcher hold 0. The delay bounds the hold only.",
        ),
        ["queue", "batcher", "instance", "gpu", "metrics", "single-queue", "single-instance"],
    )
    at(
        312_000, "drain", "Batched copy finished; the unbatched one has 11 still queued",
        L(
            novice=(
                "The top lane is done. All sixteen requests from the "
                "burst were answered within 12 milliseconds, in two runs "
                "of the model. The bottom lane has answered four of them, "
                "is working on a fifth, and has eleven still waiting "
                "their turn. It will need 28 more milliseconds. Across "
                "everything sent so far, the top lane has answered all 68 "
                "requests; the bottom lane has answered 56."
            ),
            plain=(
                "At 312 ms the batched copy has answered the whole burst: "
                "two executions of 6 ms, worst latency 12 ms. The "
                "unbatched copy has answered 4 of the 16, with 1 "
                "executing and 11 queued. Totals so far: batched 68 "
                "served of 68; unbatched 56 served, 12 outstanding."
            ),
            standard=(
                "At 312 ms the batched copy has nothing left to do. The "
                "burst cost it two executions and 12 ms of GPU time, and "
                "the last eight requests saw 12 ms of latency: 6 ms "
                "queued behind the first batch and 6 ms executing. The "
                "unbatched copy is a quarter of the way through the same "
                "burst, with 11 queued. It will take 40 ms of GPU time "
                "for these sixteen requests, and its last one will see "
                "40 ms."
            ),
            technical=(
                "t = 312 ms. Dynamic: 68 = 68 served; burst in 2 batches "
                "of 8, 12,000 us busy, max latency 12,000 us (6,000 "
                "queue + 6,000 exec). Baseline: 68 = 56 served + 1 "
                "executing + 11 queued; burst needs 16 x 2,500 = 40,000 "
                "us."
            ),
            expert="t = 312 ms. Dynamic done (burst: 2 batches, 12 ms max). Baseline: 11 queued.",
        ),
        ["metrics", "gpu", "single-queue", "single-instance"],
    )
    at(
        340_000, "done", "Ledgers closed: 68 in, 68 answered, 0 dropped, 0 held past the delay",
        L(
            novice=(
                "Both lanes are finished, and the books balance. Each "
                "received 68 requests and answered 68; none was lost. In "
                "the top lane no request was ever held on purpose for "
                "more than the 2 milliseconds allowed. The top lane ran "
                "the model 19 times and kept the graphics processor busy "
                "for 72 milliseconds. The bottom lane ran it 68 times and "
                "needed 170. Under the heavy stream the top lane's "
                "slowest answer took 7 milliseconds against 73. The "
                "price was at the quiet start, where every lone request "
                "took 4.5 milliseconds in the top lane and 2.5 in the "
                "bottom. Waiting to share a ride is a good bargain on a "
                "busy road and a bad one on an empty road. All the "
                "timings here are made up to show the shape; a real "
                "model has to be measured."
            ),
            plain=(
                "Both ledgers close: 68 arrived, 68 served, 0 dropped, in "
                "each copy, and no request was held by the batcher past "
                "the 2 ms delay. Batched: 19 executions, 72 ms of GPU "
                "time, 923 requests a second on the stream, worst "
                "latency 12 ms. Unbatched: 68 executions, 170 ms, 400 a "
                "second, worst latency 73 ms. The cost: a lone request "
                "took 4.5 ms batched against 2.5 ms unbatched. Timings "
                "are illustrative."
            ),
            standard=(
                "The ledgers close at 340 ms. In both copies 68 requests "
                "arrived and 68 were answered; none was dropped, and "
                "none was held by the batcher beyond the configured "
                "delay. The batched copy needed 19 executions and 72 ms "
                "of GPU time where the unbatched copy needed 68 "
                "executions and 170 ms. On the stream it served 923 "
                "requests a second against 400, with a worst latency of "
                "7 ms against 73 ms. The honest cost sits at the other "
                "end of the load range: each lone request took 4.5 ms "
                "batched and 2.5 ms unbatched. Run again with Triton's "
                "default delay of 0, the same arrivals need 20 "
                "executions and 74 ms, and the lone requests take 2.5 ms; "
                "in this sequence nearly all of the gain is the "
                "batching, and the 2 ms delay bought one execution. "
                "Every timing is illustrative."
            ),
            technical=(
                "Closed at 340 ms. Dynamic (delay 2,000 us): 68 served, "
                "19 batches, 72,000 us busy, stream 923.1 req/s, max "
                "latency 12,000 us, lone 4,500 us. Baseline: 68 "
                "executions, 170,000 us, 400.0 req/s, max 73,000 us, "
                "lone 2,500 us. Dynamic with delay 0: 20 batches, "
                "74,000 us, lone 2,500 us, stream and burst identical. "
                "requestsDropped = 0, maxQueueDelayExceeded = 0 "
                "throughout. Illustrative timings."
            ),
            expert="68 = 68, 0 dropped, 0 over-held. 19 batches / 72 ms vs 68 / 170 ms. Lone: 4.5 vs 2.5 ms.",
        ),
        ["clients", "metrics"],
    )
    return states


# --- a learner's scenario (future_enhancements/27) ---------------------------
#
# Everything above plays one fixed configuration. The functions below run the
# same scheduler on a configuration and an arrival sequence the reader chose
# (``models.Scenario``), and read the result at one instant per phase. The
# prose is keyed to the phase, never to a number: every count the reader sees
# is a field of the step, so the words stay true whatever was configured.
# ``simulate()`` and its trace are untouched.

from .models import RunState, RunSummary, Scenario  # noqa: E402

#: How long after the stream's last arrival the burst is sent, and when the
#: step between them is read. With the default scenario these give the happy
#: path's own instants (300 ms and 220 ms).
BURST_GAP_US = 152_000
BACKLOG_GAP_US = 72_000


def scenario_arrivals(sc: Scenario) -> list[int]:
    """Arrival time of every request in the scenario, in order: the lone
    requests, the stream, then the burst."""
    lone = [LONE_START_US + i * LONE_SPACING_US for i in range(sc.lone_requests)]
    stream = [
        STREAM_START_US + i * sc.stream_spacing_us
        for i in range(sc.stream_requests)
    ]
    return lone + stream + [scenario_burst_at(sc)] * sc.burst_requests


def scenario_stream_end(sc: Scenario) -> int:
    return STREAM_START_US + sc.stream_requests * sc.stream_spacing_us


def scenario_burst_at(sc: Scenario) -> int:
    return scenario_stream_end(sc) + BURST_GAP_US


def scenario_runs(sc: Scenario) -> tuple[Schedule, Schedule]:
    """The configured model and the same model with batching off, behind the
    same queue limit and sent the same arrivals."""
    times = scenario_arrivals(sc)
    return (
        run_schedule(times, sc.max_batch_size, sc.max_queue_delay_us, sc.max_queue_size),
        run_schedule(times, 1, 0, sc.max_queue_size),
    )


def _end(s: Schedule) -> int:
    return max((b.complete_us for b in s.batches), default=0)


def _part_latency(s: Schedule, ids: range) -> int:
    return max(
        (r.latency_us for r in s.requests if r.id in ids and not r.dropped),
        default=0,
    )


def scenario_summary(sc: Scenario) -> RunSummary:
    """The configured run's totals, from the per-request records."""
    dyn, one = scenario_runs(sc)
    lone = range(0, sc.lone_requests)
    stream = range(sc.lone_requests, sc.lone_requests + sc.stream_requests)
    burst = range(stream.stop, stream.stop + sc.burst_requests)
    answered = [r for r in dyn.requests if r.id in stream and not r.dropped]
    throughput = 0.0
    if answered:
        span = max(r.complete_us for r in answered) - STREAM_START_US
        throughput = round(len(answered) * 1_000_000 / span, 1)
    return RunSummary(
        arrived=len(dyn.requests),
        served=sum(1 for r in dyn.requests if not r.dropped),
        rejected=sum(1 for r in dyn.requests if r.dropped),
        executions=len(dyn.batches),
        gpu_busy_us=sum(b.complete_us - b.dispatch_us for b in dyn.batches),
        lone_latency_us=_part_latency(dyn, lone),
        stream_max_latency_us=_part_latency(dyn, stream),
        burst_max_latency_us=_part_latency(dyn, burst),
        max_latency_us=_part_latency(dyn, range(len(dyn.requests))),
        max_batcher_hold_us=max(
            (r.hold_us for r in dyn.requests if not r.dropped), default=0
        ),
        held_past_delay=held_past_delay(dyn, dyn.delay_us),
        stream_arrival_per_s=(
            round(1_000_000 / sc.stream_spacing_us, 1) if sc.stream_requests else 0.0
        ),
        stream_throughput_per_s=throughput,
        end_us=_end(dyn),
    )


def scenario_settings(sc: Scenario) -> ModelSettings:
    return ModelSettings(
        max_batch_size=sc.max_batch_size,
        max_queue_delay_us=sc.max_queue_delay_us,
        instance_count=INSTANCE_COUNT,
        exec_base_us=EXEC_BASE_US,
        exec_per_item_us=EXEC_PER_ITEM_US,
        lone_requests=sc.lone_requests,
        stream_requests=sc.stream_requests,
        stream_spacing_us=sc.stream_spacing_us,
        burst_requests=sc.burst_requests,
        total_requests=sc.lone_requests + sc.stream_requests + sc.burst_requests,
    )


def scenario_config_text(sc: Scenario) -> str:
    """The model configuration the scenario describes, as Triton reads it."""
    lines = ['name: "classifier"', f"max_batch_size: {sc.max_batch_size}"]
    lines.append("instance_group [ { count: 1, kind: KIND_GPU } ]")
    if sc.max_batch_size > 1:
        lines.append("dynamic_batching {")
        lines.append(f"  max_queue_delay_microseconds: {sc.max_queue_delay_us}")
        if sc.max_queue_size:
            lines.append("  default_queue_policy {")
            lines.append(f"    max_queue_size: {sc.max_queue_size}")
            lines.append("  }")
        lines.append("}")
    return "\n".join(lines)


# One label and one description per phase. No numbers: the counters carry them.
_RUN_STEPS: dict[str, tuple[str, str, list[str]]] = {
    "idle": (
        "Server up, nothing sent",
        L(
            standard=(
                "The server is running and idle. Your configuration will be "
                "run in the top lane and the same model with batching off in "
                "the dashed lane below, both sent the same requests at the "
                "same instants. Every counter starts at zero."
            ),
            novice=(
                "Nothing has happened yet. The server is waiting for "
                "requests. The top lane will use the settings you chose, "
                "and the dashed lane underneath will handle requests "
                "strictly one at a time. Both lanes are sent exactly the "
                "same requests at exactly the same moments, so any "
                "difference between their counters comes from your "
                "settings. Every counter starts at zero."
            ),
            expert="Idle. Your configuration above, batch-1 baseline below, identical arrivals.",
        ),
        ["clients", "frontend"],
    ),
    "load": (
        "The model loads with your configuration",
        L(
            standard=(
                "The model is loaded from the repository with the batch "
                "limit, the queue delay and the queue limit you set. Open "
                "the model configuration under the map to read it as "
                "Triton would. Nothing has been sent."
            ),
            novice=(
                "The server reads the model and its settings file. That "
                "file holds your choices: how many requests may share one "
                "run of the model, how long a request may be held back to "
                "wait for others, and how many requests may wait in line "
                "at once. You can read the file under the map. No request "
                "has been sent yet."
            ),
            expert="Model loaded with your max_batch_size, delay and queue policy. No traffic.",
        ),
        ["model-repo", "instance", "single-instance"],
    ),
    "lone": (
        "The lone requests have been answered",
        L(
            standard=(
                "The requests that arrived far apart are answered in both "
                "lanes. Compare the slowest answer so far in the two "
                "columns: a lone request has nobody to share an execution "
                "with, so any time the batcher held it was pure cost. The "
                "longest batcher hold shows how much that was."
            ),
            novice=(
                "A few requests arrived one at a time, with long gaps "
                "between them, and both lanes have answered them. Look at "
                "the row for the slowest answer so far. If the top lane is "
                "slower, that is the batcher at work: it held each request "
                "back in case others turned up to share the run, and none "
                "did. On a quiet road, waiting for company only costs time."
            ),
            expert="Lone requests done. Batched latency minus baseline is the batcher's hold.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", *SINGLE_PATH],
    ),
    "stream": (
        "The stream is arriving",
        L(
            standard=(
                "Requests are arriving at a steady rate. Read the queued "
                "row in both columns. A lane whose queue keeps growing is "
                "being sent more than it can serve, and every request "
                "behind it waits longer than the one before. The batch on "
                "the GPU shows how many requests are sharing the execution "
                "in progress."
            ),
            novice=(
                "Now requests come in steadily, one after another with no "
                "gaps. Watch the row that counts requests waiting in line. "
                "If that number keeps climbing in a lane, the lane cannot "
                "keep up, and each new request waits longer than the last. "
                "The telemetry also shows how many requests are sharing "
                "the run of the model that is on the graphics processor "
                "right now."
            ),
            expert="Mid-stream. A growing queue means arrivals exceed the ceiling at this batch size.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "metrics", *SINGLE_PATH],
    ),
    "backlog": (
        "After the stream: what is still queued",
        L(
            standard=(
                "The stream has stopped arriving. Whatever a lane still "
                "has queued is its backlog, and the slowest answer so far "
                "is the price of it. If a queue limit is set, requests "
                "that found the queue full were rejected at the door and "
                "are counted in the rejected row."
            ),
            novice=(
                "No more requests are arriving for the moment. Any lane "
                "that fell behind is still working through its line, and "
                "the slowest answer so far shows how long the unluckiest "
                "request had to wait. If you set a limit on the length of "
                "the line, requests that arrived when it was full were "
                "turned away at once, and the rejected row counts them."
            ),
            expert="Stream over. Remaining queue is backlog; rejections, if any, are a ledger row.",
        ),
        ["queue", "instance", "gpu", "metrics", *SINGLE_PATH],
    ),
    "burst": (
        "The burst arrives at one instant",
        L(
            standard=(
                "A group of requests arrives at the same instant. As many "
                "as the batch limit allows leave together at once, with no "
                "hold, and the rest wait for the instance. That wait is "
                "for the GPU, not for the batcher, and the queue delay "
                "does not bound it."
            ),
            novice=(
                "A crowd of requests arrives all at the same moment. The "
                "top lane sends off as many as your batch limit allows in "
                "one run, straight away. The others wait until that run "
                "has finished. They are waiting for the graphics processor "
                "to be free, which is a different thing from the batcher "
                "holding them on purpose, and the delay setting does not "
                "limit it."
            ),
            expert="Burst. A full batch leaves with no hold; the remainder waits on the instance.",
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "metrics", *SINGLE_PATH],
    ),
    "drain": (
        "Your configuration has finished",
        L(
            standard=(
                "The configured lane has answered or rejected everything "
                "it was sent. Compare executions started and GPU time "
                "used with the lane below, which may still be working: "
                "every request sharing an execution saved the fixed cost "
                "of running the model once more."
            ),
            novice=(
                "The top lane is finished: every request it was sent has "
                "been answered or turned away. The lane below may still be "
                "busy. Compare how many times each lane ran the model and "
                "how long the graphics processor was kept busy. Each time "
                "requests shared a run, the fixed cost of starting the "
                "model was paid once for all of them."
            ),
            expert="Configured lane closed. Executions and GPU time against the baseline are the gain.",
        ),
        ["metrics", *SINGLE_PATH, "gpu"],
    ),
    "done": (
        "Ledgers closed",
        L(
            standard=(
                "Both ledgers are closed. In each column, answered plus "
                "rejected equals arrived, so nothing is unaccounted for. "
                "The whole-sequence table gives the totals for your "
                "configuration, for the same batch limit with no delay, "
                "and for batching off. Every timing is illustrative."
            ),
            novice=(
                "Both lanes are finished. In each one, the requests that "
                "were answered and the requests that were turned away add "
                "up exactly to the requests that arrived, so none went "
                "missing. The table at the bottom compares your settings "
                "with two others: the same batch limit with no waiting, "
                "and one request at a time. All the timings are made up "
                "to show the shape of the trade."
            ),
            expert="Closed: answered + rejected = arrived in both lanes. Illustrative timings.",
        ),
        ["clients", "metrics"],
    ),
}


def _run_state(
    dyn: Schedule, one: Schedule, sc: Scenario, step: int, t: int, phase: str,
) -> RunState:
    label, description, active = _RUN_STEPS[phase]
    return RunState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        arrived=arrived_by(dyn, t),
        served=served_by(dyn, t),
        executing=executing_at(dyn, t),
        queued=queued_at(dyn, t),
        requests_dropped=unaccounted_at(dyn, t),
        max_queue_delay_exceeded=held_past_delay(dyn, dyn.delay_us, t),
        batches_run=batches_started_by(dyn, t),
        batch_on_gpu=current_batch_size(dyn, t),
        gpu_busy_us=gpu_busy_us_by(dyn, t),
        max_latency_us=max_latency_us_by(dyn, t),
        max_queue_wait_us=max_queue_wait_us_by(dyn, t),
        max_batcher_hold_us=max_hold_us_by(dyn, t),
        single_served=served_by(one, t),
        single_executing=executing_at(one, t),
        single_queued=queued_at(one, t),
        single_requests_dropped=unaccounted_at(one, t),
        single_gpu_busy_us=gpu_busy_us_by(one, t),
        single_max_latency_us=max_latency_us_by(one, t),
        queue_limit=sc.max_queue_size or None,
        elapsed_us=t,
        elapsed_ms=t / 1000,
        cycle_cost=1,
    )


def simulate_scenario(sc: Scenario) -> list[RunState]:
    """A learner's scenario, read once per phase. Pure and deterministic."""
    dyn, one = scenario_runs(sc)
    stream_end = scenario_stream_end(sc)
    burst_at = scenario_burst_at(sc)
    instants: list[tuple[int, str]] = [(0, "idle"), (5_000, "load")]
    if sc.lone_requests:
        instants.append((STREAM_START_US - 20_000, "lone"))
    if sc.stream_requests:
        instants.append((STREAM_START_US + (stream_end - STREAM_START_US) // 2, "stream"))
        instants.append((stream_end + BACKLOG_GAP_US, "backlog"))
    if sc.burst_requests:
        instants.append((burst_at, "burst"))
    last = instants[-1][0]
    drain = max(_end(dyn), last + 1_000)
    instants.append((drain, "drain"))
    instants.append((max(_end(dyn), _end(one), drain) + 10_000, "done"))
    return [
        _run_state(dyn, one, sc, i, t, phase)
        for i, (t, phase) in enumerate(instants)
    ]


def scenario_comparison(sc: Scenario) -> list[ComparisonRow]:
    """The same arrivals under three configurations: batching off, the
    reader's batch limit with no delay, and the reader's configuration."""
    lone = range(0, sc.lone_requests)
    stream = range(sc.lone_requests, sc.lone_requests + sc.stream_requests)
    burst = range(stream.stop, stream.stop + sc.burst_requests)
    times = scenario_arrivals(sc)

    def row(id: str, name: str, setting: str, s: Schedule) -> ComparisonRow:
        answered = [r for r in s.requests if r.id in stream and not r.dropped]
        throughput = 0.0
        if answered:
            span = max(r.complete_us for r in answered) - STREAM_START_US
            throughput = round(len(answered) * 1_000_000 / span, 1)
        return ComparisonRow(
            id=id,
            name=name,
            setting=setting,
            served=sum(1 for r in s.requests if not r.dropped),
            dropped=sum(1 for r in s.requests if r.dropped),
            executions=len(s.batches),
            gpu_busy_us=sum(b.complete_us - b.dispatch_us for b in s.batches),
            lone_latency_us=_part_latency(s, lone),
            stream_max_latency_us=_part_latency(s, stream),
            burst_max_latency_us=_part_latency(s, burst),
            stream_throughput_per_s=throughput,
            max_batcher_hold_us=max(
                (r.hold_us for r in s.requests if not r.dropped), default=0
            ),
            max_queue_wait_us=max(
                (r.queue_wait_us for r in s.requests if not r.dropped), default=0
            ),
        )

    limit = sc.max_queue_size
    return [
        row("single", "Batching off", "one request per execution",
            run_schedule(times, 1, 0, limit)),
        row("no-delay", "Your batch limit, no delay",
            "max_queue_delay_microseconds: 0",
            run_schedule(times, sc.max_batch_size, 0, limit)),
        row("dynamic", "Your configuration",
            f"max_queue_delay_microseconds: {sc.max_queue_delay_us}",
            run_schedule(times, sc.max_batch_size, sc.max_queue_delay_us, limit)),
    ]
