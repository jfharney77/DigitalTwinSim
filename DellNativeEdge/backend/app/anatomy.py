"""Platform-architecture data: the Dell NativeEdge platform, annotated.

Like the CloudIQ twin, the subject is software, so the "anatomy" is an
architecture diagram — regions in a normalized coordinate space the
frontend renders as SVG, flow running left to right: the edge estate (many
identical endpoints, deliberately drawn as a uniform band) → the WAN → the
secure-onboarding gate → the NativeEdge Orchestrator (central and singular
— the biggest block in the drawing, because one control plane is the whole
product) → blueprints and the application catalog → policy and
observability. Geometry is stylized — favor a correct mental model over
architectural completeness (project scope guardrail).

The geometry carries the lesson the way Exascale's does: an estate is one
building block repeated (``test_anatomy.py`` pins the endpoint band as
uniform, N ≥ 4), and everything that makes the estate manageable sits on
the far side of a WAN from it — nothing on the left edge ever has a
person standing next to it.
"""

from __future__ import annotations

from .leveling import L
from .models import PlatformMap, PlatformRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
PLATFORM_ILLO = Photo(
    url="/nativeedge-platform.svg",
    caption=(
        "The NativeEdge platform, schematically: a uniform band of edge "
        "endpoints behind a WAN, the secure-onboarding gate, the singular "
        "Orchestrator, and the blueprint/catalog/policy/observability "
        "plane that manages the estate without anyone on site."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_ENDPOINT_DESC = L(
    standard=(
        "One edge endpoint — a PowerEdge XR-class server, gateway, or "
        "workstation. The four endpoints drawn here are the devices delivered "
        "to one site with no IT staff (a branch, a line, a substation, a "
        "trackside garage), and an estate is hundreds of sites like it. Drawn "
        "identical to its neighbours on "
        "purpose: an estate is one building block repeated, and everything "
        "that makes four hundred of these manageable — identity burned in at "
        "manufacture, outbound-only onboarding, pulled software — is designed "
        "so that no person ever stands next to this box after the day it was "
        "plugged in."
    ),
    novice=(
        "One device at the edge of the network, meaning out at a site and "
        "not in a data centre. It may be a rugged PowerEdge XR server, a "
        "gateway or a workstation. The four devices drawn here are the "
        "ones delivered to a single site that has no IT staff, such as a "
        "shop branch, a production line, an electrical substation or a "
        "garage beside a race track. A company has hundreds of sites like "
        "it. Each device is drawn the same as the ones next to it on "
        "purpose, because the whole collection is one building block "
        "repeated. Three things make four hundred of them manageable: an "
        "identity put in at the factory, a first connection that the "
        "device itself makes outward, and software that the device "
        "fetches for itself. All three exist so that nobody ever has to "
        "stand next to this box after the day it was plugged in."
    ),
    expert=(
        "One edge endpoint: XR-class server, gateway or workstation. "
        "Four drawn for one unstaffed site; an estate is hundreds. "
        "Identical by design: factory identity, outbound-only "
        "onboarding and pulled software mean no hands after install."
    ),
)


def _endpoint(idx: int, y: float) -> PlatformRegion:
    return PlatformRegion(
        id=f"endpoint-e{idx}", kind="endpoint", label=f"Device {idx}",
        x=0, y=y, w=14, h=12, description=_ENDPOINT_DESC,
    )


ANATOMY = PlatformMap(
    id="nativeedge",
    name="Dell NativeEdge",
    vendor="Dell Technologies",
    form_factor="Edge operations software platform",
    generation="NativeEdge 2.x–3.x (renamed Dell Distributed Private Cloud, May 2026)",
    year=2024,
    width=100,
    height=58,
    overview=L(
        novice=(
            "This is a control system for computers that live far from any "
            "IT department — in shops, factories, substations, race-weekend "
            "garages. The band of identical boxes on the left is one site: "
            "four edge computers delivered to a place with no technician. "
            "The whole estate is that site repeated hundreds of times. "
            "Everything else in the picture exists "
            "so that nobody ever has to visit those sites. When a new box is "
            "plugged in, it proves to the identity gate that it really is "
            "the machine Dell built, and then the big block in the middle — "
            "the Orchestrator — takes over: it decides what the site should "
            "run from a written-down plan, installs everything over the "
            "network, applies the security rules, and watches the result. "
            "The only thing a person at the site does is plug the devices "
            "into power and the network, at the far left. The plan itself "
            "is written once, centrally, for every site."
        ),
        plain=(
            "Dell NativeEdge is an edge-operations platform: it manages "
            "estates of servers, gateways, and workstations deployed "
            "outside any datacenter. The diagram reads left to right — a "
            "uniform band of endpoints (four devices at one site; an "
            "estate is that building block repeated), the WAN, the secure-onboarding gate where a device "
            "cryptographically proves it is the machine Dell built, the "
            "singular Orchestrator that claims devices and reconciles them "
            "against declarative blueprints, then the application catalog, "
            "Zero Trust policy, and observability. The design premise: no "
            "site has IT staff, so the only on-site human action is power "
            "and a network cable; vouchers and blueprints are handled "
            "centrally, once."
        ),
        standard=(
            "Dell NativeEdge is Dell's edge operations software platform "
            "(2023; 2.0 in 2024; renamed Dell Distributed Private Cloud "
            "in May 2026): it manages estates of servers, gateways, "
            "workstations, and desktops deployed outside the datacenter — "
            "factory floors, retail branches, substations, ships, "
            "trackside garages. The diagram reads left to right. The "
            "endpoint band is four devices at one site, drawn uniform on "
            "purpose: an estate is one building block repeated, at "
            "hundreds of sites that have no IT staff, "
            "which is the premise everything else answers. Behind the WAN "
            "sits the secure-onboarding gate — a device wakes, proves "
            "cryptographically that it is the machine Dell built, and "
            "only then exists to the platform — and the NativeEdge "
            "Orchestrator, drawn central and singular because one "
            "control plane claiming, provisioning, and reconciling the "
            "whole estate is the product. To its right, the declarative "
            "blueprints that state what each site-class runs, the "
            "application catalog that supplies it, and the Zero Trust "
            "policy and observability planes that keep it honest. The "
            "trace on the first tab walks one site through all of it "
            "with exactly one on-site human action; the central work, "
            "loading ownership vouchers and authoring blueprints, is "
            "done once for the estate."
        ),
        technical=(
            "Edge operations platform: uniform endpoint band (four "
            "devices at one site drawn; estates are hundreds of sites) "
            "→ WAN → secure device onboarding "
            "(manufacture-time identity + measured boot) → singular "
            "Orchestrator (claim, provision, blueprint reconciliation) → "
            "catalog / Zero Trust policy / observability. Phase order "
            "crated → power → attest → onboard → provision → blueprint → "
            "workload → managed. Held by the twin's tests: on-site "
            "human acts peak at one (power phase) and onboarding never "
            "adds another; nothing runs and no endpoint counts as "
            "online before trust is established; trust is never "
            "revoked; the Orchestrator is never in the endpoint "
            "count; endpoints light in lockstep; attestation is the "
            "longest stage. Geometry pinned: endpoint band uniform, Orchestrator "
            "singular/largest/central, estate strictly left of control."
        ),
        expert=(
            "Zero-touch estate platform over FDO (FIDO Device Onboard). "
            "One site of four devices drawn. One on-site act per site; "
            "nothing runs before attestation; trust never revoked; "
            "Orchestrator never counted as an endpoint; devices move in "
            "lockstep; attestation is the longest stage. Geometry: "
            "uniform endpoint band, singular central Orchestrator, "
            "estate left / control right."
        ),
    ),
    regions=[
        _endpoint(1, 1),
        _endpoint(2, 15),
        _endpoint(3, 29),
        _endpoint(4, 43),
        PlatformRegion(
            id="network", kind="network", label="WAN",
            x=16, y=1, w=8, h=54,
            description=L(
                standard=(
                    "The wide-area network between the sites and the "
                    "Orchestrator — broadband at a branch, private 5G at a "
                    "plant, satellite on a ship, whatever a race weekend "
                    "offers. It is drawn as a band the whole estate must "
                    "cross because its properties shape the platform: links "
                    "are intermittent by design, so every transfer is "
                    "resumable, every device pulls rather than being pushed "
                    "to, and nothing assumes the connection stays up."
                ),
                novice=(
                    "This is the long-distance network between the sites and the "
                    "Orchestrator. It might be ordinary broadband at a shop, a "
                    "private mobile network at a factory, a satellite link on a "
                    "ship, or whatever a race weekend provides. It is drawn as a "
                    "tall band that every device has to cross, because the way it "
                    "behaves shapes the whole platform. These links are expected to "
                    "drop. So a download that is interrupted carries on from where "
                    "it stopped, each device asks for what it needs instead of "
                    "waiting to be sent it, and nothing is built on the idea that "
                    "the connection will stay up."
                ),
                expert=(
                    "The WAN between sites and the Orchestrator: branch broadband, "
                    "private 5G, satellite. Intermittent by design, so transfers "
                    "are resumable, devices pull, and nothing assumes the link "
                    "stays up."
                ),
            ),
        ),
        PlatformRegion(
            id="identity", kind="identity", label="Secure onboarding",
            x=26, y=20, w=12, h=16,
            description=L(
                standard=(
                    "The gate every device passes exactly once: secure "
                    "device onboarding. A NativeEdge endpoint carries a "
                    "cryptographic identity burned in at manufacture, and on "
                    "first boot it proves — via that identity and "
                    "measurements of its own boot chain — that it is the "
                    "unmodified machine Dell built and shipped. Until the "
                    "proof lands, the platform gives it nothing. This is the "
                    "iDRAC twin's hardware root of trust, made the entry "
                    "ticket to an entire estate."
                ),
                novice=(
                    "This is the gate that every device goes through exactly once. "
                    "Each NativeEdge device has a secret digital identity that was "
                    "put into it at the factory and cannot be copied. The first "
                    "time it is switched on, it uses that identity, together with "
                    "fingerprints of the software it ran while starting up, to "
                    "prove that it is the same machine Dell built and shipped and "
                    "that nobody has changed it. Until that proof arrives, the "
                    "platform gives the device nothing at all. The iDRAC twin shows "
                    "the same idea inside one server, where it is called a hardware "
                    "root of trust. Here it is the entry ticket to a whole "
                    "collection of sites."
                ),
                expert=(
                    "Secure device onboarding, passed once: a factory-burned "
                    "cryptographic identity plus boot-chain measurements prove an "
                    "unmodified Dell-built machine before the platform releases "
                    "anything. The iDRAC twin's hardware root of trust, as estate "
                    "admission."
                ),
            ),
        ),
        PlatformRegion(
            id="orchestrator", kind="orchestrator", label="NativeEdge Orchestrator",
            x=42, y=12, w=20, h=34,
            description=L(
                standard=(
                    "The platform's center of gravity, drawn as the biggest "
                    "block in the diagram because one control plane is the "
                    "product: the Orchestrator claims attested devices into "
                    "the estate, provisions their OS and runtime, reconciles "
                    "every site against its blueprint, rolls out updates, and "
                    "retires hardware at end of life — for hundreds of sites, "
                    "from one place, over links assumed to be unreliable. It "
                    "is the answer to the question the endpoint band poses: "
                    "how do you operate four hundred sites that have no "
                    "operators?"
                ),
                novice=(
                    "This is the centre of the platform. It is the biggest block in "
                    "the picture because having one place that controls everything "
                    "is what the product is. The Orchestrator accepts devices into "
                    "the company's collection once they have proved their identity. "
                    "It installs their operating system and the software that runs "
                    "applications. It keeps comparing every site with its blueprint "
                    "and corrects any difference. It sends out updates, and it "
                    "retires hardware at the end of its life. It does all of this "
                    "for hundreds of sites from one place, over network links that "
                    "are expected to fail. It answers the question the column of "
                    "devices on the left raises: how do you run four hundred sites "
                    "that have nobody to run them?"
                ),
                expert=(
                    "The single control plane: claims attested devices, provisions "
                    "OS and runtime, reconciles each site against its blueprint, "
                    "rolls out updates and retires hardware, for hundreds of sites "
                    "over unreliable links."
                ),
            ),
        ),
        PlatformRegion(
            id="blueprint", kind="blueprint", label="Blueprints",
            x=66, y=1, w=16, h=15,
            description=L(
                standard=(
                    "Declarative site definitions: what a site of each class "
                    "runs — applications, configuration, policy, update "
                    "windows — written once by an engineer who will never "
                    "visit. A blueprint states the end state, not the steps; "
                    "the Orchestrator computes whatever this particular site "
                    "needs to converge, which is the only approach that "
                    "survives four hundred sites in four hundred slightly "
                    "different states."
                ),
                novice=(
                    "A blueprint is a written description of what one kind of site "
                    "should run: its applications, its settings, its security rules "
                    "and the times when updates are allowed. An engineer who will "
                    "never visit the site writes it once. A blueprint describes the "
                    "finished result and not the steps to reach it. The "
                    "Orchestrator works out whatever steps a particular site needs "
                    "to get there. With four hundred sites that are each in a "
                    "slightly different state, that is the only approach that keeps "
                    "working."
                ),
                expert=(
                    "Declarative per-class site definitions: applications, "
                    "configuration, policy, update windows. End state, not steps; "
                    "the Orchestrator computes each site's convergence."
                ),
            ),
        ),
        PlatformRegion(
            id="catalog", kind="catalog", label="App catalog",
            x=66, y=20, w=16, h=15,
            description=L(
                standard=(
                    "The application catalog: Dell-packaged software, "
                    "independent software vendors' offerings, and the "
                    "customer's own containers, all deployable by blueprint "
                    "reference. It is the estate's app store — a "
                    "computer-vision inspection model, a point-of-sale "
                    "stack, a telemetry pipeline — and the same catalog "
                    "path that installs a workload also updates it, which "
                    "is how a centrally retrained model reaches every site "
                    "without a single visit."
                ),
                novice=(
                    "The application catalog is like an app store for the company's "
                    "sites. It holds software packaged by Dell, software from "
                    "independent software vendors (other software companies) and "
                    "the customer's own programs, packaged as containers so they "
                    "run the same on any device. A blueprint installs any of them "
                    "just by naming it. The catalog might hold a model that "
                    "inspects products by camera, the software for shop tills, or a "
                    "system that collects measurements. The same route that "
                    "installs an application also updates it. That is how an AI "
                    "model that was retrained in one central place reaches every "
                    "site without anyone travelling."
                ),
                expert=(
                    "Dell-packaged, ISV and customer containers, deployable by "
                    "blueprint reference. The path that installs a workload also "
                    "updates it, which is how a centrally retrained model reaches "
                    "every site with no visit."
                ),
            ),
        ),
        PlatformRegion(
            id="policy", kind="policy", label="Zero Trust policy",
            x=86, y=1, w=13, h=15,
            description=L(
                standard=(
                    "The security plane: Zero Trust policy enforced at every "
                    "endpoint — least-privilege workloads, verified software "
                    "only, encrypted traffic, no implicit trust in the "
                    "site's own network (a box in a public-facing branch is "
                    "on hostile ground by default). The FortZero twin makes "
                    "the full argument; here it is applied per-endpoint, "
                    "automatically, as part of what the blueprint declares."
                ),
                novice=(
                    "This is the security part of the platform. It applies an "
                    "approach called Zero Trust on every device. Each application "
                    "gets only the permissions it needs. Only software that has "
                    "been checked may run. Everything sent over the network is "
                    "encrypted. A device is not trusted simply because it is on the "
                    "site's own network. A box in a shop that the public walks into "
                    "has to be treated as standing on unsafe ground. The FortZero "
                    "twin gives the full reasoning. Here the rules are applied to "
                    "every device automatically, as part of what the blueprint "
                    "says."
                ),
                expert=(
                    "Zero Trust per endpoint: least-privilege workloads, verified "
                    "software only, encrypted traffic, no implicit trust in the "
                    "site LAN. Declared by blueprint; the FortZero twin makes the "
                    "full argument."
                ),
            ),
        ),
        PlatformRegion(
            id="observability", kind="observability", label="Observability",
            x=86, y=20, w=13, h=15,
            description=L(
                standard=(
                    "The watching half: health, telemetry, and lifecycle "
                    "state for every endpoint in the estate, streamed to the "
                    "operations center and onward to AIOps tooling — the "
                    "CloudIQ twin's world. The division of labor is clean: "
                    "NativeEdge deploys and enforces, observability watches "
                    "and predicts, and together they close the loop that "
                    "keeps an unstaffed estate honest."
                ),
                novice=(
                    "This is the half of the system that watches. Every device "
                    "sends reports on its health and on what stage of its life it "
                    "has reached. The reports go to the operations centre and on to "
                    "AIOps tools, programs that use AI to spot trouble early, which "
                    "is what the CloudIQ twin shows. The jobs are split cleanly. "
                    "NativeEdge installs software and applies the rules. The "
                    "monitoring side watches and predicts. Together they are what "
                    "keeps a collection of sites with no staff in the state it is "
                    "supposed to be in."
                ),
                expert=(
                    "Health, telemetry and lifecycle state from every endpoint, "
                    "streamed to the operations center and AIOps tooling (the "
                    "CloudIQ twin). NativeEdge deploys and enforces; observability "
                    "watches and predicts."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Subject", value="Edge operations software platform (2023; 2.0 in 2024; renamed Distributed Private Cloud 2026)"),
        Stat(label="Manages", value="PowerEdge (incl. rugged XR), Edge Gateways, Precision, OptiPlex"),
        Stat(label="On-site human actions per site", value="1 — the plug-in visit: power and a network cable (vouchers and blueprints are central work)"),
        Stat(label="Onboarding", value="Secure device onboarding (FIDO Device Onboard) — attest before anything"),
        Stat(label="Control plane", value="One Orchestrator per estate; site counts illustrative"),
        Stat(label="Configuration", value="Declarative blueprints — intent, not steps"),
        Stat(label="Connectivity", value="Assumed intermittent — every transfer resumable"),
        Stat(label="Security", value="Zero Trust enforced per endpoint"),
    ],
    photo=PLATFORM_ILLO,
    sources=[
        SourceLink(
            label="Dell Distributed Private Cloud (formerly NativeEdge) — product page",
            url="https://www.dell.com/en-us/shop/private-cloud/sf/nativeedge",
        ),
        SourceLink(
            label="Announcing Dell NativeEdge 2.0 (Dell blog)",
            url="https://www.dell.com/en-us/blog/announcing-dell-nativeedge-2-0-reimagining-edge-operations/",
        ),
        SourceLink(
            label="NativeEdge Orchestrator (Dell InfoHub white paper)",
            url="https://infohub.delltechnologies.com/en-us/l/introduction-to-the-dell-nativeedge-software-platform-white-paper-4/nativeedge-orchestrator-11/",
        ),
        SourceLink(
            label="Dell NativeEdge launch press release (May 23, 2023; availability August 2023)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2023~05~dell-nativeedge-software-transforms-edge-operations.htm",
        ),
        SourceLink(
            label="Secure device onboard with FDO (NativeEdge Orchestrator User's Guide)",
            url="https://www.dell.com/support/manuals/en-us/native-edge-or-solutions/nativeedge-orchestrator-ug/secure-device-onboard-with-fdo?guid=guid-b41dfbd8-b3b3-46e4-9ccc-5ff29d366545&lang=en-us",
        ),
        SourceLink(
            label="NativeEdge renamed Distributed Private Cloud (SDxCentral, May 20, 2026)",
            url="https://www.sdxcentral.com/news/dell-private-cloud-gains-requested-vmware-support-edge-is-now-distributed/",
        ),
    ],
)
