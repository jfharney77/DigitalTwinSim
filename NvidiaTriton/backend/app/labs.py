"""Graded labs for the Dynamo-Triton twin (``docs/LAB_PATTERN.md``,
``future_enhancements/27``).

The trace page plays one fixed configuration. A lab states a goal and leaves
the configuration to the reader: set the batch limit, the queue delay and the
queue limit, the engine's own scheduler runs them, and ``grade_scenario``
scores the result.

Pure module, same rule as ``engine.py``: no FastAPI, no IO, no clock, no
randomness (AST-checked in ``tests/test_labs.py``). ``main.py`` is the only
caller that touches HTTP, and the static build runs this same module in the
browser.

* ``measure()`` turns one run into named numbers. The work rate is requests
  answered divided by the time the arrival sequence was sent over, so an idle
  server, a thinner arrival sequence and a server that rejects its traffic
  all deliver less. It is an illustrative proxy, not a benchmark.
* ``LABS``: three labs of rising difficulty. Every criterion cites an entry
  of ``presets.EXPLAINS`` and carries its equation verbatim.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import scenario_burst_at, scenario_summary, simulate_scenario
from .leveling import L
from .models import RunState, RunSummary, Scenario
from .presets import EXPLAINS

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- measurement -------------------------------------------------------------

def measure(
    scenario: Scenario, trace: list[RunState], summary: RunSummary
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to.

    Counts come from the last step of the trace; latencies and the rate the
    stream was sent at come from the run's summary, which is read off the
    same per-request records.
    """
    last = trace[-1]
    window_us = scenario_burst_at(scenario)
    ms = lambda us: round(us / 1000, 2)  # noqa: E731
    return {
        "workPerS": round(last.served * 1_000_000 / window_us, 1),
        "arrivedRequests": float(last.arrived),
        "servedRequests": float(last.served),
        "rejectedRequests": float(last.requests_dropped),
        "unaccountedRequests": float(
            last.arrived - last.served - last.executing - last.queued
            - last.requests_dropped
        ),
        "loneRequests": float(scenario.lone_requests),
        "streamRequests": float(scenario.stream_requests),
        "streamArrivalPerS": float(summary.stream_arrival_per_s),
        "burstRequests": float(scenario.burst_requests),
        "loneLatencyMs": ms(summary.lone_latency_us),
        "streamMaxLatencyMs": ms(summary.stream_max_latency_us),
        "burstMaxLatencyMs": ms(summary.burst_max_latency_us),
        "maxLatencyMs": ms(last.max_latency_us),
        "executions": float(last.batches_run),
        "gpuBusyMs": ms(last.gpu_busy_us),
        "heldPastDelay": float(last.max_queue_delay_exceeded),
        "maxBatchSize": float(scenario.max_batch_size),
        "maxQueueDelayMs": ms(scenario.max_queue_delay_us),
        "queueLimit": float(scenario.max_queue_size),
    }


# --- criteria shared between labs ---------------------------------------------

def _work(floor: float) -> Criterion:
    return Criterion(
        id="work", label="Delivered work: requests answered per second",
        metric="workPerS", op=">=", threshold=floor, unit="req/s", weight=2.0,
        guards_work=True, explain_id="work-rate", equation=_EQ["work-rate"],
        why=L(
            standard=(
                "The work is the requests the configured lane answered, "
                "divided by the time the arrival sequence was sent over. "
                "Removing requests, spacing them out or rejecting them "
                "lowers it, so a quiet server cannot pass this line."
            ),
            novice=(
                "This line checks that the server actually did its job. It "
                "counts the requests your settings answered and divides by "
                "how long requests were being sent. If you send fewer "
                "requests, send them more slowly, or turn them away, the "
                "figure drops. A server with nothing to do meets every "
                "other target easily, and this line is what stops that "
                "from counting as a pass."
            ),
            expert="answered ÷ offered window ≥ floor. Thinning or shedding the load fails here.",
        ),
    )


def _stream_size(n: int) -> Criterion:
    return Criterion(
        id="stream-size", label="The stream is sent in full",
        metric="streamRequests", op=">=", threshold=n, unit="requests",
        explain_id="ceiling", equation=_EQ["ceiling"],
        why=L(
            standard=(
                "The lab is about a stream of at least this many requests. "
                "A shorter stream never builds the queue the lab asks you "
                "to deal with, so the count is measured, not assumed."
            ),
            novice=(
                "The exercise needs a steady flow of at least this many "
                "requests. If you shorten the flow, the line never gets a "
                "chance to build up and there is nothing left to solve. "
                "The grader counts the requests in the run you sent "
                "instead of taking it on trust."
            ),
            expert="Stream length measured from the run. A short stream never loads the queue.",
        ),
    )


def _stream_rate(per_s: float) -> Criterion:
    return Criterion(
        id="stream-rate", label="The stream arrives at full rate",
        metric="streamArrivalPerS", op=">=", threshold=per_s, unit="req/s",
        explain_id="ceiling", equation=_EQ["ceiling"],
        why=L(
            standard=(
                "The stream has to arrive at least this fast. Below the "
                "instance's ceiling any configuration keeps up, so slowing "
                "the arrivals would remove the problem instead of solving "
                "it."
            ),
            novice=(
                "The requests must keep coming at least this quickly. If "
                "they arrive slowly enough, even the simplest setup can "
                "answer each one before the next turns up, and there would "
                "be nothing to fix. So the grader checks how fast the "
                "requests in your run really arrived."
            ),
            expert="Arrival rate measured. Under the batch-1 ceiling nothing queues.",
        ),
    )


def _nothing_rejected() -> Criterion:
    return Criterion(
        id="nothing-rejected", label="No request is rejected",
        metric="rejectedRequests", op="<=", threshold=0, unit="requests",
        explain_id="ledger", equation=_EQ["ledger"],
        why=L(
            standard=(
                "A queue limit rejects a request that finds the queue "
                "full. This lab needs every request answered, so the "
                "rejected term of the ledger must stay at 0."
            ),
            novice=(
                "If you put a maximum on the length of the waiting line, "
                "a request that arrives when the line is full is turned "
                "away. In this exercise every request has to get an "
                "answer, so the count of requests turned away must be "
                "zero when the run ends."
            ),
            expert="rejected = 0 at close. A queue policy must not shed here.",
        ),
    )


def _stream_latency(ms: float) -> Criterion:
    return Criterion(
        id="stream-latency", label="Slowest answer on the stream",
        metric="streamMaxLatencyMs", op="<=", threshold=ms, unit="ms", weight=2.0,
        explain_id="latency", equation=_EQ["latency"],
        why=L(
            standard=(
                "Latency is queue wait plus execution time. If the stream "
                "arrives faster than the instance's ceiling at your batch "
                "limit, the queue grows for as long as the stream lasts "
                "and the last request waits longest. A long delay adds its "
                "own hold on top."
            ),
            novice=(
                "The time a request takes is the time it waits in line "
                "plus the time the model takes to run its group. When "
                "requests arrive faster than your settings can answer "
                "them, the line gets longer and longer and the last "
                "request waits the longest. Holding requests back for a "
                "long time to build bigger groups also adds to the wait. "
                "This line looks at the slowest answer in the steady flow."
            ),
            expert="Stream max latency = wait + t(b). Above the ceiling the queue never drains.",
        ),
    )


# --- lab 1: keep pace with the stream -------------------------------------------

_PACE_START = Scenario(max_batch_size=1, max_queue_delay_us=0)

KEEP_PACE = Lab(
    id="keep-pace-with-the-stream",
    title="Keep pace with the stream",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with batching off, and the stream arrives "
                "faster than one request per execution can be served. "
                "Configure the model so the stream is answered promptly, "
                "then spend as little GPU time as you can doing it."
            ),
            novice=(
                "To begin with, the model handles one request at a time, "
                "and requests arrive faster than it can answer them, so a "
                "line builds up. Change the settings so the steady flow of "
                "requests is answered quickly. Once that works, try to "
                "keep the graphics processor busy for as short a time as "
                "possible."
            ),
            expert="Batch-1 start cannot hold the stream. Meet the latency bound, then minimise GPU time.",
        ),
        constraints=[
            L(
                standard="The stream stays at 48 requests or more, arriving at 1,000 a second or faster.",
                novice=(
                    "Keep the steady flow as it is: at least 48 requests, "
                    "arriving at least 1,000 times a second. Making the "
                    "flow smaller or slower does not count."
                ),
                expert="Stream ≥ 48 requests at ≥ 1,000/s.",
            ),
            L(
                standard="The slowest answer on the stream takes 8 ms or less, and no request is rejected.",
                novice=(
                    "No request in the steady flow may take longer than 8 "
                    "milliseconds from arriving to being answered, and no "
                    "request may be turned away."
                ),
                expert="Stream max latency ≤ 8 ms; 0 rejected.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work is requests answered per second of the "
                "arrival sequence, and it must reach 225. That is every "
                "request of the default sequence answered."
            ),
            novice=(
                "The server has to do the whole job. The grader divides "
                "the requests answered by the time they were sent over and "
                "needs at least 225 a second, which means answering every "
                "request in the sequence the lab starts with."
            ),
            expert="Work ≥ 225 req/s over the offered window: the full default sequence, all answered.",
        ),
    ),
    criteria=[
        _work(225),
        _stream_size(48),
        _stream_rate(1000),
        _nothing_rejected(),
        _stream_latency(8),
    ],
    objective=Objective(
        label="GPU time used", metric="gpuBusyMs", direction="minimize",
        par=68, worst=78, unit="ms",
        explain_id="execution-cost", equation=_EQ["execution-cost"],
    ),
    hints=[
        L(
            standard=(
                "Read the stream-per-second column of the whole-sequence "
                "table against the rate the stream arrives at. Batching "
                "off serves fewer requests a second than arrive."
            ),
            novice=(
                "Look at the table at the bottom of the telemetry. It "
                "shows how many requests a second each setup answered "
                "during the steady flow. Compare that with how fast the "
                "requests arrive. One at a time is too slow."
            ),
            expert="Compare stream throughput with the arrival rate: batch 1 is under it.",
        ),
        L(
            standard=(
                "The ceiling is batch size divided by execution time. "
                "Raise the batch limit until the ceiling reaches the "
                "arrival rate, and the queue stops growing."
            ),
            novice=(
                "The most the model can answer each second is the number "
                "of requests in a run divided by the time a run takes. "
                "Allow more requests in each run until that top speed is "
                "at least the speed requests arrive at. Then the line "
                "stops growing."
            ),
            expert="Raise max_batch_size until b ÷ t(b) reaches the arrival rate.",
        ),
        L(
            standard=(
                "GPU time falls when fewer executions carry the same "
                "requests. A larger batch limit and some queue delay both "
                "do that, but the delay is added to the stream's latency. "
                "Find the longest delay the latency bound allows."
            ),
            novice=(
                "The graphics processor is busy for less time when the "
                "same requests go through in fewer runs. You get fewer "
                "runs by allowing bigger groups and by holding requests "
                "back a little so groups can fill. But every bit of "
                "holding back makes answers slower. Try longer delays "
                "until the slowest answer is just inside the limit."
            ),
            expert="Fewer, fuller executions cut GPU time; the delay is paid in latency. Push it to the bound.",
        ),
    ],
    start=_PACE_START.model_dump(by_alias=True),
)


# --- lab 2: spare the lone request ---------------------------------------------

_LONE_START = Scenario()

SPARE_THE_LONE = Lab(
    id="spare-the-lone-request",
    title="Spare the lone request",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the trace's own configuration, which "
                "serves the stream well and makes every lone request wait "
                "out the queue delay. Keep the stream and the burst fast "
                "and bring the lone requests' latency down."
            ),
            novice=(
                "The starting settings are the ones the main page plays. "
                "They cope well with the steady flow, but a request that "
                "arrives by itself is held back to wait for company that "
                "never comes. Change the settings so the requests that "
                "arrive alone are answered quickly, without making the "
                "steady flow or the sudden crowd any slower."
            ),
            expert="Default config taxes lone requests by the delay. Cut lone latency; hold stream and burst.",
        ),
        constraints=[
            L(
                standard="All four lone requests are sent, and the slowest takes 3 ms or less.",
                novice=(
                    "Keep the four requests that arrive one at a time. "
                    "None of them may take longer than 3 milliseconds to "
                    "be answered."
                ),
                expert="4 lone requests; lone latency ≤ 3 ms.",
            ),
            L(
                standard=(
                    "The stream stays at 48 requests or more at 1,000 a "
                    "second or faster, with its slowest answer at 10 ms "
                    "or less."
                ),
                novice=(
                    "Keep the steady flow too: at least 48 requests "
                    "arriving at least 1,000 times a second, and none of "
                    "them taking longer than 10 milliseconds."
                ),
                expert="Stream ≥ 48 at ≥ 1,000/s; stream max latency ≤ 10 ms.",
            ),
            L(
                standard=(
                    "The burst stays at 16 requests or more, with its "
                    "slowest answer at 10 ms or less. No request is "
                    "rejected."
                ),
                novice=(
                    "Keep the crowd of at least 16 requests that arrive "
                    "at the same moment. The slowest of them must be "
                    "answered within 10 milliseconds, and nothing may be "
                    "turned away."
                ),
                expert="Burst ≥ 16; burst max latency ≤ 10 ms; 0 rejected.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 225 requests answered per "
                "second of the arrival sequence: every request of the "
                "default sequence answered."
            ),
            novice=(
                "The server still has to answer everything. The grader "
                "needs at least 225 requests answered for each second "
                "they were sent over, which is the whole starting "
                "sequence."
            ),
            expert="Work ≥ 225 req/s: the full default sequence, all answered.",
        ),
    ),
    criteria=[
        _work(225),
        Criterion(
            id="lone-sent", label="The lone requests are sent",
            metric="loneRequests", op=">=", threshold=4, unit="requests",
            explain_id="batcher-hold", equation=_EQ["batcher-hold"],
            why=L(
                standard=(
                    "The lab is about requests that arrive with no "
                    "companions. Removing them would leave nothing for "
                    "the delay to cost, so their count is measured."
                ),
                novice=(
                    "This exercise is about the requests that turn up by "
                    "themselves. If you take them out of the run, there "
                    "is nobody left for the waiting to hurt, and nothing "
                    "has been solved. The grader checks they were sent."
                ),
                expert="Lone count measured; dropping them removes the cost under test.",
            ),
        ),
        Criterion(
            id="lone-latency", label="Slowest lone request",
            metric="loneLatencyMs", op="<=", threshold=3, unit="ms", weight=2.0,
            explain_id="batcher-hold", equation=_EQ["batcher-hold"],
            why=L(
                standard=(
                    "A request that arrives to an idle server is held for "
                    "the whole queue delay and then runs alone. Its "
                    "latency is the delay plus one execution of a batch "
                    "of 1, so only a shorter delay brings it down."
                ),
                novice=(
                    "When a request arrives and the server is doing "
                    "nothing, the batcher still holds it for the full "
                    "waiting time you set, in case others join it. Then "
                    "it runs by itself. So its total time is your waiting "
                    "time plus one run of the model. The only way to make "
                    "that shorter is to shorten the wait."
                ),
                expert="Lone latency = delay + t(1). Only the delay moves it.",
            ),
        ),
        _stream_size(48),
        _stream_rate(1000),
        _stream_latency(10),
        Criterion(
            id="burst-sent", label="The burst is sent in full",
            metric="burstRequests", op=">=", threshold=16, unit="requests",
            explain_id="latency", equation=_EQ["latency"],
            why=L(
                standard=(
                    "The burst is what tests the batch limit: requests "
                    "that arrive together and do not fit one batch wait "
                    "for the instance. A smaller burst would hide that."
                ),
                novice=(
                    "The sudden crowd is the part of the run that shows "
                    "whether your groups are big enough. Requests that do "
                    "not fit in the first group have to wait for it to "
                    "finish. A smaller crowd would hide the problem, so "
                    "its size is checked."
                ),
                expert="Burst size measured. It is what exercises max_batch_size.",
            ),
        ),
        Criterion(
            id="burst-latency", label="Slowest answer in the burst",
            metric="burstMaxLatencyMs", op="<=", threshold=10, unit="ms",
            explain_id="latency", equation=_EQ["latency"],
            why=L(
                standard=(
                    "Requests that arrive at one instant leave in batches "
                    "of the batch limit. Those left over wait for the "
                    "instance, which the queue delay does not bound. A "
                    "batch limit that holds the whole burst removes that "
                    "wait."
                ),
                novice=(
                    "When a crowd arrives at the same moment, the first "
                    "group leaves at once and everyone else waits for the "
                    "model to be free again. The delay setting has "
                    "nothing to do with that wait. If one group is big "
                    "enough to take the whole crowd, nobody is left "
                    "behind to wait."
                ),
                expert="Burst beyond one batch waits on the instance, not the batcher. Size b to the burst.",
            ),
        ),
        _nothing_rejected(),
    ],
    objective=Objective(
        label="Slowest lone request", metric="loneLatencyMs",
        direction="minimize", par=2.5, worst=3.0, unit="ms",
        explain_id="batcher-hold", equation=_EQ["batcher-hold"],
    ),
    hints=[
        L(
            standard=(
                "Step to the lone phase and compare the slowest answer in "
                "the two columns. The difference is the longest batcher "
                "hold."
            ),
            novice=(
                "Play the run to the step where the lone requests have "
                "been answered. The top lane is slower than the dashed "
                "one. The gap between them is exactly how long the "
                "batcher held each request back."
            ),
            expert="At the lone phase, batched minus baseline latency equals the hold.",
        ),
        L(
            standard=(
                "The delay taxes lone requests and buys fuller batches on "
                "the stream. Read the whole-sequence table: the row with "
                "no delay shows how little the delay bought here."
            ),
            novice=(
                "Holding requests back costs the lonely ones time, and in "
                "return it can save a few runs when traffic is steady. "
                "The table at the bottom has a row for the same batch "
                "limit with no waiting at all. Compare it with your row "
                "to see how much the waiting really saved."
            ),
            expert="The no-delay row of the comparison is the price list: executions saved against lone latency.",
        ),
        L(
            standard=(
                "Shorten the delay for the lone requests, then look at "
                "the burst: sixteen at once do not fit a batch of eight, "
                "and the second eight wait for the first execution. "
                "Raise the batch limit to cover the burst."
            ),
            novice=(
                "First cut the waiting time so the lonely requests are "
                "answered fast. Then look at the sudden crowd. Sixteen "
                "requests cannot fit in a group of eight, so half of "
                "them wait for the first group to finish. Allow a group "
                "big enough for the whole crowd."
            ),
            expert="Delay toward 0 for lone latency; max_batch_size ≥ the burst for burst latency.",
        ),
    ],
    start=_LONE_START.model_dump(by_alias=True),
)


# --- lab 3: shed the least ---------------------------------------------------

_SURGE_START = Scenario(
    max_batch_size=8, max_queue_delay_us=2_000, max_queue_size=16,
    lone_requests=0, stream_requests=96, stream_spacing_us=500,
    burst_requests=0,
)

SHED_THE_LEAST = Lab(
    id="shed-the-least",
    title="Shed the least",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "A surge of 96 requests arrives at 2,000 a second, more "
                "than one instance can serve, and the queue is bounded, "
                "so some requests are rejected. Reject as few as you can "
                "while no admitted request waits too long."
            ),
            novice=(
                "A rush of 96 requests arrives at 2,000 a second. That is "
                "faster than the model can answer, and the waiting line "
                "has a maximum length, so some requests are turned away. "
                "Change the settings so that as few as possible are "
                "turned away, and so that the ones let in are still "
                "answered reasonably quickly."
            ),
            expert="Surge above the ceiling, bounded queue. Minimise rejections under a latency bound.",
        ),
        constraints=[
            L(
                standard="The surge stays at 96 requests or more, arriving at 2,000 a second or faster.",
                novice=(
                    "Keep the rush as it is: at least 96 requests, "
                    "arriving at least 2,000 times a second."
                ),
                expert="Surge ≥ 96 requests at ≥ 2,000/s.",
            ),
            L(
                standard="A queue limit stays set, and at most 9 requests are rejected.",
                novice=(
                    "The waiting line must keep a maximum length. No "
                    "more than 9 requests may be turned away."
                ),
                expert="max_queue_size ≥ 1; rejected ≤ 9.",
            ),
            L(
                standard="The slowest answer to an admitted request takes 22 ms or less.",
                novice=(
                    "No request that was let in may take longer than 22 "
                    "milliseconds to be answered."
                ),
                expert="Max latency of admitted requests ≤ 22 ms.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 290 requests answered per "
                "second of the arrival sequence. Rejected requests are "
                "not work."
            ),
            novice=(
                "The grader divides the requests answered by the time "
                "they were sent over and needs at least 290 a second. A "
                "request that was turned away does not count as answered."
            ),
            expert="Work ≥ 290 req/s over the offered window; rejections earn nothing.",
        ),
    ),
    criteria=[
        _work(290),
        _stream_size(96),
        _stream_rate(2000),
        Criterion(
            id="queue-bounded", label="A queue limit is set",
            metric="queueLimit", op=">=", threshold=1, unit="requests",
            explain_id="queue-limit", equation=_EQ["queue-limit"],
            why=L(
                standard=(
                    "With no limit nothing is rejected and the last "
                    "request waits for the whole backlog. The lab is "
                    "about choosing the limit, so one has to be set."
                ),
                novice=(
                    "If the waiting line can grow without end, nobody is "
                    "turned away, but the last request waits behind "
                    "everybody. This exercise is about picking a sensible "
                    "maximum for the line, so there has to be one."
                ),
                expert="max_queue_size ≥ 1. Unbounded moves the loss into the tail latency.",
            ),
        ),
        Criterion(
            id="few-rejected", label="Requests rejected",
            metric="rejectedRequests", op="<=", threshold=9, unit="requests",
            weight=2.0, explain_id="ceiling", equation=_EQ["ceiling"],
            why=L(
                standard=(
                    "Arrivals above the instance's ceiling have to go "
                    "somewhere: into the queue until it is full, then "
                    "away. A longer queue admits more. A higher ceiling "
                    "drains the queue faster, so fewer arrivals find it "
                    "full."
                ),
                novice=(
                    "When requests come in faster than the model can "
                    "answer, the extra ones join the line until it is "
                    "full, and after that they are turned away. A longer "
                    "line lets more in. A model that gets through its "
                    "line faster also helps, because the line is less "
                    "often full when the next request arrives."
                ),
                expert="Excess over b ÷ t(b) fills the queue, then sheds. Raise the limit or the ceiling.",
            ),
        ),
        Criterion(
            id="admitted-latency", label="Slowest answer to an admitted request",
            metric="maxLatencyMs", op="<=", threshold=22, unit="ms", weight=2.0,
            explain_id="queue-limit", equation=_EQ["queue-limit"],
            why=L(
                standard=(
                    "A request admitted to a full queue waits for every "
                    "batch ahead of it. The wait grows with the queue "
                    "limit and shrinks when each batch carries more "
                    "requests, so lengthening the queue alone trades "
                    "rejections for latency."
                ),
                novice=(
                    "A request that takes the last place in a full line "
                    "has to wait for every group in front of it to be "
                    "run. The longer you allow the line to be, the "
                    "longer that wait. Bigger groups clear the line in "
                    "fewer runs. So making the line longer, and nothing "
                    "else, swaps refusals for slow answers."
                ),
                expert="Tail wait ≈ (limit ÷ b) × t(b). A longer queue alone moves loss into latency.",
            ),
        ),
    ],
    objective=Objective(
        label="Requests rejected", metric="rejectedRequests",
        direction="minimize", par=7, worst=9, unit="requests",
        explain_id="queue-limit", equation=_EQ["queue-limit"],
    ),
    hints=[
        L(
            standard=(
                "Lengthen the queue and grade again. Rejections fall and "
                "the slowest answer rises: the limit moves the loss, it "
                "does not remove it."
            ),
            novice=(
                "Try making the waiting line longer and grade the run "
                "again. Fewer requests are turned away, but the slowest "
                "answer gets slower. The line's length decides who pays, "
                "not how much is paid in total."
            ),
            expert="Raise max_queue_size alone: rejections down, tail latency up.",
        ),
        L(
            standard=(
                "The surge is above the ceiling at a batch of 8. The "
                "ceiling is batch size divided by execution time, and it "
                "rises with the batch limit."
            ),
            novice=(
                "The rush is faster than the model's top speed with "
                "groups of 8. That top speed is the group size divided by "
                "the time a run takes, and bigger groups raise it."
            ),
            expert="2,000/s exceeds b ÷ t(b) at b = 8. The ceiling rises with b.",
        ),
        L(
            standard=(
                "Raise the batch limit first, so the queue drains faster "
                "and each admitted request has fewer batches ahead of "
                "it. Then lengthen the queue a little at a time until "
                "the latency bound stops you."
            ),
            novice=(
                "Start by allowing bigger groups, so the line is cleared "
                "in fewer runs. After that, make the line a little "
                "longer, grade, and repeat, stopping just before the "
                "slowest answer goes over the limit."
            ),
            expert="b up first, then max_queue_size up to the latency bound.",
        ),
    ],
    start=_SURGE_START.model_dump(by_alias=True),
)


LABS: list[Lab] = [KEEP_PACE, SPARE_THE_LONE, SHED_THE_LEAST]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) ---------------------------------

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    KEEP_PACE.id: Scenario(max_batch_size=16, max_queue_delay_us=3_000),
    SPARE_THE_LONE.id: Scenario(max_batch_size=16, max_queue_delay_us=0),
    SHED_THE_LEAST.id: _SURGE_START.model_copy(update={
        "max_batch_size": 20, "max_queue_delay_us": 0, "max_queue_size": 18,
    }),
}

_NOTHING = Scenario(lone_requests=0, stream_requests=0, burst_requests=0)

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    KEEP_PACE.id: {
        "zero load": _NOTHING,
        "slow the stream down": Scenario(
            max_batch_size=1, max_queue_delay_us=0, stream_spacing_us=4_000,
        ),
        "shorten the stream": Scenario(
            max_batch_size=1, max_queue_delay_us=0, stream_requests=4,
        ),
        "reject the backlog": Scenario(
            max_batch_size=1, max_queue_delay_us=0, max_queue_size=2,
        ),
        "a long delay for fewer executions": Scenario(
            max_batch_size=16, max_queue_delay_us=6_000,
        ),
    },
    SPARE_THE_LONE.id: {
        "zero load": _NOTHING,
        "drop the lone requests": Scenario(
            max_batch_size=16, max_queue_delay_us=2_000, lone_requests=0,
        ),
        "drop the burst": Scenario(
            max_batch_size=8, max_queue_delay_us=0, burst_requests=0,
        ),
        "a smaller burst": Scenario(
            max_batch_size=8, max_queue_delay_us=0, burst_requests=8,
        ),
        "batching off": Scenario(max_batch_size=1, max_queue_delay_us=0),
    },
    SHED_THE_LEAST.id: {
        "zero load": _NOTHING,
        "no queue limit": _SURGE_START.model_copy(update={
            "max_batch_size": 16, "max_queue_size": 0,
        }),
        "only a longer queue": _SURGE_START.model_copy(update={
            "max_queue_size": 32,
        }),
        "a slower surge": _SURGE_START.model_copy(update={
            "stream_spacing_us": 1_000,
        }),
        "a shorter surge": _SURGE_START.model_copy(update={
            "stream_requests": 40,
        }),
        "a tiny queue": _SURGE_START.model_copy(update={
            "max_batch_size": 32, "max_queue_size": 4,
        }),
    },
}


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the scheduler on the reader's scenario and grade the result.

    Pure and deterministic. Raises ``KeyError`` for an unknown lab id
    (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace = simulate_scenario(scenario)
    metrics = measure(scenario, trace, scenario_summary(scenario))
    return grade(lab, metrics)
