"""Use-case build sheets for the XE9685L twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Quantities and outcomes are illustrative; the rack
figures are arithmetic on the trace's full-load step (twelve servers), not
measurements. All three are representative scenarios, not named customers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="ninety-six-in-nineteen",
        title="Ninety-six GPUs in a hall built for 19-inch racks",
        summary=L(
            standard=(
                "Twelve servers fill 48U of a standard rack, and the design "
                "work is two heat paths, not one."
            ),
            novice=(
                "Twelve of these servers fill 48 rack units of an ordinary "
                "rack. Whoever designs the room then has to plan for the "
                "heat leaving in two ways, in liquid and in air, not one."
            ),
            expert=(
                "Twelve servers, 48U of a standard rack, two heat paths to "
                "design."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A training cluster is going into a data hall whose rows, "
                    "containment and power strips were all laid out for "
                    "19-inch racks. A 21-inch Open Rack design such as the "
                    "IR7000 would mean rebuilding the rows. The XE9685L is the "
                    "dense option that does not: at 4U per eight GPUs, twelve "
                    "servers reach the 96 GPUs per rack Dell quotes, where the "
                    "same 48U would hold eight air-cooled 6U servers and 64 "
                    "GPUs."
                ),
                novice=(
                    "A group of servers for training artificial "
                    "intelligence models is going into an existing data "
                    "hall. Everything in that hall was laid out for racks "
                    "19 inches wide: the rows, the barriers that keep hot "
                    "and cold air apart, and the power strips. A wider "
                    "rack, such as the 21-inch IR7000, would mean "
                    "rebuilding the rows. The XE9685L packs GPUs tightly "
                    "without that. Each server is 4 rack units tall and "
                    "holds eight GPUs, so twelve servers give the 96 GPUs "
                    "in a rack that Dell quotes. The same 48 units would "
                    "hold only eight air-cooled servers of 6 units each, "
                    "which is 64 GPUs."
                ),
                expert=(
                    "A training cluster for a hall laid out for 19-inch "
                    "racks, where a 21-inch IR7000 would mean rebuilding "
                    "rows. At 4U per eight GPUs, twelve XE9685L reach "
                    "Dell's 96 GPUs per rack; the same 48U holds eight 6U "
                    "air-cooled servers and 64 GPUs."
                ),
            ),
            L(
                standard=(
                    "The rack then has two heat paths to plan. By this twin's "
                    "illustrative numbers, about 109 kW leaves in the coolant "
                    "and needs a CDU and facility water sized for it. About "
                    "47 kW still leaves in air, which is more than this hall "
                    "ever asked one rack position to absorb, so the rack gets "
                    "a rear-door heat exchanger. Liquid cooling made the "
                    "density possible, and it left an air problem of its own "
                    "size behind."
                ),
                novice=(
                    "The rack's heat then leaves by two routes, and both "
                    "have to be planned. Going by this twin's illustrative "
                    "numbers, about 109 kW leaves in the cooling liquid. "
                    "That needs a pumping unit and a supply of building "
                    "water big enough for it. About 47 kW still leaves as "
                    "hot air. That is more than this hall was ever built "
                    "to take from one rack, so the rack is given a "
                    "rear-door heat exchanger, a radiator on its back door "
                    "that moves the heat into water. Liquid cooling is "
                    "what made it possible to pack the servers this "
                    "tightly. It also left behind a hot-air problem that "
                    "is large in its own right."
                ),
                expert=(
                    "Two heat paths. On this twin's illustrative numbers "
                    "about 109 kW goes to coolant and needs a CDU and "
                    "facility water sized for it; about 47 kW still goes "
                    "to air, more than the hall ever planned per position, "
                    "so the rack gets an RDHx. Liquid made the density "
                    "possible and left an air problem of its own."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9685l-dlc", qty=12,
                rationale="Twelve servers at 4U is Dell's 96 GPUs per rack.",
            ),
            UseCaseItem(
                category_id="gpu-baseboard", option_id="hgx-b200", qty=12,
                rationale="Eight 1,000 W GPUs per server, all under cold plates.",
            ),
            UseCaseItem(
                category_id="networking", option_id="nic-400g", qty=96,
                rationale="One scale-out port per GPU; NVLink stops at each chassis.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="rack-cdu", qty=1,
                rationale="About 109 kW of cold-plate heat needs a pumped loop to building water.",
            ),
            UseCaseItem(
                category_id="air-cooling", option_id="rdhx", qty=1,
                rationale="About 47 kW of exhaust heat is caught at the door, not released to the row.",
            ),
            UseCaseItem(
                category_id="rack", option_id="ir5000", qty=1,
                rationale="Standard width keeps the hall's rows and power strips as they are.",
            ),
        ],
        outcomes=[
            Stat(label="GPUs per rack", value="96 (Dell); 12 servers, 48U"),
            Stat(label="Heat to liquid", value="about 109 kW (illustrative)"),
            Stat(label="Heat to air", value="about 47 kW (illustrative)"),
            Stat(label="Same 48U, air-cooled 6U servers", value="8 servers, 64 GPUs"),
        ],
    ),
    UseCase(
        id="air-share-is-the-limit",
        title="A retrofit where the air share decides how many servers fit",
        summary=L(
            standard=(
                "Facility water is available, but the room can only take so "
                "much hot air per rack, and that sets the count."
            ),
            novice=(
                "The building can supply cooling water. But the room can "
                "only cope with a certain amount of hot air from each "
                "rack, and that is what decides how many servers a rack "
                "can hold."
            ),
            expert=(
                "Water is available; per-rack air capacity sets the server "
                "count."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "An enterprise is adding GPU capacity to an existing room. "
                    "It can bring facility water to a few rack positions, but "
                    "the room's air handling was sized for about 20 kW per "
                    "rack and there is no budget for rear-door units. The "
                    "tempting assumption is that a liquid-cooled server puts "
                    "no load on the room. The ledger says otherwise: each "
                    "XE9685L at full load releases about 3.9 kW into air in "
                    "this twin's illustrative model."
                ),
                novice=(
                    "A company is adding GPU servers to a room it already "
                    "has. It can bring building water to a few racks. But "
                    "the room's air conditioning was designed for about 20 "
                    "kW of heat from each rack, and there is no money for "
                    "radiators on the rack doors. It is tempting to assume "
                    "that a server cooled by liquid puts no heat into the "
                    "room. The count kept by this twin says otherwise. In "
                    "its illustrative model, each XE9685L working flat out "
                    "gives off about 3.9 kW into the air."
                ),
                expert=(
                    "An enterprise adds GPUs to an existing room: water to "
                    "a few positions, air handling sized for about 20 kW "
                    "per rack, no rear doors. A liquid-cooled server is "
                    "not a zero room load: each XE9685L releases about 3.9 "
                    "kW to air at full load in this illustrative model."
                ),
            ),
            L(
                standard=(
                    "Twenty kilowatts of air capacity divided by 3.9 kW per "
                    "server is five servers, 40 GPUs, not twelve. The liquid "
                    "side of those five is about 46 kW, well within one "
                    "rack-mount CDU. The plan that results is five servers "
                    "per rack across more positions now, and rear doors later "
                    "if the racks need to fill. The number that set the "
                    "design was the 30%, not the 70%."
                ),
                novice=(
                    "Divide the 20 kW the room can take by the 3.9 kW each "
                    "server gives off and you get five servers, which is "
                    "40 GPUs. The rack could physically hold twelve. The "
                    "liquid from those five servers carries about 46 kW, "
                    "which one rack-mounted pumping unit handles easily. "
                    "So the plan is five servers in each rack, spread over "
                    "more racks, for now. Radiators can be added to the "
                    "doors later if the racks need to be filled. The "
                    "number that decided the design was the 30% of heat "
                    "that goes to air, not the 70% that goes to liquid."
                ),
                expert=(
                    "20 kW over 3.9 kW is five servers, 40 GPUs, not "
                    "twelve. Their liquid side is about 46 kW, within one "
                    "rack-mount CDU. Five per rack across more positions "
                    "now, rear doors later. The 30% set the design, not "
                    "the 70%."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="xe9685l-dlc", qty=5,
                rationale="Five air shares, about 19.4 kW, fit a 20 kW room allowance.",
            ),
            UseCaseItem(
                category_id="air-cooling", option_id="fans-12", qty=5,
                rationale="With no rear door, the server fans exhaust straight to the hot aisle.",
            ),
            UseCaseItem(
                category_id="liquid-cooling", option_id="cold-plates", qty=5,
                rationale="About 46 kW of GPU, CPU and switch heat never reaches the room.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-5-1", qty=5,
                rationale="Full performance; the room's two feeds are not sized for 3 + 3 at this load.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac9", qty=5,
                rationale="Fan duty and inlet temperature are the readings to watch in a room at its limit.",
            ),
        ],
        outcomes=[
            Stat(label="Room air allowance", value="20 kW per rack (the scenario's assumption)"),
            Stat(label="Air heat per server", value="about 3.9 kW (illustrative)"),
            Stat(label="Servers that fit", value="5 per rack, 40 GPUs"),
            Stat(label="With a rear-door exchanger", value="up to 12 per rack, 96 GPUs"),
        ],
    ),
    UseCase(
        id="cpu-hungry-pipeline",
        title="A pipeline that needs as much CPU as GPU",
        summary=L(
            standard=(
                "Up to 384 host cores and twelve PCIe slots beside eight GPUs, "
                "for work where data preparation is the bottleneck."
            ),
            novice=(
                "This server has up to 384 ordinary processor cores and "
                "twelve slots for add-in cards alongside its eight GPUs. "
                "That suits jobs where getting the data ready is the "
                "slowest step."
            ),
            expert=(
                "Up to 384 host cores and twelve PCIe slots per eight "
                "GPUs, for preprocessing-bound work."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "Some GPU workloads are limited by the host. Decoding "
                    "video, tokenizing text or augmenting images happens on "
                    "CPU cores before a batch ever reaches a GPU, and if the "
                    "cores fall behind, the GPUs idle. The PhysicsAIFactory "
                    "twin calls that number GPU idle due to data. Two EPYC "
                    "9005 sockets give up to 384 cores for eight GPUs, and "
                    "that ratio is the reason to choose this chassis over its "
                    "Intel-hosted sibling for such a pipeline."
                ),
                novice=(
                    "Some GPU jobs are held back by the ordinary "
                    "processors. Unpacking video, cutting text into the "
                    "pieces a model reads, or making varied copies of "
                    "images all happens on processor cores before a batch "
                    "of data ever reaches a GPU. If the cores fall behind, "
                    "the GPUs sit idle. The PhysicsAIFactory twin in this "
                    "repo has a name for that lost time: GPU idle due to "
                    "data. Two EPYC 9005 processors give up to 384 cores "
                    "to serve eight GPUs. That number of cores for each "
                    "GPU is the reason to choose this server over its "
                    "relative with Intel processors for this kind of job."
                ),
                expert=(
                    "Some GPU workloads are host-bound: video decode, "
                    "tokenization and augmentation run on CPU cores, and "
                    "when they lag the GPUs idle (the PhysicsAIFactory "
                    "twin's GPU idle due to data). Up to 384 EPYC 9005 "
                    "cores per eight GPUs is the reason to pick this "
                    "chassis over its Intel-hosted sibling."
                ),
            ),
            L(
                standard=(
                    "The slots follow the same logic. Eight go to one NIC per "
                    "GPU, and the remaining four carry DPUs for storage "
                    "traffic, so reading the dataset does not compete with "
                    "the GPU fabric. None of this changes the heat split for "
                    "the better: busier processors add to the liquid side, "
                    "and more PCIe cards add to the air side. The 70% is a "
                    "full-load figure for the whole server, and a "
                    "configuration heavy in cards shifts it."
                ),
                novice=(
                    "The slots for add-in cards are used with the same "
                    "thinking. Eight hold one network card for each GPU. "
                    "The other four hold DPUs, network cards with their "
                    "own processors, to carry traffic to and from storage. "
                    "That way reading the training data does not compete "
                    "with the traffic between GPUs. None of this improves "
                    "the split of heat. Busier processors add heat to the "
                    "liquid side. More add-in cards add heat to the air "
                    "side. The 70% figure describes the whole server "
                    "working flat out, and a server with a lot of cards "
                    "moves it."
                ),
                expert=(
                    "Eight slots take a NIC per GPU and four take DPUs for "
                    "storage, keeping dataset reads off the GPU fabric. "
                    "The heat split does not improve: busier CPUs add "
                    "liquid heat, more cards add air heat. The 70% is a "
                    "whole-server full-load figure and a card-heavy "
                    "configuration shifts it."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="host", option_id="epyc-9005", qty=2,
                rationale="High-core-count sockets keep data preparation ahead of eight GPUs.",
            ),
            UseCaseItem(
                category_id="host", option_id="ddr5-24", qty=1,
                rationale="All 24 slots filled, as the B200 board requires; up to 3 TB for staging.",
            ),
            UseCaseItem(
                category_id="networking", option_id="nic-400g", qty=8,
                rationale="One per GPU for the training fabric.",
            ),
            UseCaseItem(
                category_id="networking", option_id="dpu-400g", qty=4,
                rationale="The other four slots carry storage traffic off the GPU fabric.",
            ),
            UseCaseItem(
                category_id="storage", option_id="u2-8", qty=1,
                rationale="Local NVMe caches the hot part of the dataset next to the cores.",
            ),
            UseCaseItem(
                category_id="scale-up", option_id="nvlink-nvswitch", qty=1,
                rationale="Inside the box the eight GPUs still work as one NVLink domain.",
            ),
        ],
        outcomes=[
            Stat(label="Host cores per GPU", value="up to 48 (384 / 8)"),
            Stat(label="PCIe slots", value="12: 8 for GPUs, 4 for storage (twin's split)"),
            Stat(label="Effect on the heat split", value="more cards, more air heat"),
        ],
    ),
]
