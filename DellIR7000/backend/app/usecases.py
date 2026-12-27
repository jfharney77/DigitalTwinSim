"""Worked use cases: what an IR7000 + PowerCool loop actually gets built for.

Each use case is a narrative plus a build sheet whose category/option ids
must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to liquid cooling. Quantities
count the unit named (racks, doors, CDUs).
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="nvl72",
        title="Cooling a GB200 NVL72 row",
        summary=(
            "Eight XE9712 racks in IR7000 frames, each with its own RCDU "
            "and rear door: roughly a megawatt of AI compute whose cooling "
            "is designed with the compute, not after it."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: the AI-factory row from the XE9712 twin's "
                    "training use case — eight GB200 NVL72 racks, about 120 kW "
                    "each. Seen from this twin, the row is not 576 GPUs; it is "
                    "roughly a megawatt of heat appearing in eight points along "
                    "thirty meters of floor, every hour, for years. No "
                    "air-cooling architecture at any fan speed removes a "
                    "megawatt from that footprint; the row is liquid-cooled or "
                    "it does not exist."
                ),
                novice=(
                    "The job is the row of AI racks from the XE9712 twin's "
                    "training use case: eight GB200 NVL72 racks drawing about 120 "
                    "kW each. This twin looks at the same row differently. It does "
                    "not see 576 GPUs. It sees roughly a megawatt of heat, "
                    "appearing at eight points along thirty metres of floor, every "
                    "hour, for years. Blowing air cannot take a megawatt out of a "
                    "space that small, however fast the fans turn. The row has to "
                    "be cooled by liquid, or it cannot be built."
                ),
                expert=(
                    "Eight GB200 NVL72 racks at about 120 kW: roughly a megawatt "
                    "of heat at eight points along thirty metres, continuously. No "
                    "air-cooling architecture removes that from the footprint; the "
                    "row is liquid-cooled or not built."
                ),
            ),
            L(
                standard=(
                    "The design: one PowerCool RCDU per rack keeps each rack a "
                    "self-contained failure domain — a pump fault degrades one "
                    "rack, and its redundant partner carries the load while "
                    "service happens on dry-break disconnects. Enclosed rear "
                    "doors catch the ~10% air-side remainder so the row is "
                    "room-neutral and the building's air handling never "
                    "notices. The technology cooling loop reaches the row "
                    "once, and every CDU exchanges into it; commissioning "
                    "walks this twin's fill-pump-verify trace eight times "
                    "before a single GPU is allowed to power on."
                ),
                novice=(
                    "The design gives each rack its own PowerCool coolant "
                    "distribution unit (CDU), so a fault stays inside one rack. If "
                    "a pump fails, the second pump in that rack carries the load, "
                    "and the repair is made on couplings that seal themselves when "
                    "parted, so no coolant has to be drained. About 10% of the "
                    "heat still escapes into the air inside the rack. Enclosed "
                    "rear doors catch it, so the row adds no heat to the room and "
                    "the building's air handling never notices it. The building's "
                    "cooling-water loop is brought to the row once, and every CDU "
                    "passes its heat into it. Before any GPU is allowed to power "
                    "on, the commissioning steps in this twin's trace (fill the "
                    "loop, start the pumps, verify the flow) are carried out eight "
                    "times, once for each rack."
                ),
                expert=(
                    "One RCDU per rack bounds the failure domain: the redundant "
                    "pump carries the load during service on dry-break "
                    "disconnects. Enclosed rear doors take the roughly 10% "
                    "air-side remainder, so the row is room-neutral. One TCS "
                    "connection serves the row, and the fill-pump-verify trace "
                    "runs eight times before any GPU powers on."
                ),
            ),
            L(
                standard=(
                    "Run this twin beside the XE9712 twin and the story "
                    "closes: the GPU twin's power-on trace pauses at 'coolant "
                    "loop primes — liquid before silicon', and this twin is "
                    "what that pause is waiting for. Power and cooling are one "
                    "number wearing two units."
                ),
                novice=(
                    "Run this twin next to the XE9712 twin and the two halves of "
                    "the story meet. That twin's power-on stops at the step where "
                    "the coolant loop primes, the rule it calls liquid before "
                    "silicon. This twin is what that step is waiting for. The "
                    "electricity going in and the heat coming out are the same "
                    "quantity, measured in two different ways."
                ),
                expert=(
                    "Beside the XE9712 twin: its power-on pauses at liquid before "
                    "silicon, and this twin is what it waits for. Power and "
                    "cooling are one number."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack", option_id="rack-ir7000", qty=8,
                rationale="ORv3 frames with busbar power and pre-plumbed manifolds, one per NVL72.",
            ),
            UseCaseItem(
                category_id="cdu", option_id="cdu-rcdu", qty=8,
                rationale="Per-rack CDUs keep each rack its own failure domain.",
            ),
            UseCaseItem(
                category_id="door", option_id="door-erdhx", qty=8,
                rationale="Room-neutral racks — the building's air handling stays out of it.",
            ),
            UseCaseItem(
                category_id="payload", option_id="pay-xe9712", qty=8,
                rationale="The heat source: ~120 kW of Grace-Blackwell per rack.",
            ),
            UseCaseItem(
                category_id="sensor", option_id="sens-flow", qty=8,
                rationale=(
                    "Per-branch verification backs the liquid-before-"
                    "silicon interlock on every rack."
                ),
            ),
            UseCaseItem(
                category_id="facility", option_id="fac-tcs", qty=1,
                rationale="One technology cooling loop serves the row; every CDU exchanges into it.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-ome", qty=1,
                rationale="Compute and cooling telemetry in one fleet view, one interlock policy.",
            ),
        ],
        outcomes=[
            Stat(label="Heat removed", value="~1 MW across 8 racks"),
            Stat(label="Row air-conditioning impact", value="None — room-neutral"),
            Stat(label="Failure domain", value="One rack per CDU"),
            Stat(label="Compute twin", value="Pairs with the XE9712 power-on trace"),
        ],
    ),
    UseCase(
        id="retrofit",
        title="Dense AI in a legacy air-cooled building",
        summary=(
            "Two IR5000 racks with rear-door heat exchange drop a compact "
            "GPU cluster into a building designed for 8 kW racks — no "
            "chilled-water plant rebuild, no hot-aisle redesign."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: an enterprise wants a modest GPU training "
                    "and inference cluster — two racks, some 60 kW each — but "
                    "its data center was built for 8 kW air-cooled racks: "
                    "raised floor, CRAC units, no liquid anywhere. A forklift "
                    "upgrade of the room for two racks is unjustifiable; "
                    "hosting them in a colo splits the estate. The question is "
                    "whether density can visit a legacy room politely."
                ),
                novice=(
                    "A company wants a modest cluster of GPU servers for training "
                    "and running AI models: two racks, about 60 kW each. Its data "
                    "centre was built for racks of 8 kW cooled by air. It has a "
                    "raised floor and room air conditioners (CRAC units), and no "
                    "liquid anywhere. Rebuilding the room for the sake of two "
                    "racks cannot be justified. Renting space in someone else's "
                    "data centre, a colo, would split the company's equipment "
                    "across two sites. So the question is whether two very dense "
                    "racks can be placed in an old room without disturbing it."
                ),
                expert=(
                    "Two 60 kW GPU racks for a hall built for 8 kW air-cooled "
                    "racks: raised floor, CRACs, no liquid. A room rebuild is "
                    "unjustifiable and colo splits the estate."
                ),
            ),
            L(
                standard=(
                    "The design: 19-inch IR5000 frames keep the existing rows, "
                    "containment, and tooling. Direct-liquid cold plates on "
                    "the GPU nodes take the bulk of the heat into a compact "
                    "per-rack CDU loop, and the enclosed rear door catches the "
                    "air-side remainder — so each 60 kW rack presents to the "
                    "room as approximately nothing. The only construction is "
                    "getting a technology cooling loop to two positions, a "
                    "plumbing job measured in days. Passive doors were "
                    "considered and declined: at this air-side load the "
                    "active eRDHx's fans earn their keep."
                ),
                novice=(
                    "The design uses IR5000 racks, which are the standard 19-inch "
                    "width, so the existing rows, air enclosures and tools all "
                    "still fit. Cold plates on the GPU servers carry most of the "
                    "heat into a small coolant loop with its own CDU in each rack. "
                    "The enclosed rear door catches what is left in the air. The "
                    "result is that each 60 kW rack gives the room almost no heat "
                    "to deal with. The only building work is bringing a "
                    "cooling-water loop to two rack positions, a plumbing job that "
                    "takes days. Fanless rear doors were considered and turned "
                    "down. With this much heat left in the air, the fans in the "
                    "active door, the eRDHx, are worth having."
                ),
                expert=(
                    "19-inch IR5000 frames keep rows, containment and tooling. DLC "
                    "plates take the bulk into a per-rack CDU loop and the eRDHx "
                    "takes the air-side remainder, so each 60 kW rack is near "
                    "room-neutral. Construction is a TCS spur to two positions, "
                    "days of plumbing. Passive doors declined at this air-side "
                    "load."
                ),
            ),
            L(
                standard=(
                    "The operational change is cultural as much as technical: "
                    "the IT team acquires plant habits — coolant sampling, "
                    "filter service, leak-alarm drills — packaged in Dell's "
                    "deployment and lifecycle services until they are routine. "
                    "The reward is a ten-year density path inside a building "
                    "everyone had written off."
                ),
                novice=(
                    "What changes for the people is as large as what changes in "
                    "the room. The IT team has to pick up the routines of a plant "
                    "room: taking coolant samples, servicing filters, practising "
                    "what to do when a leak alarm sounds. Dell's deployment and "
                    "lifecycle services provide these until the team does them as "
                    "a matter of course. In return, a building everyone had given "
                    "up on can keep taking denser equipment for the next ten years."
                ),
                expert=(
                    "The IT team acquires plant habits (coolant sampling, filter "
                    "service, leak-alarm drills), carried by Dell's deployment and "
                    "lifecycle services until routine. Result: a ten-year density "
                    "path in a written-off building."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack", option_id="rack-ir5000", qty=2,
                rationale="19-inch frames fit the existing rows and tooling.",
            ),
            UseCaseItem(
                category_id="cdu", option_id="cdu-rcdu", qty=2,
                rationale="Self-contained per-rack loops; no row plant to build.",
            ),
            UseCaseItem(
                category_id="door", option_id="door-erdhx", qty=2,
                rationale="Active doors make 60 kW racks invisible to the CRAC plant.",
            ),
            UseCaseItem(
                category_id="payload", option_id="pay-xe9685l", qty=2,
                rationale="Dense liquid-cooled GPU nodes, configure-to-order per rack.",
            ),
            UseCaseItem(
                category_id="coldplate", option_id="plate-leaktray", qty=2,
                rationale="Leak containment first — this building has never seen water.",
            ),
            UseCaseItem(
                category_id="facility", option_id="fac-tcs", qty=1,
                rationale="A short TCS spur to two positions is the only construction.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-services", qty=1,
                rationale="Commissioning and coolant lifecycle until plant habits are routine.",
            ),
        ],
        outcomes=[
            Stat(label="Density achieved", value="60 kW racks in an 8 kW building"),
            Stat(label="Room modifications", value="One TCS spur; no CRAC changes"),
            Stat(label="Estate", value="Stays on-premises, one row"),
            Stat(label="Path forward", value="Same loop scales with next payload"),
        ],
    ),
    UseCase(
        id="maxdensity",
        title="Max-density HPC with heat reuse",
        summary=(
            "A research site runs IR7000 racks at the full 264 kW envelope "
            "and pipes the warm return water into the campus heating loop — "
            "the megawatt is spent twice."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a national-lab-class HPC site refreshing "
                    "toward exascale-era density — CPU and GPU sleds at the "
                    "IR7000's full 264 kW per-rack envelope, packed tight "
                    "because interconnect latency scales with cable length. "
                    "The site has a second mandate: an energy-reuse target "
                    "written into its funding, with the campus district-"
                    "heating loop fifty meters away."
                ),
                novice=(
                    "A research site of the kind a national laboratory runs is "
                    "renewing its supercomputer. Its CPU and GPU sleds will fill "
                    "IR7000 racks to the full 264 kW each, and the racks will be "
                    "packed tightly, because the longer the cables between "
                    "machines, the longer signals take to cross them. The site has "
                    "a second obligation. Its funding comes with a target for "
                    "reusing energy, and the campus district-heating loop, which "
                    "carries heat to the campus buildings, is fifty metres away."
                ),
                expert=(
                    "National-lab-class HPC at the full 264 kW per IR7000 rack, "
                    "packed tight because interconnect latency scales with cable "
                    "length. Second mandate: a funded energy-reuse target, with "
                    "campus district heating fifty metres away."
                ),
            ),
            L(
                standard=(
                    "The design: warm-water direct liquid cooling end to end. "
                    "The loop runs deliberately hot — supply in the high 30s "
                    "Celsius, which modern silicon tolerates — because the "
                    "warmer the return, the more useful the heat. Row-scale "
                    "CDUs feed the racks (at 264 kW each, in-rack units would "
                    "pair up anyway) and the technology loop's return side "
                    "exchanges into the campus heating network before "
                    "finishing at dry coolers. Rear doors are passive: at "
                    "this design point almost everything wears a cold plate, "
                    "and the air-side remainder is small."
                ),
                novice=(
                    "The design cools everything directly with warm water. The "
                    "loop is run hot on purpose, with supply water in the high 30s "
                    "Celsius, a temperature modern chips can tolerate. The reason "
                    "is that the warmer the water coming back, the more useful its "
                    "heat is. Coolant distribution units sized for a whole row "
                    "feed the racks; at 264 kW a rack, units inside the racks "
                    "would have to be doubled up anyway. On its way back, the "
                    "building's cooling loop first gives heat to the campus "
                    "heating network, and what remains goes to dry coolers. The "
                    "rear doors are the fanless kind. In this design nearly every "
                    "part has a cold plate, so little heat is left in the air."
                ),
                expert=(
                    "Warm-water DLC end to end, supply in the high 30s Celsius for "
                    "a reuse-grade return. Row-scale CDUs (in-rack units would "
                    "pair up at 264 kW anyway); the TCS return exchanges into "
                    "campus heating before dry coolers. Passive rear doors: nearly "
                    "everything is plated, so the air-side remainder is small."
                ),
            ),
            L(
                standard=(
                    "The result inverts the usual accounting: cooling stops "
                    "being a 30% overhead line and becomes a small negative "
                    "one, because the heat displaces gas the campus would "
                    "have burned. Per-branch instrumentation doubles as the "
                    "billing meter for reused heat — flow times temperature "
                    "rise, the same conservation law this twin's trace "
                    "enforces, now with a price on it."
                ),
                novice=(
                    "The outcome turns the usual sums around. Cooling is normally "
                    "an extra cost, about 30% on top. Here it becomes a small "
                    "saving, because the heat replaces gas the campus would "
                    "otherwise have burned. The flow and temperature sensors on "
                    "each branch gain a second use as the meter for billing that "
                    "heat. Flow multiplied by the rise in temperature is the heat "
                    "delivered. It is the same conservation law this twin's trace "
                    "enforces, and here it has a price attached."
                ),
                expert=(
                    "Cooling goes from a 30% overhead line to a small negative "
                    "one, since the heat displaces campus gas. Per-branch flow "
                    "times delta-T, the conservation law the trace enforces, "
                    "becomes the billing meter for reused heat."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="rack", option_id="rack-ir7000", qty=12,
                rationale="Full 264 kW ORv3 envelopes; density keeps the interconnect short.",
            ),
            UseCaseItem(
                category_id="cdu", option_id="cdu-row", qty=3,
                rationale="Row-scale pumping suits 264 kW racks and plant-aisle service.",
            ),
            UseCaseItem(
                category_id="door", option_id="door-passive", qty=12,
                rationale="Nearly everything is plated; passive coils cover the sliver of air heat.",
            ),
            UseCaseItem(
                category_id="coldplate", option_id="plate-dlc", qty=12,
                rationale="Warm-water DLC on every socket is what makes reuse-grade return temps.",
            ),
            UseCaseItem(
                category_id="manifold", option_id="mani-coolant", qty=1,
                rationale="Chemistry program sized for a decade of high-temperature service.",
            ),
            UseCaseItem(
                category_id="facility", option_id="fac-reuse", qty=1,
                rationale="The mandate: return water feeds the campus heating loop first.",
            ),
            UseCaseItem(
                category_id="sensor", option_id="sens-flow", qty=12,
                rationale="Per-branch flow × ΔT is also the reused-heat billing meter.",
            ),
        ],
        outcomes=[
            Stat(label="Rack envelope", value="264 kW × 12 racks"),
            Stat(label="Heat reused", value="Campus district heating, then dry coolers"),
            Stat(label="Chiller energy", value="Near zero — warm-water design"),
            Stat(label="Cooling overhead", value="Turns from cost line to credit"),
        ],
    ),
]
