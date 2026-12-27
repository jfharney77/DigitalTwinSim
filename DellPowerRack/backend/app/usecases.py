"""Use-case build sheets for the PowerRack twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three are representative: no customer
deployment of PowerRack had been named in the sources this twin read.
Quantities and outcomes are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="inference-pod",
        title="An inference pod added to a running data hall",
        summary=L(
            standard=(
                "Representative: a company adds GPU capacity for inference "
                "without an integration crew or a long outage window."
            ),
            novice=(
                "An example, not a named customer. A company adds GPU "
                "servers to run its trained artificial intelligence "
                "models. It does this without hiring a team to assemble "
                "racks and without a long shutdown."
            ),
            expert=(
                "Representative: inference capacity added with no "
                "integration crew and no long outage window."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A company running its own AI services needs more "
                    "capacity for inference, the serving of trained models. "
                    "It has a data hall with power and facility water to "
                    "spare and no team that builds liquid-cooled racks for a "
                    "living. Coverage of the announcement describes the "
                    "networking rack as aimed at east-west traffic, the "
                    "traffic between servers, for inference workloads, so "
                    "the pod is compute racks plus one networking rack."
                ),
                novice=(
                    "A company runs its own artificial intelligence "
                    "services. It needs more capacity for inference, which "
                    "means running models that have already been trained "
                    "to answer requests. Its data hall has electricity and "
                    "cooling water to spare. What it lacks is a team whose "
                    "job is building liquid-cooled racks. News coverage of "
                    "the announcement says the networking rack is aimed at "
                    "east-west traffic, the data that goes between "
                    "servers, for inference work. So the company's new "
                    "group of racks is several compute racks and one "
                    "networking rack."
                ),
                expert=(
                    "A company serving its own models needs inference "
                    "capacity, with power and facility water to spare and "
                    "no liquid-cooled rack builders. Coverage describes "
                    "the networking rack as aimed at east-west traffic for "
                    "inference, so the pod is compute racks plus one "
                    "networking rack."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "What the company is really buying is a change in the "
                    "work its own staff do. Their job is now the three "
                    "services. They bring electricity, water and network "
                    "trunk cables to each rack's place before the racks "
                    "arrive. The risk they no longer carry is the wiring "
                    "inside the racks. There, two cables plugged into each "
                    "other's sockets can make a network run badly for "
                    "weeks before anyone finds the cause. The price is "
                    "less freedom. The rack arrives exactly as Dell built "
                    "it. Changing what is inside it later means service "
                    "work on a unit that has already been tested as a "
                    "whole."
                ),
                expert=(
                    "The purchase changes the staff's work to the three "
                    "services: feeds, water and trunks at each position "
                    "ahead of delivery. The shed risk is in-rack cabling, "
                    "where a swapped pair can degrade a fabric for weeks. "
                    "The price is freedom: the rack arrives as built, and "
                    "later changes are service work on a tested unit."
                ),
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
        summary=L(
            standard=(
                "Representative: compute racks in mid-2026, the networking "
                "rack when it ships, storage after that."
            ),
            novice=(
                "An example, not a named customer. The buyer gets the "
                "compute racks in the middle of 2026, adds the networking "
                "rack when it goes on sale, and adds storage after that."
            ),
            expert=(
                "Representative: compute in mid-2026, networking when it "
                "ships, storage after."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Dell announced the three racks with three dates: "
                    "compute available at announcement, networking in "
                    "September 2026, storage in the second half of 2026, "
                    "and block storage on the storage rack in the first "
                    "half of 2027. A buyer in mid-2026 therefore cannot "
                    "order the picture this twin draws. They order compute "
                    "racks and connect them to the network they already "
                    "have."
                ),
                novice=(
                    "Dell announced the three racks with different dates. "
                    "The compute rack was available at the announcement. "
                    "The networking rack was due in September 2026 and the "
                    "storage rack in the second half of 2026. Block "
                    "storage, one of the forms the storage rack can offer, "
                    "was due in the first half of 2027. So a buyer in the "
                    "middle of 2026 cannot order the complete picture this "
                    "twin draws. They order compute racks and connect them "
                    "to the network they already have."
                ),
                expert=(
                    "Three racks, three dates: compute at announcement, "
                    "networking in September 2026, storage in 2H 2026, "
                    "block on the storage rack in 1H 2027. A mid-2026 "
                    "buyer cannot order the drawn picture; they order "
                    "compute racks and use the existing network."
                ),
            ),
            L(
                standard=(
                    "The boundary is what makes that workable. Because "
                    "every rack meets the site only at its docks, a compute "
                    "rack does not care whether its uplink dock is trunked "
                    "to a PowerRack for networking or to an existing "
                    "fabric. When the networking rack arrives it is another "
                    "three landings. Nothing inside the compute racks is "
                    "touched."
                ),
                novice=(
                    "What makes that work is the clean edge around each "
                    "rack. Every rack touches the building only at its "
                    "docks. So a compute rack does not care what is on the "
                    "far end of the cables plugged into its uplink dock. "
                    "It could be a PowerRack for networking or a network "
                    "the buyer already had. When the networking rack does "
                    "arrive, it means three more connections to make. "
                    "Nothing inside the compute racks is touched."
                ),
                expert=(
                    "The boundary makes it workable. A rack meets the site "
                    "only at its docks, so a compute rack is indifferent "
                    "to whether its uplink dock is trunked to a PowerRack "
                    "for networking or an existing fabric. The networking "
                    "rack is three more landings; the compute racks are "
                    "untouched."
                ),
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
        summary=L(
            standard=(
                "Representative: a storage rack added so the compute racks "
                "stop waiting for data."
            ),
            novice=(
                "An example, not a named customer. A storage rack is added "
                "so that the compute racks are no longer left waiting for "
                "data to arrive."
            ),
            expert=(
                "Representative: storage added so compute stops waiting on "
                "data."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A training cluster is only as fast as the data reaching "
                    "it; this repo's PhysicsAIFactory twin counts the GPUs "
                    "left idle when storage falls short. Dell positions "
                    "PowerRack for Exascale storage at environments of "
                    "10 PB and more and quotes up to 6 TB/s of reads per "
                    "rack for the Lightning file system, from its own "
                    "internal analysis."
                ),
                novice=(
                    "A group of servers training a model can only go as "
                    "fast as data reaches it. The PhysicsAIFactory twin in "
                    "this repo counts the GPUs that sit idle when storage "
                    "cannot keep up. Dell aims PowerRack for Exascale "
                    "storage at organisations with 10 petabytes of data or "
                    "more. For its Lightning file system Dell quotes "
                    "reading speeds of up to 6 terabytes a second from one "
                    "rack. That number comes from Dell's own internal "
                    "analysis."
                ),
                expert=(
                    "Training throughput is bounded by data delivery; "
                    "PhysicsAIFactory counts the GPUs idled when storage "
                    "falls short. Dell positions PowerRack for Exascale "
                    "storage at 10 PB and up and quotes up to 6 TB/s of "
                    "reads per rack for Lightning, from its own internal "
                    "analysis."
                ),
            ),
            L(
                standard=(
                    "The storage rack arrives the way the others do: built "
                    "and tested as a unit, landed with power and trunks. In "
                    "this drawing it takes no coolant landing because it is "
                    "assumed air-cooled. The buyer should check the "
                    "personality they need against Dell's dates: file and "
                    "object first, block in the first half of 2027."
                ),
                novice=(
                    "The storage rack arrives the same way as the others. "
                    "It is built and tested as one unit, and on site it is "
                    "connected to power and to network trunk cables. In "
                    "this drawing it has no connection for cooling water, "
                    "because the drawing assumes it is cooled by air. The "
                    "buyer should compare the form of storage they need "
                    "with Dell's dates. File and object storage come "
                    "first, and block storage comes in the first half of "
                    "2027."
                ),
                expert=(
                    "The storage rack arrives like the others: built and "
                    "tested as a unit, landed with power and trunks, and "
                    "no coolant landing because air cooling is assumed. "
                    "Check the needed personality against Dell's dates: "
                    "file and object first, block in 1H 2027."
                ),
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
