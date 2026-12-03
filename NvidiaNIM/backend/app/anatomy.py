"""Map of one NVIDIA NIM container on its host, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG. The
subject is software, so this is an architecture map, not a floorplan
(project scope guardrail).

The drawing reads left to right and makes three arguments in space.

The first is the API. On the left is the application. Next to it is a
narrow, full-height strip: the proxy on port 8000, the only thing the
application ever touches. Everything that varies with the hardware (the
manifest, the selector, the backend, the GPUs, the cache) is strictly to
the right of that strip, which is why the application does not change when
they do.

The second is the selector's position. In the first column of the
container the manifest is on top, the selector under it, and the GPUs are
at the bottom of the same column, on the host. The selector sits between
what could run and what is there.

The third is the cache. The downloader is in the second column of the
container and the cache is directly below it, in the host zone, not the
container zone: it is a host directory mounted in, so it outlives the
container. Near the right edge a narrow strip marks the network edge, and
the registry is the only block beyond it. A start that finds its files in
the cache never lights anything past that strip.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, SourceLink, StackAnatomy, StackRegion, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_H100_CARD_SIDE = Photo(
    url="/photos/h100-card-side-1600.webp",
    caption=(
        "An NVIDIA H100 PCIe card, a data-centre GPU with 80 GB of memory. An"
        " example of what a NIM container finds when it inspects its host at "
        "startup; the twin itself names no GPU model."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)

ANATOMY = StackAnatomy(
    id="nvidia-nim",
    name="NVIDIA NIM · one inference microservice on its host",
    vendor="NVIDIA",
    form_factor="Container image per model, with an OpenAI-compatible API on port 8000",
    generation="NIM for LLMs and VLMs 2.1.6 documentation · vLLM backend",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "NVIDIA NIM is a way of packaging an AI model so that it can be "
            "run as a service. Each model comes as one container image: a "
            "sealed bundle of software that starts the same way on any "
            "suitable machine. This map shows one such container on the "
            "server it runs on, and it reads from left to right. On the "
            "far left is your application. Next to it is a thin strip, the "
            "front door, listening on port 8000. Your application only "
            "ever talks to that strip, using a request format made popular "
            "by OpenAI that many programs already speak. To the right of "
            "the strip is the inside of the container. At the top is the "
            "manifest, a list of the forms in which this model can be run, "
            "called profiles. Under it is the selector, which looks at the "
            "GPUs below it, the processors that do the model's arithmetic, "
            "and picks the profile that fits them. Beside the selector is "
            "the downloader, which fetches the files for that one profile, "
            "and under the downloader is the cache where they are kept. "
            "The cache is drawn outside the container, on the server, "
            "because it is a folder of the server's: when the container "
            "is thrown away and started again, the files are still there. "
            "Past the thin strip on the right is NVIDIA's registry, the "
            "download site. It is needed once per server and profile. The "
            "idea to hold on to is that the container decides what to run "
            "only after it has seen the GPU, so the same image works on "
            "different hardware and your application never has to change."
        ),
        plain=(
            "NVIDIA NIM packages a model as a container image with a "
            "standard web interface. This map shows one NIM container on "
            "its host, left to right. The application talks only to the "
            "proxy, a thin process on port 8000 that offers an "
            "OpenAI-compatible API and the health checks. Inside the "
            "container, the manifest lists profiles: ways of running this "
            "model that differ in precision and in how many GPUs they "
            "use. The selector reads the manifest above it and the GPUs "
            "below it and picks a profile that fits. The downloader "
            "fetches that profile's files into the cache, which is a host "
            "folder mounted into the container, so it survives a restart. "
            "The backend loads the files into GPU memory and serves. The "
            "registry beyond the network edge is contacted only to "
            "download. The profile is chosen at startup, after the "
            "hardware is known, and the application is not told."
        ),
        standard=(
            "NVIDIA NIM is a family of inference microservices: one "
            "container image per model, an OpenAI-compatible API on a "
            "standard port, and a startup sequence that adapts the "
            "container to the GPUs it is given. This map is one NIM for "
            "LLMs container on its host. It reads left to right. The "
            "application talks to the proxy, a thin process on port 8000 "
            "that serves health probes and routes inference requests; it "
            "is drawn as a full-height strip because it is the whole of "
            "what the application can see. Behind it, the image carries a "
            "model manifest that lists profiles, each defined by backend, "
            "precision, tensor parallelism and pipeline parallelism. The "
            "selector sits between the manifest and the GPUs: at startup "
            "it estimates each profile's memory need and prefers one "
            "that fits. The selected profile decides which files "
            "the downloader fetches and how the backend (vLLM in this "
            "image, on loopback port 8001) is launched. The cache is drawn "
            "in the host zone, under the downloader, because it is a host "
            "directory mounted at /opt/nim/.cache; it outlives the "
            "container, and it is also what NVIDIA's air-gap procedure "
            "carries across. The registry (NGC) is the only block beyond "
            "the network edge. The image contains no weights, so the "
            "first start on a host pays for a download; that is the "
            "honest cost of choosing the profile after seeing the GPU. "
            "The model, its four profiles and all sizes and timings in "
            "this twin are illustrative. Related twins: "
            "DellPowerEdgeXE9712 (its catalog names NIM), "
            "DellPrivateCloud, DellProMaxPlus, DellDesksideAgenticAI, and "
            "NvidiaTriton for NVIDIA's general-purpose inference server."
        ),
        technical=(
            "One NIM for LLMs container (2.1.6 documentation). Client to "
            "proxy on :8000 (OpenAI-compatible inference endpoints, "
            "/v1/models, /v1/metrics, /v1/health/live and /ready); proxy "
            "to vLLM on loopback :8001. The image ships a model manifest "
            "of profiles (backend, precision, TP, PP, LoRA) and no "
            "weights. Startup: proxy, detect GPUs and select a profile "
            "(memory-aware: weights, KV cache, activations, overhead; "
            "compatible / low memory / incompatible; advisory, with a "
            "warned fallback when none fit), download that "
            "profile's files to NIM_CACHE_PATH with checksum verification "
            "(skipped on a cache hit), launch the backend, report ready. "
            "The cache is a host mount at /opt/nim/.cache. NGC is reached "
            "only to download. Model, manifest, sizes and timings here "
            "are illustrative."
        ),
        expert=(
            "Client, proxy :8000, manifest, memory-aware selector, "
            "downloader, vLLM :8001, GPUs, host-mounted cache, NGC. "
            "Profile bound at startup; weights not in the image."
        ),
    ),
    regions=[
        StackRegion(
            id="client", kind="client", label="Application", zone="client",
            x=3, y=4, w=12, h=52,
            description=(
                "The program that wants text generated. It holds three "
                "things: a base URL, a model name and its own prompt. It "
                "sends POST /v1/chat/completions to port 8000, in the "
                "request format existing OpenAI client libraries produce. "
                "It does not know which profile is running, what "
                "precision the weights are in, or how many GPUs there "
                "are, and no field in the request could say so."
            ),
        ),
        StackRegion(
            id="proxy", kind="proxy", label="API proxy :8000", zone="api",
            x=19, y=4, w=5, h=52,
            description=(
                "A thin proxy on the external port, 8000 by default "
                "(NIM_SERVER_PORT). It is the first process to start. It "
                "serves /v1/health/live and /v1/health/ready, routes "
                "/v1/chat/completions, /v1/completions and /v1/responses "
                "to the backend, serves /v1/models and /v1/metrics, and "
                "handles TLS and CORS. NVIDIA documents it as a thin "
                "proxy; the map draws it as a full-height strip because "
                "it is the only part of the container an application "
                "touches."
            ),
        ),
        StackRegion(
            id="manifest", kind="manifest", label="Model manifest: the profiles", zone="container",
            x=28, y=4, w=40, h=8,
            description=(
                "A list, built into a model-specific image, of the "
                "profiles this model can be run with. NVIDIA defines a "
                "profile by backend, precision, tensor parallelism, "
                "pipeline parallelism and LoRA support, gives each a "
                "64-character ID, and documents bf16, fp8, mxfp4 and "
                "nvfp4 as precisions. Running the image with "
                "list-model-profiles prints them grouped by whether they "
                "fit this machine. The four profiles in this twin "
                "(vllm-bf16-tp1-pp1, vllm-bf16-tp2-pp1, vllm-fp8-tp1-pp1, "
                "vllm-fp8-tp2-pp1) are illustrative. The manifest lists "
                "files and checksums; the image does not contain the "
                "weights."
            ),
        ),
        StackRegion(
            id="selector", kind="selector", label="Profile selector", zone="container",
            x=28, y=15, w=18, h=9,
            description=(
                "Runs on every start, after the GPUs are detected. NVIDIA "
                "documents a memory-aware selector that estimates each "
                "profile's GPU memory from weights, KV cache, activations "
                "and overhead, and sorts profiles into compatible, low "
                "memory (the estimate fits only with a shorter context "
                "length) and incompatible. Setting NIM_MODEL_PROFILE to a "
                "profile ID or description overrides the automatic "
                "choice. The 2.1.6 documentation says the selector "
                "prefers profiles estimated to fit, ranks optimized "
                "profiles ahead of generic ones within each memory "
                "category, and prefers non-LoRA profiles unless LoRA is "
                "enabled. It gives no rule between two generic profiles "
                "that both fit, so taking the first in manifest order is "
                "this twin's simplification. When no estimate fits, "
                "2.1.6 does not refuse to start: it warns, falls back to "
                "a profile the hardware and parallelism constraints "
                "allow, and attempts to start it without shortening the "
                "context, so the backend may then run out of memory. The "
                "2.0.13 and 2.1.4 pages said profiles that do not fit "
                "were excluded from selection."
            ),
        ),
        StackRegion(
            id="downloader", kind="downloader", label="Model download", zone="container",
            x=50, y=15, w=18, h=9,
            description=(
                "Fetches the selected profile's files, and only those, "
                "into the cache at container startup. NVIDIA documents "
                "NGC, Hugging Face, Amazon S3, Google Cloud Storage, "
                "ModelScope and local storage as sources, and checksum "
                "verification against the manifest as on by default. If "
                "the files are already in the cache, this stage is "
                "skipped. The same code runs as the download-to-cache "
                "command, which is how a cache is filled ahead of time "
                "for a site with no network."
            ),
        ),
        StackRegion(
            id="backend", kind="backend", label="Inference backend (vLLM) on loopback :8001", zone="container",
            x=28, y=27, w=40, h=9,
            description=(
                "The process that loads the model and runs it on the "
                "GPUs. In this twin's image it is vLLM, an open-source "
                "inference engine; NVIDIA describes the 2.x design as "
                "one container, one backend, and each image carries "
                "either vLLM or SGLang. It "
                "listens on port 8001, loopback only, and is launched "
                "with arguments derived from the selected profile. NIM "
                "1.x bundled several backends, including TensorRT-LLM "
                "engines pre-built for particular GPUs; the 2.x "
                "documentation lists that selection mechanism as removed."
            ),
        ),
        StackRegion(
            id="gpu", kind="gpu", label="GPUs on the host", zone="host",
            photo=PHOTO_H100_CARD_SIDE,
            x=28, y=42, w=18, h=14,
            description=(
                "The hardware the container was started with. How many "
                "GPUs and how much memory each has is the input the image "
                "could not know when it was built. In the trace, host A "
                "has one 80 GB GPU and host B has two 48 GB GPUs, and the "
                "same image selects a different profile on each. The "
                "figures are illustrative and no GPU model is named. "
                "For a real NIM, NVIDIA's support matrix lists the "
                "generic profiles by precision and tensor parallelism, "
                "any optimized profiles by GPU model and tuning "
                "objective, and the GPUs the model was verified on."
            ),
        ),
        StackRegion(
            id="cache", kind="cache", label="Model cache (host folder)", zone="host",
            x=50, y=42, w=18, h=14,
            description=(
                "The directory the container sees at /opt/nim/.cache "
                "(NIM_CACHE_PATH). In NVIDIA's quickstart it is a host "
                "directory mounted with -v, and the stated reason is to "
                "avoid downloading the model again on later restarts. "
                "It is drawn on the host, not in the container, because "
                "that is where the bytes are. It is also the unit of "
                "NVIDIA's offline-cache air-gap route: fill it on a "
                "connected machine, copy it, mount it on the isolated "
                "one, and set NIM_MODEL_PROFILE and no API key. If the "
                "cache is left inside the container's own filesystem, "
                "it is deleted with the container."
            ),
        ),
        StackRegion(
            id="edge", kind="edge", label="Network edge", zone="edge",
            x=73, y=4, w=3, h=52,
            description=(
                "The edge of the host's network. Model files cross it "
                "inward during a download and at no other time in this "
                "trace. A start that finds its profile in the cache does "
                "not need it, which is what makes an air-gapped "
                "deployment possible."
            ),
        ),
        StackRegion(
            id="registry", kind="registry", label="Model registry (NGC)", zone="outside",
            x=80, y=4, w=17, h=52,
            description=(
                "NVIDIA's NGC catalog, where the container image and the "
                "model files are published. NVIDIA states that it signs "
                "models published to NGC using the OpenSSF Model Signing "
                "standard; checking that signature is a separate, manual "
                "step from the checksum verification NIM does itself. "
                "The registry is the only block outside the network "
                "edge, and the trace lights it only on steps that "
                "download bytes."
            ),
        ),
    ],
    stats=[
        Stat(label="Packaging", value="One container image per model (model-specific NIM); a model-free image takes the model as a runtime setting"),
        Stat(label="API", value="OpenAI-compatible: /v1/chat/completions, /v1/completions, /v1/responses on port 8000"),
        Stat(label="Health probes", value="/v1/health/live and /v1/health/ready"),
        Stat(label="Backend (2.x line)", value="One engine per image, vLLM or SGLang, on loopback port 8001; 2.1.6 ships vLLM 0.32.0 and SGLang 0.5.22"),
        Stat(label="Startup order (NVIDIA docs)", value="Proxy, select profile, download model, launch backend, report ready"),
        Stat(label="Cache path", value="/opt/nim/.cache (NIM_CACHE_PATH), a host mount in NVIDIA's quickstart"),
        Stat(label="Profile fit classes", value="Compatible, low memory, incompatible"),
        Stat(label="Ordering among compatible profiles", value="NVIDIA 2.1.6: fitting profiles preferred, optimized ahead of generic, non-LoRA first. Not published between two generic profiles that both fit; first in manifest order is this twin's reading"),
        Stat(label="When no profile's estimate fits", value="NVIDIA 2.1.6: a warning and a fallback attempt, not a refusal to start (2.0.13 said such profiles were excluded). Not modelled in the trace"),
        Stat(label="Licensing (NVIDIA)", value="Offerings page: NIM and NIM Certified Feature Branch at no charge under the applicable license terms; Production Branch requires an NVIDIA AI Enterprise subscription. NVIDIA's NIM FAQ: production use requires an NVIDIA AI Enterprise license"),
        Stat(label="NVIDIA AI Enterprise list price", value="NVIDIA's NIM FAQ says licenses start at $4,500 per GPU per year"),
        Stat(label="Current release when checked", value="2.1.6, read 2026-11-25; the twin was first written against 2.0.13"),
        Stat(label="Model, manifest, sizes and timings in this twin", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Architecture (proxy and backend, ports, routing, the five-stage container startup sequence)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/architecture.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Model Profiles and Selection (profile definition, selection chain, advisory memory classes and the fallback, optimized ahead of generic, list-model-profiles, mechanisms removed from 1.x)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/model-profiles-and-selection.html"
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.0.13: Model Profiles and Selection (the earlier wording: weights-fit class definitions, profiles that do not fit excluded from selection)",
            url="https://docs.nvidia.com/nim/large-language-models/2.0.13/deployment/model-profiles-and-selection.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Quickstart (docker run, the cache mount, readiness check, example request, when an NGC API key is needed)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/get-started/quickstart.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Model Download (sources, NIM_CACHE_PATH, download-to-cache, create-model-store, checksum verification)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/model-download.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Air-Gap Deployment (connected phase, offline cache and model store routes, no API key offline)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/air-gap-deployment.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Overview (model-specific and model-free NIMs, built on vLLM and SGLang, one container one backend)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/about-nim-llm/overview.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: NIM Offerings (NIM, NIM Certified Feature Branch and Production Branch, what needs NVIDIA AI Enterprise)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/about-nim-llm/nim-offerings.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs 2.0.13: 1.x Migration Guide (vLLM as the sole backend, nim-serve, removed variables and request fields)",
            url="https://docs.nvidia.com/nim/large-language-models/2.0.13/reference/1.x-migration-guide.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Support Matrix (per model: generic profiles by precision and tensor parallelism, optimized profiles by GPU and tuning objective, verified GPUs)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/support-matrix.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Environment Variables (NIM_SERVER_PORT, NIM_HEALTH_PORT, NIM_CACHE_PATH, NIM_MODEL_PROFILE, NIM_MODEL_PATH, NIM_MAX_MODEL_LEN and the rest)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/environment-variables.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: API Reference (chat completions, completions, responses, messages, models, health, metrics)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/api-reference.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Troubleshooting GPU memory errors (the estimate warns and does not block; NIM does not shorten the context by itself)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/troubleshooting/memory.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs and VLMs 2.1.6: Release Notes (engine versions, changed optimized profile IDs, known issues)",
            url="https://docs.nvidia.com/nim/large-language-models/2.1.6/about-nim-llm/release-notes.html",
        ),
        SourceLink(
            label="NVIDIA — NIM for LLMs 1.15.0 (archived): Model Profiles (optimized and generic profiles, TensorRT-LLM engines per GPU, the 1.x selection order)",
            url="https://archive.docs.nvidia.com/nim/large-language-models/1.15.0/profiles.html",
        ),
        SourceLink(
            label="NVIDIA — NIM General FAQ (NVIDIA AI Enterprise pricing per GPU, Developer Program limits, what counts as production)",
            url="https://docs.api.nvidia.com/nim/docs/product",
        ),
    ],
)


STARTUP_INTRO_TITLE = L(
    novice="One AI model in a box that works out what machine it is on",
    plain="A NIM container from docker run to ready, on two different machines",
    standard="One NIM image, two hosts: the profile is chosen after the GPU is seen",
    technical="NIM startup trace: proxy, detect, select, download, load, ready, restart, rehost",
    expert="NIM container startup trace",
)

STARTUP_INTRO = L(
    novice=(
        "Follow one NVIDIA NIM container from the moment it is started. A "
        "NIM is an AI model packaged as a service. The package does not "
        "contain the model's weights. It contains a list of forms the "
        "model can take, and when it starts it looks at the GPUs it has "
        "been given, picks the form that fits, downloads it, and begins "
        "answering requests. Then the container is restarted, and then "
        "the same package is started on a different machine. Watch two "
        "counters. Bytes downloaded on restart stays at zero, because the "
        "downloaded files are kept in a folder on the server. Application "
        "code changes stays at zero, because your program talks to the "
        "same front door whatever is behind it. The number that is not "
        "zero is the first download, four minutes in this example, and "
        "that is the honest price of deciding this late."
    ),
    plain=(
        "Follow one NIM image through docker run on a one-GPU host: the "
        "proxy starts, the container detects its GPU, selects a profile "
        "from its manifest, downloads that profile's files into a cache, "
        "loads them and reports ready. A first request is served. The "
        "container is restarted and finds the cache. Then the same image "
        "starts on a two-GPU host and selects a different profile, and the "
        "same request is sent again. Watch bytes downloaded on restart "
        "and application code changes stay at zero, and watch the first "
        "download, which is where the time goes."
    ),
    standard=(
        "Follow one NVIDIA NIM image through its documented startup "
        "sequence on host A (one 80 GB GPU): the proxy binds port 8000, "
        "the container detects its GPU, the memory-aware selector picks a "
        "profile from the manifest, that profile's 30 GB are downloaded "
        "into a host-mounted cache, the vLLM backend loads them and the "
        "readiness probe returns 200. A first OpenAI-compatible request is "
        "served. The container is replaced and starts again from the "
        "cache. Then the same image starts on host B (two 48 GB GPUs), "
        "selects a different profile, and answers the same request. Two "
        "counters exist to be zero: bytesDownloadedOnRestart, computed "
        "from the cache's contents, and applicationCodeChanges, computed "
        "by diffing the two requests. The first download is the longest "
        "stage. The model, its manifest, the sizes and the timings are "
        "illustrative; the sequence, the fit classes and the endpoints are "
        "from NVIDIA's NIM for LLMs and VLMs 2.1.6 documentation."
    ),
    technical=(
        "NIM startup trace on two hosts. Host A, 1 x 80 GB: proxy, "
        "detect, select vllm-fp8-tp1-pp1 (bf16-tp1 low memory), download "
        "30 GB, load, ready at 279 s, first request, restart from cache "
        "in 39 s with 0 bytes fetched. Host B, 2 x 48 GB: select "
        "vllm-bf16-tp2-pp1, download 60 GB, same request. "
        "applicationCodeChanges and bytesDownloadedOnRestart are computed "
        "and zero. Sizes and timings illustrative."
    ),
    expert=(
        "Proxy, detect, select, download, load, ready, request, restart "
        "from cache, rehost, same request. Two profiles, 0 code changes, "
        "0 bytes on restart."
    ),
)
