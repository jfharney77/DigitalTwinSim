"""Fail over to Azure, then get home again (TI-135). Pure: no IO, no clock.

The extension trace in ``engine.py`` builds a recovery copy and stops. This
module uses it, in two cases that look the same on the day of the failure:

``outage``
    The data centre was unreachable and its cluster comes back with its data.
    Only what changed in Azure has to travel home.
``cluster-lost``
    The cluster is gone. A replacement holds nothing, so everything travels.

Failover moves no bytes in either case: it makes the Azure copy writable. The
difference is the way back, and it is the twin's own transfer arithmetic
(``transfer_minutes`` at ``EFFECTIVE_GBPS``).

Sourced, from Dell's SyncIQ architecture guide and CLI failover article (URLs
in ``sources.json``): failover is allowing writes on the target; failback
starts with resync-prep run on the original source, which restores that
cluster's last good snapshot and creates a ``_mirror`` policy on the target;
the mirror policy sends the changes made on the target back.

Assumed, and said so on the page: a replacement cluster has no snapshot for
resync-prep to restore, so it takes a new policy and a full copy (our reading,
not a Dell procedure we found); every changed byte counts as new data, so a
lost cluster gets the dataset plus all of the changes; the copy home runs at
the same 8 Gb/s as the copy out. Not modelled: the time to redirect clients,
the time to obtain a replacement cluster, and the small catch-up run for work
saved while the copy home is running. So each transfer figure is a floor.

The egress price is Microsoft's list price for ExpressRoute's metered plan in
Zone 1, read on 2026-12-12. Other zones, the unlimited plan and traffic over a
VPN are billed differently, which is why the page lets the reader change it.
"""

from __future__ import annotations

from .engine import (
    CLOUD_DISKS,
    CLOUD_INFRA,
    CLOUD_NODES,
    DAILY_CHANGE_TB,
    DATASET_TB,
    EFFECTIVE_GBPS,
    ONPREM_DRIVES,
    ONPREM_NODES,
    ONPREM_SERVING,
    RAW_CAPACITY_TIB,
    simulate,
    transfer_minutes,
)
from .leveling import L
from .models import FailbackRow, FailoverState, ScenarioInfo

SCENARIO_IDS = ("outage", "cluster-lost")
DEFAULT_DAYS = 3
MAX_DAYS = 30
#: USD per GB leaving Azure: ExpressRoute metered plan, Zone 1 list price.
EGRESS_USD_PER_GB = 0.025

_DAY = 24 * 60

_SITE = ["apps-onprem", "proto-onprem", "ns-onprem", *ONPREM_NODES, *ONPREM_DRIVES, "datacenter"]
_AZURE_SERVING = ["gpu-azure", "proto-azure", "ns-azure", *CLOUD_INFRA]


def returned_tb(scenario: str, days: int) -> float:
    """What has to cross the link to make the home cluster current again."""
    if scenario not in SCENARIO_IDS:
        raise ValueError(f"unknown scenario {scenario!r}")
    changed = DAILY_CHANGE_TB * days
    return round(changed if scenario == "outage" else DATASET_TB + changed, 3)


def return_minutes(scenario: str, days: int) -> int:
    return transfer_minutes(returned_tb(scenario, days), EFFECTIVE_GBPS)


def egress_usd(terabytes: float, usd_per_gb: float = EGRESS_USD_PER_GB) -> float:
    return round(terabytes * 1000 * usd_per_gb, 2)


def _span(minutes: int) -> str:
    if minutes < 180:
        return f"{minutes} minutes"
    return f"{minutes / 60:.1f} hours"


def _days(days: int) -> str:
    return f"{days} day" if days == 1 else f"{days} days"


def _tb(value: float) -> str:
    return f"{value:.2f} TB"


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id="outage",
            title="Fail over: the site was unreachable",
            blurb=L(
                standard=(
                    "A long outage takes the data centre offline and the cluster "
                    "comes back with its data. Only the changes made in Azure "
                    "travel home."
                ),
                novice=(
                    "The building loses power or its network for some days. Work "
                    "moves to the copy in Azure. When the building returns, its "
                    "cluster still holds its files, so only what was changed in "
                    "Azure has to be sent back."
                ),
                expert="Source intact: incremental failback of the Azure-side changes.",
            ),
        ),
        ScenarioInfo(
            id="cluster-lost",
            title="Fail over: the cluster was lost",
            blurb=L(
                standard=(
                    "A fire destroys the cluster. A replacement holds nothing, so "
                    "the whole dataset and every change travel home."
                ),
                novice=(
                    "A fire destroys the storage computers. Work moves to the copy "
                    "in Azure. New computers bought to replace them are empty, so "
                    "every file has to be sent back across the one network line."
                ),
                expert="Source destroyed: full copy to a replacement cluster.",
            ),
        ),
    ]


def intro(scenario: str) -> str:
    if scenario == "outage":
        return L(
            standard=(
                "The same start as a lost cluster, and a different bill. The data "
                "centre drops off the network, the Azure copy is made writable, "
                "people work there, and the old cluster comes back with its data "
                "intact. Only the changes made in Azure return."
            ),
            novice=(
                "Here the company's building is cut off for a while. Its storage "
                "computers are fine, only out of reach. The copy in Azure is "
                "switched so that it accepts changes, and people work from it. "
                "When the building comes back, its files are still there, so only "
                "the new work from Azure has to be sent home."
            ),
            expert=(
                "Unreachable, not lost: allow-writes, work in Azure, resync-prep, "
                "incremental mirror sync, switch back."
            ),
        )
    return L(
        standard=(
            "The same start as an outage, and a different bill. The cluster is "
            "destroyed, the Azure copy is made writable, people work there, and a "
            "replacement cluster arrives empty. Everything has to cross the link."
        ),
        novice=(
            "Here the company's storage computers are destroyed. The copy in Azure "
            "is switched so that it accepts changes, and people work from it. New "
            "computers arrive later with nothing on them, so every file has to be "
            "sent back to them over the same single network line."
        ),
        expert=(
            "Source destroyed: allow-writes, work in Azure, full copy to a "
            "replacement, switch back."
        ),
    )


def simulate_failover(scenario: str, days: int = DEFAULT_DAYS) -> list[FailoverState]:
    """From the failure to the day the home cluster takes writes again.

    Minutes count from the failure. Steps that take an unmodelled time (the
    decision to fail over, redirecting clients, buying a cluster) do not
    advance the clock."""
    lost = scenario == "cluster-lost"
    back_tb = returned_tb(scenario, days)
    sync = return_minutes(scenario, days)
    cost = egress_usd(back_tb)
    changed = round(DAILY_CHANGE_TB * days, 3)
    out_tb = simulate()[-1].transferred_tb
    worked = days * _DAY
    home_tb = round(out_tb + back_tb, 3)
    down = list(_SITE)
    home_serving = [r for r in ONPREM_SERVING]

    def state(step: int, phase: str, label: str, description: str, **kw) -> FailoverState:
        fields = dict(
            step=step, phase=phase, label=label, description=description,
            elapsed_minutes=0, cycle_cost=1, cloud_nodes=CLOUD_NODES, namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB, replicated_percent=100,
            transferred_tb=out_tb, link_gbps=0.0, transfer_minutes=0,
            format_conversions=0, application_changes=0, dell_hardware_in_azure=0,
            target_writable=False, source_writable=False, returned_tb=0.0,
            egress_usd=0.0, down_regions=[],
        )
        fields.update(kw)
        fields["writable_sides"] = int(fields["source_writable"]) + int(fields["target_writable"])
        return FailoverState(**fields)

    fail = state(
        0, "fail",
        "The cluster is destroyed" if lost else "The data centre drops off the network",
        L(
            standard=(
                "A fire in the data centre destroys the cluster. Work saved since "
                "the last finished sync is gone with it. The Azure copy holds "
                "everything up to that sync, and it is still read-only, so for now "
                "nobody can write anywhere."
            ),
            novice=(
                "A fire destroys the storage computers in the company's building. "
                "Anything saved after the last copy to Azure finished is lost. The "
                "copy in Azure has everything up to that point. It can be read but "
                "not yet changed, so at this moment nobody can save any work."
            ),
            expert=(
                "Source destroyed. RPO is the last successful job. Target still "
                "read-only: zero writable sides."
            ),
        ) if lost else L(
            standard=(
                "A long failure takes the data centre offline. The cluster and its "
                "disks are unharmed, but nobody can reach them. The Azure copy "
                "holds everything up to the last finished sync, and it is still "
                "read-only, so for now nobody can write anywhere."
            ),
            novice=(
                "Something such as a long power cut takes the company's building "
                "out of reach. The storage computers there are not damaged. The "
                "copy in Azure has everything up to the last copy that finished. "
                "It can be read but not yet changed, so at this moment nobody can "
                "save any work."
            ),
            expert=(
                "Source unreachable, intact. Target current to the last successful "
                "job and read-only: zero writable sides."
            ),
        ),
        active_regions=["ns-azure", "azure-platform"],
        down_regions=down,
    )
    allow = state(
        1, "allow_writes",
        "Allow writes: the Azure copy becomes the working file system",
        L(
            standard=(
                "An administrator allows writes on the target. That is the whole "
                "failover, and it moves no bytes: the files are already there. "
                "Clients still have to be pointed at Azure, which means mounts, "
                "name records and people, and this twin puts no time on any of "
                "that."
            ),
            novice=(
                "An administrator tells the copy in Azure to accept changes. This "
                "switch is called failover. Nothing has to be sent anywhere, "
                "because the files are already in Azure. People and programs "
                "still have to be redirected to the Azure cluster, which can take "
                "longer than the switch itself. This twin does not put a time on "
                "that."
            ),
            expert=(
                "isi sync recovery allow-write. No data movement. Client "
                "redirection is unmodelled."
            ),
        ),
        active_regions=list(_AZURE_SERVING),
        target_writable=True,
        down_regions=down,
    )
    work = state(
        2, "azure_work",
        f"{_days(days).capitalize()} of work in Azure",
        L(
            standard=(
                f"People and jobs work against the Azure cluster for {_days(days)}. "
                f"At the twin's 2% a day, {_tb(changed)} changes. The home side "
                "learns none of it until it is sent back."
            ),
            novice=(
                f"For {_days(days)}, everyone works from the copy in Azure. In this "
                f"example about 2% of the files change each day, {_tb(changed)} in "
                "all. None of this new work exists at the company's own site. All "
                "of it will have to be carried back."
            ),
            expert=f"{_days(days)} on the target; {_tb(changed)} changed (2%/day).",
        ),
        active_regions=list(_AZURE_SERVING),
        elapsed_minutes=worked,
        cycle_cost=3,
        target_writable=True,
        down_regions=down,
    )
    back = state(
        3, "return",
        "A replacement cluster arrives, holding nothing" if lost
        else "The site returns, and resync-prep readies the old cluster",
        L(
            standard=(
                "A replacement cluster is installed. It has no files and no "
                "snapshot of the old one, so there is nothing for resync-prep to "
                "restore: a new policy from Azure has to copy everything. That is "
                "this twin's reading of how SyncIQ works, not a Dell procedure it "
                "has read. The time to get the hardware is not counted."
            ),
            novice=(
                "New storage computers are installed at the company's site. They "
                "are empty. The usual shortcut for going home relies on a saved "
                "picture of the old cluster's files, and that was destroyed with "
                "it, so we assume everything must be copied again. The weeks it "
                "may take to get new computers are not counted here."
            ),
            expert=(
                "Replacement cluster: no snapshot to resync from, so a new policy "
                "and full copy (assumption). Procurement time excluded."
            ),
        ) if lost else L(
            standard=(
                "The old cluster is reachable again with its data intact. Before "
                "anyone writes to it, resync-prep is run on it: it restores the "
                "last good snapshot and creates a mirror policy on the Azure side. "
                "Anything saved at home after the last finished sync is rolled "
                "back by that restore, so copy it aside first."
            ),
            novice=(
                "The company's building is back, and its files are still there. "
                "Nobody is allowed to change them yet. A preparation step, called "
                "resync-prep, returns the old cluster to the last point both "
                "sides agree on and sets up copying in the opposite direction. "
                "Work saved at home after the last copy to Azure would be undone "
                "by this, so it should be saved somewhere else first."
            ),
            expert=(
                "Source back. resync-prep restores last-known-good and creates the "
                "_mirror policy; post-snapshot source writes are rolled back."
            ),
        ),
        active_regions=[*_AZURE_SERVING, *ONPREM_NODES, *ONPREM_DRIVES, "datacenter", "synciq"],
        elapsed_minutes=worked,
        target_writable=True,
    )
    reverse = state(
        4, "reverse_sync",
        "Everything is copied home" if lost else "The changes are copied home",
        L(
            standard=(
                f"The copy runs from Azure to the home cluster: {_tb(back_tb)} at "
                f"8 Gb/s is {_span(sync)}. Azure stays the working side. "
                + ("The dataset goes, plus the changes, counted as new data. " if lost
                   else "Only what changed in Azure goes. ")
                + "The figure is a floor, since a resync can send more than the "
                "changed bytes."
            ),
            novice=(
                f"The files now travel from Azure back to the company: "
                f"{_tb(back_tb)} over a line carrying 8 gigabits a second, which "
                f"takes {_span(sync)}. People go on working in Azure while it runs. "
                + ("Every file has to go, together with the new work. " if lost
                   else "Only the new and changed files have to go. ")
                + "In real life a little more may be sent, so treat this as the "
                "shortest it could be."
            ),
            expert=(
                f"Mirror/full copy: {_tb(back_tb)}, {sync} min at 8 Gb/s. Floor."
            ),
        ),
        active_regions=[*_AZURE_SERVING, *ONPREM_NODES, *ONPREM_DRIVES, "datacenter",
                        *CLOUD_DISKS, "synciq", "link", "ns-onprem"],
        elapsed_minutes=worked + sync,
        cycle_cost=6,
        transferred_tb=home_tb,
        link_gbps=EFFECTIVE_GBPS,
        transfer_minutes=sync,
        returned_tb=back_tb,
        egress_usd=cost,
        target_writable=True,
    )
    quiesce = state(
        5, "quiesce",
        "Writes stop on both sides for the switch",
        L(
            standard=(
                "Writes are stopped in Azure and a last short run of the mirror "
                "policy catches up what was saved during the copy. For this moment "
                "neither side is writable, which is the price of never having two "
                "that are. That catch-up is not counted in the figures."
            ),
            novice=(
                "Before moving back, everyone stops saving work in Azure for a "
                "short while. One last small copy carries over anything saved "
                "while the big copy was running. During this pause neither side "
                "accepts changes. That prevents the two sides from each getting "
                "different new files. This small last copy is not added into the "
                "totals."
            ),
            expert="Quiesce Azure, final mirror job (uncounted). Zero writable sides.",
        ),
        active_regions=["ns-azure", "synciq", "ns-onprem"],
        elapsed_minutes=worked + sync,
        transferred_tb=home_tb,
        returned_tb=back_tb,
        egress_usd=cost,
    )
    home = state(
        6, "home",
        "Writes move back to the home cluster",
        L(
            standard=(
                "Writes are allowed on the home cluster and clients are pointed "
                "back at it. The Azure copy returns to being a read-only target. "
                f"Getting home took {_span(sync)} of copying and {_tb(back_tb)} "
                "leaving Azure, which is billed."
            ),
            novice=(
                "The company's cluster accepts changes again and people go back "
                "to it. The copy in Azure goes back to being read-only, waiting "
                f"for next time. Coming home took {_span(sync)} of copying, and "
                f"Microsoft charges for the {_tb(back_tb)} that left Azure."
            ),
            expert=(
                f"allow-write on source, resync-prep the mirror. {_tb(back_tb)} "
                "egressed."
            ),
        ),
        active_regions=list(home_serving),
        elapsed_minutes=worked + sync,
        transferred_tb=home_tb,
        returned_tb=back_tb,
        egress_usd=cost,
        source_writable=True,
    )
    return [fail, allow, work, back, reverse, quiesce, home]


def failback_rows(days: int = DEFAULT_DAYS) -> list[FailbackRow]:
    """The one-line-per-case table on the use-case page."""
    titles = {"outage": "Site unreachable", "cluster-lost": "Cluster lost"}
    return [
        FailbackRow(
            scenario=s,
            title=titles[s],
            to_read_write="One allow-writes step, no data moved. Redirecting clients is not timed.",
            return_minutes=return_minutes(s, days),
            returned_tb=returned_tb(s, days),
            egress_usd=egress_usd(returned_tb(s, days)),
        )
        for s in SCENARIO_IDS
    ]

# Sources read for the facts above (listed in sources.json):
# https://azure.microsoft.com/en-us/pricing/details/bandwidth/
# https://azure.microsoft.com/en-us/pricing/details/expressroute/
# https://www.dell.com/en-us/infohub/articles/dell-powerscale-synciq-architecture-configuration-and-considerations
# https://www.dell.com/support/kbdoc/en-us/000035266/what-are-the-cli-steps-for-synciq-failover-and-failback
