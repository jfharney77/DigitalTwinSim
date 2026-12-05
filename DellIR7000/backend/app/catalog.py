"""Component catalog: what an IR7000 + PowerCool deployment is built from.

Same pattern as the other twins: categories map onto rack regions via
``region_ids`` (ids from anatomy.py; an empty list means the item is not a
physical part of the drawn loop — the rack frame itself, coolant chemistry,
services). Written for a technically skilled reader new to liquid cooling;
jargon (ORv3, CDU, eRDHx, quick disconnect, PG25, TCS/FWS, ...) is spelled
out on first use. Figures are illustrative, anchored to Dell's OCP-2024
announcement and PowerCool product material.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_BAY_REGIONS = [f"coldplate-b{i}" for i in (1, 2, 3, 4)]
_MANIFOLD_REGIONS = ["manifold-supply", "manifold-return"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="rack",
        name="Rack platform",
        blurb=L(
            standard=(
                "The frame everything else mounts in. The IR7000 adopts the "
                "Open Compute ORv3 standard — wider payload space, a shared DC "
                "busbar, and liquid-cooling provisions designed in rather than "
                "bolted on."
            ),
            novice=(
                "The metal frame that everything else is bolted into. The "
                "IR7000 follows ORv3, an open rack design from the Open "
                "Compute Project. Compared with a classic rack it gives the "
                "equipment more width, feeds every position from one shared DC "
                "power rail (the busbar), and has provisions for liquid "
                "cooling designed in from the start."
            ),
            expert=(
                "ORv3 frame: wider payload, shared DC busbar, liquid "
                "provisions native."
            ),
        ),
        limits="33–264 kW per rack today; Dell's roadmap points to 480 kW",
        region_ids=[],
        options=[
            CatalogOption(
                id="rack-ir7000",
                name="Integrated Rack 7000 (ORv3, 21-inch)",
                summary="Dell's extreme-density rack: open standard, busbar power, liquid-native.",
                details=L(
                    standard=(
                        "ORv3 (Open Rack v3) is the Open Compute Project's rack "
                        "standard: a 21-inch-wide payload bay in roughly the "
                        "same floor footprint as a classic 19-inch rack, power "
                        "delivered by shelf-fed DC busbar instead of per-server "
                        "supplies, and mounting provisions for manifolds and "
                        "CDUs. The IR7000 is Dell's productization — offered "
                        "in 44 OU and 50 OU heights (IR7044 / IR7050), fed by "
                        "33 kW power shelves (one to eight of them is where the "
                        "33–264 kW range comes from), and shipped under IRSS "
                        "with the payload integrated and the loop pre-plumbed. "
                        "Since 2026 Dell's rack-scale page also lists it as "
                        "PowerRack 7000 (IR7000). Source: Dell IR7000 spec sheet."
                    ),
                    novice=(
                        "ORv3, Open Rack version 3, is the rack standard of the Open "
                        "Compute Project. It makes the space for equipment 21 inches "
                        "wide while the rack takes up roughly the same floor area as a "
                        "classic 19-inch one. Power is converted to DC in shelves and "
                        "carried to every position by a busbar, a rail running the "
                        "height of the rack, so servers do not each need their own "
                        "power supplies. The standard also provides mounting for "
                        "manifolds (the cooling pipes) and CDUs (coolant distribution "
                        "units, which pump the coolant). The IR7000 is Dell's product "
                        "built to that standard. It comes in two heights, 44 OU and 50 "
                        "OU, sold as the IR7044 and IR7050. Its power shelves are 33 "
                        "kW each and a rack takes from one to eight of them, which is "
                        "where the range of 33 to 264 kW comes from. It ships under "
                        "Dell's IRSS programme (Integrated Rack Scalable Systems) with "
                        "the equipment already installed and the coolant loop already "
                        "plumbed. Since 2026 Dell's rack-scale page also lists it as "
                        "PowerRack 7000 (IR7000). Source: Dell IR7000 spec sheet."
                    ),
                    expert=(
                        "OCP ORv3: 21-inch payload bay, shelf-fed DC busbar, manifold "
                        "and CDU mounting. IR7044 / IR7050 (44 / 50 OU), one to eight "
                        "33 kW shelves for 33–264 kW, shipped integrated and "
                        "pre-plumbed under IRSS. Also listed since 2026 as PowerRack "
                        "7000 (IR7000). Source: Dell IR7000 spec sheet."
                    ),
                ),
            ),
            CatalogOption(
                id="rack-ir5000",
                name="Integrated Rack 5000 (19-inch)",
                summary="The EIA 19-inch sibling for sites standardized on classic racks.",
                details=L(
                    standard=(
                        "Not every site can adopt ORv3. The IR5000 carries the "
                        "same PowerCool liquid-cooling approach into a standard "
                        "19-inch EIA frame, trading some density for "
                        "compatibility with existing rows, containment, and "
                        "service tooling. The loop architecture — CDU, "
                        "manifolds, cold plates, optional rear door — is the "
                        "same story at lower wattage."
                    ),
                    novice=(
                        "Some data centres cannot switch to the wider ORv3 rack, "
                        "because their rows, their enclosures for hot and cold air and "
                        "their service tools are all built around the standard 19-inch "
                        "rack (the EIA size). The IR5000 brings the same PowerCool "
                        "liquid cooling to that standard frame. It fits less power "
                        "into a rack, and in return it fits the room as it is. The "
                        "cooling loop has the same parts: a CDU to pump the coolant, "
                        "manifolds to distribute it, cold plates on the chips and an "
                        "optional rear door. It handles fewer watts."
                    ),
                    expert=(
                        "PowerCool in a 19-inch EIA frame for sites that cannot take "
                        "ORv3: lower density, full compatibility with existing rows, "
                        "containment and tooling. Same loop architecture at lower "
                        "wattage."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cdu",
        name="Coolant distribution",
        blurb=L(
            standard=(
                "The pump house. The CDU circulates the rack loop, exchanges "
                "heat to facility water, and keeps the two liquids forever "
                "separate."
            ),
            novice=(
                "The rack's pump house. CDU stands for coolant distribution "
                "unit. It pushes coolant around the rack's loop, passes the "
                "heat it collects to the building's water, and never lets the "
                "two liquids touch."
            ),
            expert=(
                "Pumps the rack loop and exchanges to facility water without "
                "mixing the two."
            ),
        ),
        limits="Up to 160 kW per RCDU (Dell's rating); pair units or go row-scale beyond",
        region_ids=["cdu"],
        options=[
            CatalogOption(
                id="cdu-rcdu",
                name="PowerCool in-rack CDU (RCDU)",
                summary="Rack-mounted, redundant-pump CDU serving its own rack.",
                details=L(
                    standard=(
                        "The rack-mounted coolant distribution unit takes a few "
                        "rack units at the bottom of the frame: redundant "
                        "pumps, a plate heat exchanger against facility water, "
                        "filtration, and the controls that hold the "
                        "supply-return temperature difference steady as load "
                        "moves. Dell rates the PowerCool RCDU at up to 160 kW; "
                        "the 4U PowerCool CDU C7000 announced in May 2026 is "
                        "rated by Dell above 220 kW (availability stated as Q3 "
                        "2026). "
                        "Keeping the CDU in the rack keeps the failure domain "
                        "small: a pump problem affects one rack, not a row."
                    ),
                    novice=(
                        "This coolant distribution unit sits at the bottom of the rack "
                        "and takes up a few rack units of height. Inside are pumps in "
                        "a redundant set, so one can fail and the coolant keeps "
                        "moving; a plate heat exchanger, where the rack's coolant "
                        "passes its heat to the building's water through metal plates "
                        "without mixing with it; filters; and the controls. The "
                        "controls watch the difference in temperature between the "
                        "coolant going out and the coolant coming back, and keep it "
                        "steady as the computers work harder or ease off. Dell rates "
                        "the PowerCool RCDU at up to 160 kW. A newer unit, the 4U "
                        "PowerCool CDU C7000, was announced in May 2026; Dell rates it "
                        "above 220 kW and stated availability as the third quarter of "
                        "2026. Putting the CDU inside the rack limits how much one "
                        "fault can affect: a pump problem troubles one rack and not a "
                        "whole row."
                    ),
                    expert=(
                        "In-rack CDU at the bottom of the frame: redundant pumps, "
                        "plate heat exchanger to facility water, filtration, constant "
                        "supply-return delta-T control. PowerCool RCDU rated to 160 "
                        "kW; the 4U CDU C7000 (announced May 2026, availability stated "
                        "Q3 2026) above 220 kW. Failure domain is one rack."
                    ),
                ),
            ),
            CatalogOption(
                id="cdu-row",
                name="Row-scale CDU",
                summary="A floor-standing CDU serving a whole row of racks.",
                details=L(
                    standard=(
                        "Beyond a few hundred kilowatts per rack, or when the "
                        "operator prefers plant equipment out of the IT frame, "
                        "a floor-standing CDU serves the row through underfloor "
                        "or overhead piping. Larger pumps run more efficiently "
                        "and maintenance moves to the plant aisle — at the cost "
                        "of a wider failure domain and more site plumbing. Most "
                        "AI-factory designs mix both: RCDUs for compute racks, "
                        "row CDUs for shared infrastructure."
                    ),
                    novice=(
                        "A larger coolant distribution unit that stands on the floor "
                        "and serves a whole row of racks through pipes under the floor "
                        "or overhead. It makes sense once racks go beyond a few "
                        "hundred kilowatts each, or when the operator would rather "
                        "keep pumps and plumbing out of the racks that hold the "
                        "computers. Bigger pumps run more efficiently, and maintenance "
                        "happens in the plant aisle and not among the servers. The "
                        "price is that one fault now affects more racks, and the site "
                        "needs more plumbing. Most AI-factory designs use both kinds: "
                        "in-rack units for the compute racks and row units for shared "
                        "infrastructure."
                    ),
                    expert=(
                        "Floor-standing CDU serving a row via underfloor or overhead "
                        "piping, for racks beyond a few hundred kW or to keep plant "
                        "out of the IT frame. More efficient pumps and plant-aisle "
                        "service, against a wider failure domain and more site "
                        "plumbing. Most AI-factory designs mix RCDUs and row CDUs."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="door",
        name="Rear-door heat exchange",
        blurb=L(
            standard=(
                "The air-side catch. Cold plates take ~90% of the heat; the "
                "rear door captures the rest so the room never has to."
            ),
            novice=(
                "Not all the heat goes into the liquid. The cold plates on the "
                "chips take about 90% of it, and the rest warms the air inside "
                "the rack. A heat exchanger built into the rear door catches "
                "that heat, so the room never has to deal with it."
            ),
            expert=(
                "Rear-door coil for the roughly 10% of heat that leaves by air."
            ),
        ),
        limits="Sized to the rack's air-side remainder (tens of kW)",
        region_ids=["door"],
        options=[
            CatalogOption(
                id="door-erdhx",
                name="PowerCool enclosed rear-door heat exchanger (eRDHx)",
                summary="Active fan-assisted door coil; makes the rack room-neutral.",
                details=L(
                    standard=(
                        "The enclosed rear-door heat exchanger seals the rack's "
                        "airflow path: internal fans draw exhaust air through a "
                        "water coil in the rear door and return it, cooled, "
                        "inside the enclosure. The room-facing effect is a rack "
                        "that is thermally invisible — no hot aisle, no "
                        "added CRAC load — which is what lets a legacy "
                        "air-cooled building host a 264 kW row. Dell quotes up "
                        "to 60% cooling-energy savings compared with standard "
                        "solutions."
                    ),
                    novice=(
                        "This rear door closes off the path the air takes through the "
                        "rack. Fans inside it pull the warm air coming off the "
                        "equipment through a coil of pipes carrying water, which takes "
                        "the heat, and the cooled air goes back around inside the "
                        "enclosure. From the room's side the rack gives off no heat. "
                        "There is no hot aisle behind it, and the room's air "
                        "conditioners (CRAC units) get no extra work. That is what "
                        "allows an older building designed for air cooling to host a "
                        "row of 264 kW racks. Dell quotes up to 60% savings in cooling "
                        "energy compared with standard solutions."
                    ),
                    expert=(
                        "Sealed airflow path: door fans draw exhaust through a water "
                        "coil and recirculate it inside the enclosure. Room-neutral, "
                        "with no hot aisle and no added CRAC load, so a legacy "
                        "air-cooled hall can host 264 kW racks. Dell quotes up to 60% "
                        "cooling-energy savings against standard solutions."
                    ),
                ),
            ),
            CatalogOption(
                id="door-passive",
                name="Passive rear-door coil",
                summary="Fanless coil for moderate air-side loads.",
                details=L(
                    standard=(
                        "Where the air-side remainder is small, a passive coil "
                        "in the rear door — no fans, driven only by the "
                        "servers' own airflow — removes most of it with zero "
                        "added energy and nothing to fail. The trade is "
                        "capacity: past a few kilowatts of air-side heat, the "
                        "pressure drop across a passive coil starts fighting "
                        "the server fans, and the active eRDHx wins."
                    ),
                    novice=(
                        "A simpler rear door with a water coil and no fans of its own. "
                        "The servers' fans push their warm air through it. When only a "
                        "little heat is left in the air, this takes most of it out, "
                        "uses no extra energy and has nothing that can fail. Its limit "
                        "is capacity. A coil resists the air passing through it, and "
                        "beyond a few kilowatts of heat in the air that resistance "
                        "starts to work against the server fans. At that point the "
                        "fan-assisted door, the eRDHx, is the better choice."
                    ),
                    expert=(
                        "Fanless door coil driven by server airflow: zero added "
                        "energy, nothing to fail. Past a few kW of air-side heat its "
                        "pressure drop fights the server fans and the active eRDHx "
                        "wins."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="coldplate",
        name="Cold plates & payload loops",
        blurb=L(
            standard=(
                "Where heat enters the liquid. Cold plates clamp onto the "
                "processors of whatever payload the site racks; to the loop, "
                "the payload is just resistance."
            ),
            novice=(
                "This is where the heat gets into the liquid. A cold plate is "
                "a metal block with coolant running through it, clamped onto a "
                "processor where a heatsink would otherwise go. The rack can "
                "hold any equipment the site chooses, and the cooling loop "
                "treats it all the same way: as something the coolant has to "
                "be pushed through."
            ),
            expert=(
                "Heat enters the loop at per-processor cold plates; to the "
                "loop the payload is resistance."
            ),
        ),
        limits="Per-chip plates up to ~1 kW class parts (Blackwell, EPYC, Xeon)",
        region_ids=_BAY_REGIONS,
        options=[
            CatalogOption(
                id="plate-dlc",
                name="Direct liquid cooling (DLC) cold-plate kits",
                summary="Machined copper plates with coolant channels, per CPU/GPU.",
                details=L(
                    standard=(
                        "Direct liquid cooling replaces each processor's "
                        "heatsink with a cold plate: a copper block whose "
                        "internal micro-channels carry coolant a millimeter or "
                        "two from the silicon. Because water carries roughly "
                        "3,500 times more heat per volume than air, a plate the "
                        "size of a matchbox removes what a fist-sized heatsink "
                        "and a wall of fans could not. Dell factory-fits DLC "
                        "kits on the payloads that need them — a kilowatt-class "
                        "Blackwell GPU cannot ship any other way."
                    ),
                    novice=(
                        "Direct liquid cooling, DLC, takes the heatsink off each "
                        "processor and puts a cold plate in its place. A cold plate is "
                        "a block of copper with very fine channels inside it, so that "
                        "coolant flows within a millimetre or two of the chip. Liquid "
                        "is used because water carries roughly 3,500 times more heat "
                        "than the same volume of air. A plate the size of a matchbox "
                        "can therefore remove heat that a fist-sized heatsink and a "
                        "wall of fans could not. Dell fits these kits at the factory "
                        "on the equipment that needs them. A Blackwell GPU, a graphics "
                        "processor in the kilowatt class, cannot be shipped any other "
                        "way."
                    ),
                    expert=(
                        "Copper micro-channel cold plates in place of heatsinks, "
                        "coolant a millimetre or two from the silicon. Water carries "
                        "roughly 3,500 times the heat of air per volume. "
                        "Factory-fitted; kilowatt-class Blackwell GPUs ship no other "
                        "way."
                    ),
                ),
            ),
            CatalogOption(
                id="plate-leaktray",
                name="Bay leak containment",
                summary="Drip trays + rope sensors under every bay's plumbing.",
                details=L(
                    standard=(
                        "Defense in depth for the one failure liquid cooling "
                        "cannot talk its way out of. Each bay's branch plumbing "
                        "sits over a drip tray with a rope-style moisture "
                        "sensor; a wet rope raises an alarm and, policy "
                        "permitting, the CDU isolates the branch. Combined with "
                        "dry-break quick disconnects, the design goal is that a "
                        "single fitting failure wets a tray, not a server."
                    ),
                    novice=(
                        "A leak is the one fault a liquid-cooled rack cannot explain "
                        "away, so there are several layers of protection against it. "
                        "The pipes that branch off to each bay sit above a drip tray. "
                        "In the tray lies a rope-style moisture sensor, a cable that "
                        "raises an alarm if it gets wet. If the site's policy allows "
                        "it, the CDU then shuts off that branch. The couplings add "
                        "another layer: they are dry-break quick disconnects, which "
                        "seal themselves when pulled apart. The aim of the whole "
                        "design is that one failed fitting wets a tray and never a "
                        "server."
                    ),
                    expert=(
                        "Per-bay drip tray with rope moisture sensor under the branch "
                        "plumbing; a wet rope alarms and, by policy, the CDU isolates "
                        "the branch. With dry-break QDs, a single fitting failure wets "
                        "a tray, not a server."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="manifold",
        name="Manifolds & quick disconnects",
        blurb=L(
            standard=(
                "The rack's arteries: vertical supply and return pipes with a "
                "blind-mate tap for every bay."
            ),
            novice=(
                "Two pipes that run up the height of the rack, one bringing "
                "cool coolant and one taking warm coolant away. Each bay has "
                "its own connection on both pipes, and the connection is "
                "blind-mate: it joins by itself when the equipment is pushed "
                "into place."
            ),
            expert=(
                "Vertical supply and return manifolds, one blind-mate tap per "
                "bay."
            ),
        ),
        limits="Sized for hundreds of L/min at full rack load",
        region_ids=_MANIFOLD_REGIONS,
        options=[
            CatalogOption(
                id="mani-orv3",
                name="ORv3 vertical manifold pair",
                summary="Full-height supply/return manifolds with per-bay branches.",
                details=L(
                    standard=(
                        "The manifold pair runs the height of the rack — cool "
                        "supply up one side, warm return down the other — with "
                        "a branch tap at every payload position. Generous pipe "
                        "diameter is deliberate: pressure drop is pump energy, "
                        "and pump energy is overhead paid every hour of the "
                        "rack's life. The manifolds are the part of the loop "
                        "that ships welded, pressure-tested, and never touched "
                        "again."
                    ),
                    novice=(
                        "The two manifolds run the full height of the rack. Cool "
                        "coolant goes up one side and warm coolant comes down the "
                        "other, and at every position where equipment can sit there is "
                        "a branch off each pipe. The pipes are made wide on purpose. "
                        "Pushing liquid through a narrow pipe takes more pressure, "
                        "more pressure means more work for the pumps, and the pumps' "
                        "electricity is a cost paid every hour the rack runs. The "
                        "manifolds arrive welded and pressure-tested, and nobody needs "
                        "to touch them again."
                    ),
                    expert=(
                        "Full-height supply and return with a branch at every payload "
                        "position. Large bore by design: pressure drop is pump energy, "
                        "paid for the rack's life. Shipped welded and pressure-tested."
                    ),
                ),
            ),
            CatalogOption(
                id="mani-qd",
                name="Blind-mate dry-break quick disconnects",
                summary="Self-sealing couplings; pull a sled without draining the loop.",
                details=L(
                    standard=(
                        "Every branch ends in a quick disconnect (QD): "
                        + "a coupling whose halves each seal automatically the instant they part, losing at most a droplet"
                        + ". Blind-"
                        "mate versions engage as the sled slides home, so "
                        "service is exactly the hot-swap experience the compute "
                        "twins take for granted — the liquid loop's equivalent "
                        "of a hot-plug drive bay."
                    ),
                    novice=(
                        "Each branch pipe ends in a quick disconnect, QD for short. It "
                        "is a coupling in two halves, and each half seals itself the "
                        "instant the two come apart, so at most a droplet escapes. "
                        "That is what dry-break means. The blind-mate kind connects by "
                        "itself as a sled, a slide-in unit of equipment, is pushed "
                        "home. So a technician can pull a sled and put one in without "
                        "draining the loop, much as a drive is swapped in a hot-plug "
                        "drive bay."
                    ),
                    expert=(
                        "Self-sealing dry-break couplings on every branch, losing at "
                        "most a droplet; blind-mate halves engage as the sled seats. "
                        "Sled service without draining the loop, the liquid equivalent "
                        "of a hot-plug drive bay."
                    ),
                ),
            ),
            CatalogOption(
                id="mani-coolant",
                name="Treated coolant (PG25 class)",
                summary="Propylene-glycol mix with corrosion and biological inhibitors.",
                details=L(
                    standard=(
                        "The working fluid is not tap water. A typical fill is "
                        "PG25 — "
                        + term("PG25", "25% propylene glycol")
                        + " — with inhibitor packages "
                        "against corrosion and biological growth, chosen to "
                        "protect copper plates, brazed exchangers, and "
                        "elastomer seals over a decade of service. Coolant "
                        "chemistry is a maintenance item: sampled, tested, and "
                        "topped up on schedule like any plant fluid."
                    ),
                    novice=(
                        "The liquid in the loop is not tap water. A typical choice is "
                        "PG25, which is a mix with 25% propylene glycol, plus "
                        "additives called inhibitors that stop the metal corroding and "
                        "stop anything growing in it. The mixture is chosen to protect "
                        "the copper cold plates, the brazed heat exchangers and the "
                        "flexible seals through ten years of service. It needs looking "
                        "after like any fluid in a plant room: samples are taken and "
                        "tested, and it is topped up on a schedule."
                    ),
                    expert=(
                        "Typically PG25 (25% propylene glycol) with corrosion and "
                        "biological inhibitors, protecting copper plates, brazed "
                        "exchangers and elastomer seals over a decade. A maintenance "
                        "item: sampled, tested, topped up on schedule."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor",
        name="Instrumentation & leak detection",
        blurb=L(
            standard=(
                "The loop's nervous system — and the concrete thing behind the "
                "'liquid before silicon' interlock every liquid-cooled compute "
                "twin depends on."
            ),
            novice=(
                "The sensors that tell the rack what its coolant is doing: "
                "where it is flowing, how warm it is, and whether any has "
                "escaped. Every liquid-cooled compute twin in this repository "
                "depends on a rule called liquid before silicon, meaning no "
                "processor gets power until coolant is confirmed to be "
                "flowing. These sensors are the real thing behind that rule."
            ),
            expert=(
                "Flow, temperature and leak sensing; the physical basis of the "
                "liquid-before-silicon interlock."
            ),
        ),
        limits="Per-branch flow/temp; rope leak sensing along all plumbing",
        region_ids=["sensors"],
        options=[
            CatalogOption(
                id="sens-flow",
                name="Per-branch flow & temperature probes",
                summary="Confirms every cold plate actually receives coolant.",
                details=L(
                    standard=(
                        "A whole-rack flow reading can look perfect while one "
                        "blocked branch quietly cooks a server, so "
                        "commissioning and steady-state monitoring both work "
                        "branch by branch: flow and supply/return temperature "
                        "on each bay. Flow times temperature rise is heat — the "
                        "same conservation law the trace enforces — so the "
                        "sensors double as a per-bay power meter."
                    ),
                    novice=(
                        "Measuring the flow for the rack as a whole is not enough. The "
                        "total can look perfect while one blocked branch leaves a "
                        "server overheating. So flow is measured on each bay's branch, "
                        "along with the coolant's temperature going in and coming out, "
                        "both when the rack is first commissioned and all the time it "
                        "runs. These readings give something extra. The amount of flow "
                        "multiplied by how much the coolant warmed up is the heat "
                        "being carried away, the same conservation law this twin's "
                        "trace enforces. So the sensors also work as a power meter for "
                        "each bay."
                    ),
                    expert=(
                        "Flow and supply/return temperature per bay, at commissioning "
                        "and in steady state, because a rack-level reading hides a "
                        "blocked branch. Flow times delta-T is heat, so the probes are "
                        "also a per-bay power meter."
                    ),
                ),
            ),
            CatalogOption(
                id="sens-leak",
                name="Rope leak sensors + drip trays",
                summary="Moisture-sensing cable along manifolds and under fittings.",
                details=L(
                    standard=(
                        "Rope sensors — "
                        + term("rope sensor", "cables that alarm when any point along their length gets wet")
                        + " — run the manifolds and every "
                        "tray. Response policy is graded: a damp QD raises a "
                        "ticket; a wet manifold rope can trip the branch "
                        "valves. The design assumption is not that leaks never "
                        "happen but that they are found while they are still "
                        "droplets."
                    ),
                    novice=(
                        "A rope sensor is a cable that raises an alarm when any point "
                        "along its length gets wet. These cables run along the "
                        "manifolds and through every drip tray. What happens next "
                        "depends on where the water is. A damp quick disconnect raises "
                        "a ticket for someone to look at. A wet rope on a manifold can "
                        "close the valves on the branches. Nobody designing the rack "
                        "assumes leaks will never happen. The assumption is that they "
                        "will be found while they are still droplets."
                    ),
                    expert=(
                        "Rope sensors along manifolds and trays with a graded "
                        "response: a damp QD raises a ticket, a wet manifold rope can "
                        "trip branch valves. Designed to find leaks at droplet scale, "
                        "not to assume none."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Rack power",
        blurb=L(
            standard=(
                "The other half of the same number: every watt the busbar "
                "delivers, the loop must remove. Power and cooling are sized "
                "as a matched pair."
            ),
            novice=(
                "Power and cooling are two sides of one figure. Every watt of "
                "electricity the rack's power rail delivers turns into heat, "
                "and the coolant loop has to carry every one of those watts "
                "away. So the two are sized together, as a matched pair."
            ),
            expert=(
                "Busbar watts in equal loop watts out; power and cooling are "
                "sized as a pair."
            ),
        ),
        limits="ORv3 shelf-fed DC busbar · 33–264 kW envelopes",
        region_ids=["power-shelf"],
        options=[
            CatalogOption(
                id="pow-orv3",
                name="ORv3 power shelves + DC busbar",
                summary="Centralized rectification feeding a full-height busbar.",
                details=L(
                    standard=(
                        "As in the XE9712 twin: power shelves rectify facility "
                        "AC to DC once and a copper busbar distributes it to "
                        "every payload position, cutting conversion losses and "
                        "per-server supplies. In the thermal twin this region "
                        "is the *input* meter — the busbar wattage is, to the "
                        "watt, the heat load the CDU and door will see a few "
                        "seconds later."
                    ),
                    novice=(
                        "This works as it does in the XE9712 twin. Power shelves turn "
                        "the building's AC electricity into DC once, for the whole "
                        "rack, and a copper rail called the busbar carries it to every "
                        "position. That wastes less energy in conversion and means "
                        "servers do not each need their own power supplies. In this "
                        "twin, which is about heat, the region has one job: it is the "
                        "meter on the way in. The wattage on the busbar is, to the "
                        "watt, the heat that the CDU and the rear door will have to "
                        "deal with a few seconds later."
                    ),
                    expert=(
                        "As in the XE9712 twin: shelf rectification once, busbar "
                        "distribution, fewer conversion losses and no per-server "
                        "supplies. Here it is the input meter: busbar watts are, to "
                        "the watt, the heat the CDU and door see seconds later."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="facility",
        name="Facility integration",
        blurb=L(
            standard=(
                "Where the heat finally goes. The rack loop ends at a heat "
                "exchanger; what the building does with the warm water is a "
                "design choice."
            ),
            novice=(
                "Where the heat ends up. The rack's own coolant goes no "
                "further than a heat exchanger, where it hands its heat to the "
                "building's water. What the building then does with that warm "
                "water is a choice its designers make."
            ),
            expert=(
                "The loop ends at a heat exchanger; disposal of the warm water "
                "is a site design choice."
            ),
        ),
        limits="Facility water loop (TCS/FWS) required at the row",
        region_ids=["facility"],
        options=[
            CatalogOption(
                id="fac-tcs",
                name="Technology cooling loop connection",
                summary="The building-side water loop the CDU exchanges into.",
                details=L(
                    standard=(
                        "Data centers separate the technology cooling system "
                        "(TCS) — the clean, temperature-controlled loop that "
                        "visits the racks — from the facility water system "
                        "(FWS) that reaches cooling towers or dry coolers. The "
                        "CDU's plate exchanger is the boundary: rack coolant on "
                        "one side, TCS water on the other, heat crossing and "
                        "chemistry not. Site readiness for liquid cooling "
                        "mostly means getting this loop to the row."
                    ),
                    novice=(
                        "A data centre keeps two water systems apart. The technology "
                        "cooling system, TCS, is a clean loop held at a controlled "
                        "temperature, and it is the one that comes to the racks. The "
                        "facility water system, FWS, is the one that goes out to "
                        "cooling towers or dry coolers. The plate heat exchanger "
                        "inside the CDU is where the rack meets the building. Rack "
                        "coolant is on one side of the plates and TCS water on the "
                        "other. Heat passes across, and the liquids and their "
                        "chemistry stay on their own sides. For most sites, getting "
                        "ready for liquid cooling mainly means bringing this loop to "
                        "the row of racks."
                    ),
                    expert=(
                        "TCS is the clean, temperature-controlled loop at the racks; "
                        "FWS reaches towers or dry coolers. The CDU plate exchanger is "
                        "the boundary: heat crosses, chemistry does not. Site "
                        "readiness is mostly getting TCS to the row."
                    ),
                ),
            ),
            CatalogOption(
                id="fac-reuse",
                name="Heat reuse / warm-water economization",
                summary="Treat 264 kW of warm water as a product, not a waste stream.",
                details=L(
                    standard=(
                        "Direct liquid cooling runs happily with warm supply "
                        "water — often 30–40 °C — which means the return is "
                        "warm enough to matter: district-heating feeds, office "
                        "heating, or dry coolers that dissipate to outdoor air "
                        "for a fraction of a chiller's energy. At AI-factory "
                        "scale the difference between rejecting and reusing a "
                        "megawatt of heat shows up on both the power bill and "
                        "the sustainability report."
                    ),
                    novice=(
                        "Chips cooled directly by liquid do not need cold water. "
                        "Supply water at 30 to 40 °C is often fine, and that means the "
                        "water coming back is warm enough to be useful. It can feed a "
                        "district-heating network, heat offices, or go to dry coolers, "
                        "which release the heat to outdoor air for a fraction of the "
                        "energy a chiller uses. At the scale of an AI factory, the "
                        "difference between throwing away a megawatt of heat and "
                        "reusing it shows up twice: on the power bill and in the "
                        "sustainability report."
                    ),
                    expert=(
                        "Warm-water DLC, often 30–40 °C supply, gives a return warm "
                        "enough for district heating, office heating, or dry coolers "
                        "at a fraction of chiller energy. At megawatt scale, reuse "
                        "shows on the power bill and the sustainability report."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="payload",
        name="IT payload",
        blurb=L(
            standard=(
                "What the loop exists to cool. The bays are drawn generic "
                "because the loop does not care — to the cooling system, every "
                "payload is heat."
            ),
            novice=(
                "The computers the loop is there to cool. The diagram draws "
                "the bays without saying what is in them, and that is "
                "deliberate. The cooling system does not need to know. "
                "Whatever is installed, all it has to deal with is the heat."
            ),
            expert=(
                "The heat source. Bays are drawn generic: to the loop, payload "
                "is heat."
            ),
        ),
        limits="Any DLC-fitted Dell payload; the loop sees only watts",
        region_ids=_BAY_REGIONS,
        options=[
            CatalogOption(
                id="pay-xe9712",
                name="PowerEdge XE9712 (GB200 NVL72)",
                summary="The rack-scale AI system — this repo's tenth twin — as payload.",
                details=L(
                    standard=(
                        "The XE9712's 72 liquid-cooled Blackwell GPUs are "
                        "exactly the payload class the IR7000 and PowerCool "
                        "exist for; its power-on trace even interlocks on this "
                        "twin's verify phase (liquid before silicon). Run the "
                        "two twins side by side for the full picture: that "
                        "twin's 120 kW is this twin's 120 kW, seen from the "
                        "other side of the cold plate."
                    ),
                    novice=(
                        "The XE9712 is a whole rack sold as one AI system, with 72 "
                        "liquid-cooled Blackwell GPUs. It is exactly the kind of "
                        "equipment the IR7000 and PowerCool were made for. Its twin "
                        "and this one are connected. When the XE9712 twin powers on, "
                        "it waits at a step called liquid before silicon, and what it "
                        "is waiting for is this twin's verify phase, the check that "
                        "coolant is flowing everywhere. Run the two side by side to "
                        "see the whole picture. The 120 kW that twin draws as "
                        "electricity is the 120 kW this twin removes as heat. It is "
                        "the same figure seen from the other side of the cold plate."
                    ),
                    expert=(
                        "72 liquid-cooled Blackwell GPUs: the payload class the IR7000 "
                        "and PowerCool exist for. Its power-on trace interlocks on "
                        "this twin's verify phase (liquid before silicon). That twin's "
                        "120 kW is this twin's 120 kW, seen from the other side of the "
                        "cold plate."
                    ),
                ),
            ),
            CatalogOption(
                id="pay-xe9685l",
                name="PowerEdge XE9685L (dense GPU nodes)",
                summary="4U liquid-cooled nodes — up to 96 GPUs per 19-inch IR5000 rack.",
                details=L(
                    standard=(
                        "The XE9685L packs two AMD EPYC CPUs and eight NVIDIA "
                        "GPUs into a liquid-cooled 4U node; Dell's density "
                        "claim is up to 96 GPUs per rack, in the 19-inch "
                        "IR5000 rather than the 21-inch IR7000 (Dell AI "
                        "Factory announcement, November 2024). Where the "
                        "XE9712 is one integrated NVL72 system, XE9685L racks "
                        "are configure-to-order — a reminder that the loop "
                        "serves whatever the site racks, one bay at a time."
                    ),
                    novice=(
                        "The XE9685L is a liquid-cooled server 4U tall, where a U is "
                        "one unit of rack height. It holds two AMD EPYC processors and "
                        "eight NVIDIA GPUs. Dell says up to 96 GPUs fit in one rack, "
                        "and the rack in that claim is the 19-inch IR5000, not the "
                        "21-inch IR7000 (Dell AI Factory announcement, November 2024). "
                        "The XE9712 is one integrated system that fills a rack. "
                        "XE9685L racks are put together to each customer's order. That "
                        "is a reminder that the loop cools whatever the site installs, "
                        "one bay at a time."
                    ),
                    expert=(
                        "4U liquid-cooled node, two AMD EPYC CPUs and eight NVIDIA "
                        "GPUs; up to 96 GPUs per rack in the 19-inch IR5000, not the "
                        "IR7000 (Dell AI Factory announcement, November 2024). "
                        "Configure-to-order where the XE9712 is one integrated NVL72: "
                        "the loop serves whatever is racked, bay by bay."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Monitoring & management",
        blurb=(
            "The loop is plant equipment with a service life measured in "
            "years; something has to watch it every hour of them."
        ),
        limits="Telemetry into the same planes the compute twins use",
        region_ids=["sensors", "cdu"],
        options=[
            CatalogOption(
                id="mgmt-ome",
                name="Dell OpenManage + CDU telemetry",
                summary="Pump, flow, temperature, and leak telemetry in the fleet view.",
                details=L(
                    standard=(
                        "The CDU and door controllers publish their telemetry — "
                        "pump speeds, flows, temperatures, leak status — into "
                        "Dell OpenManage Enterprise alongside the servers' own "
                        "BMC data, so the operator sees compute and cooling as "
                        "one system. The interlocks live here too: the rule "
                        "that no GPU powers on without verified coolant flow is "
                        "management-plane policy, enforced through the same "
                        "path."
                    ),
                    novice=(
                        "The controllers in the CDU and the rear door report what they "
                        "measure: pump speeds, flows, temperatures and whether any "
                        "leak sensor is wet. Those readings go into Dell OpenManage "
                        "Enterprise, alongside the health data each server's own "
                        "management controller (its BMC) reports. The operator "
                        "therefore sees the computers and their cooling as one system. "
                        "The safety rules are kept here too. The rule that no GPU may "
                        "power on until coolant flow has been verified is a policy in "
                        "this management software, and it is enforced through the same "
                        "route."
                    ),
                    expert=(
                        "CDU and door controllers publish pump, flow, temperature and "
                        "leak telemetry into OpenManage Enterprise beside the servers' "
                        "BMC data. The no-verified-flow, no-GPU-power interlock is "
                        "management-plane policy enforced on the same path."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-services",
                name="Dell liquid-cooling deployment services",
                summary="Site assessment, commissioning, and coolant lifecycle service.",
                details=L(
                    standard=(
                        "Most operators have never commissioned a hydraulic "
                        "system. Dell's services cover the site assessment "
                        "(can the floor take the weight, can the TCS reach the "
                        "row), the fill/degas/verify commissioning this twin's "
                        "trace walks through, and the ongoing coolant-chemistry "
                        "and filter service — the plant-maintenance habits that "
                        "IT organizations are still acquiring."
                    ),
                    novice=(
                        "Most IT teams have never set up a system of pumps and pipes. "
                        "Dell's services cover three stages. First, a site assessment: "
                        "can the floor carry the weight, and can the building's "
                        "cooling water reach the row? Second, commissioning, which is "
                        "the sequence this twin's trace walks through: fill the loop, "
                        "remove the air from it, and verify the flow. Third, ongoing "
                        "care of the coolant and the filters. These are the habits of "
                        "a plant room, and IT organizations are still learning them."
                    ),
                    expert=(
                        "Site assessment (floor loading, TCS reach), the "
                        "fill/degas/verify commissioning this twin traces, and ongoing "
                        "coolant-chemistry and filter service."
                    ),
                ),
            ),
        ],
    ),
]
