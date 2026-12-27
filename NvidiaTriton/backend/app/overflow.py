"""Failure scenario: arrivals exceed a bounded queue.

A second pure trace over the same request-path map as ``engine.simulate()``,
built with the engine's own scheduler (``run_schedule``) and read with the
engine's own ledger functions. Nothing in ``engine.py`` changes. Two things
differ from the happy path:

* the model carries a queue policy, ``max_queue_size`` 16, so a request that
  arrives to a full queue is rejected at once;
* the arrival sequence is one surge of 96 requests at 2,000 a second, more
  than one instance can serve even at a full batch of 8 (1,333.3 a second).

The happy path's first hero counter exists to be 0. Here it counts: every
rejected request is a row of the ledger, and
``arrived = served + executing + queued + requests_dropped`` holds on every
step in both copies of the model. The second hero counter still reads 0:
no admitted request is held by the batcher, with the instance free, for
longer than the configured delay.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no randomness.

What is sourced and what is not. From ``model_config.proto`` (read
2026-11-27, see VERIFICATION.md): ``ModelQueuePolicy.max_queue_size`` is
"the maximum queue size for holding requests", 0 means no maximum, and a
request that would exceed it is rejected immediately; the dynamic batcher's
``default_queue_policy`` is where it is set. The limit of 16, the surge,
every timing and the cost model are illustrative. The order of events at
one instant (completions, then arrivals, then the batcher's decision) is
the twin's reading, as on the happy path, and it decides which request is
the first to be refused. Applying the same limit to the copy with batching
off is this twin's comparison, not a Triton default.
"""

from __future__ import annotations

from .engine import (
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    INSTANCE_COUNT,
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    Schedule,
    arrived_by,
    batches_started_by,
    current_batch_size,
    dropped_by,
    executing_at,
    exec_us,
    gpu_busy_us_by,
    held_past_delay,
    max_hold_us_by,
    max_latency_us_by,
    max_queue_wait_us_by,
    queued_at,
    run_schedule,
    served_by,
    unaccounted_at,
)
from .leveling import L
from .models import ModelSettings, OverflowState, ScenarioInfo, SourceLink

SCENARIO_ID = "queue-overflows"
DEFAULT_ID = "dynamic-batching"

PHASE_ORDER = [
    "armed", "surge", "filling", "overflow", "shedding", "drain", "closed",
]

#: ``ModelQueuePolicy.max_queue_size``. Illustrative: two full batches.
QUEUE_LIMIT = 16

#: The surge: 96 requests, one every 500 microseconds (2,000 a second).
SURGE_COUNT = 96
SURGE_START_US = 10_000
SURGE_SPACING_US = 500

CONFIG_TEXT = """\
name: "classifier"
max_batch_size: 8
instance_group [ { count: 1, kind: KIND_GPU } ]
dynamic_batching {
  max_queue_delay_microseconds: 2000
  default_queue_policy {
    max_queue_size: 16
  }
}"""


def arrivals() -> list[int]:
    """Arrival time of every request in the surge, in microseconds."""
    return [SURGE_START_US + i * SURGE_SPACING_US for i in range(SURGE_COUNT)]


def dynamic_run(queue_limit: int = QUEUE_LIMIT) -> Schedule:
    """The configured model with a bounded queue. ``queue_limit=0`` is
    Triton's default (no maximum), which the tests use to show that the
    rejections are the limit's doing."""
    return run_schedule(arrivals(), MAX_BATCH_SIZE, MAX_QUEUE_DELAY_US, queue_limit)


def single_run(queue_limit: int = QUEUE_LIMIT) -> Schedule:
    """The same model with batching off, behind the same queue limit."""
    return run_schedule(arrivals(), 1, 0, queue_limit)


def worst_admitted_wait_us(queue_limit: int = QUEUE_LIMIT) -> int:
    """The longest an admitted request can wait in a full queue: for the
    execution in progress, then for every full batch ahead of its own."""
    batches_ahead = queue_limit // MAX_BATCH_SIZE
    return batches_ahead * exec_us(MAX_BATCH_SIZE)


SETTINGS = ModelSettings(
    max_batch_size=MAX_BATCH_SIZE,
    max_queue_delay_us=MAX_QUEUE_DELAY_US,
    instance_count=INSTANCE_COUNT,
    exec_base_us=EXEC_BASE_US,
    exec_per_item_us=EXEC_PER_ITEM_US,
    lone_requests=0,
    stream_requests=SURGE_COUNT,
    stream_spacing_us=SURGE_SPACING_US,
    burst_requests=0,
    total_requests=SURGE_COUNT,
)

_PROTO = SourceLink(
    label=(
        "Triton model_config.proto: ModelQueuePolicy (max_queue_size, "
        "timeout_action, default_timeout_microseconds)"
    ),
    url="https://github.com/triton-inference-server/common/blob/main/protobuf/model_config.proto",
)
_BATCHER = SourceLink(
    label="Triton documentation: batchers (dynamic batching, queue policy)",
    url="https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html",
)

DEFAULT = ScenarioInfo(
    id=DEFAULT_ID,
    name="Dynamic batching (the happy path)",
    summary=(
        "One fixed sequence of 68 requests served two ways, with Triton's "
        "default queue: no size limit and no timeout. Nothing is dropped."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="The queue overflows",
    summary=L(
        novice=(
            "The same model, with one new rule: at most 16 requests may "
            "wait in line. Then 96 requests arrive at 2,000 a second, "
            "faster than the model can answer them. When the line is full, "
            "a new request is turned away at the door with an error, at "
            "once. The counter that read zero on the happy path now counts "
            "every request that was turned away."
        ),
        standard=(
            "The model gets a queue policy, max_queue_size 16, and a surge "
            "of 96 requests at 2,000 a second, above the 1,333 a second "
            "one instance can serve at a full batch of 8. A request that "
            "arrives to a full queue is rejected immediately. The hero "
            "counter that exists to be 0 on the happy path counts here."
        ),
        expert=(
            "max_queue_size 16; 96 arrivals at 2,000/s against a 1,333/s "
            "ceiling. Full queue rejects at once; requestsDropped counts."
        ),
    ),
    what_fails=(
        "Arrivals exceed the bounded queue, so the server refuses work: 19 "
        "of 96 requests are rejected with dynamic batching, and 61 of 96 "
        "with batching off behind the same limit."
    ),
    what_holds=(
        "Every rejected request is counted, so arrived = answered + on the "
        "GPU + queued + rejected on every step. No admitted request is "
        "held by the batcher past the 2 ms delay, and none waits longer "
        "than 12 ms in the queue."
    ),
    basis=(
        "Documented: ModelQueuePolicy.max_queue_size, where 0 means no "
        "maximum and a request that would exceed the limit is rejected "
        "immediately (model_config.proto). This twin's reading: the limit "
        "of 16, the surge, every timing, the order of events at one "
        "instant, and putting the same limit on the copy with batching "
        "off. Nothing was run against a real Triton server."
    ),
    sources=[_PROTO, _BATCHER],
)

SCENARIOS = [DEFAULT, SCENARIO]

_TOP = ["clients", "frontend", "queue", "batcher", "instance", "gpu"]
_BOTTOM = ["single-queue", "single-instance"]


def simulate_overflow() -> list[OverflowState]:
    """Both copies of the model behind a queue of 16, read at seven instants."""
    dyn = dynamic_run()
    one = single_run()
    states: list[OverflowState] = []

    def at(
        t: int,
        phase: str,
        label: str,
        description: str,
        active: list[str],
        cost: int = 1,
    ) -> None:
        states.append(
            OverflowState(
                step=len(states),
                phase=phase,
                label=label,
                description=description,
                active_regions=active,
                arrived=arrived_by(dyn, t),
                served=served_by(dyn, t),
                executing=executing_at(dyn, t),
                queued=queued_at(dyn, t),
                # Counted two ways that must agree: arrived minus the three
                # places a request can be, and the rejections themselves.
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
                queue_limit=QUEUE_LIMIT,
            )
        )

    at(
        5_000, "armed", "Loaded with a queue limit of 16; nothing sent yet",
        L(
            novice=(
                "This is the same model on the same server, with one new "
                "line in its settings file. The line says that at most 16 "
                "requests may wait in the queue. Without it the queue can "
                "grow without end, and a server with too much to do just "
                "gets slower and slower. With it, the server will say no: "
                "a request that finds 16 already waiting gets an error "
                "straight away and has to try again later or go elsewhere. "
                "Both lanes have the limit, the top lane that groups "
                "requests into batches and the dashed bottom lane that "
                "takes them one at a time. Nothing has arrived, and every "
                "counter reads zero, including the one for requests "
                "dropped."
            ),
            standard=(
                "The model is loaded as before, with one addition: a "
                "default_queue_policy whose max_queue_size is 16. Triton's "
                "default is 0, which means no maximum; with a limit, a "
                "request that would exceed it is rejected immediately. The "
                "batch limit is still 8 and the delay still 2 ms. The same "
                "limit is put on the dashed copy with batching off, so the "
                "two can be compared. Sixteen is two full batches, an "
                "illustrative choice. Nothing has arrived and both ledgers "
                "read 0."
            ),
            expert=(
                "Load: max_batch_size 8, delay 2,000 us, max_queue_size 16 "
                "(default 0 = unbounded). Both copies bounded. All zero."
            ),
        ),
        ["model-repo", "instance", "single-instance", "gpu"],
    )
    at(
        12_000, "surge", "A surge begins: 2,000 requests a second",
        L(
            novice=(
                "Requests start arriving, one every half a millisecond. "
                "That is 2,000 a second. The top lane does what it always "
                "does: it holds the first request for 2 milliseconds, "
                "and in that time four more arrive, so five leave for the "
                "graphics processor as one batch. The trouble is the "
                "arithmetic that follows. Even at its best, a full batch "
                "of 8 every 6 milliseconds, this model can answer about "
                "1,333 requests a second. More are arriving than can ever "
                "be answered, so the queue will grow no matter how well "
                "the batcher does. In the bottom lane one request is "
                "running and four are already waiting."
            ),
            standard=(
                "A surge starts at 10 ms: one request every 500 "
                "microseconds, 2,000 a second. The batcher holds the first "
                "for the configured 2 ms, four more arrive inside the "
                "window, and at 12 ms a batch of five leaves. The longest "
                "batcher hold is 2 ms, equal to the delay. The arrival "
                "rate is above the instance's ceiling of 1,333 a second "
                "at a full batch of 8, so no batch size keeps pace and the "
                "queue must grow. Unbatched: 1 executing, 4 queued."
            ),
            expert=(
                "t = 12 ms. 2,000/s against a 1,333/s ceiling. First "
                "batch: 5 at delay expiry. Baseline: 1 + 4 queued."
            ),
        ),
        [*_TOP, *_BOTTOM],
    )
    at(
        24_000, "filling", "The queue fills; the unbatched copy is already refusing",
        L(
            novice=(
                "Fourteen milliseconds into the surge, 29 requests have "
                "arrived. The top lane has answered 13, is working on 8, "
                "and has 8 waiting. It has not turned anyone away yet. "
                "Every batch that leaves is now a full 8, and each one "
                "takes 6 milliseconds, during which 12 more requests "
                "arrive. So the line grows by 4 each time. The bottom "
                "lane is already in trouble. Taking one request at a time "
                "it can answer only 400 a second, its line reached 16 some "
                "time ago, and it has turned away 7 requests. Notice that "
                "both lanes have the same limit and the same traffic. "
                "Batching does not remove the limit, it reaches it later."
            ),
            standard=(
                "At 24 ms, 29 requests have arrived. Batched: 13 served, "
                "8 executing, 8 queued, 0 rejected. Every dispatch is now "
                "a full batch of 8 taking 6 ms, while 12 requests arrive "
                "in the same 6 ms, so the queue gains 4 per execution. "
                "The unbatched copy serves 400 a second, has had a full "
                "queue since 20 ms and has rejected 7. Same limit, same "
                "arrivals: batching postpones the overflow and does not "
                "prevent it."
            ),
            expert=(
                "t = 24 ms. Dynamic 13/8/8, 0 rejected, queue +4 per "
                "batch. Baseline: queue at 16, 7 rejected."
            ),
        ),
        [*_TOP, *_BOTTOM, "metrics"],
    )
    at(
        28_500, "overflow", "The queue is full: the first request is rejected",
        L(
            novice=(
                "The line in the top lane reaches 16, and the next request "
                "to arrive is turned away. It gets an error message "
                "immediately. It does not wait and it is not answered. The "
                "counter for requests dropped, the one that read zero all "
                "through the happy path, now reads 1. This is the failure, "
                "and it is on purpose: the person who set the limit chose "
                "a quick no over a slow yes. What matters is that the "
                "refusal is counted. Of the 38 requests that have arrived, "
                "21 are answered, 8 are running, 8 are waiting and 1 was "
                "refused, and those add up to 38 exactly. The bottom lane "
                "has refused 14."
            ),
            standard=(
                "At 28.5 ms a request arrives to a queue already holding "
                "16 and is rejected at once: the first in the batched "
                "copy. requestsDropped reads 1. The ledger still closes, "
                "with the rejection as a row: 38 arrived = 21 served + 8 "
                "executing + 8 queued + 1 rejected. In the same instant "
                "the instance frees and a full batch of 8 leaves, which "
                "is why 8 are queued and not 16; that ordering of "
                "simultaneous events is this twin's reading. Unbatched: "
                "14 rejected."
            ),
            expert=(
                "t = 28.5 ms. First rejection. 38 = 21 + 8 + 8 + 1. "
                "Baseline: 14 rejected."
            ),
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "metrics", *_BOTTOM],
        cost=4,
    )
    at(
        45_000, "shedding", "Shedding load: 10 rejected, and no admitted request waits past 12 ms",
        L(
            novice=(
                "The surge goes on and the server keeps turning requests "
                "away, about one in three. Ten have been refused in the "
                "top lane so far, and 41 in the bottom lane. Now look at "
                "what the limit buys. A request that does get into the "
                "line can have at most 15 others ahead of it, which is "
                "two full batches, so it never waits more than about 12 "
                "milliseconds. The longest wait so far is 11.5. Without "
                "the limit, the line would just keep growing and every "
                "request would wait longer than the one before. And the "
                "second counter still reads zero: the batcher has never "
                "held a request back on purpose for more than its 2 "
                "milliseconds."
            ),
            standard=(
                "At 45 ms, 71 have arrived: 37 served, 8 executing, 16 "
                "queued, 10 rejected. The limit bounds what the default "
                "queue does not: an admitted request waits for the "
                "execution in progress and at most one full batch ahead "
                "of its own, so no more than 12 ms (two executions of "
                "6 ms). The longest queue wait so far is 11.5 ms. "
                "maxQueueDelayExceeded is still 0, because while the "
                "instance is busy the batcher is not holding anything: "
                "the longest hold with the instance free is the 2 ms of "
                "the first batch. Unbatched: 41 rejected."
            ),
            expert=(
                "t = 45 ms. 71 = 37 + 8 + 16 + 10. Max queue wait "
                "11.5 ms <= 12 ms bound. Over-held 0. Baseline: 41 "
                "rejected."
            ),
        ),
        ["clients", "frontend", "queue", "batcher", "instance", "gpu", "metrics", *_BOTTOM],
        cost=2,
    )
    at(
        60_000, "drain", "The surge ends; everything admitted is still served",
        L(
            novice=(
                "The last request arrived two and a half milliseconds ago. "
                "Nothing new is coming, so nothing more will be turned "
                "away. The final count of refusals is 19 in the top lane "
                "and 61 in the bottom lane, out of the same 96 requests. "
                "What is left is to finish the work that was accepted. "
                "The top lane has answered 61, has 8 on the graphics "
                "processor and 8 waiting for the next run. Being let into "
                "the line is a promise: none of the requests that got in "
                "will be thrown out later."
            ),
            standard=(
                "Arrivals stopped at 57.5 ms. At 60 ms the batched copy "
                "has 61 served, 8 executing and 8 queued, with 19 "
                "rejected in total; the unbatched copy has rejected 61. "
                "No timeout is set in the queue policy, so an admitted "
                "request is never dropped afterwards: the rejections "
                "happen only at the door. The ledger: 96 = 61 + 8 + 8 + "
                "19."
            ),
            expert=(
                "t = 60 ms. Arrivals over. 96 = 61 + 8 + 8 + 19. "
                "Baseline: 61 rejected. No timeout, so no late drops."
            ),
        ),
        ["queue", "batcher", "instance", "gpu", "metrics", *_BOTTOM],
    )
    at(
        100_000, "closed", "Ledgers closed: 96 in, 77 answered, 19 rejected, 0 held past the delay",
        L(
            novice=(
                "Both lanes are finished. Each was sent the same 96 "
                "requests. The top lane answered 77 and refused 19. The "
                "bottom lane answered 35 and refused 61. In both, the "
                "numbers add up to 96 exactly, so nothing vanished: every "
                "request was either answered or told no. The slowest "
                "answer in the top lane took 17.5 milliseconds, and the "
                "batcher never held a request on purpose for more than 2. "
                "Grouping requests into batches did not stop the overflow, "
                "because the traffic was more than the model can ever "
                "serve, but it cut the refusals by more than two thirds. "
                "The limit of 16 and every timing are made up to show the "
                "shape. The rule itself, a full queue refuses at once, is "
                "in Triton's own configuration file."
            ),
            standard=(
                "Both ledgers close. Batched: 96 arrived = 77 served + 19 "
                "rejected, 10 executions, 58.5 ms of GPU time, worst "
                "latency 17.5 ms, longest queue wait 11.5 ms, 0 held by "
                "the batcher past the delay. Unbatched behind the same "
                "limit: 35 served + 61 rejected, worst latency 42 ms. The "
                "loss is visible as a row in each ledger and nothing is "
                "unaccounted for. Run with Triton's default queue (no "
                "limit), the same surge rejects nothing and the last "
                "request waits far longer instead. The rejection rule is "
                "documented; the limit, the surge and the timings are "
                "illustrative."
            ),
            expert=(
                "Closed. Dynamic 96 = 77 + 19, max wait 11.5 ms, "
                "over-held 0. Baseline 96 = 35 + 61. Illustrative "
                "numbers; documented rule."
            ),
        ),
        ["clients", "metrics"],
    )
    return states


def rejected_by(s: Schedule, t: int) -> int:
    """Rejections up to ``t``, counted directly (the tests compare this with
    the ledger's remainder)."""
    return dropped_by(s, t)
