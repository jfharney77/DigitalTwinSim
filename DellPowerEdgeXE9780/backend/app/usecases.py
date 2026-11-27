"""Use cases for the PowerEdge XE9780 twin: build sheets whose category and
option ids must resolve against the catalog (``tests/test_catalog.py``).
The three are representative deployments written for this twin, not
published customer stories. Counts that come from Dell or NVIDIA are named
as theirs; every sizing and outcome figure is illustrative arithmetic."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="ai-pod-in-an-air-cooled-hall",
        title="An AI pod in a data hall with no liquid loop",
        summary=(
            "Four servers, 32 GPUs, in ordinary 19-inch racks: the case for "
            "the air-cooled chassis."
        ),
        narrative=[
            (
                "An enterprise wants to fine-tune and serve its own models on "
                "its own floor. The data hall has chilled air, 208 V or "
                "higher circuits and standard racks, and no coolant "
                "distribution. Plumbing one in would take longer than the "
                "project is allowed. The XE9780 is built for this situation: "
                "it needs rack space, power and cold air, and nothing else."
            ),
            (
                "The costs are visible in the build sheet. Each server takes "
                "a 10U space and about 13 kW at full load in this twin's "
                "illustrative numbers, so four of them fill one 42U rack and "
                "ask it for about 52 kW, which is more than most air-cooled "
                "halls give a single rack. In practice the four go two to a "
                "rack. Roughly an eighth of the power goes to fans."
            ),
            (
                "Cabling is where the on-board network shows. Each server "
                "has eight fabric cables, and all eight plug into the GPU "
                "tray. Nobody had to choose, order and seat eight network "
                "cards per server, and the four card slots are free for the "
                "storage network."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9780-air", qty=4,
                rationale="No liquid loop in the hall; four air-cooled servers, two per rack.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-b300", qty=4,
                rationale="Four baseboards, 32 Blackwell Ultra GPUs, 8,640 GB of HBM by Dell's per-GPU figure.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="cx8-on-board", qty=4,
                rationale="Eight on-board ports per server, 32 in all, with no cards to fit.",
            ),
            UseCaseItem(
                category_id="card-slots", option_id="storage-nic", qty=4,
                rationale="One card per server reaches the storage network; three slots stay empty.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-3200-titanium", qty=4,
                rationale="Twelve supplies per server on two feeds; one feed carries the load.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs", value="32 in 40U of rack space"),
            Stat(label="Fabric cables", value="32, all into GPU trays"),
            Stat(label="Network cards fitted for GPUs", value="0"),
            Stat(label="Full-load power", value="About 52 kW for four servers (illustrative)"),
        ],
    ),
    UseCase(
        id="training-cluster-on-eight-rails",
        title="A training cluster wired as eight rails",
        summary=(
            "Sixteen servers whose on-board ports connect by position: every "
            "GPU 1 to one leaf switch, every GPU 2 to the next."
        ),
        narrative=[
            (
                "Large training runs split a model across many GPUs and "
                "exchange data among them constantly. Inside one server "
                "that exchange rides NVLink. Between servers it rides the "
                "scale-out fabric, and a common way to wire that fabric is "
                "in rails: the first port of every server goes to one leaf "
                "switch, the second port to another, and so on, so GPUs in "
                "the same position are one switch hop apart."
            ),
            (
                "With the network on the GPU board, the rails follow the "
                "board. Port 1 is GPU 1's SuperNIC on every server, by "
                "construction, because the pairing is fixed on the "
                "baseboard and not decided by which slot a technician put "
                "a card in. Sixteen servers give 128 GPUs and 128 fabric "
                "ports on eight leaf switches."
            ),
            (
                "The same fixedness is the limit. The cluster's fabric "
                "adapter is ConnectX-8 because the baseboard says so. A "
                "site that wanted a different NIC vendor on the GPU fabric "
                "would be choosing a different platform, not a different "
                "card."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9780-air", qty=16,
                rationale="Sixteen servers; at 10U each they spread across eight racks, two per rack.",
            ),
            UseCaseItem(
                category_id="scale-out", option_id="cx8-on-board", qty=16,
                rationale="128 on-board ports, wired as eight rails of sixteen.",
            ),
            UseCaseItem(
                category_id="scale-up", option_id="nvlink-5", qty=16,
                rationale="Sixteen separate NVLink domains of eight; the rails join them.",
            ),
            UseCaseItem(
                category_id="card-slots", option_id="bluefield-3-dpu", qty=16,
                rationale="One DPU per server for the north-south network, per NVIDIA's reference architecture.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e3s-nvme", qty=16,
                rationale="Local scratch for checkpoints, so a restart does not wait on the network.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs", value="128 in 16 NVLink domains of 8"),
            Stat(label="Fabric ports", value="128 on-board, 8 rails"),
            Stat(label="PCIe slots used for GPU networking", value="0 of 64"),
        ],
    ),
    UseCase(
        id="air-now-liquid-later",
        title="Choosing between the XE9780 and the XE9780L",
        summary=(
            "The same baseboard and the same on-board network, in 10U of "
            "air or 3 OU of liquid: a facility decision, not a compute one."
        ),
        narrative=[
            (
                "A research group is buying its first HGX B300 systems and "
                "has to pick a chassis. The compute is identical: eight "
                "Blackwell Ultra GPUs, NVLink between them, eight ConnectX-8 "
                "ports on the board. What differs is how the heat leaves "
                "and what the building must provide."
            ),
            (
                "The air-cooled XE9780 goes into the racks the group has "
                "today. It is 439.5 mm tall and carries its own twelve "
                "power supplies and twenty fans. The liquid-cooled XE9780L "
                "is 140.5 mm tall, takes power from a shared rack shelf, "
                "and needs an Open Rack and a coolant loop. Dell's "
                "announcement says an IR7000 rack can be configured with "
                "up to 256 Blackwell Ultra GPUs; a 42U rack of XE9780s "
                "holds 32 at most by height alone."
            ),
            (
                "The group starts with two air-cooled servers this year and "
                "plans liquid for the next hall. Because the network is "
                "part of the baseboard on both, the fabric design, the "
                "cabling plan and the software are the same either way."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9780-air", qty=2,
                rationale="Runs in today's racks with no facility work.",
            ),
            UseCaseItem(
                category_id="platform", option_id="xe9780l-dlc", qty=1,
                rationale="The follow-on, once a loop and an Open Rack exist; same baseboard.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-b300", qty=3,
                rationale="One baseboard design across both chassis.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="fan-set", qty=2,
                rationale="The air-cooled pair pays roughly an eighth of its power to fans (illustrative).",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac10", qty=3,
                rationale="One management interface across both chassis types.",
            ),
        ],
        outcomes=[
            Stat(label="Height per 8 GPUs", value="439.5 mm in air, 140.5 mm in liquid (Dell)"),
            Stat(label="GPUs per rack", value="32 by height in 42U of air; up to 256 per IR7000 (Dell's release)"),
            Stat(label="Fabric ports per server", value="8 on the baseboard, in both"),
        ],
    ),
]
