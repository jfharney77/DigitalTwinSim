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

from .models import CatalogCategory, CatalogOption

_IDRACS = [f"idrac-{d}" for d in ("web-1", "web-2", "db-1", "db-2", "virt-1", "virt-2")]
_HOSTS = [i.replace("idrac-", "host-") for i in _IDRACS]
_GROUPS = ["group-web", "group-db", "group-virt"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="console",
        name="The console",
        blurb=(
            "What you deploy: one virtual appliance that holds the "
            "inventory of every server and sends instructions to their "
            "management controllers."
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
                details=(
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
            ),
            CatalogOption(
                id="one-at-a-time",
                name="One server at a time, through each iDRAC",
                summary=(
                    "The arrangement a console replaces: sign in to each "
                    "server's management controller and update it there."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="discovery",
        name="Discovery and inventory",
        blurb=(
            "How the console learns that a server exists and what is "
            "installed on it. Every report is computed from this stored "
            "data."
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
                details=(
                    "A discovery job takes addresses or ranges, a device "
                    "type and credentials. For PowerEdge servers Dell's "
                    "protocol matrix lists WS-Man (iDRAC9 only) and "
                    "Redfish, a REST-style management API, for all iDRAC10 "
                    "and for iDRAC9 from firmware 4.40.10.00. Alerts come "
                    "back over SNMP. The job can be scheduled to repeat, "
                    "so servers added to a range are picked up without "
                    "anyone registering them by hand."
                ),
            ),
            CatalogOption(
                id="inventory-job",
                name="Inventory job",
                summary=(
                    "Reads each device's hardware and firmware versions "
                    "and stores them in the console."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="groups",
        name="Device groups",
        blurb=(
            "The unit a baseline targets. Grouping servers by role is what "
            "lets one declaration cover many of them."
        ),
        limits="A static or query group can have only one parent group; changing a group does not refresh compliance automatically (Dell)",
        region_ids=_GROUPS,
        options=[
            CatalogOption(
                id="static-group",
                name="Static group",
                summary="A group made by adding specific devices to it.",
                details=(
                    "The simplest kind: an administrator picks the "
                    "members. The three groups in this twin are static. "
                    "A baseline that targets a static group covers "
                    "whatever is in the group when compliance is checked, "
                    "so adding a server to the group brings it under the "
                    "baseline at the next check."
                ),
            ),
            CatalogOption(
                id="query-group",
                name="Query group",
                summary=(
                    "A group whose membership is decided by criteria, "
                    "such as model or location."
                ),
                details=(
                    "Dell's guide describes query groups as dynamically "
                    "determined by matching devices against criteria you "
                    "define. A query group for a server model, used as a "
                    "baseline target, means a newly discovered server of "
                    "that model is held to the baseline without anyone "
                    "editing a list. Dell notes that a compliance check "
                    "must still be started manually after group "
                    "membership changes."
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
        blurb=(
            "Where the list of desired versions comes from. This choice "
            "decides who controls when the target moves."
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
                details=(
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
            ),
            CatalogOption(
                id="catalog-network",
                name="Network Path: a custom repository",
                summary=(
                    "A catalog and its packages on your own NFS, CIFS, "
                    "HTTP or HTTPS share, built with Dell Repository "
                    "Manager."
                ),
                details=(
                    "Dell Repository Manager is a separate application in "
                    "the OpenManage family that builds custom "
                    "repositories of Dell Update Packages (the "
                    "self-contained installers Dell ships firmware in) "
                    "and the catalog file describing them. Its latest "
                    "version per Dell's support article is 3.5.0, "
                    "released in February 2026. The team decides which "
                    "versions go in, tests them, and the baseline's "
                    "target moves only when the repository is rebuilt "
                    "and Check for Update is clicked on the catalog. It "
                    "is also how a site with no internet route gets a "
                    "catalog at all. The cost is the work of curating it."
                ),
            ),
            CatalogOption(
                id="catalog-update-manager",
                name="Update Manager plugin repositories",
                summary=(
                    "A console plugin that builds and refreshes custom "
                    "repositories inside OpenManage Enterprise."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="baselines",
        name="Firmware baselines",
        blurb=(
            "The declaration: this catalog, for these devices or groups. "
            "Everything after it is measured against it."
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
                details=(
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
            ),
            CatalogOption(
                id="no-reboot-baseline",
                name="Only components with no reboot required",
                summary=(
                    "A check box on the baseline that limits it to "
                    "updates that apply without restarting the host."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="compliance",
        name="The compliance report",
        blurb=(
            "The stored inventory compared with the baseline, one row per "
            "component per device."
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
                details=(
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
            ),
            CatalogOption(
                id="reboot-required",
                name="Reboot Required column",
                summary=(
                    "Says, per component, whether applying the update "
                    "restarts the host: Yes, If Needed or No."
                ),
                details=(
                    "Yes means a target server reboot is required to "
                    "apply the update through the Lifecycle Controller, "
                    "the pre-boot environment the iDRAC uses to flash "
                    "components. No means the update is applied "
                    "immediately with no restart; Dell's iDRAC how-to "
                    "gives the iDRAC's own firmware as the example. If "
                    "Needed means the iDRAC decides during the update. "
                    "This column is the planning input for a maintenance "
                    "window. In this twin BIOS, network adapter and RAID "
                    "controller firmware are treated as Yes and iDRAC "
                    "firmware as No; that assignment is illustrative, and "
                    "the report on a real system is the authority."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="updates",
        name="Make Compliant: update jobs",
        blurb=(
            "How an update reaches a server and, separately, when it "
            "takes effect."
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
                details=(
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
            ),
            CatalogOption(
                id="reboot-immediately",
                name="Reboot server immediately",
                summary=(
                    "Applies the update now and restarts the host as part "
                    "of the job."
                ),
                details=(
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
                details=(
                    "Reset iDRAC restarts the management controller "
                    "before the update. Clear job queue deletes all "
                    "scheduled, completed and failed jobs on the target "
                    "first. Both exist because a stuck or cluttered job "
                    "queue is a common reason an update does not start. "
                    "Clearing the queue also removes anything previously "
                    "staged, so it is not a harmless default."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="config-compliance",
        name="Configuration compliance",
        blurb=(
            "The baseline idea applied to settings: a template of desired "
            "attributes, and a report of which servers have drifted from "
            "it."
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
                details=(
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
            ),
            CatalogOption(
                id="config-remediation",
                name="Remediation",
                summary=(
                    "Make Compliant for settings, run now, later, or "
                    "staged to the next reboot."
                ),
                details=(
                    "From the report, selected devices are brought back "
                    "to the template. Dell's guide notes that all "
                    "attributes in the template are applied whatever "
                    "their current compliance status, and that a reboot "
                    "may be required. An option stages the configuration "
                    "changes to the next reboot, which lets settings and "
                    "firmware share one maintenance window."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoints",
        name="What the console acts on",
        blurb=(
            "The server's management controller does the work. The "
            "console decides and asks."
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
                details=(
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
            ),
            CatalogOption(
                id="host-reboot",
                name="The host reboot",
                summary=(
                    "The real cost: the server is out of service while "
                    "queued firmware is applied."
                ),
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="licensing-plugins",
        name="Licences, plugins and neighbours",
        blurb=(
            "What is included, what is licensed, and what other tools sit "
            "beside the console."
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
                details=(
                    "The division of labour is worth being clear about. "
                    "Dell AIOps, the subject of the DellCloudIQ twin in "
                    "this repository, watches: it scores health and "
                    "forecasts problems across an estate and changes "
                    "nothing. OpenManage Enterprise changes things: it "
                    "holds the baseline and sends the updates. The plugin "
                    "connects the two so the watcher sees what the "
                    "console sees."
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
