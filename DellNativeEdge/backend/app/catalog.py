"""Capability catalog for the NativeEdge twin — backend data, not frontend
code, exactly like the other twins. Categories map onto the architecture
diagram via ``region_ids`` so the UI can light up where a capability lives.
Copy is written for a technically skilled reader new to edge operations:
vocabulary (zero-touch provisioning, attestation, blueprint, ISV, "day 2",
private 5G) is spelled out on first use. Counts are illustrative, anchored
to the Dell sources carried in anatomy.py."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_ENDPOINT_REGIONS = [f"endpoint-e{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="endpoints",
        name="Endpoint hardware",
        blurb=(
            "What actually sits at the site — chosen for the site's "
            "conditions, managed identically regardless."
        ),
        limits="Hundreds of sites per estate; one platform across all of them",
        region_ids=_ENDPOINT_REGIONS,
        options=[
            CatalogOption(
                id="poweredge-xr",
                name="PowerEdge XR-series servers",
                summary=(
                    "Short-depth, ruggedized servers built for closets, "
                    "cabinets, and vehicles rather than machine rooms."
                ),
                details=L(
                    standard=(
                        "The XR line is PowerEdge re-engineered for places "
                        "that are not datacenters: short chassis for wall "
                        "cabinets and vehicle racks, wider temperature and "
                        "dust tolerances, filtered bezels. An XR5610 in a "
                        "trackside garage or an XR7620 in a substation (both "
                        "on Dell's supported-endpoint list) runs "
                        "the same iDRAC-style management the R760 twin "
                        "shows — the difference is that nobody is ever "
                        "there, which is the gap this platform fills."
                    ),
                    novice=(
                        "The XR line is Dell's PowerEdge server rebuilt for places that "
                        "are not data centres. The case is short from front to back so "
                        "it fits in a wall cabinet or a rack in a vehicle. It copes "
                        "with a wider range of temperatures and with dust, and the "
                        "front panel has a filter. Dell's list of supported devices "
                        "includes the XR5610 and the XR7620, which might sit in a "
                        "garage beside a race track or in an electrical substation. "
                        "These servers are managed through the same kind of built-in "
                        "management controller that the R760 twin shows. The difference "
                        "is that nobody is ever standing next to them, and that is the "
                        "gap this platform fills."
                    ),
                    expert=(
                        "PowerEdge for non-datacenter sites: short chassis, wider "
                        "temperature and dust tolerance, filtered bezels. XR5610 and "
                        "XR7620 are on Dell's supported-endpoint list, with iDRAC-style "
                        "management as in the R760 twin, and nobody on site."
                    ),
                ),
            ),
            CatalogOption(
                id="gateways",
                name="Edge gateways",
                summary=(
                    "Small fanless boxes that translate operational "
                    "equipment — sensors, PLCs, cameras — into IT."
                ),
                details=L(
                    standard=(
                        "Gateways sit at the boundary between operational "
                        "technology (the plant's sensors, controllers, and "
                        "cameras, speaking industrial protocols) and the IT "
                        "estate. They are numerous, cheap, and installed by "
                        "whoever is wiring the site — which makes zero-touch "
                        "onboarding more valuable per box here than "
                        "anywhere else in the catalog."
                    ),
                    novice=(
                        "A gateway is a small box that sits between two worlds. On one "
                        "side is operational technology: "
                        + term(
                            "operational technology",
                            "the sensors, machine controllers and cameras that run a "
                            "plant",
                        )
                        + ", which talk to each "
                        "other in industrial languages of their own. On the other side "
                        "is the company's ordinary IT. The gateway translates between "
                        "them. A site has many gateways, they are cheap, and they are "
                        "installed by whoever is wiring the building, not by an IT "
                        "specialist. That is why setting them up with no technician "
                        "present is worth more for each gateway than for anything else "
                        "in this catalog."
                    ),
                    expert=(
                        "The OT/IT boundary: industrial protocols from sensors, "
                        "controllers and cameras on one side, the IT estate on the "
                        "other. Numerous, cheap and installed by whoever wires the "
                        "site, so zero-touch onboarding pays most per box here."
                    ),
                ),
            ),
            CatalogOption(
                id="workstations",
                name="Precision workstations & client devices",
                summary=(
                    "The estate is not only servers: engineering "
                    "workstations and desktops enroll the same way."
                ),
                details=L(
                    standard=(
                        "The estate has included client devices since the "
                        "2023 launch, which named Precision and OptiPlex "
                        "PCs alongside PowerEdge servers and Edge Gateways "
                        "— Precision workstations running local "
                        "inference (the Pro Max Plus twin's machine is "
                        "exactly this class), point-of-sale desktops, kiosk "
                        "hardware. One onboarding path and one blueprint "
                        "language across servers and clients is what keeps "
                        "an estate from becoming three estates."
                    ),
                    novice=(
                        "The platform has managed desktop computers as well as servers "
                        "since it launched in 2023. The launch named Dell's Precision "
                        "and OptiPlex PCs alongside PowerEdge servers and Edge "
                        "Gateways. In practice that means powerful Precision "
                        "workstations that run AI models on the spot (the machine in "
                        "the Pro Max Plus twin is one of these), the desktops behind "
                        "shop tills, and the computers inside public kiosks. All of "
                        "them join in the same way as a server, and all are described "
                        "in the same kind of blueprint. That is what stops one "
                        "collection of devices from turning into three collections that "
                        "each need their own tools."
                    ),
                    expert=(
                        "Client devices since the 2023 launch: Precision and OptiPlex "
                        "named beside PowerEdge and Edge Gateways. Local-inference "
                        "workstations (the Pro Max Plus class), point-of-sale desktops, "
                        "kiosks. One onboarding path and one blueprint language across "
                        "servers and clients."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Device identity & secure onboarding",
        blurb=(
            "The gate: a device exists to the platform only after it "
            "proves it is the machine Dell built."
        ),
        limits="Identity burned in at manufacture; attestation on first boot",
        region_ids=["identity"],
        options=[
            CatalogOption(
                id="secure-onboarding",
                name="Secure device onboarding",
                summary=(
                    "Cryptographic proof of hardware and firmware "
                    "integrity before anything is installed."
                ),
                details=L(
                    standard=(
                        "Every NativeEdge endpoint carries a cryptographic "
                        "identity created when Dell manufactured it. On "
                        "first boot the device presents that identity plus "
                        "measurements of its boot chain, and the platform "
                        "verifies both against factory records before the "
                        "device receives anything — no OS, no secrets, no "
                        "claim. Zero-touch provisioning without this step "
                        "would be an unauthenticated machine joining the "
                        "estate politely; the twin's trace dwells on "
                        "attestation for exactly that reason."
                    ),
                    novice=(
                        "Every NativeEdge device is given a secret digital identity "
                        "when Dell builds it, a kind of built-in passport that cannot "
                        "be copied. The first time the device is switched on, it shows "
                        "that identity to the platform. It also sends a set of "
                        "measurements, which are fingerprints of the software it ran "
                        "while starting up. The platform compares both with the records "
                        "Dell made at the factory. This check is called attestation. "
                        "Until it passes, the device is given nothing: no operating "
                        "system, no passwords, and no place in the company's collection "
                        "of devices. Without this step, setting a device up "
                        "automatically would mean letting an unknown machine join "
                        "simply because it asked. That is why the trace spends so long "
                        "on attestation."
                    ),
                    expert=(
                        "Factory-provisioned cryptographic identity. On first boot the "
                        "device presents it with boot-chain measurements; the platform "
                        "verifies both against factory records before releasing OS, "
                        "secrets or a claim. Without it, ZTP is an unauthenticated "
                        "join."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="orchestrator",
        name="The Orchestrator",
        blurb="One control plane for the whole estate — the product, singular.",
        limits="One Orchestrator per estate (HA-deployed); sites in the hundreds",
        region_ids=["orchestrator"],
        options=[
            CatalogOption(
                id="orchestrator-ha",
                name="NativeEdge Orchestrator (highly available)",
                summary=(
                    "The claiming, provisioning, reconciling brain — "
                    "deployed redundantly, off-site from every edge."
                ),
                details=L(
                    standard=(
                        "The Orchestrator claims attested devices, "
                        "provisions OS and runtime, reconciles sites "
                        "against blueprints, and drives every 'day 2' "
                        "operation — updates, certificate rotation, "
                        "decommissioning — from one place. It runs highly "
                        "available in a datacenter or cloud, never at the "
                        "edge sites themselves: the estate must survive "
                        "any single site, including the one the control "
                        "plane would have lived at."
                    ),
                    novice=(
                        "The Orchestrator is the central piece of software that runs "
                        "the whole collection of sites. It accepts each device once the "
                        "device has proved its identity. It installs the operating "
                        "system and the software that runs the applications. It keeps "
                        "comparing every site with its blueprint and fixes any "
                        "difference. It also does all the 'day 2' work, the jobs that "
                        "come after the first setup: updates, renewing security "
                        "certificates, and retiring old hardware. It runs as several "
                        "copies, so that one failing does not stop it, in a data centre "
                        "or a cloud. It never runs at one of the edge sites, because "
                        "the whole collection has to keep working when any single site "
                        "is lost, and that would include the site the Orchestrator "
                        "lived in."
                    ),
                    expert=(
                        "Claims attested devices, provisions OS and runtime, reconciles "
                        "sites against blueprints and drives day-2 operations (updates, "
                        "certificate rotation, decommissioning). HA in a datacenter or "
                        "cloud, never at an edge site: the estate must survive any "
                        "single site."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="blueprints",
        name="Blueprints & automation",
        blurb="Sites are described once, declaratively — then converged, forever.",
        limits="One blueprint per site class; edits roll out estate-wide",
        region_ids=["blueprint"],
        options=[
            CatalogOption(
                id="blueprints-declarative",
                name="Declarative site blueprints",
                summary=(
                    "The end state written down — apps, config, policy — "
                    "with the Orchestrator computing the steps."
                ),
                details=L(
                    standard=(
                        "A blueprint states what a class of site runs: "
                        "applications, configuration, security policy, "
                        "update windows. It is declarative — destination, "
                        "not driving directions — so the Orchestrator can "
                        "converge four hundred sites that are each in a "
                        "slightly different state. Estate-wide change is a "
                        "blueprint edit; per-site scripting is the thing "
                        "this exists to abolish."
                    ),
                    novice=(
                        "A blueprint is "
                        + term(
                            "blueprint",
                            "a written description of what one kind of site should be "
                            "running",
                        )
                        + ": which applications, which settings, which "
                        "security rules, and when updates are allowed. It is "
                        "declarative, which means "
                        + term(
                            "declarative",
                            "it describes the finished result and not the steps to "
                            "get there",
                        )
                        + ". Think of giving someone an address "
                        "instead of turn-by-turn directions. That lets the Orchestrator "
                        "work out the right steps for each site, which matters when "
                        "four hundred sites are each in a slightly different state. To "
                        "change every site, an engineer edits the blueprint once. "
                        "Writing a separate script for each site is exactly the work "
                        "this is meant to end."
                    ),
                    expert=(
                        "Per-site-class end state: applications, configuration, "
                        "security policy, update windows. Declarative, so the "
                        "Orchestrator converges four hundred sites from four hundred "
                        "starting states. Estate-wide change is one blueprint edit; no "
                        "per-site scripting."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="applications",
        name="Application catalog & workloads",
        blurb="The estate's app store: Dell-packaged, ISV, and your own containers.",
        limits="Deployed and updated by blueprint reference only",
        region_ids=["catalog"],
        options=[
            CatalogOption(
                id="catalog-apps",
                name="Catalog applications (Dell + ISV)",
                summary=(
                    "Packaged, validated workloads — from vision "
                    "inspection to point-of-sale — deployable by name."
                ),
                details=L(
                    standard=(
                        "The catalog carries Dell-packaged applications and "
                        "independent software vendors' (ISV) offerings, "
                        "validated to deploy on NativeEdge endpoints: "
                        "computer-vision inspection, retail point-of-sale, "
                        "manufacturing analytics. A blueprint references "
                        "them by name; the platform handles placement, "
                        "installation, and updates over the same pulled, "
                        "verified path as everything else."
                    ),
                    novice=(
                        "The catalog is a list of ready-made applications that have "
                        "been tested to install on NativeEdge devices. Some are "
                        "packaged by Dell. Others come from independent software "
                        "vendors (ISVs), which are other software companies. Examples "
                        "are software that inspects products with a camera, shop till "
                        "software, and software that analyses what a factory is doing. "
                        "A blueprint only has to name the application it wants. The "
                        "platform decides which device runs it, installs it and keeps "
                        "it updated. The device fetches the software itself and checks "
                        "that it is genuine, in the same way it receives everything "
                        "else."
                    ),
                    expert=(
                        "Dell-packaged and ISV applications validated on NativeEdge "
                        "endpoints: vision inspection, retail point-of-sale, "
                        "manufacturing analytics. Referenced by name in a blueprint; "
                        "placement, install and updates ride the same pulled, verified "
                        "path."
                    ),
                ),
            ),
            CatalogOption(
                id="customer-workloads",
                name="Customer containers & VMs",
                summary=(
                    "Your own software rides the same rails — the "
                    "platform is a runway, not a walled garden."
                ),
                details=L(
                    standard=(
                        "Most estates exist to run the customer's own "
                        "software — a team's telemetry pipeline, a bank's "
                        "branch stack, a race team's trackside ingest. "
                        "NativeEdge deploys customer containers and VMs "
                        "through the identical blueprint-and-catalog "
                        "motion, so 'ours' and 'bought' software share one "
                        "lifecycle, one security posture, and one update "
                        "path."
                    ),
                    novice=(
                        "Most companies set up edge sites to run software they wrote "
                        "themselves. A team might have its own system for collecting "
                        "measurements, a bank its own software for a branch, a racing "
                        "team its own program for taking in data beside the track. That "
                        "software is usually packaged as containers or as virtual "
                        "machines (VMs), two common ways of wrapping a program so that "
                        "it runs the same on any machine. NativeEdge installs these "
                        "through the same blueprint and catalog steps it uses for "
                        "bought software. So software a company wrote and software it "
                        "bought are installed, secured and updated in one and the same "
                        "way."
                    ),
                    expert=(
                        "Customer containers and VMs deploy through the identical "
                        "blueprint-and-catalog motion as catalog applications: one "
                        "lifecycle, one security posture, one update path for built and "
                        "bought software."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Zero Trust & policy",
        blurb="A box in a public branch is on hostile ground by default.",
        limits="Enforced per endpoint, declared per blueprint",
        region_ids=["policy"],
        options=[
            CatalogOption(
                id="zero-trust-edge",
                name="Zero Trust enforcement at the edge",
                summary=(
                    "Least privilege, verified workloads, no implicit "
                    "trust in the site's own network."
                ),
                details=L(
                    standard=(
                        "An edge device sits physically exposed — in a "
                        "branch anyone can walk into, a cabinet anyone "
                        "might open — so the platform assumes hostile "
                        "ground: workloads run least-privilege, only "
                        "verified software executes, traffic is encrypted, "
                        "and the site LAN earns nothing by being local. "
                        "The FortZero twin makes the whole argument; here "
                        "it is applied automatically, per endpoint, as "
                        "part of what the blueprint declares."
                    ),
                    novice=(
                        "An edge device sits where anyone might reach it: in a shop "
                        "branch that the public walks into, or in a cabinet that "
                        "somebody could open. So the platform treats every site as "
                        "unsafe ground. Each application is given only the permissions "
                        "it needs. Only software that has been checked is allowed to "
                        "run. Everything sent over the network is encrypted. A device "
                        "is not trusted just because it is plugged into the site's own "
                        "network. This approach is called Zero Trust, and the FortZero "
                        "twin explains it in full. Here it is switched on automatically "
                        "for every device, as part of what the blueprint says."
                    ),
                    expert=(
                        "Physically exposed endpoints, so hostile ground by default: "
                        "least-privilege workloads, verified software only, encrypted "
                        "traffic, no trust from the site LAN. The FortZero argument, "
                        "applied per endpoint by blueprint."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Networking & connectivity",
        blurb="Links are assumed to fail — the platform is built around it.",
        limits="Any WAN the site offers; interruption is the design case",
        region_ids=["network"],
        options=[
            CatalogOption(
                id="intermittent-wan",
                name="Intermittent-WAN operation",
                summary=(
                    "Resumable transfers and local autonomy: a dropped "
                    "link is Tuesday, not an incident."
                ),
                details=L(
                    standard=(
                        "Edge links — branch broadband, cellular, satellite "
                        "on a ship, whatever a race weekend offers — drop "
                        "constantly. Every platform transfer is therefore "
                        "resumable, every device pulls rather than being "
                        "pushed to, and workloads keep running through an "
                        "outage: the site needs the Orchestrator to "
                        "*change*, not to *be*. Substation estates take "
                        "this to its extreme — disconnection is by design, "
                        "not failure."
                    ),
                    novice=(
                        "The network links that edge sites use drop all the time. A "
                        "shop has ordinary broadband, a ship has a satellite link, some "
                        "sites rely on the mobile phone network, and a race weekend has "
                        "whatever the track provides. The platform is built for this. A "
                        "download that is cut off carries on from where it stopped "
                        "instead of starting again. Each device asks for what it needs "
                        "when it can, instead of waiting for the centre to reach in. "
                        "The applications at a site keep running while the link is "
                        "down. A site needs the Orchestrator in order to change, not in "
                        "order to keep working. Electrical substations take this "
                        "furthest: they are meant to run cut off from the network, so a "
                        "lost link there is normal and not a fault."
                    ),
                    expert=(
                        "Branch broadband, cellular, satellite: links drop constantly. "
                        "Transfers are resumable, devices pull, workloads run through "
                        "outages. The site needs the Orchestrator to change, not to be. "
                        "Substations are disconnected by design."
                    ),
                ),
            ),
            CatalogOption(
                id="private-5g",
                name="Private 5G & campus networks",
                summary=(
                    "For plants and venues where wiring is impossible "
                    "and Wi-Fi is not dependable enough."
                ),
                details=L(
                    standard=(
                        "Factories, ports, and venues increasingly run "
                        "private 5G — their own cellular network — for "
                        "coverage no cable plant can reach: moving "
                        "vehicles, temporary structures, hundred-acre "
                        "yards. To NativeEdge it is just another WAN the "
                        "endpoints cross; to the customer it is often the "
                        "thing that made an edge estate feasible at all."
                    ),
                    novice=(
                        "Private 5G is "
                        + term(
                            "private 5G",
                            "a mobile phone network that a company owns and runs for "
                            "itself",
                        )
                        + ". Factories, ports and large venues use one to "
                        "reach places no cable can: moving vehicles, temporary "
                        "buildings, and yards that cover a hundred acres. To NativeEdge "
                        "it is simply one more kind of long-distance link that the "
                        "devices use to reach the Orchestrator. To the customer it is "
                        "often the thing that made it possible to put computers at "
                        "those sites in the first place."
                    ),
                    expert=(
                        "Private 5G covers what no cable plant reaches: moving "
                        "vehicles, temporary structures, hundred-acre yards. To "
                        "NativeEdge, another WAN; to the customer, often what made the "
                        "estate feasible."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="observability",
        name="Observability & AIOps",
        blurb="NativeEdge deploys and enforces; the watching half closes the loop.",
        limits="Telemetry from every endpoint, streamed centrally",
        region_ids=["observability"],
        options=[
            CatalogOption(
                id="aiops-integration",
                name="CloudIQ / AIOps integration",
                summary=(
                    "Estate telemetry lands in the same observability "
                    "world the CloudIQ twin models."
                ),
                details=L(
                    standard=(
                        "Every endpoint streams health and lifecycle "
                        "telemetry to the operations center and onward to "
                        "AIOps tooling — Dell's CloudIQ/AIOps world, which "
                        "this repo twins separately. The division of labor "
                        "is clean and deliberate: NativeEdge is hands "
                        "(deploy, enforce, update), observability is eyes "
                        "(watch, predict, alert), and an unstaffed estate "
                        "needs both or it has neither."
                    ),
                    novice=(
                        "Every device keeps sending reports on its health and on what "
                        "stage of its life it has reached. The reports go to the "
                        "operations centre and on to AIOps tools, which are programs "
                        "that use AI to look for trouble in those reports. Dell's is "
                        "called CloudIQ, and it has its own twin in this collection. "
                        "The two halves have separate jobs. NativeEdge is the hands: it "
                        "installs software, applies the rules and delivers updates. The "
                        "monitoring side is the eyes: it watches, predicts problems and "
                        "raises alerts. A collection of sites with no staff needs both, "
                        "because either one alone is not enough."
                    ),
                    expert=(
                        "Endpoints stream health and lifecycle telemetry to the "
                        "operations center and on to CloudIQ/AIOps, twinned separately. "
                        "NativeEdge is hands (deploy, enforce, update); observability "
                        "is eyes (watch, predict, alert)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="edge-ai",
        name="Edge AI inference",
        blurb="The workload that made edge estates urgent: models near the data.",
        limits="Models retrained centrally, rolled out by blueprint",
        region_ids=_ENDPOINT_REGIONS + ["catalog"],
        options=[
            CatalogOption(
                id="inference-at-edge",
                name="Inference at the endpoint",
                summary=(
                    "Vision models on the line, analytics in the "
                    "garage — where latency and data gravity live."
                ),
                details=L(
                    standard=(
                        "The workload pattern that made edge estates "
                        "urgent: a camera model inspecting parts cannot "
                        "wait on a round trip to a cloud, and a race "
                        "weekend's telemetry is too heavy to ship raw. So "
                        "the model runs at the endpoint — on an XR server's "
                        "GPU or a discrete-NPU workstation (the Pro Max "
                        "Plus twin's machine) — and the *management* "
                        "problem becomes the hard one: retrain centrally, "
                        "then land the new model at every site without a "
                        "visit. That path is this platform's catalog-and-"
                        "blueprint motion, verbatim."
                    ),
                    novice=(
                        "This is the kind of work that made edge sites urgent. "
                        "Inference means using a trained AI model to make a decision, "
                        "such as whether a part on a production line has a defect. A "
                        "camera checking parts cannot wait for a picture to travel to a "
                        "distant cloud and back, and the measurements from a race "
                        "weekend are too large to send in raw form. So the model runs "
                        "on a device at the site: on the graphics processor of an XR "
                        "server, or on a workstation with a separate AI chip like the "
                        "machine in the Pro Max Plus twin. The hard part then becomes "
                        "management. The model is retrained in one central place, and "
                        "the new version has to reach every site without anyone "
                        "travelling there. That is exactly what this platform's catalog "
                        "and blueprints do."
                    ),
                    expert=(
                        "Latency and data gravity put the model at the endpoint, on an "
                        "XR server's GPU or a discrete-NPU workstation (the Pro Max "
                        "Plus class). The hard problem is management: retrain "
                        "centrally, land the model everywhere without a visit, by the "
                        "catalog-and-blueprint motion."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Services & validated designs",
        blurb="How estates actually start: designed once, then repeated.",
        limits="Validated per vertical — retail, manufacturing, energy",
        options=[
            CatalogOption(
                id="validated-designs",
                name="Validated designs & deployment services",
                summary=(
                    "Per-vertical reference builds so the first site is "
                    "engineered and the next 399 are copies."
                ),
                details=L(
                    standard=(
                        "Dell publishes validated designs for the common "
                        "verticals — retail, manufacturing, energy — pairing "
                        "endpoint hardware, blueprints, and catalog "
                        "workloads that are known to work together. The "
                        "engineering happens once, on the first site; every "
                        "subsequent site is a copy stamped out by the "
                        "zero-touch flow this twin's trace walks through. "
                        "That economics — design once, repeat cheaply — is "
                        "the business case under the whole platform."
                    ),
                    novice=(
                        "A validated design is "
                        + term(
                            "validated design",
                            "a recipe that Dell has already tested for one kind of "
                            "business",
                        )
                        + ", such as retail, manufacturing or "
                        "energy. It puts together the devices, the blueprints and the "
                        "catalog applications that are known to work with each other. "
                        "The engineering work is done once, for the first site. Every "
                        "site after that is a copy, made by the hands-off setup that "
                        "this twin's trace walks through. Design once and repeat "
                        "cheaply: that saving is the business reason for the whole "
                        "platform."
                    ),
                    expert=(
                        "Per-vertical reference builds (retail, manufacturing, energy) "
                        "pairing endpoints, blueprints and catalog workloads known to "
                        "work together. Engineered once; later sites are zero-touch "
                        "copies. That is the business case."
                    ),
                ),
            ),
        ],
    ),
]
