"""Use-case build sheets for the PowerRack twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three are representative: no customer
deployment of PowerRack had been named in the sources this twin read.
Quantities and outcomes are illustrative."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="inference-pod",
        title="An inference pod added to a running data hall",
        summary=(
            "Representative: a company adds GPU capacity for inference "
            "without an integration crew or a long outage window."
        ),
        narrative=[
            (
                "A company running its own AI services needs more "
                "capacity for inference, the serving of trained models. "
                "It has a data hall with power and facility water to "
                "spare and no team that builds liquid-cooled racks for a "
                "living. Coverage of the announcement describes the "
                "networking rack as aimed at east-west traffic, the "
                "traffic between servers, for inference workloads, so "
                "the pod is compute racks plus one networking rack."
            ),
            (
                "What the company buys is a change in what its own "
                "people do. Their work is the three services: feeds, "
                "water and trunks brought to each position before the "
                "racks arrive. The risk they shed is the cabling inside "
                "the racks, where a swapped pair of cables can degrade a "
                "fabric for weeks before anyone finds it. The price is "
                "less freedom: the rack arrives as Dell built it, and "
                "changing its insides later is service work on a tested "
                "unit."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack-kind", option_id="pr-compute", qty=4,
                rationale="Illustrative pod size.",
            ),
            UseCaseItem(
                category_id="rack-kind", option_id="pr-networking", qty=1,
                rationale="One rack of eight switches joins the compute racks; Dell said September 2026.",
            ),
            UseCaseItem(
                category_id="switching", option_id="sn6600", qty=8,
                rationale="Eight per networking rack (Dell, via DCD).",
            ),
            UseCaseItem(
                category_id="cooling", option_id="cdu-c7000", qty=5,
                rationale="One in-rack coolant plant per liquid-cooled rack in this drawing; not a published ratio.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="dell-services", qty=1,
                rationale="The six-and-a-half-hour claim assumes Dell's deployment.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative; no named customer"),
            Stat(label="In-rack connections made on site", value="0 in this model"),
            Stat(label="Site landings per liquid-cooled rack", value="3: power, coolant, uplinks"),
        ],
    ),
    UseCase(
        id="compute-first",
        title="Buying what exists now, a rack at a time",
        summary=(
            "Representative: compute racks in mid-2026, the networking "
            "rack when it ships, storage after that."
        ),
        narrative=[
            (
                "Dell announced the three racks with three dates: "
                "compute available at announcement, networking in "
                "September 2026, storage in the second half of 2026, "
                "and block storage on the storage rack in the first "
                "half of 2027. A buyer in mid-2026 therefore cannot "
                "order the picture this twin draws. They order compute "
                "racks and connect them to the network they already "
                "have."
            ),
            (
                "The boundary is what makes that workable. Because "
                "every rack meets the site only at its docks, a compute "
                "rack does not care whether its uplink dock is trunked "
                "to a PowerRack for networking or to an existing "
                "fabric. When the networking rack arrives it is another "
                "three landings. Nothing inside the compute racks is "
                "touched."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack-kind", option_id="pr-compute", qty=2,
                rationale="Available at announcement (DCD).",
            ),
            UseCaseItem(
                category_id="compute-payload", option_id="payload-rack-scale", qty=2,
                rationale="Illustrative choice of payload.",
            ),
            UseCaseItem(
                category_id="rack-controller", option_id="irc", qty=2,
                rationale="One per rack.",
            ),
            UseCaseItem(
                category_id="site-services", option_id="svc-network", qty=2,
                rationale="Trunks to the existing fabric until a networking rack arrives.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative; follows Dell's stated availability"),
            Stat(label="Racks touched when the next one arrives", value="0"),
        ],
    ),
    UseCase(
        id="data-platform",
        title="Ten petabytes beside the GPUs",
        summary=(
            "Representative: a storage rack added so the compute racks "
            "stop waiting for data."
        ),
        narrative=[
            (
                "A training cluster is only as fast as the data reaching "
                "it; this repo's PhysicsAIFactory twin counts the GPUs "
                "left idle when storage falls short. Dell positions "
                "PowerRack for Exascale storage at environments of "
                "10 PB and more and quotes up to 6 TB/s of reads per "
                "rack for the Lightning file system, from its own "
                "internal analysis."
            ),
            (
                "The storage rack arrives the way the others do: built "
                "and tested as a unit, landed with power and trunks. In "
                "this drawing it takes no coolant landing because it is "
                "assumed air-cooled. The buyer should check the "
                "personality they need against Dell's dates: file and "
                "object first, block in the first half of 2027."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack-kind", option_id="pr-storage", qty=1,
                rationale="Dell said second half of 2026.",
            ),
            UseCaseItem(
                category_id="storage-personality", option_id="st-file", qty=1,
                rationale="Lightning for the training reads.",
            ),
            UseCaseItem(
                category_id="storage-personality", option_id="st-object", qty=1,
                rationale="Object for checkpoints and datasets.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air-cooled", qty=1,
                rationale="The drawing's assumption; Dell has not said.",
            ),
        ],
        outcomes=[
            Stat(label="Deployment basis", value="Representative; no named customer"),
            Stat(label="Read rate", value="Up to 6 TB/s per rack (Dell internal analysis)"),
            Stat(label="Site landings", value="2 in this drawing: power and uplinks"),
        ],
    ),
]
