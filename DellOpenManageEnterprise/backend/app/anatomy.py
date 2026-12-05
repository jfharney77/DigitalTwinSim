"""Map data: OpenManage Enterprise drawn as one console over a fleet.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized. It is a logical map, not a picture of a rack or of the product's
screens.

Top to bottom:

* two **catalogs**, drawn the same size: Dell's online catalog and a custom
  repository on a network share. Either can feed a baseline;
* the **console**, one band across the full width. It is the only shape on
  the map that reaches across all three groups, and the tests pin that;
* its services in the order the work happens, left to right: **discovery
  and inventory**, the **firmware baseline**, the **compliance report**,
  the **update jobs**, and off to the right **configuration compliance**;
* six **iDRACs**, each directly above its own **host**. The management
  network (drawn by the frontend as a bus with six drops) ends at the
  iDRACs. Nothing from the console is drawn at or below host level;
* three **group** labels, one under each pair of servers;
* and at the bottom the **workloads** the servers exist to carry.

The geometry lessons, all pinned by tests: one console spans every group
and nothing else does; every host has its own iDRAC between it and the
console; the report sits left of the job engine; and the data path is on the
far side of the servers from everything that manages them.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ConsoleAnatomy, ConsoleRegion, SourceLink, Stat

_UG = "https://www.dell.com/support/manuals/en-us/dell-openmanage-enterprise/ome_p_4_8_user_guide/"

_GROUP_X = {"web": 4.0, "db": 36.0, "virt": 68.0}
_SERVER_W = 13.0
_SERVER_GAP = 2.0

_SERVER_NOTE = (
    " The six servers, their groups and their firmware versions are "
    "illustrative; OpenManage Enterprise is documented to manage up to "
    "8,000 devices from one console."
)


def _column(group: str, i: int) -> float:
    return _GROUP_X[group] + i * (_SERVER_W + _SERVER_GAP)


def _idrac(group: str, i: int, dev: str) -> ConsoleRegion:
    return ConsoleRegion(
        id=f"idrac-{dev}", kind="idrac", label="iDRAC",
        x=_column(group, i), y=32, w=_SERVER_W, h=5,
        description=(
            f"The iDRAC of {dev}: the integrated Dell Remote Access "
            "Controller, a management processor on the server's "
            "motherboard with its own network port, its own firmware and "
            "its own power, running whether or not the host is. It is the "
            "only part of the server the console talks to. An inventory is "
            "a question put to the iDRAC. An update is a package handed to "
            "the iDRAC, which either applies it at once or holds it in its "
            "job queue until the host next restarts. The DellIDRAC twin in "
            "this repository shows one of these from the inside, and its "
            "firmware-rollback scenario is one server's view of what this "
            "console does to many."
        ),
    )


def _host(group: str, i: int, dev: str, role: str) -> ConsoleRegion:
    return ConsoleRegion(
        id=f"host-{dev}", kind="server", label=dev,
        x=_column(group, i), y=38, w=_SERVER_W, h=11,
        description=(
            f"{dev}, a PowerEdge server {role}. This block is the host "
            "itself: processors, memory, the BIOS, the network adapter and "
            "the RAID controller. It is the part that carries traffic and "
            "the part that goes out of service during a reboot. The "
            "console never addresses it directly; it reaches it through "
            "the iDRAC drawn above. On the trace page the block is drawn "
            "dashed in amber while the host is down for its planned "
            "restart." + _SERVER_NOTE
        ),
    )


def _group(slug: str, label: str, what: str) -> ConsoleRegion:
    return ConsoleRegion(
        id=f"group-{slug}", kind="group", label=label,
        x=_GROUP_X[slug], y=51, w=2 * _SERVER_W + _SERVER_GAP, h=4,
        description=(
            f"{what} A group is the unit a baseline targets: when creating "
            "a baseline the choice is Select Devices or Select Groups. "
            "OpenManage Enterprise has system groups it creates itself, "
            "static groups made by adding specific devices, and query "
            "groups whose membership follows criteria you define. Dell's "
            "guide notes that changing a group does not refresh firmware "
            "compliance automatically; a check has to be started. In this "
            "twin a group is also the unit of availability: the reboots "
            "roll through a pair one server at a time."
        ),
    )


def _workload(slug: str, label: str, what: str) -> ConsoleRegion:
    return ConsoleRegion(
        id=f"workload-{slug}", kind="workload", label=label,
        x=_GROUP_X[slug], y=58, w=2 * _SERVER_W + _SERVER_GAP, h=6,
        description=(
            f"{what} This is what the pair of servers above exists to do, "
            "and it is drawn at the bottom of the map on purpose: as far "
            "from the console as the page allows. No request to this "
            "service passes through OpenManage Enterprise. If the console "
            "were switched off, this block would not notice. It stays lit "
            "on every step of the trace, because one server of the pair is "
            "always up, including during the maintenance window."
        ),
    )


ANATOMY = ConsoleAnatomy(
    id="openmanage-enterprise",
    name="OpenManage Enterprise · one console, one baseline, many servers",
    vendor="Dell Technologies",
    form_factor="Software: a virtual appliance (no hardware of its own)",
    generation="OpenManage Enterprise 4.8 (initial release September 2026)",
    year=2026,
    width=100,
    height=66,
    overview=L(
        novice=(
            "Every server contains firmware: built-in software that runs "
            "the hardware itself, such as the BIOS that starts the machine "
            "and the code inside the network card and disk controller. "
            "Firmware gets updates, for security fixes and bug fixes, and "
            "installing most of them means restarting the server. With one "
            "server that is a chore. With hundreds it is a real problem: "
            "which ones are behind, on which part, and when can each be "
            "restarted? Dell OpenManage Enterprise is a management program "
            "for that. It runs as a virtual machine, separate from the "
            "servers, and talks to a small management computer built into "
            "each Dell server, called iDRAC. Its central idea is the "
            "baseline. You declare once which firmware versions a group of "
            "servers should run. The program compares every server with "
            "that declaration and reports the differences, part by part. "
            "You then send the updates to wait on each server, and they "
            "install at a restart you schedule. The map shows the program "
            "as one band across the top with six servers beneath, and the "
            "services those servers carry at the very bottom, away from "
            "the program. This twin follows one baseline from start to "
            "finish and counts restarts nobody planned. That count stays "
            "at zero. The restarts that are planned are real downtime, "
            "and the story does not hide them."
        ),
        plain=(
            "Dell OpenManage Enterprise is a one-to-many management "
            "console for PowerEdge servers. It runs as a virtual appliance "
            "and reaches each server through its iDRAC, the management "
            "controller on the motherboard. For firmware, its method is "
            "the baseline: a catalog of versions tied to a set of servers "
            "or groups. The console compares its inventory of every "
            "server with the baseline, reports drift per component, and "
            "sends updates that either apply at once or wait for the next "
            "reboot. The map draws the console as one band over three "
            "groups of two servers, each server under its own iDRAC, with "
            "the services they carry at the bottom. The trace follows one "
            "baseline: discover, inventory, choose a catalog, declare the "
            "baseline, find drift, stage updates, reboot in a maintenance "
            "window, take a fresh inventory, and only then call the fleet "
            "compliant. Unplanned reboots stay at zero. The planned "
            "reboots are the cost."
        ),
        standard=(
            "Dell OpenManage Enterprise (OME, 4.8 as of September 2026) is "
            "a web-based, one-to-many systems management console "
            "delivered as a virtual appliance. It manages PowerEdge "
            "servers through each one's iDRAC (integrated Dell Remote "
            "Access Controller), and Dell documents it for up to 8,000 "
            "managed devices per console. The one idea in this twin is "
            "that the fleet is managed against a declared baseline, not "
            "one server at a time. A firmware baseline binds a catalog "
            "(Dell's online catalog, or a custom repository built with "
            "Dell Repository Manager) to devices or groups. The console "
            "compares its stored inventory of every server with it, "
            "reports drift per component with a reboot requirement, and "
            "Make Compliant sends the updates either to apply now or to "
            "stage for the next server reboot. The map draws that "
            "literally: one console band spans all three groups and "
            "nothing else does; every host sits under its own iDRAC, "
            "which is as far as the management network goes; and the "
            "workloads are at the bottom, off the console's path. The "
            "hero counters are unplannedReboots, which exists to be 0, "
            "and devicesOutOfBaseline, computed on every step from the "
            "console's inventory and falling to 0 only when a fresh "
            "inventory proves it. The honest cost is the maintenance "
            "window: each drifted server is out of service for its "
            "reboot, and that is the longest stage. The fleet, versions "
            "and timings here are illustrative."
        ),
        technical=(
            "OME 4.8: virtual appliance, one-to-many, iDRAC-mediated "
            "(Redfish or WS-Man), up to 8,000 managed devices per Dell. "
            "Firmware workflow: catalog (Dell Enterprise Catalog, "
            "Infrastructure Update Catalog, or Network Path from Dell "
            "Repository Manager) -> baseline over devices or groups -> "
            "Check Compliance against stored inventory -> Make Compliant "
            "(Reboot server immediately, or Stage for next server reboot) "
            "-> inventory -> Check Compliance. Map: console band spans "
            "all groups; iDRAC between console and each host; workloads "
            "below, off the management path. Counters: unplannedReboots "
            "constrained to 0; devicesOutOfBaseline derived per step from "
            "inventory vs baseline. Longest stage: the rolling "
            "maintenance-window reboots. Fleet and timings illustrative."
        ),
        expert=(
            "OME 4.8. Catalog -> baseline -> compliance -> staged Make "
            "Compliant -> window reboot -> re-inventory -> compliant. "
            "Console to iDRAC only; not in the data path. Drift is "
            "inventory vs baseline, so it clears on inventory, not on job "
            "completion."
        ),
    ),
    regions=[
        ConsoleRegion(
            id="catalog-online", kind="catalog", label="Dell online catalog",
            x=4, y=2, w=28, h=6,
            description=L(
                standard=(
                    "A catalog is "
                    + term("firmware catalog", "the list of firmware and driver versions available for each server model")
                    + ". This one is fetched from Dell: in OpenManage "
                      "Enterprise 4.8 the choices are the Dell Enterprise "
                      "Catalog and the Infrastructure Update Catalog, "
                      "refreshed manually or automatically on a daily or "
                      "weekly schedule. It is the least work and always "
                      "current. The price is that the desired state moves when "
                      "Dell publishes, not when you decide. Dell KB 000412381 "
                      "records a case from January 2026: catalog 26.01.05 "
                      "carried a Dell Connectivity Client component that "
                      "OpenManage Enterprise did not yet support and that "
                      "restarted servers although it was marked as needing no "
                      "reboot. Dell removed it in the next catalog and added "
                      "support in version 4.6.0. The trace in this twin does "
                      "not use this catalog."
                ),
                novice=(
                    "A catalog is a list of the firmware and driver versions "
                    "that exist for each model of server. This one comes "
                    "straight from Dell, and the console can fetch it again by "
                    "hand or automatically every day or every week. It is the "
                    "least work, and it is always up to date. The price is "
                    "that the versions your servers are measured against "
                    "change when Dell publishes, and not when you decide. "
                    "Dell's knowledge base records a case from January 2026. A "
                    "catalog carried a component that the console did not yet "
                    "support, and it restarted servers although it was marked "
                    "as needing no restart. Dell removed it from the next "
                    "catalog. The trace in this twin does not use this "
                    "catalog."
                ),
                expert=(
                    "Dell Enterprise Catalog or Infrastructure Update Catalog "
                    "(OME 4.8), refreshed manually, daily or weekly. Desired "
                    "state moves when Dell publishes. KB 000412381: catalog "
                    "26.01.05 carried a Dell Connectivity Client component "
                    "that rebooted servers marked no-reboot; removed in the "
                    "next catalog, supported from 4.6.0. Not used by the "
                    "trace."
                ),
            ),
        ),
        ConsoleRegion(
            id="catalog-custom", kind="catalog", label="Custom repository",
            x=36, y=2, w=28, h=6,
            description=L(
                standard=(
                    "A catalog and its update packages kept on your own "
                    "network share (NFS, CIFS, HTTP or HTTPS) and added to the "
                    "console as a Network Path. It is built with Dell "
                    "Repository Manager, a separate free application in the "
                    "OpenManage family that assembles custom repositories of "
                    "Dell Update Packages and the catalog file describing "
                    "them. The versions in it are the ones you chose and "
                    "tested, and they change only when you rebuild it. It is "
                    "also the option for a site with no route to dell.com. "
                    "This is the catalog the trace chooses. Dell's guide notes "
                    "that for shares on Windows Server 2019 or later the "
                    "catalog must come from Repository Manager 3.3.2 or later."
                ),
                novice=(
                    "A catalog of your own, kept with its update files on a "
                    "file server inside your network. You build it with Dell "
                    "Repository Manager, a separate free program from Dell "
                    "that collects the update installers you choose and writes "
                    "the list describing them. The versions in it are the ones "
                    "you picked and tested, and they change only when you "
                    "rebuild it. A site with no connection to Dell's website "
                    "has to work this way. This is the catalog the trace uses."
                ),
                expert=(
                    "Catalog and DUPs on an NFS, CIFS, HTTP or HTTPS share, "
                    "added as a Network Path; built with Dell Repository "
                    "Manager. Changes only on rebuild; the option for sites "
                    "with no route to dell.com. The trace's catalog. For "
                    "shares on Windows Server 2019 or later the catalog must "
                    "come from Repository Manager 3.3.2 or later (Dell)."
                ),
            ),
        ),
        ConsoleRegion(
            id="console", kind="console", label="OpenManage Enterprise console",
            x=4, y=11, w=92, h=6,
            description=L(
                standard=(
                    "The console itself: a virtual appliance with a web "
                    "interface and an API, not software installed on the "
                    "servers. Dell lists it for VMware ESXi, Microsoft "
                    "Hyper-V, KVM and other hypervisors, managing up to 8,000 "
                    "devices, or monitoring up to 25,000. It is drawn as one "
                    "band across all three groups because that is the claim: "
                    "one place holds the inventory of every server and one "
                    "declaration covers them all. It holds data about servers "
                    "and sends instructions to their iDRACs. It carries none "
                    "of their traffic, which is why it sits at the top of the "
                    "map and the workloads at the bottom. Installing and "
                    "using it needs no licence, according to Dell's support "
                    "article; some features described elsewhere on this map "
                    "do."
                ),
                novice=(
                    "The console itself. It is a virtual appliance, a "
                    "ready-made virtual machine with a web page to work in, "
                    "and it is not installed on the servers it manages. The "
                    "map draws it as one band across all three groups of "
                    "servers because that is the point of it: one place knows "
                    "what is in every server, and one statement covers them "
                    "all. It holds information about servers and sends "
                    "instructions to their iDRACs, the management computers on "
                    "their motherboards. None of the servers' real work passes "
                    "through it, which is why it is at the top of the map and "
                    "the work is at the bottom. Dell's support article says it "
                    "needs no licence to install and use. Some features "
                    "described elsewhere on this map do need one."
                ),
                expert=(
                    "A virtual appliance with a web UI and API, on ESXi, "
                    "Hyper-V, KVM and other hypervisors (Dell): up to 8,000 "
                    "managed devices, or 25,000 monitored. One inventory and "
                    "one declaration across all groups. Control only: it "
                    "carries no workload traffic. No licence to install or use "
                    "(Dell); some features elsewhere on the map are licensed."
                ),
            ),
        ),
        ConsoleRegion(
            id="inventory-svc", kind="inventory", label="Discovery + inventory",
            x=4, y=19, w=16, h=6,
            description=L(
                standard=(
                    "Two jobs that together make up what the console knows. "
                    "Discovery scans an address range with credentials and "
                    "onboards what it finds; for PowerEdge servers Dell lists "
                    "Redfish and WS-Man as the protocols to the iDRAC. "
                    "Inventory then reads each device's hardware and firmware "
                    "versions and stores them. The stored copy is what every "
                    "compliance report is computed from. It is a snapshot: "
                    "Dell KB 000510650 states that the console does not "
                    "continuously poll devices for firmware changes outside "
                    "scheduled or triggered inventory tasks. Inventory runs "
                    "on a schedule and on demand; Dell's guide does not state "
                    "a default interval on the pages this twin used, so none "
                    "is given here."
                ),
                novice=(
                    "Two jobs that between them make up everything the console "
                    "knows. Discovery tries a range of network addresses with "
                    "a user name and password and adds the devices that "
                    "answer. Inventory then reads what each device contains "
                    "and which firmware versions it runs, and stores that. "
                    "Every compliance report is worked out from the stored "
                    "copy. The copy is like a photograph. Dell states that the "
                    "console does not keep watching servers for firmware "
                    "changes between inventories. Inventory is taken on a "
                    "schedule and when someone asks for it. The pages this "
                    "twin used give no default for how often, so none is given "
                    "here."
                ),
                expert=(
                    "Discovery onboards from an address range with credentials "
                    "(Redfish and WS-Man to the iDRAC, per Dell). Inventory "
                    "stores hardware and firmware versions, the basis of every "
                    "report. A snapshot: no polling for firmware changes "
                    "between inventory tasks (KB 000510650). Default interval "
                    "not stated on the pages used."
                ),
            ),
        ),
        ConsoleRegion(
            id="baseline-svc", kind="baseline", label="Firmware baseline",
            x=23, y=19, w=16, h=6,
            description=L(
                standard=(
                    "A baseline is "
                    + term("firmware baseline", "a catalog bound to a set of devices or groups, with a name")
                    + ". That is the whole object, and it is the centre of "
                      "this twin: desired state, declared once, for many "
                      "servers. It lives under Configuration > Firmware/Driver "
                      "Compliance. Creating one writes nothing to any server; "
                      "Dell's guide says non-compliant devices are not updated "
                      "automatically and should be updated in a maintenance "
                      "window. The dialog also offers an option to select only "
                      "components that need no reboot. A baseline persists "
                      "after the fleet reaches it, so the next compliance "
                      "check measures against the same declaration."
                ),
                novice=(
                    "A baseline is a catalog tied to a set of servers or "
                    "groups and given a name. Nothing more. It is the centre "
                    "of this twin: what the servers should be running, stated "
                    "once, for many of them. Making a baseline changes nothing "
                    "on any server. Dell's guide says servers that do not "
                    "match are not updated automatically and should be updated "
                    "in a maintenance window. The baseline remains after every "
                    "server matches it, so the next check measures against the "
                    "same statement."
                ),
                expert=(
                    "A named catalog bound to devices or groups, under "
                    "Configuration > Firmware/Driver Compliance. Declared "
                    "desired state; creating it writes nothing (Dell: "
                    "non-compliant devices are not updated automatically). "
                    "Offers a no-reboot-components option. Persists as the "
                    "reference after convergence."
                ),
            ),
        ),
        ConsoleRegion(
            id="report-svc", kind="report", label="Compliance report",
            x=42, y=19, w=16, h=6,
            description=L(
                standard=(
                    "Check Compliance compares the stored inventory with the "
                    "baseline; View Report shows the result. Each row is one "
                    "component on one device with its current version, the "
                    "baseline version, a status and a Reboot Required value. "
                    "The statuses in Dell's guide are OK, Upgrade, Critical "
                    "(behind, and the update is rated Recommended or Urgent), "
                    "Warning (behind, rated Optional), Downgrade (ahead of the "
                    "baseline) and Unknown. Reboot Required reads Yes, If "
                    "Needed or No. A baseline takes the status of its least "
                    "compliant device. The report is drawn left of the job "
                    "engine because it comes first: Make Compliant is a "
                    "button on this report."
                ),
                novice=(
                    "The compliance check sets the console's stored record of "
                    "each server beside the baseline, and the report shows the "
                    "result. Each line is one part of one server. It gives the "
                    "version the part runs now, the version the baseline "
                    "wants, a status, and whether installing the update would "
                    "restart the server. A baseline as a whole takes the "
                    "status of its worst server. The report is drawn to the "
                    "left of the update jobs because it comes first. The "
                    "button that starts an update, Make Compliant, is on this "
                    "report."
                ),
                expert=(
                    "Check Compliance compares stored inventory to the "
                    "baseline; View Report lists, per component per device, "
                    "current version, baseline version, status (OK, Upgrade, "
                    "Critical, Warning, Downgrade, Unknown) and Reboot "
                    "Required (Yes, If Needed, No). A baseline takes its least "
                    "compliant device's status. Make Compliant starts here."
                ),
            ),
        ),
        ConsoleRegion(
            id="jobs-svc", kind="jobs", label="Update jobs",
            x=61, y=19, w=16, h=6,
            description=L(
                standard=(
                    "Make Compliant creates an update job. It can run now or "
                    "be scheduled, and for servers it asks one more question. "
                    "Reboot server immediately restarts the host as part of "
                    "the job, with a choice of graceful reboot, forced "
                    "shutdown or power cycle. Stage for next server reboot "
                    "delivers the update and leaves it to take effect "
                    "whenever the host next restarts. Options to reset the "
                    "iDRAC and to clear its job queue first are offered too. "
                    "Dell's guide allows one update task per target at a time "
                    "and notes that the console reboots the target server "
                    "even if the job fails in iDRAC. Staging is what lets the "
                    "restart happen at a time people chose, and it is why "
                    "unplanned reboots stay at zero in this trace."
                ),
                novice=(
                    "Pressing Make Compliant creates an update job. The job "
                    "can run now or at a time you set. For servers it asks one "
                    "more thing. One choice restarts the server as part of the "
                    "job. The other, staging, delivers the update and leaves "
                    "it waiting until the server next restarts, whenever that "
                    "is. Dell's guide allows one update job for a server at a "
                    "time, and notes that the console restarts the server even "
                    "if the job fails in the iDRAC. Staging is what lets the "
                    "restart happen at a time people chose. It is why this "
                    "trace has no unplanned restarts."
                ),
                expert=(
                    "Make Compliant creates the job, now or scheduled. Reboot "
                    "server immediately (graceful, forced shutdown or power "
                    "cycle) or Stage for next server reboot. Optional iDRAC "
                    "reset and job-queue clear. One update task per target; "
                    "the console reboots the target even if the iDRAC job "
                    "fails (Dell). Staging keeps unplanned reboots at zero in "
                    "the trace."
                ),
            ),
        ),
        ConsoleRegion(
            id="config-svc", kind="config", label="Config compliance",
            x=80, y=19, w=16, h=6,
            description=L(
                standard=(
                    "The same idea applied to settings. A compliance template "
                    "defines the desired configuration (BIOS, iDRAC and other "
                    "attributes), taken from a deployment template, a "
                    "reference server or an import. A configuration "
                    "compliance baseline ties it to devices, and the console "
                    "reports each as Compliant, Not compliant or Compliance "
                    "Incomplete. Remediation can be staged to the next "
                    "reboot. Dell's guide says servers need an "
                    "Enterprise-level licence for this, and Dell's support "
                    "article places configuration and drift detection under "
                    "the OpenManage Enterprise Advanced licence. The trace in "
                    "this twin follows a firmware baseline and never lights "
                    "this block; it is here because drift in settings is the "
                    "other half of the same problem."
                ),
                novice=(
                    "The same idea used for settings. A compliance template "
                    "lists the settings a server should have, and it can be "
                    "copied from a server that is set up correctly. Tie it to "
                    "a set of servers, and the console reports which ones "
                    "match. The fix can be held until the server's next "
                    "restart. This feature needs a licence. The trace in this "
                    "twin follows a firmware baseline and never lights this "
                    "block. It is on the map because settings that drift are "
                    "the other half of the same problem."
                ),
                expert=(
                    "A compliance template (BIOS, iDRAC and other attributes, "
                    "from a deployment template, reference server or import) "
                    "bound to devices as a configuration baseline: Compliant, "
                    "Not compliant, Compliance Incomplete. Remediation can "
                    "stage to the next reboot. Licensed: Enterprise-level per "
                    "Dell's guide, Advanced per its support article. Never lit "
                    "by the trace."
                ),
            ),
        ),
        _idrac("web", 0, "web-1"),
        _idrac("web", 1, "web-2"),
        _idrac("db", 0, "db-1"),
        _idrac("db", 1, "db-2"),
        _idrac("virt", 0, "virt-1"),
        _idrac("virt", 1, "virt-2"),
        _host("web", 0, "web-1", "in the web pair"),
        _host("web", 1, "web-2", "in the web pair"),
        _host("db", 0, "db-1", "in the database pair"),
        _host("db", 1, "db-2", "in the database pair"),
        _host("virt", 0, "virt-1", "in the virtualization pair"),
        _host("virt", 1, "virt-2", "in the virtualization pair"),
        _group("web", "Group: Web", "The two web servers, as a static group."),
        _group("db", "Group: Database", "The two database servers, as a static group."),
        _group("virt", "Group: Virtualization", "The two hypervisor hosts, as a static group."),
        _workload("web", "Web traffic", "Requests from users to the website, shared between two servers."),
        _workload("db", "Database queries", "A database running as a pair, one node able to carry it alone."),
        _workload("virt", "Virtual machines", "Virtual machines that can run on either hypervisor host."),
    ],
    stats=[
        Stat(label="What it is", value="One-to-many systems management console for PowerEdge servers, delivered as a virtual appliance"),
        Stat(label="Version", value="4.8, initial release September 2026 (4.6 January 2026, 4.7 mid-2026)"),
        Stat(label="Scale (Dell)", value="Up to 8,000 managed devices per console; up to 25,000 monitor-only"),
        Stat(label="Reaches servers through", value="iDRAC, over Redfish or WS-Man; iDRAC firmware 2.50.50.50 or later for updates"),
        Stat(label="Catalog sources", value="Dell Enterprise Catalog, Infrastructure Update Catalog, or a Network Path (NFS, CIFS, HTTP, HTTPS) built with Dell Repository Manager"),
        Stat(label="Compliance statuses", value="OK, Upgrade, Critical, Warning, Downgrade, Unknown"),
        Stat(label="Update options", value="Update Now or Schedule Later; Reboot server immediately or Stage for next server reboot"),
        Stat(label="Licence", value="Console free to install and use; Advanced and Advanced+ licences add automation and integrations (Dell)"),
        Stat(label="Dell's claims", value="Up to 97% faster security operations and up to 3x faster detection of misconfigurations (Dell's product page; basis not checked here)"),
        Stat(label="Fleet in this twin", value="Six servers in three groups, four behind on eight components: illustrative"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell KB 000144728 — OpenManage Enterprise: How To Create a Firmware Baseline and Update Firmware",
            url="https://www.dell.com/support/kbdoc/en-us/000144728/openmanage-enterprise-how-to-create-a-firmware-baseline-and-update-firmware",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Update the device firmware and drivers (Make Compliant, server options, staged updates)",
            url=_UG + "update-the-device-firmware-and-drivers?guid=guid-9fa6938f-fc07-4bac-8067-940523b62316&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — View the baseline compliance report (columns, Reboot Required values)",
            url=_UG + "view-the-baseline-compliance-report?guid=guid-d0eaf47f-74f3-42f2-93b0-1476b2d0f920&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Managing device firmware and drivers (compliance statuses)",
            url=_UG + "managing-device-firmware-and-drivers?guid=guid-613d6883-0096-441c-bdad-58064e110d53&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Create a baseline",
            url=_UG + "create-a-baseline?guid=guid-2c8bc41e-ea12-42e5-86e4-4330bdbbd58c&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Add a catalog to the local network (Network Path, Dell Repository Manager)",
            url=_UG + "add-a-catalog-to-the-local-network?guid=guid-7bbdb301-041f-4c6f-ae11-21449dbf61e2&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Add a catalog from Dell.com",
            url=_UG + "add-a-catalog-from-dellcom?guid=guid-2960b72a-d4fd-4082-a918-bb5ba0dfc9ba&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Configuration compliance",
            url=_UG + "configuration-compliance?guid=guid-7cd1ffde-ead5-45ed-8440-aea4a527f708&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Managing devices and device groups",
            url=_UG + "managing-devices-and-device-groups?guid=guid-bf272438-771d-4432-a5dc-44c1421f0b57&lang=en-us",
        ),
        SourceLink(
            label="OME 4.8 User's Guide — Protocol support matrix for discovery",
            url=_UG + "protocol-support-matrix-for-device-discovery-and-alert-reception?guid=guid-c3274943-6cf3-46ce-a2a3-d2be5bf57a42&lang=en-us",
        ),
        SourceLink(
            label="Dell KB 000412381 — Server update catalog 26.01.05 carries unsupported firmware that causes an unintentional server restart",
            url="https://www.dell.com/support/kbdoc/en-bb/000412381/urgent-openmanage-enterprise-latest-update-catalog-carries-unsupported-firmware-that-can-cause-unintentional-server-restart?lang=en",
        ),
        SourceLink(
            label="Dell KB 000270340 — OpenManage Enterprise 4.3 applies filtered firmware causing unexpected restarts",
            url="https://www.dell.com/support/kbdoc/en-ck/000270340/openmanage-enterprise-la-versione-4-3-applica-un-firmware-filtrato-causando-riavvii-imprevisti?lang=en",
        ),
        SourceLink(
            label="Dell KB 000510650 — Inventory not reflecting updated firmware after external updates",
            url="https://www.dell.com/support/kbdoc/en-bf/000510650/how-to-openmanage-enterprise-inventory-not-reflecting-updated-firmware-after-external-updates",
        ),
        SourceLink(
            label="Dell KB 000175879 — Support for Dell OpenManage Enterprise (versions, scale, licences, plugins)",
            url="https://www.dell.com/support/kbdoc/000175879/",
        ),
        SourceLink(
            label="Dell KB 000490572 — OpenManage Enterprise 4.8 support matrix",
            url="https://www.dell.com/support/kbdoc/en-bf/000490572/openmanage-enterprise-4-8-support-matrix",
        ),
        SourceLink(
            label="Dell KB 000177083 — Support for Dell Repository Manager",
            url="https://www.dell.com/support/article/sln283183",
        ),
        SourceLink(
            label="Dell KB 000134013 — PowerEdge: How to update firmware remotely using the iDRAC web interface",
            url="https://www.dell.com/support/kbdoc/en-us/000134013/",
        ),
        SourceLink(
            label="Dell — OpenManage Enterprise product page (Dell's performance claims)",
            url="https://www.dell.com/en-us/lp/dt/open-manage-enterprise",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
BASELINE_INTRO_TITLE = L(
    novice="Say once what every server should run, then close the gap at a time you choose",
    plain="One baseline for the fleet, and no surprise reboots",
    standard="A fleet managed against a baseline",
    technical="OpenManage Enterprise: one firmware baseline from declaration to proven compliance",
    expert="devicesOutOfBaseline -> 0 on inventory; unplannedReboots = 0",
)

BASELINE_INTRO = L(
    novice=(
        "Six servers are running, and four of them have out-of-date "
        "built-in software, called firmware, though nobody knows that yet. "
        "Watch a management program find the servers, read what each one "
        "runs, and compare it with a single list of the versions they "
        "should run. That list, tied to the servers it applies to, is "
        "called a baseline. The program reports which servers differ, "
        "sends the updates to wait on them, and the updates install when "
        "each server is restarted during a planned night-time window. Two "
        "counts matter. Unplanned restarts stays at zero the whole way. "
        "Servers out of baseline drops to zero only after the program "
        "reads the servers again and sees it for itself. The longest step "
        "is the restarts, because that is time the servers really are off."
    ),
    plain=(
        "The trace follows one firmware baseline across six servers in "
        "three groups. The console discovers them, takes an inventory, a "
        "catalog is chosen, the baseline is declared, and the compliance "
        "report finds four servers behind. Updates are staged, applied at "
        "rolling reboots in a maintenance window, and confirmed by a "
        "fresh inventory. Unplanned reboots stay at 0. The console's "
        "count of servers out of baseline reaches 0 only at the fresh "
        "inventory, one step after the servers themselves are fixed. The "
        "table under the map is the fleet at each step."
    ),
    standard=(
        "The trace is the life of one firmware baseline on OpenManage "
        "Enterprise, across six servers in three groups. Discovery and "
        "inventory tell the console what is installed; a catalog and a "
        "baseline declare what should be; the compliance report lists "
        "the drift per component; Make Compliant stages the updates in "
        "the iDRAC job queues; a maintenance window applies them at two "
        "waves of planned reboots; and a fresh inventory proves the "
        "result. The hero counters are unplannedReboots, which exists to "
        "be 0, and devicesOutOfBaseline, recomputed on every step from "
        "the console's inventory. Beside it runs the twin's own view of "
        "the firmware actually on the servers, which reaches 0 one step "
        "earlier: the gap between the two is the reason to verify and "
        "not assume. The window is the longest stage because its cost "
        "is real downtime."
    ),
    technical=(
        "Steps 0-2: unmanaged, discovery, inventory. 3-5: catalog "
        "(Network Path), baseline over three groups, compliance report "
        "(4 devices, 8 components). 6: Make Compliant with Stage for "
        "next server reboot; iDRAC firmware applies in place. 7-8: "
        "window, two rolling waves, max dwell derived from "
        "server-minutes down. 9: re-inventory, devicesOutOfBaseline "
        "4 -> 0. 10: Check Compliance, compliant. Every counter is "
        "derived from the served device table."
    ),
    expert=(
        "Baseline lifecycle, 6 hosts: drift 4 -> staged -> applied in "
        "window (4 planned reboots, 0 unplanned) -> proven on "
        "re-inventory."
    ),
)
