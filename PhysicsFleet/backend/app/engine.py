"""Pure fleet-operations engine (physics_specs/04). Tick = one sim-day.

The teaching core is the **admin-hours ledger**: every action — deploy
a site, patch a node, remediate a fault, reconcile drift — costs hours,
and the automation mode changes the cost by an order of magnitude.
Every fault strikes one site (rotating around the fleet), and headroom,
tolerance, capacity and exposure are judged at that site: one site's spare
node cannot take another's VMs. Fleet outage minutes and exposure days are
per average site, so a site that goes down counts for its 1/sites share.
Around it: deterministic MTBF faults (one per N node-days, rotating),
N+1 headroom math deciding whether a fault is a 2-minute failover or an
outage, monthly updates that manual fleets fall behind on (bounded by
the team's daily hour budget), drift that accumulates on unmanaged
nodes, and the APEX cost model (committed base + overage vs amortized
ownership) running as Archetype F on top.

Staged rollouts (DCI-083) sit behind ``config.rollout``. With the default
``all-at-once`` a bad change is today's fixed outage. With any other mode
the bad change's release goes out along the plan's path n(t) (``rollout.py``),
exposure accumulates in node-days, the first symptom is placed at the
median exposure (S(E) = 1/2) so the trace stays deterministic, the rollout
stops there, and the outage scales with the nodes it reached. The expected
blast radius from the same path is reported beside the trace's outcome.
"""

from __future__ import annotations

import math

from . import rollout as ro
from .constants import value as C
from .models import (
    FleetConfig,
    LogEntry,
    RolloutReport,
    Scenario,
    SimState,
    Summary,
    Workload,
)

DT_D = 1.0
#: The minutes one site can be down in one day.
DAY_MIN = 1440.0


def demand_multiplier(curve: str, day: int) -> float:
    if curve == "seasonal":
        return 1.0 + C("seasonal_amplitude") * math.sin(2 * math.pi * day / 90.0)
    if curve == "spiky":
        return C("spiky_amplitude") if (day % 60) < 10 else 0.85
    return 1.0


def rollout_path(scenario: Scenario, nodes: int) -> tuple[list[tuple[float, float]], float]:
    """The bad release's path n(t) under the config's rollout policy, and
    the duration it was planned for."""
    cfg = scenario.config
    pol = cfg.rollout
    per_node = C("patch_node_auto_h") if cfg.ops_mode == "automated" else C("patch_node_manual_h")
    # Nodes patched per day at full speed (the budget is per tick of DT_D).
    rate = C("admin_capacity_h_day") / per_node / DT_D
    window = nodes / rate                                # the team's patch window
    D = pol.duration_d if pol.duration_d is not None else window
    budget = rate if pol.respect_patch_budget else None
    if pol.mode == "constant-rate":
        D = max(D, window) if budget else D
        return ro.constant_rate_path(nodes, D), D
    if pol.mode == "stages":
        plan = [(min(s.nodes, nodes), s.soak_d) for s in pol.stages if s.nodes < nodes]
        path = ro.plan_path(plan, nodes, budget)
        return path, ro.path_duration(path)
    opt = ro.optimal_stages(nodes, D, pol.stage_count, release_risk(scenario), budget,
                            pol.detection_delay_d)
    return opt["path"], opt["duration"]


def rollout_report(scenario: Scenario) -> RolloutReport | None:
    """What the rollout panel draws: the plan's n(t) for the fleet at the
    start, the instant-patching optimum over the same days, and the
    expected blast radius of each. None unless a bad change is staged."""
    cfg = scenario.config
    if cfg.rollout.mode == "all-at-once" or not any(
            e.action == "bad-change" for e in scenario.events):
        return None
    nodes = cfg.sites * cfg.nodes_per_site
    risk = release_risk(scenario)
    delay = cfg.rollout.detection_delay_d
    path, D = rollout_path(scenario, nodes)
    per_node = C("patch_node_auto_h") if cfg.ops_mode == "automated" else C("patch_node_manual_h")
    window = nodes * per_node / C("admin_capacity_h_day") * DT_D
    D = max(D, 1e-9)
    known = ro.Risk(risk.hazard, None, risk.p_bad)
    opt = ro.optimal_continuous(nodes, D, risk)
    steps = 40
    opt_path = [[round(D * i / steps, 4),
                 round(ro.optimal_n_of_t(nodes, D, known, D * i / steps), 2)]
                for i in range(steps + 1)]
    stop = None
    if cfg.rollout.stop_on_symptom:
        stop = ro.time_at_exposure(path, ro.median_exposure(risk), nodes) + delay
    plan_b = (ro.blast_radius_path(path, risk, nodes, delay)
              if cfg.rollout.stop_on_symptom else float(nodes))
    return RolloutReport(
        plan_path=[[round(t, 4), round(n, 2)] for t, n in path],
        optimum_path=opt_path,
        duration_d=round(ro.path_duration(path), 3),
        patch_window_d=round(window, 3),
        stop_d=None if stop is None else round(stop, 3),
        plan_blast_expected=round(plan_b, 1),
        optimum_blast=round(opt["B"], 1),
        constant_rate_blast=round(ro.blast_radius_path(
            ro.constant_rate_path(nodes, max(D, window) if cfg.rollout.respect_patch_budget else D),
            risk, nodes, delay), 1),
        median_exposure_node_days=round(ro.median_exposure(risk), 2),
        budget_bound=bool(cfg.rollout.respect_patch_budget and D <= window + 1e-9),
    )


def release_risk(scenario: Scenario) -> ro.Risk:
    r = scenario.release
    return ro.Risk(r.hazard_per_node_day, r.hazard_shape, r.p_bad)


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    wl: Workload = scenario.workload
    events = sorted(scenario.events, key=lambda e: e.at_d)
    p = cfg.product
    automated = cfg.ops_mode == "automated"
    edge = p == "nativeedge"

    sites = cfg.sites
    nodes_per = cfg.nodes_per_site
    repairs_due: list[tuple[int, int]] = []   # per faulted node: (site, day it returns)
    next_site = 0                      # faults rotate around the fleet's sites
    node_day_acc = 0.0
    faults = 0
    truck_rolls = 0
    drift = 0.0
    outage_min = 0.0
    # Downtime an event has caused and the clock has not reached yet.
    outage_owed = 0.0
    version_current = 1.0              # fraction of fleet on latest software
    backlog_h = 0.0                    # ops work waiting for hours
    hours_cum = 0.0
    hours_window: list[float] = []
    updating_until = -1
    wan_down_until = -1
    demand_spike_until = -1
    spike_mult = 1.0
    vms_demand = float(wl.vms_per_site * sites)
    bill_cum = 0.0
    asvc_cost_acc = 0.0
    capex_cost_acc = 0.0
    vm_hours_acc = 0.0
    # Private Cloud: every whole VM of growth is one workload deployment,
    # charged at the catalog or the hand-built rate.
    private = p == "privatecloud"
    deploy_acc = 0.0
    deploys_cum = 0
    deploys_month = 0
    deploy_hours_cum = 0.0
    # A second stack adds patch work; a shared control plane absorbs most
    # of it, hand-run operations absorb none.
    stack_factor = 1.0
    if private and cfg.stacks > 1:
        stack_factor += (cfg.stacks - 1) * (
            C("second_stack_patch_overhead_auto") if automated
            else C("second_stack_patch_overhead_manual")
        )
    exposure_open_day = -1
    exposure_days: int | float = 0     # per average site; whole days at one site
    # DCI-083: the staged rollout of a bad release, if one is under way.
    staged = cfg.rollout.mode != "all-at-once"
    risk = release_risk(scenario)
    ro_start = -1                      # day the bad release started out
    ro_path: list[tuple[float, float]] = []
    ro_nodes = 0
    ro_stop = -1.0                     # rollout days from start to the stop (or completion)
    ro_hit = 0.0                       # nodes on the release at the stop
    ro_charged = True
    ro_logged: set[int] = set()
    blast_nodes: float | None = None
    blast_expected: float | None = None

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0

    steps = int(scenario.duration_d / DT_D)
    for step in range(steps + 1):
        t = int(step * DT_D)
        hours_today = 0.0
        new_faults = 0
        # Repaired nodes rejoin at the start of their due day.
        still_out = [r for r in repairs_due if r[1] > t]
        repaired_today = len(repairs_due) - len(still_out)
        repairs_due = still_out

        # --- Events -------------------------------------------------------
        while ei < len(events) and events[ei].at_d <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "deploy-sites" and ev.value is not None:
                n = int(ev.value)
                per_site = (
                    C("deploy_site_zerotouch_h") if (automated and edge)
                    else C("deploy_site_manual_h")
                )
                sites += n
                vms_demand += wl.vms_per_site * n
                backlog_h += n * per_site
                log.append(LogEntry(
                    t_d=t, severity="info",
                    message=(
                        f"{n} sites deployed — "
                        f"{n * per_site:.0f} admin-hours "
                        f"({'zero-touch' if automated and edge else 'site visits'})"
                    ),
                ))
            elif ev.action == "node-fault":
                faults += 1
                new_faults += 1
                log.append(LogEntry(t_d=t, severity="warning",
                                    message="Node fault (injected)"))
            elif ev.action == "cluster-update":
                updating_until = t + (2 if automated else 7)
                log.append(LogEntry(
                    t_d=t, severity="info",
                    message="Cluster update started"
                    + (" — rolling, one click" if automated
                       else " — manual, node by node"),
                ))
            elif ev.action == "bad-change":
                if p == "automationstudio" and cfg.test_gate:
                    log.append(LogEntry(
                        t_d=t, severity="warning",
                        message="Bad change CAUGHT IN TEST — the gate held; production never saw it",
                    ))
                    backlog_h += 2.0
                elif staged:
                    ro_nodes = sites * nodes_per
                    ro_start = t
                    ro_path, planned_d = rollout_path(scenario, ro_nodes)
                    delay = cfg.rollout.detection_delay_d
                    if cfg.rollout.stop_on_symptom:
                        tau = ro.time_at_exposure(ro_path, ro.median_exposure(risk), ro_nodes)
                        ro_stop = tau + delay
                        ro_hit = ro._n_at(ro_path, ro_stop, ro_nodes)
                        blast_expected = ro.blast_radius_path(ro_path, risk, ro_nodes, delay)
                    else:
                        ro_stop = ro.path_duration(ro_path)
                        ro_hit = float(ro_nodes)
                        blast_expected = float(ro_nodes)
                    blast_nodes = ro_hit
                    ro_charged = False
                    ro_logged = set()
                    log.append(LogEntry(
                        t_d=t, severity="info",
                        message=(
                            f"Release going out {cfg.rollout.mode.replace('-', ' ')}: "
                            + (
                                (f"{ro_nodes / planned_d:.0f} nodes a day"
                                 if planned_d > 0 else "every node at once")
                                if ro_path[1][1] >= ro_nodes else
                                f"{ro_path[1][1]:.0f} of {ro_nodes} nodes first"
                            )
                            + f", {planned_d:.2f} days to reach all of them "
                            "(this release carries a bad change)"
                        ),
                    ))
                else:
                    outage_owed += C("bad_change_outage_minutes")
                    backlog_h += 8.0
                    log.append(LogEntry(
                        t_d=t, severity="critical",
                        message="Bad change reached production — outage while it was rolled back",
                    ))
            elif ev.action == "wan-outage" and ev.value is not None:
                wan_down_until = t + int(ev.value)
                log.append(LogEntry(
                    t_d=t, severity="warning",
                    message=f"WAN down for {ev.value:g} days — sites running autonomously",
                ))
            elif ev.action == "demand-spike" and ev.value is not None:
                spike_mult = ev.value
                demand_spike_until = t + 30
                log.append(LogEntry(t_d=t, severity="info",
                                    message=f"Demand spike ×{ev.value:g} for 30 days"))

        # --- Staged rollout of a bad release (DCI-083) ----------------------
        ro_on: float | None = None
        ro_exp: float | None = None
        ro_post: float | None = None
        if ro_start >= 0:
            el = min(float(t - ro_start), ro_stop)
            ro_on = ro._n_at(ro_path, el, ro_nodes) if el < ro_stop else ro_hit
            ro_exp = ro.path_exposure(ro_path, el) + (
                max(0.0, el - ro.path_duration(ro_path)) * ro_nodes
            )
            ro_post = 100.0 * ro.posterior_bad(ro_exp, risk)
            # Each widening of the plan, logged on its day with the evidence.
            for i, ((t0, n0), (t1, n1)) in enumerate(zip(ro_path, ro_path[1:])):
                if n1 > n0 and t0 < ro_stop and t0 <= el and i not in ro_logged and t0 > 0:
                    ro_logged.add(i)
                    e0 = ro.path_exposure(ro_path, t0)
                    log.append(LogEntry(
                        t_d=t, severity="info",
                        message=(
                            f"Rollout widened past {n0:.0f} nodes after "
                            f"{e0:.1f} node-days quiet — P(bad) now "
                            f"{100.0 * ro.posterior_bad(e0, risk):.2f}%"
                        ),
                    ))
            if not ro_charged and t - ro_start >= ro_stop:
                ro_charged = True
                outage_owed += C("bad_change_outage_minutes") * ro_hit / max(ro_nodes, 1)
                backlog_h += 8.0
                log.append(LogEntry(
                    t_d=t, severity="critical",
                    message=(
                        f"First symptom — rollout stopped and rolled back: "
                        f"{ro_hit:.1f} of {ro_nodes} nodes ran the bad release "
                        f"(expected {blast_expected:.1f})"
                        if cfg.rollout.stop_on_symptom else
                        f"Bad release reached all {ro_nodes} nodes — no stop rule"
                    ),
                ))

        # --- Growth & demand ----------------------------------------------
        grown = vms_demand * wl.growth_pct_month / 100.0 / 30.0
        vms_demand += grown
        if private:
            deploy_acc += grown
            n_new = int(deploy_acc)
            if n_new > 0:
                deploy_acc -= n_new
                per_deploy = (
                    C("catalog_deploy_h") if cfg.catalog
                    else C("artisanal_deploy_h")
                )
                backlog_h += n_new * per_deploy
                deploy_hours_cum += n_new * per_deploy
                deploys_cum += n_new
                deploys_month += n_new
            if t > 0 and t % 30 == 0 and deploys_month > 0:
                per_deploy = (
                    C("catalog_deploy_h") if cfg.catalog
                    else C("artisanal_deploy_h")
                )
                log.append(LogEntry(
                    t_d=t, severity="info",
                    message=(
                        f"{deploys_month} workloads deployed in the last 30 days "
                        f"({'from the catalog' if cfg.catalog else 'built by hand'}) — "
                        f"{deploys_month * per_deploy:g} admin-hours"
                    ),
                ))
                deploys_month = 0
        mult = demand_multiplier(cfg.demand_curve, t) if p == "apex" else 1.0
        if t <= demand_spike_until:
            mult *= spike_mult
        demand_now = vms_demand * mult

        # --- Deterministic MTBF faults ------------------------------------
        nodes_total = sites * nodes_per
        node_day_acc += nodes_total * DT_D
        while node_day_acc >= C("fault_node_days"):
            node_day_acc -= C("fault_node_days")
            faults += 1
            new_faults += 1
            log.append(LogEntry(t_d=t, severity="warning",
                                message="Node fault (wear schedule)"))

        # A faulted node stays out until repaired. A single-node edge site
        # is back when the truck leaves (the truck-roll day); everything
        # else waits the repair window for parts and a replacement.
        repair_d = 1 if (edge and not cfg.two_node_ha) else int(C("repair_days"))
        struck: dict[int, int] = {}    # site -> faults that landed there today
        for _ in range(new_faults):
            site = next_site % max(sites, 1)
            next_site = site + 1
            repairs_due += [(site, t + repair_d)]
            struck[site] = struck.get(site, 0) + 1
        nodes_down = min(len(repairs_due), nodes_total)
        down_at: dict[int, int] = {}   # site -> nodes out there
        for site, _ in repairs_due:
            down_at[site] = min(down_at.get(site, 0) + 1, nodes_per)

        # --- HA math: does each struck site absorb what's down there? ------
        nodes_healthy = nodes_total - nodes_down
        capacity = nodes_healthy * wl.vm_size_capacity
        site_demand = demand_now / max(sites, 1)
        tolerated = cfg.ftt if p == "vxrail" else 1
        # Downtime is paid once, on the day a fault lands, by the struck
        # site; the fleet's figure is that site's minutes over all sites.
        if edge and not cfg.two_node_ha:
            if new_faults > 0:
                outage_owed += C("edge_truck_outage_minutes") / max(sites, 1) \
                    * new_faults
        else:
            for site, landed in struck.items():
                down = down_at[site]
                if nodes_per - down >= 1 and down <= tolerated \
                        and (nodes_per - down) * wl.vm_size_capacity >= site_demand:
                    outage_owed += C("ha_failover_minutes") * landed / max(sites, 1)
                else:
                    outage_owed += C("no_headroom_outage_minutes") / max(sites, 1)
        # Exposure: served but unprotected, site by site. vSAN re-protects a
        # lost node's data onto a spare host the day it fails, if one exists:
        # FTT=n places 2n+1 components on distinct hosts, so re-protection
        # needs 2n+1 hosts still standing at that site. Without that rebuild
        # target the window stays open until the repair lands (the 3-node
        # trap).
        exposed_sites = 0
        rebuild_target = True          # every exposed site has one
        for site, down in down_at.items():
            if p == "vxrail":
                target = nodes_per - down >= 2 * tolerated + 1
                exposed = site in struck or not target
            else:
                target = nodes_per - down >= 1 + tolerated
                exposed = not target
            if exposed:
                exposed_sites += 1
                rebuild_target = rebuild_target and target
        exposure = exposed_sites > 0

        # The exposure window, on the record: when it opened, what closed
        # it, and how many days it stood.
        if exposure:
            exposure_days += 1 if sites == 1 else exposed_sites / sites
            if exposure_open_day < 0:
                exposure_open_day = t
                log.append(LogEntry(
                    t_d=t, severity="warning",
                    message=(
                        "Exposure opened — copies rebuilding onto a spare node"
                        if rebuild_target else
                        "Exposure opened — no spare node to rebuild copies on; "
                        "it stays open until the repair"
                    ) + (f" ({exposed_sites} of {sites} sites)" if sites > 1 else ""),
                ))
        elif exposure_open_day >= 0:
            stood = t - exposure_open_day
            days = f"{stood} day" + ("" if stood == 1 else "s")
            log.append(LogEntry(
                t_d=t, severity="info",
                message=(
                    f"Node repaired — exposure closed after {days}"
                    if repaired_today > 0 else
                    f"Copies rebuilt on a spare node — exposure closed after {days}"
                ),
            ))
            exposure_open_day = -1

        # Remediation consumes hours (once per fault); remote sites may
        # need a truck.
        if new_faults > 0:
            per_fault = C("remediate_auto_h") if automated else C("remediate_manual_h")
            if edge and not automated:
                per_fault += C("truck_roll_h")
            # One truck a fault: a site with no second node always needs one,
            # a two-node site only when nobody can fix it remotely.
            if edge and (not cfg.two_node_ha or not automated):
                truck_rolls += new_faults
            backlog_h += per_fault * new_faults

        # --- Monthly update wave ------------------------------------------
        if t > 0 and t % int(C("update_days")) == 0:
            per_node = C("patch_node_auto_h") if automated else C("patch_node_manual_h")
            backlog_h += nodes_total * per_node * stack_factor
            version_current = 0.0
            updating_until = max(updating_until, t + (2 if automated else 14))
            log.append(LogEntry(
                t_d=t, severity="info",
                message=(
                    f"Update released — {nodes_total * per_node * stack_factor:.0f} h "
                    "of patching queued"
                    + (f" across {cfg.stacks} stacks" if private and cfg.stacks > 1 else "")
                ),
            ))

        # --- Drift ---------------------------------------------------------
        wan_down = t <= wan_down_until
        if not automated or wan_down:
            drift += nodes_total * C("drift_per_node_day") * DT_D
        elif drift > 0:
            reconciled = min(drift, nodes_total * 0.2)
            drift -= reconciled
            if drift < 0.5:
                drift = 0.0

        # --- Spend the day's admin hours -----------------------------------
        available = C("admin_capacity_h_day")
        spend = min(backlog_h, available)
        backlog_h -= spend
        hours_today += spend
        # Patch progress: version currency recovers as its hours are worked.
        per_node = C("patch_node_auto_h") if automated else C("patch_node_manual_h")
        fleet_patch_hours = nodes_total * per_node * stack_factor
        if version_current < 1.0 and fleet_patch_hours > 0:
            version_current = min(1.0, version_current + spend / fleet_patch_hours)
        # Manual drift-fixing eats hours too (automated reconciles free).
        if not automated and drift > 0 and available - spend > 0:
            fix = min(drift, (available - spend) / C("drift_fix_h"))
            drift -= fix
            hours_today += fix * C("drift_fix_h")

        hours_cum += hours_today
        hours_window.append(hours_today)
        if len(hours_window) > 30:
            hours_window.pop(0)

        # --- Serve demand --------------------------------------------------
        # A site's spare slots serve only that site's VMs: across several
        # sites, what a short site cannot host is lost, not moved.
        installed = nodes_total * wl.vm_size_capacity
        if sites == 1:
            vms_running = min(demand_now, capacity)
        else:
            vms_running = min(demand_now, installed) - sum(
                max(0.0, min(site_demand, nodes_per * wl.vm_size_capacity)
                    - (nodes_per - down) * wl.vm_size_capacity)
                for down in down_at.values()
            )
        # Weekly capacity outage. At one site: demand above the healthy
        # nodes. Across sites: demand above what is installed (every site is
        # then short); a fault's shortfall was already charged on its day.
        if demand_now > (capacity if sites == 1 else installed) and t % 7 == 0:
            log.append(LogEntry(
                t_d=t, severity="critical",
                message="Capacity outage — demand above installed capacity",
            ))
            outage_owed += 120.0
        headroom = 100.0 * (capacity - demand_now) / capacity if capacity else 0.0

        # --- APEX economics -------------------------------------------------
        base = cfg.committed_vms
        buffer_cap = base * (1.0 + cfg.buffer_pct / 100.0)
        served_asvc = min(demand_now, buffer_cap)
        overage = max(0.0, served_asvc - base)
        bill_day = (
            base * C("asvc_base_per_vm_month")
            + overage * C("asvc_overage_per_vm_month")
        ) / 30.0
        bill_cum += bill_day
        # Ownership must buy the demand curve's peak, idle or not.
        peak_factor = {
            "steady": 1.0,
            "seasonal": 1.0 + C("seasonal_amplitude"),
            "spiky": C("spiky_amplitude"),
        }[cfg.demand_curve]
        capex_capacity = base * peak_factor
        capex_day = capex_capacity * C("capex_per_vm_month") / 30.0
        asvc_cost_acc += bill_day
        capex_cost_acc += capex_day
        vm_hours_acc += served_asvc * 24.0
        util = 100.0 * served_asvc / base if base else 0.0
        if p == "apex" and demand_now > buffer_cap:
            outage_owed += 60.0
            if t % 7 == 0:
                log.append(LogEntry(
                    t_d=t, severity="critical",
                    message="Demand above base+buffer — capacity outage (the too-small buffer)",
                ))

        # A day holds one day of downtime: what an event costs beyond that is
        # charged on the days that follow (IMP-1007).
        outage_today = min(outage_owed, DAY_MIN)
        outage_min += outage_today
        outage_owed -= outage_today
        # outage_min is already per average site, so the denominator is one
        # site's minutes.
        total_min = (t + 1) * 24 * 60
        availability = 100.0 * (1.0 - outage_min / total_min)

        outage_digits = 1 if sites == 1 else 3
        month_rate = sum(hours_window) / len(hours_window) * 30.0

        region_load = {
            "controlplane": round(100.0 if automated else 20.0, 1),
            "sites": round(min(100.0, 100.0 * sites / max(cfg.sites, 1) - 0.0), 1),
            "nodes": round(100.0 * (nodes_total - nodes_down) / max(nodes_total, 1), 1),
            "workloads": round(min(100.0, 100.0 * vms_running / max(capacity, 1)), 1),
            "ops": round(min(100.0, month_rate / 5.0), 1),
            "economics": round(min(100.0, util), 1),
            "pipeline": round(100.0 if (p == "automationstudio" and cfg.test_gate) else 0.0, 1),
            "catalog": round(100.0 if cfg.catalog else 0.0, 1),
            "wan": round(0.0 if wan_down else 100.0, 1),
        }

        trace.append(SimState(
            t_d=t,
            admin_hours_today=round(hours_today, 2),
            admin_hours_cum=round(hours_cum, 1),
            admin_hours_per_month=round(month_rate, 1),
            sites_deployed=sites,
            nodes_total=nodes_total,
            nodes_healthy=nodes_total - nodes_down,
            vms_running=int(vms_running),
            vms_demand=int(demand_now),
            capacity_vms=int(capacity),
            headroom_pct=round(headroom, 1),
            exposure=exposure,
            exposure_days_cum=round(exposure_days, 3),
            exposed_sites=exposed_sites if sites > 1 else None,
            workloads_deployed=deploys_cum,
            deploy_hours_cum=round(deploy_hours_cum, 2),
            version_current_pct=round(100.0 * version_current, 1),
            drift_count=int(drift),
            outage_minutes_cum=round(outage_min, outage_digits),
            availability_pct=round(availability, 4),
            truck_rolls=truck_rolls,
            faults_cum=faults,
            updating=t <= updating_until,
            monthly_bill=round(bill_day * 30.0, 0),
            commitment_utilization_pct=round(util, 1),
            cost_per_vm_hour_asvc=round(
                asvc_cost_acc / vm_hours_acc, 4
            ) if vm_hours_acc else 0.0,
            cost_per_vm_hour_capex=round(
                capex_cost_acc / vm_hours_acc, 4
            ) if vm_hours_acc else 0.0,
            region_load=region_load,
            rollout_nodes_on_release=None if ro_on is None else round(ro_on, 1),
            rollout_exposure_node_days=None if ro_exp is None else round(ro_exp, 2),
            rollout_posterior_bad_pct=None if ro_post is None else round(ro_post, 3),
        ))

    last = trace[-1]
    summary = Summary(
        admin_hours_total=round(hours_cum, 1),
        availability_pct=last.availability_pct,
        outage_minutes=round(outage_min, 1 if sites == 1 else 3),
        truck_rolls=truck_rolls,
        faults=faults,
        exposure_days=round(exposure_days, 3),
        workloads_deployed=deploys_cum,
        deploy_hours=round(deploy_hours_cum, 2),
        final_version_current_pct=last.version_current_pct,
        total_bill=round(bill_cum, 0),
        mean_cost_per_vm_hour_asvc=last.cost_per_vm_hour_asvc,
        mean_cost_per_vm_hour_capex=last.cost_per_vm_hour_capex,
        blast_radius_nodes=None if blast_nodes is None else round(blast_nodes, 1),
        blast_radius_expected=None if blast_expected is None else round(blast_expected, 1),
    )
    return trace, log, summary
