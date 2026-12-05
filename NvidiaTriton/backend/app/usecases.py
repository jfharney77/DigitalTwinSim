"""Use-case build sheets for the Dynamo-Triton twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The first is NVIDIA's own tutorial example, with
NVIDIA's measured figures; the other two are representative, not named
deployments, and their numbers come from this twin's illustrative trace."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="nvidia-tutorial-text-recognition",
        title="NVIDIA's tutorial: a text-recognition model under concurrent load",
        summary=L(
            standard=(
                "Sourced. The example in Triton's own conceptual guide: one "
                "model, one GPU, dynamic batching turned on and then a second "
                "instance added."
            ),
            novice=(
                "Sourced, which means the numbers come from a published "
                "document. This is the example in Triton's own "
                "introductory guide. It takes one model on one GPU, "
                "switches on dynamic batching, and then adds a second copy "
                "of the model."
            ),
            expert=(
                "Sourced. Triton's conceptual-guide example: one model, "
                "one GPU, dynamic batching, then a second instance."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "NVIDIA's conceptual guide takes a text-recognition "
                    "model, caps its batch size at 8, and measures it with "
                    "Performance Analyzer at request concurrency 2 to 16 ("
                    + term(
                        "concurrency (Performance Analyzer)",
                        "the number of requests the tool keeps outstanding",
                    )
                    + "), each request carrying two items. With no dynamic "
                    "batching and one instance, throughput at concurrency "
                    "16 is 975 inferences a second and 95th-percentile "
                    "client latency is 34.0 ms."
                ),
                novice=(
                    "NVIDIA's introductory guide takes a model that reads "
                    "text in images and limits it to groups of at most 8. "
                    "It measures the model with the Performance Analyzer "
                    "tool. The tool keeps a set number of requests in "
                    "progress at the same time, called the concurrency, "
                    "and the guide tries values from 2 to 16. Each request "
                    "carries two items. With no dynamic batching and one "
                    "copy of the model, at a concurrency of 16, the model "
                    "gives 975 answers a second. The time within which 95 "
                    "out of 100 requests are answered, as seen by the "
                    "program that asked, is 34.0 milliseconds."
                ),
                expert=(
                    "NVIDIA's conceptual guide caps a text-recognition "
                    "model at batch 8 and measures it with Performance "
                    "Analyzer at concurrency 2 to 16, two items per "
                    "request. Unbatched with one instance at concurrency "
                    "16: 975 inferences a second, 34.0 ms p95 client "
                    "latency."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The guide then adds an empty dynamic_batching section "
                    "to the settings file. That switches grouping on and "
                    "leaves the waiting time at its standard value of 0. "
                    "The result is 3,188 answers a second and 10.6 "
                    "milliseconds. Adding a second copy of the model gives "
                    "4,134 a second and 8.2 milliseconds. With only 2 "
                    "requests in progress at a time, the same changes do "
                    "much less: 956, then 998, then 1,446 a second. "
                    "Grouping only works when there are other requests to "
                    "group with. This twin's story shows the same pattern, "
                    "with its requests that arrive alone and its steady "
                    "flow."
                ),
                expert=(
                    "An empty dynamic_batching block (delay at its default "
                    "0) gives 3,188 inferences a second and 10.6 ms; a "
                    "second instance gives 4,134 and 8.2 ms. At "
                    "concurrency 2: 956, 998 and 1,446. Batching needs "
                    "company, the pattern of this trace's lone requests "
                    "and stream."
                ),
            ),
            L(
                standard=(
                    "These are NVIDIA's measurements of its own example, and "
                    "the guide does not describe its hardware beyond "
                    "mentioning an A100 in passing. It "
                    "also states the limit: not all elements of execution can "
                    "be perfectly parallelized, and enabling every feature is "
                    "not a one-size-fits-all solution."
                ),
                novice=(
                    "These are NVIDIA's own measurements of its own "
                    "example. The guide does not describe the hardware it "
                    "used, apart from a passing mention of an A100 GPU. "
                    "The guide also says where the limits are. In its "
                    "words, not all elements of execution can be perfectly "
                    "parallelized. And it says that switching on every "
                    "feature is not a one-size-fits-all solution."
                ),
                expert=(
                    "NVIDIA's measurements of its own example, hardware "
                    "undescribed beyond a passing A100 mention. Stated "
                    "limits: not all elements of execution can be "
                    "perfectly parallelized, and enabling every feature is "
                    "not a one-size-fits-all solution."
                ),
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
        summary=L(
            standard=(
                "Representative. A model called a few times a minute by "
                "staff tools, where every request arrives alone."
            ),
            novice=(
                "Representative, which means an example and not a named "
                "customer. A model that tools used by staff call a few "
                "times a minute. Every request arrives with no other "
                "request anywhere near it."
            ),
            expert=(
                "Representative. A model called a few times a minute; "
                "every request arrives alone."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "An internal document classifier gets a request every few "
                    "seconds. No two requests are ever in the queue together, "
                    "so there is nothing for a batcher to combine. This is "
                    "the trace's lone phase, permanently."
                ),
                novice=(
                    "A program used inside a company sorts documents into "
                    "categories. It gets a request every few seconds. Two "
                    "requests are never waiting at the same time, so a "
                    "batcher has nothing to put together. In the twin's "
                    "story there is a part where requests arrive alone. "
                    "This service is like that part going on for ever."
                ),
                expert=(
                    "An internal document classifier at one request every "
                    "few seconds: never two in the queue, nothing to "
                    "combine. The trace's lone phase, permanently."
                ),
            ),
            L(
                standard=(
                    "With a 2 ms queue delay every request would be held for "
                    "the full delay and then run as a batch of one: 4.5 ms "
                    "instead of 2.5 ms in the twin's cost model, with no GPU "
                    "time saved. The right setting is the default delay of "
                    "0. The dynamic batcher can still be enabled, because "
                    "with no delay it costs a lone request nothing and it "
                    "will combine requests on the day traffic arrives in a "
                    "clump."
                ),
                novice=(
                    "Suppose the waiting time were set to 2 milliseconds. "
                    "Every request would be held for the full 2 "
                    "milliseconds and would then run as a group of one. By "
                    "the twin's timing rule that is 4.5 milliseconds where "
                    "it would otherwise be 2.5, and no GPU time is saved. "
                    "The right setting here is the standard waiting time "
                    "of 0. The batcher can still be switched on. With no "
                    "waiting time it costs a request that arrives alone "
                    "nothing. And on the day that requests do arrive in a "
                    "bunch, it will group them."
                ),
                expert=(
                    "A 2 ms delay would hold every request the full delay "
                    "and run it as a batch of one: 4.5 ms against 2.5 ms "
                    "in the cost model, no GPU time saved. Use the default "
                    "delay of 0. The batcher can stay enabled: at zero "
                    "delay it costs a lone request nothing and still "
                    "combines a clump."
                ),
            ),
            L(
                standard=(
                    "The lesson generalizes beyond this server. A wait that "
                    "exists to gather companions is wasted when there are "
                    "none. The repo's DellDesksideAgenticAI twin makes the "
                    "same point about a different queue."
                ),
                novice=(
                    "The lesson applies well beyond this one server. A "
                    "wait whose only purpose is to let others catch up is "
                    "wasted when nobody else is coming. The "
                    "DellDesksideAgenticAI twin in this repo makes the "
                    "same point about a different kind of queue."
                ),
                expert=(
                    "The lesson generalizes: a wait to gather companions "
                    "is wasted without any. See the DellDesksideAgenticAI "
                    "twin for the same point on another queue."
                ),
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
        summary=L(
            standard=(
                "Representative. An image model behind a public API: "
                "sustained traffic above what one-at-a-time execution can "
                "serve, and a promise about response time."
            ),
            novice=(
                "Representative, which means an example and not a named "
                "customer. A model that works on images, offered to the "
                "public over the internet. Requests keep coming faster "
                "than the model could handle one at a time, and the "
                "service has promised how quickly it will answer."
            ),
            expert=(
                "Representative. A public image-model API: sustained load "
                "above unbatched capacity, with a latency commitment."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Traffic runs at about 1,000 requests a second. One "
                    "request per execution tops out at 400 a second in the "
                    "twin's cost model, so without batching the queue grows "
                    "without limit while the traffic lasts; the trace's "
                    "unbatched lane ends its 48-request stream 27 requests "
                    "behind. With the dynamic batcher the model settles at "
                    "batches of four and keeps pace, with a worst latency of "
                    "7 ms."
                ),
                novice=(
                    "About 1,000 requests arrive every second. By the "
                    "twin's timing rule, a model that runs one request at "
                    "a time can serve 400 a second at most. So without "
                    "grouping, the queue gets longer and longer for as "
                    "long as the requests keep coming. In the twin's "
                    "story, the lane with no grouping finishes its flow of "
                    "48 requests with 27 still waiting. With the dynamic "
                    "batcher switched on, the model settles into groups of "
                    "four and keeps up. The slowest answer takes 7 "
                    "milliseconds."
                ),
                expert=(
                    "About 1,000 requests a second against a 400 a second "
                    "unbatched ceiling in the cost model: the queue grows "
                    "while traffic lasts, and the trace's unbatched lane "
                    "ends its 48-request stream 27 behind. With the "
                    "dynamic batcher the model settles at batches of four "
                    "and keeps pace, worst latency 7 ms."
                ),
            ),
            L(
                standard=(
                    "The latency promise needs more than the batcher's "
                    "delay. The delay bounds how long the batcher holds a "
                    "request while an instance is free. It does not bound "
                    "the wait for a busy instance: in the trace's burst, "
                    "eight requests wait 6 ms under a 2 ms delay. A second "
                    "instance shortens that wait. A queue policy with a "
                    "timeout turns a late answer into a prompt rejection "
                    "the client can retry elsewhere."
                ),
                novice=(
                    "Keeping the promise about answer time takes more than "
                    "the batcher's waiting time. That setting limits how "
                    "long the batcher holds a request while a copy of the "
                    "model is free. It does not limit how long a request "
                    "waits for a model that is busy. In the sudden rush in "
                    "the twin's story, eight requests wait 6 milliseconds "
                    "even though the waiting time is 2. Two things help. A "
                    "second copy of the model makes that wait shorter. And "
                    "a queue policy with a time limit turns an answer that "
                    "would have come late into a quick refusal, which the "
                    "program that asked can send somewhere else."
                ),
                expert=(
                    "The latency promise needs more than the delay, which "
                    "bounds only the hold while an instance is free, not "
                    "the wait for a busy one: in the burst, eight requests "
                    "wait 6 ms under a 2 ms delay. A second instance "
                    "shortens that wait; a queue-policy timeout turns a "
                    "late answer into a prompt, retryable rejection."
                ),
            ),
            L(
                standard=(
                    "The numbers are then found by measurement on the real "
                    "model, starting from the default configuration as "
                    "NVIDIA recommends. The repo's GPU twin explains why the "
                    "batch is cheaper per request, and the PhysicsStorage "
                    "app shows the same queueing knee the unbatched lane "
                    "runs into."
                ),
                novice=(
                    "After that, the right numbers are found by measuring "
                    "the real model, beginning with the standard settings, "
                    "as NVIDIA recommends. Two other parts of this repo "
                    "fill in the background. The GPU twin explains why a "
                    "group costs less for each request. The PhysicsStorage "
                    "app shows the same steep rise in waiting that the "
                    "lane with no grouping runs into."
                ),
                expert=(
                    "The numbers then come from measuring the real model, "
                    "starting from defaults as NVIDIA recommends. See the "
                    "GPU twin for why a batch is cheaper per request and "
                    "PhysicsStorage for the queueing knee."
                ),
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
