"""Worked use cases: what XE9712 racks actually get deployed for.

Each use case is a narrative plus a build sheet whose category/option ids
must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to rack-scale AI. Quantities
are per deployment — note that unlike the single-box twins, a quantity here
is often "racks", because the rack is the unit this product is counted in.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

USE_CASES: list[UseCase] = [
    UseCase(
        id="training",
        title="Foundation-model training",
        summary=(
            "Eight GB200 NVL72 racks joined by InfiniBand into one training "
            "computer: 576 GPUs, PowerScale streaming the corpus and "
            "swallowing checkpoints, Mission Control babysitting a job that "
            "runs for weeks."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: pre-train a large language model — hundreds "
                        "of billions of parameters — on trillions of tokens. The "
                        "job is one enormous synchronized computation: every GPU "
                        "holds a shard of the model, every training step ends with "
                        "all of them exchanging gradients, and the run lasts weeks. "
                        "Two things dominate the design: the model must be sliced "
                        "across GPUs connected by the fastest links available, and "
                        "nothing — not a failed GPU, not a slow switch port — may "
                        "stall the whole fleet."
                    ),
                    novice=(
                        "The job is to train a large language model from scratch. The "
                        "model has hundreds of billions of parameters, the adjustable "
                        "numbers that hold what it learns, and it learns from trillions "
                        "of tokens, which are pieces of text. The whole job is one "
                        "huge calculation in which every part moves in step. Every GPU "
                        "holds a portion of the model. Every round of training ends "
                        "with all the GPUs exchanging gradients, the corrections each "
                        "has worked out. The run lasts for weeks. Two needs shape the "
                        "design. The model has to be split across GPUs joined by the "
                        "fastest connections available. And nothing may hold up the "
                        "whole fleet, whether it is a GPU that fails or one slow port "
                        "on a switch."
                    ),
                    expert=(
                        "Pre-train an LLM of hundreds of billions of parameters on "
                        "trillions of tokens: one synchronized computation, every GPU "
                        "holding a shard and every step ending in a gradient exchange, "
                        "for weeks. The model must be sliced across the fastest links, "
                        "and no failed GPU or slow port may stall the fleet."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why the XE9712 fits: model slicing loves the NVL72 domain. "
                        "The tensor-parallel slices that communicate most "
                        "intensively stay inside a rack's NVLink fabric at 1.8 TB/s "
                        "per GPU, and only the calmer data-parallel traffic crosses "
                        "racks over InfiniBand. Eight racks give 576 Blackwell "
                        "GPUs; Quantum InfiniBand with in-network reduction sums "
                        "gradients inside the switches so the all-reduce that ends "
                        "every step scales with the fleet. PowerScale does double "
                        "duty — streaming the training corpus in and absorbing "
                        "multi-terabyte checkpoints without pausing the run longer "
                        "than necessary."
                    ),
                    novice=(
                        "The XE9712 suits this because of how the model is split up. "
                        "Some portions of the model have to talk to one another "
                        "constantly. Those are kept inside one rack, where NVLink, the "
                        "fast link between GPUs, carries 1.8 terabytes per second for "
                        "each GPU. Only the quieter traffic, between copies of the job "
                        "working on different data, crosses between racks over the "
                        "InfiniBand network. Eight racks give 576 Blackwell GPUs. The "
                        "Quantum InfiniBand switches add up the GPUs' corrections "
                        "(gradients) inside the network itself. So the adding-up that "
                        "ends every round, which engineers call an all-reduce, keeps "
                        "pace as the fleet grows. PowerScale storage does two jobs. It "
                        "sends the training data in, and it takes in saves of the job's "
                        "progress (checkpoints) that are several terabytes each, "
                        "without pausing the run for longer than it must."
                    ),
                    expert=(
                        "Tensor-parallel slices stay inside a rack's NVLink fabric at "
                        "1.8 TB/s per GPU; only data-parallel traffic crosses racks on "
                        "InfiniBand. Eight racks are 576 Blackwell GPUs, and Quantum's "
                        "in-network reduction keeps the per-step all-reduce scaling. "
                        "PowerScale streams the corpus and absorbs multi-terabyte "
                        "checkpoints."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Operations is the hidden half. At this scale something is "
                        "always failing, so Mission Control and the BMC/OpenManage "
                        "plane watch every GPU, link, and cold plate; a sick tray "
                        "is drained, its work is redistributed, and the job resumes "
                        "from the last checkpoint rather than dying. The racks "
                        "arrive factory-integrated under IRSS because a 5,000-cable "
                        "NVLink cartridge is not something anyone wants to build on "
                        "a raised floor."
                    ),
                    novice=(
                        "Keeping it all running is the half of the work nobody sees. "
                        "With this much equipment, something is always failing. So two "
                        "layers of management software, Mission Control and the tray "
                        "controllers (BMCs) under OpenManage, watch every GPU, every "
                        "connection and every cold plate. When a tray shows trouble, "
                        "its work is moved off it and shared out among the others, and "
                        "the job carries on from its last saved point. It does not die. "
                        "The racks arrive already assembled in the factory, under "
                        "Dell's IRSS service, because nobody wants to build a cartridge "
                        "of 5,000 NVLink cables on a data center floor."
                    ),
                    expert=(
                        "Something is always failing at this scale. Mission Control and "
                        "the BMC/OpenManage plane watch every GPU, link and cold "
                        "plate; a sick tray is drained and the job resumes from the "
                        "last checkpoint. The racks arrive factory-integrated under "
                        "IRSS because of the 5,000-cable cartridge."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-gb200", qty=8,
                rationale=(
                    "Eight NVL72 racks = 576 GPUs — enough tensor and data "
                    "parallelism to train a frontier-class model in weeks, "
                    "not quarters."
                ),
            ),
            UseCaseItem(
                category_id="tray", option_id="tray-gb200", qty=144,
                rationale="18 trays per rack × 8 racks; all identical, all interchangeable.",
            ),
            UseCaseItem(
                category_id="nvlink", option_id="nvl-switchtray", qty=72,
                rationale=(
                    "9 switch trays per rack keep the hottest traffic — "
                    "tensor-parallel exchange — on NVLink, off the "
                    "inter-rack network."
                ),
            ),
            UseCaseItem(
                category_id="scaleout", option_id="net-quantum", qty=8,
                rationale=(
                    "InfiniBand with in-network reduction (SHARP) so the "
                    "per-step gradient all-reduce scales across racks."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="stor-powerscale", qty=1,
                rationale=(
                    "One namespace that streams the corpus and takes "
                    "multi-TB checkpoints; checkpoint bandwidth sets how "
                    "much work a failure can destroy."
                ),
            ),
            UseCaseItem(
                category_id="cooling", option_id="cool-rcdu", qty=8,
                rationale="One in-rack CDU per rack; ~120 kW each must leave through water.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-mission", qty=1,
                rationale=(
                    "Weeks-long jobs survive on automated health checks, "
                    "drain-and-replace, and checkpoint/restart."
                ),
            ),
            UseCaseItem(
                category_id="deployment", option_id="dep-irss", qty=8,
                rationale="Racks arrive built, cabled, and burn-tested — bring-up in days.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs in the job", value="576 Blackwell (8 × NVL72)"),
            Stat(label="Scale-up fabric", value="NVLink · 1.8 TB/s per GPU in-rack"),
            Stat(label="Scale-out fabric", value="Quantum InfiniBand + SHARP"),
            Stat(label="Power envelope", value="~1 MW for the compute rows (illustrative)"),
        ],
    ),
    UseCase(
        id="inference",
        title="Real-time trillion-parameter inference",
        summary=(
            "A GB300 NVL72 rack serving a reasoning model as an API: the "
            "whole model lives inside one NVLink domain, NIM microservices "
            "make it an endpoint, and Spectrum-X Ethernet fits the rack "
            "into an ordinary data center."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: serve a very large 'reasoning' model — one "
                        "that thinks in long token chains before answering — to "
                        "thousands of concurrent users with interactive latency. "
                        "Inference at this size has a brutal constraint: if the "
                        "model does not fit in fast memory on one fabric, every "
                        "token pays a tax crossing between servers, and real-time "
                        "service becomes impossible."
                    ),
                    novice=(
                        "The job is to run a very large reasoning model for thousands "
                        "of people at once, and to answer quickly enough to feel like a "
                        "conversation. A reasoning model works through a long chain of "
                        "tokens, or pieces of text, before it gives its answer. "
                        "Running a model this size has a harsh limit. If the whole "
                        "model does not fit in fast memory joined by one set of fast "
                        "links, every token produced has to cross from one server to "
                        "another, and each crossing costs time. Then answering in real "
                        "time is not possible."
                    ),
                    expert=(
                        "Serve a very large reasoning model to thousands of concurrent "
                        "users at interactive latency. If the model does not fit in "
                        "fast memory on one fabric, every token pays a cross-server tax "
                        "and real-time service fails."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why the XE9712 fits: the fused domain is the feature. "
                        "With 72 Blackwell Ultra GPUs pooling roughly 20 TB of "
                        "HBM3e behind a single NVLink fabric, the entire model plus "
                        "its key-value caches lives inside one rack. One fused "
                        "domain is what NVIDIA's '30× real-time trillion-parameter "
                        "inference' claim for GB200 NVL72 (against the same number "
                        "of H100 GPUs) rests on, and for GB300 NVIDIA and Dell claim "
                        "up to 50× the reasoning-inference output of a Hopper-"
                        "based platform; both are vendor figures. GB300 is chosen over GB200 "
                        "precisely because reasoning workloads spend their compute "
                        "at serving time. NIM microservices wrap the domain into "
                        "versioned model endpoints, and Spectrum-X Ethernet — "
                        "rather than InfiniBand — carries user traffic, because "
                        "the enterprise already runs Ethernet everywhere else."
                    ),
                    novice=(
                        "The XE9712 suits this because all of its GPUs are joined into "
                        "one group, and that is exactly what the job needs. The rack's "
                        "72 Blackwell Ultra GPUs share roughly 20 terabytes of HBM3e, "
                        "their fast memory, behind a single set of NVLink connections. "
                        "So the whole model, along with the working notes it keeps "
                        "while answering (its key-value caches), lives inside one rack. "
                        "That single group is the basis of NVIDIA's claim that the "
                        "GB200 version runs trillion-parameter models in real time up "
                        "to 30 times faster than the same number of its older H100 "
                        "GPUs. For the GB300 version, NVIDIA and Dell claim up to 50 "
                        "times the reasoning output of a platform built on Hopper, the "
                        "older GPU generation. Both numbers come from the vendors. "
                        "GB300 is chosen over GB200 because reasoning models do most of "
                        "their computing at the moment they answer. NIM microservices "
                        "are ready-made packages that turn the rack into model services "
                        "with version numbers that programs can call. And the traffic "
                        "from users travels over Spectrum-X Ethernet, not InfiniBand, "
                        "because the company already uses Ethernet everywhere else."
                    ),
                    expert=(
                        "72 Blackwell Ultra GPUs pool roughly 20 TB of HBM3e on one "
                        "NVLink fabric, so the model and its KV caches stay in one "
                        "rack. Vendor figures: NVIDIA's 30× for GB200 NVL72 versus the "
                        "same number of H100s, and up to 50× the reasoning-inference "
                        "output of a Hopper platform for GB300. GB300 is chosen because "
                        "reasoning spends compute at serving time. NIM exposes "
                        "versioned endpoints; user traffic rides Spectrum-X because the "
                        "enterprise already runs Ethernet."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The BlueField DPUs earn their place in serving: they "
                        "terminate TLS, isolate tenants, and stream token "
                        "telemetry, so the Grace CPUs and GPUs do nothing but run "
                        "the model. Capacity grows a rack at a time — each new "
                        "rack is another complete replica of the model."
                    ),
                    novice=(
                        "The BlueField DPUs, network adapters with their own "
                        "processors, prove their worth here. They handle the encryption "
                        "of connections from users (TLS). They keep different "
                        "customers separated. And they send out a stream of "
                        "measurements about the tokens being produced. That leaves the "
                        "Grace processors and the GPUs with nothing to do but run the "
                        "model. To serve more users, the company adds one rack at a "
                        "time. Each new rack is another complete copy of the model."
                    ),
                    expert=(
                        "BlueField DPUs terminate TLS, isolate tenants and stream token "
                        "telemetry, leaving Grace and the GPUs to run the model. "
                        "Capacity grows by the rack, each a full replica."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-gb300", qty=1,
                rationale=(
                    "Blackwell Ultra's extra HBM holds the model and its "
                    "KV-caches in one domain — the whole point of serving "
                    "from an NVL72."
                ),
            ),
            UseCaseItem(
                category_id="gpu", option_id="gpu-b300", qty=72,
                rationale="Inference-heavy refresh: more memory and low-precision throughput per GPU.",
            ),
            UseCaseItem(
                category_id="scaleout", option_id="net-spectrumx", qty=1,
                rationale=(
                    "AI-tuned Ethernet lets the rack join the enterprise "
                    "network without an InfiniBand island."
                ),
            ),
            UseCaseItem(
                category_id="scaleout", option_id="net-bluefield", qty=18,
                rationale=(
                    "DPUs terminate TLS and isolate tenants so hosts spend "
                    "zero cycles on plumbing."
                ),
            ),
            UseCaseItem(
                category_id="software", option_id="sw-nvai", qty=1,
                rationale=(
                    "NIM turns the fused domain into versioned, autoscaled "
                    "model endpoints an app team can consume."
                ),
            ),
            UseCaseItem(
                category_id="cooling", option_id="cool-erdhx", qty=1,
                rationale=(
                    "The rear-door heat exchanger catches the air-cooled "
                    "remainder, so one dense rack drops into an ordinary "
                    "room."
                ),
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-idrac", qty=1,
                rationale="OpenManage folds the rack into the existing PowerEdge fleet view.",
            ),
        ],
        outcomes=[
            Stat(label="Model residency", value="Whole model in one NVLink domain"),
            Stat(label="Vendor claim", value="Up to 50× reasoning-inference output vs Hopper (NVIDIA/Dell)"),
            Stat(label="Serving surface", value="NIM endpoints over Spectrum-X"),
            Stat(label="Growth unit", value="One rack = one more model replica"),
        ],
    ),
    UseCase(
        id="sovereign",
        title="Sovereign AI factory",
        summary=(
            "A national or regulated-industry AI cloud: GB200 racks, "
            "ObjectScale holding the data estate in-country, DPU-enforced "
            "tenant isolation, and Dell delivering the whole thing as a "
            "turnkey factory."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The workload: a government, telecom, or regulated "
                        "enterprise wants frontier-class AI capacity that never "
                        "leaves its jurisdiction — training on national data, "
                        "serving public services, renting spare capacity to local "
                        "industry. The constraints are less about peak FLOPS and "
                        "more about custody: data residency, tenant isolation, "
                        "auditable operations, and independence from any public "
                        "cloud."
                    ),
                    novice=(
                        "The customer is a government, a telephone company or a "
                        "business in a regulated industry. It wants the most capable "
                        "kind of AI computing, and it wants that computing never to "
                        "leave its own country or legal territory. It will train models "
                        "on national data, run public services, and rent spare "
                        "capacity to local industry. The requirements are less about "
                        "raw computing speed and more about who holds and controls "
                        "things. The data must stay in the country. Each customer's "
                        "work must be kept apart from the others. Operations must leave "
                        "records that can be checked. And the whole thing must not "
                        "depend on any public cloud company."
                    ),
                    expert=(
                        "A government, telecom or regulated enterprise wants "
                        "frontier-class capacity that stays in its jurisdiction. The "
                        "constraints are custody more than peak FLOPS: data residency, "
                        "tenant isolation, auditable operations and independence from "
                        "public clouds."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Why the XE9712 fits: sovereignty needs a vendor who can "
                        "deliver the whole factory — compute, fabric, storage, "
                        "power, liquid cooling, and the operating model — inside "
                        "the border, which is precisely what the Dell AI Factory "
                        "program packages. GB200 NVL72 racks provide the capacity; "
                        "ObjectScale keeps the multi-petabyte national data estate "
                        "on S3 inside the facility; BlueField DPUs enforce "
                        "isolation between ministries or tenant companies at the "
                        "network line rate, below the host operating system where "
                        "a compromised tenant cannot reach."
                    ),
                    novice=(
                        "The XE9712 suits this because keeping everything in the "
                        "country takes a supplier who can deliver the entire factory "
                        "inside the border: the computing, the network, the storage, "
                        "the power, the liquid cooling and the way of running it. That "
                        "is what the Dell AI Factory program packages. The GB200 NVL72 "
                        "racks supply the computing. ObjectScale, Dell's object "
                        "storage, keeps the nation's data, many petabytes of it, inside "
                        "the building, reachable over the S3 protocol. BlueField DPUs, "
                        "network adapters with their own processors, keep government "
                        "ministries or customer companies apart. They do this at the "
                        "full speed of the network, and they do it underneath the "
                        "server's operating system, in a place that a customer whose "
                        "system has been broken into cannot reach."
                    ),
                    expert=(
                        "Sovereignty needs the whole factory delivered in-country, "
                        "which the Dell AI Factory program packages. GB200 NVL72 racks "
                        "give capacity, ObjectScale keeps the multi-petabyte estate on "
                        "S3 on site, and BlueField DPUs isolate tenants at line rate "
                        "below the host OS."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Dell's services matter most here: few sovereign operators "
                        "have ever run 120 kW liquid-cooled racks, so facility "
                        "readiness, bring-up, and residencies transfer the skills "
                        "along with the hardware. Mission Control gives the "
                        "operator one pane for fleet health and power steering — "
                        "and the whole estate, being an AI factory rather than a "
                        "cloud region, is inventoried, powered, and audited as "
                        "national infrastructure."
                    ),
                    novice=(
                        "Dell's services count for the most in this case. Few operators "
                        "of this kind have ever run racks that draw 120 kilowatts and "
                        "are cooled by liquid. So Dell's work on preparing the "
                        "building, starting the system up, and placing its specialists "
                        "alongside the customer's team (residencies) hands over the "
                        "skills together with the hardware. Mission Control gives the "
                        "operator one screen for the health of all the racks and for "
                        "directing power. And because the whole installation is an AI "
                        "factory and not a region of someone's cloud, it is counted, "
                        "powered and inspected as a piece of national infrastructure."
                    ),
                    expert=(
                        "Few sovereign operators have run 120 kW liquid-cooled racks, "
                        "so facility readiness, bring-up and residencies transfer the "
                        "skills. Mission Control is the single pane for fleet health "
                        "and power steering, and the estate is inventoried, powered and "
                        "audited as national infrastructure."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-gb200", qty=4,
                rationale=(
                    "A starter sovereign pod: enough for national-language "
                    "model training and public-sector serving, growable "
                    "rack by rack."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="stor-objectscale", qty=1,
                rationale=(
                    "The data estate stays in-country on S3 — the corpus, "
                    "models, and logs never touch a foreign cloud."
                ),
            ),
            UseCaseItem(
                category_id="scaleout", option_id="net-spectrumx", qty=1,
                rationale="Ethernet end to end keeps the national operator's skills relevant.",
            ),
            UseCaseItem(
                category_id="scaleout", option_id="net-bluefield", qty=72,
                rationale=(
                    "Per-tray DPUs are the tenancy boundary — isolation "
                    "enforced below any tenant's OS."
                ),
            ),
            UseCaseItem(
                category_id="software", option_id="sw-aifactory", qty=1,
                rationale=(
                    "Validated designs mean the pod is an audited, "
                    "supportable configuration, not a bespoke science "
                    "project."
                ),
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-mission", qty=1,
                rationale="One operational pane for fleet health, capacity, and power steering.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="dep-services", qty=1,
                rationale=(
                    "Facility readiness and residencies transfer AI-factory "
                    "operating skills to the sovereign operator."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Data custody", value="Corpus, models, logs all in-country"),
            Stat(label="Tenant isolation", value="DPU-enforced, below the host OS"),
            Stat(label="Capacity", value="288 GPUs, growable rack by rack"),
            Stat(label="Operating model", value="Turnkey AI factory + skills transfer"),
        ],
    ),
]
