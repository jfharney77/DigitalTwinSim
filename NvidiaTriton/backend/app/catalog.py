"""Component catalog for the NVIDIA Dynamo-Triton twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the
request-path map's regions via ``region_ids`` so the UI can light up where an
option lives. Copy is written for a technically skilled reader new to
inference serving: batch, backend, instance group, queue policy and ensemble
are spelled out on first use. Behaviour and defaults come from Triton's
documentation and the comments in its model_config.proto; figures from
NVIDIA's tutorial are labeled as NVIDIA's; everything about this twin's own
example is labeled illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and naming",
        blurb=(
            "One open-source inference server with two names in "
            "circulation, and a newer sibling for large language models."
        ),
        limits="Renamed March 18, 2025; documentation and GitHub still say Triton Inference Server; release 2.75.0 (container 26.11) when last checked, November 27, 2026",
        region_ids=["frontend", "instance"],
        options=[
            CatalogOption(
                id="dynamo-triton",
                name="NVIDIA Dynamo-Triton",
                summary=(
                    "The general-purpose inference server, formerly NVIDIA "
                    "Triton Inference Server, open source under BSD "
                    "3-Clause."
                ),
                details=(
                    "Inference is running a trained model on new input. An "
                    "inference server loads models and answers requests for "
                    "them over the network. NVIDIA's product page now calls "
                    "this one NVIDIA Dynamo-Triton, formerly NVIDIA Triton "
                    "Inference Server. An editor's note NVIDIA added to "
                    "its older Triton developer-blog posts dates the "
                    "change: as of March 18, 2025, Triton is part of the "
                    "NVIDIA Dynamo Platform and has been renamed (the "
                    "note writes NVIDIA Dynamo Triton, without the "
                    "hyphen). The user guide and the GitHub "
                    "repository (triton-inference-server/server) still use "
                    "the older name, and the software is the same. It "
                    "serves real-time, batched, ensemble and audio or video "
                    "streaming workloads on NVIDIA GPUs, x86 and Arm CPUs "
                    "and, NVIDIA says, non-NVIDIA accelerators."
                ),
            ),
            CatalogOption(
                id="dynamo",
                name="NVIDIA Dynamo (the sibling, not this twin)",
                summary=(
                    "A separate framework for serving large language "
                    "models across many nodes."
                ),
                details=(
                    "NVIDIA Dynamo was announced at GTC in March 2025. "
                    "NVIDIA's Dynamo FAQ describes it as a framework for "
                    "serving generative AI and reasoning models in "
                    "multi-node distributed environments. The Dynamo-Triton "
                    "product page says it is designed for LLM inference "
                    "(its wording is multi-mode deployment) and that it "
                    "complements Dynamo-Triton with "
                    "LLM-specific features such as disaggregated serving "
                    "(splitting prompt processing and token generation "
                    "across GPUs), prefix caching and moving the "
                    "key-value cache to storage. NVIDIA's messaging on the "
                    "relationship is mixed: its Dynamo FAQ calls Dynamo "
                    "the successor of Triton, as does the March 18, 2025 "
                    "press release, and the same FAQ answers no "
                    "to whether Dynamo replaces Triton, saying NVIDIA "
                    "remains committed to supporting Triton Inference "
                    "Server under the Dynamo Platform brand. Dynamic "
                    "batching as shown here is the Triton mechanism."
                ),
            ),
            CatalogOption(
                id="ai-enterprise",
                name="NVIDIA AI Enterprise support",
                summary=(
                    "The same server with NVIDIA's commercial support and "
                    "stable release branches."
                ),
                details=(
                    "The open-source server is free to use. NVIDIA also "
                    "includes it in NVIDIA AI Enterprise, its paid "
                    "software suite, which the product page describes as "
                    "a secure, production-ready environment with stable "
                    "APIs and support. NVIDIA offers a 90-day evaluation "
                    "licence. NVIDIA's packaged model containers, NIM "
                    "microservices, are a different product; the repo's "
                    "NvidiaNIM twin covers them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Clients and protocols",
        blurb="How a request reaches the server, and what it carries.",
        limits="HTTP/REST and gRPC over the network; C and Java APIs in process; frontend time is not modelled in this twin",
        region_ids=["clients", "frontend"],
        options=[
            CatalogOption(
                id="http-grpc",
                name="HTTP/REST and gRPC endpoints",
                summary=(
                    "Network protocols based on the community KServe "
                    "inference protocol."
                ),
                details=(
                    "A request names a model and supplies named input "
                    "tensors, which are arrays of numbers with a shape and "
                    "a data type; the response carries output tensors. "
                    "gRPC is a binary remote-procedure-call protocol and "
                    "also supports streaming. NVIDIA ships client "
                    "libraries. In this twin every request carries one "
                    "item, so all batching is done by the server."
                ),
            ),
            CatalogOption(
                id="c-api",
                name="In-process C API",
                summary=(
                    "Link the server core into an application and skip "
                    "the network."
                ),
                details=(
                    "The README lists a C API and a Java API that let "
                    "Triton link directly into an application for edge "
                    "and other in-process use. The scheduler, batcher and "
                    "backends behave the same way; only the frontend is "
                    "bypassed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="model-repository",
        name="Model repository and configuration",
        blurb=(
            "Where the models live, and the one file that turns batching "
            "on."
        ),
        limits="One config.pbtxt per model; max_batch_size 0 means the model does not support batching",
        region_ids=["model-repo"],
        options=[
            CatalogOption(
                id="config-pbtxt",
                name="config.pbtxt",
                summary=(
                    "The model's configuration: inputs, outputs, batch "
                    "limit, scheduler and instances."
                ),
                details=(
                    "Each model in the repository has a configuration in "
                    "protobuf text format. The twin's whole experiment is "
                    "a few lines of it: max_batch_size: 8, "
                    "dynamic_batching { max_queue_delay_microseconds: "
                    "2000 }, and an instance_group with count 1. Changing "
                    "the batching behaviour is an edit here and a model "
                    "reload; neither the model file nor the client "
                    "changes."
                ),
            ),
            CatalogOption(
                id="max-batch-size",
                name="max_batch_size",
                summary=(
                    "The largest batch the model accepts, and the "
                    "ceiling on what the batcher builds."
                ),
                details=(
                    "The configuration comment reads: maximum batch size "
                    "allowed for inference; this can only decrease what "
                    "is allowed by the model itself. A value of 0 means "
                    "batching is not allowed for the model. NVIDIA's "
                    "recommended process starts by deciding this number. "
                    "The twin uses 8, the figure NVIDIA's tutorial also "
                    "caps at. In the twin's cost model a batch of 8 takes "
                    "6 ms, a ceiling of 1,333 requests a second against "
                    "400 at a batch of one; those timings are "
                    "illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scheduling",
        name="Schedulers and batchers",
        blurb=(
            "How requests for one model are grouped before they reach an "
            "instance."
        ),
        limits="One scheduler per model; dynamic batching is for stateless models, sequence batching for stateful ones",
        region_ids=["queue", "batcher", "single-queue"],
        options=[
            CatalogOption(
                id="dynamic-batcher",
                name="Dynamic batcher",
                summary=(
                    "The server combines separate requests for a model "
                    "into one batch."
                ),
                details=(
                    "Triton's documentation: dynamic batching is a feature "
                    "that allows inference requests to be combined by the "
                    "server, so that a batch is created dynamically. It "
                    "is enabled by adding a dynamic_batching block to the "
                    "model configuration. By default the batcher creates "
                    "batches as large as possible up to the maximum batch "
                    "size and does not delay. NVIDIA's tutorial describes "
                    "it as mainly a solution for stateless models, where "
                    "any request can share an execution with any other. "
                    "This is the top lane of the map."
                ),
            ),
            CatalogOption(
                id="batching-off",
                name="Batching off (the comparison lane)",
                summary=(
                    "Each request is executed as it was sent: here, one "
                    "at a time."
                ),
                details=(
                    "Without a dynamic_batching block Triton does not "
                    "combine requests. Clients that send one item per "
                    "request then get one execution per request. This is "
                    "the dashed lane and the baseline every number in the "
                    "trace is compared with. In the trace it serves at "
                    "most 400 requests a second, and when 1,000 a second "
                    "arrive its queue grows until the stream stops."
                ),
            ),
            CatalogOption(
                id="sequence-batcher",
                name="Sequence batcher",
                summary=(
                    "Batching for stateful models, where a client's "
                    "requests must reach the same instance in order."
                ),
                details=(
                    "The README lists sequence batching and implicit "
                    "state management for stateful models, such as a "
                    "speech model that carries context from one audio "
                    "chunk to the next. It batches across sequences while "
                    "keeping each sequence on one instance. It is not "
                    "modelled in this twin."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="queue-delay",
        name="The queue delay",
        blurb=(
            "How long the batcher may hold a request back to let a batch "
            "form. This is the setting the twin is about."
        ),
        limits="Default 0 microseconds; bounds the batcher's hold, not the time a request waits for a busy instance",
        region_ids=["batcher"],
        options=[
            CatalogOption(
                id="delay-zero",
                name="Delay 0 (the default)",
                summary=(
                    "Never hold a request on purpose; batch only what "
                    "queued while the instance was busy."
                ),
                details=(
                    "With the default, a request that finds a free "
                    "instance leaves at once, alone if need be. Batches "
                    "still form under load, because requests pile up "
                    "while an execution is running and leave together "
                    "when it ends. The twin runs this configuration as a "
                    "third comparison row: the lone requests take 2.5 ms, "
                    "the same as unbatched, and the stream and the burst "
                    "come out the same as with a 2 ms delay. Over the "
                    "whole sequence it needs 20 executions and 74 ms of "
                    "GPU time against 19 and 72 ms. In this example "
                    "nearly all of the gain is the batching and very "
                    "little is the delay."
                ),
            ),
            CatalogOption(
                id="delay-nonzero",
                name="A non-zero delay (the twin uses 2,000 microseconds)",
                summary=(
                    "Hold a request for up to the delay so that others "
                    "can join its batch."
                ),
                details=(
                    "The configuration comment defines "
                    "max_queue_delay_microseconds as the maximum time a "
                    "request will be delayed in the scheduling queue to "
                    "wait for additional requests for batching. The "
                    "documentation adds that a maximum-size batch is sent "
                    "immediately, and that when the delay expires the "
                    "batch is sent as is. The gain shows when requests "
                    "arrive close together while the instance is free: "
                    "the trace's first stream batch carries three "
                    "requests in one 3.5 ms execution instead of three of "
                    "2.5 ms. The cost shows when a request arrives alone: "
                    "it waits the full delay for nothing. NVIDIA's "
                    "guidance is to try a non-zero delay only after "
                    "measuring the default, as a way to trade latency for "
                    "throughput. The scheduler's source code settles one "
                    "case the documentation leaves open: the delay is "
                    "compared with the time since the oldest queued "
                    "request arrived, and a batch is formed only once an "
                    "instance can take it. Time spent waiting for a busy "
                    "instance therefore counts against the delay but is "
                    "not limited by it."
                ),
            ),
            CatalogOption(
                id="preferred-sizes",
                name="Preferred batch sizes",
                summary=(
                    "A list of batch sizes the batcher should try to hit "
                    "exactly."
                ),
                details=(
                    "preferred_batch_size lists sizes that are sent as "
                    "soon as they can be formed. It exists for backends "
                    "that are much faster at particular sizes, such as a "
                    "TensorRT model with optimization profiles for them. "
                    "The documentation says it should not be used for "
                    "most models. The twin sets none."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="queue-policy",
        name="Queue policy",
        blurb=(
            "What happens to a request that waits too long or finds the "
            "queue full. By default: nothing, it keeps waiting."
        ),
        limits="Defaults: no queue size limit, no timeout; a timed-out request is rejected unless the action is set to DELAY",
        region_ids=["queue"],
        options=[
            CatalogOption(
                id="default-policy",
                name="Default: unbounded queue, no timeout",
                summary=(
                    "Every request is eventually served; under overload "
                    "it is served late."
                ),
                details=(
                    "The configuration comments give the defaults: "
                    "max_queue_size 0, which indicates that no maximum "
                    "queue size is enforced, and "
                    "default_timeout_microseconds 0, which indicates that "
                    "no timeout is set. This is why the trace's dropped "
                    "counter is 0 in both lanes even while the unbatched "
                    "lane has 27 requests waiting, and why its last "
                    "stream request takes 73 ms. The engine can be run "
                    "with a queue limit, and the tests do so to show the "
                    "counter is able to count."
                ),
            ),
            CatalogOption(
                id="timeout-reject",
                name="Queue size limit and timeout",
                summary=(
                    "Refuse work the server cannot do in time, instead "
                    "of answering late."
                ),
                details=(
                    "A ModelQueuePolicy can set max_queue_size (a request "
                    "will be rejected immediately if it cannot be "
                    "enqueued because the queue is full) and "
                    "default_timeout_microseconds, with timeout_action "
                    "REJECT, the default, or DELAY, which defers the "
                    "request until others at the same or higher priority "
                    "have been processed. This is the control that bounds "
                    "total time in the queue. The batcher's delay does "
                    "not: in the trace's burst, eight requests wait 6 ms "
                    "for a busy instance under a 2 ms delay."
                ),
            ),
            CatalogOption(
                id="priority-levels",
                name="Priority levels",
                summary=(
                    "Several queues in the batcher so urgent requests "
                    "pass routine ones."
                ),
                details=(
                    "priority_levels creates multiple priority levels "
                    "within the dynamic batcher so that requests with "
                    "higher priority are allowed to bypass requests with "
                    "lower priority, each level with its own queue "
                    "policy. preserve_ordering, off by default, forces "
                    "responses back in the order requests were received. "
                    "Neither is modelled here; the twin's single queue is "
                    "first come first served."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="instances",
        name="Model instances",
        blurb=(
            "How many copies of the model can execute at once. The other "
            "way to shorten a queue."
        ),
        limits="Default 1 instance per GPU; more instances cost memory and do not scale linearly (NVIDIA's tutorial)",
        region_ids=["instance", "single-instance", "gpu"],
        options=[
            CatalogOption(
                id="one-instance",
                name="One instance (the twin's setting)",
                summary="One batch executes at a time; everything else waits.",
                details=(
                    "instance_group count defaults to 1 for each GPU. "
                    "With one instance the model is a single server in "
                    "queueing terms: a request that arrives during an "
                    "execution waits for it to end. The burst in the "
                    "trace shows the effect, with the second batch of "
                    "eight waiting 6 ms for the first. The repo's "
                    "PhysicsStorage app shows the same queueing knee for "
                    "storage."
                ),
            ),
            CatalogOption(
                id="multiple-instances",
                name="Concurrent model execution",
                summary=(
                    "Several instances of one model on the same GPU or "
                    "across GPUs."
                ),
                details=(
                    "Triton can run multiple instances of a model, on the "
                    "same device or on different devices on the node, so "
                    "that batches execute in parallel. In NVIDIA's "
                    "tutorial, adding a second instance to a dynamically "
                    "batched text-recognition model raised throughput "
                    "from 3,188 to 4,134 inferences a second at client "
                    "concurrency 16, and the tutorial notes that linear "
                    "scaling will not be achieved. Those are NVIDIA's "
                    "measurements on its own example. Not modelled in "
                    "this twin."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="backends",
        name="Backends and pipelines",
        blurb=(
            "What actually runs the model. The batcher sits in front of "
            "all of them."
        ),
        limits="The twin's 2 ms + 0.5 ms per request cost model stands for any backend and is illustrative",
        region_ids=["instance"],
        options=[
            CatalogOption(
                id="tensorrt",
                name="TensorRT backend",
                summary=(
                    "NVIDIA's optimized inference runtime for its GPUs."
                ),
                details=(
                    "TensorRT compiles a trained network into an engine "
                    "tuned for one GPU model, with optimization profiles "
                    "for the batch sizes it will see. It is the case "
                    "preferred batch sizes were made for."
                ),
            ),
            CatalogOption(
                id="framework-backends",
                name="PyTorch, ONNX, OpenVINO, RAPIDS FIL",
                summary=(
                    "Run a model in the format it was exported in."
                ),
                details=(
                    "NVIDIA's list of backends: TensorRT, PyTorch, ONNX, "
                    "OpenVINO, Python, RAPIDS FIL, and more. FIL (Forest "
                    "Inference Library) runs tree-based models such as "
                    "gradient-boosted trees. A backend is a plug-in "
                    "behind Triton's backend API, and custom ones can be "
                    "written."
                ),
            ),
            CatalogOption(
                id="python-backend",
                name="Python backend",
                summary="Models and glue code written as Python.",
                details=(
                    "Serves a model as a Python class, which is how "
                    "pre-processing, post-processing and models with no "
                    "exported format are usually brought in. Dynamic "
                    "batching still applies: the class receives a list "
                    "of requests."
                ),
            ),
            CatalogOption(
                id="ensembles",
                name="Ensembles and Business Logic Scripting",
                summary=(
                    "Chain several models into one pipeline behind one "
                    "request."
                ),
                details=(
                    "An ensemble connects models so that the output of "
                    "one feeds the next, for example pre-processing, a "
                    "detector, then a recognizer. Business Logic "
                    "Scripting (BLS) does the same with control flow "
                    "written in code. Each model in the pipeline keeps "
                    "its own scheduler, so each can have its own batcher "
                    "and delay."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="measurement",
        name="Measuring and tuning",
        blurb=(
            "The right delay and batch size are found by measurement. "
            "NVIDIA ships the tools."
        ),
        limits="This twin's numbers are computed from an illustrative cost model, not measured",
        region_ids=["metrics"],
        options=[
            CatalogOption(
                id="perf-analyzer",
                name="Performance Analyzer",
                summary=(
                    "A load generator that reports throughput and "
                    "latency for a model."
                ),
                details=(
                    "The documentation's recommended process: decide on a "
                    "maximum batch size, enable the dynamic batcher with "
                    "default settings, and use Performance Analyzer to "
                    "determine the latency and throughput. If latency is "
                    "within budget, try a larger maximum batch size or a "
                    "non-zero delay to trade latency for throughput. In "
                    "NVIDIA's tutorial, one text-recognition model on one "
                    "GPU went from 975 to 3,188 inferences a second at "
                    "Performance Analyzer concurrency 16 when dynamic "
                    "batching was enabled with its default settings, and "
                    "95th-percentile client latency fell from 34.0 to "
                    "10.6 ms. At concurrency 2 the change was small, 956 "
                    "to 998. Each request in those runs carried two "
                    "items (the tool's -b 2), so the baseline already ran "
                    "two inferences per execution. The tutorial does not "
                    "describe its hardware beyond mentioning an A100 in "
                    "passing."
                ),
            ),
            CatalogOption(
                id="model-analyzer",
                name="Model Analyzer",
                summary=(
                    "Searches configurations of batch size, delay and "
                    "instance count automatically."
                ),
                details=(
                    "NVIDIA's tutorial points to Model Analyzer for "
                    "finding a good configuration, since searching every "
                    "combination by hand is not practical. It runs "
                    "Performance Analyzer across candidate configurations "
                    "and reports those that meet a stated latency or "
                    "memory constraint."
                ),
            ),
            CatalogOption(
                id="prometheus-metrics",
                name="Prometheus metrics",
                summary=(
                    "Per-model counters for requests, executions, queue "
                    "time and compute time."
                ),
                details=(
                    "Triton exposes metrics in Prometheus format. "
                    "Requests divided by executions gives the average "
                    "batch size the batcher achieved in production; "
                    "cumulative queue time against compute time shows "
                    "whether latency is going to waiting or to work. "
                    "The twin's counters are that ledger kept exactly."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment",
        blurb="How the server is obtained and run.",
        limits="Containers on NGC; source and binary releases on GitHub",
        region_ids=["frontend", "gpu"],
        options=[
            CatalogOption(
                id="ngc-container",
                name="NGC container",
                summary=(
                    "The server, its backends and their dependencies in "
                    "one image."
                ),
                details=(
                    "NVIDIA publishes Triton containers on NGC, its "
                    "container registry, on a monthly numbering scheme; "
                    "release 2.75.0, published November 17, 2026, "
                    "corresponds to the 26.11 container. "
                    "The model repository is mounted or pointed at from "
                    "outside the container."
                ),
            ),
            CatalogOption(
                id="kubernetes",
                name="Kubernetes and autoscaling",
                summary=(
                    "Run many server replicas and scale them on load."
                ),
                details=(
                    "NVIDIA's product page says the server integrates "
                    "with Kubernetes for scaling and Prometheus for "
                    "monitoring. Replicas scale a service across GPUs "
                    "and nodes. Batching still happens inside each "
                    "replica, so a load balancer that spreads requests "
                    "thinly across many replicas gives each batcher less "
                    "to work with."
                ),
            ),
        ],
    ),
]
