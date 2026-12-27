"""Use-case build sheets for the XE9680 twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative, anchored
to the public reporting cited in anatomy.py."""

from __future__ import annotations

from .engine import NIC_GBITS, NVLINK_GBPS_BIDIR
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="hyperscale-training",
        title="A hyperscale training cluster, one identical box at a time",
        summary=(
            L(
                standard=(
                    "The Colossus pattern: thousands of liquid-cooled 8-GPU servers, "
                    "one NIC per GPU, and a fabric that does what NVLink stops doing "
                    "at the chassis wall."
                ),
                novice=(
                    "This is the way xAI's Colossus cluster was built. It uses "
                    "thousands of servers with eight GPUs each, cooled by liquid, "
                    "and gives every GPU its own network card. NVLink, the fast "
                    "link between GPUs, stops at the wall of each server, so a "
                    "separate network, called a fabric, takes over from there."
                ),
                expert=(
                    "The Colossus pattern: thousands of liquid-cooled 8-GPU "
                    "servers, one NIC per GPU, with the fabric taking over where "
                    "NVLink ends at the chassis."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "xAI's Colossus is the public proof of this build: a "
                        "reported 100,000 GPUs built out in 122 days, with 19 days "
                        "from the first rack to the first training run, then a "
                        "doubling to 200,000 — built not from exotic rack-scale "
                        "machines but from 8-GPU HGX servers supplied by Dell and "
                        "Supermicro, 64 GPUs to a liquid-cooled rack, roughly "
                        "1,500 racks. The choice of box is the "
                        "schedule. A factory-integrated NVL72 rack is a single "
                        "delivery with a single commissioning path; a fleet of "
                        "identical servers is thousands of independent rack jobs "
                        "that crews run in parallel, and the machine grows as fast "
                        "as people can bolt and cable."
                    ),
                    novice=(
                        "xAI's Colossus is the best-known public example of this way of "
                        "building. It was reported to have 100,000 GPUs, put in place "
                        "in 122 days, with 19 days between the first rack arriving and "
                        "the first training run, and it was later doubled to 200,000. "
                        "It was not built from unusual machines the size of a whole "
                        "rack. It was built from servers with eight GPUs each, on "
                        "NVIDIA's HGX board, supplied by Dell and Supermicro. There "
                        "were 64 GPUs in each liquid-cooled rack, and roughly 1,500 "
                        "racks. The choice of server is what made the schedule "
                        "possible. A rack-sized machine such as the NVL72 arrives from "
                        "the factory as one delivery and has to be brought into service "
                        "along one path. A fleet of identical servers is thousands of "
                        "separate installation jobs that many crews can do at the same "
                        "time. The cluster grows as fast as people can bolt servers in "
                        "and plug in cables."
                    ),
                    expert=(
                        "Colossus: a reported 100,000 GPUs in 122 days (19 from first "
                        "rack to first training run), then 200,000, from Dell and "
                        "Supermicro 8-GPU HGX servers, 64 GPUs per liquid-cooled rack, "
                        "roughly 1,500 racks. The box sets the schedule: identical "
                        "servers are thousands of parallel rack jobs, where an NVL72 "
                        "rack is one delivery with one commissioning path."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The architecture accepts a trade to get there. Inside each "
                        f"box, NVSwitch fuses eight GPUs into one {NVLINK_GBPS_BIDIR} GB/s domain; "
                        "past the sheet metal, every GPU's traffic rides its own "
                        f"{NIC_GBITS} GbE NIC onto a Spectrum-X Ethernet fabric — 3.2 Tb/s "
                        "of GPU networking per server, about 3.6 Tb/s as reported "
                        "with the host's own link. Model parallelism spanning boxes "
                        "therefore lives at fabric speed, not NVLink speed, and "
                        "the training frameworks are built around exactly that "
                        "hierarchy: tensor-parallel inside the domain, data- and "
                        "pipeline-parallel across it. The fabric twin (SN6000) and "
                        "the cooling twin (IR7000) are the other two thirds of "
                        "this story."
                    ),
                    novice=(
                        "This design gives something up to get that speed of building. "
                        "Inside each server, the NVSwitch chips join eight GPUs into "
                        f"one group that shares memory at {NVLINK_GBPS_BIDIR} gigabytes per second. "
                        "Outside the metal case, each GPU's data travels through its "
                        f"own {NIC_GBITS}-gigabit network card onto an Ethernet network called "
                        "Spectrum-X. That is 3.2 terabits per second of GPU networking "
                        "for each server, or about 3.6 as reported once the host's own "
                        "link is counted. So when a model is spread across several "
                        "servers, the pieces talk at the network's speed and not at "
                        "NVLink's speed. The software used for training is designed "
                        "around exactly this arrangement. The work that needs the "
                        "tightest sharing stays inside one server's group of eight "
                        "(tensor parallelism), and the looser kinds of sharing go "
                        "between servers (data and pipeline parallelism). Two other "
                        "twins tell the rest of the story: SN6000 covers the network "
                        "and IR7000 covers the cooling."
                    ),
                    expert=(
                        f"The trade: NVSwitch gives one {NVLINK_GBPS_BIDIR} GB/s domain of eight; past "
                        f"the chassis each GPU rides its own {NIC_GBITS} GbE NIC onto "
                        "Spectrum-X, 3.2 Tb/s per server (about 3.6 with the host link "
                        "as reported). Cross-box parallelism runs at fabric speed, and "
                        "frameworks follow the hierarchy: tensor-parallel in the "
                        "domain, data- and pipeline-parallel across it. See SN6000 and "
                        "IR7000."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9680l-dlc", qty=12500,
                rationale=(
                    "A liquid-cooled 4U box is what packs 64 GPUs into a "
                    "rack — ~12,500 servers is the 100k-GPU build. "
                    "Illustrative: the Dell model used at Colossus was "
                    "not published, and Dell lists the XE9680L for "
                    "H200 and B200 boards."
                ),
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-h100", qty=12500,
                rationale="The first build was reported as Hopper-generation (H100) HGX baseboards.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="connectx-400", qty=12500,
                rationale=(
                    f"One {NIC_GBITS} GbE NIC per GPU is the reported Colossus "
                    "design (BlueField-3 SuperNICs there) — the cluster "
                    "exists in these ports."
                ),
            ),
            UseCaseItem(
                category_id="rack-integration", option_id="colossus-rack", qty=1500,
                rationale="Eight servers per rack, one loop, one leaf pair.",
            ),
            UseCaseItem(
                category_id="management", option_id="openmanage", qty=1,
                rationale="12,500 iDRACs need to read as one fleet, not 12,500 tabs.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs (reported)", value="100,000 in 122 days, then doubling to 200,000"),
            Stat(label="Per rack", value="64 GPUs · 8 servers · one coolant loop"),
            Stat(label="Network", value=f"8× {NIC_GBITS} GbE = 3.2 Tb/s per server, one port per GPU"),
        ],
    ),
    UseCase(
        id="enterprise-ai",
        title="An enterprise AI pod in an ordinary data hall",
        summary=(
            L(
                standard=(
                    "Four air-cooled boxes in existing racks: fine-tuning and "
                    "serving on the same silicon as the hyperscalers, with nothing "
                    "about the building changed."
                ),
                novice=(
                    "Four of these servers, cooled by air, go into racks the "
                    "company already has. They adapt existing AI models to the "
                    "company's own data (fine-tuning) and answer questions with "
                    "them (serving), on the same kind of chips the largest AI "
                    "companies use. Nothing about the building has to change."
                ),
                expert=(
                    "Four air-cooled boxes in existing racks for fine-tuning and "
                    "serving; no facility changes."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Most XE9680s are not at xAI. The common deployment is a "
                        "handful of air-cooled 6U boxes in a data hall that was "
                        "never designed for AI: standard racks, standard power "
                        "feeds beefed up per-rack, no liquid anywhere. That is the "
                        "6U configuration's whole argument — the fan wall holds "
                        "eight ~700 W GPUs at temperature with air, so adopting "
                        "the same silicon as a frontier lab is a procurement "
                        "decision, not a construction project."
                    ),
                    novice=(
                        "Most of these servers are not at xAI. The usual installation "
                        "is a few air-cooled servers, each six rack units tall, in a "
                        "data hall that was never designed for AI. The racks are "
                        "standard. The power feeds are standard ones, strengthened for "
                        "each rack. There is no liquid cooling anywhere. That is the "
                        "whole case for the six-unit version. Its wall of fans keeps "
                        "eight GPUs of about 700 watts each at a safe temperature using "
                        "only air. So using the same chips as a leading AI lab becomes "
                        "a matter of buying equipment, and not of building anything."
                    ),
                    expert=(
                        "The common deployment: a few air-cooled 6U boxes in a hall not "
                        "built for AI, with standard racks, uprated per-rack feeds and "
                        "no liquid. The fan wall holds eight ~700 W GPUs on air, so "
                        "adoption is procurement, not construction."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Four servers is 32 GPUs and over 4 TB of pooled HBM in "
                        "H200 trim — enough to fine-tune large open-weight models "
                        "on private data and serve them inside the firewall. The "
                        "same one-NIC-per-GPU design carries over at smaller "
                        "scale: the pod's all-to-all traffic crosses two leaf "
                        "switches instead of a hall-sized fabric, and a job that "
                        "outgrows the pod moves to rented capacity without "
                        "changing frameworks, because the hierarchy — NVLink in "
                        "the box, RDMA past it — is identical everywhere."
                    ),
                    novice=(
                        "Four servers hold 32 GPUs. With the H200 board, their fast GPU "
                        "memory adds up to more than 4 terabytes. That is enough to "
                        "adapt large, openly available AI models to a company's private "
                        "data and to run them without anything leaving the company's "
                        "own network. The design of one network card per GPU works the "
                        "same way at this small size. Traffic between the GPUs crosses "
                        "two network switches, where a huge cluster needs a hall full "
                        "of them. If a job grows too big for the four servers, it can "
                        "move to rented machines without any change to the training "
                        "software. The arrangement is the same everywhere: NVLink "
                        "inside a server, and RDMA, where the network card moves the "
                        "data itself, between servers."
                    ),
                    expert=(
                        "Four servers: 32 GPUs, over 4 TB pooled HBM with H200, enough "
                        "to fine-tune and serve large open-weight models inside the "
                        "firewall. One NIC per GPU carries over, across two leaf "
                        "switches. Jobs that outgrow the pod move to rented capacity "
                        "unchanged: NVLink in the box, RDMA past it, everywhere."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9680-air", qty=4,
                rationale="Air-cooled 6U fits the existing hall — no plumbing.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-h200", qty=4,
                rationale=(
                    "Memory decides which models fit: 1.1 TB pooled HBM "
                    "per box for fine-tuning and long-context serving."
                ),
            ),
            UseCaseItem(
                category_id="host", option_id="xeon-5th", qty=4,
                rationale="Faster DDR5 keeps data loading off the critical path.",
            ),
            UseCaseItem(
                category_id="storage", option_id="nvme-front", qty=4,
                rationale="Local NVMe stages private corpora without a SAN hop.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="connectx-400", qty=4,
                rationale="The same per-GPU ports, two leaves instead of a hall.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9", qty=4,
                rationale="Remote hands from day one — the pod has no on-call DC staff.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs", value="32 across four 6U boxes"),
            Stat(label="Pooled HBM", value="~4.5 TB (H200 trim)"),
            Stat(label="Facility work", value="Power upgrade only — no liquid, no rebuild"),
        ],
    ),
    UseCase(
        id="academic-hpc",
        title="A university cluster on InfiniBand",
        summary=(
            L(
                standard=(
                    "The same box, the same one-port-per-GPU design, on the NDR "
                    "InfiniBand fabric academic HPC already runs."
                ),
                novice=(
                    "The same server, with the same design of one network port for "
                    "each GPU, connected to a kind of network called InfiniBand. "
                    "University and research computing centers already run the NDR "
                    "generation of InfiniBand."
                ),
                expert=(
                    "Same box, one port per GPU, on existing NDR InfiniBand."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Many university and national-lab clusters — several of "
                        "TACC's Dell systems among them — standardized on "
                        "InfiniBand years before AI reshaped their workloads, and "
                        "their schedulers, MPI stacks, and operations assume it. "
                        "The XE9680 meets them where they are: the same ConnectX "
                        f"adapters that speak {NIC_GBITS} GbE at Colossus speak NDR "
                        "InfiniBand here, one per GPU, so the machine drops into "
                        "an existing fabric without an architectural argument."
                    ),
                    novice=(
                        "Many clusters at universities and national laboratories, "
                        "including several of the Dell systems at TACC, settled on a "
                        "kind of network called InfiniBand years before AI changed what "
                        "they were used for. Their job-scheduling software, the "
                        "software their programs use to talk between servers (MPI), and "
                        "their daily routines all assume it. This server fits in with "
                        "what they already have. The same ConnectX network cards that "
                        f"carry {NIC_GBITS}-gigabit Ethernet at Colossus carry NDR InfiniBand "
                        "here, still with one card for each GPU. So the machine can be "
                        "added to a network that already exists, and nobody has to "
                        "argue about redesigning it."
                    ),
                    expert=(
                        "Academic and national-lab clusters, several of TACC's Dell "
                        "systems included, standardized on InfiniBand before AI, and "
                        "their schedulers, MPI stacks and operations assume it. The "
                        "same ConnectX adapters run NDR InfiniBand, one per GPU, so the "
                        "box drops into the existing fabric."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The mixed workload is the real design driver. The same "
                        "boxes run CFD on the Xeons overnight, distributed "
                        "training across the fleet for one lab, and single-domain "
                        "inference for another — which rewards a general server "
                        "with a strong host over a training-only appliance. "
                        "Sixteen boxes is 128 GPUs: small next to a hyperscaler, "
                        "transformative next to what most campuses had the year "
                        "before."
                    ),
                    novice=(
                        "What really shapes this choice is the mix of different jobs. "
                        "The same servers run fluid-flow simulations (CFD) on their "
                        "ordinary Xeon processors overnight. They train a model across "
                        "all the servers for one research group. And they answer "
                        "questions from a model, on a single server's group of eight "
                        "GPUs, for another. That mix favours a general-purpose server "
                        "with a strong ordinary computer inside it over a machine that "
                        "can only do training. Sixteen servers hold 128 GPUs. That is "
                        "small beside the largest AI companies. Beside what most "
                        "campuses had a year earlier, it changes what is possible."
                    ),
                    expert=(
                        "Mixed workload drives the design: CFD on the Xeons overnight, "
                        "fleet-wide distributed training, single-domain inference. That "
                        "rewards a general server with a strong host. Sixteen boxes, "
                        "128 GPUs."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9680-air", qty=16,
                rationale="Machine-room air handling exists; liquid retrofit does not.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-h100", qty=16,
                rationale="Procurement-friendly and proven across the existing software stack.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="infiniband-ndr", qty=16,
                rationale="The campus fabric is NDR InfiniBand; the design ports over 1:1.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss-n1", qty=16,
                rationale="Reimaging happens every maintenance window; boot stays mirrored.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-2800", qty=16,
                rationale="~11 kW per box is the machine room's real constraint to plan.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs", value="128 across 16 boxes"),
            Stat(label="Fabric", value="NDR InfiniBand, one port per GPU"),
            Stat(label="Workloads", value="Training, inference, and CPU HPC on one fleet"),
        ],
    ),
]
