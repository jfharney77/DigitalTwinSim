"""Use-case build sheets for the SmartFabric Manager twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). The deployments are representative, not named
customers, and their sizes and timings are illustrative."""

from __future__ import annotations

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
            (
                "Sixty-four eight-GPU servers arrive in a fortnight. The "
                "back-end network that joins them is rail-optimized: each "
                "server has eight network ports, and port N of every "
                "server must land on leaf N. That is several hundred "
                "cables with one right answer each, pulled by a "
                "contractor from a spreadsheet. A fabric like this fails "
                "quietly when one rail is crossed: jobs run, and run "
                "slowly."
            ),
            (
                "The team starts from Dell's 512-GPU rail-optimized "
                "blueprint, exports it, adjusts the inventory sheets to "
                "the servers on order, and imports it as their own. They "
                "create the infrastructure with a dozen values. The "
                "manager derives the switch configurations, discovers the "
                "switches as they are racked, and validates the cabling "
                "against the blueprint before anything is pushed. This is "
                "the trace on this twin's first page at a larger size."
            ),
            (
                "What the manager cannot do is pull a cable. Every "
                "mismatch it reports is a walk to a rack. The gain is "
                "that the walk happens during bring-up, with a list, and "
                "not three weeks later with a performance complaint and "
                "no list. Dell's spec sheet adds that RoCEv2, the PFC "
                "watchdog and dynamic load balancing are configured for "
                "a GPU fabric without being asked for."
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
            (
                "The first site was built by the engineer who designed "
                "it. The second was built from her notes. By the fourth, "
                "the sites differ in ways nobody chose: a different "
                "numbering scheme here, a missing time server there. "
                "Each difference is small and each one makes a fault at "
                "one site harder to recognise from experience at "
                "another."
            ),
            (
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
            (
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
            (
                "A leaf switch's power stage fails at two in the "
                "morning. The rack loses half its uplink capacity at "
                "the front end and stays up on the leaf's partner. The "
                "spare is on a shelf, factory fresh. In a hand-built "
                "network the next question is where the dead switch's "
                "configuration is, and whether the copy is current."
            ),
            (
                "Here the configuration was never authored on the "
                "switch, so there is nothing to recover from it. Dell's "
                "spec sheet says SFM replaces a faulty switch by "
                "restoring the old switch's configuration onto the new "
                "unit automatically. The technician racks the spare and "
                "moves the cables across. The manager discovers the new "
                "unit and writes it the configuration it holds for that "
                "position in the fabric."
            ),
            (
                "Moving a dozen cables at night is exactly when two get "
                "crossed. Running cabling validation after the swap, "
                "before the leaf is returned to service, is this twin's "
                "recommendation and its trace in miniature; Dell's "
                "pages do not say whether the replacement workflow "
                "includes that check. Bringing the switch to the "
                "fabric's software version first is the image-"
                "management feature."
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
