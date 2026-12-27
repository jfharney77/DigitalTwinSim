"""Use-case build sheets for the NVIDIA NIM twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three organisations are representative, not
named customers; each summary says so. Procedures are NVIDIA's documented
ones; the counts, sizes and timings in the outcomes are illustrative."""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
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
                novice=(
                    "This use case is the twin's trace told as a project. The trial "
                    "runs on one graphics processor (GPU) with 80 GB of memory. "
                    "There the container chooses to store the model's numbers in 8 "
                    "bits each, a setting called fp8. The 16-bit setting, bf16, "
                    "would leave no room for the model to handle its full length of "
                    "text. The server for real use has two GPUs with 48 GB each. "
                    "The team runs exactly the same package on it, and this time "
                    "the container chooses bf16, spread across both GPUs. Nobody "
                    "edited a settings file to make that happen. The request the "
                    "application sends has the same six fields it always had. The "
                    "one thing the team does change is the address the application "
                    "sends its requests to."
                ),
                expert=(
                    "The trace as a project. Pilot: one 80 GB GPU, fp8 selected "
                    "because bf16 leaves no room for full context. Production: two "
                    "48 GB GPUs, same image, bf16 across both. No configuration "
                    "edited, the same six request fields; only the base URL "
                    "changes."
                ),
            ),
            L(
                standard=(
                    "Two things deserve a test before the switch. The "
                    "production host has an empty cache, so its first start "
                    "is a 60 GB download; the team fills the cache ahead of "
                    "the cut-over with download-to-cache. And the two hosts "
                    "run the model at different precisions, so answers to the "
                    "same prompt can differ in wording. The team reruns its "
                    "evaluation set against the new host, because the thing "
                    "NIM holds constant is the interface, not the output."
                ),
                novice=(
                    "Two things should be tested before the move. First, the new "
                    "server has not downloaded anything yet, so the first time the "
                    "container starts there it has to fetch 60 GB. The team avoids "
                    "that wait on the day by fetching the files beforehand, with "
                    "the command download-to-cache. Second, the two servers store "
                    "the model's numbers at different precisions, so the same "
                    "question can get answers that are worded differently. The team "
                    "runs its set of test questions again on the new server. What "
                    "NIM keeps the same from one machine to another is the way an "
                    "application talks to it. It does not promise the same output."
                ),
                expert=(
                    "Test two things. The production cache is empty, so first start "
                    "is a 60 GB download: pre-fill with download-to-cache. And the "
                    "hosts run different precisions, so wording can differ: rerun "
                    "the evaluation set. NIM holds the interface constant, not the "
                    "output."
                ),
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
            L(
                standard=(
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
                novice=(
                    "In the trace, the restart downloads nothing, because the files "
                    "are already in a folder on the host machine. A site that is "
                    "cut off from outside networks, called air-gapped, uses that "
                    "same fact on purpose. The work starts on another machine that "
                    "does have a connection. The operator runs the package with the "
                    "command list-model-profiles, which prints the tested ways the "
                    "model can be run. They pick the one that suits the graphics "
                    "processors in the cut-off machine, and fetch its files with "
                    "the command download-to-cache. The folder of files and the "
                    "package itself are then carried across on storage media that "
                    "the site has approved. On the cut-off machine, the package is "
                    "loaded into a local store for packages, the folder is "
                    "connected at the path /opt/nim/.cache, and the setting "
                    "NIM_MODEL_PROFILE names the profile. NVIDIA's instruction for "
                    "this stage is to set no access key."
                ),
                expert=(
                    "The restart's zero download, used deliberately. On a connected "
                    "machine: list-model-profiles, pick the profile for the "
                    "isolated GPUs, download-to-cache. Carry cache and image "
                    "across; on the isolated host load the image into a local "
                    "registry, mount the cache at /opt/nim/.cache, set "
                    "NIM_MODEL_PROFILE and no API key."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The trap comes from the main idea of this twin. The container "
                    "chooses a profile by looking at the machine it is running on. "
                    "So if the connected machine is left to choose automatically, "
                    "the folder ends up holding the profile that suits the "
                    "connected machine's graphics processors. If the cut-off "
                    "machine has different ones, it may want a profile that is not "
                    "in the folder, and it has no network to fetch it with. So the "
                    "operator chooses the profile to suit the machine the files are "
                    "going to, and names it by hand. The other choice is to "
                    "download every profile with the option --all, and to pay for "
                    "the storage that takes."
                ),
                expert=(
                    "Selection looks at the machine it runs on, so a cache filled "
                    "by automatic selection holds the connected machine's profile. "
                    "A different isolated GPU may want one that is not there. "
                    "Choose and pin for the destination, or download --all and pay "
                    "for storage."
                ),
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
            L(
                standard=(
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
                novice=(
                    "A platform team is the group inside a company that runs shared "
                    "computing for everyone else. This one runs a private cloud "
                    "like the one in the DellPrivateCloud twin. Its servers with "
                    "graphics processors (GPUs) were bought in different years, and "
                    "it has racks like the one in the DellPowerEdgeXE9712 twin "
                    "standing next to older servers with eight GPUs. It offers AI "
                    "models to teams inside the company. If every model came with "
                    "its own serving software and its own form of request, every "
                    "decision about where to run a model would need someone to "
                    "raise a request and wait. With one NIM for each model, every "
                    "one is checked for health in the same way, listens on the same "
                    "port and accepts the same form of request. The container "
                    "adapts itself to whichever server the scheduling software "
                    "picked."
                ),
                expert=(
                    "A private cloud (as in DellPrivateCloud) with mixed-vintage "
                    "GPU servers, XE9712-class racks beside older eight-GPU boxes, "
                    "offering models internally. One NIM per model gives every "
                    "deployment the same probes, port and request shape, and the "
                    "container adapts to whichever node the scheduler chose."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The costs are in the day-to-day running. When a new copy of a "
                    "model starts on a server that has not downloaded that model "
                    "before, it spends its first minutes downloading. So the team "
                    "keeps the downloaded files on storage that lasts, and lets the "
                    "container's readiness check hold requests back until the model "
                    "is loaded. Two copies of one model on different types of GPU "
                    "can choose different profiles. So the team either fixes the "
                    "profile for each group of similar servers, or accepts that the "
                    "copies store the model's numbers at different precisions. "
                    "Licences are counted by the number of GPUs. For work that does "
                    "not involve language models, the team uses a general-purpose "
                    "serving program. The NvidiaTriton twin covers that."
                ),
                expert=(
                    "Operational costs: a replica on an empty-cache node downloads "
                    "first, so caches go on persistent volumes and readiness gates "
                    "traffic. Replicas on different GPU types can select different "
                    "profiles: pin per node pool or accept mixed precision. "
                    "Licences are per GPU. Non-LLM workloads go to a general "
                    "inference server (NvidiaTriton)."
                ),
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
