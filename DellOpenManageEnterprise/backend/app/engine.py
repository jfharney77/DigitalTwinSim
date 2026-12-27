"""Pure baseline-lifecycle engine for OpenManage Enterprise.

``simulate()`` returns the deterministic trace of one firmware baseline's
life across six servers in three groups: discovered, inventoried, a catalog
chosen, the baseline declared, drift reported, updates staged, applied at
planned reboots in a maintenance window, and proven by a fresh inventory.
Same purity rule as every other twin in this repo: no FastAPI, no IO, no
timers, no randomness. The frontend owns the playback clock and each
``BaselineState`` is plain data.

The one idea is that the fleet is managed against a declared baseline, so
the engine keeps the fleet as a table and derives everything from it:

* each server holds, per firmware component, the version **installed**, the
  version the console last **inventoried**, and a version **staged** in its
  iDRAC job queue;
* ``devicesOutOfBaseline`` is the console's inventory compared with the
  baseline. It is not stored anywhere; ``_snapshot`` recomputes it on every
  step, and it cannot fall until an inventory is taken again;
* ``devicesActuallyDrifted`` is the same comparison against what is
  installed. The console has no such number. The twin shows it so the gap
  between "the job finished" and "the console has checked" is visible;
* ``unplannedReboots`` counts hosts that restart on a step where no
  maintenance window is open. The model refuses any value but 0.

What is sourced and what is this twin's reading (see README.md): the menu
steps, option labels, compliance statuses and the rule that a staged update
needs a manual inventory and Check Compliance afterwards are from Dell's
OpenManage Enterprise 4.8 User's Guide. The fleet, the version strings, the
two-wave rolling order, every timing, and which of these four components
need a host restart are illustrative; Dell's guide gives the reboot
requirement per component in the compliance report and names only iDRAC
firmware as its no-restart example.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    BaselineInfo,
    BaselineState,
    ComponentInfo,
    ComponentState,
    DeviceState,
)

# --- the constants -----------------------------------------------------------

PHASES = (
    "unmanaged", "discover", "inventory", "catalog", "baseline", "check",
    "stage", "window", "reinventory", "compliant",
)

#: The components the baseline covers. Version strings are illustrative.
COMPONENTS: tuple[ComponentInfo, ...] = (
    ComponentInfo(id="bios", label="BIOS", needs_host_reboot=True, baseline_version="2.6.3"),
    ComponentInfo(id="idrac", label="iDRAC firmware", needs_host_reboot=False, baseline_version="7.20.30.50"),
    ComponentInfo(id="nic", label="Network adapter", needs_host_reboot=True, baseline_version="23.21.6"),
    ComponentInfo(id="raid", label="RAID controller", needs_host_reboot=True, baseline_version="52.26.0"),
)

#: component id -> the version the baseline holds the fleet to.
BASELINE: dict[str, str] = {c.id: c.baseline_version for c in COMPONENTS}

#: The older version each component runs where a server has drifted.
_OLDER: dict[str, str] = {
    "bios": "2.3.5", "idrac": "7.10.50.00", "nic": "22.91.5", "raid": "52.21.0",
}

_NEEDS_REBOOT = {c.id: c.needs_host_reboot for c in COMPONENTS}

#: (id, group, group slug, components behind the baseline at the start).
_FLEET: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("web-1", "Web", ("bios", "nic")),
    ("web-2", "Web", ("nic",)),
    ("db-1", "Database", ("bios", "idrac", "raid")),
    ("db-2", "Database", ("bios", "raid")),
    ("virt-1", "Virtualization", ()),
    ("virt-2", "Virtualization", ()),
)

BASELINE_INFO = BaselineInfo(
    name="PowerEdge fleet, autumn 2026",
    catalog="Custom repository on a network share, built with Dell Repository Manager",
    groups=["Web", "Database", "Virtualization"],
    components=list(COMPONENTS),
)

#: Illustrative: minutes a host is out of service for a reboot that applies
#: staged firmware, as a base plus a cost per update applied.
REBOOT_BASE_MINUTES = 8
REBOOT_MINUTES_PER_UPDATE = 9

CONSOLE = "console"
SVC_INVENTORY = "inventory-svc"
SVC_BASELINE = "baseline-svc"
SVC_REPORT = "report-svc"
SVC_JOBS = "jobs-svc"
CATALOG_CHOSEN = "catalog-custom"
GROUP_REGIONS = ["group-web", "group-db", "group-virt"]
WORKLOADS = ["workload-web", "workload-db", "workload-virt"]


# --- the arithmetic ----------------------------------------------------------


def cycle_cost_for_downtime(server_minutes: int) -> int:
    """UI dwell for a window step: one tick per eight server-minutes out of
    service. The cost of the step is the downtime in it."""
    return max(1, server_minutes // 8)


def console_drift(components: list[dict]) -> list[str]:
    """Components where the console's inventory differs from the baseline."""
    return [
        c["component"] for c in components
        if c["inventoried"] is not None and c["inventoried"] != BASELINE[c["component"]]
    ]


def real_drift(components: list[dict]) -> list[str]:
    """Components where the installed firmware differs from the baseline."""
    return [c["component"] for c in components if c["installed"] != BASELINE[c["component"]]]


def _new_fleet() -> list[dict]:
    fleet = []
    for dev_id, group, behind in _FLEET:
        fleet.append(dict(
            id=dev_id, name=dev_id, group=group,
            host_region=f"host-{dev_id}", idrac_region=f"idrac-{dev_id}",
            discovered=False, power="serving", bmc_restarting=False,
            downtime_minutes=0,
            components=[
                dict(
                    component=c.id,
                    installed=_OLDER[c.id] if c.id in behind else c.baseline_version,
                    inventoried=None, staged=None,
                )
                for c in COMPONENTS
            ],
        ))
    return fleet


def _installed(fleet: list[dict]) -> dict[tuple[str, str], str]:
    return {(d["id"], c["component"]): c["installed"] for d in fleet for c in d["components"]}


def _take_inventory(fleet: list[dict]) -> None:
    """The console reads every server through its iDRAC."""
    for d in fleet:
        for c in d["components"]:
            c["inventoried"] = c["installed"]


def _send_updates(fleet: list[dict]) -> int:
    """Make Compliant with "Stage for next server reboot": one package per
    drifted component the report listed. A component that needs no host
    restart (the iDRAC's own firmware) is applied at once and the controller
    restarts itself; the rest wait in the job queue. Returns packages sent."""
    sent = 0
    for d in fleet:
        for c in d["components"]:
            if c["component"] not in console_drift(d["components"]):
                continue
            sent += 1
            if _NEEDS_REBOOT[c["component"]]:
                c["staged"] = BASELINE[c["component"]]
            else:
                c["installed"] = BASELINE[c["component"]]
                d["bmc_restarting"] = True
    return sent


def _waves(fleet: list[dict]) -> list[list[str]]:
    """Rolling order: within each group the servers holding staged updates
    go one at a time, so wave k is the k-th such server of every group."""
    by_group: dict[str, list[str]] = {}
    for d in fleet:
        if any(c["staged"] for c in d["components"]):
            by_group.setdefault(d["group"], []).append(d["id"])
    depth = max((len(v) for v in by_group.values()), default=0)
    return [[v[k] for v in by_group.values() if len(v) > k] for k in range(depth)]


def _reboot(fleet: list[dict], wave: list[str]) -> int:
    """Restart the hosts in ``wave``; each applies what its job queue holds.
    Returns the server-minutes of downtime."""
    total = 0
    for d in fleet:
        if d["id"] not in wave:
            continue
        applied = 0
        for c in d["components"]:
            if c["staged"] is not None:
                c["installed"], c["staged"] = c["staged"], None
                applied += 1
        minutes = REBOOT_BASE_MINUTES + REBOOT_MINUTES_PER_UPDATE * applied
        d["power"] = "rebooting"
        d["downtime_minutes"] += minutes
        total += minutes
    return total


def _settle(fleet: list[dict]) -> None:
    """Between steps: hosts that were restarting are back; a restarted
    controller is back."""
    for d in fleet:
        d["power"] = "serving"
        d["bmc_restarting"] = False


def _regions(fleet: list[dict], ids: list[str], *, hosts: bool = False) -> list[str]:
    out = []
    for d in fleet:
        if d["id"] in ids:
            out.append(d["idrac_region"])
            if hosts:
                out.append(d["host_region"])
    return out


def simulate() -> list[BaselineState]:
    """One firmware baseline, from six unmanaged servers to a proven
    compliant fleet."""
    fleet = _new_fleet()
    all_ids = [d["id"] for d in fleet]
    trace: list[BaselineState] = []
    # Running facts the snapshots are built from.
    run = dict(
        catalog=False, baseline=False, report=None, report_basis=None,
        packages=0, planned=0, unplanned=0,
    )

    def snapshot(
        phase: str, label: str, description: str, regions: list[str], *,
        elapsed: int, cost: int, window_open: bool = False,
    ) -> None:
        have_inventory = all(
            c["inventoried"] is not None for d in fleet for c in d["components"]
        )
        comparable = run["baseline"] and have_inventory
        drift = {d["id"]: console_drift(d["components"]) if comparable else [] for d in fleet}
        down = sum(d["power"] == "rebooting" for d in fleet)
        if window_open:
            run["planned"] += down
        else:
            run["unplanned"] += down
        current = have_inventory and all(
            c["inventoried"] == c["installed"] for d in fleet for c in d["components"]
        )
        if run["report"] is None:
            status = "none"
        elif run["report_basis"] != _installed(fleet):
            # The servers have changed since the report was computed.
            status = "stale"
        else:
            status = run["report"]
        trace.append(BaselineState(
            step=len(trace),
            phase=phase,
            label=label,
            description=description,
            active_regions=[*regions, *WORKLOADS],
            devices=[
                DeviceState(
                    **{k: v for k, v in d.items() if k != "components"},
                    components=[ComponentState(**c) for c in d["components"]],
                    drift=drift[d["id"]],
                )
                for d in fleet
            ],
            catalog_chosen=run["catalog"],
            baseline_defined=run["baseline"],
            report_status=status,
            window_open=window_open,
            devices_discovered=sum(d["discovered"] for d in fleet),
            devices_inventoried=sum(
                all(c["inventoried"] is not None for c in d["components"]) for d in fleet
            ),
            devices_out_of_baseline=(
                sum(1 for v in drift.values() if v) if comparable else None
            ),
            components_out_of_baseline=(
                sum(len(v) for v in drift.values()) if comparable else None
            ),
            devices_actually_drifted=(
                sum(1 for d in fleet if real_drift(d["components"]))
                if run["baseline"] else None
            ),
            inventory_current=current,
            updates_staged=sum(c["staged"] is not None for d in fleet for c in d["components"]),
            packages_written=run["packages"],
            planned_reboots=run["planned"],
            unplanned_reboots=run["unplanned"],
            servers_serving=sum(d["power"] == "serving" for d in fleet),
            elapsed_minutes=elapsed,
            cycle_cost=cost,
        ))
        _settle(fleet)

    def run_report() -> None:
        """Check Compliance: the console's inventory against the baseline."""
        out = sum(1 for d in fleet if console_drift(d["components"]))
        run["report"] = "drift" if out else "compliant"
        run["report_basis"] = _installed(fleet)

    # 0 -----------------------------------------------------------------------
    snapshot(
        "unmanaged", "Six servers in service, no console",
        L(
            novice=(
                "Six server computers are running in a data centre. Two "
                "carry a website, two a database, and two run virtual "
                "machines. Each one contains several pieces of built-in "
                "software called firmware, which runs the hardware itself: "
                "the BIOS that starts the machine, the network card, the "
                "disk controller, and a small management computer on the "
                "motherboard that Dell calls iDRAC. Firmware gets updates "
                "like any other software. Right now nobody has a single "
                "list of which version each server runs. To find out, an "
                "administrator would sign in to each server's iDRAC in "
                "turn. Four of the six have fallen behind, and nothing on "
                "screen says so yet."
            ),
            plain=(
                "Six PowerEdge servers are in service in three pairs: web, "
                "database and virtualization. Each has firmware for its "
                "BIOS, its network adapter, its RAID controller and its "
                "iDRAC, the management controller on the motherboard. No "
                "management console knows about them. Checking versions "
                "means signing in to six iDRACs one at a time. The table "
                "under the map shows nothing read yet. All six are "
                "serving, and that row at the bottom of the map stays lit "
                "for the whole trace."
            ),
            standard=(
                "Six PowerEdge servers are in service: a web pair, a "
                "database pair and a virtualization pair. Each carries "
                "firmware for its BIOS, network adapter, RAID controller "
                "and iDRAC (the integrated Dell Remote Access Controller, "
                "the management processor on the motherboard). No console "
                "manages them, so the only way to learn a version is to "
                "sign in to one iDRAC at a time. This trace follows one "
                "firmware baseline through its life on Dell OpenManage "
                "Enterprise and counts two things: servers out of baseline, "
                "which nobody can state yet, and unplanned reboots, which "
                "stays at 0. The services at the bottom of the map are lit "
                "on every step; the console is not on that path."
            ),
            technical=(
                "Six PowerEdge hosts, three groups of two, unmanaged. "
                "Components tracked: BIOS, iDRAC, NIC, RAID controller. No "
                "inventory, no baseline: devicesOutOfBaseline is null. "
                "serversServing 6, unplannedReboots 0. Workload regions lit; "
                "no console region lit."
            ),
            expert="Six hosts, unmanaged. No inventory, no baseline. 6/6 serving.",
        ),
        [], elapsed=0, cost=1,
    )

    # 1 -----------------------------------------------------------------------
    for d in fleet:
        d["discovered"] = True
    snapshot(
        "discover", "Discovery finds six iDRACs",
        L(
            novice=(
                "A management program called OpenManage Enterprise is now "
                "running. It is not installed on the servers. It is a "
                "separate virtual machine that sits on the management "
                "network, a network kept apart from the one customers' "
                "traffic uses. The administrator gives it a range of "
                "network addresses and a username and password, and it goes "
                "looking. It finds six iDRACs, one per server, and lists "
                "them. The administrator sorts them into three groups: web, "
                "database and virtualization. Notice what the program is "
                "talking to. It reaches each server's management computer, "
                "never the website or the database. The servers do not "
                "pause while this happens."
            ),
            plain=(
                "OpenManage Enterprise is deployed as a virtual appliance "
                "on the management network. A discovery job is given an "
                "address range and iDRAC credentials. It finds six iDRACs "
                "and adds the servers to the console, where they are put "
                "into three groups. The console talks only to the iDRACs. "
                "It is not in the path of the traffic the servers carry, "
                "so all six keep serving. Nothing has been read from them "
                "yet beyond their identity."
            ),
            standard=(
                "OpenManage Enterprise (OME) is deployed as a virtual "
                "appliance and given a discovery job: an address range and "
                "iDRAC credentials. Dell's protocol matrix lists Redfish "
                "(a REST management API) and WS-Man for PowerEdge servers. "
                "The job finds six iDRACs and onboards the servers, which "
                "are sorted into three static groups. Every line the "
                "console draws ends at an iDRAC: it manages a server "
                "through its management controller and is not in the "
                "server's data path. devicesDiscovered is 6. The console "
                "still cannot say what firmware any of them runs."
            ),
            technical=(
                "OME appliance up; discovery job over the management "
                "network (Redfish or WS-Man to iDRAC per Dell's protocol "
                "matrix). 6 iDRACs onboarded, three static groups. "
                "devicesDiscovered 6, devicesInventoried 0. Hosts "
                "untouched; 6/6 serving."
            ),
            expert="Discovery: 6 iDRACs onboarded, 3 static groups. No inventory yet.",
        ),
        [CONSOLE, SVC_INVENTORY, *_regions(fleet, all_ids), *GROUP_REGIONS],
        elapsed=20, cost=2,
    )

    # 2 -----------------------------------------------------------------------
    _take_inventory(fleet)
    snapshot(
        "inventory", "First inventory: what is installed",
        L(
            novice=(
                "Now the management program asks each iDRAC a question: "
                "what is installed on your server? Each one answers with a "
                "list of parts and version numbers. This is called taking "
                "an inventory. The table under the map fills in. For the "
                "first time there is one place that shows the firmware "
                "version of every part in all six servers. It is worth "
                "being exact about what this table is. It is a copy, taken "
                "at one moment. If a server changes later, the table does "
                "not change by itself. It is only as fresh as the last "
                "time the question was asked. That detail decides how this "
                "story ends."
            ),
            plain=(
                "An inventory job reads each server's hardware and firmware "
                "versions through its iDRAC. The fleet table fills in with "
                "what the console read. This is a snapshot: the console "
                "holds what it was told at inventory time and does not "
                "watch servers continuously for firmware changes. Dell's "
                "documentation says the same. There is still nothing to "
                "compare the versions with, so nothing is yet called out "
                "of date."
            ),
            standard=(
                "An inventory job reads each server's firmware versions "
                "through its iDRAC, and the fleet table fills in. The "
                "console now holds, for every component of every server, "
                "the version it was told. That is a snapshot and not a "
                "live view: Dell's knowledge base states that OME does not "
                "continuously poll devices for firmware changes outside "
                "scheduled or triggered inventory tasks. inventoryCurrent "
                "is true because nothing has changed since. "
                "devicesOutOfBaseline is still null: there is an inventory "
                "and no baseline to hold it against. A list of versions "
                "is not yet an opinion about them."
            ),
            technical=(
                "Inventory job via iDRAC: per-component installed versions "
                "stored in the console. devicesInventoried 6, "
                "inventoryCurrent true. Stored snapshot only; OME does not "
                "poll for firmware change between inventory tasks (Dell KB "
                "000510650). No baseline: devicesOutOfBaseline null."
            ),
            expert="Inventory 6/6, current. Snapshot, not a poll. No baseline yet.",
        ),
        [CONSOLE, SVC_INVENTORY, *_regions(fleet, all_ids)],
        elapsed=35, cost=2,
    )

    # 3 -----------------------------------------------------------------------
    run["catalog"] = True
    snapshot(
        "catalog", "A catalog is chosen: the pinned repository",
        L(
            novice=(
                "To say a server is out of date, you need a list of the "
                "versions you want. That list is called a catalog. There "
                "are two places to get one. Dell publishes a catalog "
                "online, and the program can fetch the newest copy every "
                "day or week. Or the company can build its own list with a "
                "free Dell tool called Dell Repository Manager, test it, "
                "and keep it on a file server. This team picks its own "
                "list. The reason is control. In January 2026 Dell's online "
                "catalog briefly included a new component that restarted "
                "servers when it was installed, even though it was marked "
                "as not needing a restart. Dell documented the problem and "
                "fixed it within days. A list that only changes when you "
                "change it would not have picked that up overnight."
            ),
            plain=(
                "A catalog is the list of firmware versions to hold "
                "servers to. OME can take one from Dell online (the Dell "
                "Enterprise Catalog, refreshed manually or automatically) "
                "or from a network path holding a custom catalog built "
                "with Dell Repository Manager. This team chooses the "
                "custom one, so the target versions change only when they "
                "decide. Dell's own knowledge base shows why that matters: "
                "catalog 26.01.05 of January 2026 carried a component that "
                "restarted servers although it was marked as needing no "
                "reboot. Nothing has touched a server in this step."
            ),
            standard=(
                "A catalog lists the firmware versions available for each "
                "server model. OME 4.8 offers three sources: the Dell "
                "Enterprise Catalog and the Infrastructure Update Catalog, "
                "both fetched from Dell and refreshed manually, daily or "
                "weekly, and a Network Path (NFS, CIFS, HTTP or HTTPS) "
                "holding a custom catalog built with Dell Repository "
                "Manager. This team chooses the custom repository, so the "
                "desired state moves only when they move it. The reason is "
                "documented: Dell KB 000412381 describes online catalog "
                "26.01.05 (January 2026) carrying a Dell Connectivity "
                "Client component that OME did not support and that "
                "restarted servers although its reboot requirement read "
                "No; Dell removed it in 26.01.07 and added support in OME "
                "4.6.0. A pinned catalog trades freshness for that kind of "
                "surprise. Only one catalog block is lit."
            ),
            technical=(
                "Catalog source: Network Path, custom catalog from Dell "
                "Repository Manager, over the online Dell Enterprise "
                "Catalog. catalogChosen true. Rationale: KB 000412381, "
                "catalog 26.01.05 shipped an unsupported DCC component "
                "that restarted hosts despite Reboot Required = No "
                "(removed in 26.01.07; supported from OME 4.6.0). No "
                "device contact in this step."
            ),
            expert="Catalog: Network Path, DRM-built, pinned. See KB 000412381 for why.",
        ),
        [CONSOLE, CATALOG_CHOSEN],
        elapsed=50, cost=1,
    )

    # 4 -----------------------------------------------------------------------
    run["baseline"] = True
    snapshot(
        "baseline", "The baseline is declared for three groups",
        L(
            novice=(
                "This is the step the whole idea rests on. The "
                "administrator creates a baseline. A baseline is a "
                "statement: these groups of servers should run the "
                "versions in this catalog. It takes a name, a catalog and "
                "a list of groups, and that is all. No server is contacted "
                "and nothing is installed. But from now on the question "
                "changes. It is no longer 'what does this server run?', "
                "asked six times. It is 'which servers differ from what we "
                "declared?', asked once. The program already holds both "
                "halves of the answer, the inventory and the baseline, so "
                "the count on the right appears: four servers are behind. "
                "The next step turns that into a report an administrator "
                "can read."
            ),
            plain=(
                "The administrator creates a firmware baseline: a name, "
                "the chosen catalog, and the three groups as targets. "
                "Creating it changes nothing on any server. Dell's guide "
                "says non-compliant devices are not updated automatically. "
                "What it changes is the question. With an inventory and a "
                "baseline both in hand, the difference between them can be "
                "computed, and this twin shows it at once: four of six "
                "servers are behind. The target row in the fleet table is "
                "now filled in."
            ),
            standard=(
                "The baseline is declared under Configuration > "
                "Firmware/Driver Compliance > Create Baseline: a name, the "
                "catalog, and the three groups as targets. A baseline is "
                "desired state for a set of devices; it is data in the "
                "console and writes nothing to a server. Dell's guide "
                "notes that non-compliant devices are not updated "
                "automatically. From this step the twin can compute "
                "devicesOutOfBaseline, because both operands now exist: it "
                "is the stored inventory compared with the baseline, 4 of "
                "6 servers and 8 components. The fleet is now managed "
                "against one declaration; the per-server question has "
                "become a per-fleet one. The console has not yet presented "
                "this as a report."
            ),
            technical=(
                "Create Baseline: name + catalog + Select Groups (3). "
                "baselineDefined true. No writes. devicesOutOfBaseline is "
                "now computable from stored inventory vs baseline: 4 "
                "devices, 8 components. reportStatus none until Check "
                "Compliance."
            ),
            expert="Baseline = catalog x 3 groups. No writes. Computable drift: 4 devices / 8 components.",
        ),
        [CONSOLE, SVC_BASELINE, CATALOG_CHOSEN, *GROUP_REGIONS],
        elapsed=55, cost=1,
    )

    # 5 -----------------------------------------------------------------------
    run_report()
    snapshot(
        "check", "Compliance report: four servers drift",
        L(
            novice=(
                "The administrator clicks Check Compliance, and the "
                "program compares its inventory with the baseline, part by "
                "part. The result is a report. Four servers are behind, "
                "and the report says exactly where: the first web server "
                "needs a newer BIOS and network card firmware, the second "
                "only the network card, the first database server needs "
                "three updates and the second two. The two virtualization "
                "servers match and are left alone. The report also says, "
                "for each update, whether the server must restart to "
                "apply it. Look at the map: no line to any server is lit. "
                "The report was worked out from information the program "
                "already had. Up to this moment nothing has been changed "
                "on any server."
            ),
            plain=(
                "Check Compliance compares the stored inventory with the "
                "baseline and produces a report: for each server and each "
                "component, the current version, the baseline version, "
                "and whether a reboot is required. Four servers have "
                "older firmware than the baseline, eight components in "
                "all. The two virtualization servers match. The comparison "
                "runs inside the console; no iDRAC is contacted. This is "
                "also the last step on which every server is exactly as "
                "it was found."
            ),
            standard=(
                "Check Compliance, then View Report. The report lists, per "
                "device and per component, the current version, the "
                "baseline version, a compliance status and a Reboot "
                "Required value of Yes, If Needed or No. Dell's statuses "
                "are OK, Upgrade, Critical, Warning, Downgrade and "
                "Unknown; the baseline as a whole takes the status of its "
                "least compliant device. Here four servers are behind on "
                "eight components: BIOS and network adapter on web-1, "
                "network adapter on web-2, BIOS, iDRAC and RAID controller "
                "on db-1, BIOS and RAID controller on db-2. Both "
                "virtualization servers read OK. No iDRAC or host region "
                "is lit: the report is computed from stored inventory. "
                "packagesWritten is 0 and every installed version is what "
                "it was at the start. Nothing is written to a server "
                "before this report exists."
            ),
            technical=(
                "Check Compliance > View Report. Per component: current vs "
                "baseline version, status (OK / Upgrade / Critical / "
                "Warning / Downgrade / Unknown), Reboot Required (Yes / If "
                "Needed / No). reportStatus drift: 4 devices, 8 "
                "components; virt-1 and virt-2 OK. Computed from stored "
                "inventory, no device contact. packagesWritten 0."
            ),
            expert="Report: 4 devices / 8 components behind; virt pair OK. Zero writes so far.",
        ),
        [CONSOLE, SVC_INVENTORY, SVC_BASELINE, SVC_REPORT],
        elapsed=60, cost=2,
    )

    # 6 -----------------------------------------------------------------------
    drifted = [d["id"] for d in fleet if console_drift(d["components"])]
    run["packages"] += _send_updates(fleet)
    snapshot(
        "stage", "Updates staged in the job queues: no host reboots",
        L(
            novice=(
                "The administrator selects the four servers in the report "
                "and clicks Make Compliant. Then comes the choice that "
                "keeps this safe. The program can restart each server "
                "straight away to install the updates, or it can stage "
                "them. Staging means the update files are delivered to "
                "each server's iDRAC and wait in a queue until the next "
                "time the server restarts. The administrator stages. "
                "Seven updates now wait, shown by the green dots. One "
                "update did not need to wait: the new iDRAC firmware on "
                "the first database server. The iDRAC restarts itself to "
                "load it while the database keeps running. All six servers "
                "are still serving, and the updates will take effect at a "
                "time people have chosen."
            ),
            plain=(
                "Make Compliant on the four servers, with the server "
                "option Stage for next server reboot. The console sends "
                "one update package per drifted component, eight in all, "
                "to the iDRACs. Seven need a host restart and sit in the "
                "iDRAC job queues. The eighth, iDRAC firmware for db-1, "
                "needs none: the controller applies it and restarts "
                "itself while the host keeps serving. No host has "
                "rebooted. The compliance report is now out of date, "
                "because one server has already changed."
            ),
            standard=(
                "Make Compliant is run on the four servers the report "
                "named, with Update Now and the server option Stage for "
                "next server reboot, which Dell describes as triggering "
                "the update when the next server reboot happens. The "
                "alternative, Reboot server immediately, is why Dell's own "
                "how-to warns that Update Now may cause a server to "
                "reboot. Eight packages go out. Seven wait in iDRAC job "
                "queues for a host restart. The eighth is db-1's iDRAC "
                "firmware, the example Dell gives of an update that needs "
                "no host reboot: the controller applies it and restarts "
                "itself, and the host keeps serving. serversServing is 6 "
                "and unplannedReboots is 0, and staging is what makes "
                "that true. The two compliant servers received nothing. "
                "reportStatus is now stale. Which of these four components "
                "need a restart is this twin's illustrative reading."
            ),
            technical=(
                "Make Compliant: Update Now + Stage for next server "
                "reboot. packagesWritten 8 = components the report listed. "
                "updatesStaged 7 in iDRAC job queues (Reboot Required "
                "Yes). db-1 iDRAC firmware (Reboot Required No) applied "
                "immediately; BMC restart, host up. serversServing 6, "
                "unplannedReboots 0. reportStatus stale. virt pair "
                "untouched."
            ),
            expert="Staged: 8 packages, 7 queued, db-1 iDRAC applied in place. 0 host reboots.",
        ),
        [CONSOLE, SVC_REPORT, SVC_JOBS, *_regions(fleet, drifted)],
        elapsed=95, cost=3,
    )

    # 7, 8 --------------------------------------------------------------------
    wave_copy = [
        (
            "Window, first wave: one server of each pair reboots",
            L(
                novice=(
                    "It is the middle of the night, inside a maintenance "
                    "window: a period agreed in advance when servers may "
                    "be taken down. The first web server and the first "
                    "database server restart. As each one starts up again, "
                    "it installs the updates that were waiting. This is "
                    "the real cost of keeping firmware current. For "
                    "roughly half an hour each of these two servers does "
                    "no work at all. No management software removes that; "
                    "it only lets you choose when it happens and how many "
                    "servers are down at once. Here it is one of each "
                    "pair, so the website and the database stay up on the "
                    "partner. This is the longest step in the story, and "
                    "the playback lingers on it for that reason."
                ),
                plain=(
                    "The maintenance window opens. web-1 and db-1 reboot "
                    "and apply their staged updates during start-up: BIOS "
                    "and network adapter on web-1, BIOS and RAID "
                    "controller on db-1. Each is out of service for about "
                    "26 minutes (illustrative). That downtime is the "
                    "honest cost of the whole process, and it is the "
                    "longest stage. Their partners web-2 and db-2 carry "
                    "the load. These are planned reboots; the unplanned "
                    "count stays at 0."
                ),
                standard=(
                    "The maintenance window opens and the first wave "
                    "reboots: web-1 and db-1, one server from each pair. "
                    "During start-up each applies what its job queue "
                    "holds; Dell's guide says a reboot-required update is "
                    "applied through the Lifecycle Controller, the "
                    "firmware-level environment the iDRAC drives. Four "
                    "updates apply. Each host is out of service for about "
                    "26 minutes, 52 server-minutes in all, and this step's "
                    "dwell is computed from that figure. This is the "
                    "honest cost of the idea: a baseline does not remove "
                    "the reboot, it moves it to a time the operator chose. "
                    "serversServing is 4 and every group still has a "
                    "server up. plannedReboots is 2, unplannedReboots 0. "
                    "The rolling order and the minutes are illustrative."
                ),
                technical=(
                    "windowOpen true. Wave 1: web-1, db-1 restart; staged "
                    "jobs applied at boot via Lifecycle Controller (4 "
                    "updates). ~26 min each, 52 server-minutes; cycleCost "
                    "derived from that and is the trace maximum. "
                    "serversServing 4, one per pair down. plannedReboots "
                    "2, unplannedReboots 0. updatesStaged 3."
                ),
                expert="Wave 1: web-1, db-1 down ~26 min each; 4 updates applied. 4/6 serving.",
            ),
        ),
        (
            "Window, second wave: drift closed on the servers",
            L(
                novice=(
                    "The first two servers are back and working. Now their "
                    "partners take a turn: the second web server and the "
                    "second database server restart and install their "
                    "waiting updates. When they come back, every server "
                    "in the fleet runs exactly the versions the baseline "
                    "asked for. The gap has been closed, at a planned "
                    "time, with four planned restarts and no surprise "
                    "ones. But look at the two counts on the right. The "
                    "twin's own count of servers that differ is 0. The "
                    "management program's count still says 4. The program "
                    "is not wrong; it has not looked yet. Its table is "
                    "the copy it took before any of this happened. The "
                    "update jobs finishing is not the same as proof."
                ),
                plain=(
                    "web-1 and db-1 are back in service. web-2 and db-2 "
                    "now reboot and apply their staged updates: three in "
                    "all. With that, the installed firmware on all six "
                    "servers matches the baseline, and no update is left "
                    "in any job queue. Four planned reboots, zero "
                    "unplanned. The console's own count has not moved "
                    "from 4, because its inventory dates from before the "
                    "updates. The report is stale and is not yet evidence "
                    "of anything."
                ),
                standard=(
                    "The second wave: web-2 and db-2 reboot while their "
                    "partners serve, and apply the remaining three staged "
                    "updates. With this step the drift is closed on the "
                    "servers themselves: devicesActuallyDrifted is 0 and "
                    "updatesStaged is 0. It closed at the window and "
                    "nowhere else, with plannedReboots 4 and "
                    "unplannedReboots 0. The console's "
                    "devicesOutOfBaseline still reads 4. That is correct "
                    "behaviour and the reason for the next step: the "
                    "console's number is its last inventory compared with "
                    "the baseline, and Dell's guide says that for a staged "
                    "update you wait for it to complete on the device and "
                    "then collect inventory. A finished job is a claim. "
                    "Dell's guide also notes that OME reboots the target "
                    "server even if the job fails in iDRAC, so a reboot "
                    "is not proof either."
                ),
                technical=(
                    "Wave 2: web-2, db-2 restart; 3 staged updates "
                    "applied; 43 server-minutes. devicesActuallyDrifted 0, "
                    "updatesStaged 0, plannedReboots 4, unplannedReboots "
                    "0. Console view unchanged: devicesOutOfBaseline 4, "
                    "inventoryCurrent false, reportStatus stale. Staged "
                    "updates need a later inventory and Check Compliance "
                    "(OME 4.8 User's Guide)."
                ),
                expert="Wave 2 done. Metal: 0 drift. Console: still 4, inventory stale.",
            ),
        ),
    ]
    clock = 720
    for wave, (label, description) in zip(_waves(fleet), wave_copy):
        minutes = _reboot(fleet, wave)
        snapshot(
            "window", label, description,
            [CONSOLE, SVC_JOBS, *_regions(fleet, wave, hosts=True)],
            elapsed=clock, cost=cycle_cost_for_downtime(minutes), window_open=True,
        )
        clock += 30

    # 9 -----------------------------------------------------------------------
    _take_inventory(fleet)
    snapshot(
        "reinventory", "Fresh inventory: the console reads the servers again",
        L(
            novice=(
                "Now the management program asks every iDRAC the same "
                "question it asked at the start: what is installed? All "
                "six answer, and the table is replaced with fresh "
                "readings. Only now does the program's count of servers "
                "behind the baseline fall from 4 to 0. This step is easy "
                "to skip and it should not be. An update job that reports "
                "success tells you the job ran. It does not tell you what "
                "the server is running now. Updates can fail part-way, "
                "and Dell's own support notes describe cases where "
                "servers behaved differently from what the screen "
                "promised. Reading the servers again is the only "
                "evidence that counts. For updates that were staged, the "
                "program does not do this for you: someone runs the "
                "inventory, or waits for the scheduled one."
            ),
            plain=(
                "An inventory job runs against all six servers and the "
                "console's table is replaced with current readings. The "
                "console's count of servers out of baseline drops from 4 "
                "to 0, and its inventory matches the servers again. For "
                "staged updates this is a manual step or the next "
                "scheduled inventory; Dell's guide says to wait for the "
                "update to complete on the device before collecting "
                "inventory. The compliance report has still not been "
                "re-run, so it is still marked stale."
            ),
            standard=(
                "A fresh inventory job reads all six servers through "
                "their iDRACs. devicesOutOfBaseline falls from 4 to 0 on "
                "this step and no earlier, because it is computed from "
                "the inventory and the inventory has only now changed. "
                "inventoryCurrent is true again. For staged updates "
                "Dell's guide makes this the operator's job: wait until "
                "the update completes on the target, run an inventory or "
                "wait for the scheduled one, then click Check Compliance. "
                "The discipline is to verify after and not assume. Dell "
                "documents why: KB 000412381 (a catalog component that "
                "restarted servers marked as needing no reboot) and KB "
                "000270340 (OME 4.3.0 and 4.3.1 ignoring the Reboot "
                "Required filter) are both cases where what the console "
                "showed and what servers did came apart. The report "
                "itself is still the old one, so reportStatus stays "
                "stale for one more step."
            ),
            technical=(
                "Inventory job, 6 iDRACs. devicesOutOfBaseline 4 -> 0, "
                "inventoryCurrent true. Manual or scheduled after staged "
                "updates per the 4.8 User's Guide. reportStatus still "
                "stale until Check Compliance. Cf. KB 000412381, KB "
                "000270340 for console/server divergence."
            ),
            expert="Re-inventory: console drift 4 -> 0. Report not yet re-run.",
        ),
        [CONSOLE, SVC_INVENTORY, *_regions(fleet, all_ids)],
        elapsed=clock + 20, cost=2,
    )

    # 10 ----------------------------------------------------------------------
    run_report()
    snapshot(
        "compliant", "Compliant: the report agrees with the servers",
        L(
            novice=(
                "The administrator clicks Check Compliance once more. The "
                "program compares its fresh readings with the baseline "
                "and every server matches. The fleet is compliant, and "
                "this time the word rests on something: a reading taken "
                "after the changes, not a guess made from jobs finishing. "
                "Count what it took. One statement of what the fleet "
                "should run. One report. Eight update files. Four planned "
                "restarts in one night, two servers at a time, and no "
                "restart anybody did not plan. The website, the database "
                "and the virtual machines were available throughout. "
                "Tomorrow the same baseline is still there. When a new "
                "server joins a group, or the catalog is updated, the "
                "same check will show what has drifted. The versions and "
                "times in this story are illustrative."
            ),
            plain=(
                "Check Compliance is run again on the fresh inventory and "
                "the baseline reports compliant: all six servers match on "
                "all four components. Totals: 8 packages sent, 4 planned "
                "reboots, 0 unplanned, 95 server-minutes of downtime, and "
                "every group kept at least one server up throughout. The "
                "baseline remains in place, so the next catalog revision "
                "or a newly added server shows up as drift on the next "
                "check. Versions and timings are illustrative."
            ),
            standard=(
                "Check Compliance is re-run against the fresh inventory "
                "and the baseline reports compliant. Compliance is "
                "declared here, on a current inventory, and at no earlier "
                "step: not when the jobs were created, not when the hosts "
                "came back. The totals are 8 packages, 4 planned reboots, "
                "0 unplanned, 95 server-minutes of planned downtime, and "
                "no group was ever entirely down. The baseline outlives "
                "the cycle. Dell's guide notes that changing a group does "
                "not refresh compliance automatically, so a new server or "
                "a revised catalog shows as drift at the next check, and "
                "the loop runs again. The fleet, the version strings, the "
                "rolling order and all timings are illustrative; the "
                "workflow and option names are from Dell's OpenManage "
                "Enterprise 4.8 documentation."
            ),
            technical=(
                "Check Compliance on current inventory: reportStatus "
                "compliant, devicesOutOfBaseline 0 = "
                "devicesActuallyDrifted. Totals: packagesWritten 8, "
                "plannedReboots 4, unplannedReboots 0, 95 server-minutes "
                "down, min one server per group serving. Baseline "
                "persists; group changes need a manual re-check. Figures "
                "illustrative."
            ),
            expert="Compliant on fresh inventory. 8 packages, 4 planned reboots, 0 unplanned.",
        ),
        [CONSOLE, SVC_BASELINE, SVC_REPORT, *GROUP_REGIONS],
        elapsed=clock + 25, cost=1,
    )
    return trace
