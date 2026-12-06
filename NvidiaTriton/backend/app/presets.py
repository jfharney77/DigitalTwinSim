"""The equations the graded labs test, and the default scenario.

Pure data, like the engine: no FastAPI, no IO. Every figure in an equation is
the engine's own illustrative cost model (``EXEC_BASE_US``,
``EXEC_PER_ITEM_US``); ``tests/test_labs.py`` recomputes each one from the
engine so the text cannot drift from the arithmetic.
"""

from __future__ import annotations

from .leveling import L
from .models import Explain, Scenario

#: The happy path's own configuration and arrivals.
DEFAULT_SCENARIO = Scenario()

EXPLAINS: list[Explain] = [
    Explain(
        id="work-rate",
        title="Delivered work",
        equation="work rate = requests answered ÷ the time the requests were sent over",
        explanation=L(
            standard=(
                "The work a server delivers is the requests it answers. "
                "This twin divides the answered count by the length of the "
                "arrival sequence, so sending fewer requests, sending them "
                "more slowly or rejecting them all lower the rate. It is an "
                "illustrative measure of useful output, not a benchmark."
            ),
            novice=(
                "A server exists to answer requests, so the work it has "
                "done is the number it answered. To make runs comparable, "
                "that number is divided by how long the requests were sent "
                "for. A server that is sent nothing, or sent very little, "
                "or that turns requests away, scores low. The figure is a "
                "simple yardstick for this model, not a measurement of a "
                "real product."
            ),
            expert="answered ÷ offered window. Idle, slow or shedding runs score lower. Illustrative.",
        ),
    ),
    Explain(
        id="execution-cost",
        title="What one execution costs",
        equation="execution time = 2 ms + 0.5 ms × batch size",
        explanation=L(
            standard=(
                "One run of the model has a fixed cost paid once, whatever "
                "the batch, plus a cost for each request in it. Requests "
                "that share an execution share the fixed part, which is "
                "why a batch is cheaper per request than the same requests "
                "run one at a time. Both figures are illustrative; a real "
                "model has to be measured."
            ),
            novice=(
                "Running the model is like running a dishwasher. Starting "
                "it costs a fixed amount of time however full it is, and "
                "each extra plate adds a little more. If several requests "
                "go through in one run, they split the starting cost "
                "between them. That is the whole reason for grouping "
                "requests into a batch. The two figures here are made up "
                "to show the shape; a real model would be timed."
            ),
            expert="t(b) = base + per-item × b. The fixed term is what a batch amortises. Illustrative.",
        ),
    ),
    Explain(
        id="ceiling",
        title="The most one instance can serve",
        equation="ceiling = batch size ÷ execution time  (1: 400/s · 8: 1,333/s · 16: 1,600/s)",
        explanation=L(
            standard=(
                "One model instance runs one execution at a time, so the "
                "most it can serve is the batch size divided by the time "
                "that batch takes. Requests arriving faster than the "
                "ceiling at the configured batch limit queue without "
                "bound, or are rejected if the queue has a limit. A larger "
                "batch limit raises the ceiling, with diminishing returns."
            ),
            novice=(
                "The model can only do one run at a time. So the fastest "
                "it can possibly answer is the number of requests in a run "
                "divided by how long that run takes. If requests arrive "
                "faster than that, a line builds up and keeps growing, or, "
                "if the line has a maximum length, new arrivals are turned "
                "away. Allowing more requests in each run raises the top "
                "speed, though each increase helps less than the one "
                "before."
            ),
            expert="b ÷ t(b), one instance. Above it the queue grows or sheds. Rises with b, sublinearly.",
        ),
    ),
    Explain(
        id="latency",
        title="Where a request's time goes",
        equation="latency = queue wait + execution time of its batch",
        explanation=L(
            standard=(
                "A request's latency is the time it waited in the "
                "scheduler queue plus the time its batch took to execute. "
                "The queue wait has two parts: waiting for a busy "
                "instance, which no setting bounds, and being held by the "
                "batcher while an instance is free, which the queue delay "
                "bounds."
            ),
            novice=(
                "The time a request takes from arriving to being answered "
                "has two pieces: the time it spent waiting in line, and "
                "the time the model took to run the group it was in. The "
                "waiting can itself have two causes. The model may have "
                "been busy with an earlier group, or the batcher may have "
                "held the request back on purpose to see whether others "
                "would join it. Only the second kind is limited by the "
                "delay setting."
            ),
            expert="wait + t(b). Wait = instance-busy (unbounded) + batcher hold (≤ delay).",
        ),
    ),
    Explain(
        id="batcher-hold",
        title="What the queue delay costs a lone request",
        equation="lone latency = max_queue_delay + execution time of a batch of 1",
        explanation=L(
            standard=(
                "When a request arrives to an idle server and nothing "
                "joins it, the batcher holds it for the whole configured "
                "delay and then sends it alone. The delay is pure cost for "
                "that request. Triton's default delay is 0, which sends "
                "whatever is queued as soon as an instance is free."
            ),
            novice=(
                "Suppose one request arrives and the server has nothing "
                "else to do. The batcher still waits for the time you set, "
                "hoping more requests will arrive to share the run. If "
                "none do, the request has waited for nothing and then runs "
                "by itself. Setting the delay to zero, which is what "
                "Triton does unless told otherwise, means a request never "
                "waits on purpose."
            ),
            expert="Idle server, no companions: hold = delay, then t(1). Default delay 0.",
        ),
    ),
    Explain(
        id="queue-limit",
        title="What a queue limit trades",
        equation="worst admitted wait ≈ (queue limit ÷ batch size) × execution time",
        explanation=L(
            standard=(
                "With max_queue_size set, a request that finds the queue "
                "full is rejected at once. A longer queue rejects fewer "
                "requests and makes the last admitted one wait for more "
                "batches ahead of it. A shorter queue does the reverse. "
                "Only serving faster improves both at the same time. The "
                "rejection rule is Triton's; the limits here are "
                "illustrative."
            ),
            novice=(
                "You can give the waiting line a maximum length. A request "
                "that arrives when the line is full is told no straight "
                "away. A long line turns fewer requests away, but the "
                "request at the back waits for every group in front of it. "
                "A short line keeps waits short and turns more away. The "
                "only way to get fewer refusals and shorter waits together "
                "is for the model to get through the line faster."
            ),
            expert="Full queue rejects at the door. Longer queue: fewer rejects, more batches ahead.",
        ),
    ),
    Explain(
        id="ledger",
        title="The ledger closes",
        equation="arrived = answered + on the GPU + queued + rejected",
        explanation=L(
            standard=(
                "Every request that arrived is in exactly one of four "
                "places on every step. With no queue limit nothing is "
                "rejected and the last term is 0. The counts are read off "
                "the scheduler's per-request records, so a request cannot "
                "go missing without the ledger showing it."
            ),
            novice=(
                "Every request that has arrived must be somewhere. It has "
                "been answered, or the model is working on it right now, "
                "or it is waiting in line, or it was turned away. Add "
                "those four counts and you get the number that arrived, at "
                "every moment. If the sum ever came up short, a request "
                "would have vanished, and the page would show it."
            ),
            expert="Four-way conservation per step, from per-request records.",
        ),
    ),
    Explain(
        id="delay-frontier",
        title="What the delay buys",
        equation="GPU time per request = 0.5 ms + 2 ms ÷ mean batch size",
        explanation=L(
            standard=(
                "Each execution pays its fixed cost once, so the GPU time "
                "one request costs falls as the mean batch grows. The "
                "delay holds a request so the batch it leaves in is "
                "larger, and the price is latency. On one instance the "
                "delay hardly changes throughput, because a busy queue "
                "fills batches without being asked. What it buys at "
                "moderate load is GPU time left over for other models, or "
                "for nothing. Under heavy load the batches are already "
                "full and it buys almost nothing. The cost figures are "
                "illustrative."
            ),
            novice=(
                "Think of a shuttle bus. Every trip costs the same fuel "
                "to start, whether one person is on board or eight. If "
                "the driver waits a moment at the stop, more people get "
                "on, and the fuel for each rider goes down. The delay is "
                "that wait. It does not make the bus carry more people in "
                "an hour when the stop is already crowded, because a "
                "crowded stop fills every bus anyway. It helps when "
                "riders come at a moderate pace: fewer trips are made for "
                "the same riders, and the bus is free for other work in "
                "between. The riders pay with a slightly longer journey. "
                "When the stop is packed, waiting changes almost nothing. "
                "Here the bus is the GPU, a trip is one run of the model, "
                "and the fuel figures are made up to show the shape."
            ),
            expert=(
                "Per-request GPU time is base ÷ mean batch + per-item. "
                "Delay raises mean batch at moderate load for p99; "
                "throughput is flat on one instance. Illustrative costs."
            ),
        ),
    ),
]

EXPLAINS_BY_ID = {e.id: e for e in EXPLAINS}
