"""Use-case build sheets for the NVIDIA NIM twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three organisations are representative, not
named customers; each summary says so. Procedures are NVIDIA's documented
ones; the counts, sizes and timings in the outcomes are illustrative."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="pilot-to-production-without-a-rewrite",
        title="From a one-GPU pilot to a two-GPU server without touching the application",
        summary=(
            "Representative. A team proves a service on one GPU, then "
            "moves it to a server with different GPUs. The image and the "
            "application stay as they are; the profile changes by itself."
        ),
        narrative=[
            (
                "This is the twin's trace as a project. The pilot runs on "
                "a single 80 GB GPU, where the container selects an fp8 "
                "profile because the bf16 one leaves no room for the full "
                "context. The production server has two 48 GB GPUs. The "
                "team runs the same image there and the container selects "
                "bf16 across both. Nobody edited a configuration file to "
                "make that happen, and the application's request is the "
                "same six fields it always was. What the team does change "
                "is the base URL the application points at."
            ),
            (
                "Two things deserve a test before the switch. The "
                "production host has an empty cache, so its first start "
                "is a 60 GB download; the team fills the cache ahead of "
                "the cut-over with download-to-cache. And the two hosts "
                "run the model at different precisions, so answers to the "
                "same prompt can differ in wording. The team reruns its "
                "evaluation set against the new host, because the thing "
                "NIM holds constant is the interface, not the output."
            ),
        ],
        config=[
            UseCaseItem(category_id="packaging", option_id="model-specific-nim", qty=1,
                        rationale="One image, used unchanged on both hosts."),
            UseCaseItem(category_id="profile-selection", option_id="automatic", qty=1,
                        rationale="The container picks per host; this is the step the trace pauses on."),
            UseCaseItem(category_id="profile-selection", option_id="list-profiles", qty=1,
                        rationale="Run once on the new host to see what will be selected before cut-over."),
            UseCaseItem(category_id="hardware", option_id="single-gpu", qty=1,
                        rationale="The pilot host."),
            UseCaseItem(category_id="hardware", option_id="multi-gpu", qty=1,
                        rationale="The production host: a tensor-parallel profile across two GPUs."),
            UseCaseItem(category_id="cache", option_id="mounted-cache", qty=2,
                        rationale="One cache per host, so restarts download nothing."),
            UseCaseItem(category_id="api", option_id="openai-compatible", qty=1,
                        rationale="The application's only dependency."),
            UseCaseItem(category_id="deployment", option_id="docker", qty=2,
                        rationale="The same command on each host."),
            UseCaseItem(category_id="offering", option_id="nim-certified-production-branch", qty=1,
                        rationale="Supported builds for the production host, under NVIDIA AI Enterprise."),
        ],
        outcomes=[
            Stat(label="Application code changes", value="0 (a six-field request diff)"),
            Stat(label="Profiles selected", value="fp8 on one GPU, then bf16 on two (illustrative manifest)"),
            Stat(label="First start on the new host", value="60 GB downloaded unless the cache is filled first (illustrative)"),
            Stat(label="What to re-test", value="Output quality and throughput; the API is the same"),
        ],
    ),
    UseCase(
        id="air-gapped-site",
        title="A site with no outbound network",
        summary=(
            "Representative. A lab that cannot reach the internet runs a "
            "NIM from a cache filled elsewhere. The procedure is NVIDIA's "
            "documented air-gap route."
        ),
        narrative=[
            (
                "The restart step in the trace downloads nothing because "
                "the files are already in a host directory. An air-gapped "
                "deployment is that same fact used deliberately. On a "
                "connected machine the operator runs the image with "
                "list-model-profiles, picks the profile that suits the "
                "isolated machine's GPUs, and runs download-to-cache for "
                "that profile. The cache directory and the container "
                "image are carried across on approved media. On the "
                "isolated host the image is loaded into a local registry, "
                "the cache is mounted at /opt/nim/.cache and "
                "NIM_MODEL_PROFILE names the profile. NVIDIA's "
                "instruction for this phase is to set no API key."
            ),
            (
                "The trap is in the twin's central idea. Selection looks "
                "at the machine it runs on, so a cache filled by "
                "automatic selection on the connected machine holds the "
                "profile for that machine's GPUs. If the isolated host "
                "has different GPUs it may want a profile that is not in "
                "the cache, and it has no network to fetch it. The "
                "operator therefore chooses the profile for the "
                "destination and pins it, or downloads every profile "
                "with --all and pays for the storage."
            ),
        ],
        config=[
            UseCaseItem(category_id="packaging", option_id="model-specific-nim", qty=1,
                        rationale="The image is mirrored to a registry inside the site."),
            UseCaseItem(category_id="cache", option_id="offline-cache", qty=1,
                        rationale="Filled on a connected machine with download-to-cache, then carried in."),
            UseCaseItem(category_id="profile-selection", option_id="list-profiles", qty=1,
                        rationale="To find the profile ID for the destination's GPUs."),
            UseCaseItem(category_id="profile-selection", option_id="pinned-profile", qty=1,
                        rationale="The isolated start names the profile that is in the cache."),
            UseCaseItem(category_id="model-source", option_id="ngc", qty=1,
                        rationale="Used in the connected phase only."),
            UseCaseItem(category_id="api", option_id="health-probes", qty=1,
                        rationale="Ready turning 200 with egress denied is the acceptance test."),
            UseCaseItem(category_id="deployment", option_id="kubernetes", qty=1,
                        rationale="Helm chart and images packaged into the transfer bundle."),
            UseCaseItem(category_id="offering", option_id="nim-certified-production-branch", qty=1,
                        rationale="Supported builds for a site that cannot pull fixes casually."),
        ],
        outcomes=[
            Stat(label="Bytes downloaded on the isolated host", value="0"),
            Stat(label="API keys set on the isolated host", value="None (NVIDIA's instruction)"),
            Stat(label="What must match", value="The cached profile and the destination's GPUs"),
        ],
    ),
    UseCase(
        id="one-endpoint-shape-for-many-models",
        title="A platform team that offers many models behind one kind of endpoint",
        summary=(
            "Representative. A private cloud runs a dozen models on mixed "
            "GPU servers. Each is a NIM, so every team's client code looks "
            "the same and the scheduler is free to place containers."
        ),
        narrative=[
            (
                "A platform team running a private cloud of the kind in "
                "DellPrivateCloud has GPU servers bought in different "
                "years, and racks of the kind in DellPowerEdgeXE9712 "
                "beside older eight-GPU boxes. It offers models to "
                "internal teams. If each model came with its own server "
                "software and its own request format, every placement "
                "decision would be a ticket. With one NIM per model, "
                "each deployment has the same probes, the same port and "
                "the same request shape, and the container adapts itself "
                "to whichever node the scheduler chose."
            ),
            (
                "The costs are operational. A replica that lands on a "
                "node with an empty cache spends its first minutes "
                "downloading, so the team puts caches on persistent "
                "volumes and lets the readiness probe hold traffic back. "
                "Two replicas of one model on different GPU types can "
                "select different profiles, so the team either pins the "
                "profile per node pool or accepts that replicas differ "
                "in precision. And licences are counted per GPU. For "
                "workloads that are not language models the team uses a "
                "general inference server; NvidiaTriton is the twin for "
                "that."
            ),
        ],
        config=[
            UseCaseItem(category_id="packaging", option_id="model-specific-nim", qty=10,
                        rationale="One image per catalogued model."),
            UseCaseItem(category_id="packaging", option_id="model-free-nim", qty=2,
                        rationale="For the team's own fine-tuned models, without a new image approval each time."),
            UseCaseItem(category_id="deployment", option_id="kubernetes", qty=1,
                        rationale="The NIM Operator or Helm chart, with caches as persistent volumes."),
            UseCaseItem(category_id="cache", option_id="mounted-cache", qty=12,
                        rationale="So a rescheduled pod on the same volume downloads nothing."),
            UseCaseItem(category_id="profile-selection", option_id="pinned-profile", qty=1,
                        rationale="Per node pool, where replicas must not differ in precision."),
            UseCaseItem(category_id="api", option_id="openai-compatible", qty=1,
                        rationale="One client library for every model."),
            UseCaseItem(category_id="api", option_id="health-probes", qty=1,
                        rationale="Readiness keeps traffic off a replica that is still downloading."),
            UseCaseItem(category_id="api", option_id="metrics", qty=1,
                        rationale="One scrape format across models."),
            UseCaseItem(category_id="hardware", option_id="multi-gpu", qty=1,
                        rationale="Mixed GPU servers; the profile follows the node."),
            UseCaseItem(category_id="offering", option_id="nim-certified-production-branch", qty=1,
                        rationale="NVIDIA AI Enterprise, licensed per GPU and not per NIM (NVIDIA's FAQ)."),
        ],
        outcomes=[
            Stat(label="Request formats to support", value="1"),
            Stat(label="Placement", value="Any node whose GPUs fit a profile in the manifest"),
            Stat(label="First start on a new node", value="A download, unless the cache volume follows the pod"),
            Stat(label="Licence basis", value="Per GPU (NVIDIA's FAQ: from $4,500 per GPU per year)"),
        ],
    ),
]
