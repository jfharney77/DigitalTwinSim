"""Use-case build sheets for the Dynamo-Triton twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The first is NVIDIA's own tutorial example, with
NVIDIA's measured figures; the other two are representative, not named
deployments, and their numbers come from this twin's illustrative trace."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="nvidia-tutorial-text-recognition",
        title="NVIDIA's tutorial: a text-recognition model under concurrent load",
        summary=(
            "Sourced. The example in Triton's own conceptual guide: one "
            "model, one GPU, dynamic batching turned on and then a second "
            "instance added."
        ),
        narrative=[
            (
                "NVIDIA's conceptual guide takes a text-recognition model, "
                "caps its batch size at 8, and measures it with Performance "
                "Analyzer at request concurrency 2 to 16 (the number of "
                "requests the tool keeps outstanding), each request "
                "carrying two items. With no dynamic batching and one "
                "instance, throughput at concurrency 16 is 975 inferences "
                "a second and 95th-percentile client latency is 34.0 ms."
            ),
            (
                "Adding an empty dynamic_batching block to the "
                "configuration, which leaves the queue delay at its "
                "default of 0, gives 3,188 inferences a "
                "second and 10.6 ms. Adding a second model instance gives "
                "4,134 and 8.2 ms. At concurrency 2 the same "
                "changes do much less: 956, 998 and 1,446 a second. "
                "Batching needs company to work, which is the pattern "
                "this twin's trace shows with its lone requests and its "
                "stream."
            ),
            (
                "These are NVIDIA's measurements of its own example, and "
                "the guide does not describe its hardware beyond "
                "mentioning an A100 in passing. It "
                "also states the limit: not all elements of execution can "
                "be perfectly parallelized, and enabling every feature is "
                "not a one-size-fits-all solution."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="dynamo-triton", qty=1,
                rationale="One server holding the tutorial's model repository.",
            ),
            UseCaseItem(
                category_id="model-repository", option_id="max-batch-size", qty=1,
                rationale="The tutorial caps the batch at 8, as the twin does.",
            ),
            UseCaseItem(
                category_id="scheduling", option_id="dynamic-batcher", qty=1,
                rationale="The one-block change that takes 975 to 3,188 inferences a second (NVIDIA's figures).",
            ),
            UseCaseItem(
                category_id="instances", option_id="multiple-instances", qty=2,
                rationale="Two instances on the GPU: 4,134 inferences a second, less than double.",
            ),
            UseCaseItem(
                category_id="measurement", option_id="perf-analyzer", qty=1,
                rationale="Every figure in the tutorial comes from this tool.",
            ),
        ],
        outcomes=[
            Stat(label="Basis", value="Sourced: NVIDIA's Triton conceptual guide, part 2"),
            Stat(label="Throughput, concurrency 16", value="975, then 3,188, then 4,134 inferences a second"),
            Stat(label="p95 latency, concurrency 16", value="34.0, then 10.6, then 8.2 ms"),
            Stat(label="Throughput, concurrency 2", value="956, then 998, then 1,446 a second"),
        ],
    ),
    UseCase(
        id="quiet-internal-service",
        title="A quiet internal service that should not wait for anyone",
        summary=(
            "Representative. A model called a few times a minute by "
            "staff tools, where every request arrives alone."
        ),
        narrative=[
            (
                "An internal document classifier gets a request every few "
                "seconds. No two requests are ever in the queue together, "
                "so there is nothing for a batcher to combine. This is "
                "the trace's lone phase, permanently."
            ),
            (
                "With a 2 ms queue delay every request would be held for "
                "the full delay and then run as a batch of one: 4.5 ms "
                "instead of 2.5 ms in the twin's cost model, with no GPU "
                "time saved. The right setting is the default delay of "
                "0. The dynamic batcher can still be enabled, because "
                "with no delay it costs a lone request nothing and it "
                "will combine requests on the day traffic arrives in a "
                "clump."
            ),
            (
                "The lesson generalizes beyond this server. A wait that "
                "exists to gather companions is wasted when there are "
                "none. The repo's DellDesksideAgenticAI twin makes the "
                "same point about a different queue."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="dynamo-triton", qty=1,
                rationale="One server; the model shares its GPU with others.",
            ),
            UseCaseItem(
                category_id="scheduling", option_id="dynamic-batcher", qty=1,
                rationale="Enabled, so that clumps of requests are combined when they occur.",
            ),
            UseCaseItem(
                category_id="queue-delay", option_id="delay-zero", qty=1,
                rationale="A lone request leaves at once: 2.5 ms, the same as unbatched (illustrative).",
            ),
            UseCaseItem(
                category_id="instances", option_id="one-instance", qty=1,
                rationale="One instance is idle almost all the time already.",
            ),
        ],
        outcomes=[
            Stat(label="Basis", value="Representative; timings from this twin's illustrative trace"),
            Stat(label="Lone request, delay 0", value="2.5 ms"),
            Stat(label="Lone request, 2 ms delay", value="4.5 ms"),
            Stat(label="GPU time saved by waiting", value="0"),
        ],
    ),
    UseCase(
        id="busy-api-with-a-latency-budget",
        title="A busy public endpoint with a latency budget",
        summary=(
            "Representative. An image model behind a public API: "
            "sustained traffic above what one-at-a-time execution can "
            "serve, and a promise about response time."
        ),
        narrative=[
            (
                "Traffic runs at about 1,000 requests a second. One "
                "request per execution tops out at 400 a second in the "
                "twin's cost model, so without batching the queue grows "
                "without limit while the traffic lasts; the trace's "
                "unbatched lane ends its 48-request stream 27 requests "
                "behind. With the dynamic batcher the model settles at "
                "batches of four and keeps pace, with a worst latency of "
                "7 ms."
            ),
            (
                "The latency promise needs more than the batcher's "
                "delay. The delay bounds how long the batcher holds a "
                "request while an instance is free. It does not bound "
                "the wait for a busy instance: in the trace's burst, "
                "eight requests wait 6 ms under a 2 ms delay. A second "
                "instance shortens that wait. A queue policy with a "
                "timeout turns a late answer into a prompt rejection "
                "the client can retry elsewhere."
            ),
            (
                "The numbers are then found by measurement on the real "
                "model, starting from the default configuration as "
                "NVIDIA recommends. The repo's GPU twin explains why the "
                "batch is cheaper per request, and the PhysicsStorage "
                "app shows the same queueing knee the unbatched lane "
                "runs into."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="dynamo-triton", qty=1,
                rationale="One server per GPU node; replicas behind a load balancer.",
            ),
            UseCaseItem(
                category_id="model-repository", option_id="max-batch-size", qty=1,
                rationale="8 here; the real limit is set by the model and by GPU memory.",
            ),
            UseCaseItem(
                category_id="scheduling", option_id="dynamic-batcher", qty=1,
                rationale="923 requests a second on the stream against 400 unbatched (illustrative).",
            ),
            UseCaseItem(
                category_id="queue-delay", option_id="delay-nonzero", qty=1,
                rationale="A small delay, tried only after measuring the default.",
            ),
            UseCaseItem(
                category_id="instances", option_id="multiple-instances", qty=2,
                rationale="Shortens the wait for a busy instance, which the delay does not bound.",
            ),
            UseCaseItem(
                category_id="queue-policy", option_id="timeout-reject", qty=1,
                rationale="Bounds total time in the queue by rejecting what cannot be served in time.",
            ),
            UseCaseItem(
                category_id="measurement", option_id="model-analyzer", qty=1,
                rationale="Searches batch size, delay and instance count against the latency budget.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="kubernetes", qty=1,
                rationale="Scales replicas; each replica batches its own share of the traffic.",
            ),
        ],
        outcomes=[
            Stat(label="Basis", value="Representative; timings from this twin's illustrative trace"),
            Stat(label="Stream throughput", value="923 requests a second batched, 400 unbatched"),
            Stat(label="Worst stream latency", value="7 ms batched, 73 ms unbatched"),
            Stat(label="Burst queue wait under a 2 ms delay", value="6 ms, for a busy instance"),
        ],
    ),
]
