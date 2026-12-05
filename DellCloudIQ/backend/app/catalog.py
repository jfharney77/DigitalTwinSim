"""The capabilities-and-options menu for CloudIQ / Dell AIOps.

Unlike the hardware twins, there is nothing to build to order — CloudIQ is a
SaaS. So the "catalog" is the platform's **capabilities**, grouped the way
Dell presents them, with ``region_ids`` tying each capability to the part of
the architecture diagram it runs in. ``details`` are written for a technically
skilled reader new to AIOps; observability jargon (telemetry, Secure Connect
Gateway, Health Score, anomaly detection, RPO, ITSM, ...) is spelled out on
first use. Figures follow Dell's public AIOps material; treat them as
product-literature claims, not benchmarks.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="monitored-systems",
        name="Monitored systems",
        blurb=(
            "What CloudIQ observes. Connect a Dell system and its telemetry — "
            "health, capacity, performance, configuration — starts flowing "
            "into one fleet-wide view, whatever kind of system it is."
        ),
        limits="Read-only observation; CloudIQ never controls the systems",
        region_ids=["src-storage", "src-compute", "src-network", "src-dataprot"],
        options=[
            CatalogOption(
                id="mon-storage",
                name="Storage",
                summary="PowerStore, PowerMax, PowerScale, PowerFlex, PowerVault, Unity XT.",
                details=L(
                    standard=(
                        "The deepest-instrumented family: block, file, and object "
                        "arrays report health, capacity, and per-volume/per-pool "
                        "performance. Storage is where the capacity-forecasting and "
                        "performance-anomaly analytics have the most to work with, "
                        "and where CloudIQ started before it grew into a "
                        "whole-infrastructure tool."
                    ),
                    novice=(
                        "Storage systems are the machines that hold a company's data. They "
                        "report the most detail of anything CloudIQ watches: whether the "
                        "system is healthy, how full it is, and how quickly each individual "
                        "volume and pool of drives is answering. That detail is what the "
                        "forecasts of running out of space, and the warnings about unusual "
                        "slowness, are built from. Storage is also where CloudIQ began, "
                        "before it grew to watch servers, networks and backups too."
                    ),
                    expert=(
                        "Block, file and object arrays: health, capacity, per-volume and "
                        "per-pool performance. The richest input to capacity forecasting "
                        "and performance-anomaly analytics, and CloudIQ's original scope."
                    ),
                ),
            ),
            CatalogOption(
                id="mon-compute",
                name="Servers & HCI",
                summary="PowerEdge servers and VxRail hyperconverged clusters.",
                details=L(
                    standard=(
                        "PowerEdge telemetry is collected through the OpenManage "
                        "Enterprise (OME) AIOps plugin, formerly the CloudIQ "
                        "plugin — OME already inventories "
                        "and manages the servers, and the plugin forwards the "
                        "signals CloudIQ needs. VxRail reports cluster health "
                        "directly. Bringing servers into the same pane is what "
                        "turns storage monitoring into infrastructure "
                        "observability."
                    ),
                    novice=(
                        "PowerEdge servers are Dell's general-purpose computers. Most sites "
                        "already run a Dell program called OpenManage Enterprise that keeps "
                        "a list of those servers and manages them, so CloudIQ does not ask "
                        "the servers directly. An add-on to that program (once called the "
                        "CloudIQ plugin) passes along the readings CloudIQ needs. VxRail "
                        "clusters, which are groups of servers that also act as the "
                        "storage, report on their own health themselves. With servers on "
                        "the same screen as storage, the tool watches the whole "
                        "installation and not only where the data sits."
                    ),
                    expert=(
                        "PowerEdge via the OpenManage Enterprise AIOps plugin (formerly the "
                        "CloudIQ plugin); VxRail reports cluster health directly. Compute "
                        "in the same pane is what makes this infrastructure observability, "
                        "not storage monitoring."
                    ),
                ),
            ),
            CatalogOption(
                id="mon-network",
                name="Networking",
                summary="PowerSwitch switches and Connectrix SAN directors.",
                details=L(
                    standard=(
                        "Collected through the on-site AIOps Collector — a small "
                        "read-only virtual machine that reaches switches and "
                        "Connectrix with a non-privileged account and VMware "
                        "vCenter with read-only privileges. Network health in the same tool means a path "
                        "problem and a storage problem can be seen together instead "
                        "of in two consoles."
                    ),
                    novice=(
                        "Switches carry traffic between machines, and Connectrix directors "
                        "carry it to storage. Neither can send its own readings to Dell, so "
                        "a small program called the AIOps Collector runs on a server at the "
                        "site and gathers them. It logs in with an account that may look "
                        "but not change anything, and it reads VMware's management server, "
                        "vCenter, the same way. The reason to bother is that a slow "
                        "application may be a network fault or a storage fault. With both "
                        "in one tool you can see them side by side, where before you would "
                        "have checked two separate screens."
                    ),
                    expert=(
                        "On-site AIOps Collector (read-only VM): non-privileged account on "
                        "PowerSwitch and Connectrix, read-only on vCenter. Path and storage "
                        "faults correlate in one console."
                    ),
                ),
            ),
            CatalogOption(
                id="mon-dataprot",
                name="Data protection",
                summary="PowerProtect DD (Data Domain) and PowerProtect Data Manager.",
                details=L(
                    standard=(
                        "Backup appliances and the data-protection control plane "
                        "report capacity, health, and protection status. This "
                        "feeds both operations (is everything protected?) and the "
                        "cybersecurity view (an unprotected or newly misconfigured "
                        "system is a risk in its own right)."
                    ),
                    novice=(
                        "Backup appliances keep spare copies of a company's data, and a "
                        "separate piece of software decides what gets copied and when. Both "
                        "report how full they are, whether they are healthy, and whether "
                        "each system is actually being backed up. That answers an everyday "
                        "question, is everything protected, and a security one as well. A "
                        "system with no backup, or one whose settings were recently changed "
                        "for the worse, is a risk even if nothing has gone wrong yet."
                    ),
                    expert=(
                        "PowerProtect DD and Data Manager report capacity, health and "
                        "protection status. Feeds operations and the cybersecurity view: an "
                        "unprotected or newly misconfigured system is itself a finding."
                    ),
                ),
            ),
            CatalogOption(
                id="mon-multicloud",
                name="Multicloud footprints",
                summary="APEX and Dell software running on AWS, Azure, and OpenShift.",
                details=L(
                    standard=(
                        "CloudIQ's reach extends to Dell storage-as-a-service and "
                        "software deployed in public clouds and on OpenShift, so a "
                        "hybrid estate is one fleet rather than an on-prem view "
                        "plus blind spots in the cloud."
                    ),
                    novice=(
                        "Not all Dell software runs on machines in the customer's own "
                        "building. Some is rented from Dell as a service, and some runs on "
                        "other companies' clouds or on OpenShift, a platform for running "
                        "applications in containers. CloudIQ watches those too. A company "
                        "with equipment in both places then sees a single list of systems, "
                        "and the parts that live in the cloud are not left out of view."
                    ),
                    expert=(
                        "Covers APEX storage-as-a-service and Dell software on public "
                        "clouds and OpenShift, so a hybrid estate is one fleet with no "
                        "cloud-side blind spot."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Connectivity",
        blurb=(
            "How telemetry leaves your data center. Every connection is opened "
            "outbound from your side and AIOps telemetry travels one way to "
            "Dell's cloud — nothing installs on a desktop, and the cloud cannot "
            "open a connection into your network."
        ),
        limits="Outbound-initiated TLS only; telemetry is one-way",
        region_ids=["gateway"],
        options=[
            CatalogOption(
                id="conn-scg",
                name="Secure Connect Gateway (SCG)",
                summary="Dell's support-connectivity gateway — the usual front door.",
                details=L(
                    standard=(
                        "Connectivity software — delivered as a virtual appliance, "
                        "a standalone application, or a container — that batches "
                        "telemetry from many systems and opens a single encrypted "
                        "(mutual TLS) outbound connection to Dell on port 443. The "
                        "successor to SupportAssist Enterprise and Secure Remote "
                        "Services (SRS); it also carries automated support cases "
                        "and, if you allow it, Dell remote-support sessions over "
                        "the same outbound tunnel, auditable and restrictable "
                        "with Dell's Policy Manager. One gateway can serve a whole "
                        "site."
                    ),
                    novice=(
                        "The Secure Connect Gateway is the program that carries readings "
                        "from a site to Dell. It can be installed as a ready-made virtual "
                        "machine, as an ordinary application, or as a container. It "
                        "collects the readings from many systems, bundles them, and opens "
                        "one connection outward to Dell, encrypted and with each end "
                        "proving its identity to the other, on port 443, the same port "
                        "secure websites use. It replaces two older Dell programs, "
                        "SupportAssist Enterprise and Secure Remote Services. The same "
                        "outward connection also carries support cases that open "
                        "automatically and, only if you permit it, remote sessions by Dell "
                        "support staff. Those sessions can be logged and limited with "
                        "Dell's Policy Manager. A single gateway is enough for a whole "
                        "site."
                    ),
                    expert=(
                        "Virtual appliance, standalone application or container. Batches "
                        "fleet telemetry over one outbound mutual-TLS connection on 443. "
                        "Successor to SupportAssist Enterprise and SRS; also carries "
                        "automated cases and opt-in remote support on the same tunnel, "
                        "governed by Policy Manager. One per site."
                    ),
                ),
            ),
            CatalogOption(
                id="conn-collector",
                name="AIOps Collector (OVA)",
                summary="Small read-only VM for VMware, Connectrix, and PowerSwitch.",
                details=L(
                    standard=(
                        term(
                            "AIOps Collector",
                            "A lightweight virtual machine deployed on site that "
                            "polls systems lacking their own embedded connectivity"
                        )
                        + " — switches, SAN directors, vCenter — using "
                        "non-privileged, read-only credentials. It reaches the "
                        "Secure Connect Gateway on port 9443, or connects directly "
                        "to Dell Services."
                    ),
                    novice=(
                        "Some equipment has no built-in way to send readings to Dell: "
                        "network switches, storage-network directors, and VMware's "
                        "management server, vCenter. The AIOps Collector is a small virtual "
                        "machine, a computer that exists only as software, placed at the "
                        "site to do the asking for them. It checks each one at intervals "
                        "using a login that can read but not change anything. It then "
                        "passes what it gathered to the Secure Connect Gateway on port "
                        "9443, or sends it straight to Dell."
                    ),
                    expert=(
                        "On-site OVA that polls systems without embedded connectivity "
                        "(switches, SAN directors, vCenter) with non-privileged read-only "
                        "credentials. Forwards to the SCG on 9443 or direct to Dell "
                        "Services."
                    ),
                ),
            ),
            CatalogOption(
                id="conn-supportassist",
                name="SupportAssist / embedded connectivity",
                summary="The client built into storage and servers themselves.",
                details=L(
                    standard=(
                        "Many Dell systems collect and send their own telemetry "
                        "through embedded SupportAssist, no separate collector "
                        "needed. This is the simplest onboarding path: enable "
                        "connectivity on the array, point it at the gateway or Dell "
                        "directly, and it appears in CloudIQ."
                    ),
                    novice=(
                        "Many Dell storage systems and servers come with a small program "
                        "already inside them, called SupportAssist, that gathers their "
                        "readings and sends them out. Nothing extra has to be installed at "
                        "the site. That makes this the easiest way to start: switch the "
                        "feature on, tell the system whether to send through the gateway or "
                        "straight to Dell, and the system shows up in CloudIQ."
                    ),
                    expert=(
                        "Embedded SupportAssist collects and sends telemetry with no "
                        "separate collector. Simplest onboarding: enable on the array, "
                        "target the gateway or Dell direct."
                    ),
                ),
            ),
            CatalogOption(
                id="conn-direct",
                name="Direct connect",
                summary="Connect straight to Dell Services without a gateway.",
                details=L(
                    standard=(
                        "For smaller footprints, the collector or embedded client "
                        "can connect directly to Dell Services over the internet "
                        "instead of through a Secure Connect Gateway — fewer moving "
                        "parts when there is no fleet-scale gateway to justify."
                    ),
                    novice=(
                        "A site with only a few systems may not want to run a gateway at "
                        "all. The collector, or the program built into each system, can "
                        "send its readings straight to Dell over the internet. There is one "
                        "less thing to install and look after, which makes sense when there "
                        "are too few systems for a shared gateway to be worth it."
                    ),
                    expert=(
                        "Collector or embedded client connects straight to Dell Services, "
                        "no SCG. For footprints too small to justify a fleet gateway."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="health",
        name="Health monitoring",
        blurb=(
            "The core proactive-monitoring capability: a single score per "
            "system and the specific issues behind it, so you fix problems "
            "before they become outages."
        ),
        limits="Continuously recalculated from incoming telemetry",
        region_ids=["analytics", "insight"],
        options=[
            CatalogOption(
                id="health-score",
                name="Health Score",
                summary="A 0–100 roll-up of each system's health, worst-issue weighted.",
                details=L(
                    standard=(
                        "CloudIQ distills configuration, capacity, performance, "
                        "component, and data-protection issues into one 0–100 "
                        "score per system, driven by the most severe open issue. "
                        "It is deliberately blunt — a number an operator can scan "
                        "across a fleet — with the contributing issues one click "
                        "underneath."
                    ),
                    novice=(
                        "The Health Score is a single number from 0 to 100 for each system. "
                        "It sums up every kind of problem CloudIQ can see: how the system "
                        "is set up, how full it is, how fast it is running, whether a part "
                        "inside is failing, and whether its data is backed up. The number "
                        "is set by the worst problem currently open, not by an average. It "
                        "is meant to be crude, a figure someone can run an eye down for "
                        "hundreds of systems at once. The problems behind any score are one "
                        "click away."
                    ),
                    expert=(
                        "One 0 to 100 score per system across configuration, capacity, "
                        "performance, component and data-protection issues, driven by the "
                        "most severe open issue. Blunt by design for fleet scanning; "
                        "contributing issues one click down."
                    ),
                ),
            ),
            CatalogOption(
                id="health-proactive",
                name="Proactive health issues",
                summary="Named, prioritized issues with recommended remediation.",
                details=L(
                    standard=(
                        "Behind the score, each issue is spelled out — what it is, "
                        "which system and component, how severe, and what to do — "
                        "so 'the score dropped' becomes 'this pool is 95% full, "
                        "reclaim or expand it'. Issues are prioritized so the fleet "
                        "sorts itself worst-first."
                    ),
                    novice=(
                        "A score on its own says something is wrong but not what. So every "
                        "problem behind it is written out in full: what the problem is, "
                        "which system and which part of it, how serious it is, and what to "
                        "do about it. A dropped score then reads as something a person can "
                        "act on, for example that a particular pool of drives is 95% full "
                        "and should be cleared out or enlarged. Problems are ranked, so the "
                        "systems needing attention first appear at the top of the list."
                    ),
                    expert=(
                        "Each issue names the system, component, severity and remediation "
                        "('this pool is 95% full, reclaim or expand it'). Prioritised, so "
                        "the fleet sorts worst-first."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="capacity",
        name="Capacity analytics",
        blurb=(
            "Predictive capacity planning: not just how full things are now, "
            "but when they will fill and what space is being wasted — the "
            "forecasting AIOps is built for."
        ),
        limits="Forecasts improve as history accumulates",
        region_ids=["analytics", "insight"],
        options=[
            CatalogOption(
                id="cap-forecast",
                name="Capacity forecasting",
                summary="Projects when a pool or system will run out — weeks or months ahead.",
                details=L(
                    standard=(
                        "Machine learning on the capacity trend projects a "
                        "'full-in' date and the confidence around it, so expansion "
                        "is a planned purchase months ahead rather than a "
                        "3 a.m. emergency. Forecasts roll up to the fleet: which "
                        "systems need attention this quarter."
                    ),
                    novice=(
                        "CloudIQ looks at how quickly a storage system has been filling up "
                        "and works out the date it will be full if that continues, along "
                        "with how sure it is of that date. Knowing months ahead means "
                        "buying more drives can be planned and budgeted like any other "
                        "purchase, and nobody is called out at 3 a.m. because the storage "
                        "has run out. The forecasts are also gathered into a view of every "
                        "system at once, showing which ones will need attention this "
                        "quarter."
                    ),
                    expert=(
                        "ML on the capacity trend yields a 'full-in' date with confidence, "
                        "so expansion is a planned purchase. Rolls up to a per-quarter "
                        "fleet view."
                    ),
                ),
            ),
            CatalogOption(
                id="cap-reclaimable",
                name="Reclaimable capacity",
                summary="Finds space trapped in idle volumes, stale snapshots, and orphans.",
                details=L(
                    standard=(
                        "The flip side of forecasting: before buying more, CloudIQ "
                        "identifies capacity you already have but aren't using — "
                        "volumes with no I/O, old snapshots, orphaned data — and "
                        "quantifies how much reclaiming them would buy back."
                    ),
                    novice=(
                        "Before buying more storage, it is worth checking whether some of "
                        "what you own is going to waste. CloudIQ looks for space that is "
                        "taken but not doing anything: volumes nothing has read or written, "
                        "old point-in-time copies called snapshots, and data left behind "
                        "that no longer belongs to anything. It then says how much space "
                        "you would get back by clearing each of them out."
                    ),
                    expert=(
                        "Identifies capacity already owned but idle (volumes with no I/O, "
                        "old snapshots, orphaned data) and quantifies what reclaiming it "
                        "returns."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="performance",
        name="Performance analytics",
        blurb=(
            "Anomaly detection and impact analysis for performance — spotting "
            "when something is slow, and, harder, telling you why."
        ),
        limits="Baselines learned per system from its own history",
        region_ids=["analytics"],
        options=[
            CatalogOption(
                id="perf-anomaly",
                name="Performance anomaly detection",
                summary="Flags latency/IOPS/bandwidth that deviate from a learned baseline.",
                details=L(
                    standard=(
                        "Rather than a fixed threshold, CloudIQ learns what normal "
                        "looks like for each system across the day and week, then "
                        "flags statistically significant deviations. That catches "
                        "the slow creep a static alarm misses and avoids the false "
                        "alarms a static alarm creates."
                    ),
                    novice=(
                        "The simple way to watch for slowness is a fixed limit: raise an "
                        "alarm if a response takes longer than some number. CloudIQ does "
                        "something different. It learns what is usual for each system at "
                        "each time of day and each day of the week, and raises a flag only "
                        "when the system strays from its own habits by more than chance "
                        "would explain. This notices a system that is getting slowly worse "
                        "while still under the fixed limit. It also stays quiet during a "
                        "busy period that is normal for that system, where a fixed limit "
                        "would have raised a false alarm."
                    ),
                    expert=(
                        "Per-system baselines learned across day and week; flags "
                        "statistically significant deviation in latency, IOPS or bandwidth. "
                        "Catches slow creep and avoids static-threshold false alarms."
                    ),
                ),
            ),
            CatalogOption(
                id="perf-impact",
                name="Performance impact analysis",
                summary="Separates the workload causing an impact from the ones suffering it.",
                details=L(
                    standard=(
                        "When latency rises, CloudIQ distinguishes the 'noisy "
                        "neighbor' — "
                        + term(
                            "noisy neighbor",
                            "the workload whose surge is consuming shared resources"
                        )
                        + " — from the workloads being impacted by it. Naming the "
                        "culprit turns 'the array is slow' into an actionable "
                        "'this job is the cause'."
                    ),
                    novice=(
                        "Many jobs usually share one storage system. When everything on it "
                        "slows down, the cause is often a single job that has suddenly "
                        "started using far more than its share. People call that job a "
                        "noisy neighbour. CloudIQ tells the job causing the slowdown apart "
                        "from the jobs that are merely suffering from it. Being able to "
                        "name the cause changes the complaint from a vague one, that the "
                        "storage is slow, into one somebody can fix."
                    ),
                    expert=(
                        "On a latency rise, separates the noisy neighbour whose surge "
                        "consumes shared resources from the impacted workloads. Names the "
                        "culprit."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cybersecurity",
        name="Cybersecurity monitoring",
        blurb=(
            "Turns the same telemetry into a security posture: continuously "
            "checking systems against a security baseline and flagging drift "
            "and risk."
        ),
        limits="Evaluation against Dell security baselines",
        region_ids=["security"],
        options=[
            CatalogOption(
                id="cyber-misconfig",
                name="Misconfiguration & drift detection",
                summary="Evaluates each system against a security baseline, flags drift.",
                details=L(
                    standard=(
                        "CloudIQ compares each system's configuration to a set of "
                        "security evaluation criteria — encryption enabled, secure "
                        "protocols, hardening settings — and raises an alert when a "
                        "system drifts out of compliance, alongside Dell security "
                        "advisories that apply to it. Dell claims automating "
                        "these checks across 1,000 systems takes about three "
                        "minutes versus days by hand (a Dell white paper on "
                        "PowerEdge; actual results vary)."
                    ),
                    novice=(
                        "Every system has settings that keep it safe, such as whether its "
                        "data is encrypted and whether it only accepts secure kinds of "
                        "connection. CloudIQ holds a list of how those settings ought to be "
                        "and keeps checking each system against it. When a system no longer "
                        "matches, which is called drift, it raises an alert. It also shows "
                        "any security warnings Dell has published that apply to that "
                        "system. Dell claims that checking 1,000 systems this way takes "
                        "about three minutes, where doing it by hand takes days. That "
                        "figure comes from a Dell white paper about PowerEdge servers, and "
                        "real results will vary."
                    ),
                    expert=(
                        "Evaluates configuration against security criteria (encryption, "
                        "secure protocols, hardening) and alerts on drift, alongside "
                        "applicable Dell security advisories. Dell claims about three "
                        "minutes for 1,000 systems versus days by hand (PowerEdge white "
                        "paper; results vary)."
                    ),
                ),
            ),
            CatalogOption(
                id="cyber-ransomware",
                name="Ransomware incident detection",
                summary="Watches telemetry for signals consistent with a ransomware incident.",
                details=L(
                    standard=(
                        "Beyond static configuration, the cybersecurity engine "
                        "looks for behavioral risk indicators — patterns in "
                        "storage telemetry consistent with ransomware activity — "
                        "and surfaces them as high-priority findings. Dell's "
                        "support documentation lists the capability as generally "
                        "available for PowerMax, with other platforms following; "
                        "coverage depends on the system. It is a last line inside the "
                        "infrastructure layer, complementing, not replacing, "
                        "endpoint and network security."
                    ),
                    novice=(
                        "Ransomware is an attack that scrambles a company's data and "
                        "demands payment to undo it. As well as checking settings, CloudIQ "
                        "watches how the storage is behaving and looks for patterns that "
                        "fit such an attack in progress. When it sees one, it reports it as "
                        "a top-priority finding. Dell's support documents say this is "
                        "available for PowerMax storage, with other products to follow, so "
                        "whether you get it depends on what you own. It is a last check "
                        "inside the equipment itself. It works alongside the security tools "
                        "that protect people's computers and the network, and it does not "
                        "replace them."
                    ),
                    expert=(
                        "Behavioural risk indicators in storage telemetry consistent with "
                        "ransomware, surfaced as high-priority findings. GA for PowerMax "
                        "per Dell support documentation, other platforms following. "
                        "Complements endpoint and network security."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sustainability",
        name="Sustainability",
        blurb=(
            "The same telemetry, read for energy: power draw and the carbon "
            "behind it, trended across the fleet — increasingly a reporting "
            "requirement, not a nicety."
        ),
        limits="Derived from power/environmental telemetry",
        region_ids=["analytics", "insight"],
        options=[
            CatalogOption(
                id="sustain-energy",
                name="Energy & carbon tracking",
                summary="Trends power consumption and estimated carbon footprint per system and fleet.",
                details=L(
                    standard=(
                        "CloudIQ turns power and environmental telemetry into "
                        "energy-consumption and estimated-carbon trends, so "
                        "efficiency can be measured and reported alongside health "
                        "and capacity. It also flags the least efficient systems, "
                        "which are often the oldest and the next to replace."
                    ),
                    novice=(
                        "The equipment reports how much electricity it is drawing and the "
                        "conditions around it. CloudIQ turns those readings into a running "
                        "record of energy used and an estimate of the carbon emissions that "
                        "go with it. That lets a company measure and report how efficient "
                        "its equipment is, in the same place it checks health and space. It "
                        "also points out the least efficient systems. Those are often the "
                        "oldest ones, and so the next in line to be replaced."
                    ),
                    expert=(
                        "Power and environmental telemetry become energy and "
                        "estimated-carbon trends per system and fleet. Flags the least "
                        "efficient systems, typically the oldest."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="assistant",
        name="AIOps Assistant",
        blurb=(
            "The generative-AI layer: ask about your environment in plain "
            "language and get an answer grounded in both Dell's knowledge and "
            "your systems' real state."
        ),
        limits="Dell's figure: trained on 133,000+ Knowledge Base articles and manuals",
        region_ids=["assistant"],
        options=[
            CatalogOption(
                id="assist-genai",
                name="Generative-AI assistant",
                summary="Natural-language queries and troubleshooting, in the app.",
                details=L(
                    standard=(
                        "A built-in chat assistant that answers questions about "
                        "your infrastructure — 'why did this score drop?', 'what "
                        "should I do about this alert?' — drawing on a large body "
                        "of Dell support knowledge so the answer includes the "
                        "recommended fix, not just a definition."
                    ),
                    novice=(
                        "The assistant is a chat window inside CloudIQ. You type a question "
                        "about your own equipment in ordinary words, such as why a score "
                        "dropped or what to do about an alert, and it writes back an "
                        "answer. It has been trained on a large collection of Dell's "
                        "support material. So the answer explains what the thing is and "
                        "also gives the fix Dell recommends."
                    ),
                    expert=(
                        "In-app chat over a large body of Dell support knowledge. Answers "
                        "'why did this score drop?' with the recommended fix."
                    ),
                ),
            ),
            CatalogOption(
                id="assist-context",
                name="Infrastructure Context Awareness",
                summary="Answers are grounded in your connected environment's actual state.",
                details=L(
                    standard=(
                        "The enhancement Dell announced in October 2025 that makes the assistant more than a "
                        "documentation search: it can reason over your systems' "
                        "current health scores, analytics, and alerts, so a "
                        "question about 'my PowerStore in the DR site' is answered "
                        "with that system's real data, not a generic article."
                    ),
                    novice=(
                        "On its own, an assistant trained on manuals can only tell you what "
                        "the manuals say. In October 2025 Dell announced an addition that "
                        "lets the assistant also look at the current state of the systems "
                        "you have connected: their health scores, the results of the "
                        "analysis, and their alerts. Ask about a particular system, such as "
                        "the PowerStore at your backup site, and the answer uses that "
                        "system's own readings. Without the addition you would get a "
                        "general article."
                    ),
                    expert=(
                        "Announced October 2025: the assistant reasons over connected "
                        "systems' current health scores, analytics and alerts, so answers "
                        "use that system's data."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="integrations",
        name="Integrations & notifications",
        blurb=(
            "How insights leave CloudIQ and become action — reaching the tools "
            "and people that already run the environment."
        ),
        limits="REST API and webhooks; ITSM and mobile out of the box",
        region_ids=["action"],
        options=[
            CatalogOption(
                id="int-rest",
                name="REST API & webhooks",
                summary="Programmatic access to everything CloudIQ knows.",
                details=L(
                    standard=(
                        "A REST API exposes health, capacity, performance, and "
                        "security data for pulling into a data warehouse or a "
                        "custom dashboard, and webhooks push events out as they "
                        "happen — the foundation every other integration is built "
                        "on, and the hook for home-grown automation."
                    ),
                    novice=(
                        "People are not the only readers of what CloudIQ knows. Other "
                        "programs can read it too. A REST API is a standard way for one "
                        "program to ask another for data, and CloudIQ offers one covering "
                        "health, space, speed and security, so a company can copy the "
                        "figures into its own reports or screens. Webhooks work the other "
                        "way round: CloudIQ sends a message to another program the moment "
                        "something happens. Every other connection in this group is built "
                        "on these two, and so is anything a team writes for itself."
                    ),
                    expert=(
                        "REST API exposes health, capacity, performance and security data; "
                        "webhooks push events as they occur. The base for every other "
                        "integration and for home-grown automation."
                    ),
                ),
            ),
            CatalogOption(
                id="int-itsm",
                name="ITSM integration (ServiceNow)",
                summary="Turn a proactive health issue into a ticket automatically.",
                details=L(
                    standard=(
                        "Integration with IT service management tools like "
                        "ServiceNow so a CloudIQ finding opens (and updates) an "
                        "incident in the system of record — the issue lands in the "
                        "operations queue rather than waiting to be noticed in yet "
                        "another console."
                    ),
                    novice=(
                        "Most IT teams keep a single list of work to be done in a ticketing "
                        "system. ServiceNow is a common one. CloudIQ can connect to it so "
                        "that when it finds a problem, a ticket is opened automatically and "
                        "kept up to date as things change. The problem then appears in the "
                        "queue the team already works from. Nobody has to notice it on one "
                        "more screen first."
                    ),
                    expert=(
                        "A finding opens and updates an incident in ServiceNow or a similar "
                        "ITSM system of record, landing in the operations queue."
                    ),
                ),
            ),
            CatalogOption(
                id="int-notify",
                name="Email & mobile notifications",
                summary="Alerts to inboxes and the CloudIQ mobile app.",
                details=L(
                    standard=(
                        "Configurable email alerts and push notifications to the "
                        "mobile app, so the on-call engineer hears about a dropping "
                        "health score or a cybersecurity finding wherever they "
                        "are, without watching the dashboard."
                    ),
                    novice=(
                        "CloudIQ can send an email, or a notification to its app on a "
                        "phone, when something needs attention. You choose what is worth "
                        "being told about. The engineer on call then learns of a falling "
                        "health score or a security finding wherever they happen to be, and "
                        "nobody has to sit watching a screen."
                    ),
                    expert=(
                        "Configurable email and mobile push, so on-call hears of a falling "
                        "Health Score or a cybersecurity finding without watching the "
                        "dashboard."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="access-licensing",
        name="Access & licensing",
        blurb=(
            "How you get in and what it costs. The short answer on cost: "
            "nothing extra — it is included with the support agreements most "
            "Dell infrastructure already carries."
        ),
        limits="Included with ProSupport, ProSupport Plus (Infrastructure), ProSupport One for Data Center",
        region_ids=["insight"],
        options=[
            CatalogOption(
                id="access-included",
                name="Included with ProSupport & above",
                summary="No separate purchase — bundled with the support contract.",
                details=L(
                    standard=(
                        "Dell states that CloudIQ / Dell AIOps is included at no "
                        "additional cost with ProSupport and ProSupport Plus for "
                        "Infrastructure and ProSupport One for Data Center "
                        "service agreements. You sign in with the Dell Support "
                        "Account tied to those contracts; there is no license to "
                        "buy and nothing to size."
                    ),
                    novice=(
                        "Dell says there is no separate charge for CloudIQ. It comes with "
                        "three of Dell's support contracts, the agreements a company pays "
                        "for so that Dell will help when equipment fails: ProSupport for "
                        "Infrastructure, ProSupport Plus for Infrastructure, and ProSupport "
                        "One for Data Center. You sign in with the Dell Support Account "
                        "that is linked to those contracts. There is no licence to buy, and "
                        "no decision to make about how big a version you need."
                    ),
                    expert=(
                        "Per Dell, included at no additional cost with ProSupport and "
                        "ProSupport Plus for Infrastructure and ProSupport One for Data "
                        "Center. Sign-in is the Dell Support Account on those contracts; no "
                        "licence, no sizing."
                    ),
                ),
            ),
            CatalogOption(
                id="access-apps",
                name="Web & mobile apps",
                summary="Browser experience plus an iOS/Android companion app.",
                details=L(
                    standard=(
                        "The full application runs in a browser — no client to "
                        "install — with a mobile app for health, alerts, and "
                        "notifications on the go. Access is via the Dell Support "
                        "Account, with role-based visibility across the "
                        "organization's connected systems."
                    ),
                    novice=(
                        "CloudIQ is used through a web browser, so there is no program to "
                        "install on anyone's computer. A phone app shows health, alerts and "
                        "notifications when you are away from a desk. You sign in with a "
                        "Dell Support Account. What each person can see, out of all the "
                        "systems the organisation has connected, depends on the role they "
                        "have been given."
                    ),
                    expert=(
                        "Browser application with no client install, plus a mobile app for "
                        "health, alerts and notifications. Dell Support Account sign-in "
                        "with role-based visibility."
                    ),
                ),
            ),
            CatalogOption(
                id="access-reports",
                name="Dashboards & custom reports",
                summary="Fleet dashboards and scheduled/exportable reports.",
                details=L(
                    standard=(
                        "Customizable dashboards for day-to-day operations and "
                        "custom reports that can be saved, scheduled, and exported "
                        "— the artifact that turns continuous monitoring into the "
                        "monthly capacity or security review a manager signs off."
                    ),
                    novice=(
                        "A dashboard is a screen of charts and figures that you arrange "
                        "yourself to show what matters in day-to-day work. A report is a "
                        "fixed summary that can be saved, produced automatically on a "
                        "schedule, and sent out as a file. Reports are how round-the-clock "
                        "monitoring becomes the document a manager reads and signs off at a "
                        "monthly review of storage space or security."
                    ),
                    expert=(
                        "Customisable dashboards for operations; custom reports saved, "
                        "scheduled and exported for the monthly capacity or security "
                        "review."
                    ),
                ),
            ),
        ],
    ),
]
