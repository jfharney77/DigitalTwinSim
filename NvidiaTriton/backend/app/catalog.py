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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and naming",
        blurb=L(
            standard=(
                "One open-source inference server with two names in "
                "circulation, and a newer sibling for large language models."
            ),
            novice=(
                "One piece of free, open-source software for serving "
                "models. It currently goes by two names, an older one and "
                "a newer one. NVIDIA has also released a newer, related "
                "product aimed at large language models."
            ),
            expert=(
                "One open-source inference server under two names, plus a "
                "newer LLM-oriented sibling."
            ),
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
                details=L(
                    standard=(
                        "Inference is "
                        + term("inference", "running a trained model on new input")
                        + ". An inference server loads models and answers "
                        "requests for them over the network. NVIDIA's "
                        "product page now calls this one NVIDIA "
                        "Dynamo-Triton, formerly NVIDIA Triton Inference "
                        "Server. An editor's note NVIDIA added to its "
                        "older Triton developer-blog posts dates the "
                        "change: as of March 18, 2025, Triton is part of "
                        "the NVIDIA Dynamo Platform and has been renamed "
                        "(the note writes NVIDIA Dynamo Triton, without "
                        "the hyphen). The user guide and the GitHub "
                        "repository (triton-inference-server/server) still "
                        "use the older name, and the software is the same. "
                        "It serves real-time, batched, ensemble and audio "
                        "or video streaming workloads on NVIDIA GPUs, x86 "
                        "and Arm CPUs and, NVIDIA says, non-NVIDIA "
                        "accelerators."
                    ),
                    novice=(
                        "Inference means running a model that has already "
                        "been trained on new input, to get an answer. An "
                        "inference server is a program that loads models "
                        "and answers requests for them over a network. "
                        "NVIDIA's product page now calls this one NVIDIA "
                        "Dynamo-Triton, and says it was formerly NVIDIA "
                        "Triton Inference Server. NVIDIA has added a note "
                        "to its older blog posts about Triton that gives "
                        "the date of the change. As of March 18, 2025, "
                        "Triton is part of what NVIDIA calls the Dynamo "
                        "Platform and has been renamed. The note itself "
                        "writes the name without the hyphen, as NVIDIA "
                        "Dynamo Triton. The user guide, and the place "
                        "where the program code is published, still use "
                        "the older name. The software is the same "
                        "whichever name is used. It handles requests that "
                        "need an answer straight away, requests in groups, "
                        "several models chained together, and continuous "
                        "streams of audio or video. It runs on NVIDIA "
                        "GPUs, on ordinary processors of the x86 and Arm "
                        "kinds and, NVIDIA says, on accelerator chips from "
                        "other makers."
                    ),
                    expert=(
                        "NVIDIA's product page calls it NVIDIA "
                        "Dynamo-Triton, formerly NVIDIA Triton Inference "
                        "Server; an editor's note on older blog posts "
                        "dates the rename to March 18, 2025, under the "
                        "NVIDIA Dynamo Platform (written without the "
                        "hyphen there). The user guide and the "
                        "triton-inference-server/server repository keep "
                        "the older name; the software is the same. "
                        "Real-time, batched, ensemble and streaming "
                        "workloads on NVIDIA GPUs, x86 and Arm CPUs and, "
                        "per NVIDIA, non-NVIDIA accelerators."
                    ),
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
                details=L(
                    standard=(
                        "The open-source server is free to use. NVIDIA also "
                        "includes it in NVIDIA AI Enterprise, its paid "
                        "software suite, which the product page describes as "
                        "a secure, production-ready environment with stable "
                        "APIs and support. NVIDIA offers a 90-day evaluation "
                        "licence. NVIDIA's packaged model containers, NIM "
                        "microservices, are a different product; the repo's "
                        "NvidiaNIM twin covers them."
                    ),
                    novice=(
                        "The open-source server costs nothing to use. "
                        "NVIDIA also includes it in NVIDIA AI Enterprise, "
                        "a collection of software it charges for. The "
                        "product page describes that as a secure "
                        "environment, ready for real use, with programming "
                        "interfaces that stay stable and with support. "
                        "NVIDIA offers a licence to try it for 90 days. "
                        "NVIDIA also sells models already packaged up and "
                        "ready to run, called NIM microservices. Those are "
                        "a different product, and the NvidiaNIM twin in "
                        "this repo covers them."
                    ),
                    expert=(
                        "The open-source server is free; it is also in "
                        "NVIDIA AI Enterprise, the paid suite the product "
                        "page describes as secure and production-ready "
                        "with stable APIs and support, with a 90-day "
                        "evaluation licence. NIM microservices are a "
                        "different product; see the NvidiaNIM twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Clients and protocols",
        blurb=L(
            standard="How a request reaches the server, and what it carries.",
            novice=(
                "The ways a request can get to the server, and what a "
                "request has inside it."
            ),
            expert=(
                "Request transport and payload."
            ),
        ),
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
                details=L(
                    standard=(
                        "A request names a model and supplies named input "
                        "tensors, which are "
                        + term(
                            "tensor",
                            "arrays of numbers with a shape and a data type",
                        )
                        + "; the response carries output tensors. gRPC is a "
                        "binary remote-procedure-call protocol and also "
                        "supports streaming. NVIDIA ships client "
                        "libraries. In this twin every request carries one "
                        "item, so all batching is done by the server."
                    ),
                    novice=(
                        "A request says which model it wants and supplies "
                        "the model's inputs by name. Each input is a "
                        "tensor, which is an array of numbers together "
                        "with its shape and the kind of number it holds. "
                        "The answer comes back as output tensors. There "
                        "are two ways to send a request over a network. "
                        "HTTP is the same method web pages use. gRPC is a "
                        "more compact method for one program to call "
                        "another, and it can also carry a continuous "
                        "stream. NVIDIA supplies ready-made code for both. "
                        "In this twin every request carries a single item, "
                        "so any grouping is done by the server."
                    ),
                    expert=(
                        "A request names a model and supplies named input "
                        "tensors (shape and data type); the response "
                        "carries output tensors. gRPC is a binary RPC "
                        "protocol and also supports streaming. NVIDIA "
                        "ships client libraries. Every request here "
                        "carries one item, so all batching is server-side."
                    ),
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
        blurb=L(
            standard=(
                "Where the models live, and the one file that turns batching "
                "on."
            ),
            novice=(
                "The folder where the models are kept, and the one "
                "settings file in it that switches grouping on."
            ),
            expert=(
                "Model storage, and the file that turns batching on."
            ),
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
                details=L(
                    standard=(
                        "Each model in the repository has a configuration in "
                        "protobuf text format. The twin's whole experiment is "
                        "a few lines of it: max_batch_size: 8, "
                        "dynamic_batching { max_queue_delay_microseconds: "
                        "2000 }, and an instance_group with count 1. Changing "
                        "the batching behaviour is an edit here and a model "
                        "reload; neither the model file nor the client "
                        "changes."
                    ),
                    novice=(
                        "Every model in the folder has a settings file, "
                        "written as plain text in a layout called protobuf "
                        "text format. The whole experiment in this twin "
                        "comes down to a few lines of that file. "
                        "max_batch_size: 8 allows groups of up to eight. "
                        "dynamic_batching { max_queue_delay_microseconds: "
                        "2000 } turns grouping on with a waiting time of 2 "
                        "milliseconds. An instance_group with count 1 "
                        "loads one copy of the model. To change how "
                        "requests are grouped, you edit this file and tell "
                        "the server to load the model again. The model's "
                        "own file does not change, and neither do the "
                        "programs that call it."
                    ),
                    expert=(
                        "Per-model configuration in protobuf text format. "
                        "The twin's experiment is a few lines: "
                        "max_batch_size: 8, dynamic_batching { "
                        "max_queue_delay_microseconds: 2000 }, "
                        "instance_group count 1. A batching change is an "
                        "edit and a model reload; model file and client "
                        "are untouched."
                    ),
                ),
            ),
            CatalogOption(
                id="max-batch-size",
                name="max_batch_size",
                summary=(
                    "The largest batch the model accepts, and the "
                    "ceiling on what the batcher builds."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "The largest group of requests the server may run "
                        "together. The note beside this setting in the "
                        "settings file reads: maximum batch size allowed "
                        "for inference; this can only decrease what is "
                        "allowed by the model itself. A value of 0 means "
                        "the model's requests may not be grouped at all. "
                        "NVIDIA's recommended way of working begins with "
                        "choosing this number. The twin uses 8, which is "
                        "also the limit NVIDIA's tutorial uses. By the "
                        "twin's own timing rule a group of 8 takes 6 "
                        "milliseconds. That gives an upper limit of 1,333 "
                        "requests a second, compared with 400 when every "
                        "request runs alone. Those timings are "
                        "illustrative."
                    ),
                    expert=(
                        "Configuration comment: maximum batch size allowed "
                        "for inference; this can only decrease what is "
                        "allowed by the model itself. 0 disables batching. "
                        "NVIDIA's process starts here. The twin uses 8, as "
                        "NVIDIA's tutorial does: 6 ms per batch of 8 in "
                        "the cost model, a 1,333 requests a second ceiling "
                        "against 400 unbatched, illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scheduling",
        name="Schedulers and batchers",
        blurb=L(
            standard=(
                "How requests for one model are grouped before they reach an "
                "instance."
            ),
            novice=(
                "How the requests for a single model are gathered into "
                "groups before they reach a running copy of that model."
            ),
            expert=(
                "Per-model request grouping ahead of the instance."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Triton's documentation puts it this way: dynamic "
                        "batching is a feature that allows inference "
                        "requests to be combined by the server, so that a "
                        "batch is created dynamically. In other words, the "
                        "server itself gathers separate requests into a "
                        "group and runs them together. It is switched on "
                        "by adding a section called dynamic_batching to "
                        "the model's settings file. Left at its standard "
                        "settings, the batcher makes each group as big as "
                        "it can, up to the largest allowed size, and never "
                        "holds a request back to wait for more. NVIDIA's "
                        "tutorial describes it as mainly a solution for "
                        "stateless models. Those are models where each "
                        "request stands alone, so any request can share a "
                        "run with any other. This option is the upper lane "
                        "on the map."
                    ),
                    expert=(
                        "Triton's documentation: dynamic batching is a "
                        "feature that allows inference requests to be "
                        "combined by the server, so that a batch is "
                        "created dynamically. Enabled by a "
                        "dynamic_batching block. Default: batches as large "
                        "as possible up to the maximum, no delay. NVIDIA's "
                        "tutorial calls it mainly a solution for stateless "
                        "models. The top lane."
                    ),
                ),
            ),
            CatalogOption(
                id="batching-off",
                name="Batching off (the comparison lane)",
                summary=(
                    "Each request is executed as it was sent: here, one "
                    "at a time."
                ),
                details=L(
                    standard=(
                        "Without a dynamic_batching block Triton does not "
                        "combine requests. Clients that send one item per "
                        "request then get one execution per request. This is "
                        "the dashed lane and the baseline every number in the "
                        "trace is compared with. In the trace it serves at "
                        "most 400 requests a second, and when 1,000 a second "
                        "arrive its queue grows until the stream stops."
                    ),
                    novice=(
                        "If the settings file has no dynamic_batching "
                        "section, Triton does not gather requests into "
                        "groups. Programs that send one item in each "
                        "request then get one run of the model for each "
                        "request. This is the dashed lane on the map. "
                        "Every number in the twin's story is compared with "
                        "it. In the story this lane serves at most 400 "
                        "requests a second. When 1,000 a second arrive, "
                        "its queue keeps growing until the flow of "
                        "requests stops."
                    ),
                    expert=(
                        "No dynamic_batching block, no combining: one "
                        "execution per single-item request. The dashed "
                        "lane and the trace's baseline. It tops out at 400 "
                        "requests a second, and at 1,000 a second its "
                        "queue grows until the stream stops."
                    ),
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
        blurb=L(
            standard=(
                "How long the batcher may hold a request back to let a batch "
                "form. This is the setting the twin is about."
            ),
            novice=(
                "The length of time the batcher is allowed to hold a "
                "request back, in the hope that others will arrive and "
                "form a group with it. This is the setting the whole twin "
                "is about."
            ),
            expert=(
                "How long the batcher may hold a request to let a batch "
                "form: the twin's subject."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the standard setting: no waiting time. A "
                        "request that finds the model free is sent at "
                        "once, on its own if nothing else is waiting. "
                        "Groups still form when the server is busy. "
                        "Requests pile up while the model is running, and "
                        "they all leave together when it finishes. The "
                        "twin runs this setting as a third row for "
                        "comparison, and the result is instructive. "
                        "Requests that arrive alone take 2.5 milliseconds, "
                        "the same as with no grouping. The steady flow and "
                        "the sudden rush come out the same as they do with "
                        "a 2 millisecond waiting time. Over the whole run "
                        "this setting needs 20 runs of the model and 74 "
                        "milliseconds of GPU time. The 2 millisecond "
                        "setting needs 19 runs and 72 milliseconds. So in "
                        "this example nearly all of the benefit comes from "
                        "grouping, and very little from waiting."
                    ),
                    expert=(
                        "The default. A request finding a free instance "
                        "leaves at once; batches still form under load "
                        "from what piles up during an execution. The "
                        "twin's third comparison row: lone requests take "
                        "2.5 ms as unbatched, and stream and burst match "
                        "the 2 ms delay. 20 executions and 74 ms of GPU "
                        "time against 19 and 72 ms. Nearly all the gain is "
                        "batching, very little is the delay."
                    ),
                ),
            ),
            CatalogOption(
                id="delay-nonzero",
                name="A non-zero delay (the twin uses 2,000 microseconds)",
                summary=(
                    "Hold a request for up to the delay so that others "
                    "can join its batch."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "A waiting time above zero. The note beside the "
                        "setting max_queue_delay_microseconds defines it "
                        "as the maximum time a request will be delayed in "
                        "the scheduling queue to wait for additional "
                        "requests for batching. The documentation adds two "
                        "rules. A group of the largest allowed size is "
                        "sent at once. And when the waiting time runs out, "
                        "the group is sent as it stands. Waiting helps "
                        "when requests arrive close together while the "
                        "model is free. In the twin's story, the first "
                        "group of the steady flow carries three requests "
                        "in a single run of 3.5 milliseconds, where "
                        "otherwise there would be three runs of 2.5 "
                        "milliseconds each. Waiting hurts when a request "
                        "arrives alone. It sits through the whole waiting "
                        "time and gains nothing. NVIDIA's advice is to "
                        "measure the standard setting first, and only then "
                        "try a waiting time above zero, as a way of "
                        "accepting slower answers in exchange for getting "
                        "more work through. The scheduler's program code "
                        "settles one case the documentation leaves open. "
                        "The waiting time is measured from when the oldest "
                        "waiting request arrived, and a group is only "
                        "formed once a copy of the model is free to take "
                        "it. So time spent waiting for a busy model uses "
                        "up the waiting time. But the waiting time puts no "
                        "limit on how long that can go on."
                    ),
                    expert=(
                        "The configuration comment defines "
                        "max_queue_delay_microseconds as the maximum time "
                        "a request will be delayed in the scheduling queue "
                        "to wait for additional requests for batching. A "
                        "maximum-size batch is sent immediately; on expiry "
                        "the batch is sent as is. Gain: the trace's first "
                        "stream batch runs three requests in one 3.5 ms "
                        "execution instead of three of 2.5 ms. Cost: a "
                        "lone request waits the full delay for nothing. "
                        "NVIDIA: try non-zero only after measuring the "
                        "default. The scheduler source measures the delay "
                        "from the oldest queued request's arrival and "
                        "forms a batch only once an instance can take it, "
                        "so waiting for a busy instance counts against the "
                        "delay but is not limited by it."
                    ),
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
        blurb=L(
            standard=(
                "What happens to a request that waits too long or finds the "
                "queue full. By default: nothing, it keeps waiting."
            ),
            novice=(
                "What becomes of a request that has waited too long, or "
                "that arrives when the queue is already full. Unless "
                "settings are changed, nothing happens to it. It simply "
                "goes on waiting."
            ),
            expert=(
                "The fate of a request that waits too long or meets a full "
                "queue. Default: it keeps waiting."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The notes in the settings file give the standard "
                        "values. max_queue_size is 0, which the note says "
                        "indicates that no maximum queue size is enforced. "
                        "default_timeout_microseconds is 0, which the note "
                        "says indicates that no timeout is set. That "
                        "explains two things in the twin's story. The "
                        "count of dropped requests stays at 0 in both "
                        "lanes, even when the lane with no grouping has 27 "
                        "requests waiting. And the last request of the "
                        "steady flow in that lane takes 73 milliseconds. "
                        "The twin's engine can be run with a limit on the "
                        "queue. The tests do that, to prove the dropped "
                        "counter really can count."
                    ),
                    expert=(
                        "Configuration defaults: max_queue_size 0 (no "
                        "maximum queue size is enforced) and "
                        "default_timeout_microseconds 0 (no timeout is "
                        "set). Hence a dropped counter of 0 in both lanes "
                        "with 27 requests queued unbatched, and a 73 ms "
                        "last stream request. The tests run the engine "
                        "with a queue limit to show the counter can count."
                    ),
                ),
            ),
            CatalogOption(
                id="timeout-reject",
                name="Queue size limit and timeout",
                summary=(
                    "Refuse work the server cannot do in time, instead "
                    "of answering late."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "A group of settings called ModelQueuePolicy can "
                        "change what happens to waiting requests. "
                        "max_queue_size limits the length of the queue. In "
                        "the words of the settings file, a request will be "
                        "rejected immediately if it cannot be enqueued "
                        "because the queue is full. "
                        "default_timeout_microseconds sets how long a "
                        "request may wait. A companion setting, "
                        "timeout_action, says what to do when that time is "
                        "up. REJECT, the standard choice, refuses the "
                        "request. DELAY pushes it back until other "
                        "requests of the same or higher priority have been "
                        "handled. This is the control that puts a ceiling "
                        "on the total time a request spends in the queue. "
                        "The batcher's waiting time does not do that. In "
                        "the sudden rush in the twin's story, eight "
                        "requests wait 6 milliseconds for a busy model, "
                        "even though the waiting time is set to 2 "
                        "milliseconds."
                    ),
                    expert=(
                        "A ModelQueuePolicy sets max_queue_size (a request "
                        "will be rejected immediately if it cannot be "
                        "enqueued because the queue is full) and "
                        "default_timeout_microseconds, with timeout_action "
                        "REJECT, the default, or DELAY. This bounds total "
                        "queue time; the batcher's delay does not: in the "
                        "burst, eight requests wait 6 ms for a busy "
                        "instance under a 2 ms delay."
                    ),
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
        blurb=L(
            standard=(
                "How many copies of the model can execute at once. The other "
                "way to shorten a queue."
            ),
            novice=(
                "How many copies of the model can be running at the same "
                "moment. Adding copies is the other way to make a queue "
                "shorter."
            ),
            expert=(
                "Concurrent model instances: the other way to shorten a "
                "queue."
            ),
        ),
        limits="Default 1 instance per GPU; more instances cost memory and do not scale linearly (NVIDIA's tutorial)",
        region_ids=["instance", "single-instance", "gpu"],
        options=[
            CatalogOption(
                id="one-instance",
                name="One instance (the twin's setting)",
                summary="One batch executes at a time; everything else waits.",
                details=L(
                    standard=(
                        "instance_group count defaults to 1 for each GPU. "
                        "With one instance the model is a single server in "
                        "queueing terms: a request that arrives during an "
                        "execution waits for it to end. The burst in the "
                        "trace shows the effect, with the second batch of "
                        "eight waiting 6 ms for the first. The repo's "
                        "PhysicsStorage app shows the same queueing knee for "
                        "storage."
                    ),
                    novice=(
                        "Unless changed, the instance_group setting loads "
                        "one copy of the model for each GPU. With a single "
                        "copy, the model is like a shop with one till. A "
                        "request that arrives while a run is under way has "
                        "to wait for it to finish. The sudden rush in the "
                        "twin's story shows this: the second group of "
                        "eight requests waits 6 milliseconds for the first "
                        "group to finish. The PhysicsStorage app in this "
                        "repo shows the same thing happening in storage, "
                        "where waiting climbs steeply as a system nears "
                        "its limit."
                    ),
                    expert=(
                        "instance_group count defaults to 1 per GPU: a "
                        "single server in queueing terms, so an arrival "
                        "during an execution waits for it. In the burst "
                        "the second batch of eight waits 6 ms for the "
                        "first. See the PhysicsStorage app for the same "
                        "queueing knee."
                    ),
                ),
            ),
            CatalogOption(
                id="multiple-instances",
                name="Concurrent model execution",
                summary=(
                    "Several instances of one model on the same GPU or "
                    "across GPUs."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "Triton can load several copies of a model, either "
                        "on the same chip or on different chips in the "
                        "same machine, so that several groups run at once. "
                        "NVIDIA's tutorial tried this on a model that "
                        "reads text in images and already had grouping "
                        "switched on. Adding a second copy raised the "
                        "number of answers a second from 3,188 to 4,134, "
                        "with the test tool keeping 16 requests in "
                        "progress at a time. The tutorial points out that "
                        "doubling the copies does not double the speed. "
                        "Those are NVIDIA's own measurements of its own "
                        "example. This twin does not model more than one "
                        "copy."
                    ),
                    expert=(
                        "Multiple instances, on one device or several on "
                        "the node, execute batches in parallel. In "
                        "NVIDIA's tutorial a second instance on a "
                        "dynamically batched text-recognition model raised "
                        "throughput from 3,188 to 4,134 inferences a "
                        "second at concurrency 16, with the note that "
                        "linear scaling will not be achieved. NVIDIA's "
                        "measurements; not modelled here."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="backends",
        name="Backends and pipelines",
        blurb=L(
            standard=(
                "What actually runs the model. The batcher sits in front of "
                "all of them."
            ),
            novice=(
                "The software that actually runs the model. Different "
                "kinds of model need different software for this. The "
                "batcher sits in front of all of them and works the same "
                "way for each."
            ),
            expert=(
                "The model runtimes. The batcher fronts them all."
            ),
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
                details=L(
                    standard=(
                        "An ensemble connects models so that the output of "
                        "one feeds the next, for example pre-processing, a "
                        "detector, then a recognizer. Business Logic "
                        "Scripting (BLS) does the same with control flow "
                        "written in code. Each model in the pipeline keeps "
                        "its own scheduler, so each can have its own batcher "
                        "and delay."
                    ),
                    novice=(
                        "An ensemble joins several models into a chain, so "
                        "that what one produces is fed to the next. An "
                        "example is one step that prepares an image, one "
                        "that finds where the text is, and one that reads "
                        "the text. Business Logic Scripting, or BLS, does "
                        "the same job but lets you write the order of "
                        "steps as program code, with choices and loops. "
                        "Each model in the chain keeps its own scheduler. "
                        "So each one can have its own batcher and its own "
                        "waiting time."
                    ),
                    expert=(
                        "An ensemble pipes one model's output into the "
                        "next (pre-processing, detector, recognizer); BLS "
                        "does the same with control flow in code. Each "
                        "model keeps its own scheduler, so its own batcher "
                        "and delay."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="measurement",
        name="Measuring and tuning",
        blurb=L(
            standard=(
                "The right delay and batch size are found by measurement. "
                "NVIDIA ships the tools."
            ),
            novice=(
                "The right waiting time and the right group size cannot be "
                "worked out on paper. They are found by measuring, and "
                "NVIDIA supplies the tools to do it."
            ),
            expert=(
                "Delay and batch size are found by measurement, with "
                "NVIDIA's tools."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Performance Analyzer is NVIDIA's tool for sending "
                        "test requests to a server and timing the answers. "
                        "The documentation recommends a set order of work. "
                        "Choose the largest group size. Switch on the "
                        "batcher with its standard settings. Then use "
                        "Performance Analyzer to measure how long answers "
                        "take and how many are served each second. If "
                        "answers are fast enough, try a larger group size "
                        "or a waiting time above zero, to get more work "
                        "through at the price of slower answers. NVIDIA's "
                        "tutorial gives numbers for one model that reads "
                        "text in images, on one GPU, with the tool keeping "
                        "16 requests in progress at a time. Switching on "
                        "the batcher with standard settings took it from "
                        "975 answers a second to 3,188. The time within "
                        "which 95 out of 100 requests were answered fell "
                        "from 34.0 to 10.6 milliseconds. With only 2 "
                        "requests in progress the change was small, from "
                        "956 to 998. One detail matters when reading these "
                        "figures. Each request in those tests carried two "
                        "items, so even before grouping was switched on "
                        "the model was running two items at a time. The "
                        "tutorial says nothing about its hardware except "
                        "for a passing mention of an A100 GPU."
                    ),
                    expert=(
                        "The documented process: fix a maximum batch size, "
                        "enable the batcher with defaults, measure latency "
                        "and throughput with Performance Analyzer, then "
                        "try a larger batch or a non-zero delay if latency "
                        "allows. NVIDIA's tutorial: one text-recognition "
                        "model on one GPU went from 975 to 3,188 "
                        "inferences a second at concurrency 16 with "
                        "default dynamic batching, p95 client latency from "
                        "34.0 to 10.6 ms; at concurrency 2, 956 to 998. "
                        "Requests carried two items (-b 2), so the "
                        "baseline already ran two per execution. Hardware "
                        "undescribed beyond a passing A100 mention."
                    ),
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
                details=L(
                    standard=(
                        "Triton exposes metrics in Prometheus format. "
                        "Requests divided by executions gives the average "
                        "batch size the batcher achieved in production; "
                        "cumulative queue time against compute time shows "
                        "whether latency is going to waiting or to work. "
                        "The twin's counters are that ledger kept exactly."
                    ),
                    novice=(
                        "Triton publishes its running counts in a layout "
                        "that Prometheus, a widely used monitoring tool, "
                        "can read. Two of the sums are especially useful. "
                        "Divide the number of requests by the number of "
                        "runs, and you have the average group size the "
                        "batcher achieved in real use. Compare the total "
                        "time spent waiting with the total time spent "
                        "computing, and you can see whether slow answers "
                        "come from waiting or from the work itself. The "
                        "counters in this twin are that same record, kept "
                        "exactly."
                    ),
                    expert=(
                        "Prometheus-format metrics. Requests over "
                        "executions is the production average batch size; "
                        "cumulative queue time against compute time shows "
                        "whether latency is waiting or work. The twin's "
                        "counters are that ledger kept exactly."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment",
        blurb=L(
            standard="How the server is obtained and run.",
            novice=(
                "How to get hold of the server and how to run it."
            ),
            expert=(
                "Obtaining and running it."
            ),
        ),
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
                details=L(
                    standard=(
                        "NVIDIA's product page says the server integrates "
                        "with Kubernetes for scaling and Prometheus for "
                        "monitoring. Replicas scale a service across GPUs "
                        "and nodes. Batching still happens inside each "
                        "replica, so a load balancer that spreads requests "
                        "thinly across many replicas gives each batcher less "
                        "to work with."
                    ),
                    novice=(
                        "Kubernetes is a widely used system for running "
                        "many copies of a program across many machines. "
                        "NVIDIA's product page says the server works with "
                        "Kubernetes for growing to meet demand, and with "
                        "Prometheus for monitoring. Running more copies of "
                        "the server spreads a service over more GPUs and "
                        "more machines. There is a catch. Grouping still "
                        "happens separately inside each copy of the "
                        "server. If the part that shares out requests "
                        "spreads them thinly over many copies, each copy's "
                        "batcher has fewer requests to group."
                    ),
                    expert=(
                        "The product page cites Kubernetes for scaling and "
                        "Prometheus for monitoring. Replicas scale across "
                        "GPUs and nodes, but batching is per replica, so a "
                        "load balancer that spreads requests thinly "
                        "starves each batcher."
                    ),
                ),
            ),
        ],
    ),
]
