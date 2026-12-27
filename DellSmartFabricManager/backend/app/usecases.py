"""Use-case build sheets for the SmartFabric Manager twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). The deployments are representative, not named
customers, and their sizes and timings are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="gpu-pod-bring-up",
        title="Bringing up the back-end fabric for a 512-GPU pod",
        summary=(
            "A team with a delivery date for 64 GPU servers and a fabric "
            "that has to be proven before the first training job."
        ),
        narrative=[
            L(
                standard=(
                    "Sixty-four eight-GPU servers arrive in a fortnight. The "
                    "back-end network that joins them is rail-optimized: each "
                    "server has eight network ports, and port N of every "
                    "server must land on leaf N. That is several hundred "
                    "cables with one right answer each, pulled by a "
                    "contractor from a spreadsheet. A fabric like this fails "
                    "quietly when one rail is crossed: jobs run, and run "
                    "slowly."
                ),
                novice=(
                    "Sixty-four servers, each with eight GPUs, will arrive in two "
                    "weeks. The network that joins them is laid out in a strict "
                    "pattern. Each server has eight network ports, and the first "
                    "port of every server must go to the first leaf switch, the "
                    "second port to the second, and so on. That comes to several "
                    "hundred cables, each with exactly one right place, plugged "
                    "in by a contractor working from a spreadsheet. When one of "
                    "them is in the wrong place, a network like this does not "
                    "stop. Jobs still run. They just run slowly, and nothing says "
                    "why."
                ),
                expert=(
                    "Sixty-four eight-GPU servers in a fortnight on a "
                    "rail-optimized back end: port N of every server to leaf N, "
                    "several hundred cables pulled from a spreadsheet. A crossed "
                    "rail fails quietly: jobs run, slowly."
                ),
            ),
            L(
                standard=(
                    "The team starts from Dell's 512-GPU rail-optimized "
                    "blueprint, exports it, adjusts the inventory sheets to "
                    "the servers on order, and imports it as their own. They "
                    "create the infrastructure with a dozen values. The "
                    "manager derives the switch configurations, discovers the "
                    "switches as they are racked, and validates the cabling "
                    "against the blueprint before anything is pushed. This is "
                    "the trace on this twin's first page at a larger size."
                ),
                novice=(
                    "The team starts with Dell's ready-made design for 512 GPUs. "
                    "They save it out as a workbook, change the lists in it to "
                    "match the servers they have ordered, and load it back in as "
                    "their own design. They then create the network from it by "
                    "filling in about a dozen values. The manager works out the "
                    "settings for every switch. It finds the switches as they are "
                    "fitted into the racks. And before sending anything to them, "
                    "it checks the cables against the design. This is the same "
                    "sequence as the trace on this twin's first page, at a larger "
                    "size."
                ),
                expert=(
                    "From Dell's 512-GPU rail-optimized blueprint: export, adjust "
                    "the inventory sheets, import as user-defined, create the "
                    "infrastructure with a dozen values. The manager derives, "
                    "discovers switches as they are racked, and validates cabling "
                    "before any push. The trace, larger."
                ),
            ),
            L(
                standard=(
                    "What the manager cannot do is pull a cable. Every "
                    "mismatch it reports is a walk to a rack. The gain is "
                    "that the walk happens during bring-up, with a list, and "
                    "not three weeks later with a performance complaint and "
                    "no list. Dell's spec sheet adds that RoCEv2, the PFC "
                    "watchdog and dynamic load balancing are configured for "
                    "a GPU fabric without being asked for."
                ),
                novice=(
                    "The one thing the manager cannot do is move a cable. Every "
                    "wrongly placed cable it reports means a person walking to a "
                    "rack. The gain is in when that walk happens. It happens "
                    "while the network is being set up, with a list in hand. It "
                    "does not happen three weeks later, with a complaint that "
                    "things are slow and no list at all. Dell's spec sheet adds "
                    "that three features a GPU network needs, RoCEv2, the PFC "
                    "watchdog and dynamic load balancing, are set up without "
                    "anyone asking for them."
                ),
                expert=(
                    "The manager cannot pull a cable; each mismatch is a walk to "
                    "a rack. The walk happens at bring-up with a list, not weeks "
                    "later with a performance complaint. RoCEv2, the PFC watchdog "
                    "and dynamic load balancing are configured unasked, per the "
                    "spec sheet."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="sfm-appliance", qty=1,
                rationale="One appliance manages up to 192 switches by Dell's figure; this fabric has far fewer.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="bp-gpu-backend", qty=1,
                rationale="The 512-GPU rail-optimized design is the smallest leaf-and-spine GPU blueprint Dell lists.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="bp-user", qty=1,
                rationale="The inventory sheets are edited to the servers actually ordered; the original stays.",
            ),
            UseCaseItem(
                category_id="intent", option_id="create-infrastructure", qty=1,
                rationale="Fabric-wide values only; no per-switch field is filled in.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="ztp", qty=1,
                rationale="Switches are racked over several days and should come under management as they power up.",
            ),
            UseCaseItem(
                category_id="validation", option_id="cabling-validation", qty=1,
                rationale="Run after each batch of racks is cabled, and again after every fix.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="edit-and-deploy", qty=1,
                rationale="One push once validation passes on a current reading.",
            ),
        ],
        outcomes=[
            Stat(label="Values stated by a person", value="about a dozen (illustrative)"),
            Stat(label="Switches configured by hand", value="0"),
            Stat(label="Miswires found", value="during bring-up, as a list, before any configuration is pushed"),
            Stat(label="What stays manual", value="moving the cables"),
        ],
    ),
    UseCase(
        id="same-fabric-five-sites",
        title="The same front-end fabric at five sites",
        summary=(
            "An enterprise that wants five regional data halls to be "
            "the same network, not five networks that started alike."
        ),
        narrative=[
            L(
                standard=(
                    "The first site was built by the engineer who designed "
                    "it. The second was built from her notes. By the fourth, "
                    "the sites differ in ways nobody chose: a different "
                    "numbering scheme here, a missing time server there. "
                    "Each difference is small and each one makes a fault at "
                    "one site harder to recognise from experience at "
                    "another."
                ),
                novice=(
                    "The first site was built by the engineer who designed it. "
                    "The second was built from her notes. By the fourth, the "
                    "sites differ from one another in ways that nobody decided "
                    "on. One uses a different way of numbering things. Another is "
                    "missing a server that provides the time. Each difference is "
                    "small. But each one means that what the staff learned from a "
                    "fault at one site is less help in recognising the same fault "
                    "at another."
                ),
                expert=(
                    "Site one built by its designer, site two from her notes; by "
                    "the fourth, unchosen differences (a numbering scheme, a "
                    "missing time server) make faults harder to recognise across "
                    "sites."
                ),
            ),
            L(
                standard=(
                    "With SmartFabric Manager the design is a user-defined "
                    "blueprint made once from Dell's built-in front-end "
                    "blueprint: a routed leaf-and-spine fabric using BGP "
                    "EVPN with VXLAN. Each site is an infrastructure created "
                    "from that one blueprint with its own values. Dell's "
                    "spec sheet describes this as design once, deploy many "
                    "times across sites or fabrics, and says one manager "
                    "can run several fabrics across sites when the "
                    "out-of-band networks are connected."
                ),
                novice=(
                    "With SmartFabric Manager, the design is made once. The "
                    "company takes Dell's ready-made design for a general-purpose "
                    "network, built from leaf and spine switches with traffic "
                    "routed between them, and saves its own version. Each site's "
                    "network is then created from that one design, with that "
                    "site's own values filled in. Dell's spec sheet describes "
                    "this as designing once and deploying many times, at many "
                    "sites or for many networks. It also says a single manager "
                    "can run several networks at different sites, provided their "
                    "management networks are connected."
                ),
                expert=(
                    "One user-defined blueprint from Dell's built-in front-end "
                    "design (routed leaf-and-spine, BGP EVPN with VXLAN); each "
                    "site is an infrastructure created from it with its own "
                    "values. Design once, deploy many, and one manager across "
                    "sites when the OOB networks are connected."
                ),
            ),
            L(
                standard=(
                    "The sites still differ where they should: addresses, "
                    "names, AS numbers. They do not differ in structure, "
                    "because the structure was never retyped. A pipeline "
                    "can drive the same steps through the REST API, which "
                    "is where this twin meets the idea in the unbuilt "
                    "DellAutomationStudio spec: that twin would ask what "
                    "happens when a running estate drifts from its "
                    "description, and this one stops at the first faithful "
                    "build."
                ),
                novice=(
                    "The sites still differ where they ought to: in their "
                    "addresses, their names, and the numbers that identify their "
                    "switches to each other. They do not differ in how they are "
                    "built, because nobody typed the structure out again. An "
                    "automated system can carry out the same steps through the "
                    "manager's interface for programs. That is where this twin "
                    "touches the idea in this repo's unbuilt DellAutomationStudio "
                    "spec. That twin would ask what happens when a running "
                    "network drifts away from its description. This one stops at "
                    "the first accurate build."
                ),
                expert=(
                    "Sites differ in addresses, names and AS numbers, not in "
                    "structure, which was never retyped. A pipeline can drive the "
                    "steps over the REST API; the DellAutomationStudio spec would "
                    "take up drift, where this twin stops at the first faithful "
                    "build."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="sfm-appliance", qty=1,
                rationale="One manager for all five fabrics, reached over linked out-of-band networks.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="bp-frontend", qty=1,
                rationale="The starting point: Dell's front-end leaf-and-spine design.",
            ),
            UseCaseItem(
                category_id="blueprints", option_id="bp-user", qty=1,
                rationale="One edited copy, reused; five copies would be five designs.",
            ),
            UseCaseItem(
                category_id="intent", option_id="create-infrastructure", qty=5,
                rationale="One per site, each with its own names, pools and AS numbers.",
            ),
            UseCaseItem(
                category_id="validation", option_id="cabling-validation", qty=5,
                rationale="Each site is cabled by a different crew; each is checked against the same plan.",
            ),
            UseCaseItem(
                category_id="deployment", option_id="rest-api", qty=1,
                rationale="Sites two to five are created and deployed from a script.",
            ),
            UseCaseItem(
                category_id="monitoring", option_id="telemetry", qty=1,
                rationale="One view over five fabrics that are known to be structurally identical.",
            ),
        ],
        outcomes=[
            Stat(label="Blueprints maintained", value="1"),
            Stat(label="Fabrics deployed from it", value="5 (illustrative)"),
            Stat(label="Structural differences between sites", value="none that were not declared"),
        ],
    ),
    UseCase(
        id="leaf-fails-at-night",
        title="A leaf switch fails and is replaced before morning",
        summary=(
            "An operations team that has to swap a dead leaf without "
            "the engineer who configured it."
        ),
        narrative=[
            L(
                standard=(
                    "A leaf switch's power stage fails at two in the "
                    "morning. The rack loses half its uplink capacity at "
                    "the front end and stays up on the leaf's partner. The "
                    "spare is on a shelf, factory fresh. In a hand-built "
                    "network the next question is where the dead switch's "
                    "configuration is, and whether the copy is current."
                ),
                novice=(
                    "At two in the morning, part of the power circuitry in a leaf "
                    "switch fails. That rack loses half of its capacity to the "
                    "general-purpose network and keeps running on the failed "
                    "switch's partner. A spare switch is sitting on a shelf, just "
                    "as it came from the factory. In a network built by hand, the "
                    "next question would be where the dead switch's settings are "
                    "kept, and whether that copy is up to date."
                ),
                expert=(
                    "A leaf's power stage fails at 02:00; the rack loses half its "
                    "front-end uplink capacity and runs on the partner. The spare "
                    "is factory fresh. In a hand-built network the question is "
                    "where the configuration is and whether the copy is current."
                ),
            ),
            L(
                standard=(
                    "Here the configuration was never authored on the "
                    "switch, so there is nothing to recover from it. Dell's "
                    "spec sheet says SFM replaces a faulty switch by "
                    "restoring the old switch's configuration onto the new "
                    "unit automatically. The technician racks the spare and "
                    "moves the cables across. The manager discovers the new "
                    "unit and writes it the configuration it holds for that "
                    "position in the fabric."
                ),
                novice=(
                    "Here the settings were never written on the switch in the "
                    "first place, so there is nothing to rescue from it. Dell's "
                    "spec sheet says the manager replaces a faulty switch by "
                    "putting the old switch's settings onto the new one "
                    "automatically. The technician fits the spare into the rack "
                    "and moves the cables over. The manager finds the new switch "
                    "and sends it the settings it holds for that position in the "
                    "network."
                ),
                expert=(
                    "Nothing was authored on the switch, so nothing is recovered "
                    "from it. Per the spec sheet SFM restores the old "
                    "configuration onto the new unit; the technician racks the "
                    "spare and moves the cables, and the manager discovers it and "
                    "writes the configuration for that position."
                ),
            ),
            L(
                standard=(
                    "Moving a dozen cables at night is exactly when two get "
                    "crossed. Running cabling validation after the swap, "
                    "before the leaf is returned to service, is this twin's "
                    "recommendation and its trace in miniature; Dell's "
                    "pages do not say whether the replacement workflow "
                    "includes that check. Bringing the switch to the "
                    "fabric's software version first is the image-"
                    "management feature."
                ),
                novice=(
                    "Moving a dozen cables in the middle of the night is exactly "
                    "when two of them end up swapped. This twin recommends "
                    "running the cable check after the swap, before the switch is "
                    "put back into use. That is the twin's own trace on a small "
                    "scale. Dell's pages do not say whether the replacement "
                    "procedure includes that check. Bringing the new switch to "
                    "the same software version as the rest of the network, before "
                    "anything else, is a job for the image-management feature."
                ),
                expert=(
                    "Night cable moves are when pairs get crossed. Running "
                    "cabling validation after the swap and before return to "
                    "service is this twin's recommendation; Dell's pages do not "
                    "say the replacement workflow includes it. Matching the "
                    "fabric's software version first is image management."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="appliance", option_id="sfm-appliance", qty=1,
                rationale="It holds the intent, which is what makes the replacement a restore and not a rebuild.",
            ),
            UseCaseItem(
                category_id="lifecycle", option_id="switch-replacement", qty=1,
                rationale="The old switch's configuration is written to the new unit.",
            ),
            UseCaseItem(
                category_id="lifecycle", option_id="image-management", qty=1,
                rationale="The spare ships with whatever SONiC image it left the factory with.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="switch-discovery", qty=1,
                rationale="The new unit has to be found before it can be written to.",
            ),
            UseCaseItem(
                category_id="validation", option_id="cabling-validation", qty=1,
                rationale="Every cable on the leaf was just moved by hand.",
            ),
        ],
        outcomes=[
            Stat(label="Configuration retyped", value="none"),
            Stat(label="Who can do the swap", value="whoever is on site with the spare"),
            Stat(label="Check before return to service", value="cabling validation (this twin's recommendation)"),
        ],
    ),
]
