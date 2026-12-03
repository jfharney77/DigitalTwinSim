"""Request-path map data: NVIDIA Dynamo-Triton, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: one model and one instance stand for however many a server holds
(project scope guardrail: a correct mental model over real counts).

Left to right, the map reads as the direction a request travels:

* the **clients** that send requests, and Triton's **frontend** (its HTTP
  and gRPC endpoints). Both span the full height, because the same requests
  feed both lanes;
* the top lane, the configured model: the **scheduler queue**, then the
  **dynamic batcher**, then the **model instance**;
* the bottom lane, the same model with batching off: a queue and an
  instance drawn the same size and at the same positions, and nothing
  between them;
* the **GPU**, spanning both lanes;
* under both lanes, off the request path: the **model repository** that
  holds the configuration, and the **metrics** endpoint the ledger is read
  from.

The geometry lessons, all pinned by tests: the request path runs strictly
left to right; the batcher is the only thing between the queue and the
instance, so the wait happens before the GPU and nowhere else; the two
lanes are the same model (queues and instances identical in size and
column) and differ only in the batcher's column, which is empty in the
bottom lane; the GPU spans both; and the repository and metrics lie below
the lanes, off the path.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, PipelineAnatomy, PipelineRegion, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_HGX_B200_BOARD = Photo(
    url="/photos/hgx-b200-board-1600.webp",
    caption=(
        "An NVIDIA HGX B200 baseboard on show at COMPUTEX 2024: eight "
        "data-centre GPUs under tall heatsinks. An example of the GPU "
        "hardware an inference server's model instance runs on; the twin "
        "names no GPU model."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)

PATH_ILLO = Photo(
    url="/triton-dynamic-batching.svg",
    caption=(
        "Dynamic batching, schematically: on the left, three requests run "
        "one at a time and the fixed cost of a run is paid three times; on "
        "the right, the same three are held briefly and run as one batch."
    ),
    credit="Schematic illustration by this project — not an NVIDIA image",
)

ANATOMY = PipelineAnatomy(
    id="dynamo-triton",
    name="NVIDIA Dynamo-Triton · dynamic batching path",
    vendor="NVIDIA (open source, BSD 3-Clause)",
    form_factor=(
        "Inference serving software, delivered as containers on NVIDIA NGC "
        "and as source on GitHub"
    ),
    generation=(
        "Renamed from NVIDIA Triton Inference Server on March 18, 2025; "
        "release 2.75.0 (container 26.11) when last checked, "
        "November 27, 2026"
    ),
    year=2025,
    width=100,
    height=64,
    overview=L(
        novice=(
            "A trained model is a program that turns an input into an "
            "answer: a photo into a label, a sentence into a translation. "
            "To be useful it has to be reachable, so it is put on a server "
            "that accepts requests over the network and sends answers back. "
            "NVIDIA Dynamo-Triton is that server. NVIDIA called it Triton "
            "Inference Server until March 2025, and most of its "
            "documentation still does. This twin looks at one decision the "
            "server makes for every request: send it to the graphics "
            "processor (GPU) immediately, or hold it a moment so that "
            "others can join it. A GPU handles a group of requests, called "
            "a batch, in barely more time than it handles one, so a short "
            "wait can mean far more answers per second. The map shows the "
            "same model set up twice. In the top lane requests pass "
            "through a queue and a batcher, which decides when a group "
            "leaves. In the dashed bottom lane each request goes in alone. "
            "Both lanes share one GPU on the right. Underneath are the "
            "folder the settings come from and the counters that keep "
            "score. The cost of waiting is real, and the trace shows it: "
            "when requests are rare, the patient lane is the slower one."
        ),
        plain=(
            "NVIDIA Dynamo-Triton, formerly NVIDIA Triton Inference Server, "
            "is open-source software that serves trained models over HTTP "
            "and gRPC. It loads models from a model repository, runs them "
            "through backends (TensorRT, PyTorch, ONNX Runtime, OpenVINO, "
            "Python and others) on GPUs or CPUs, and schedules requests "
            "for each model. This twin follows one scheduling feature, "
            "dynamic batching: the server combines separate requests for "
            "the same model into one batch, optionally holding a request "
            "for up to a configured delay to let a batch form. The map "
            "draws the request path left to right for one model in two "
            "configurations, with the dynamic batcher on top and batching "
            "off below, sharing one GPU. The trace sends both the same 68 "
            "requests and compares the ledgers."
        ),
        standard=(
            "NVIDIA Dynamo-Triton is inference serving software: it puts "
            "trained models behind HTTP/REST and gRPC endpoints and "
            "decides how requests for each model reach the hardware. "
            "NVIDIA renamed it from Triton Inference Server in March 2025, "
            "when it became part of the NVIDIA Dynamo Platform; the "
            "documentation and the GitHub repository still use the older "
            "name. It is open source under the BSD 3-Clause licence and is "
            "also supported as part of NVIDIA AI Enterprise. Models live "
            "in a model repository, each with a configuration file, and "
            "run through backends for TensorRT, PyTorch, ONNX, OpenVINO, "
            "Python, RAPIDS FIL and more. This twin isolates one "
            "feature. Dynamic batching lets the server combine individual "
            "inference requests into a batch, and its "
            "max_queue_delay_microseconds setting lets it hold a request "
            "briefly so that a larger batch can form. A batch costs "
            "little more than a single request, so throughput rises; "
            "each request pays a bounded wait. The map shows one model "
            "two ways on one GPU: queue, batcher and instance on top, and "
            "the same model with batching off below. NVIDIA Dynamo "
            "itself is a separate, newer framework for serving large "
            "language models across many nodes; Dynamo-Triton remains the "
            "general-purpose server."
        ),
        technical=(
            "NVIDIA Dynamo-Triton (formerly Triton Inference Server; "
            "release 2.75.0 / NGC container 26.11 as of November 2026), "
            "BSD-3-Clause, part of NVIDIA AI Enterprise. KServe-style "
            "HTTP/REST and gRPC frontends, C and Java APIs, Prometheus "
            "metrics. Model repository with config.pbtxt per model; "
            "backends TensorRT, PyTorch, ONNX, OpenVINO, Python, RAPIDS "
            "FIL; schedulers: default, dynamic batcher, sequence batcher, "
            "ensemble. Modelled here: dynamic_batching with "
            "max_batch_size 8, max_queue_delay_microseconds 2000, "
            "instance_group count 1, default queue policy. Asserted: "
            "arrived = served + executing + queued on every step in both "
            "configurations; requestsDropped = 0; maxQueueDelayExceeded = "
            "0 (batcher hold with a free instance never above the "
            "delay); latency = queue wait + exec(batch) per request. "
            "Geometry pinned: batcher alone between queue and instance; "
            "baseline lane identical minus the batcher; GPU spans both."
        ),
        expert=(
            "Dynamo-Triton (ex Triton Inference Server), BSD-3. Dynamic "
            "batcher: max_batch_size 8, max_queue_delay 2,000 us, 1 "
            "instance, against a batch-1 baseline on the same arrivals. "
            "Ledger exact; delay bounds the batcher hold, not queue time."
        ),
    ),
    regions=[
        PipelineRegion(
            id="clients", kind="client", label="Clients",
            x=2, y=8, w=10, h=40,
            description=(
                "The applications that send inference requests: a web "
                "service, a batch job, another model's pipeline. Each "
                "request names a model and carries its input tensors (the "
                "arrays of numbers a model takes). Clients do not form "
                "batches here; each sends one item at a time and does not "
                "know what else is in flight. That is the situation "
                "dynamic batching exists for. A client that already has "
                "many items can send them as one request with a batch "
                "dimension, and Triton counts that toward the model's "
                "maximum batch size. NVIDIA publishes client libraries for "
                "Python and C++, with Java examples, and a load tool, Performance "
                "Analyzer, that plays this role in tests."
            ),
        ),
        PipelineRegion(
            id="frontend", kind="frontend", label="HTTP / gRPC",
            x=15, y=8, w=8, h=40,
            description=(
                "Triton's network endpoints. The server speaks HTTP/REST "
                "and gRPC using a protocol based on the community KServe "
                "inference protocol, and it also exposes a C API so the "
                "same core can be linked into an application with no "
                "network hop. The frontend decodes a request, finds the "
                "model it names, and hands the request to that model's "
                "scheduler. It spans both lanes on the map because both "
                "configurations receive the same requests. Its own "
                "processing time is not modelled in this twin."
            ),
        ),
        PipelineRegion(
            id="queue", kind="queue", label="Scheduler queue",
            x=27, y=8, w=20, h=16,
            description=(
                "Where a request waits. Each model has a scheduler, and a "
                "model with dynamic batching enabled has a queue in front "
                "of its instances. A request sits here for one of two "
                "reasons, and the trace keeps them apart: the batcher is "
                "holding it to let a batch form, or every instance of the "
                "model is busy. By default the queue has no size limit and "
                "no timeout, so an overloaded model becomes slow instead "
                "of refusing requests. A queue policy can change that: a "
                "maximum queue size, and a timeout after which a request "
                "is rejected or deferred. The dynamic batcher can also "
                "keep several priority levels. None of those is set in "
                "this twin."
            ),
        ),
        PipelineRegion(
            id="batcher", kind="batcher", label="Dynamic batcher",
            x=50, y=8, w=10, h=16,
            description=(
                "The part that decides when a group of requests leaves for "
                "the model. Triton's documentation describes dynamic "
                "batching as a feature that allows inference requests to "
                "be combined by the server, so that a batch is created "
                "dynamically. The rules the twin follows are the "
                "documented ones. If a batch of the maximum size can be "
                "formed, it is sent immediately. If not, and a queue delay "
                "is configured, the batcher waits, as long as no request "
                "is delayed longer than max_queue_delay_microseconds; "
                "when the delay expires the batch is sent as it is. The "
                "default delay is 0, which means the batcher never holds "
                "a request on purpose and batches only what has piled up "
                "while the instance was busy. Preferred batch sizes can "
                "also be listed; NVIDIA advises against them for most "
                "models, and the twin sets none. In the scheduler's "
                "source code the delay is compared with the time since "
                "the oldest queued request arrived, and only once an "
                "instance can take a batch, so a request that has "
                "already waited that long for a busy instance leaves the "
                "moment the instance is free. It sits alone between "
                "the queue and the instance because that is the only "
                "place the deliberate wait happens."
            ),
        ),
        PipelineRegion(
            id="instance", kind="instance", label="Model instance",
            x=64, y=8, w=13, h=16,
            description=(
                "One loaded copy of the model, able to run one batch at a "
                "time. A backend does the running: TensorRT, PyTorch, "
                "ONNX Runtime, OpenVINO, Python, RAPIDS FIL (tree models) "
                "and others, each a plug-in behind one backend API. The "
                "instance_group setting says how many instances to create "
                "and where; the default is one per GPU. More instances "
                "let several batches run at once and shorten the queue, "
                "at the cost of memory, and NVIDIA's tutorial says of its "
                "own example that linear scaling will not be achieved. "
                "This twin keeps one. Its "
                "execution time is modelled as 2 ms plus 0.5 ms per "
                "request in the batch, which is illustrative."
            ),
        ),
        PipelineRegion(
            id="single-queue", kind="baseline", label="Batching off: queue",
            x=27, y=32, w=20, h=16,
            description=(
                "The same model's queue in the comparison configuration, "
                "where requests are not combined. Each request waits for "
                "the instance and is run on its own, first come first "
                "served. It is drawn dashed because it is a second "
                "configuration of the same model, shown beside the first "
                "so the two ledgers can be read together; a real server "
                "would run one or the other. The batch-of-one behaviour "
                "is this twin's baseline: in Triton a model whose clients "
                "send single requests and which has no dynamic_batching "
                "block runs each request as it was sent."
            ),
        ),
        PipelineRegion(
            id="single-instance", kind="baseline", label="Same instance",
            x=64, y=32, w=13, h=16,
            description=(
                "The same model instance, the same size and in the same "
                "column as the one above, executing one request at a "
                "time. Each execution takes 2.5 ms in the twin's cost "
                "model, so this lane can serve at most 400 requests a "
                "second. Nothing is drawn between it and its queue: where "
                "the top lane has a batcher, this lane has a gap."
            ),
        ),
        PipelineRegion(
            id="gpu", kind="gpu", label="GPU",
            photo=PHOTO_HGX_B200_BOARD,
            x=81, y=8, w=16, h=40,
            description=(
                "The accelerator both configurations run on. A GPU "
                "processes a batch in parallel, and much of the cost of "
                "one execution does not depend on how many requests are "
                "in it: launching the work, and streaming the model's "
                "weights through the memory system. A larger batch "
                "spreads that fixed cost over more requests and does more "
                "arithmetic per byte moved. The GPU twin in this repo "
                "shows the same effect as a roofline. The benefit has a "
                "limit, and NVIDIA's own tutorial says so: not all "
                "elements of execution can be perfectly parallelized, "
                "resulting in longer execution time for larger batches. "
                "Triton also runs models on CPUs and, NVIDIA says, on "
                "non-NVIDIA accelerators."
            ),
        ),
        PipelineRegion(
            id="model-repo", kind="config", label="Model repository",
            x=27, y=54, w=20, h=7,
            description=(
                "A directory, local or in cloud object storage, with one "
                "folder per model: its versioned files and a "
                "configuration file, config.pbtxt. The settings this twin "
                "turns on live there: max_batch_size, the "
                "dynamic_batching block with its queue delay, and "
                "instance_group. Changing how a model is batched is an "
                "edit to this file, not to the model or the client. "
                "NVIDIA's recommended process is to enable the dynamic "
                "batcher with defaults, measure with Performance "
                "Analyzer, and only then try a larger batch size or a "
                "non-zero delay."
            ),
        ),
        PipelineRegion(
            id="metrics", kind="metrics", label="Metrics: the ledger",
            x=50, y=54, w=27, h=7,
            description=(
                "Triton publishes Prometheus-format metrics: per model, "
                "counts of requests and executions and cumulative queue "
                "and compute time. Requests divided by executions is the "
                "average batch size actually achieved. This twin's "
                "counters are the same kind of ledger, kept exactly: "
                "arrived equals served plus executing plus queued, "
                "nothing dropped, and for every request, latency equals "
                "queue wait plus execution time. It is drawn below the "
                "lanes because it observes the path and is not on it."
            ),
        ),
    ],
    stats=[
        Stat(label="Current name", value="NVIDIA Dynamo-Triton, formerly NVIDIA Triton Inference Server (renamed March 18, 2025)"),
        Stat(label="Licence", value="Open source, BSD 3-Clause; also supported in NVIDIA AI Enterprise"),
        Stat(label="Current release", value="2.75.0, NGC container 26.11, published November 17, 2026 (GitHub; checked November 27, 2026). The twin was built against 2.74.0 / 26.10"),
        Stat(label="Protocols", value="HTTP/REST and gRPC; C API and Java API in process"),
        Stat(label="Backends", value="TensorRT, PyTorch, ONNX, OpenVINO, Python, RAPIDS FIL and more"),
        Stat(label="Default queue delay", value="0 microseconds: the batcher does not hold requests unless told to"),
        Stat(label="NVIDIA's tutorial figure", value="975 to 3,188 inferences a second with dynamic batching, one text-recognition model, one GPU, Performance Analyzer concurrency 16, two items per request"),
        Stat(label="This twin's cost model", value="2 ms per execution + 0.5 ms per request (illustrative)"),
        Stat(label="This twin's example", value="68 requests: 19 executions and 72 ms of GPU time batched, 68 and 170 ms unbatched (illustrative)"),
    ],
    photo=PATH_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA Developer — NVIDIA Dynamo-Triton, formerly NVIDIA Triton Inference Server (name, backends, AI Enterprise)",
            url="https://developer.nvidia.com/dynamo-triton",
        ),
        SourceLink(
            label="Triton Inference Server documentation — Batchers (dynamic batcher, queue delay, preferred sizes, queue policy, recommended process)",
            url="https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html",
        ),
        SourceLink(
            label="model_config.proto — field comments and defaults (max_queue_delay_microseconds, ModelQueuePolicy, instance_group)",
            url="https://github.com/triton-inference-server/common/blob/main/protobuf/model_config.proto",
        ),
        SourceLink(
            label="Triton conceptual guide, part 2 — dynamic batching and concurrent model execution, with Performance Analyzer results",
            url="https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tutorials/Conceptual_Guide/Part_2-improving_resource_utilization/README.html",
        ),
        SourceLink(
            label="GitHub — triton-inference-server/server (release 2.75.0 / container 26.11, BSD 3-Clause, feature list)",
            url="https://github.com/triton-inference-server/server",
        ),
        SourceLink(
            label="dynamic_batch_scheduler.cc in triton-inference-server/core — the batcher's source (delay measured from the oldest request's enqueue time; batch formed once an instance slot is available)",
            url="https://github.com/triton-inference-server/core/blob/main/src/dynamic_batch_scheduler.cc",
        ),
        SourceLink(
            label="NVIDIA Developer blog — editor's note on a Triton post: as of March 18, 2025, part of the NVIDIA Dynamo Platform and renamed NVIDIA Dynamo Triton",
            url="https://developer.nvidia.com/blog/fast-and-scalable-ai-model-deployment-with-nvidia-triton-inference-server/",
        ),
        SourceLink(
            label="NVIDIA press release, March 18, 2025 — NVIDIA Dynamo, 'the successor to NVIDIA Triton Inference Server'",
            url="https://nvidianews.nvidia.com/news/nvidia-dynamo-open-source-library-accelerates-and-scales-ai-reasoning-models",
        ),
        SourceLink(
            label="NVIDIA Developer Forums — NVIDIA Dynamo FAQ, opened March 18, 2025, last edited April 15, 2025 (Triton under the Dynamo Platform brand)",
            url="https://forums.developer.nvidia.com/t/nvidia-dynamo-faq/327484",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
BATCH_INTRO_TITLE = L(
    novice="How waiting a moment lets a server answer far more requests",
    plain="How dynamic batching trades a short wait for throughput",
    standard="Requests wait a little so they can ride together",
    technical="Dynamic batching against a batch-1 baseline, same arrivals",
    expert="Dynamic batcher ledger: 68 arrivals, two configurations",
)

BATCH_INTRO = L(
    novice=(
        "Watch 68 requests arrive at a server that runs a model on a "
        "graphics processor. The same requests are sent to two setups of "
        "the same model. The top lane may hold a request for up to 2 "
        "milliseconds so that others can join it and be handled in one go. "
        "The dashed bottom lane handles every request alone. The counters "
        "on the right keep score for both: how many arrived, how many are "
        "answered, how many are waiting, and two that should stay at zero "
        "the whole way, requests lost and requests held longer than the "
        "limit. Watch the start, where requests are rare and the patient "
        "lane is the slow one, and then the stream, where it is the only "
        "one keeping up."
    ),
    plain=(
        "The trace sends one fixed sequence of 68 requests to one model "
        "configured two ways on one GPU: with Triton's dynamic batcher "
        "(maximum batch 8, queue delay 2 ms) and with batching off. Four "
        "requests arrive far apart, then 48 at one per millisecond, then "
        "16 at once. The counters keep both ledgers. Dropped requests and "
        "requests held past the delay stay at 0. Lone requests are slower "
        "batched; the stream is served more than twice as fast."
    ),
    standard=(
        "One arrival sequence, served two ways. The top lane is a model "
        "with dynamic batching: up to 8 requests per execution, and a "
        "request may be held up to 2 ms for a batch to form. The dashed "
        "lane is the same model with batching off. Four lone requests show "
        "the cost: each is held the full delay and answered in 4.5 ms "
        "instead of 2.5. A stream of 1,000 requests a second shows the "
        "gain: batches form, and the batched copy keeps up where the "
        "unbatched one falls 27 requests behind. A burst of 16 shows what "
        "the delay does not bound. Every step carries the ledger: arrived "
        "equals served plus executing plus queued, with dropped and "
        "held-past-the-delay both at 0. The arrival times are fixed "
        "arithmetic and the execution times are illustrative; the "
        "batcher's rules are the ones in Triton's documentation."
    ),
    technical=(
        "Steps 0-1: idle, model load (max_batch_size 8, "
        "max_queue_delay_microseconds 2000, 1 instance). Steps 2-4: four "
        "lone requests, batch of 1 at delay expiry, 4,500 vs 2,500 us "
        "(max dwell on the hold). Steps 5-7: 48 requests at 1 kHz, "
        "batches 3, 3, 4 x 10, 2; 923.1 vs 400.0 req/s. Step 8: baseline "
        "backlog clears, 73,000 us max. Steps 9-11: burst of 16, two full "
        "batches, queue wait 6,000 us with batcher hold 0. Step 12: both "
        "ledgers closed."
    ),
    expert=(
        "68 arrivals; dynamic (8, 2,000 us) vs batch-1. 19 vs 68 "
        "executions, 72 vs 170 ms GPU; lone 4.5 vs 2.5 ms."
    ),
)
