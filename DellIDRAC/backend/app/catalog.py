"""The capabilities-and-options menu for iDRAC9.

Like anatomy.py, the catalog is data, not code: each ``CatalogCategory``
maps to the subsystem blocks it lives in (``region_ids`` from anatomy.py) and
lists the orderable/configurable options, described for a technically skilled
reader who is new to Dell systems management. Contents follow Dell's iDRAC9
documentation; option lists are representative, not exhaustive.

Unlike a server's build sheet, most of these are unlocked by *license*, not
bolted in as hardware — the SoC and flash are the same across a fleet; a
license key turns capabilities on. The license tier is therefore the first
category, and use cases lean on it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="license",
        name="License tier",
        blurb=(
            L(
                standard=(
                    "iDRAC ships with a Basic or Express license and can be upgraded "
                    "to Enterprise or Datacenter with a key bound to the server's "
                    "Service Tag. The tier gates which features unlock in the same "
                    "firmware — the hardware does not change."
                ),
                novice=(
                    "iDRAC is the small management computer built into "
                    "the server. What it will let you do depends on a "
                    "license. Every server comes with a Basic or Express "
                    "license. You can move up to Enterprise or Datacenter "
                    "by loading a license key, and each key is tied to "
                    "one server through its Service Tag, the serial code "
                    "Dell gives every machine. The key only switches on "
                    "features that are already in the firmware, the "
                    "software stored on the controller. No part inside "
                    "the server is changed."
                ),
                expert=(
                    "Basic or Express as shipped; Enterprise and "
                    "Datacenter by a key bound to the Service Tag. Same "
                    "firmware, same hardware; the tier gates features."
                ),
            )
        ),
        limits="One active tier; Enterprise/Datacenter are perpetual or 30-day trial",
        region_ids=["flash", "soc"],
        options=[
            CatalogOption(
                id="lic-basic",
                name="iDRAC Basic",
                summary="Entry management on value PowerEdge lines.",
                details=(
                    "The baseline on some value servers: sensor monitoring, "
                    "the health tree, power on/off/reset, and basic access to "
                    "the interfaces. No Virtual Console, no Virtual Media. "
                    "Enough to see the server is alive and cycle its power, "
                    "not enough to run it headless."
                ),
            ),
            CatalogOption(
                id="lic-express",
                name="iDRAC Express",
                summary="The default on most PowerEdge servers.",
                details=(
                    "Standard on the mainstream lineup. Adds fuller "
                    "monitoring, logging, and RACADM/Redfish automation to the "
                    "Basic set; the Express for Blades variant on modular "
                    "servers adds a single-user Virtual Console/Virtual "
                    "Media session. Still short of the "
                    "multi-user remote presence and out-of-band performance "
                    "monitoring that define Enterprise."
                ),
            ),
            CatalogOption(
                id="lic-enterprise",
                name="iDRAC Enterprise",
                summary="Full lights-out: console, media, OOB monitoring.",
                details=(
                    L(
                        standard=(
                            "The tier most datacenters standardize on. Unlocks "
                            "multi-user Virtual Console and Virtual Media, out-of-band "
                            "performance monitoring, automatic server configuration, "
                            "and richer alerting — everything needed to deploy, "
                            "operate and recover a server with no one in the room."
                        ),
                        novice=(
                            "This is the license most datacenters buy for "
                            "every server. It lets several people at once "
                            "see the server's screen from far away "
                            "(Virtual Console) and hand it discs that are "
                            "really files on their own computers (Virtual "
                            "Media). It watches how the server is "
                            "performing without needing any program "
                            "running on the server itself, which is what "
                            "out-of-band means. It lets a new server set "
                            "itself up automatically, and it sends more "
                            "detailed warnings. Together that is "
                            "everything needed to install, run and rescue "
                            "a server with nobody in the room."
                        ),
                        expert=(
                            "The datacenter standard: multi-user Virtual "
                            "Console and Virtual Media, out-of-band "
                            "performance monitoring, automatic server "
                            "configuration, richer alerting."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="lic-datacenter",
                name="iDRAC Datacenter",
                summary="Enterprise plus telemetry streaming and advanced thermal/power.",
                details=(
                    L(
                        standard=(
                            "The top tier: everything in Enterprise plus server data "
                            "telemetry streaming (high-rate metric reports pushed to "
                            "an external collector), advanced granular power and "
                            "thermal controls and insight, and extra automation aimed "
                            "at large fleets and high-end configurations. This is the "
                            "tier for predictive monitoring at scale."
                        ),
                        novice=(
                            "The highest license. It includes everything "
                            "in Enterprise and adds three things. The "
                            "first is telemetry streaming: the controller "
                            "keeps sending detailed readings, many times "
                            "more often than an occasional check would, "
                            "to a separate computer that collects them. "
                            "The second is finer control over, and a "
                            "closer view of, how much power the server "
                            "draws and how hot it runs. The third is "
                            "extra automation meant for very large groups "
                            "of servers and for the most powerful "
                            "machines. This is the license to choose when "
                            "the aim is to spot a failing part before it "
                            "fails, across a whole fleet."
                        ),
                        expert=(
                            "Enterprise plus telemetry streaming to an "
                            "external collector, granular power and "
                            "thermal control, and large-fleet automation. "
                            "The predictive-monitoring tier."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Management network",
        blurb=(
            L(
                standard=(
                    "How iDRAC reaches the network. A dedicated port keeps management "
                    "traffic physically separate from production; shared LOM borrows a "
                    "host NIC over NC-SI to save a cable and a switch port."
                ),
                novice=(
                    "To manage a server from far away, iDRAC needs a "
                    "network connection of its own. There are two ways to "
                    "give it one. The first is a dedicated port, a socket "
                    "used for nothing but management, so that management "
                    "traffic never travels on the same wires as the "
                    "business's own traffic. The second is shared LOM. "
                    "LOM means LAN on motherboard, one of the server's "
                    "ordinary built-in network ports. iDRAC borrows that "
                    "port through a link called NC-SI, which saves one "
                    "cable and one socket on the network switch."
                ),
                expert=(
                    "Dedicated port for physical separation from "
                    "production, or shared LOM over NC-SI to save a cable "
                    "and a switch port."
                ),
            )
        ),
        limits="Dedicated NIC or one shared LOM port; NC-SI 1.2",
        region_ids=["nic", "sb-ncsi"],
        options=[
            CatalogOption(
                id="net-dedicated",
                name="Dedicated 1GbE NIC",
                summary="Isolated management port — the secure default.",
                details=(
                    L(
                        standard=(
                            "iDRAC's own RJ-45, carrying only management traffic and "
                            "reachable even if every host NIC is down or "
                            "reconfigured. Put it on an isolated management VLAN and "
                            "the control plane is fully separated from production — the "
                            "recommended posture for anything security-sensitive."
                        ),
                        novice=(
                            "iDRAC has a network socket of its own, an "
                            "ordinary RJ-45 like the one on a home "
                            "router. Only management traffic uses it. "
                            "Because it does not depend on any of the "
                            "server's other network ports, you can still "
                            "reach iDRAC when all of those are switched "
                            "off or set up wrongly. Connect this socket "
                            "to a network kept apart for management (a "
                            "management VLAN) and the controls for the "
                            "server are fully separated from the traffic "
                            "the server is there to carry. That is the "
                            "recommended arrangement wherever security "
                            "matters."
                        ),
                        expert=(
                            "iDRAC's own RJ-45: management traffic only, "
                            "reachable with every host NIC down. On an "
                            "isolated management VLAN the control plane "
                            "is fully separated from production."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-shared-lom",
                name="Shared LOM (NC-SI)",
                summary="Borrow a host LAN-on-Motherboard port.",
                details=(
                    L(
                        standard=(
                            (
                                "Over NC-SI ("
                                + term(
                                    "NC-SI",
                                    "Network Controller Sideband Interface",
                                )
                                + ", 1.2 on iDRAC9 firmware 7.00 and "
                                "later) management shares one of the "
                                "host's LOM ports instead of using the "
                                "dedicated NIC. It saves a cable and a "
                                "switch port, at the cost of coupling "
                                "management to a production link — a "
                                "reconfigured or saturated host port can "
                                "take iDRAC with it."
                            )
                        ),
                        novice=(
                            "In this mode iDRAC does not use its own "
                            "socket. It shares one of the server's "
                            "ordinary built-in network ports, called LOM "
                            "ports. The sharing is done over NC-SI, the "
                            "Network Controller Sideband Interface, a "
                            "small link between the controller and the "
                            "network chip. iDRAC9 supports version 1.2 of "
                            "it from firmware 7.00 onward. Sharing saves "
                            "one cable and one socket on the switch. The "
                            "price is that management now depends on a "
                            "port that carries the business's own "
                            "traffic. If someone changes that port's "
                            "settings, or the port is flooded with "
                            "traffic, iDRAC can become unreachable along "
                            "with it."
                        ),
                        expert=(
                            "Management over a host LOM port via NC-SI "
                            "(1.2 from iDRAC9 firmware 7.00). Saves a "
                            "cable and a switch port; couples iDRAC to a "
                            "production link that can be reconfigured or "
                            "saturated."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-shared-failover",
                name="Shared LOM with failover",
                summary="Shared LOM that rolls to another port on link loss.",
                details=(
                    "A shared-LOM mode that fails management traffic over to "
                    "another LOM port if the active one loses link — more "
                    "resilient than a single shared port, still without the "
                    "hardware isolation of the dedicated NIC. A middle ground "
                    "for builds that cannot spare a dedicated management "
                    "cable."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="interface",
        name="Interfaces & APIs",
        blurb=(
            L(
                standard=(
                    "The control surfaces the SoC serves. Modern automation lives on "
                    "Redfish and RACADM; the web GUI is for humans; IPMI and SNMP "
                    "remain for older tooling."
                ),
                novice=(
                    "These are the ways to give iDRAC orders. They are "
                    "all served by the SoC, the single chip that is the "
                    "heart of the controller. Programs that manage many "
                    "servers automatically use Redfish or RACADM. People "
                    "use the web page. IPMI and SNMP are older methods, "
                    "kept so that older tools still work."
                ),
                expert=(
                    "Redfish and RACADM for automation, web GUI for "
                    "people, IPMI and SNMP for legacy tooling. All served "
                    "by the SoC."
                ),
            )
        ),
        limits="All served by the embedded controller; available at every tier",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="if-webgui",
                name="HTML5 web console",
                summary="The point-and-click interface for one server.",
                details=(
                    "A browser-based GUI served directly by iDRAC: health, "
                    "logs, power control, configuration, firmware update, and "
                    "the launch point for Virtual Console. No client software "
                    "or Java/Flash plugin on iDRAC9 — the console is HTML5."
                ),
            ),
            CatalogOption(
                id="if-redfish",
                name="Redfish REST API",
                summary="The modern, schema-driven automation standard.",
                details=(
                    L(
                        standard=(
                            "A DMTF-standard RESTful API over HTTPS with JSON payloads "
                            "and a formal schema, designed to manage servers at scale "
                            "across vendors. The preferred surface for infrastructure-"
                            "as-code: everything the GUI does is scriptable here, and "
                            "it is how tools like Ansible and Terraform drive iDRAC."
                        ),
                        novice=(
                            "Redfish is a way for programs, not people, "
                            "to talk to a server. It is a standard "
                            "published by an industry body called DMTF, "
                            "so the same method works on servers from "
                            "different makers. A program sends requests "
                            "over HTTPS, the same secure connection a web "
                            "browser uses, and gets answers back in JSON, "
                            "a simple text format. The standard also "
                            "defines exactly what each answer must look "
                            "like, which is what a schema is. Redfish is "
                            "the preferred choice when servers are set up "
                            "by scripts kept in version control, a "
                            "practice called infrastructure as code. "
                            "Anything a person can do on the web page can "
                            "be done here by a script, and tools such as "
                            "Ansible and Terraform control iDRAC this "
                            "way."
                        ),
                        expert=(
                            "DMTF-standard REST over HTTPS, JSON with a "
                            "formal schema, cross-vendor. Full parity "
                            "with the GUI; the surface Ansible and "
                            "Terraform drive."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="if-racadm",
                name="RACADM CLI",
                summary="Dell's scripting command line, local or over SSH.",
                details=(
                    "Dell's remote/local command line for iDRAC. Run it over "
                    "SSH to the controller, locally from the host OS, or as "
                    "firmware RACADM — it predates Redfish and remains the "
                    "quickest path for one-off config and for scripts written "
                    "before the Redfish era."
                ),
            ),
            CatalogOption(
                id="if-ipmi-snmp",
                name="IPMI 2.0 & SNMP",
                summary="Legacy interfaces for existing monitoring stacks.",
                details=(
                    L(
                        standard=(
                            "IPMI 2.0 (including Serial-over-LAN) and SNMP get/traps "
                            "for compatibility with older management and monitoring "
                            "tools. Broadly supported but coarse and historically "
                            "weaker on security than Redfish — kept for interop, not "
                            "recommended as the primary surface on new builds."
                        ),
                        novice=(
                            "These are two older ways of talking to a "
                            "server. IPMI 2.0 can read sensors and "
                            "control power, and its Serial-over-LAN "
                            "feature carries the server's text console "
                            "across the network. SNMP lets a monitoring "
                            "system ask for a reading (a get) or be told "
                            "when something goes wrong (a trap). Many "
                            "older management and monitoring tools speak "
                            "only these two, and nearly everything "
                            "supports them. They are less detailed than "
                            "Redfish, and their security record is "
                            "weaker. They are kept so that old tools keep "
                            "working. They are not the recommended main "
                            "method for new installations."
                        ),
                        expert=(
                            "IPMI 2.0 with Serial-over-LAN and SNMP gets "
                            "and traps, for legacy tools. Coarse and "
                            "historically weaker on security than "
                            "Redfish; interop only on new builds."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="presence",
        name="Remote presence",
        blurb=(
            L(
                standard=(
                    "Being at the server without being at the server: seeing its "
                    "console, mounting media to it, and reaching it from the front "
                    "panel or a phone."
                ),
                novice=(
                    "These features let you work on a server as if you "
                    "were standing in front of it when you are somewhere "
                    "else. You can see what is on its screen, hand it an "
                    "installation disc that is really a file on your own "
                    "computer, and connect to it from its front panel or "
                    "from a phone."
                ),
                expert=(
                    "Remote console, remote media, and local access from "
                    "the front panel or a phone."
                ),
            )
        ),
        limits="Virtual Console/Media require Enterprise or higher",
        region_ids=["kvm", "vmedia", "direct"],
        options=[
            CatalogOption(
                id="pres-vconsole",
                name="Virtual Console (KVM)",
                summary="See and drive the real console remotely.",
                details=(
                    L(
                        standard=(
                            "Remote keyboard, video and mouse redirection: the host's "
                            "actual screen — BIOS setup, boot menu, a kernel panic — "
                            "relayed over the network in a browser. The difference "
                            "between rebooting blind and watching what the server "
                            "does. Licensed (Enterprise+)."
                        ),
                        novice=(
                            "Virtual Console sends the server's real "
                            "screen to a web browser somewhere else, and "
                            "sends your keyboard and mouse back to the "
                            "server. You see whatever a monitor plugged "
                            "into the machine would show: the BIOS setup "
                            "pages, the menu for choosing what to start "
                            "from, or the error screen when the operating "
                            "system crashes (a kernel panic). Without it, "
                            "you restart a distant server and wait, with "
                            "no idea what it is doing. With it, you "
                            "watch. It needs an Enterprise license or "
                            "higher."
                        ),
                        expert=(
                            "Remote KVM redirection of the host's actual "
                            "screen, BIOS setup to kernel panic, in a "
                            "browser. Enterprise and above."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pres-vmedia",
                name="Virtual Media",
                summary="Mount an ISO to a server anywhere.",
                details=(
                    L(
                        standard=(
                            "Presents a remote ISO or drive to the host as a USB "
                            "CD/DVD or disk. With Virtual Console it turns a headless "
                            "server on another continent into one you can install an "
                            "OS on from your desk. Licensed (Enterprise+)."
                        ),
                        novice=(
                            (
                                term(
                                    "Virtual Media",
                                    "Virtual Media takes a disc image (an "
                                    "ISO file) or a drive on your own "
                                    "computer and shows it to the distant "
                                    "server as if a USB disc drive had just "
                                    "been plugged into it.",
                                )
                                + " Used with Virtual Console, it means a "
                                "server on another continent, with no "
                                "screen or keyboard attached, can have "
                                "an operating system installed on it "
                                "from your desk. It needs an Enterprise "
                                "license or higher."
                            )
                        ),
                        expert=(
                            "Presents a remote ISO or drive to the host "
                            "as USB CD/DVD or disk. With Virtual Console, "
                            "a headless OS install from anywhere. "
                            "Enterprise and above."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pres-direct",
                name="iDRAC Direct",
                summary="Front micro-USB laptop access, no network.",
                details=(
                    "A micro-USB port on the server's front: connect a laptop "
                    "and reach the full iDRAC interface over USB with no "
                    "network configured. The rescue path when management "
                    "networking is broken or not yet set up."
                ),
            ),
            CatalogOption(
                id="pres-quicksync",
                name="Quick Sync 2",
                summary="Bluetooth/Wi-Fi management from a phone at the rack.",
                details=(
                    "A bezel module that pairs over Bluetooth (and Wi-Fi) with "
                    "the OpenManage Mobile app, so a technician standing at the "
                    "rack can read inventory and health and push basic config "
                    "from a phone — useful for at-the-rack work without a "
                    "crash cart."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Lifecycle & automation",
        blurb=(
            L(
                standard=(
                    "The embedded engine that deploys, updates and configures the "
                    "server without external media — and the automation built on top "
                    "of it for whole fleets."
                ),
                novice=(
                    "Built into the controller is a tool that can install "
                    "an operating system, update the server's firmware "
                    "and set the server up. It needs no disc or USB "
                    "stick, because it carries what it needs with it. On "
                    "top of that tool sit the features that do the same "
                    "jobs automatically for hundreds of servers at once."
                ),
                expert=(
                    "The embedded Lifecycle Controller (deploy, update, "
                    "configure with no external media) and the fleet "
                    "automation built on it."
                ),
            )
        ),
        limits="Auto config & telemetry need Enterprise/Datacenter",
        region_ids=["flash", "monitor"],
        options=[
            CatalogOption(
                id="lc-controller",
                name="Lifecycle Controller",
                summary="On-board deploy, update, configure, diagnose (F10).",
                details=(
                    L(
                        standard=(
                            "The embedded engine in flash — reached with F10 at boot "
                            "or through Redfish/RACADM — that deploys operating "
                            "systems, applies firmware, configures hardware and runs "
                            "diagnostics, using its own driver repository and hardware "
                            "inventory. It works on a bare server with no OS installed."
                        ),
                        novice=(
                            (
                                term(
                                    "Lifecycle Controller",
                                    "The Lifecycle Controller is a tool "
                                    "stored in the controller's flash "
                                    "memory, so it is always there.",
                                )
                                + " You reach it by pressing F10 while the "
                                "server starts, or from far away through "
                                "Redfish or RACADM. It can install an "
                                "operating system, update firmware, set "
                                "up the hardware and run tests on it. It "
                                "brings its own collection of drivers, "
                                "the small programs an operating system "
                                "needs to use each part, and its own "
                                "list of the hardware that is fitted. "
                                "Because of that it works on a brand-new "
                                "server with nothing installed on it."
                            )
                        ),
                        expert=(
                            "Embedded in flash, reached by F10 or "
                            "Redfish/RACADM: OS deployment, firmware "
                            "update, hardware configuration and "
                            "diagnostics from its own driver repository "
                            "and inventory. Works on a bare server."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="lc-scp",
                name="Server Configuration Profiles",
                summary="Export/import a whole server config as one file.",
                details=(
                    L(
                        standard=(
                            "A Server Configuration Profile (SCP) captures BIOS, "
                            "iDRAC, RAID and NIC settings as a single XML/JSON "
                            "document. Export from a golden server, import to a "
                            "hundred others — configuration as a versionable "
                            "artifact rather than a checklist."
                        ),
                        novice=(
                            (
                                "A Server Configuration Profile, or SCP, "
                                "is "
                                + term(
                                    "Server Configuration Profile",
                                    "one file that records how a server is "
                                    "set up",
                                )
                                + ": its BIOS settings, its iDRAC "
                                "settings, how its disks are grouped "
                                "(RAID) and how its network ports are "
                                "configured. The file is in XML or JSON, "
                                "both plain text formats. Set one server "
                                "up exactly right, save its profile, and "
                                "load that file onto a hundred others. "
                                "The setup is then a file that can be "
                                "stored, compared and tracked from "
                                "version to version. It is no longer a "
                                "list of steps somebody has to follow by "
                                "hand."
                            )
                        ),
                        expert=(
                            "SCP: BIOS, iDRAC, RAID and NIC settings as "
                            "one XML/JSON document. Export from a golden "
                            "server, import to the fleet, keep it under "
                            "version control."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="lc-ztp",
                name="Zero-Touch Provisioning",
                summary="Servers configure themselves on first power-on.",
                details=(
                    "On first AC, iDRAC reaches out to a provisioning server "
                    "and pulls a Server Configuration Profile automatically — "
                    "so a rack of new servers configures and deploys with no "
                    "technician touching each one. Requires automatic server "
                    "configuration (Enterprise+)."
                ),
            ),
            CatalogOption(
                id="lc-telemetry",
                name="Telemetry streaming",
                summary="High-rate metrics pushed to a collector.",
                details=(
                    "iDRAC streams detailed sensor and performance metric "
                    "reports out to an external collector (over Redfish) at "
                    "configurable rates — the raw material for predictive "
                    "analytics that catch a failing part or a thermal drift "
                    "weeks early. A Datacenter-tier feature."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power control",
        blurb=(
            L(
                standard=(
                    "Limits on what the server draws, set from iDRAC and enforced "
                    "by slowing the host's processors."
                ),
                novice=(
                    "iDRAC can be told the most power the server should use. "
                    "It keeps to that by making the server's processors run "
                    "slower, which also makes the server's work slower."
                ),
                expert="Host power limits enforced from iDRAC by performance adjustment.",
            )
        ),
        limits="Power capping needs Enterprise or Datacenter",
        region_ids=["monitor"],
        options=[
            CatalogOption(
                id="pwr-cap",
                name="Power capping",
                summary="A ceiling on server power, with a floor under it.",
                details=(
                    L(
                        standard=(
                            "Set a limit in watts (Configuration, Power Management, "
                            "or RACADM) and performance is adjusted to stay near "
                            "it. Power may exceed it until the adjustment "
                            "completes, and a limit under the minimum recommended "
                            "value may not hold. It needs an Enterprise or "
                            "Datacenter licence and is no substitute for a breaker "
                            "sized for the peak. The Power cap page shows the floor."
                        ),
                        novice=(
                            "You type in a number of watts, and the server slows "
                            "itself to stay close to it. It can go over for a "
                            "moment while it is still slowing down. If the number "
                            "is very low the server may not manage it at all, "
                            "because some parts need their power whatever you ask. "
                            "You need the Enterprise or Datacenter license. It "
                            "does not replace the breaker, the safety switch on "
                            "the circuit. The Power cap page shows this working."
                        ),
                        expert=(
                            "Watt limit by web UI or RACADM; transient excess; may "
                            "not hold under the recommended minimum. Enterprise or "
                            "Datacenter. Not circuit protection."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Security & integrity",
        blurb=(
            L(
                standard=(
                    "Keeping the management plane — the most privileged access a "
                    "server has — trustworthy: verified firmware, locked "
                    "configuration, and strong authentication."
                ),
                novice=(
                    "Whoever controls iDRAC controls the server "
                    "completely. It can turn the machine off, change its "
                    "settings and replace its software. Nothing else on "
                    "the server has that much power, so it has to be "
                    "protected. Three things do that: checking that the "
                    "firmware is genuine before it runs, locking the "
                    "settings so they cannot be changed, and making sure "
                    "that a person logging in is who they claim to be."
                ),
                expert=(
                    "Protecting the most privileged plane on the server: "
                    "verified firmware, lockdown, strong authentication."
                ),
            )
        ),
        limits="Lockdown & advanced features need Enterprise/Datacenter",
        region_ids=["rot", "soc"],
        options=[
            CatalogOption(
                id="sec-rot",
                name="Silicon Root of Trust",
                summary="Cryptographic firmware verification from power-on.",
                details=(
                    L(
                        standard=(
                            "A hardware-anchored chain that verifies iDRAC and BIOS "
                            "firmware signatures against keys fused into silicon "
                            "before that code is allowed to run, so tampering is "
                            "caught at boot. The foundation the other security "
                            "features build on."
                        ),
                        novice=(
                            "Every piece of firmware carries a signature, "
                            "a mathematical seal that only its real maker "
                            "can produce. When the server gets power, "
                            "hardware checks the seal on the iDRAC "
                            "firmware and on the BIOS firmware before "
                            "either is allowed to run. The keys used for "
                            "the check are fused into a chip at the "
                            "factory, so they cannot be altered "
                            "afterward. If someone has tampered with the "
                            "firmware, the check fails as the machine "
                            "starts. This check is called the root of "
                            "trust, and the other security features all "
                            "rely on it."
                        ),
                        expert=(
                            "Hardware-anchored chain: iDRAC and BIOS "
                            "signatures verified against silicon-fused "
                            "keys before execution. The base for every "
                            "other security feature."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sec-lockdown",
                name="System Lockdown Mode",
                summary="Freeze configuration and firmware against changes.",
                details=(
                    "A single switch that blocks configuration and firmware "
                    "changes across iDRAC and BIOS — accidental or malicious — "
                    "until an administrator explicitly lifts it. Prevents "
                    "drift and unauthorized updates on production fleets. "
                    "Licensed (Enterprise+)."
                ),
            ),
            CatalogOption(
                id="sec-scv",
                name="Secured Component Verification",
                summary="Prove the hardware matches what shipped.",
                details=(
                    L(
                        standard=(
                            "A cryptographic inventory certificate generated at the "
                            "factory that iDRAC checks against the components actually "
                            "present — supply-chain assurance that no part was swapped "
                            "between the factory and the rack."
                        ),
                        novice=(
                            "When the server is built, the factory makes "
                            "a signed list of every part inside it. The "
                            "list is sealed in a way that cannot be "
                            "forged. When the server arrives, iDRAC "
                            "compares that list with the parts it "
                            "actually finds. If they match, nobody "
                            "swapped a part somewhere between the factory "
                            "and the rack. Dell calls this Secured "
                            "Component Verification."
                        ),
                        expert=(
                            "Factory-generated cryptographic inventory "
                            "certificate checked by iDRAC against "
                            "installed components: supply-chain assurance "
                            "from factory to rack."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sec-mfa",
                name="Multi-factor authentication",
                summary="MFA and directory integration for iDRAC logins.",
                details=(
                    "Two-factor authentication (including RSA SecurID on "
                    "recent firmware) and directory services (Active "
                    "Directory/LDAP) for iDRAC access, so the management "
                    "controller is not guarded by a single shared password. "
                    "Advanced options are gated by license."
                ),
            ),
        ],
    ),
]
