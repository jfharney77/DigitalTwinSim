"""Catalog for the NVIDIA NIM twin — backend data.

Ten categories: what somebody decides when they run a model as a NIM. Each
maps to regions of the map via ``region_ids``; use cases in ``usecases.py``
reference these ids (enforced in tests/test_catalog.py). Product facts are
from the NVIDIA documentation listed in ``anatomy.py``; anything described
as a price or a claim is NVIDIA's. The twin's model, sizes and timings are
illustrative.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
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
                    novice=(
                        "A container is a package that holds a program together with "
                        "everything the program needs to run. NVIDIA describes this "
                        "kind of NIM as a container made for one particular AI model, "
                        "offered for standard models that many people use. It comes "
                        "with a manifest, "
                        + term("manifest", "a list of the tested ways that model can be run")
                        + ", along with weights NVIDIA has chosen and tested settings "
                        "for storing them in fewer bits. The weights are the very large "
                        "files of numbers that are the model itself. They are not "
                        "inside the package. The container downloads them when it "
                        "starts. The name of the package includes the name of the "
                        "model, as in nvcr.io/nim/meta/llama-3.1-8b-instruct from "
                        "NVIDIA's getting-started guide. This is the kind of package "
                        "the twin's trace follows."
                    ),
                    expert=(
                        "A container shipping a model-specific manifest, curated "
                        "weights and validated quantization profiles, for standard, "
                        "widely used models (NVIDIA). Weights download at startup; they "
                        "are not in the image. The image name carries the model. The "
                        "trace's packaging."
                    ),
                ),
            ),
            CatalogOption(
                id="model-free-nim",
                name="Model-free NIM",
                summary="One generic image; the model is named at run time.",
                details=L(
                    standard=(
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
                    novice=(
                        "This is one general-purpose package that is not tied to any "
                        "model. When it is started, a setting called NIM_MODEL_PATH "
                        "tells it where the model is. That can be an address on "
                        "NVIDIA's NGC catalog, on Hugging Face, on Amazon S3, on Google "
                        "Cloud Storage or on ModelScope, or a folder on the machine "
                        "itself. Because the package has no built-in list of ways to "
                        "run this model, NIM writes one as it starts. The entries are "
                        "general ones. They cover the combinations of how the model can "
                        "be split over several graphics processors, and whether it can "
                        "load small add-on files of extra training called LoRA "
                        "adapters. NIM then picks one entry and starts serving. NVIDIA "
                        "suggests this route for models a company has trained itself, "
                        "for models so new that no dedicated package exists yet, or for "
                        "companies that want only one package to pass through their "
                        "approval process. The engine inside the package must be able "
                        "to run the model's design."
                    ),
                    expert=(
                        "Pointed at a model with NIM_MODEL_PATH (NGC, Hugging Face, S3, "
                        "GCS, ModelScope or local). NIM generates a manifest of generic "
                        "profiles across tp, pp and LoRA, selects one and serves. For "
                        "custom models, day-zero support or single-image approval. The "
                        "image's backend must support the architecture."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A profile is "
                        + term("profile", "one tested way of running the model")
                        + ". Left alone, "
                        "the container chooses a profile itself each time it starts. "
                        "NVIDIA's documents say it looks at four things: which graphics "
                        "processors (GPUs) the machine has, how much memory they have "
                        "free, how much memory it estimates each profile needs, and any "
                        "limits on splitting the model over several GPUs. To make the "
                        "estimate it adds up the model's weights, the working memory "
                        "used while text is generated, and some overhead. It prefers "
                        "profiles that it estimates will fit. This is the route the "
                        "trace takes. NVIDIA's page for version 2.1.6 says profiles "
                        "tuned for a particular GPU are ranked ahead of general ones, "
                        "and profiles without LoRA add-ons ahead of those with them. It "
                        "gives no rule for choosing between two general profiles that "
                        "both fit, so this twin takes whichever is listed first. In "
                        "2.1.6 the estimate is only advice. If nothing fits, NIM prints "
                        "a warning and tries a fallback profile anyway, and it does not "
                        "shorten the amount of text the model can handle to make room. "
                        "The page for the earlier version 2.0.13 said that profiles "
                        "which did not fit were left out."
                    ),
                    expert=(
                        "Inputs: GPU device, available memory, estimated need, "
                        "parallelism constraints. The memory-aware selector estimates "
                        "weights, KV cache, activations and overhead and prefers fits. "
                        "2.1.6 ranks optimized over generic and non-LoRA over LoRA, "
                        "with no rule between two fitting generic profiles (the twin "
                        "takes manifest order). The estimate is advisory: no fit means "
                        "a warning and a fallback, context unshortened. 2.0.13 excluded "
                        "non-fitting profiles."
                    ),
                ),
            ),
            CatalogOption(
                id="pinned-profile",
                name="Pinned (NIM_MODEL_PROFILE set)",
                summary="An operator names a profile by its 64-character ID or its description.",
                details=L(
                    standard=(
                        "Set to an ID, or to a description such as the ones "
                        "list-model-profiles prints; NVIDIA advises checking "
                        "the ID again when the image version changes. It is "
                        "what an air-gapped start from an offline cache "
                        "uses. The 2.1.6 release notes list a known issue in "
                        "which an explicit profile for one model bypasses the "
                        "GPU compatibility check, which is a reminder that "
                        "pinning moves the responsibility to the operator."
                    ),
                    novice=(
                        "The person running the container can choose the profile, the "
                        "way of running the model, themselves. They do it with a "
                        "setting called NIM_MODEL_PROFILE. Its value is either the "
                        "profile's ID, which is 64 characters long, or its description, "
                        "as printed by the list-model-profiles command. NVIDIA advises "
                        "checking the ID again whenever the version of the package "
                        "changes. A site with no network connection, starting from a "
                        "store of files prepared somewhere else, has to work this way. "
                        "The notes for version 2.1.6 list a known fault: for one model, "
                        "naming a profile directly skips the check that the profile "
                        "suits the graphics processors. That is a reminder that "
                        "choosing by hand makes the person, and no longer the "
                        "container, responsible for the choice being right."
                    ),
                    expert=(
                        "NIM_MODEL_PROFILE set to an ID or a list-model-profiles "
                        "description; recheck the ID on image upgrades. Used by "
                        "air-gapped starts from an offline cache. A 2.1.6 known issue "
                        "has an explicit profile bypassing the GPU compatibility check "
                        "for one model: pinning moves responsibility to the operator."
                    ),
                ),
            ),
            CatalogOption(
                id="list-profiles",
                name="Inspect first (list-model-profiles)",
                summary="Run the image once to print which profiles fit this machine.",
                details=L(
                    standard=(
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
                    novice=(
                        "Before starting the service, the package can be run once with "
                        "the command list-model-profiles. It prints every profile, "
                        "every tested way of running the model, with its ID, a "
                        "description and a note about memory. The profiles are sorted "
                        "into three groups: those that suit this machine and can run, "
                        "those that suit it but are short of memory, and those that do "
                        "not suit it. For a profile that is short of memory, the list "
                        "suggests a smaller limit on how much text the model handles at "
                        "once. NVIDIA's notes for version 2.1.6 say that the IDs of the "
                        "tuned profiles changed for many models. So after moving to a "
                        "new version of the package, the list should be printed again."
                    ),
                    expert=(
                        "docker run --rm --gpus=all <image> list-model-profiles prints "
                        "ID, description and memory note per profile, grouped runnable, "
                        "low memory and incompatible, with a reduced max model length "
                        "suggested for low-memory ones. Optimized profile IDs changed "
                        "in 2.1.6; relist after upgrades."
                    ),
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
                details=L(
                    standard=(
                        "NVIDIA's 2.1.6 documentation lists bf16, fp8, mxfp4 "
                        "and nvfp4. Fewer bits means smaller files and less "
                        "GPU memory. In the twin a 30-billion-parameter "
                        "model is 60 GB in bf16 and 30 GB in fp8, which is "
                        "arithmetic on bytes per parameter and not a figure "
                        "for any real NIM."
                    ),
                    novice=(
                        "An AI model is a huge set of numbers called weights. Precision "
                        "is the number of bits used to store each one. NVIDIA's "
                        "documents for version 2.1.6 list four choices: bf16, fp8, "
                        "mxfp4 and nvfp4. Fewer bits means smaller files and less memory needed "
                        "on the graphics processor. In this twin, a model with 30 "
                        "billion weights takes 60 GB in bf16 and 30 GB in fp8. That is "
                        "simple arithmetic: two bytes for each weight in bf16, and one "
                        "in fp8. It "
                        "is not a measurement of any real NIM."
                    ),
                    expert=(
                        "bf16, fp8, mxfp4 and nvfp4 in 2.1.6. Fewer bits, smaller "
                        "files, less GPU memory. The twin's 30B model is 60 GB in bf16 "
                        "and 30 GB in fp8: bytes-per-parameter arithmetic, not a real "
                        "NIM figure."
                    ),
                ),
            ),
            CatalogOption(
                id="tensor-parallelism",
                name="Tensor parallelism",
                summary="How many GPUs one copy of the model is split across.",
                details=L(
                    standard=(
                        "Written tp1, tp2 and so on in a profile's "
                        "description. A model too large for one GPU can be "
                        "split across several in the same server. In the "
                        "trace, host B's two 48 GB GPUs hold a bf16 model "
                        "that neither could hold alone. The even split of "
                        "the memory estimate across GPUs is the twin's "
                        "simplification."
                    ),
                    novice=(
                        "Tensor parallelism means "
                        + term(
                            "tensor parallelism",
                            "splitting one copy of a model across several graphics "
                            "processors (GPUs) in the same server",
                        )
                        + ", so that "
                        "they share the work. In a profile's description it is written "
                        "tp1 for one GPU, tp2 for two, and so on. It lets a server run "
                        "a model that is too big for any single one of its GPUs. In the "
                        "trace, host B has two GPUs with 48 GB of memory each. Together "
                        "they hold a model in bf16 precision that neither could hold "
                        "alone. The twin assumes the memory needed is divided equally "
                        "between the GPUs. That is a simplification."
                    ),
                    expert=(
                        "tp1, tp2 and so on in the profile description: one model copy "
                        "split across GPUs in a server. Host B's two 48 GB GPUs hold a "
                        "bf16 model neither holds alone. The even memory split is the "
                        "twin's simplification."
                    ),
                ),
            ),
            CatalogOption(
                id="lora",
                name="LoRA support",
                summary="Whether the profile can load fine-tuning adapters.",
                details=L(
                    standard=(
                        "Profiles carry a LoRA tag. NVIDIA documents that "
                        "the selector prefers non-LoRA profiles unless LoRA "
                        "is enabled, and that in 2.0 adapters must be in "
                        "Hugging Face PEFT format."
                    ),
                    novice=(
                        "LoRA is a way of adjusting a model for a particular job "
                        "without changing the whole model. The adjustment is kept in a "
                        "small add-on file called an adapter. Each profile is marked to "
                        "say whether it can load adapters. NVIDIA's documents say that "
                        "the container prefers profiles without LoRA unless LoRA has "
                        "been switched on. They also say that in version 2.0 the "
                        "adapters must be in a file format called Hugging Face PEFT."
                    ),
                    expert=(
                        "Profiles carry a LoRA tag. The selector prefers non-LoRA "
                        "unless LoRA is enabled; in 2.0 adapters must be Hugging Face "
                        "PEFT format."
                    ),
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
                details=L(
                    standard=(
                        "Addressed as ngc://. Files are verified against the "
                        "checksums in the manifest. NVIDIA states that it "
                        "signs models published to NGC with the OpenSSF "
                        "Model Signing standard; verifying that signature is "
                        "a manual step, separate from the checksum check."
                    ),
                    novice=(
                        "NGC is NVIDIA's own online catalog, and it is where a NIM made "
                        "for one model normally gets its files. Addresses there begin "
                        "with ngc://. Each file that is downloaded is checked against a "
                        "checksum in the manifest. A checksum is "
                        + term("checksum", "a short fingerprint that changes if the file changes")
                        + ", so a damaged or altered file "
                        "is caught. NVIDIA also states that it signs the models it "
                        "publishes on NGC, using a standard called OpenSSF Model "
                        "Signing. A signature proves who published the file. Checking "
                        "that signature is a separate step that a person has to carry "
                        "out. NIM does not do it as part of the checksum check."
                    ),
                    expert=(
                        "ngc:// addresses. Files are verified against manifest "
                        "checksums. NVIDIA signs NGC models with OpenSSF Model Signing; "
                        "verifying the signature is a separate manual step."
                    ),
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
                details=L(
                    standard=(
                        "The quickstart's -v \"$LOCAL_NIM_CACHE:/opt/nim/.cache\" "
                        "and, on Kubernetes, a persistent volume claim. The "
                        "trace's restart finds 30 GB here and downloads "
                        "nothing."
                    ),
                    novice=(
                        "The cache is the folder where the downloaded model files are "
                        "kept. Mounting means connecting a folder on the host machine "
                        "to a path inside the container, so that the files stay on the "
                        "host when the container is removed. NVIDIA's getting-started "
                        "guide does this with the option -v "
                        "\"$LOCAL_NIM_CACHE:/opt/nim/.cache\". On Kubernetes, a system "
                        "that runs containers across many servers, the same job is done "
                        "by a request for lasting storage called a persistent volume "
                        "claim. In the trace, the container that is restarted finds 30 "
                        "GB already in this folder and downloads nothing."
                    ),
                    expert=(
                        "The quickstart's -v \"$LOCAL_NIM_CACHE:/opt/nim/.cache\", or a "
                        "PVC on Kubernetes. The trace's restart finds 30 GB here and "
                        "downloads nothing."
                    ),
                ),
            ),
            CatalogOption(
                id="ephemeral-cache",
                name="No mount",
                summary="The cache lives in the container's own filesystem and dies with it.",
                details=L(
                    standard=(
                        "Nothing stops a container from running this way. "
                        "Every replacement container downloads the profile "
                        "again. The test suite runs the trace like this to "
                        "show that the zero on the restart counter comes "
                        "from the mount."
                    ),
                    novice=(
                        "A container can be run without connecting any folder from the "
                        "host for its downloaded files. Nothing prevents it. The files "
                        "are then kept inside the container, and they are deleted when "
                        "the container is removed. Every new container that replaces it "
                        "has to download the model all over again. The twin's tests run "
                        "the trace this way on purpose. They show that the zero on the "
                        "restart counter is there because of the connected folder and "
                        "for no other reason."
                    ),
                    expert=(
                        "Allowed, but every replacement container downloads the profile "
                        "again. The test suite runs the trace this way to show the "
                        "restart counter's zero comes from the mount."
                    ),
                ),
            ),
            CatalogOption(
                id="offline-cache",
                name="Offline cache (air gap)",
                summary="Fill a cache on a connected machine, carry it across, mount it.",
                details=L(
                    standard=(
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
                    novice=(
                        "An air-gapped site is one that is deliberately cut off from "
                        "outside networks. NVIDIA's procedure for such a site starts on "
                        "a different machine that does have a connection. There the "
                        "package is run with the command download-to-cache, giving the "
                        "ID of the profile wanted, or the option --all to fetch every "
                        "profile. The folder of downloaded files is then copied to the "
                        "cut-off machine and connected at the path /opt/nim/.cache, and "
                        "the setting NIM_MODEL_PROFILE names the profile to use. "
                        "NVIDIA's instruction for this stage is not to set the access "
                        "keys NGC_API_KEY or HF_TOKEN. One thing must be right. The "
                        "profile has to be chosen to suit the graphics processors in "
                        "the cut-off machine, not the ones in the connected machine."
                    ),
                    expert=(
                        "On a connected machine run download-to-cache -p <profile> (or "
                        "--all), copy the cache, mount it at /opt/nim/.cache on the "
                        "isolated host and set NIM_MODEL_PROFILE; set no NGC_API_KEY or "
                        "HF_TOKEN there. Choose the profile for the isolated machine's "
                        "GPUs."
                    ),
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
                details=L(
                    standard=(
                        "NVIDIA's 2.1.6 overview says NIM builds on the vLLM "
                        "and SGLang engines and that each image includes one "
                        "of them. The 2.1.6 notes record an update from vLLM "
                        "0.31.0 to 0.32.0. "
                        "Engine settings are passed as vLLM arguments to "
                        "nim-serve, and metrics are those vLLM exposes."
                    ),
                    novice=(
                        "The engine is the program inside the container that actually "
                        "runs the model. vLLM is one such engine, and it is open "
                        "source. NVIDIA's overview of version 2.1.6 says NIM is built "
                        "on two engines, vLLM and SGLang, and that each package "
                        "contains one of them. The notes for 2.1.6 record that vLLM "
                        "itself was updated from version 0.31.0 to 0.32.0. Settings for "
                        "the engine are passed to NIM's start command, nim-serve, in "
                        "vLLM's own form. The measurements the container reports about "
                        "itself are the ones vLLM provides."
                    ),
                    expert=(
                        "NIM builds on vLLM and SGLang, one per image (2.1.6 overview); "
                        "2.1.6 moves vLLM from 0.31.0 to 0.32.0. Engine settings are "
                        "vLLM arguments to nim-serve; metrics are vLLM's."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The earlier 1.x versions of NIM worked differently. One "
                        "package held several engines. It came with profiles tuned for "
                        "particular graphics processors (GPUs), and some of those were "
                        "TensorRT-LLM engines, versions of the model built in advance "
                        "for one type of GPU. When it chose, it preferred TensorRT-LLM "
                        "first, then vLLM, then SGLang. NVIDIA's documents for 2.x list "
                        "that way of choosing as removed, and the 1.x documents as "
                        "archived. Any description of NIM that talks about a "
                        "ready-built engine for each GPU model is describing 1.x. What "
                        "2.x keeps is the optimized profile. That is a set of settings "
                        "listed for one GPU model in NVIDIA's table of supported "
                        "hardware, with a stated aim for the tuning, and it is run by "
                        "the single engine in the package."
                    ),
                    expert=(
                        "1.x shipped GPU-tagged optimized profiles, some pre-compiled "
                        "TensorRT-LLM engines, preferring tensorrt_llm over vllm over "
                        "sglang. 2.x lists that selector as removed and 1.x docs as "
                        "archived. 2.x keeps the optimized profile: a per-GPU-model "
                        "configuration with a tuning objective, run by the image's one "
                        "engine."
                    ),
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
                details=L(
                    standard=(
                        "Existing OpenAI client libraries work by changing "
                        "the base URL and the model name. /v1/models lists "
                        "the served name. NVIDIA's migration guide notes "
                        "that 2.0 removed the nvext request object used in "
                        "1.x, so the interface did change once, between "
                        "major versions."
                    ),
                    novice=(
                        "An application talks to the container by sending requests to "
                        "web addresses on it. NIM accepts requests in the same form "
                        "that OpenAI's services use, at the addresses "
                        "/v1/chat/completions, /v1/completions and /v1/responses, and "
                        "it can send its answer back piece by piece as the text is "
                        "written. So programs already written with OpenAI's code "
                        "libraries work with NIM. Only two things need changing: the "
                        "address they send to, and the name of the model. The address "
                        "/v1/models lists the name the model is served under. NVIDIA's "
                        "guide to moving between versions notes that 2.0 removed an "
                        "extra part of the request, called nvext, that 1.x used. So the "
                        "form of the request did change once, between major versions."
                    ),
                    expert=(
                        "/v1/chat/completions, /v1/completions and /v1/responses with "
                        "streaming; OpenAI clients work with a new base URL and model "
                        "name. /v1/models lists the served name. 2.0 removed 1.x's "
                        "nvext request object, the one interface change, between major "
                        "versions."
                    ),
                ),
            ),
            CatalogOption(
                id="health-probes",
                name="Health probes",
                summary="/v1/health/live and /v1/health/ready.",
                details=L(
                    standard=(
                        "Live answers as soon as the proxy is up. Ready "
                        "returns 200 only after the backend has loaded the "
                        "model. NIM_HEALTH_PORT moves both to a dedicated "
                        "port. A readiness probe is what keeps traffic away "
                        "during the first start's download."
                    ),
                    novice=(
                        "The container offers two addresses that other software can ask "
                        "to find out how it is doing. The first, /v1/health/live, "
                        "answers as soon as the container's front door, the proxy, is "
                        "running. The second, /v1/health/ready, gives the success code "
                        "200 only after the engine has finished loading the model. A "
                        "setting called NIM_HEALTH_PORT moves both to a network port of "
                        "their own. The system that sends requests to the container "
                        "checks the second address. That is what keeps requests away "
                        "while the model is still being downloaded on a first start."
                    ),
                    expert=(
                        "Live answers once the proxy is up; ready returns 200 only "
                        "after the backend has loaded the model. NIM_HEALTH_PORT moves "
                        "both. The readiness probe keeps traffic away during a first "
                        "start's download."
                    ),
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
                details=L(
                    standard=(
                        "Host B in the trace: two 48 GB GPUs, on which "
                        "vllm-bf16-tp2-pp1 is selected at 43 GB per GPU. An "
                        "eight-GPU server such as the one in "
                        "DellPowerEdgeXE9680 is the same case with more to "
                        "split across."
                    ),
                    novice=(
                        "This is host B in the trace. It has two graphics processors "
                        "(GPUs) with 48 GB of memory each. On it the container chooses "
                        "the profile called vllm-bf16-tp2-pp1. That name means the vLLM "
                        "engine, weights stored in 16 bits, and the model split across "
                        "two GPUs. Each GPU ends up holding 43 GB. A server with eight "
                        "GPUs, such as the one in the DellPowerEdgeXE9680 twin, is the "
                        "same situation with more GPUs to share the model between."
                    ),
                    expert=(
                        "Host B: two 48 GB GPUs, vllm-bf16-tp2-pp1 selected at 43 GB "
                        "per GPU. An eight-GPU server such as DellPowerEdgeXE9680's is "
                        "the same case with more to split across."
                    ),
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
