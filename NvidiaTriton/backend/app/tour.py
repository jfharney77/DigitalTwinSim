"""The narrated tour of NVIDIA Dynamo-Triton's dynamic batcher — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that follow one arrival sequence through one model configured two ways. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``waits-to-ride-together``: three requests that
arrive inside one delay window leave as one batch. Every claim the scripts
make is one the engine, the anatomy or ``tests/test_engine.py`` already
makes; the trace index named in each beat is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PipelineAnatomy`` is unchanged:

    0  the outside: clients, frontend, model repository, metrics
    1  the scheduling: both queues and the batcher
    2  the execution: both instances and the GPU
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import PipelineAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "waits-to-ride-together"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="hgx-b200-board",
        url="/photos/hgx-b200-board-1600.webp",
        caption=(
            "An NVIDIA HGX B200 baseboard on show at COMPUTEX 2024: eight "
            "data-centre GPUs under tall heatsinks. An example of the GPU "
            "hardware an inference server's model instance runs on; the twin "
            "names no GPU model."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "hgx-b200-board": ["gpu"],
}

_OUTSIDE = 0
_SCHEDULING = 1
_EXECUTION = 2

_OUTSIDE_KINDS = {"client", "frontend", "config", "metrics"}
_SCHEDULING_KINDS = {"queue", "batcher"}
_SCHEDULING_IDS = {"single-queue"}


def layer_map(anatomy: PipelineAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""

    def layer(region) -> int:
        if region.kind in _OUTSIDE_KINDS:
            return _OUTSIDE
        if region.kind in _SCHEDULING_KINDS or region.id in _SCHEDULING_IDS:
            return _SCHEDULING
        return _EXECUTION

    return {r.id: layer(r) for r in anatomy.regions}


def build_tour(anatomy: PipelineAnatomy) -> Tour:
    """The Dynamo-Triton tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-model-two-lanes",
            title="One model, set up two ways",
            script=L(
                novice=(
                    "This map shows requests on their way to a model. A "
                    "model is a trained program that turns an input into an "
                    "answer, and NVIDIA Dynamo-Triton, once called Triton "
                    "Inference Server, is the software that lets other "
                    "programs reach it. Requests come in from the left and "
                    "are run on the graphics processor on the right. The "
                    "same model is set up twice. In the top lane, requests "
                    "may wait briefly and be handled as a group. In the "
                    "dashed bottom lane, each is handled alone. Both lanes "
                    "will get exactly the same 68 requests, so you can "
                    "compare them."
                ),
                standard=(
                    "One map, read left to right: clients, Triton's HTTP "
                    "and gRPC endpoints, then one model configured two "
                    "ways on one GPU. The top lane has a scheduler queue, "
                    "the dynamic batcher and a model instance. The dashed "
                    "lane is the same model with batching off: a queue, an "
                    "instance, and nothing between them. Both receive the "
                    "same 68 requests at the same instants. Nothing has "
                    "arrived yet."
                ),
                expert=(
                    "Clients, frontend, two configurations of one model, "
                    "one GPU. Same 68 arrivals to both."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="two-settings",
            title="Two settings: how many, and how long",
            script=L(
                novice=(
                    "Everything that follows comes from two lines in a "
                    "settings file, kept in a folder called the model "
                    "repository. One line says the model can take up to 8 "
                    "requests in a single run; a group run together is "
                    "called a batch. The other says a request may be kept "
                    "waiting up to 2 milliseconds, two thousandths of a "
                    "second, to let a batch gather. In this twin, one run "
                    "costs 2 milliseconds plus half a millisecond per "
                    "request. Those costs are made up, but the pattern is "
                    "real: most of a run's cost does not depend on how "
                    "many requests share it."
                ),
                standard=(
                    "The model loads from the model repository with two "
                    "settings that matter here: max_batch_size 8, and a "
                    "dynamic_batching block with "
                    "max_queue_delay_microseconds 2000. The delay is the "
                    "longest the batcher may hold a request back to wait "
                    "for others; Triton's default is 0. One instance is "
                    "created on the GPU. The twin's cost model is 2 ms per "
                    "execution plus 0.5 ms per request, which is "
                    "illustrative."
                ),
                expert=(
                    "config.pbtxt: max_batch_size 8, delay 2,000 us, one "
                    "instance. exec(b) = 2 + 0.5 b ms, illustrative."
                ),
            ),
            camera=frame("queue", "batcher", "instance", "model-repo", "single-instance"),
            region_ids=["model-repo", "instance", "single-instance"],
            layer_reveal=_SCHEDULING,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="held-for-no-one",
            title="A lone request, held for no one",
            script=L(
                novice=(
                    "The first request arrives, and no other is coming for "
                    "a long while. In the bottom lane the model starts on "
                    "it straight away. In the top lane it sits in the "
                    "queue. The batcher cannot know that nobody else is on "
                    "the way, so it does what it was told and waits 2 "
                    "milliseconds for company, with the graphics processor "
                    "standing idle. This is the honest price of the idea. "
                    "When requests are rare, waiting to share a ride just "
                    "makes each one slower: 4.5 milliseconds instead of "
                    "2.5."
                ),
                standard=(
                    "The first request arrives alone. With batching off it "
                    "goes straight to the instance. In the top lane the "
                    "batcher cannot form a batch of 8, so it holds the "
                    "request for the configured 2 ms while the instance "
                    "is free, then sends a batch of one. Latency is 4.5 ms "
                    "against 2.5 ms unbatched, and no GPU time is saved. "
                    "At low load the delay is pure cost, and the playback "
                    "dwells here for that reason."
                ),
                expert=(
                    "Lone arrival: held 2 ms with the instance idle, then "
                    "a batch of 1. 4.5 vs 2.5 ms. The cost."
                ),
            ),
            camera=frame("clients", "frontend", "queue", "batcher", pad=3.0),
            region_ids=["clients", "frontend", "queue", "batcher"],
            layer_reveal=_SCHEDULING,
            trace_cursor=2,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "A request that arrived alone was just held for 2 "
                        "milliseconds and then sent on alone. Now requests "
                        "start arriving steadily, one every millisecond. "
                        "The batcher again holds the first one for its 2 "
                        "milliseconds. What do you think leaves for the "
                        "model when that wait is over?"
                    ),
                    standard=(
                        "A stream begins at one request per millisecond, "
                        "and the batcher holds the first for the "
                        "configured 2 ms. What leaves when the delay "
                        "expires?"
                    ),
                    expert=(
                        "Stream at 1 request/ms, 2 ms delay. What is "
                        "dispatched at expiry?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "The first request alone, just as before. "
                                "The wait is the same 2 milliseconds, so "
                                "the result is the same."
                            ),
                            standard=(
                                "The first request alone, as in the last "
                                "beat: a batch of one."
                            ),
                            expert=(
                                "A batch of one, as before."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "Nothing yet. The batcher keeps waiting "
                                "until it has collected a full group of "
                                "eight requests, and only then sends them."
                            ),
                            standard=(
                                "Nothing yet: the batcher keeps holding "
                                "until it has a full batch of eight."
                            ),
                            expert=(
                                "Nothing: it waits for eight."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "Three requests together as one group. Two "
                                "more arrive while the first is being "
                                "held, and all three run in a single pass."
                            ),
                            standard=(
                                "Three requests as one batch: two more "
                                "arrive inside the window and ride with "
                                "the first."
                            ),
                            expert=(
                                "Three requests, one batch."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "The batcher holds the first request for 2 "
                        "milliseconds. Two more arrive during that time, "
                        "and all three leave together as one group. The "
                        "model runs once, for 3.5 milliseconds, where it "
                        "would otherwise have run three times at 2.5 "
                        "milliseconds each. The saving comes from the "
                        "fixed part of the cost of a run, which is paid "
                        "once. The first request waited 2 milliseconds, "
                        "the second 1, and the third did not wait at all. "
                        "The batcher does not wait for a full group of "
                        "eight: when the time is up it sends what it has."
                    ),
                    standard=(
                        "The batcher holds the first for 2 ms, two more "
                        "arrive inside that window, and all three leave as "
                        "one batch. One execution of 3.5 ms replaces three "
                        "of 2.5 ms, because the fixed cost of an execution "
                        "is paid once. The first request waited 2 ms, the "
                        "second 1 ms, the third not at all. When the delay "
                        "expires the batch is sent as it is, not held for "
                        "eight."
                    ),
                    expert=(
                        "Three arrive inside the 2 ms window and leave as "
                        "one batch: one 3.5 ms execution replaces three of "
                        "2.5 ms, fixed cost paid once. Waits of 2, 1 and 0 "
                        "ms. On expiry the batch goes as is."
                    ),
                ),
            ),
        ),
        TourStep(
            id="waits-to-ride-together",
            title="They wait a little, and ride together",
            script=L(
                novice=(
                    "Now requests arrive quickly, one every millisecond. "
                    "The first waits in the queue as before. This time a "
                    "second arrives a millisecond later, and a third just "
                    "as the 2 milliseconds run out. The batcher sends all "
                    "three to the graphics processor as one batch. Run "
                    "together they take 3.5 milliseconds. Run one after "
                    "another they would take 7.5. The first request gave "
                    "up 2 milliseconds, and in exchange all three are "
                    "finished sooner than the third would have been on "
                    "its own. In the bottom lane, one of the three is "
                    "running and the other two are already waiting in "
                    "line."
                ),
                standard=(
                    "A stream begins: one request per millisecond. The "
                    "batcher holds the first for 2 ms, two more arrive "
                    "inside that window, and all three leave as one "
                    "batch. One execution of 3.5 ms replaces three of "
                    "2.5 ms, because the fixed cost of an execution is "
                    "paid once. The first request waited 2 ms, the second "
                    "1 ms, the third not at all. That is the idea: "
                    "requests wait a little so they can ride together. "
                    "Unbatched, the same three are one executing and two "
                    "queued."
                ),
                expert=(
                    "Three arrivals in one delay window: one batch, 3.5 "
                    "ms, not 3 x 2.5. Holds 2/1/0 ms."
                ),
            ),
            camera=frame("queue", "batcher", "instance", "gpu", "single-queue", "single-instance"),
            region_ids=["queue", "batcher", "instance", "gpu"],
            layer_reveal=_EXECUTION,
            trace_cursor=5,
            duration_ms=32_000,
            photo_id="hgx-b200-board",
        ),
        TourStep(
            id="batches-find-the-rate",
            title="The batch size finds the arrival rate",
            script=L(
                novice=(
                    "The stream goes on, and the top lane settles into a "
                    "rhythm. While the graphics processor works on one "
                    "batch, four more requests arrive. The moment it is "
                    "free, those four go in together. Nobody is being "
                    "held back on purpose now; requests wait only because "
                    "the processor is busy, and the groups form by "
                    "themselves. Four requests every 4 milliseconds is "
                    "exactly the pace they arrive at, so the top lane "
                    "keeps up."
                ),
                standard=(
                    "By 125 ms the batched copy runs batches of four: "
                    "4 ms each, during which four more requests arrive. "
                    "It keeps pace with 1,000 requests a second. Requests "
                    "now queue because the instance is busy, not because "
                    "the batcher holds them, and the longest queue wait, "
                    "3 ms, is already above the 2 ms delay. The longest "
                    "deliberate hold is still 2 ms."
                ),
                expert=(
                    "Steady state: batch 4 per 4 ms = 1,000 req/s. Queue "
                    "wait 3 ms > delay; batcher hold still <= 2 ms."
                ),
            ),
            camera=frame("queue", "batcher", "instance", "gpu", "single-queue", "single-instance"),
            region_ids=["queue", "batcher", "instance", "gpu"],
            layer_reveal=_EXECUTION,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-at-a-time-falls-behind",
            title="One at a time falls behind",
            script=L(
                novice=(
                    "Look at the bottom lane. It can finish one request "
                    "every 2.5 milliseconds, which is 400 a second, and "
                    "1,000 a second were arriving. So a line built up. "
                    "When the top lane has answered all 48 requests of "
                    "the stream, the bottom lane has answered 20 and has "
                    "27 still waiting. Nothing is lost; those requests "
                    "are simply late. The last one will be answered 73 "
                    "milliseconds after it arrived. The slowest in the "
                    "top lane took 7."
                ),
                standard=(
                    "At 152 ms the batched copy has answered all 48 "
                    "stream requests in 13 executions, worst latency "
                    "7 ms, 923 requests a second. The unbatched copy has "
                    "answered 20, with 27 queued; its ceiling is 400 a "
                    "second. It drops nothing, because Triton's default "
                    "queue has no limit and no timeout. It gets slower "
                    "instead, and its last request will take 73 ms."
                ),
                expert=(
                    "t = 152 ms. Dynamic: 48 in 13 batches, 7 ms max. "
                    "Baseline: 27 queued, ceiling 400 req/s, 73 ms to "
                    "come."
                ),
            ),
            camera=frame("single-queue", "single-instance", "gpu", "instance", "metrics"),
            region_ids=["single-queue", "single-instance", "gpu"],
            layer_reveal=_EXECUTION,
            trace_cursor=7,
            duration_ms=26_000,
        ),
        TourStep(
            id="delay-bounds-the-hold",
            title="What the delay does not promise",
            script=L(
                novice=(
                    "Later, sixteen requests arrive at the same instant. "
                    "Eight is a full batch, so the first eight leave at "
                    "once with no waiting at all. The other eight wait 6 "
                    "milliseconds, three times the 2-millisecond setting. "
                    "The setting was not broken. It limits how long the "
                    "batcher may hold a request back on purpose while "
                    "the processor is free. These eight were waiting "
                    "because the processor was busy, which is a "
                    "different thing. The counter of requests held past "
                    "the limit still reads zero."
                ),
                standard=(
                    "A burst of 16 arrives. A maximum-size batch is sent "
                    "immediately, so eight leave with zero hold. The "
                    "other eight wait 6 ms for the busy instance, three "
                    "times the configured delay, and the hero counter "
                    "stays at 0: the delay bounds the batcher's own "
                    "hold, not time spent waiting for an instance. "
                    "Bounding total queue time takes more instances or a "
                    "queue policy with a timeout. The documentation "
                    "does not spell this case out; the scheduler's "
                    "source code does, measuring the delay from the "
                    "oldest request's arrival and forming a batch only "
                    "when an instance can take it."
                ),
                expert=(
                    "Burst of 16: 8 dispatched full, 8 wait 6 ms for the "
                    "instance. Hold 0; the delay bounds the hold only."
                ),
            ),
            camera=frame("queue", "batcher", "instance", "gpu"),
            region_ids=["queue", "batcher", "instance"],
            layer_reveal=_EXECUTION,
            trace_cursor=10,
            duration_ms=28_000,
        ),
        TourStep(
            id="writes-without-waiting",
            title="For a model that writes, the batch should not wait for its longest reply",
            script=L(
                novice=(
                    "Every request in this trace is answered in one go. "
                    "A chatbot's model is different: it writes its answer "
                    "one small piece at a time, one trip through the GPU "
                    "per piece, and one answer can be thirty times longer "
                    "than another. If a group of eight answers is started "
                    "together and nothing new may join until the longest "
                    "is finished, seats sit empty: in this twin's example "
                    "the GPU uses 58 of every 100 seats it offers. A short "
                    "answer then spends most of its time waiting behind "
                    "other groups' long ones, about nine times longer "
                    "than it needs. Triton's TensorRT-LLM backend has a "
                    "setting for this, in-flight batching, where a waiting "
                    "request takes a seat the moment one is free. The "
                    "model and the answer lengths are illustrative, and "
                    "the time to read the prompt is left out. The "
                    "Generate page shows both."
                ),
                standard=(
                    "Everything in this trace is one execution per "
                    "request. A model that generates runs one decode step "
                    "per token, and replies here range from 16 to 512 "
                    "tokens. Held until its longest reply finishes, a "
                    "batch of 8 uses 58% of its slot-steps, and at 85% "
                    "load a reply of 64 tokens or fewer takes 1.83 s end "
                    "to end against 0.20 s when TensorRT-LLM's "
                    "batching_strategy is inflight_fused_batching, which "
                    "lets finished sequences leave and queued requests "
                    "join at every step: 1.70 times the tokens per "
                    "second, saturated. NVIDIA names the setting; reading "
                    "V1 as run to completion, the model shape and the "
                    "lengths are this twin's, and prefill is not "
                    "modelled. The Generate page has the tables and the "
                    "slot strip."
                ),
                expert=(
                    "Generative decode: V1 (read as run to completion) "
                    "58% occupancy at B=8; in flight 1.70x tokens/s, short "
                    "replies 1.83 s → 0.20 s. Prefill not modelled."
                ),
            ),
            camera=frame("queue", "batcher", "instance", "gpu"),
            region_ids=["batcher", "instance", "gpu"],
            layer_reveal=_EXECUTION,
            trace_cursor=10,
            duration_ms=30_000,
        ),
        TourStep(
            id="ledgers-closed",
            title="Both ledgers closed",
            script=L(
                novice=(
                    "Both lanes are finished and the books balance: 68 "
                    "requests in, 68 answered, none lost, in each. The "
                    "top lane ran the model 19 times and used 72 "
                    "milliseconds of the graphics processor. The bottom "
                    "lane ran it 68 times and used 170. Sharing a ride "
                    "was a good bargain while the road was busy and a "
                    "bad one while it was empty. The timings in this "
                    "tour are made-up numbers chosen to show the shape. "
                    "A real model has to be measured, and NVIDIA "
                    "supplies tools for that."
                ),
                standard=(
                    "The ledgers close: 68 arrived, 68 served, 0 dropped "
                    "in both copies, and no request held by the batcher "
                    "past the delay. Batched: 19 executions, 72 ms of "
                    "GPU time. Unbatched: 68 executions, 170 ms. The "
                    "cost was at low load, 4.5 ms against 2.5 ms for a "
                    "lone request. With Triton's default delay of 0 the "
                    "same arrivals need 20 executions, so most of the "
                    "gain here is the batching and little is the delay. "
                    "All timings are illustrative."
                ),
                expert=(
                    "68 = 68, 0 dropped, 0 over-held. 19 batches / 72 ms "
                    "vs 68 / 170 ms. Timings illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["clients", "metrics"],
            layer_reveal=_OUTSIDE,
            trace_cursor=12,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="dynamo-triton-tour",
        title="Requests wait a little so they can ride together",
        intro=L(
            novice=(
                "A guided walk through 68 requests arriving at a model "
                "server, narrated beat by beat, showing when a short wait "
                "pays off and when it does not. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through dynamic batching: one arrival "
                "sequence, one model, two configurations. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated dynamic-batching walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PipelineAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
