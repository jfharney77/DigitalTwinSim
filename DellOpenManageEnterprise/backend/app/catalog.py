"""Capability catalog for the OpenManage Enterprise twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the map's
regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to systems management:
iDRAC, catalog, baseline, Dell Update Package, job queue and Lifecycle
Controller are spelled out on first use. Facts and option labels come from
Dell's OpenManage Enterprise 4.8 User's Guide and the Dell knowledge-base
articles listed in the anatomy sources; Dell's numeric claims are labelled as
Dell's, and what those pages do not state is said to be unstated."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_IDRACS = [f"idrac-{d}" for d in ("web-1", "web-2", "db-1", "db-2", "virt-1", "virt-2")]
_HOSTS = [i.replace("idrac-", "host-") for i in _IDRACS]
_GROUPS = ["group-web", "group-db", "group-virt"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="console",
        name="The console",
        blurb=L(
            standard=(
                "What you deploy: one virtual appliance that holds the "
                "inventory of every server and sends instructions to their "
                "management controllers."
            ),
            novice=(
                "The thing you install. It is one program, delivered as a "
                "ready-made virtual machine, that keeps a record of what is "
                "inside every server and tells each server's management chip "
                "what to do."
            ),
            expert=(
                "One virtual appliance: fleet inventory, and instructions to "
                "the iDRACs."
            ),
        ),
        limits="Dell documents up to 8,000 managed devices per console, or 25,000 in a monitor-only mode where plugins are not supported",
        region_ids=["console"],
        options=[
            CatalogOption(
                id="ome-appliance",
                name="OpenManage Enterprise virtual appliance",
                summary=(
                    "A web-based, one-to-many management console delivered "
                    "as a virtual machine; version 4.8 was first released "
                    "in September 2026."
                ),
                details=L(
                    standard=(
                        "OpenManage Enterprise is not installed on the servers "
                        "it manages. It is a virtual appliance placed on the "
                        "management network, and Dell's 4.8 support matrix "
                        "lists VMware ESXi, Microsoft Hyper-V, KVM, Nutanix "
                        "AHV, Proxmox VE and OpenShift as hosts for it. Dell's "
                        "support article says installing and using it needs no "
                        "licence. It reaches PowerEdge servers through their "
                        "iDRACs and can also discover chassis, switches, "
                        "storage and non-Dell servers, with less depth. This "
                        "twin sizes nothing: the six-server fleet is "
                        "illustrative, and Dell's sizing guidance for the "
                        "appliance is not reproduced here."
                    ),
                    novice=(
                        "OpenManage Enterprise does not go on the servers it "
                        "looks after. It is a virtual appliance, a complete "
                        "virtual machine that you start on a host you already "
                        "have, and it sits on the management network. Dell's "
                        "support article says installing and using it needs no "
                        "licence. It talks to each Dell PowerEdge server "
                        "through that server's iDRAC, the small management "
                        "computer built onto the motherboard. It can also find "
                        "other equipment, such as switches, storage and other "
                        "makers' servers, and it learns less about those. The "
                        "six servers in this twin are an illustration. Dell's "
                        "guidance on how large to make the appliance is not "
                        "repeated here."
                    ),
                    expert=(
                        "Virtual appliance on the management network; 4.8 "
                        "hosts per Dell's matrix: ESXi, Hyper-V, KVM, AHV, "
                        "Proxmox VE, OpenShift. No licence to install or use "
                        "(Dell). PowerEdge via iDRAC; chassis, switches, "
                        "storage and non-Dell servers with less depth. The "
                        "six-server fleet is illustrative and nothing here is "
                        "sized."
                    ),
                ),
            ),
            CatalogOption(
                id="one-at-a-time",
                name="One server at a time, through each iDRAC",
                summary=(
                    "The arrangement a console replaces: sign in to each "
                    "server's management controller and update it there."
                ),
                details=L(
                    standard=(
                        "Every iDRAC has its own web interface with an update "
                        "page. Dell's how-to for it describes uploading a "
                        "firmware image and choosing Install, Install and "
                        "Reboot, or Install Next Reboot. That works, and for "
                        "a handful of servers it is reasonable. What it lacks "
                        "is a declared target: nothing says what the fleet "
                        "should run, so nothing can report which servers "
                        "differ. The iDRAC twin in this repository follows "
                        "one controller through a firmware update and "
                        "rollback; this twin is the same act, declared once "
                        "and applied to many."
                    ),
                    novice=(
                        "Every server's iDRAC has its own web page where you "
                        "can upload new firmware, the software built into the "
                        "server's parts, and choose when to install it. That "
                        "works, and for a few servers it is a sensible way to "
                        "go. What is missing is any statement of what the "
                        "whole fleet is supposed to be running. With no stated "
                        "target, nothing can tell you which servers are "
                        "different from it. The iDRAC twin in this project "
                        "follows one server through an update this way. This "
                        "twin does the same thing, stated once and applied to "
                        "many servers."
                    ),
                    expert=(
                        "Per-iDRAC update page: Install, Install and Reboot, "
                        "Install Next Reboot. Fine for a handful. No declared "
                        "target, so no drift report. The iDRAC twin shows the "
                        "single-controller case."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="discovery",
        name="Discovery and inventory",
        blurb=L(
            standard=(
                "How the console learns that a server exists and what is "
                "installed on it. Every report is computed from this stored "
                "data."
            ),
            novice=(
                "How the console finds out that a server exists, and what "
                "parts and software versions it has. The console stores what "
                "it learns, and every report it gives later is worked out from "
                "that stored copy."
            ),
            expert=(
                "How devices are found and what is recorded about them. "
                "Reports are computed from this store."
            ),
        ),
        limits="The console does not poll for firmware changes between inventory tasks (Dell KB 000510650); the default inventory schedule is not stated on the pages this twin used",
        region_ids=["inventory-svc", *_IDRACS],
        options=[
            CatalogOption(
                id="discovery-job",
                name="Discovery job",
                summary=(
                    "Scans an address range with credentials and onboards "
                    "the devices it finds."
                ),
                details=L(
                    standard=(
                        "A discovery job takes addresses or ranges, a device "
                        "type and credentials. For PowerEdge servers Dell's "
                        "protocol matrix lists WS-Man (iDRAC9 only) and "
                        "Redfish, "
                        + term("Redfish", "a REST-style management API")
                        + ", for all iDRAC10 and for iDRAC9 from firmware "
                          "4.40.10.00. Alerts come back over SNMP. The job can "
                          "be scheduled to repeat, so servers added to a range "
                          "are picked up without anyone registering them by "
                          "hand."
                    ),
                    novice=(
                        "You give a discovery job a range of network "
                        "addresses, the kind of device to look for and a user "
                        "name and password. It tries each address and adds the "
                        "devices that answer. For Dell servers it speaks to "
                        "the iDRAC in one of two management languages, WS-Man "
                        "or the newer Redfish, depending on the iDRAC's age. "
                        "The job can repeat on a schedule. A server that is "
                        "later plugged in within the range is then found "
                        "without anyone entering it by hand."
                    ),
                    expert=(
                        "Addresses or ranges, device type, credentials. WS-Man "
                        "(iDRAC9 only) or Redfish (all iDRAC10; iDRAC9 from "
                        "4.40.10.00). Alerts return over SNMP. Recurring runs "
                        "pick up new servers in range."
                    ),
                ),
            ),
            CatalogOption(
                id="inventory-job",
                name="Inventory job",
                summary=(
                    "Reads each device's hardware and firmware versions "
                    "and stores them in the console."
                ),
                details=L(
                    standard=(
                        "Inventory is the console's knowledge of the fleet, "
                        "and it is a copy taken at a moment. It runs on a "
                        "schedule and on demand from Monitor > Inventory. "
                        "Dell's knowledge base is explicit that firmware "
                        "changed outside the console's own update workflow "
                        "will not appear until an inventory runs. After a "
                        "staged update the same is true: Dell's guide tells "
                        "the operator to wait for the update to finish on the "
                        "device and then collect inventory. An option on the "
                        "job also collects configuration inventory for "
                        "configuration compliance."
                    ),
                    novice=(
                        "Inventory is the console's knowledge of the fleet. It "
                        "is a copy taken at one moment, like a photograph, and "
                        "it does not update itself. It is taken on a schedule "
                        "and whenever someone asks. Dell is explicit about the "
                        "consequence: if firmware is changed some other way, "
                        "the console does not know until the next inventory. "
                        "The same holds after the console's own staged update. "
                        "Dell's guide tells the operator to wait for the "
                        "update to finish on the server and then take an "
                        "inventory. The same job can also read each server's "
                        "settings, for the settings check described further "
                        "down."
                    ),
                    expert=(
                        "A point-in-time copy, scheduled or on demand (Monitor "
                        "> Inventory). Out-of-band firmware changes and staged "
                        "updates are invisible until the next run (Dell KB and "
                        "guide). Optionally collects configuration inventory."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="groups",
        name="Device groups",
        blurb=L(
            standard=(
                "The unit a baseline targets. Grouping servers by role is what "
                "lets one declaration cover many of them."
            ),
            novice=(
                "A group is a named set of servers. A baseline, the statement "
                "of which versions servers should run, is aimed at groups. "
                "Putting servers that do the same job into one group is what "
                "lets a single statement cover many of them."
            ),
            expert=(
                "The baseline's target unit. Grouping by role makes one "
                "declaration cover many servers."
            ),
        ),
        limits="A static or query group can have only one parent group; changing a group does not refresh compliance automatically (Dell)",
        region_ids=_GROUPS,
        options=[
            CatalogOption(
                id="static-group",
                name="Static group",
                summary="A group made by adding specific devices to it.",
                details=L(
                    standard=(
                        "The simplest kind: an administrator picks the "
                        "members. The three groups in this twin are static. "
                        "A baseline that targets a static group covers "
                        "whatever is in the group when compliance is checked, "
                        "so adding a server to the group brings it under the "
                        "baseline at the next check."
                    ),
                    novice=(
                        "The simplest kind of group. An administrator chooses "
                        "the members one by one. The three groups in this twin "
                        "are made this way. A baseline aimed at the group "
                        "applies to whichever servers are in it at the moment "
                        "the check is run. So a server added to the group "
                        "comes under the baseline at the next check."
                    ),
                    expert=(
                        "Hand-picked members; this twin's three groups. "
                        "Membership is evaluated at check time, so an added "
                        "server is covered at the next check."
                    ),
                ),
            ),
            CatalogOption(
                id="query-group",
                name="Query group",
                summary=(
                    "A group whose membership is decided by criteria, "
                    "such as model or location."
                ),
                details=L(
                    standard=(
                        "Dell's guide describes query groups as dynamically "
                        "determined by matching devices against criteria you "
                        "define. A query group for a server model, used as a "
                        "baseline target, means a newly discovered server of "
                        "that model is held to the baseline without anyone "
                        "editing a list. Dell notes that a compliance check "
                        "must still be started manually after group "
                        "membership changes."
                    ),
                    novice=(
                        "Here nobody picks the members. You write a rule, such "
                        "as every server of a certain model, and the console "
                        "puts in every server that fits. Use such a group as a "
                        "baseline's target, and a newly found server of that "
                        "model is held to the baseline without anyone editing "
                        "a list. Dell notes one catch. After the membership "
                        "changes, somebody still has to start the compliance "
                        "check by hand."
                    ),
                    expert=(
                        "Membership by criteria (Dell). As a baseline target, "
                        "new matching servers are covered without an edit. A "
                        "compliance check must still be started manually after "
                        "membership changes."
                    ),
                ),
            ),
            CatalogOption(
                id="system-group",
                name="System groups",
                summary=(
                    "Default groups the console creates itself, such as "
                    "all servers."
                ),
                details=(
                    "System groups are created by OpenManage Enterprise "
                    "and cannot be changed or removed. They are a quick "
                    "target for a first baseline over everything. Plugins "
                    "add their own groups when installed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="catalogs",
        name="Firmware catalogs",
        blurb=L(
            standard=(
                "Where the list of desired versions comes from. This choice "
                "decides who controls when the target moves."
            ),
            novice=(
                "A catalog is the list of software versions that servers ought "
                "to be running. This section is about where that list comes "
                "from. The choice decides who controls the moment the target "
                "changes: Dell or you."
            ),
            expert=(
                "The source of the desired versions, and so of who decides "
                "when the target moves."
            ),
        ),
        limits="With Dell's online catalog the console does not update System CPLD or power supply firmware (Dell)",
        region_ids=["catalog-online", "catalog-custom"],
        options=[
            CatalogOption(
                id="catalog-dell",
                name="Dell Enterprise Catalog (online)",
                summary=(
                    "Dell's published catalog, fetched by the console and "
                    "refreshed manually, daily or weekly."
                ),
                details=L(
                    standard=(
                        "Chosen as a catalog source under Configuration > "
                        "Firmware/Driver Compliance > Catalog Management, "
                        "beside the Infrastructure Update Catalog. It needs "
                        "nothing but a route to Dell and it is always "
                        "current. With automatic refresh, though, the "
                        "baseline's target changes whenever Dell publishes. "
                        "Dell KB 000412381 is the documented example of the "
                        "risk: catalog 26.01.05, released in January 2026, "
                        "included a Dell Connectivity Client component the "
                        "console did not support, which restarted servers "
                        "even in jobs limited to components marked as needing "
                        "no reboot. Dell withdrew it in catalog 26.01.07 and "
                        "supported it from OpenManage Enterprise 4.6.0."
                    ),
                    novice=(
                        "This is the list Dell publishes. The console "
                        "downloads it, so all it needs is a connection to "
                        "Dell, and it is always up to date. If you let it "
                        "refresh automatically, though, your target changes "
                        "whenever Dell publishes a new list, whether or not "
                        "you have tested it. Dell's own knowledge base records "
                        "what can go wrong. A list released in January 2026 "
                        "included a component that the console did not yet "
                        "support. It restarted servers even in jobs that had "
                        "been limited to updates marked as needing no restart. "
                        "Dell took it out of the next list and later added "
                        "support for it."
                    ),
                    expert=(
                        "Set under Configuration > Firmware/Driver Compliance "
                        "> Catalog Management, beside the Infrastructure "
                        "Update Catalog. Always current; with auto-refresh the "
                        "target moves when Dell publishes. KB 000412381: "
                        "catalog 26.01.05 (January 2026) carried a Dell "
                        "Connectivity Client component that rebooted servers "
                        "in no-reboot jobs; withdrawn in 26.01.07, supported "
                        "from 4.6.0."
                    ),
                ),
            ),
            CatalogOption(
                id="catalog-network",
                name="Network Path: a custom repository",
                summary=(
                    "A catalog and its packages on your own NFS, CIFS, "
                    "HTTP or HTTPS share, built with Dell Repository "
                    "Manager."
                ),
                details=L(
                    standard=(
                        "Dell Repository Manager is a separate application in "
                        "the OpenManage family that builds custom repositories "
                        "of Dell Update Packages ("
                        + term("Dell Update Package", "the self-contained installers Dell ships firmware in")
                        + ") and the catalog file describing them. Its latest "
                          "version per Dell's support article is 3.5.0, "
                          "released in February 2026. The team decides which "
                          "versions go in, tests them, and the baseline's "
                          "target moves only when the repository is rebuilt "
                          "and Check for Update is clicked on the catalog. It "
                          "is also how a site with no internet route gets a "
                          "catalog at all. The cost is the work of curating "
                          "it."
                    ),
                    novice=(
                        "Here you keep your own list, and the update files "
                        "that go with it, on a file server inside your "
                        "network. You build it with Dell Repository Manager, a "
                        "separate Dell program. Firmware from Dell comes as "
                        "Dell Update Packages, which are installers that carry "
                        "everything they need, and Repository Manager gathers "
                        "the ones you choose and writes the list that "
                        "describes them. Your team decides which versions go "
                        "in and tests them. The target then moves only when "
                        "you rebuild the collection and tell the console to "
                        "look again. A site with no internet connection has no "
                        "other way to get a catalog. What it costs you is the "
                        "work of keeping the collection in order."
                    ),
                    expert=(
                        "Catalog plus DUPs on your share, built with Dell "
                        "Repository Manager (3.5.0, February 2026, per Dell). "
                        "The target moves only on a rebuild and Check for "
                        "Update. The only source for a site with no route to "
                        "Dell. Cost: curation."
                    ),
                ),
            ),
            CatalogOption(
                id="catalog-update-manager",
                name="Update Manager plugin repositories",
                summary=(
                    "A console plugin that builds and refreshes custom "
                    "repositories inside OpenManage Enterprise."
                ),
                details=L(
                    standard=(
                        "Dell's release notes describe the Update Manager "
                        "plugin (version 2.2 with OpenManage Enterprise 4.8) "
                        "as letting administrators create and manage "
                        "repositories for PowerEdge devices and view baseline "
                        "compliance reports. A repository is built from a "
                        "base catalog for chosen devices or groups and "
                        "refreshed manually or automatically. It covers "
                        "ground that otherwise needs Repository Manager on a "
                        "separate machine. Whether it needs a licence is not "
                        "stated on the pages this twin used."
                    ),
                    novice=(
                        "An add-on for the console that builds your own "
                        "collection of updates inside OpenManage Enterprise, "
                        "so you do not need Repository Manager on a separate "
                        "machine. It starts from one of Dell's lists, keeps "
                        "the parts that apply to the servers or groups you "
                        "choose, and can be refreshed by hand or "
                        "automatically. The pages this twin used do not say "
                        "whether it needs a licence."
                    ),
                    expert=(
                        "Update Manager 2.2 with OME 4.8: repositories built "
                        "in-console from a base catalog for chosen devices or "
                        "groups, refreshed manually or automatically. "
                        "Licensing not stated on the pages used."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="baselines",
        name="Firmware baselines",
        blurb=L(
            standard=(
                "The declaration: this catalog, for these devices or groups. "
                "Everything after it is measured against it."
            ),
            novice=(
                "A baseline is a statement: these servers should run the "
                "versions in this list. Once it exists, every check and every "
                "update is measured against it."
            ),
            expert=(
                "Catalog plus targets. Everything downstream is measured "
                "against it."
            ),
        ),
        limits="Creating a baseline updates nothing; Dell's guide says non-compliant devices are not updated automatically",
        region_ids=["baseline-svc"],
        options=[
            CatalogOption(
                id="firmware-baseline",
                name="Firmware and driver baseline",
                summary=(
                    "A named pairing of one catalog with a set of devices "
                    "or groups."
                ),
                details=L(
                    standard=(
                        "Created under Configuration > Firmware/Driver "
                        "Compliance > Create Baseline. The dialog asks for a "
                        "catalog, a name and a target chosen with Select "
                        "Devices or Select Groups. A baseline is small, and "
                        "that is its strength: it is desired state written "
                        "down in one place. Several baselines can coexist, "
                        "for example one per server generation or one for "
                        "production and one for test. The baseline remains "
                        "after the fleet reaches it and is the reference for "
                        "the next check."
                    ),
                    novice=(
                        "To make a baseline you choose a catalog, give the "
                        "baseline a name and pick the servers or groups it "
                        "applies to. That is all there is to it, and that is "
                        "its strength. The state you want the fleet to be in "
                        "is written down in one place. You can keep several, "
                        "such as one for each generation of server, or one for "
                        "production and one for testing. A baseline does not "
                        "go away when the servers reach it. It stays as the "
                        "standard for the next check."
                    ),
                    expert=(
                        "Configuration > Firmware/Driver Compliance > Create "
                        "Baseline: a catalog, a name, and Select Devices or "
                        "Select Groups. Desired state in one object. Several "
                        "can coexist. It persists after convergence as the "
                        "reference for the next check."
                    ),
                ),
            ),
            CatalogOption(
                id="no-reboot-baseline",
                name="Only components with no reboot required",
                summary=(
                    "A check box on the baseline that limits it to "
                    "updates that apply without restarting the host."
                ),
                details=L(
                    standard=(
                        "The Create Baseline dialog offers Select only "
                        "components with no reboot required. It is a way to "
                        "take the updates that cost no downtime between "
                        "maintenance windows. Two Dell knowledge-base "
                        "articles are worth reading before relying on it: KB "
                        "000270340 describes versions 4.3.0 and 4.3.1 "
                        "ignoring the Reboot Required filter when all items "
                        "were selected, fixed in 4.3.2, and KB 000412381 "
                        "describes a catalog component marked No that "
                        "restarted servers. Both are fixed; both are reasons "
                        "to check afterwards what a job did."
                    ),
                    novice=(
                        "A tick box that limits the baseline to updates which "
                        "can be applied without restarting the server. It lets "
                        "you take the updates that cost no downtime now and "
                        "leave the rest for a planned maintenance window. Two "
                        "of Dell's knowledge-base articles are worth reading "
                        "before trusting it. One describes console versions "
                        "that ignored the filter when every item was selected. "
                        "The other describes a component marked as needing no "
                        "restart that restarted servers anyway. Both problems "
                        "are fixed. Both are good reasons to check afterwards "
                        "what a job really did."
                    ),
                    expert=(
                        "\"Select only components with no reboot required\" in "
                        "Create Baseline. KB 000270340: 4.3.0 and 4.3.1 "
                        "ignored the filter with all items selected, fixed in "
                        "4.3.2. KB 000412381: a component marked No rebooted "
                        "servers. Both fixed; verify what a job did."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compliance",
        name="The compliance report",
        blurb=L(
            standard=(
                "The stored inventory compared with the baseline, one row per "
                "component per device."
            ),
            novice=(
                "The console's stored record of each server set beside the "
                "baseline, with one line for every part of every server saying "
                "whether it matches."
            ),
            expert=(
                "Stored inventory against the baseline, per component per "
                "device."
            ),
        ),
        limits="Computed from the last inventory, so it is only as current as that inventory; a baseline shows the status of its least compliant device",
        region_ids=["report-svc"],
        options=[
            CatalogOption(
                id="check-compliance",
                name="Check Compliance and View Report",
                summary=(
                    "Runs the comparison and lists current version, "
                    "baseline version, status and reboot requirement."
                ),
                details=L(
                    standard=(
                        "Each row carries a status. Dell's guide defines OK "
                        "(matches the baseline), Upgrade (older than the "
                        "baseline), Critical (older, and the update is rated "
                        "Recommended or Urgent), Warning (older, rated "
                        "Optional), Downgrade (newer than the baseline) and "
                        "Unknown. By default the report shows devices in "
                        "Critical and Warning. Nothing in running the check "
                        "contacts a server. This twin collapses the statuses "
                        "into matches or differs, and its four drifted "
                        "servers are all behind the baseline; a Downgrade row "
                        "would be a server ahead of it, which the console "
                        "reports and does not select for update by default."
                    ),
                    novice=(
                        "Each line in the report has a status. OK means the "
                        "part matches the baseline. Upgrade, Critical and "
                        "Warning all mean it is older than the baseline, and "
                        "the last two say how strongly Dell rates the update. "
                        "Downgrade means the part is newer than the baseline. "
                        "Unknown means the console cannot tell. Running the "
                        "check does not contact any server. It only compares "
                        "records the console already holds. This twin "
                        "simplifies the statuses to matches or differs, and "
                        "all four of its out-of-date servers are behind the "
                        "baseline. A server ahead of the baseline would show "
                        "as Downgrade. The console reports those and does not "
                        "pick them for updating unless asked."
                    ),
                    expert=(
                        "Statuses per Dell: OK, Upgrade, Critical (behind; "
                        "Recommended or Urgent), Warning (behind; Optional), "
                        "Downgrade (ahead), Unknown. Default view: Critical "
                        "and Warning. No server is contacted. This twin "
                        "collapses to matches or differs; its four drifted "
                        "servers are all behind. Downgrade rows are reported "
                        "and not selected by default."
                    ),
                ),
            ),
            CatalogOption(
                id="reboot-required",
                name="Reboot Required column",
                summary=(
                    "Says, per component, whether applying the update "
                    "restarts the host: Yes, If Needed or No."
                ),
                details=L(
                    standard=(
                        "Yes means a target server reboot is required to apply "
                        "the update through the Lifecycle Controller, "
                        + "the pre-boot environment the iDRAC uses to flash components"
                        + ". No means the update is applied immediately with "
                          "no restart; Dell's iDRAC how-to gives the iDRAC's "
                          "own firmware as the example. If Needed means the "
                          "iDRAC decides during the update. This column is the "
                          "planning input for a maintenance window. In this "
                          "twin BIOS, network adapter and RAID controller "
                          "firmware are treated as Yes and iDRAC firmware as "
                          "No; that assignment is illustrative, and the report "
                          "on a real system is the authority."
                    ),
                    novice=(
                        "This column answers one question for each part: will "
                        "installing this update restart the server? Yes means "
                        "the server must restart, because the update is "
                        "installed by the Lifecycle Controller, a small "
                        "environment that runs before the operating system "
                        "starts. No means the update is installed straight "
                        "away with no restart. The iDRAC's own firmware is "
                        "Dell's example. If Needed means the iDRAC decides "
                        "while the update runs. The column is what you plan a "
                        "maintenance window from. In this twin, which parts "
                        "are Yes and which are No is an illustration. On a "
                        "real system, believe the report."
                    ),
                    expert=(
                        "Yes: applied by the Lifecycle Controller at a host "
                        "reboot. No: applied immediately (Dell's example is "
                        "iDRAC firmware). If Needed: the iDRAC decides. The "
                        "window-planning input. This twin's assignment (BIOS, "
                        "NIC, RAID as Yes; iDRAC as No) is illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="updates",
        name="Make Compliant: update jobs",
        blurb=L(
            standard=(
                "How an update reaches a server and, separately, when it "
                "takes effect."
            ),
            novice=(
                "Two separate questions: how the new software gets to a "
                "server, and when the server starts using it."
            ),
            expert=(
                "Delivery, and separately, when it takes effect."
            ),
        ),
        limits="One update task per target at a time; target iDRAC firmware must be 2.50.50.50 or later (Dell)",
        region_ids=["jobs-svc", *_IDRACS],
        options=[
            CatalogOption(
                id="stage-next-reboot",
                name="Stage for next server reboot",
                summary=(
                    "Delivers the update and leaves it to apply whenever "
                    "the host next restarts."
                ),
                details=L(
                    standard=(
                        "Dell's wording: triggers the firmware or driver "
                        "update when the next server reboot happens. The "
                        "package waits in the iDRAC's job queue. The job in "
                        "the console shows Scheduled, meaning the server must "
                        "be rebooted for the new firmware to take effect. "
                        "This is the option the trace uses, and it is what "
                        "separates delivering an update from taking the "
                        "downtime for it. Two consequences follow. Somebody "
                        "has to schedule the reboot, and after it the "
                        "console's inventory is out of date until an "
                        "inventory is run and compliance is checked again."
                    ),
                    novice=(
                        "Staging delivers the update to the server and stops "
                        "there. The update waits in a queue held by the iDRAC "
                        "and is installed the next time the server restarts, "
                        "whenever that is. The console shows the job as "
                        "Scheduled, which means a restart is still needed. "
                        "This is the choice the trace makes. It separates "
                        "getting an update onto a server from taking the "
                        "server out of service for it. Two things follow from "
                        "that. Somebody has to arrange the restart. And after "
                        "the restart, the console's record is out of date "
                        "until a new inventory is taken and the check is run "
                        "again."
                    ),
                    expert=(
                        "Queued in the iDRAC job queue, applied at the next "
                        "host reboot; the console job reads Scheduled. The "
                        "trace's option: delivery decoupled from downtime. "
                        "Someone must schedule the reboot, and inventory is "
                        "stale until re-collected and compliance re-checked."
                    ),
                ),
            ),
            CatalogOption(
                id="reboot-immediately",
                name="Reboot server immediately",
                summary=(
                    "Applies the update now and restarts the host as part "
                    "of the job."
                ),
                details=L(
                    standard=(
                        "The job restarts each target with a chosen method: "
                        "Graceful Reboot without Forced Shutdown, Graceful "
                        "Reboot with Forced Shutdown, Power Cycle or Full "
                        "Power Cycle. Dell's how-to warns that Update Now may "
                        "cause a server to reboot, and the guide warns that a "
                        "forced power-off can interrupt workloads and lose "
                        "data. It is the right choice inside a window, on a "
                        "server already drained. Dell's guide also notes that "
                        "the console reboots the target server even if the "
                        "job fails in iDRAC."
                    ),
                    novice=(
                        "The job installs the update now and restarts each "
                        "server as part of the work. You choose how the "
                        "restart is done, from a polite request to the "
                        "operating system to cutting the power. Dell's guide "
                        "warns that forcing the power off can interrupt "
                        "running work and lose data. This choice suits a "
                        "planned window, on a server whose work has already "
                        "been moved elsewhere. Dell's guide also notes that "
                        "the console restarts the server even if the update "
                        "job fails in the iDRAC."
                    ),
                    expert=(
                        "Reboot methods: graceful without forced shutdown, "
                        "graceful with forced shutdown, power cycle, full "
                        "power cycle. Forced power-off can lose data (Dell). "
                        "For use inside a window on a drained server. The "
                        "console reboots the target even if the iDRAC job "
                        "fails (Dell)."
                    ),
                ),
            ),
            CatalogOption(
                id="schedule-later",
                name="Schedule Later",
                summary=(
                    "Sets a date and time for the update job to run."
                ),
                details=(
                    "The job is created now and starts at the chosen "
                    "time. Combined with an immediate reboot it lets the "
                    "console open the maintenance window by itself. This "
                    "twin stages first and reboots in two waves by hand "
                    "so the rolling order is visible; the rolling order "
                    "is this twin's illustration of good practice, not a "
                    "feature the pages it used describe."
                ),
            ),
            CatalogOption(
                id="job-hygiene",
                name="Reset iDRAC and Clear job queue",
                summary=(
                    "Two optional steps run on the target before the "
                    "update job starts."
                ),
                details=L(
                    standard=(
                        "Reset iDRAC restarts the management controller "
                        "before the update. Clear job queue deletes all "
                        "scheduled, completed and failed jobs on the target "
                        "first. Both exist because a stuck or cluttered job "
                        "queue is a common reason an update does not start. "
                        "Clearing the queue also removes anything previously "
                        "staged, so it is not a harmless default."
                    ),
                    novice=(
                        "Two optional clean-up steps before an update. One "
                        "restarts the iDRAC, the server's management computer. "
                        "The other empties the iDRAC's list of jobs, whether "
                        "they are waiting, finished or failed. They exist "
                        "because a stuck or cluttered list is a common reason "
                        "an update never starts. Be careful with the second. "
                        "Emptying the list also throws away any update that "
                        "was staged earlier and is still waiting."
                    ),
                    expert=(
                        "Pre-steps for a stuck or cluttered job queue. Clear "
                        "job queue deletes scheduled, completed and failed "
                        "jobs, including anything previously staged."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="config-compliance",
        name="Configuration compliance",
        blurb=L(
            standard=(
                "The baseline idea applied to settings: a template of desired "
                "attributes, and a report of which servers have drifted from "
                "it."
            ),
            novice=(
                "The same idea used for settings in place of software "
                "versions. A template lists the settings every server should "
                "have, and a report shows which servers have wandered away "
                "from it."
            ),
            expert=(
                "Baselines for settings: a template of desired attributes and "
                "a drift report."
            ),
        ),
        limits="Up to 10 baselines per device and 250 devices per compliance check; needs licences (Dell's guide says Enterprise-level for servers; Dell's support article places drift detection under Advanced)",
        region_ids=["config-svc"],
        options=[
            CatalogOption(
                id="compliance-template",
                name="Compliance template and configuration baseline",
                summary=(
                    "A template defines the desired settings; a baseline "
                    "ties it to devices."
                ),
                details=L(
                    standard=(
                        "Dell's guide: a compliance template defines the "
                        "desired configuration state for devices and is used "
                        "to generate compliance baselines. Templates come "
                        "from a deployment template, a reference device or an "
                        "import. Devices report Compliant, Not compliant or "
                        "Compliance Incomplete, the last meaning inventory is "
                        "missing or the check has not finished. It answers a "
                        "question firmware baselines do not: whether someone "
                        "changed a BIOS or iDRAC setting on one server and "
                        "told nobody."
                    ),
                    novice=(
                        "A compliance template is a list of the settings a "
                        "server should have. You can take it from a server "
                        "that is set up correctly, from a template used to "
                        "deploy servers, or from a file. Tie it to a set of "
                        "servers and the console reports each one as "
                        "Compliant, Not compliant, or Compliance Incomplete, "
                        "which means the console lacks the information or has "
                        "not finished checking. It answers a question that "
                        "firmware baselines cannot: did someone change a "
                        "setting on one server and tell nobody?"
                    ),
                    expert=(
                        "Desired configuration state (Dell), sourced from a "
                        "deployment template, a reference device or an import. "
                        "Results: Compliant, Not compliant, Compliance "
                        "Incomplete. Catches undeclared BIOS or iDRAC setting "
                        "changes."
                    ),
                ),
            ),
            CatalogOption(
                id="config-remediation",
                name="Remediation",
                summary=(
                    "Make Compliant for settings, run now, later, or "
                    "staged to the next reboot."
                ),
                details=L(
                    standard=(
                        "From the report, selected devices are brought back "
                        "to the template. Dell's guide notes that all "
                        "attributes in the template are applied whatever "
                        "their current compliance status, and that a reboot "
                        "may be required. An option stages the configuration "
                        "changes to the next reboot, which lets settings and "
                        "firmware share one maintenance window."
                    ),
                    novice=(
                        "From the report you pick the servers that have "
                        "drifted and the console puts their settings back to "
                        "match the template. Dell's guide notes that it "
                        "applies every setting in the template, including ones "
                        "that were already right, and that a restart may be "
                        "needed. The changes can be held until the next "
                        "restart. Settings and firmware can then be fixed in "
                        "the same maintenance window."
                    ),
                    expert=(
                        "Applies every template attribute whatever its current "
                        "status; a reboot may be required (Dell). Can be "
                        "staged to the next reboot, sharing the firmware "
                        "window."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoints",
        name="What the console acts on",
        blurb=L(
            standard=(
                "The server's management controller does the work. The "
                "console decides and asks."
            ),
            novice=(
                "The work is done by each server's iDRAC, the management "
                "computer on its motherboard. The console makes the decisions "
                "and sends the requests."
            ),
            expert=(
                "The iDRAC executes. The console decides."
            ),
        ),
        limits="GPU firmware needs a full power cycle and some components need a manual cold reboot when staged (Dell); those cases are outside this twin's trace",
        region_ids=[*_IDRACS, *_HOSTS],
        options=[
            CatalogOption(
                id="idrac-endpoint",
                name="iDRAC",
                summary=(
                    "The management controller on every PowerEdge "
                    "motherboard, and the console's only point of contact "
                    "with a server."
                ),
                details=L(
                    standard=(
                        "The iDRAC answers inventory, receives update "
                        "packages, keeps the job queue and, at a host "
                        "restart, drives the Lifecycle Controller that "
                        "applies what is queued. Its own firmware can be "
                        "updated without restarting the host. Because it "
                        "runs on standby power on its own network port, the "
                        "console can reach a server whose operating system is "
                        "down. It is also why the console is not in the data "
                        "path: the management network and the networks that "
                        "carry workloads are different networks."
                    ),
                    novice=(
                        "The iDRAC is a small computer on the server's "
                        "motherboard whose only job is managing the server. It "
                        "reports what is installed, receives update files, "
                        "keeps the queue of waiting jobs, and at a restart it "
                        "runs the Lifecycle Controller that installs whatever "
                        "is queued. Its own software can be updated without "
                        "restarting the server. It runs on standby power and "
                        "has its own network socket, so the console can reach "
                        "a server whose operating system has stopped. That "
                        "separate socket is also why the console never handles "
                        "the servers' real work. The management network and "
                        "the networks that carry that work are different "
                        "networks."
                    ),
                    expert=(
                        "Answers inventory, receives packages, holds the job "
                        "queue, drives the Lifecycle Controller at reboot. Its "
                        "own firmware updates without a host restart. Standby "
                        "power and a dedicated port: reachable with the OS "
                        "down, and off the data path."
                    ),
                ),
            ),
            CatalogOption(
                id="host-reboot",
                name="The host reboot",
                summary=(
                    "The real cost: the server is out of service while "
                    "queued firmware is applied."
                ),
                details=L(
                    standard=(
                        "Most firmware cannot be replaced under a running "
                        "system. The host restarts, the queued updates are "
                        "applied before the operating system loads, and the "
                        "server returns. This twin uses an illustrative 8 "
                        "minutes plus 9 per update. Real times vary with the "
                        "server and the components. The mitigation is "
                        "outside the console: workloads that can run on a "
                        "partner server, and reboots taken one member of a "
                        "pair at a time."
                    ),
                    novice=(
                        "Most firmware cannot be swapped while the server is "
                        "running. The server restarts, the waiting updates are "
                        "installed before the operating system loads, and the "
                        "server comes back. While that happens it does no "
                        "work. That is the real cost of an update. The times "
                        "in this twin are illustrative, and real ones depend "
                        "on the server and the parts. The console cannot "
                        "remove the cost. What softens it is a partner server "
                        "that can carry the work, with the two restarted one "
                        "at a time."
                    ),
                    expert=(
                        "Out of service while queued firmware is applied "
                        "pre-OS. Illustrative here: 8 minutes plus 9 per "
                        "update. Mitigation is outside the console: a partner "
                        "server and one-at-a-time reboots."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="licensing-plugins",
        name="Licences, plugins and neighbours",
        blurb=L(
            standard=(
                "What is included, what is licensed, and what other tools sit "
                "beside the console."
            ),
            novice=(
                "Which features come free with the console, which need a paid "
                "licence, and which other Dell tools work next to it."
            ),
            expert=(
                "Included, licensed, and adjacent tools."
            ),
        ),
        limits="Licences are per server and bound to its Service Tag (Dell); firmware baselines and updates were not described as licensed on the pages this twin used, and no page said so outright",
        region_ids=["console"],
        options=[
            CatalogOption(
                id="advanced-licence",
                name="OpenManage Enterprise Advanced and Advanced+",
                summary=(
                    "Per-server licences that add automation and partner "
                    "integrations to the free console."
                ),
                details=(
                    "Dell's support article places automated deployment, "
                    "configuration and drift detection, and power "
                    "management under Advanced, and integrations with "
                    "VMware vCenter, Microsoft System Center, ServiceNow "
                    "and CyberArk under Advanced+. A 90-day evaluation "
                    "licence exists. Power management, formerly a "
                    "separate plugin, is part of the core console in "
                    "current versions."
                ),
            ),
            CatalogOption(
                id="aiops-plugin",
                name="Dell AIOps plugin",
                summary=(
                    "Sends the console's data to Dell's cloud "
                    "observability service, formerly CloudIQ."
                ),
                details=L(
                    standard=(
                        "The division of labour is worth being clear about. "
                        "Dell AIOps, the subject of the DellCloudIQ twin in "
                        "this repository, watches: it scores health and "
                        "forecasts problems across an estate and changes "
                        "nothing. OpenManage Enterprise changes things: it "
                        "holds the baseline and sends the updates. The plugin "
                        "connects the two so the watcher sees what the "
                        "console sees."
                    ),
                    novice=(
                        "Two Dell tools do different jobs, and it helps to "
                        "keep them apart. Dell AIOps, which used to be called "
                        "CloudIQ and has its own twin in this project, "
                        "watches. It scores the health of equipment and "
                        "predicts problems, and it changes nothing. OpenManage "
                        "Enterprise changes things. It holds the baseline and "
                        "sends the updates. This add-on joins the two, so the "
                        "watcher sees what the console sees."
                    ),
                    expert=(
                        "Dell AIOps (the DellCloudIQ twin) observes and "
                        "changes nothing; OME holds the baseline and acts. The "
                        "plugin feeds the first from the second."
                    ),
                ),
            ),
            CatalogOption(
                id="other-tools",
                name="Related Dell tools",
                summary=(
                    "Edge estates and workflow automation have their own "
                    "products."
                ),
                details=(
                    "Dell NativeEdge, covered by the DellNativeEdge twin, "
                    "onboards and manages devices outside the data "
                    "centre from a blueprint, with no hands on site. The "
                    "DellAutomationStudio specification in this "
                    "repository describes workflow automation that could "
                    "call the console's API to run a cycle like this "
                    "one. Dell's product page for OpenManage Enterprise "
                    "claims up to 97% faster security operations and up "
                    "to 3x faster detection of misconfigurations; those "
                    "are Dell's figures and their basis was not examined "
                    "here."
                ),
            ),
        ],
    ),
]
