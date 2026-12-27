"""Pure container-startup engine for the NVIDIA NIM twin.

``simulate()`` returns the deterministic trace of one NIM image's life on
two hosts: ``docker run`` on a host with one GPU, the proxy coming up, the
container reading its GPUs, a model profile being chosen from the manifest
the image shipped with, that profile's files being downloaded into a cache
volume, the backend loading them, the readiness probe turning to 200, a
first request, a restart that finds the cache, and then the same image
started on a host with different GPUs, followed by the same request. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock.

The two hero counters are computed, not declared.

* ``bytes_downloaded_on_restart`` is the bytes a start fetched when it was
  not the first start on its host: the selected profile's files minus what
  the cache volume already held. With the cache on a mounted volume that is
  zero. ``run(persistent_cache=False)`` puts the cache in the container's
  own filesystem, which dies with the container, and the same restart
  fetches the whole profile again.
* ``application_code_changes`` is a field-by-field diff of the request the
  application sends to the first host and the one it sends to the second.
  The request is built from the image's served model name, which does not
  depend on the profile, so the diff is empty while the two hosts run two
  different profiles. ``run(expose_profile=True)`` is a deployment in which
  the served name carries the profile (the engine file, in effect), and the
  diff is then one field.

The byte ledger is exact: on every step past the download stage,
``downloaded_this_start_gb + served_from_cache_gb == profile_files_gb``, and
on every step ``cache_gb == downloaded_total_gb`` (nothing is evicted).

What is NVIDIA's and what is the twin's. The startup order (proxy, select,
download, launch backend, ready), the three fit classes, the four terms of
the memory estimate, the cache path, the ports and the endpoints are from
the NIM for LLMs and VLMs 2.1.6 documentation (read 2026-11-25; see
VERIFICATION.md). The model, its manifest, the gigabyte figures, the even
split of the estimate across tensor-parallel GPUs, the rule that the first
fitting profile in manifest order wins, and every timing are illustrative.
So is the model shape the KV cache is derived from (``MODEL_SHAPE``), the
full context length and the context arithmetic built on them, which is the
twin's and not something NIM is documented to compute. The 16-token cache
block is vLLM 0.32.0's default, read in its source.

What NVIDIA documents about the order, in 2.1.6: the memory-aware selector
"prefers profiles estimated to fit available GPU memory, with a compatible
fallback when none fit or estimates are unavailable"; it prefers non-LoRA
profiles unless LoRA is enabled; and "within each memory category,
optimized profiles rank ahead of generic ones". The twin's manifest holds
four generic, non-LoRA vLLM profiles, so none of those documented rules
separates two of them that both fit, and manifest order is the twin's
tie-break. The 2.0.13 and 2.1.4 pages said instead that profiles which do
not fit "are excluded from selection"; 2.1.6 makes the estimate advisory
(``fallback_profile`` below).
"""

from __future__ import annotations

from .leveling import L
from .models import Ledger, ProfileVerdict, StartSummary, StartupState

GB = 1_000_000_000

#: The illustrative model: 30 billion parameters. Not a named NIM.
PARAMETERS_BILLION = 30
SERVED_MODEL_NAME = "example/model-30b-instruct"
IMAGE = "nvcr.io/nim/example/model-30b-instruct:2.1.6"

#: Bytes per parameter by precision. bf16 is 16 bits, fp8 is 8.
BYTES_PER_PARAMETER = {"bf16": 2, "fp8": 1}

#: The shape the KV cache is sized from. Illustrative: a plausible decoder
#: with grouped-query attention at 30 billion parameters, not a named NIM
#: and not any published model's configuration. ``layers`` is the number of
#: decoder layers, ``kv_heads`` the number of key-value heads per layer
#: (fewer than the query heads, which is what grouped-query attention
#: means), ``head_dim`` the width of one head's vector.
MODEL_SHAPE = {"layers": 48, "kv_heads": 8, "head_dim": 128}

#: Bytes per stored key or value element. The cache is kept in bf16 in
#: every profile the trace runs; fp8 is here so the tests can show what a
#: KV precision switch would do. No profile in the manifest uses it.
BYTES_PER_KV_ELEMENT = {"bf16": 2, "fp8": 1}

#: The twin's full context length, in tokens. Illustrative, chosen so the
#: derived cache is the 20 GB the twin has always used:
#: 196,608 B per token x 102,400 tokens = 20,132,659,200 B.
MAX_MODEL_LEN = 102_400

#: Tokens per cache block. vLLM allocates its KV cache in fixed blocks, and
#: 16 is ``CacheConfig.DEFAULT_BLOCK_SIZE`` in vLLM 0.32.0, the version the
#: NIM 2.1.6 release notes name (read 2026-12-05). vLLM 0.34.0 changed the
#: default to 64; see VERIFICATION.md.
KV_BLOCK_TOKENS = 16

#: The shorter conversation the capacity figures are quoted at. Illustrative.
REFERENCE_CONTEXT_TOKENS = 8_192

#: The other two terms of the memory estimate NVIDIA names (weights, KV
#: cache, activations, overhead). Illustrative gigabytes.
ACTIVATIONS_GB = 2
OVERHEAD_GB_PER_GPU = 2

#: The image's manifest, in the order this twin's selector tries it:
#: highest precision first, fewest GPUs first. (precision, tensor parallel).
MANIFEST: tuple[tuple[str, int], ...] = (
    ("bf16", 1),
    ("bf16", 2),
    ("fp8", 1),
    ("fp8", 2),
)

#: The two hosts. Illustrative: sizes common among data-centre GPUs, with
#: no model named. NVIDIA's support matrix lists, per real NIM, its generic
#: profiles by precision and tensor parallelism, its optimized profiles by
#: GPU model, and the GPUs it was verified on; this manifest is not one of
#: them.
HOST_A: dict = {"name": "host A", "gpu_count": 1, "gpu_memory_gb": 80}
HOST_B: dict = {"name": "host B", "gpu_count": 2, "gpu_memory_gb": 48}
#: A host no profile's estimate fits, for the tests.
HOST_TOO_SMALL: dict = {"name": "small host", "gpu_count": 1, "gpu_memory_gb": 16}

#: Illustrative rates and fixed costs, in seconds.
PROXY_SECONDS = 2.0
DETECT_SECONDS = 1.0
SELECT_SECONDS = 1.0
DOWNLOAD_GB_PER_SECOND = 0.125  # a 1 Gb/s link
LOAD_GB_PER_SECOND = 2.0        # local NVMe into GPU memory
BACKEND_INIT_SECONDS = 20.0
REQUEST_SECONDS = 3.0

API_PORT = 8000
BACKEND_PORT = 8001
CHAT_PATH = "/v1/chat/completions"


# ---- The profile arithmetic ----------------------------------------------


def describe(precision: str, tp: int) -> str:
    """A profile description in NVIDIA's documented base form."""
    return f"vllm-{precision}-tp{tp}-pp1"


def weights_gb(precision: str) -> int:
    """Gigabytes of weight files: parameters times bytes per parameter."""
    return PARAMETERS_BILLION * BYTES_PER_PARAMETER[precision]


def kv_bytes_per_token(kv_dtype: str = "bf16") -> int:
    """Bytes of KV cache one token of one sequence occupies. Every layer
    stores one key vector and one value vector per KV head, each
    ``head_dim`` elements wide: 2 x layers x kv_heads x head_dim elements.
    With the illustrative shape and bf16, 2 x 48 x 8 x 128 x 2 = 196,608."""
    return (
        2 * MODEL_SHAPE["layers"] * MODEL_SHAPE["kv_heads"]
        * MODEL_SHAPE["head_dim"] * BYTES_PER_KV_ELEMENT[kv_dtype]
    )


def kv_bytes(context_tokens: int, sequences: int = 1, kv_dtype: str = "bf16") -> int:
    """Bytes of KV cache for ``sequences`` conversations of
    ``context_tokens`` tokens each. Exact: the cache is linear in both."""
    return kv_bytes_per_token(kv_dtype) * context_tokens * sequences


#: The KV cache term of the estimate, in whole gigabytes: the cache for one
#: sequence at the full context length, 20,132,659,200 B, rounded. This
#: was a flat constant of 20 before the cache was derived; it is still 20.
KV_CACHE_GB = round(kv_bytes(MAX_MODEL_LEN) / GB)


def estimate_gb(precision: str, tp: int) -> int:
    """Total GPU memory the profile needs at full context: weights, KV
    cache, activations and per-GPU overhead. Whole gigabytes: the KV term
    is the derived cache rounded (``KV_CACHE_GB``)."""
    return weights_gb(precision) + KV_CACHE_GB + ACTIVATIONS_GB + OVERHEAD_GB_PER_GPU * tp


def eligible(tp: int, host: dict) -> bool:
    """The parallelism constraint, which the memory estimate never
    overrides: a profile cannot be split across more GPUs than exist."""
    return tp <= host["gpu_count"]


def classify(precision: str, tp: int, host: dict) -> str:
    """NVIDIA's three classes. In the 2.1.6 wording: compatible, the
    estimate fits; low memory, it "fits only with a shorter context
    length"; incompatible, it exceeds GPU memory "even with a shorter
    context length". The twin's stand-in for "with a shorter context" is
    the weights alone fitting, which is how the 2.0.13 page defined the
    classes. How much shorter the context would have to be is worked out
    separately (``max_context_tokens``) and does not feed this verdict.
    A profile that wants more GPUs than exist is listed as
    incompatible too, as in NVIDIA's sample ``list-model-profiles``
    output."""
    if not eligible(tp, host):
        return "incompatible"
    per_gpu_weights = weights_gb(precision) / tp
    per_gpu_total = estimate_gb(precision, tp) / tp
    if per_gpu_weights > host["gpu_memory_gb"]:
        return "incompatible"
    if per_gpu_total > host["gpu_memory_gb"]:
        return "low-memory"
    return "compatible"


# ---- The context arithmetic -----------------------------------------------
#
# How much shorter "a shorter context" is. This is the twin's arithmetic,
# not a NIM feature: NVIDIA's pages say NIM does not reduce the context
# length by itself, and document ``NIM_MAX_MODEL_LEN`` as the override an
# operator sets. Nothing here feeds ``classify`` or ``select_profile``.


def kv_free_bytes(precision: str, tp: int, host: dict) -> int:
    """Bytes left for the KV cache once the profile's weights, activations
    and per-GPU overhead are in memory, summed over the profile's ``tp``
    GPUs (the cache shards across them with the model, by the same even
    split the estimate uses). Never negative: zero when the profile wants
    more GPUs than the host has, and zero when the weights and the fixed
    terms leave nothing."""
    if not eligible(tp, host):
        return 0
    free_gb = (
        host["gpu_memory_gb"] * tp
        - weights_gb(precision) - ACTIVATIONS_GB - OVERHEAD_GB_PER_GPU * tp
    )
    return max(0, free_gb) * GB


def max_context_tokens(
    precision: str, tp: int, host: dict, kv_dtype: str = "bf16"
) -> int:
    """The longest context one sequence can have in the free memory, in
    whole cache blocks of ``KV_BLOCK_TOKENS`` tokens. Not capped at
    ``MAX_MODEL_LEN``: a figure above it means the full context fits with
    room over, and the model's own limit is a separate fact."""
    blocks = kv_free_bytes(precision, tp, host) // (
        kv_bytes_per_token(kv_dtype) * KV_BLOCK_TOKENS
    )
    return blocks * KV_BLOCK_TOKENS


def concurrent_sequences(
    precision: str, tp: int, host: dict, context_tokens: int,
    kv_dtype: str = "bf16",
) -> int:
    """How many conversations of ``context_tokens`` tokens fit in the free
    memory at once. The length is rounded up to whole blocks first, because
    a sequence holds whole blocks."""
    if context_tokens <= 0:
        raise ValueError("context_tokens must be positive")
    held = -(-context_tokens // KV_BLOCK_TOKENS) * KV_BLOCK_TOKENS
    return kv_free_bytes(precision, tp, host) // kv_bytes(held, 1, kv_dtype)


def select_profile(host: dict, manifest: tuple = MANIFEST) -> tuple[str, int] | None:
    """The first profile in manifest order whose estimate fits the host,
    or ``None`` when no estimate fits. This is the preferred choice; see
    ``fallback_profile`` for what NIM 2.1.6 does when there is none."""
    for precision, tp in manifest:
        if classify(precision, tp, host) == "compatible":
            return (precision, tp)
    return None


def fallback_profile(host: dict, manifest: tuple = MANIFEST) -> tuple[str, int] | None:
    """What is attempted when no estimate fits. NVIDIA's 2.1.6 pages say
    the selector uses "a compatible fallback when none fit", that
    "predicted memory shortfalls ... produce warnings, not startup
    rejections", and that NIM attempts to start the profile "without
    automatically reducing context length"; the backend may then fail
    while loading. Hardware and parallelism constraints still apply, so
    only eligible profiles are candidates. Which candidate is tried is the
    twin's reading: a low-memory profile before one whose weights do not
    fit, then manifest order. ``None`` when a fitting profile exists (no
    fallback is needed) or when nothing is eligible. The trace never takes
    this path and ``run`` does not model a start on it."""
    if select_profile(host, manifest) is not None:
        return None
    candidates = [(p, tp) for p, tp in manifest if eligible(tp, host)]
    for wanted in ("low-memory", "incompatible"):
        for precision, tp in candidates:
            if classify(precision, tp, host) == wanted:
                return (precision, tp)
    return None


def verdicts(host: dict, manifest: tuple = MANIFEST) -> list[ProfileVerdict]:
    """The manifest as the selector saw it on ``host``."""
    chosen = select_profile(host, manifest)
    return [
        ProfileVerdict(
            description=describe(precision, tp),
            precision=precision,
            tensor_parallel=tp,
            weights_gb=weights_gb(precision),
            estimated_gb_per_gpu=estimate_gb(precision, tp) / tp,
            fit=classify(precision, tp, host),
            selected=(precision, tp) == chosen,
            max_context_tokens=max_context_tokens(precision, tp, host),
            concurrent_at_full_context=concurrent_sequences(
                precision, tp, host, MAX_MODEL_LEN
            ),
        )
        for precision, tp in manifest
    ]


# ---- The byte arithmetic ---------------------------------------------------


def profile_files_gb(profile: tuple[str, int]) -> int:
    """Gigabytes of files a profile needs in the cache. The weights; the
    tokenizer and configuration files are too small to move the figure."""
    return weights_gb(profile[0])


def download_needed_gb(profile: tuple[str, int], cache: dict) -> int:
    """What still has to be fetched: the profile's files minus what the
    cache holds for that profile."""
    return profile_files_gb(profile) - cache.get(describe(*profile), 0)


def download_seconds(gb: int) -> float:
    return gb / DOWNLOAD_GB_PER_SECOND


def load_seconds(gb: int) -> float:
    return BACKEND_INIT_SECONDS + gb / LOAD_GB_PER_SECOND


# ---- The request arithmetic ------------------------------------------------


def served_name(profile: tuple[str, int] | None, expose_profile: bool = False) -> str:
    """The model name the endpoint answers to. It belongs to the image. In
    the counterfactual it carries the profile, the way a hand-built engine
    file name carries its precision and GPU count."""
    if expose_profile and profile is not None:
        return f"{SERVED_MODEL_NAME}@{describe(*profile)}"
    return SERVED_MODEL_NAME


def client_request(model: str) -> dict:
    """What the application sends: the same on any host, given the name."""
    return {
        "method": "POST",
        "port": API_PORT,
        "path": CHAT_PATH,
        "model": model,
        "messages": [{"role": "user", "content": "Summarise this incident report."}],
        "max_tokens": 200,
    }


def request_diff(a: dict, b: dict) -> list[str]:
    """Fields that differ between two requests."""
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


# ---- The trace --------------------------------------------------------------

_PROSE: dict[str, dict] = {
    "stopped": dict(
        label="Stopped — one image, an empty cache, nothing running",
        active=["manifest"],
        cost=1,
        description=L(
            novice=(
                "A team wants to run an AI language model on a server of "
                "its own. NVIDIA NIM is a way of packaging such a model: "
                "one container image per model. A container image is a "
                "sealed bundle of software that runs the same way on any "
                "machine with the right base installed. The image has been "
                "copied onto the server, which this twin calls host A, and "
                "nothing is running yet. The surprising part is what the "
                "image does not hold. It does not hold the model's weights, "
                "the many gigabytes of numbers that are the model. It holds "
                "a manifest: a list of the different forms in which this "
                "model can be run, called profiles. Which profile gets "
                "used is not decided yet, and nobody on the team will "
                "decide it. Watch two counters. One counts changes the "
                "team has to make to its application when the hardware "
                "underneath changes. The other counts bytes downloaded "
                "when the container is restarted. Both are meant to stay "
                "at zero."
            ),
            plain=(
                "A NIM image has been pulled onto a server, host A, and "
                "nothing is running. NVIDIA NIM packages a model as a "
                "container image with a standard web interface. The image "
                "does not contain the model's weights. It contains a "
                "manifest listing profiles: the forms this model can be "
                "run in, which differ in numeric precision and in how many "
                "GPUs they spread across. The cache folder on the host, "
                "where weights will be kept, is empty. Two counters to "
                "watch: application code changes, and bytes downloaded on "
                "restart. Both start at zero and the trace tests whether "
                "they stay there."
            ),
            standard=(
                "A model-specific NIM image has been pulled onto host A "
                "and no container is running. The image carries the "
                "serving software and a model manifest, and no weights. "
                "The manifest lists profiles: validated ways of running "
                "this one model, each defined by backend, precision, "
                "tensor parallelism (how many GPUs the model is split "
                "across) and pipeline parallelism. This twin's manifest is "
                "illustrative: a 30-billion-parameter model in four "
                "profiles, bf16 or fp8, on one GPU or two. The cache "
                "directory on the host is empty. The two hero counters, "
                "applicationCodeChanges and bytesDownloadedOnRestart, "
                "read zero, and the rest of the trace is the test of "
                "whether they have to move."
            ),
            technical=(
                "Image pulled on host A, no container. The image holds "
                "nim-serve, the vLLM backend and a model manifest; no "
                "weights. Manifest (illustrative): vllm-bf16-tp1-pp1, "
                "vllm-bf16-tp2-pp1, vllm-fp8-tp1-pp1, vllm-fp8-tp2-pp1 for "
                "a 30B-parameter model. Host cache empty. "
                "applicationCodeChanges 0, bytesDownloadedOnRestart 0."
            ),
            expert=(
                "Image pulled, cache empty. Manifest: four profiles "
                "(bf16/fp8 x tp1/tp2), no weights. Both hero counters 0."
            ),
        ),
    ),
    "proxy": dict(
        label="docker run — the proxy listens before anything is loaded",
        active=["proxy"],
        cost=1,
        description=L(
            novice=(
                "An operator types one command, docker run, to start the "
                "container on host A. The command says three things: use "
                "the GPUs, publish port 8000 so applications can reach the "
                "service, and attach a folder from the server as the "
                "container's cache. That last part matters later. The "
                "first thing to come up inside the container is small: a "
                "proxy, which is the front door. It listens on port 8000 "
                "and can already answer one question, are you alive, with "
                "yes. It answers a second question, are you ready to do "
                "work, with no, because there is no model behind the door "
                "yet. Two seconds have passed in this example."
            ),
            plain=(
                "The operator starts the container with docker run, giving "
                "it the GPUs, publishing port 8000 and mounting a host "
                "folder at the container's cache path. The first process "
                "up is a thin proxy on port 8000. It serves the health "
                "checks: the liveness check already says live, and the "
                "readiness check says not ready, because no model is "
                "loaded. Nothing has been chosen or downloaded."
            ),
            standard=(
                "docker run --gpus=all -v \"$LOCAL_NIM_CACHE:/opt/nim/.cache\" "
                "-p 8000:8000 and the image name. NVIDIA documents the "
                "startup sequence in five stages, and the first is the "
                "proxy: a thin process on the external port (8000 by "
                "default) that serves health probes and will route "
                "requests. /v1/health/live answers; /v1/health/ready does "
                "not return 200 yet. NVIDIA's quickstart says an NGC API "
                "key is needed only for Production Branch models or "
                "releases before 2.0.10, so the command here carries none. "
                "The mount is the part to remember: the cache path inside "
                "the container is a directory on the host. Two seconds on "
                "the illustrative clock."
            ),
            technical=(
                "docker run --gpus=all -v $LOCAL_NIM_CACHE:/opt/nim/.cache "
                "-p 8000:8000 <image>. Stage one of NVIDIA's documented "
                "sequence: the proxy binds NIM_SERVER_PORT (8000). "
                "/v1/health/live up, /v1/health/ready not 200. No backend "
                "process, no profile, cache empty. t = 2 s (illustrative)."
            ),
            expert=(
                "Proxy on :8000, live, not ready. Cache path is a host "
                "mount. Nothing selected."
            ),
        ),
    ),
    "detect": dict(
        label="Detect — the container reads the GPUs it was given",
        active=["selector", "gpu"],
        cost=1,
        description=L(
            novice=(
                "Now the container looks at the machine it has landed on. "
                "It asks how many GPUs it has been given and how much "
                "memory each one has. A GPU is the processor that does the "
                "model's arithmetic, and its memory is where the model has "
                "to fit. On host A the answer is one GPU with 80 gigabytes "
                "of memory. Until this moment the software had no idea "
                "what it would be running on. That is the point of the "
                "design: the image was built once, for every machine, and "
                "it finds out which machine this is only after it starts."
            ),
            plain=(
                "The container detects its hardware: one GPU with 80 GB of "
                "memory on host A. The image was built without knowing "
                "this. Everything that depends on the hardware is decided "
                "from here on, inside the container, at start time."
            ),
            standard=(
                "Stage two begins with detection. NVIDIA's wording is that "
                "NIM detects the available GPU hardware and selects a "
                "model profile that matches. On host A the container sees "
                "one GPU with 80 GB of memory (illustrative). The image "
                "is the same bytes it would be on any other host, so this "
                "is the first moment anything in the system knows which "
                "form of the model will run."
            ),
            technical=(
                "Hardware detection on host A: 1 GPU, 80 GB. Input to "
                "profile selection, with the manifest. NIM_MODEL_PROFILE "
                "is unset, so selection is automatic."
            ),
            expert="Detected 1 x 80 GB. NIM_MODEL_PROFILE unset.",
        ),
    ),
    "select": dict(
        label="Select — the profile is chosen after the GPU is seen",
        active=["manifest", "selector", "gpu"],
        cost=3,
        description=L(
            novice=(
                "The container now picks a profile. It goes down the "
                "manifest and works out, for each profile, how much GPU "
                "memory it would need: the weights, plus working memory "
                "for conversations (called the KV cache), plus some room "
                "for calculation and overhead. The full-precision profile "
                "needs 84 gigabytes on one GPU, and this GPU has 80. Its "
                "weights would fit but its working memory would not, so "
                "it is marked low memory and passed over, because another "
                "profile fits properly. The two "
                "profiles that need two GPUs are ruled out, because there "
                "is only one. The fourth profile stores each number in "
                "half the space, needs 54 gigabytes, and fits. That one "
                "is chosen. No person made this choice and the "
                "application will never be told what it was. The price "
                "of choosing this late is that the weights could not be "
                "packed into the image in advance, because nobody knew "
                "which ones would be wanted. They have to be fetched now."
            ),
            plain=(
                "Selection. For each profile the container estimates GPU "
                "memory: weights plus KV cache (working memory for the "
                "context) plus activations plus overhead. On one 80 GB "
                "GPU: bf16 on one GPU needs 84 GB, so its weights fit and "
                "the full context does not (low memory); both two-GPU "
                "profiles are incompatible with a one-GPU host; fp8 on "
                "one GPU needs 54 GB and is compatible. The container "
                "selects the fp8 single-GPU profile, preferring a profile "
                "that fits to one that would need a shorter context. The "
                "choice decides which files are downloaded and how the "
                "backend is launched. The application is not involved."
            ),
            standard=(
                "The memory-aware selector runs over the manifest. NVIDIA "
                "documents the estimate as weights, KV cache, activations "
                "and overhead, and three outcomes: compatible, low memory "
                "(the estimate fits only with a shorter context length) "
                "and incompatible. "
                "On host A's single 80 GB GPU, with this twin's "
                "illustrative figures: vllm-bf16-tp1-pp1 needs 60 + 20 + "
                "2 + 2 = 84 GB, low memory; both tp2 profiles want two "
                "GPUs, incompatible; vllm-fp8-tp1-pp1 needs 30 + 20 + 2 + "
                "2 = 54 GB, compatible, and it is selected. NVIDIA states "
                "that the selected profile determines which model files "
                "are downloaded and how the backend launches. The 2.1.6 "
                "documentation says the selector prefers profiles "
                "estimated to fit, ranks optimized profiles ahead of "
                "generic ones and prefers non-LoRA profiles; all four "
                "here are generic and non-LoRA, so taking the first "
                "fitting profile in manifest order is this twin's "
                "reading. The estimate is advisory in 2.1.6: had nothing "
                "fitted, NIM would warn and attempt a fallback profile, "
                "where the 2.0.13 pages said such profiles were excluded. "
                "This is the one idea: the container decides what to run "
                "after it sees the GPU."
            ),
            technical=(
                "Memory-aware selection on 1 x 80 GB. Estimates "
                "(illustrative): bf16-tp1 84 GB/GPU, low memory; bf16-tp2 "
                "and fp8-tp2 need 2 GPUs, incompatible; fp8-tp1 54 "
                "GB/GPU, compatible, selected. One of four profiles "
                "compatible. Selection fixes the download set and the "
                "vLLM launch arguments. NVIDIA (2.1.6) documents: prefer "
                "profiles estimated to fit, optimized before generic, "
                "non-LoRA first, warn-and-fall-back when none fit. "
                "First-fitting-in-manifest-order among generic profiles "
                "is the twin's rule."
            ),
            expert=(
                "1 x 80 GB: bf16-tp1 low-mem (84), tp2 profiles "
                "incompatible, fp8-tp1 fits (54). Selected "
                "vllm-fp8-tp1-pp1."
            ),
        ),
    ),
    "download": dict(
        label="Download — 30 GB into the cache, once",
        active=["downloader", "edge", "registry", "cache"],
        cost=6,
        description=L(
            novice=(
                "This is the long wait, and it is the honest cost of the "
                "design. The chosen profile's files are 30 gigabytes, and "
                "they are not on the server. The container reaches out "
                "across the network to NVIDIA's registry, a download "
                "site called NGC, and fetches them. On the fast office "
                "link in this example that takes 240 seconds, four "
                "minutes, out of a start that takes under five in all. "
                "Each file is checked against a fingerprint listed in the "
                "manifest, so a damaged download is caught. The files are "
                "written into the cache, and the cache is the folder on "
                "the server that the operator attached, not a place "
                "inside the container. Only this one profile is fetched. "
                "The 60 gigabytes of the full-precision form stay where "
                "they are."
            ),
            plain=(
                "The download. The selected profile needs 30 GB of files "
                "and the cache is empty, so all 30 GB come from the "
                "registry (NGC) across the network. At 1 Gb/s that is 240 "
                "seconds, most of this start. The files are verified "
                "against checksums in the manifest and written to the "
                "cache, which is a folder on the host mounted into the "
                "container. Only the selected profile is fetched; the "
                "other three are not."
            ),
            standard=(
                "Stage three: download. NVIDIA describes model download "
                "as manifest-driven and happening at container startup, "
                "into NIM_CACHE_PATH (/opt/nim/.cache by default), and "
                "skipped when the model is already cached. Here the cache "
                "is empty, so the selected profile's 30 GB are fetched "
                "from NGC. At an illustrative 1 Gb/s that is 240 seconds "
                "of a 279-second start, which is why this stage holds the "
                "longest dwell in the trace. NIM verifies the downloaded "
                "files against the checksums in the manifest by default. "
                "The ledger for this start: 30 GB needed, 30 downloaded, "
                "0 from cache. The other profiles' files are not fetched; "
                "the bf16 weights would have been 60 GB. Deferring the "
                "choice to start time is what puts this wait on the first "
                "start of every new host."
            ),
            technical=(
                "Download stage. Cache miss: vllm-fp8-tp1-pp1 files 30 "
                "GB, all fetched from ngc:// into /opt/nim/.cache (host "
                "mount), checksums verified against the manifest. 240 s "
                "at 0.125 GB/s (illustrative). Ledger: files 30 = "
                "downloaded 30 + cached 0. cacheGb 30. Unique max "
                "cycleCost."
            ),
            expert=(
                "Cache miss: 30 GB from NGC, checksummed, into the host "
                "mount. 240 of 279 s. The cost of late binding."
            ),
        ),
    ),
    "load": dict(
        label="Load — the backend starts and the weights enter GPU memory",
        active=["cache", "backend", "gpu"],
        cost=3,
        description=L(
            novice=(
                "With the files on disk, the container starts its second "
                "and larger process: the inference backend, the program "
                "that actually runs the model. In this image that "
                "program is vLLM, an open-source engine. It reads "
                "the 30 gigabytes of weights from the cache and copies "
                "them into the GPU's memory, then reserves the working "
                "memory it will need. The backend listens on its own "
                "port, 8001, which is reachable only from inside the "
                "container. Applications never talk to it directly. This "
                "takes 35 seconds in the example. The front door still "
                "says not ready."
            ),
            plain=(
                "The backend launches. In this image that is vLLM, on port "
                "8001, bound to loopback so nothing outside the container "
                "can reach it. It is started with the arguments the "
                "selected profile implies (fp8, one GPU), reads 30 GB "
                "from the cache into GPU memory and reserves its KV "
                "cache. 35 seconds here. The readiness check still does "
                "not pass."
            ),
            standard=(
                "Stage four: the inference backend starts on port 8001, "
                "loopback only, not exposed outside the container. NVIDIA "
                "says its configuration merges profile defaults, "
                "environment variables and passthrough arguments, so the "
                "profile chosen two steps ago is now a set of launch "
                "arguments: fp8 weights, tensor parallel size 1. Each "
                "2.x image carries one engine, vLLM or SGLang (NVIDIA's "
                "phrase is one container, one backend); this twin's image "
                "is a vLLM one. The 30 GB of weights move from the "
                "cache into GPU memory, and the backend reserves the KV "
                "cache it estimated. Illustrative time: 20 s to "
                "initialise plus 30 GB at 2 GB/s, 35 s. The proxy is "
                "live and not ready."
            ),
            technical=(
                "vLLM launched on 127.0.0.1:8001 with profile-derived "
                "arguments (fp8, tensor-parallel-size 1). 30 GB read from "
                "/opt/nim/.cache into GPU memory; KV cache reserved. 35 s "
                "(20 + 30/2, illustrative). /v1/health/ready still not "
                "200."
            ),
            expert=(
                "vLLM on loopback :8001, fp8 tp1, 30 GB into VRAM, 35 s. "
                "Not ready yet."
            ),
        ),
    ),
    "ready": dict(
        label="Ready — the readiness probe answers 200",
        active=["proxy", "backend"],
        cost=1,
        description=L(
            novice=(
                "The front door changes its answer. The proxy asks the "
                "backend whether it is healthy, the backend says yes, and "
                "from now on the question are you ready gets a yes. "
                "Whatever system is in charge of sending traffic, a "
                "person or an orchestrator such as Kubernetes, can now "
                "send it here. From the docker run command to this "
                "moment took 279 seconds in the example, and 240 of them "
                "were the download. Notice what an application needs to "
                "know to use the service: an address, port 8000, and the "
                "model's name. Nothing about GPUs, precision or profiles."
            ),
            plain=(
                "Ready. The proxy checks the backend's health endpoint "
                "and /v1/health/ready on port 8000 now returns 200. An "
                "orchestrator can route traffic to the container. Time "
                "from docker run to ready: 279 seconds, 240 of them "
                "download. The service's public surface is port 8000 and "
                "a model name; the profile does not appear in it."
            ),
            standard=(
                "Stage five: after the model loads, the proxy checks the "
                "backend's /health and /v1/health/ready returns 200 OK "
                "with status ready. The orchestrator can route traffic. "
                "docker run to ready took 2 + 1 + 1 + 240 + 35 = 279 "
                "seconds on the illustrative clock. GET /v1/models on "
                "port 8000 lists the served model name, which belongs to "
                "the image and not to the profile. NVIDIA documents that "
                "the two processes are supervised together: if either "
                "exits unexpectedly the container shuts down so the "
                "orchestrator can reschedule it."
            ),
            technical=(
                "Proxy polls backend /health; /v1/health/ready returns "
                "200 {status: ready}. secondsToReady 279 = 2 + 1 + 1 + "
                "240 + 35. /v1/models reports the served name, "
                "profile-independent. Proxy and backend are supervised "
                "as a pair."
            ),
            expert="Ready 200 at 279 s (240 download). Served name is the image's.",
        ),
    ),
    "request": dict(
        label="First request — a URL and a model name, nothing else",
        active=["client", "proxy", "backend", "gpu"],
        cost=2,
        description=L(
            novice=(
                "The team's application sends its first request. It is a "
                "web request to port 8000, at an address ending in "
                "/v1/chat/completions, carrying the model's name and a "
                "message. That address and that layout were made popular "
                "by OpenAI, and a great many programs already know how "
                "to speak it, which is why NIM copies it. The proxy "
                "passes the request to the backend, the GPU does the "
                "arithmetic, and the answer comes back the same way. "
                "Look at what the request does not contain: it does not "
                "say fp8, it does not say one GPU, it does not name a "
                "profile. The application was written without knowing "
                "any of that, and it works."
            ),
            plain=(
                "The application sends POST /v1/chat/completions to port "
                "8000 with a model name, a list of messages and a token "
                "limit. This is the OpenAI-compatible interface that "
                "existing client libraries already speak. The proxy "
                "routes it to the backend on port 8001, the GPU "
                "generates, and the response returns through the proxy. "
                "The request contains nothing about precision, GPU count "
                "or profile."
            ),
            standard=(
                "The first request: POST /v1/chat/completions on port "
                "8000 with a model name, messages and max_tokens. NIM's "
                "inference endpoints are OpenAI-compatible (chat "
                "completions, completions and responses, with streaming); "
                "the proxy routes to the backend and anything else "
                "returns 404. The request is built from three things the "
                "application holds: a base URL, the served model name "
                "and its own prompt. The profile is not among them. That "
                "is where the first hero counter comes from: "
                "applicationCodeChanges is a diff of this request against "
                "the one sent to a different host later in the trace."
            ),
            technical=(
                "POST :8000/v1/chat/completions {model: served name, "
                "messages, max_tokens}. Proxy routes to vLLM on :8001. "
                "No profile, precision or tensor-parallel field exists in "
                "the request. requestsServed 1. This request is the left "
                "side of the applicationCodeChanges diff."
            ),
            expert=(
                "POST /v1/chat/completions, served name only. One "
                "request served; nothing hardware-specific on the wire."
            ),
        ),
    ),
    "restart": dict(
        label="Restart — the cache is still there, nothing is downloaded",
        active=["proxy", "manifest", "selector", "gpu", "cache", "backend"],
        cost=3,
        description=L(
            novice=(
                "The container is stopped and thrown away, as containers "
                "routinely are, for an update or after a fault. A new one "
                "is started from the same image with the same command. "
                "It goes through the same steps: the front door opens, "
                "the GPU is examined, the profile is chosen, and because "
                "the GPU is the same the choice is the same. Then it "
                "looks in the cache. The cache was never inside the "
                "container. It is a folder on the server, so it outlived "
                "the old container, and the 30 gigabytes are still in "
                "it. Nothing is downloaded: the counter of bytes "
                "downloaded on restart reads zero, and the registry on "
                "the far right of the map stays dark. This start takes "
                "39 seconds where the first took 279. If the operator "
                "had not attached that folder, the cache would have "
                "died with the container and all 30 gigabytes would be "
                "fetched again."
            ),
            plain=(
                "The container is removed and a new one is started from "
                "the same image with the same cache mount. It repeats "
                "the sequence: proxy, detect (one 80 GB GPU), select "
                "(the same fp8 single-GPU profile). The cache already "
                "holds that profile's 30 GB, so the download stage is "
                "skipped. Bytes downloaded on restart: 0. The backend "
                "loads from the cache and the container is ready in 39 "
                "seconds, against 279 the first time. The registry is "
                "not contacted for model files."
            ),
            standard=(
                "The container is removed and run again: same image, "
                "same host, same -v mount. Selection runs again, because "
                "it runs on every start, and returns the same profile "
                "for the same GPU. NVIDIA documents the download stage "
                "as skipped if the model is already cached, and the "
                "quickstart gives that as the reason to mount a host "
                "directory at /opt/nim/.cache. The ledger for this "
                "start: 30 GB needed, 0 downloaded, 30 from cache, so "
                "bytesDownloadedOnRestart is 0, computed as the "
                "profile's files minus the cache's contents. Ready in 2 "
                "+ 1 + 1 + 0 + 35 = 39 seconds. The same mechanism is "
                "NVIDIA's air-gap procedure: fill a cache on a connected "
                "machine with download-to-cache, carry it across, mount "
                "it, and set no API key. The counter is zero because of "
                "the mount, not because of the image: with the cache in "
                "the container's own filesystem the same restart "
                "downloads 30 GB, and the test suite runs that case."
            ),
            technical=(
                "docker rm, docker run, same mount. Detect 1 x 80 GB, "
                "select vllm-fp8-tp1-pp1 again. Cache hit: files 30 = "
                "downloaded 0 + cached 30. bytesDownloadedOnRestart 0 "
                "(files minus cache contents). No registry traffic. "
                "secondsToReady 39 = 2 + 1 + 1 + 0 + 35. Counterfactual "
                "without the volume: 30 GB again. Same mechanism as the "
                "offline-cache air-gap route."
            ),
            expert=(
                "Restart with the mount: same profile, cache hit, 0 "
                "bytes, ready in 39 s vs 279. Without the mount, 30 GB "
                "again."
            ),
        ),
    ),
    "rehost": dict(
        label="Another host — same image, two smaller GPUs, another profile",
        active=["proxy", "manifest", "selector", "gpu", "downloader", "edge", "registry", "cache", "backend"],
        cost=4,
        description=L(
            novice=(
                "Now the hardware changes. The same image, byte for "
                "byte, is started on a different server, host B, which "
                "has two GPUs with 48 gigabytes each. The container "
                "examines them and goes down the same manifest, and "
                "this time the answers are different. Full precision on "
                "one GPU needs 60 gigabytes for the weights alone, and "
                "one of these GPUs holds 48, so that is out. Full "
                "precision split across both GPUs needs 43 gigabytes on "
                "each, and that fits. It is chosen. So the two servers "
                "are running two different forms of the same model, and "
                "nobody chose either. There is a cost here and the "
                "twin does not hide it: host B has its own empty cache, "
                "and a different profile means different files, so 60 "
                "gigabytes are downloaded, which takes eight minutes in "
                "this example. Moving to new hardware costs a download. "
                "It does not cost any rewriting."
            ),
            plain=(
                "The same image is started on host B: two GPUs, 48 GB "
                "each. Selection gives a different result. bf16 on one "
                "GPU is incompatible (60 GB of weights against 48). bf16 "
                "across two GPUs needs 43 GB on each and is compatible, "
                "so it is selected. fp8 on one GPU is low memory here "
                "(54 against 48). Host B's cache is empty and the "
                "profile is a different one, so its 60 GB of files are "
                "downloaded: 480 seconds, and 534 seconds to ready. A "
                "new host pays the first-start download again. Nothing "
                "in the image or the command changed."
            ),
            standard=(
                "The same image is run on host B, which has two 48 GB "
                "GPUs. The selector's verdicts change with the "
                "hardware: vllm-bf16-tp1-pp1 is incompatible (60 GB of "
                "weights on a 48 GB GPU); vllm-bf16-tp2-pp1 needs (60 + "
                "20 + 2 + 4) / 2 = 43 GB per GPU, compatible, and is "
                "selected; vllm-fp8-tp1-pp1 needs 54 GB, low memory; "
                "vllm-fp8-tp2-pp1 would fit at 28 GB per GPU and comes "
                "later in the manifest. Two hosts, one image, two "
                "profiles: fp8 on one GPU there, bf16 across two here. "
                "The cost is stated: this host's cache is empty and the "
                "profile's files are different files, so 60 GB are "
                "downloaded (480 s) and the container is ready in 534 "
                "s. This is a first start on a new host and does not "
                "count as a restart. In NIM 1.x the same step could "
                "pick a TensorRT-LLM engine pre-built for a named GPU; "
                "NVIDIA's 2.x documentation lists that mechanism as "
                "removed. A real 2.x NIM can still carry optimized "
                "profiles listed for a GPU model in NVIDIA's support "
                "matrix, which NVIDIA describes as configurations it "
                "measured on the model and which run on the image's one "
                "engine; this twin's manifest has none, so what varies "
                "here is precision and parallelism."
            ),
            technical=(
                "Same image on host B, 2 x 48 GB. Verdicts: bf16-tp1 "
                "incompatible (60 > 48); bf16-tp2 43 GB/GPU, compatible, "
                "selected; fp8-tp1 54, low memory; fp8-tp2 28, "
                "compatible, later in order. Two of four compatible. "
                "Cache miss on a new host: 60 GB downloaded, 480 s; "
                "secondsToReady 534. Not a restart, so "
                "bytesDownloadedOnRestart stays 0. The 1.x per-GPU "
                "TensorRT-LLM engine selection is removed in 2.0."
            ),
            expert=(
                "2 x 48 GB: bf16-tp2 selected (43 GB/GPU). New host, "
                "cache miss, 60 GB, ready in 534 s. Different profile, "
                "same image."
            ),
        ),
    ),
    "unchanged": dict(
        label="Same request — a different GPU underneath, no code changed",
        active=["client", "proxy", "backend", "gpu"],
        cost=2,
        description=L(
            novice=(
                "The application now sends its request to host B. It is "
                "the same request as before, to the same port and the "
                "same address ending, with the same model name. The "
                "twin compares the two requests field by field and "
                "counts the differences, and the count is zero. The "
                "only thing that changed for the application is which "
                "server it points at, and that is a setting, not code. "
                "Underneath, almost everything is different: two GPUs "
                "and not one, numbers stored at full size and not at "
                "half, twice as many gigabytes on disk. One caution. "
                "The interface is identical and the answers need not "
                "be. A model run at reduced precision can word a reply "
                "slightly differently from the same model at full "
                "precision. What NIM promises to keep the same is how "
                "you ask."
            ),
            plain=(
                "The application sends the same request to host B: POST "
                "/v1/chat/completions on port 8000 with the same model "
                "name and body. A field-by-field comparison with the "
                "request sent to host A finds zero differences, so "
                "application code changes is 0. The profiles underneath "
                "differ (fp8 on one GPU, bf16 on two). What stays the "
                "same is the interface. The generated text can differ "
                "between precisions, and performance differs between "
                "hosts."
            ),
            standard=(
                "The same request goes to host B. applicationCodeChanges "
                "is computed by diffing the request sent to host A "
                "against this one across six fields (method, port, "
                "path, model, messages, max_tokens): zero differ, while "
                "the profiles chosen on the two hosts are different. "
                "Both halves are asserted. The diff is empty because "
                "the served model name belongs to the image; the test "
                "suite also runs a deployment in which the name carries "
                "the profile, as a hand-built engine file name does, "
                "and the count is then one. Two limits on the claim. "
                "The base URL is deployment configuration and does "
                "differ between hosts. And the contract is the API, not "
                "the output: fp8 and bf16 weights can produce different "
                "tokens for the same prompt, and throughput is not the "
                "same on the two hosts. Related twins: "
                "DellPowerEdgeXE9712 names NIM in its software catalog, "
                "DellPrivateCloud makes the same argument about a "
                "swappable hypervisor, DellProMaxPlus compiles a model "
                "for one fixed card ahead of time, and "
                "DellDesksideAgenticAI routes an agent to a local "
                "endpoint of this shape."
            ),
            technical=(
                "Same POST to host B. request_diff over {method, port, "
                "path, model, messages, max_tokens} is empty: "
                "applicationCodeChanges 0, with selected profiles "
                "vllm-fp8-tp1-pp1 and vllm-bf16-tp2-pp1. Counterfactual "
                "(served name carries the profile): 1. Base URL is "
                "config. Output tokens may differ across precisions; "
                "the invariant is the API."
            ),
            expert=(
                "Request diff A vs B: 0 fields, profiles differ. API "
                "invariant; outputs and throughput are not."
            ),
        ),
    ),
}

PHASES = list(_PROSE)


def capacity_note(profile: tuple[str, int], host: dict) -> str:
    """One sentence for the ready step: how many conversations of the
    reference length the selected profile holds at once. It is carried in
    its own field (``context_note``) so the step's description stays the
    text it was before the cache was derived."""
    precision, tp = profile
    name = describe(precision, tp)
    at_ref = concurrent_sequences(precision, tp, host, REFERENCE_CONTEXT_TOKENS)
    at_full = concurrent_sequences(precision, tp, host, MAX_MODEL_LEN)
    free_gb = kv_free_bytes(precision, tp, host) // GB
    ref, full = REFERENCE_CONTEXT_TOKENS, MAX_MODEL_LEN
    return L(
        novice=(
            f"How many conversations can this running model hold at the "
            f"same time? Each conversation needs working memory on the GPU "
            f"for every token (a token is a word or a piece of a word) it "
            f"has read or written. After the weights are loaded, {free_gb} "
            f"gigabytes are left for that. By this twin's arithmetic that "
            f"is room for {at_ref} conversations of {ref:,} tokens each at "
            f"once, or {at_full} at the full length of {full:,} tokens. "
            f"The model's shape used for this sum is illustrative, not a "
            f"named NIM."
        ),
        standard=(
            f"Capacity, by this twin's arithmetic: {name} leaves {free_gb} "
            f"GB for the KV cache on {host['name']}, which holds {at_ref} "
            f"conversations of {ref:,} tokens at once, or {at_full} at the "
            f"full {full:,}-token context. The model shape behind the "
            f"figure is illustrative, not a named NIM."
        ),
        expert=(
            f"KV free {free_gb} GB: {at_ref} sequences at {ref:,} tokens, "
            f"{at_full} at {full:,}. Shape illustrative, not a named NIM."
        ),
    )


def _start(host: dict, cache: dict, expose_profile: bool) -> dict:
    """One container start on ``host`` against its ``cache``. Mutates the
    cache the way a download does and returns what happened."""
    profile = select_profile(host)
    if profile is None:
        raise ValueError(
            f"no profile's estimate fits {host['name']}; NIM 2.1.6 would warn "
            "and attempt a fallback, which this trace does not model"
        )
    files = profile_files_gb(profile)
    need = download_needed_gb(profile, cache)
    cache[describe(*profile)] = cache.get(describe(*profile), 0) + need
    return dict(
        profile=profile,
        files=files,
        downloaded=need,
        from_cache=files - need,
        seconds=(
            PROXY_SECONDS + DETECT_SECONDS + SELECT_SECONDS
            + download_seconds(need) + load_seconds(files)
        ),
        model=served_name(profile, expose_profile),
    )


def run(
    first: dict = HOST_A,
    second: dict = HOST_B,
    persistent_cache: bool = True,
    expose_profile: bool = False,
) -> tuple[list[StartupState], Ledger]:
    """Run the trace. ``persistent_cache=False`` keeps the cache in the
    container's filesystem, so removing the container empties it.
    ``expose_profile=True`` puts the profile in the served model name. Both
    exist so the tests can show the two zeros are computed."""
    caches: dict[str, dict] = {first["name"]: {}, second["name"]: {}}
    downloaded_total = {first["name"]: 0, second["name"]: 0}
    starts: list[StartSummary] = []
    requests: list[dict] = []
    states: list[StartupState] = []

    host = first
    start: dict | None = None
    selected = ""
    seen = False            # the GPUs have been detected on this start
    files = downloaded = from_cache = 0
    in_gpu = 0
    proxy_up = backend_up = ready = False
    served = 0
    on_restart_gb = 0
    code_changes = 0
    to_ready = 0.0
    clock = 0.0
    container_starts = 0

    def record(st: dict, h: dict) -> None:
        starts.append(StartSummary(
            host=h["name"],
            gpus=f"{h['gpu_count']} x {h['gpu_memory_gb']} GB",
            selected_profile=describe(*st["profile"]),
            profile_files_gb=st["files"],
            downloaded_gb=st["downloaded"],
            served_from_cache_gb=st["from_cache"],
            seconds_to_ready=st["seconds"],
            concurrent_at_8k=concurrent_sequences(
                *st["profile"], h, REFERENCE_CONTEXT_TOKENS
            ),
        ))

    for i, phase in enumerate(PHASES):
        prose = _PROSE[phase]
        request_path = request_model = ""
        context_note = ""
        cache = caches[host["name"]]

        if phase == "proxy":
            container_starts += 1
            proxy_up = True
            clock += PROXY_SECONDS
        elif phase == "detect":
            seen = True
            clock += DETECT_SECONDS
        elif phase == "select":
            profile = select_profile(host)
            if profile is None:
                raise ValueError(
                    f"no profile's estimate fits {host['name']}; NIM 2.1.6 would "
                    "warn and attempt a fallback, which this trace does not model"
                )
            selected = describe(*profile)
            files = profile_files_gb(profile)
            clock += SELECT_SECONDS
        elif phase == "download":
            # The first start, taken one stage at a time.
            start = _start(host, cache, expose_profile)
            downloaded, from_cache = start["downloaded"], start["from_cache"]
            downloaded_total[host["name"]] += downloaded
            clock += download_seconds(downloaded)
        elif phase == "load":
            backend_up = True
            in_gpu = files
            clock += load_seconds(files)
        elif phase == "ready":
            ready = True
            to_ready = start["seconds"]
            record(start, host)
            context_note = capacity_note(start["profile"], host)
        elif phase in ("request", "unchanged"):
            req = client_request(start["model"])
            requests.append(req)
            served += 1
            request_path, request_model = req["path"], req["model"]
            clock += REQUEST_SECONDS
            if len(requests) == 2:
                code_changes = len(request_diff(requests[0], requests[1]))
        elif phase in ("restart", "rehost"):
            if phase == "restart":
                if not persistent_cache:
                    cache.clear()  # the cache was inside the container
            else:
                host = second
                cache = caches[host["name"]]
            container_starts += 1
            previous_on_host = sum(1 for s in starts if s.host == host["name"])
            start = _start(host, cache, expose_profile)
            selected = describe(*start["profile"])
            files, downloaded, from_cache = start["files"], start["downloaded"], start["from_cache"]
            downloaded_total[host["name"]] += downloaded
            if previous_on_host > 0:
                on_restart_gb += downloaded
            in_gpu = files
            to_ready = start["seconds"]
            clock += start["seconds"]
            record(start, host)

        shown = verdicts(host) if seen else []
        past_download = PHASES.index(phase) >= PHASES.index("download")
        states.append(
            StartupState(
                step=i,
                phase=phase,
                label=prose["label"],
                description=prose["description"],
                active_regions=prose["active"],
                application_code_changes=code_changes,
                bytes_downloaded_on_restart=on_restart_gb * GB,
                host=host["name"],
                gpu_count=host["gpu_count"] if seen else 0,
                gpu_memory_gb_each=host["gpu_memory_gb"] if seen else 0,
                container_starts=container_starts,
                profiles=[
                    v if selected else v.model_copy(update={"selected": False})
                    for v in shown
                ],
                profiles_in_manifest=len(MANIFEST),
                profiles_compatible=sum(1 for v in shown if v.fit == "compatible"),
                selected_profile=selected,
                profile_files_gb=files,
                downloaded_this_start_gb=downloaded if past_download else 0,
                served_from_cache_gb=from_cache if past_download else 0,
                cache_gb=sum(caches[host["name"]].values()),
                downloaded_total_gb=downloaded_total[host["name"]],
                weights_in_gpu_memory_gb=in_gpu,
                proxy_up=proxy_up,
                backend_up=backend_up,
                live=proxy_up,
                ready=ready,
                requests_served=served,
                request_path=request_path,
                request_model=request_model,
                seconds_to_ready=to_ready,
                clock_seconds=clock,
                cycle_cost=prose["cost"],
                context_note=context_note,
            )
        )

    ledger = Ledger(
        starts=starts,
        request_on_first_host=requests[0],
        request_on_second_host=requests[1],
        fields_compared=len(requests[0]),
        application_code_changes=code_changes,
        profiles_chosen=[s.selected_profile for s in starts],
        bytes_downloaded_on_restart=on_restart_gb * GB,
        bytes_downloaded_on_restart_without_volume=0,
    )
    return states, ledger


def simulate() -> list[StartupState]:
    """The trace as pure data: two hosts, a mounted cache, a served name
    that belongs to the image."""
    return run()[0]


def ledger() -> Ledger:
    """The ledger for the trace, with the no-volume restart alongside."""
    book = run()[1]
    without = run(persistent_cache=False)[1]
    return book.model_copy(
        update={"bytes_downloaded_on_restart_without_volume": without.bytes_downloaded_on_restart}
    )
