"""Catalog for the NVIDIA NIM twin — backend data.

Ten categories: what somebody decides when they run a model as a NIM. Each
maps to regions of the map via ``region_ids``; use cases in ``usecases.py``
reference these ids (enforced in tests/test_catalog.py). Product facts are
from the NVIDIA documentation listed in ``anatomy.py``; anything described
as a price or a claim is NVIDIA's. The twin's model, sizes and timings are
illustrative.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="packaging",
        name="Packaging",
        blurb=(
            "How the model reaches the container. Either the image is "
            "built for one model and carries that model's manifest, or one "
            "generic image is told at start time which model to serve."
        ),
        limits="The image holds the serving software and, for a model-specific NIM, a manifest; it does not hold the weights",
        region_ids=["manifest"],
        options=[
            CatalogOption(
                id="model-specific-nim",
                name="Model-specific NIM",
                summary="One image per model, with a built-in manifest of validated profiles.",
                details=(
                    "NVIDIA describes these as containers that ship a "
                    "model-specific manifest, curated weights and "
                    "validated quantization profiles, for standard, "
                    "widely used models. The weights are downloaded at "
                    "container startup; they are not in the image. The "
                    "image name carries the "
                    "model, as in nvcr.io/nim/meta/llama-3.1-8b-instruct "
                    "in NVIDIA's quickstart. This is the packaging the "
                    "twin's trace follows."
                ),
            ),
            CatalogOption(
                id="model-free-nim",
                name="Model-free NIM",
                summary="One generic image; the model is named at run time.",
                details=(
                    "The container is pointed at a model with "
                    "NIM_MODEL_PATH (an NGC, Hugging Face, S3, Google "
                    "Cloud Storage or ModelScope address, or a local "
                    "path). NIM generates a manifest at run time with "
                    "generic profiles for combinations of tensor "
                    "parallelism, pipeline parallelism and LoRA, selects "
                    "one and serves. NVIDIA suggests it for custom-trained "
                    "models, day-zero model support, or reducing "
                    "container approvals to a single image. The backend "
                    "in the image must support the model's architecture."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="offering",
        name="Offering and licence",
        blurb=(
            "What NVIDIA validates and supports, and what that costs. The "
            "container starts the same way under each; the difference is "
            "testing, support and terms."
        ),
        limits="NVIDIA's pages do not all say the same thing about production use; the licence terms decide, not this twin",
        region_ids=["registry"],
        options=[
            CatalogOption(
                id="nim-base",
                name="NIM",
                summary="Validated on a small set of GPUs, no charge, no enterprise support.",
                details=(
                    "NVIDIA's 2.1.6 offerings page describes NIM as "
                    "validated to be functional on a small set of NVIDIA "
                    "GPUs, published within about 72 hours of an upstream "
                    "model's availability, available at no charge under "
                    "the applicable licence terms, and not covered by "
                    "NVIDIA Enterprise support. NVIDIA's NIM FAQ, a "
                    "different page, says that using NIM in production "
                    "requires an NVIDIA AI Enterprise licence and that "
                    "Developer Program access is for prototyping, "
                    "research, development and testing only. The offerings "
                    "page states what the container costs; the FAQ states "
                    "what the licence permits. The twin does not reconcile "
                    "them."
                ),
            ),
            CatalogOption(
                id="nim-certified-feature-branch",
                name="NIM Certified, Feature Branch",
                summary="No charge under its terms; enterprise support needs a subscription.",
                details=(
                    "NVIDIA states that NIM Certified Feature Branch is "
                    "available at no charge under the applicable licence "
                    "terms and that an active NVIDIA AI Enterprise "
                    "subscription is required for enterprise support. The "
                    "same page's table gives its use as production "
                    "deployments that prioritise newer capabilities, "
                    "which is the sentence hardest to square with the NIM "
                    "FAQ's statement that production use requires an AI "
                    "Enterprise licence."
                ),
            ),
            CatalogOption(
                id="nim-certified-production-branch",
                name="NIM Certified, Production Branch",
                summary="Requires an NVIDIA AI Enterprise subscription; support included.",
                details=(
                    "NVIDIA states that NIM Certified Production Branch "
                    "requires an active NVIDIA AI Enterprise "
                    "subscription, and that Government Ready versions "
                    "exist for designated containers. NVIDIA's NIM FAQ "
                    "says AI Enterprise licences start at $4,500 per GPU "
                    "per year, or about $1 per GPU per hour in the cloud, "
                    "priced by the number of GPUs and not the number of "
                    "NIMs. The same FAQ says that using NIM in production "
                    "requires an AI Enterprise licence and that Developer "
                    "Program members may self-host on up to 16 GPUs for "
                    "research, development and testing. Production "
                    "Branch models are the case in which NVIDIA's "
                    "quickstart still calls for an NGC API key."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="profile-selection",
        name="Profile selection",
        blurb=(
            "Who picks the profile. Left alone, the container picks at "
            "every start from what it finds. An operator can pin the "
            "choice instead."
        ),
        limits="A pinned profile is no longer adapted to the hardware; that is the operator's job from then on",
        region_ids=["selector"],
        options=[
            CatalogOption(
                id="automatic",
                name="Automatic (NIM_MODEL_PROFILE unset)",
                summary="The container picks the best compatible profile for the detected GPUs.",
                details=(
                    "NVIDIA documents the inputs as GPU device, available "
                    "memory, estimated memory need and parallelism "
                    "constraints. A memory-aware selector estimates "
                    "weights, KV cache, activations and overhead and "
                    "prefers profiles estimated to fit. This is the "
                    "trace's path. NVIDIA's 2.1.6 page ranks optimized "
                    "profiles ahead of generic ones and non-LoRA ahead "
                    "of LoRA; between two generic profiles that both fit "
                    "it gives no rule, and the twin takes the first in "
                    "manifest order. In 2.1.6 the estimate is advisory: "
                    "when nothing fits, NIM warns and attempts a "
                    "fallback profile, and does not shorten the context "
                    "by itself. The 2.0.13 page said profiles that do "
                    "not fit were excluded."
                ),
            ),
            CatalogOption(
                id="pinned-profile",
                name="Pinned (NIM_MODEL_PROFILE set)",
                summary="An operator names a profile by its 64-character ID or its description.",
                details=(
                    "Set to an ID, or to a description such as the ones "
                    "list-model-profiles prints; NVIDIA advises checking "
                    "the ID again when the image version changes. It is "
                    "what an air-gapped start from an offline cache "
                    "uses. The 2.1.6 release notes list a known issue in "
                    "which an explicit profile for one model bypasses the "
                    "GPU compatibility check, which is a reminder that "
                    "pinning moves the responsibility to the operator."
                ),
            ),
            CatalogOption(
                id="list-profiles",
                name="Inspect first (list-model-profiles)",
                summary="Run the image once to print which profiles fit this machine.",
                details=(
                    "docker run --rm --gpus=all <image> "
                    "list-model-profiles prints each profile's ID, "
                    "description and a memory note, grouped as "
                    "compatible with system and runnable, compatible "
                    "with system but low memory, and incompatible with "
                    "system. For a low-memory profile the listing "
                    "suggests a reduced maximum model length. NVIDIA's "
                    "2.1.6 release notes say the IDs of optimized "
                    "profiles changed for many models, so an ID should "
                    "be listed again after an image upgrade."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="profile-dimensions",
        name="What a profile fixes",
        blurb=(
            "The things that differ from one profile to the next. They "
            "decide which files are downloaded and how the backend is "
            "launched, and none of them appears in a request."
        ),
        limits="Lower precision halves the weights and can change the generated text; more GPUs need more GPUs",
        region_ids=["manifest", "gpu"],
        options=[
            CatalogOption(
                id="precision",
                name="Precision",
                summary="How many bits each weight is stored in: bf16, fp8, mxfp4 or nvfp4.",
                details=(
                    "NVIDIA's 2.1.6 documentation lists bf16, fp8, mxfp4 "
                    "and nvfp4. Fewer bits means smaller files and less "
                    "GPU memory. In the twin a 30-billion-parameter "
                    "model is 60 GB in bf16 and 30 GB in fp8, which is "
                    "arithmetic on bytes per parameter and not a figure "
                    "for any real NIM."
                ),
            ),
            CatalogOption(
                id="tensor-parallelism",
                name="Tensor parallelism",
                summary="How many GPUs one copy of the model is split across.",
                details=(
                    "Written tp1, tp2 and so on in a profile's "
                    "description. A model too large for one GPU can be "
                    "split across several in the same server. In the "
                    "trace, host B's two 48 GB GPUs hold a bf16 model "
                    "that neither could hold alone. The even split of "
                    "the memory estimate across GPUs is the twin's "
                    "simplification."
                ),
            ),
            CatalogOption(
                id="lora",
                name="LoRA support",
                summary="Whether the profile can load fine-tuning adapters.",
                details=(
                    "Profiles carry a LoRA tag. NVIDIA documents that "
                    "the selector prefers non-LoRA profiles unless LoRA "
                    "is enabled, and that in 2.0 adapters must be in "
                    "Hugging Face PEFT format."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="model-source",
        name="Model source",
        blurb=(
            "Where the selected profile's files come from on a start "
            "that does not find them in the cache."
        ),
        limits="Reached only to download; a start with a full cache needs none of them",
        region_ids=["downloader", "registry", "edge"],
        options=[
            CatalogOption(
                id="ngc",
                name="NVIDIA NGC",
                summary="NVIDIA's catalog: the default source for a model-specific NIM.",
                details=(
                    "Addressed as ngc://. Files are verified against the "
                    "checksums in the manifest. NVIDIA states that it "
                    "signs models published to NGC with the OpenSSF "
                    "Model Signing standard; verifying that signature is "
                    "a manual step, separate from the checksum check."
                ),
            ),
            CatalogOption(
                id="hugging-face",
                name="Hugging Face",
                summary="A public or gated model repository, with a token.",
                details=(
                    "Addressed as hf://. NVIDIA recommends setting "
                    "HF_TOKEN even for public models, to avoid rate "
                    "limits."
                ),
            ),
            CatalogOption(
                id="object-storage",
                name="Object storage or a mirror",
                summary="Amazon S3, Google Cloud Storage or ModelScope.",
                details=(
                    "Addressed as s3://, gs:// or modelscope://. NVIDIA "
                    "documents NIM_REPOSITORY_OVERRIDE for a mirrored "
                    "copy of an NGC model, which keeps checksum "
                    "verification from the NGC manifest, and "
                    "NIM_MODEL_PATH for a custom model, which has no "
                    "manifest and no checksum verification."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cache",
        name="Cache and air gap",
        blurb=(
            "Where the downloaded files live, which decides whether a "
            "restart downloads anything and whether the container can "
            "run with no network at all."
        ),
        limits="A cache holds what was selected on the machine that filled it; a different GPU may select a profile that is not in it",
        region_ids=["cache"],
        options=[
            CatalogOption(
                id="mounted-cache",
                name="Host directory or persistent volume",
                summary="Mount storage at /opt/nim/.cache so it outlives the container.",
                details=(
                    "The quickstart's -v \"$LOCAL_NIM_CACHE:/opt/nim/.cache\" "
                    "and, on Kubernetes, a persistent volume claim. The "
                    "trace's restart finds 30 GB here and downloads "
                    "nothing."
                ),
            ),
            CatalogOption(
                id="ephemeral-cache",
                name="No mount",
                summary="The cache lives in the container's own filesystem and dies with it.",
                details=(
                    "Nothing stops a container from running this way. "
                    "Every replacement container downloads the profile "
                    "again. The test suite runs the trace like this to "
                    "show that the zero on the restart counter comes "
                    "from the mount."
                ),
            ),
            CatalogOption(
                id="offline-cache",
                name="Offline cache (air gap)",
                summary="Fill a cache on a connected machine, carry it across, mount it.",
                details=(
                    "NVIDIA's procedure: on a connected machine run the "
                    "image with download-to-cache -p and a profile ID "
                    "(or --all for every profile), copy the cache "
                    "directory to the isolated machine, mount it at "
                    "/opt/nim/.cache and set NIM_MODEL_PROFILE. NVIDIA's "
                    "instruction for the isolated phase is not to set "
                    "NGC_API_KEY or HF_TOKEN. The profile must be chosen "
                    "for the isolated machine's GPUs, not the connected "
                    "one's."
                ),
            ),
            CatalogOption(
                id="model-store",
                name="Model store (air gap)",
                summary="Export one profile as a directory and point the container at it.",
                details=(
                    "create-model-store -p <profile> -m <dir> writes a "
                    "formatted model directory from a cached profile; "
                    "the isolated container is run with NIM_MODEL_PATH "
                    "set to the mounted directory and "
                    "NIM_SERVED_MODEL_NAME."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="backend",
        name="Inference backend",
        blurb=(
            "The engine behind the proxy. In the 2.x line there is one "
            "per image, and the application cannot tell which."
        ),
        limits="The backend in the image must support the model's architecture",
        region_ids=["backend"],
        options=[
            CatalogOption(
                id="vllm",
                name="vLLM",
                summary="The engine in a vLLM image of NIM 2.x, on loopback port 8001.",
                details=(
                    "NVIDIA's 2.1.6 overview says NIM builds on the vLLM "
                    "and SGLang engines and that each image includes one "
                    "of them. The 2.1.6 notes record an update from vLLM "
                    "0.31.0 to 0.32.0. "
                    "Engine settings are passed as vLLM arguments to "
                    "nim-serve, and metrics are those vLLM exposes."
                ),
            ),
            CatalogOption(
                id="sglang",
                name="SGLang images",
                summary="Separate images for particular models, with the same front door.",
                details=(
                    "NVIDIA publishes SGLang-based images beside the "
                    "vLLM ones, including a model-free SGLang container "
                    "in 2.1.6, which updates SGLang from 0.5.21 to "
                    "0.5.22. An SGLang image loads only sglang "
                    "profiles; the proxy and the API in front are the "
                    "same."
                ),
            ),
            CatalogOption(
                id="one-x-multi-backend",
                name="NIM 1.x (archived)",
                summary="The 1.x line: several backends in one image, including pre-built TensorRT-LLM engines.",
                details=(
                    "The 1.x line shipped optimized profiles tagged for "
                    "particular GPUs, some of them TensorRT-LLM engines "
                    "compiled in advance, and preferred tensorrt_llm "
                    "over vllm over sglang. NVIDIA's 2.x documentation "
                    "lists that selector as removed and the 1.x "
                    "documentation as archived. Descriptions of NIM "
                    "that speak of a pre-built engine per GPU model are "
                    "describing 1.x. What 2.x keeps is the optimized "
                    "profile: a configuration listed for a GPU model in "
                    "the support matrix, with a tuning objective, run by "
                    "the image's one engine."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="api",
        name="API and probes",
        blurb=(
            "Everything an application or an orchestrator can ask the "
            "container, all on the proxy's port."
        ),
        limits="The interface is fixed; the generated text and the speed are not",
        region_ids=["proxy", "client"],
        options=[
            CatalogOption(
                id="openai-compatible",
                name="OpenAI-compatible inference",
                summary="/v1/chat/completions, /v1/completions and /v1/responses, with streaming.",
                details=(
                    "Existing OpenAI client libraries work by changing "
                    "the base URL and the model name. /v1/models lists "
                    "the served name. NVIDIA's migration guide notes "
                    "that 2.0 removed the nvext request object used in "
                    "1.x, so the interface did change once, between "
                    "major versions."
                ),
            ),
            CatalogOption(
                id="health-probes",
                name="Health probes",
                summary="/v1/health/live and /v1/health/ready.",
                details=(
                    "Live answers as soon as the proxy is up. Ready "
                    "returns 200 only after the backend has loaded the "
                    "model. NIM_HEALTH_PORT moves both to a dedicated "
                    "port. A readiness probe is what keeps traffic away "
                    "during the first start's download."
                ),
            ),
            CatalogOption(
                id="metrics",
                name="Metrics",
                summary="/v1/metrics, in the form vLLM exposes.",
                details="For scraping by a monitoring system.",
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment",
        blurb=(
            "What starts the container. The startup sequence inside is "
            "the same in each case."
        ),
        limits="A scheduler that starts a replica on a new node triggers a first-start download there unless the cache is shared",
        region_ids=["proxy", "cache"],
        options=[
            CatalogOption(
                id="docker",
                name="docker run",
                summary="One container on one host, as in the trace.",
                details=(
                    "docker run --gpus=all -v "
                    "\"$LOCAL_NIM_CACHE:/opt/nim/.cache\" -p 8000:8000 "
                    "and the image."
                ),
            ),
            CatalogOption(
                id="kubernetes",
                name="Kubernetes: Helm or the NIM Operator",
                summary="A chart or an operator, with the cache on a persistent volume.",
                details=(
                    "NVIDIA documents a Helm chart, the NIM Operator, "
                    "KServe, OpenShift and Run:ai. The cache becomes a "
                    "persistent volume claim, and the readiness probe "
                    "gates traffic."
                ),
            ),
            CatalogOption(
                id="cloud",
                name="Cloud provider services",
                summary="Google Cloud, AWS, Azure and Oracle have documented routes.",
                details=(
                    "The same image run by a cloud provider's container "
                    "or machine-learning service."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hardware",
        name="Hardware underneath",
        blurb=(
            "The one input the image could not know when it was built. "
            "Changing it changes the profile and not the request."
        ),
        limits="NVIDIA's support matrix lists each NIM's verified GPUs and its profiles; the twin's hosts and manifest are illustrative",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="single-gpu",
                name="One GPU",
                summary="The model fits one GPU, at some precision.",
                details=(
                    "Host A in the trace: one 80 GB GPU, on which the "
                    "bf16 profile is low memory and the fp8 profile is "
                    "selected."
                ),
            ),
            CatalogOption(
                id="multi-gpu",
                name="Several GPUs in one server",
                summary="A tensor-parallel profile splits the model across them.",
                details=(
                    "Host B in the trace: two 48 GB GPUs, on which "
                    "vllm-bf16-tp2-pp1 is selected at 43 GB per GPU. An "
                    "eight-GPU server such as the one in "
                    "DellPowerEdgeXE9680 is the same case with more to "
                    "split across."
                ),
            ),
            CatalogOption(
                id="multi-node",
                name="Several nodes",
                summary="One model across more than one server.",
                details=(
                    "NVIDIA documents a multi-node deployment route and "
                    "NIM_DISABLE_MODEL_DOWNLOAD, for cases in which only "
                    "one node should download. A rack-scale system such "
                    "as the one in DellPowerEdgeXE9712 is where this "
                    "applies."
                ),
            ),
        ],
    ),
]
