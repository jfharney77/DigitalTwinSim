"""The narrated tour of one NVIDIA NIM container — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the map of the application, the container, the
host and the registry, peel it from what an outsider can see to the
container's parts and then to what stays on the host, pin the startup trace
at the moments that carry the story, and narrate each one. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``profile-chosen-at-startup``: the container has seen
one 80 GB GPU and picks, from four profiles, the one that fits. Every claim
the scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; each beat's ``trace_cursor`` is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StackAnatomy`` is unchanged:

    0  what you can see from outside: the application, the proxy, the
       GPUs, the network edge, the registry
    1  the container's parts: the manifest, the selector, the downloader,
       the backend
    2  what stays on the host: the cache
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "profile-chosen-at-startup"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="h100-card-side",
        url="/photos/h100-card-side-1600.webp",
        caption=(
            "An NVIDIA H100 PCIe card, a data-centre GPU with 80 GB of memory. An"
            " example of what a NIM container finds when it inspects its host at "
            "startup; the twin itself names no GPU model."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "h100-card-side": ["gpu"],
}

_OUTSIDE = 0
_PARTS = 1
_KEPT = 2

_LAYER_OF_KIND = {
    "client": _OUTSIDE, "proxy": _OUTSIDE, "gpu": _OUTSIDE,
    "edge": _OUTSIDE, "registry": _OUTSIDE,
    "manifest": _PARTS, "selector": _PARTS, "downloader": _PARTS,
    "backend": _PARTS,
}


def layer_map(anatomy: StackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _KEPT) for r in anatomy.regions}


def build_tour(anatomy: StackAnatomy) -> Tour:
    """The NIM startup tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-image-no-weights",
            title="One image, and no weights in it",
            script=L(
                novice=(
                    "This is a map of one AI model running as a service. "
                    "The product is NVIDIA NIM, and it packages each model "
                    "as a container image, a sealed bundle of software. On "
                    "the left is your application. The thin strip beside "
                    "it is the front door. The large area in the middle is "
                    "the container and the server it runs on, and on the "
                    "right is NVIDIA's download site. Nothing is running "
                    "yet. The image is on the server, and it does not "
                    "contain the model's weights. It contains a list of "
                    "forms the model can take, called profiles. Watch two "
                    "counters on this tour: changes you must make to your "
                    "application, and bytes downloaded when the container "
                    "restarts. Both start at zero."
                ),
                standard=(
                    "One NIM container on its host, before it starts. Left "
                    "to right: the application, the proxy strip on port "
                    "8000, the container and the host under it, the "
                    "network edge and the registry. The image is pulled "
                    "and holds a manifest of profiles and no weights; the "
                    "cache is empty. The counters to watch are "
                    "applicationCodeChanges and bytesDownloadedOnRestart, "
                    "both zero."
                ),
                expert=(
                    "Client, proxy, container, host, registry. Image "
                    "pulled, no weights, cache empty. Both hero counters 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-front-door-opens-first",
            title="The front door opens first",
            script=L(
                novice=(
                    "An operator starts the container with one command. "
                    "The first thing to come up is the front door: a small "
                    "program called a proxy, listening on port 8000. Ask "
                    "it whether it is alive and it says yes. Ask it "
                    "whether it is ready for work and it says no, because "
                    "there is no model behind it yet. Your application "
                    "will only ever talk to this strip. Everything that "
                    "depends on the hardware is on the other side of it."
                ),
                standard=(
                    "docker run, with the GPUs, port 8000 and a host "
                    "directory mounted as the cache. NVIDIA documents the "
                    "proxy as the first of five startup stages: it binds "
                    "port 8000 and serves the health probes. Live answers; "
                    "ready does not return 200. The strip is full height "
                    "on the map because it is the whole of what an "
                    "application can reach."
                ),
                expert="docker run. Proxy binds :8000: live, not ready.",
            ),
            camera=frame("client", "proxy", "manifest"),
            region_ids=["proxy"],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=22_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The same model can be run in several ways, for example with its "
                        "numbers stored in more or fewer bits, or shared between one "
                        "graphics processor or two. This machine has one graphics "
                        "processor with 80 GB of memory. When do you think it is decided "
                        "which way the model will run here?"
                    ),
                    standard=(
                        "The model can be run several ways, differing in precision and in "
                        "how many GPUs it is split across. This host has one 80 GB GPU. "
                        "When is it decided which way runs here?"
                    ),
                    expert=(
                        "One 80 GB GPU: when is the profile fixed?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "When NVIDIA built the package, which was made for one kind of "
                            "graphics processor"
                        ),
                        standard=(
                            "When the image was built: it was compiled for one GPU model"
                        ),
                        expert=(
                            "At image build, per GPU model"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "When the container starts, after it has looked at the graphics "
                            "processor and worked out what will fit"
                        ),
                        standard=(
                            "At startup, after the container detects the GPU and estimates "
                            "what fits"
                        ),
                        expert=(
                            "At startup, after GPU detection"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Each time the application asks for text, because the request "
                            "says how to run the model"
                        ),
                        standard=(
                            "On each request: the application names the precision and GPU "
                            "count it wants"
                        ),
                        expert=(
                            "Per request, from fields the client sends"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The container has found one graphics processor with 80 GB. For "
                        "each way of running the model it estimates the memory needed. "
                        "With this twin's example figures, the 16-bit way on one "
                        "processor needs 84 GB, which is too much, and the two ways that "
                        "use two processors cannot run. The 8-bit way on one processor "
                        "needs 54 GB, so it is chosen. The container decides what to run "
                        "after it sees the graphics processor."
                    ),
                    standard=(
                        "The container has detected one 80 GB GPU, and the selector "
                        "estimates each profile's memory. With this twin's illustrative "
                        "figures, vllm-bf16-tp1-pp1 needs 84 GB (low memory), the two tp2 "
                        "profiles are incompatible, and vllm-fp8-tp1-pp1 needs 54 GB and "
                        "is selected. The container decides what to run after it sees the "
                        "GPU."
                    ),
                    expert=(
                        "One 80 GB GPU detected. bf16-tp1 84 GB (low memory), tp2 "
                        "incompatible, fp8-tp1 54 GB selected. Decided after the GPU is "
                        "seen. Illustrative figures."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The profile is chosen at startup",
            script=L(
                novice=(
                    "This is the idea the whole product rests on. The "
                    "container has just looked at its hardware and found "
                    "one GPU with 80 gigabytes of memory. Now the "
                    "selector, in the middle of this picture, reads the "
                    "manifest above it and the GPU below it. For each "
                    "profile it works out how much GPU memory would be "
                    "needed. Full precision on one GPU needs 84 gigabytes, "
                    "which is four too many, so it is passed over. Two "
                    "profiles want two GPUs and there is one. The last "
                    "stores each number in half the space, needs 54 "
                    "gigabytes, and fits, so it is chosen. No person "
                    "chose it, and the image was built before anyone knew "
                    "what this server would be. The container decides "
                    "what to run after it sees the GPU."
                ),
                standard=(
                    "The signature step. The container has detected one "
                    "80 GB GPU, and the selector sits between the manifest "
                    "above and the GPUs below. NVIDIA documents a "
                    "memory-aware selector: estimate weights, KV cache, "
                    "activations and overhead for each profile, and class "
                    "it compatible, low memory or incompatible. With this "
                    "twin's illustrative figures, vllm-bf16-tp1-pp1 needs "
                    "84 GB (low memory), the two tp2 profiles need a "
                    "second GPU (incompatible), and vllm-fp8-tp1-pp1 needs "
                    "54 GB and is selected. NVIDIA documents that the "
                    "selected profile determines which files are "
                    "downloaded and how the backend launches. NVIDIA "
                    "documents that fitting profiles are preferred and "
                    "that optimized profiles rank ahead of generic ones; "
                    "between two generic profiles that fit, taking the "
                    "first in manifest order is the twin's reading. The "
                    "container decides what to run after it sees the GPU."
                ),
                expert=(
                    "1 x 80 GB. bf16-tp1 84 GB low-mem, tp2 profiles "
                    "incompatible, fp8-tp1 54 GB selected. Bound at "
                    "startup, not at build."
                ),
            ),
            camera=frame("manifest", "selector", "downloader", "gpu", "cache"),
            region_ids=["manifest", "selector", "gpu"],
            layer_reveal=_PARTS,
            trace_cursor=3,
            duration_ms=40_000,
            photo_id="h100-card-side",
        ),
        TourStep(
            id="the-one-long-download",
            title="The honest cost: one long download",
            script=L(
                novice=(
                    "Choosing this late has a price, and here it is. The "
                    "weights for the chosen profile could not be packed "
                    "into the image in advance, because nobody knew which "
                    "profile would be wanted. So the container fetches "
                    "them now: 30 gigabytes from NVIDIA's registry on the "
                    "right, across the network edge, into the cache. That "
                    "takes four minutes in this example, out of a start "
                    "that takes under five. Notice where the cache is "
                    "drawn. It is below the container, on the server, "
                    "because it is one of the server's own folders. That "
                    "detail pays off shortly."
                ),
                standard=(
                    "The longest stage. The cache is empty, so the "
                    "selected profile's 30 GB cross the network edge from "
                    "NGC and are verified against the manifest's "
                    "checksums: 240 of this start's 279 seconds at an "
                    "illustrative 1 Gb/s. Only the selected profile is "
                    "fetched. The cache sits in the host zone, directly "
                    "under the downloader, because it is a host directory "
                    "mounted at /opt/nim/.cache. Every new host pays this "
                    "once per profile; it is what late binding costs."
                ),
                expert=(
                    "Cache miss: 30 GB from NGC, checksummed, into the "
                    "host mount. 240 of 279 s."
                ),
            ),
            camera=frame("downloader", "cache", "edge", "registry"),
            region_ids=["downloader", "edge", "registry", "cache"],
            layer_reveal=_KEPT,
            trace_cursor=4,
            duration_ms=30_000,
            # The fleet case (DCI-264); the panel beside this trace step has
            # the numbers, and tests/test_fleet.py pins them.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Now imagine sixteen servers like this one, all starting at the "
                        "same moment on a site with one 10 gigabit internet connection. "
                        "Why would even the first one to finish take longer than 240 "
                        "seconds to download?"
                    ),
                    standard=(
                        "Sixteen hosts like this one start at once behind a 10 Gb/s "
                        "uplink. Why does even the first download take longer than 240 s?"
                    ),
                    expert="Sixteen cold hosts, 10 Gb/s uplink: why is each pull over 240 s?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="Each server has to fetch a bigger set of files",
                        standard="Each host needs a larger profile",
                        expert="Larger profile per host",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="They all share the site's one connection to the internet",
                        standard="The hosts split the site's uplink between them",
                        expert="Uplink share falls below the host link",
                    )),
                    TourChoice(text=L(
                        novice="The graphics processors slow each other down",
                        standard="The GPUs load the weights more slowly",
                        expert="Slower weight load",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Sixteen servers could take in 16 gigabits a second between them, "
                        "but the connection carries 10. Each gets a sixteenth of it, and "
                        "the download takes 384 seconds. Fetching the files once into a "
                        "storage server on the site and copying them from there takes 264 "
                        "seconds. These speeds are examples."
                    ),
                    standard=(
                        "Sixteen 1 Gb/s links ask for 16 Gb/s and the uplink has 10, so "
                        "each host gets 0.625 Gb/s and 30 GB takes 384 s. One pull into a "
                        "shared cache, then local reads, takes 264 s and sends 30 GB "
                        "across the uplink instead of 480. The rates are illustrative."
                    ),
                    expert=(
                        "10/16 = 0.625 Gb/s each: 384 s, 480 GB egress. Shared cache: "
                        "264 s, 30 GB. Illustrative rates."
                    ),
                ),
            ),
        ),
        TourStep(
            id="loaded-then-ready",
            title="Loaded, then ready",
            script=L(
                novice=(
                    "The container starts the program that actually runs "
                    "the model, called the backend. It copies the weights "
                    "from the cache into the GPU's memory, and when it is "
                    "healthy the front door changes its answer: ready. "
                    "The backend has its own port, 8001, which can only "
                    "be reached from inside the container. From the "
                    "start command to this point took 279 seconds, and "
                    "240 of them were the download."
                ),
                standard=(
                    "The backend, vLLM in this image, starts on loopback "
                    "port 8001 with arguments derived from the profile, "
                    "and reads the weights from the cache into GPU "
                    "memory. The proxy then checks the backend's health "
                    "and /v1/health/ready returns 200. docker run to "
                    "ready: 279 seconds on the illustrative clock. The "
                    "two processes are supervised together; if either "
                    "exits the container stops so an orchestrator can "
                    "reschedule it."
                ),
                expert="vLLM on :8001 loads 30 GB. Ready 200 at 279 s.",
            ),
            camera=frame("proxy", "backend", "gpu", "cache"),
            region_ids=["proxy", "backend"],
            layer_reveal=_KEPT,
            trace_cursor=6,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-request-names-no-hardware",
            title="The request names no hardware",
            script=L(
                novice=(
                    "Your application sends its first request. It goes to "
                    "port 8000, to an address ending in "
                    "/v1/chat/completions, with the model's name and a "
                    "message. That layout was made popular by OpenAI and "
                    "many programs already speak it. The front door "
                    "passes it to the backend and the GPU does the work. "
                    "The request says nothing about precision, GPUs or "
                    "profiles. There is nowhere in it to say such a thing."
                ),
                standard=(
                    "POST /v1/chat/completions on port 8000, with the "
                    "served model name, messages and a token limit: the "
                    "OpenAI-compatible interface. The proxy routes it to "
                    "the backend. The request is built from a base URL, a "
                    "model name and a prompt; the profile is not in it. "
                    "This request is one side of the comparison the last "
                    "beat makes."
                ),
                expert="POST /v1/chat/completions, served name only. Nothing hardware-specific on the wire.",
            ),
            camera=whole_map(anatomy),
            region_ids=["client", "proxy", "backend", "gpu"],
            layer_reveal=_KEPT,
            trace_cursor=7,
            duration_ms=22_000,
        ),
        TourStep(
            id="restart-from-the-cache",
            title="Restarted, and nothing downloaded",
            script=L(
                novice=(
                    "The container is thrown away and a new one is "
                    "started, which happens routinely. It opens the front "
                    "door, looks at the GPU, and picks the same profile, "
                    "because the GPU is the same. Then it looks in the "
                    "cache, and the 30 gigabytes are still there, because "
                    "the cache was the server's folder all along. Nothing "
                    "is downloaded. The registry on the right stays dark, "
                    "and this start takes 39 seconds where the first took "
                    "279. If the operator had not attached that folder, "
                    "the files would have vanished with the old container "
                    "and the four-minute download would happen again."
                ),
                standard=(
                    "The container is removed and run again with the same "
                    "mount. Selection runs again and returns the same "
                    "profile; NVIDIA documents the download stage as "
                    "skipped when the model is already cached. Ledger: 30 "
                    "GB needed, 0 downloaded, 30 from cache, ready in 39 "
                    "seconds. bytesDownloadedOnRestart is 0 and is "
                    "computed from the cache's contents; with the cache "
                    "inside the container's own filesystem the same "
                    "restart fetches 30 GB. NVIDIA's air-gap procedure is "
                    "this mechanism used on purpose: fill a cache on a "
                    "connected machine, carry it across, set no API key."
                ),
                expert="Same mount: cache hit, 0 bytes, ready in 39 s. No mount: 30 GB again.",
            ),
            camera=frame("selector", "downloader", "backend", "gpu", "cache"),
            region_ids=["cache", "backend", "selector"],
            layer_reveal=_KEPT,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="same-request-different-gpus",
            title="A different GPU underneath, the same request",
            script=L(
                novice=(
                    "Last, the same image was started on a different "
                    "server with two smaller GPUs. It chose a different "
                    "profile there, full precision split across both "
                    "GPUs, and it had to download 60 gigabytes, because "
                    "a new server starts with an empty cache. Now your "
                    "application sends the same request to that server. "
                    "The twin compares the two requests field by field "
                    "and finds no difference, so application code "
                    "changes is still zero. Two different forms of the "
                    "model, one way of asking. The answers themselves "
                    "can differ slightly between the two forms; what "
                    "stays the same is how you ask."
                ),
                standard=(
                    "The same image on host B, two 48 GB GPUs, selected "
                    "vllm-bf16-tp2-pp1 at 43 GB per GPU and paid a "
                    "60 GB first-start download. The same request now "
                    "goes to it: a diff of the two requests over six "
                    "fields is empty, so applicationCodeChanges is 0 "
                    "while the two profiles differ. The contract is the "
                    "API, not the output: tokens can differ between fp8 "
                    "and bf16, and throughput differs between hosts. "
                    "Related twins: DellPowerEdgeXE9712, whose catalog "
                    "names NIM; DellPrivateCloud, the same argument one "
                    "layer down; DellProMaxPlus, a model compiled ahead "
                    "of time for one card; DellDesksideAgenticAI, an "
                    "agent routed to a local endpoint; NvidiaTriton, "
                    "NVIDIA's general inference server."
                ),
                expert=(
                    "Host B: bf16-tp2, 60 GB first start. Request diff 0 "
                    "fields, profiles differ. API invariant, outputs not."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["client", "proxy", "gpu"],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="nvidia-nim-tour",
        title="One container that decides what to run after it sees the GPU",
        intro=L(
            novice=(
                "A guided walk through one AI model service starting up, "
                "restarting, and then starting on a different machine, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one NIM container's startup, a "
                "restart from cache, and the same image on different "
                "GPUs. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated NIM startup trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StackAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
