"""The day placed by server (DCI-103). Pure, like the engine: no FastAPI, no
IO, no clock.

The day as served (``engine.simulate``) places every gang on the first free
GPUs of a flat row of 32, and every 8-GPU gang it runs lands across two
servers. This module serves the same scheduler with placement as a choice:

* ``flat``: the day as served, byte for byte the same counts and slots, with
  the servers each workload is in and what a split costs it;
* ``node``: best fit over servers (``engine.node_slots``), with optional
  consolidation (``engine.consolidation_plan``).

Two days: ``day`` (the twin's own, on which placement by server gives every
gang a whole server with the same ledger), and ``the-split-gang``, a day
built so that small jobs finish on two servers and leave 10 GPUs idle with
no server empty when NLP's 8-GPU gang arrives.

What a split costs is ``spec_topology.md`` section 1. A ring all-reduce over
``p`` GPUs moves ``2 (p - 1) / p`` of the gradient per GPU (nccl-tests'
PERFORMANCE.md) at the speed of its slowest link. Across servers, the twin
takes the hierarchical form (reduce-scatter inside each server, all-reduce
the shards across servers with every NIC in parallel, all-gather inside each
server); a flat ring is slower still. A step whose non-overlapped exchange is
a share ``f`` of its time on one server takes ``sigma = 1 + f (r - 1)``
times as long split. ``f`` is illustrative per workload, and the trace does
not apply ``sigma`` to progress: it reports what the split would cost
(``straddleCostGpuMinutes``) beside unchanged ledgers.
"""

from __future__ import annotations

from .checkpoint_day import _n
from .engine import (
    _DEMAND,
    CATEGORY_PRIORITY,
    GPUS_PER_NODE,
    NON_PREEMPTIBLE_FROM,
    POLICIES,
    POOL_GPUS,
    POOL_INFO,
    TICKS,
    _copy,
    _free_slots,
    _pending,
    build_trace,
    clock,
    gpus_stranded_for_gangs,
    guarantees_violated,
    guarantees_violated_node,
    idle_while_jobs_wait,
    idle_while_jobs_wait_node,
    node_of,
    nodes_of,
    run,
)
from .leveling import L
from .models import (
    CheckpointEstimate,
    ConsolidationDecision,
    ConsolidationRow,
    FailureScheduleState,
    FragmentationRow,
    GangCrossover,
    JobInfo,
    PoolInfo,
    TopologyModel,
    TopologyScheduleState,
)
from .topology_tables import CONSOLIDATION, CTMC, FRAGMENTATION, SIM_HOURS

# --- the constants -----------------------------------------------------------

#: NVLink per GPU, each way, in GB/s: 900 GB/s total on H100/H200 as the
#: repo's XE9680 twin states it (``DellPowerEdgeXE9680/backend/app/anatomy.py``).
NVLINK_GB_PER_S = 450.0
#: Scale-out per GPU, each way: one 400 Gb/s NIC per GPU in the XE9680 twin.
SCALE_OUT_GB_PER_S = 400 / 8
LINK_RATIO = NVLINK_GB_PER_S / SCALE_OUT_GB_PER_S

#: Minutes a moved workload spends restarting before it works again. An
#: estimate chosen for this twin; no source was read for it.
RESTART_MINUTES = 5

#: Share of a training step that is non-overlapped gradient exchange when
#: the workload has one server. Illustrative, per workload: it is a property
#: of the model and batch, and the twin has no measurement for any of them.
COMM_FRACTION = {
    "r-sim": 0.10,
    "v-train": 0.15,
    "v-sweep": 0.05,
    "r-policy": 0.10,
    "r-explore": 0.05,
    "n-finetune": 0.20,
    "n-eval": 0.05,
}

SCENARIOS = ("day", "the-split-gang")

#: The split-gang day. Illustrative, like the twin's own: the same three
#: projects and quotas, and workloads chosen so that two small ones finish
#: on two different servers before an 8-GPU gang arrives in quota.
SPLIT_GANG_DEMAND = (
    ("v-serve", "Vision inference service", "vision", "deploy", 4, 60, None, None),
    ("n-notebooks", "NLP notebooks", "nlp", "build", 2, 60, None, None),
    ("r-sim", "Robotics simulation training", "robotics", "train", 4, 60, 300, 60),
    ("r-explore", "Robotics exploration run", "robotics", "train", 2, 60, 660, 60),
    ("v-train", "Vision distributed training", "vision", "train", 8, 120, 540, 60),
    ("r-policy", "Robotics policy training", "robotics", "train", 4, 180, 600, 60),
    ("n-eval", "NLP evaluation run", "nlp", "train", 2, 240, 420, 60),
    ("n-finetune", "NLP fine-tuning", "nlp", "train", 8, 430, 900, 60),
)
SPLIT_GANG_TICKS = (0, 60, 120, 180, 240, 360, 430, 660, 780)


def _demand(scenario: str) -> tuple:
    return _DEMAND if scenario == "day" else SPLIT_GANG_DEMAND


def _ticks(scenario: str) -> tuple:
    return TICKS if scenario == "day" else SPLIT_GANG_TICKS


# --- what a split costs --------------------------------------------------------


def allreduce_ratio(per_node: list[int], link_ratio: float = LINK_RATIO,
                    algorithm: str = "hierarchical") -> float:
    """Time of the all-reduce's bandwidth term where the gang is placed,
    over its time on one server, for GPU counts ``per_node`` per server.

    One server, ``p`` GPUs: ``2 (p - 1) / p * M / B_n``. Across ``k``
    servers, a flat ring runs at its slowest hop, ``B_x``: ratio ``B_n/B_x``.
    Hierarchical: ``2 (a - 1) / a * M / B_n`` inside the largest server, then
    ``2 (k - 1) / k * (M / a_min) / B_x`` across, each server's NICs in
    parallel on its shard (the smallest server carries the largest shard)."""
    p = sum(per_node)
    if p <= 1:
        return 1.0
    k = len(per_node)
    whole = 2 * (p - 1) / p
    if k == 1:
        return 1.0
    if algorithm == "flat":
        return link_ratio
    a_max, a_min = max(per_node), min(per_node)
    inside = 2 * (a_max - 1) / a_max
    across = 2 * (k - 1) / k * link_ratio / a_min
    return (inside + across) / whole


def step_slowdown(comm_fraction: float, ratio: float) -> float:
    """sigma = 1 + f (r - 1)."""
    return 1 + comm_fraction * (ratio - 1)


def _per_node(slots: list[int]) -> list[int]:
    counts: dict[int, int] = {}
    for s in slots:
        counts[node_of(s)] = counts.get(node_of(s), 0) + 1
    return [counts[n] for n in sorted(counts)]


def sigma_for(job: dict, algorithm: str = "hierarchical") -> float | None:
    f = COMM_FRACTION.get(job["id"])
    if f is None or not job["slots"] or job["work"] is None:
        return None
    return step_slowdown(f, allreduce_ratio(_per_node(job["slots"]), algorithm=algorithm))


# --- the runs ------------------------------------------------------------------


def runs_for(scenario: str, placement: str, consolidate: bool) -> dict[str, list[dict]]:
    cons = dict(restart_minutes=RESTART_MINUTES) if consolidate and placement == "node" else None
    if scenario == "day" and placement == "flat":
        return {p: run(p) for p in POLICIES}
    return {
        p: run(
            p, placement=placement, consolidation=cons,
            demand=_demand(scenario), ticks=_ticks(scenario),
        )
        for p in POLICIES
    }


def _idle_wait(jobs: list[dict], placement: str) -> int:
    if placement == "node":
        return idle_while_jobs_wait_node(jobs)
    return idle_while_jobs_wait(len(_free_slots(jobs)), [j["gpus"] for j in _pending(jobs)])


def _violated(jobs: list[dict], placement: str) -> int:
    return guarantees_violated_node(jobs) if placement == "node" else guarantees_violated(jobs)


def _straddling(jobs: list[dict]) -> int:
    return sum(
        1 for j in jobs
        if j["status"] in ("running", "terminating") and len(nodes_of(j["slots"])) > 1
    )


def _moved_lost(jobs: list[dict]) -> int:
    return sum(j.get("moved_lost", 0) for j in jobs)


def straddle_costs(snaps: list[dict]) -> list[int]:
    """Cumulative estimate per step: over each interval, every running
    training workload that straddles servers would have spent ``gpus x dt x
    (1 - 1/sigma)`` of its GPU-minutes waiting on the network."""
    out, total = [], 0.0
    for i, snap in enumerate(snaps):
        if i:
            dt = snap["now"] - snaps[i - 1]["now"]
            for j in snaps[i - 1]["jobs"]:
                if j["status"] == "running" and len(nodes_of(j["slots"])) > 1:
                    sigma = sigma_for(j)
                    if sigma:
                        total += j["gpus"] * dt * (1 - 1 / sigma)
        out.append(round(total))
    return out


def _pool(scenario: str) -> PoolInfo:
    if scenario == "day":
        return POOL_INFO
    return POOL_INFO.model_copy(update=dict(
        name="The split-gang day: one node pool, three projects",
        jobs=[
            JobInfo(
                id=i, name=n, project=p, category=c, gpus=g,
                priority=CATEGORY_PRIORITY[c],
                preemptible=CATEGORY_PRIORITY[c] < NON_PREEMPTIBLE_FROM,
                submit_clock=clock(t), work_minutes=w, checkpoint_interval_minutes=k,
            )
            for i, n, p, c, g, t, w, k in SPLIT_GANG_DEMAND
        ],
    ))


def pool_for(scenario: str) -> PoolInfo:
    return _pool(scenario)


def simulate_topology(
    scenario: str = "day", placement: str = "node", consolidate: bool = True,
) -> list[TopologyScheduleState]:
    """The day (or the split-gang day) under one placement. Pure and
    deterministic."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown topology scenario {scenario!r}")
    runs = runs_for(scenario, placement, consolidate)
    copy = _copy() if scenario == "day" else _split_copy(runs, placement, consolidate)
    base = build_trace(runs, copy, FailureScheduleState)
    costs = straddle_costs(runs["reclaim"])
    others = [p for p in POLICIES if p != "reclaim"]
    trace: list[TopologyScheduleState] = []
    for i, state in enumerate(base):
        snap = runs["reclaim"][i]
        jobs = snap["jobs"]
        data = state.model_dump()
        data["gpus"] = [{**g, "node": node_of(g["index"])} for g in data["gpus"]]
        data["jobs"] = [
            {
                **row,
                "nodes": nodes_of(j["slots"]),
                "straddles": len(nodes_of(j["slots"])) > 1,
                "comm_fraction": COMM_FRACTION.get(j["id"]),
                "step_slowdown": (
                    round(sigma_for(j), 4) if sigma_for(j) is not None else None
                ),
                "moves": j.get("moves", 0),
                "consolidation_lost_gpu_minutes": j.get("moved_lost", 0),
            }
            for row, j in zip(data["jobs"], jobs)
        ]
        data["counterfactuals"] = [
            {
                **row,
                "gpus_idle_while_jobs_wait": _idle_wait(runs[p][i]["jobs"], placement),
                "guarantees_violated": _violated(runs[p][i]["jobs"], placement),
                "gangs_straddling": _straddling(runs[p][i]["jobs"]),
                "gpus_stranded_for_gangs": gpus_stranded_for_gangs(runs[p][i]["jobs"])
                if placement == "node" else 0,
                "consolidation_lost_gpu_minutes": _moved_lost(runs[p][i]["jobs"]),
            }
            for row, p in zip(data["counterfactuals"], others)
        ]
        data["gpus_idle_while_jobs_wait"] = _idle_wait(jobs, placement)
        data["guarantees_violated"] = _violated(jobs, placement)
        trace.append(TopologyScheduleState(
            **data,
            placement=placement,
            gangs_straddling=_straddling(jobs),
            gpus_stranded_for_gangs=(
                gpus_stranded_for_gangs(jobs) if placement == "node" else 0
            ),
            consolidation_lost_gpu_minutes=_moved_lost(jobs),
            straddle_cost_gpu_minutes=costs[i],
            consolidations=[
                ConsolidationDecision(
                    gang=c["gang"], node=c["node"], movers=c["movers"],
                    cost_gpu_minutes=c["cost"], benefit_gpu_minutes=c["benefit"],
                    moved=c["move"],
                )
                for c in snap.get("consolidations", [])
            ],
            placement_note=_note(jobs, placement),
        ))
    return trace


def _note(jobs: list[dict], placement: str) -> str:
    """One generated sentence per step: where each multi-GPU workload is."""
    holding = [j for j in jobs if j["status"] in ("running", "terminating") and j["slots"]]
    if not holding:
        return "Nothing holds a GPU."
    split = [j for j in holding if len(nodes_of(j["slots"])) > 1]
    rule = "by server, best fit" if placement == "node" else "on the first free GPUs"
    if not split:
        return f"Placed {rule}: no workload spans two servers."
    parts = []
    for j in split:
        sigma = sigma_for(j)
        nodes = " and ".join(str(n) for n in nodes_of(j["slots"]))
        cost = f", each step about x{sigma:.2f}" if sigma else ""
        parts.append(f"{j['id']} spans servers {nodes}{cost}")
    return f"Placed {rule}: " + "; ".join(parts) + "."


# --- the model beside the trace ------------------------------------------------


def gang_crossovers(scenario: str = "day") -> list[GangCrossover]:
    rows = []
    for i, _n2, _p, _c, g, _t, w, _k in _demand(scenario):
        if g < GPUS_PER_NODE or w is None:
            continue
        f = COMM_FRACTION[i]
        halves = [g // 2, g - g // 2]
        sh = step_slowdown(f, allreduce_ratio(halves))
        sf = step_slowdown(f, allreduce_ratio(halves, algorithm="flat"))
        rows.append(GangCrossover(
            job_id=i, gpus=g, work_minutes=w, comm_fraction=f,
            sigma_hierarchical=round(sh, 4), sigma_flat_ring=round(sf, 4),
            wait_worth_hierarchical_minutes=round(w * (sh - 1), 1),
            wait_worth_flat_ring_minutes=round(w * (sf - 1), 1),
        ))
    return rows


def topology_model(
    scenario: str = "day", placement: str = "node", consolidate: bool = True,
) -> TopologyModel:
    return TopologyModel(
        scenario=scenario,
        placement=placement,
        consolidate=consolidate and placement == "node",
        nvlink_gb_per_s=NVLINK_GB_PER_S,
        scale_out_gb_per_s=SCALE_OUT_GB_PER_S,
        link_ratio=LINK_RATIO,
        ratio_flat_ring_two_servers=round(allreduce_ratio([4, 4], algorithm="flat"), 4),
        ratio_hierarchical_two_servers=round(allreduce_ratio([4, 4]), 4),
        restart_minutes=RESTART_MINUTES,
        gangs=gang_crossovers(scenario),
        estimates=[
            CheckpointEstimate(
                id="link-ratio", symbol="B_n/B_x", name="NVLink over scale-out, per GPU",
                value=LINK_RATIO, unit="x",
                basis=(
                    "From the repo's XE9680 twin: NVLink at 900 GB/s per GPU "
                    "(450 each way) and one 400 Gb/s NIC per GPU (50 GB/s each "
                    "way). Other servers have other ratios."
                ),
            ),
            CheckpointEstimate(
                id="comm-fraction", symbol="f",
                name="Share of a step spent exchanging gradients on one server",
                value=COMM_FRACTION["v-train"], unit="",
                basis=(
                    "Illustrative, set per workload from 0.05 to 0.20 (the value "
                    "shown is Vision's training job). It depends on the model "
                    "and the batch and nothing was measured for it."
                ),
            ),
            CheckpointEstimate(
                id="restart", symbol="R", name="Restart after a move",
                value=RESTART_MINUTES, unit="min",
                basis="Estimate chosen for this twin; no source was read for it.",
            ),
        ],
        fragmentation=[
            FragmentationRow(
                load=r["load"], placement=r["rule"], wait_gang_minutes=round(r["wait8"], 1),
                wait_smaller_minutes=round(r["wait_small"], 1),
                stranded_share=r["stranded"], straddling_share=r["straddle"],
            )
            for r in FRAGMENTATION
        ],
        consolidation=[
            ConsolidationRow(
                label=r["label"], wait_gang_minutes=round(r["wait8"], 1),
                wait_smaller_minutes=round(r["wait_small"], 1),
                lost_share_of_busy=r["lost_share"], moves_per_day=round(r["moves_per_day"], 1),
            )
            for r in CONSOLIDATION
        ],
        simulated_hours=SIM_HOURS,
        ctmc_exact=CTMC["exact"],
        ctmc_simulated=CTMC["simulated"],
        caveats=[
            (
                "Placement by server here is best fit, the twin's rule. KAI "
                "Scheduler documents bin-packing and spread strategies, "
                "topology-aware scheduling and consolidation, each with its "
                "own algorithm; this is a mental model of them, not a copy."
            ),
            (
                "The trace credits a split workload with full progress. The "
                "slowdown is reported beside it as an estimate, because the "
                "share of a step spent on gradient exchange was not measured "
                "for any workload."
            ),
            (
                "The steady-state tables come from a seeded simulation of an "
                "invented job mix (exponential work, Poisson arrivals). They "
                "show how the placement rules compare, not what any real "
                "cluster sees."
            ),
        ],
    )


# --- the split-gang day's words ------------------------------------------------


def _split_copy(runs: dict[str, list[dict]], placement: str, consolidate: bool) -> list[tuple[str, str, str]]:
    """(phase, label, description) per tick for the split-gang day. Every
    number is read from this run, so the words hold under each placement;
    tests/test_topology.py checks them against the trace."""
    snaps = runs["reclaim"]
    by_server = placement == "node"
    rule = "best fit by server" if by_server else "the first free GPUs"

    def job(i: int, job_id: str) -> dict:
        return next(j for j in snaps[i]["jobs"] if j["id"] == job_id)

    def where(i: int, job_id: str) -> str:
        nodes = nodes_of(job(i, job_id)["slots"])
        if not nodes:
            return "no server"
        if len(nodes) == 1:
            return f"server {nodes[0]}"
        return "servers " + ", ".join(str(n) for n in nodes[:-1]) + f" and {nodes[-1]}"

    def idle(i: int) -> int:
        return len(_free_slots(snaps[i]["jobs"]))

    def free_by_server(i: int) -> str:
        counts: dict[int, int] = {}
        for s in _free_slots(snaps[i]["jobs"]):
            counts[node_of(s)] = counts.get(node_of(s), 0) + 1
        return ", ".join(f"{c} on server {n}" for n, c in sorted(counts.items())) or "none"

    gang6 = job(6, "n-finetune")
    started = gang6["status"] == "running"
    stranded6 = gpus_stranded_for_gangs(snaps[6]["jobs"]) if by_server else 0
    moves = snaps[6].get("consolidations", [])
    moved = [m for m in moves if m["move"]]
    gang7 = job(7, "n-finetune")
    end = snaps[8]
    useful = sum(j["gpus"] * j["progress"] for j in end["jobs"])
    lost = sum(j["lost"] for j in end["jobs"])
    wait = end["ledger"]["owner_wait"]
    straddle = straddle_costs(snaps)[-1]

    if started and moved:
        m = moved[0]
        arrive_std = (
            f"At 14:10 NLP submits an 8-GPU fine-tuning gang inside its quota "
            f"(4 + 8 = 12). {idle(5)} GPUs are idle ({free_by_server(5)}), and "
            f"no server is empty. Under best fit by server the gang needs a "
            f"whole server, so the scheduler prices a consolidation: empty "
            f"server {m['node']} by moving {', '.join(m['movers'])}. The moved "
            f"work loses what it did since its last checkpoint plus a "
            f"{RESTART_MINUTES}-minute restart, {m['cost']} GPU-minutes; the "
            f"gang would otherwise wait up to the longest remaining work on "
            f"that server, worth {_n(m['benefit'])} GPU-minutes. It moves, and "
            f"the gang starts on server {nodes_of(gang6['slots'])[0]} at once."
        )
        arrive_nov = (
            f"At ten past two NLP asks for 8 GPUs that must work as one "
            f"team, and it is inside NLP's share. Ten GPUs are free, but they "
            f"are scattered: some on one server, some on another. The "
            f"scheduler is placing teams on whole servers, so 8 scattered "
            f"GPUs are no use. It frees a whole server by moving one small "
            f"job, {', '.join(m['movers'])}, to free GPUs elsewhere. Moving it "
            f"costs a little: the job loses the work since it last saved and "
            f"a few minutes to restart, {m['cost']} GPU-minutes in all. "
            f"Waiting would have cost far more. NLP's team starts at once on "
            f"one server."
        )
        arrive_exp = (
            f"14:10: gang in quota, {idle(5)} idle, no empty server. "
            f"Consolidate server {m['node']}: cost {m['cost']} < benefit "
            f"{_n(m['benefit'])} GPU-min. Gang starts."
        )
    elif started:
        arrive_std = (
            f"At 14:10 NLP submits an 8-GPU fine-tuning gang inside its quota "
            f"(4 + 8 = 12). {idle(5)} GPUs are idle ({free_by_server(5)}). The "
            f"scheduler places on {rule}, so the gang starts at once on "
            f"{where(6, 'n-finetune')}: its gradient exchange crosses the "
            f"network between servers, and on the twin's estimate each step "
            f"takes x{sigma_for(gang6):.2f} as long as on one server."
        )
        arrive_nov = (
            f"At ten past two NLP asks for 8 GPUs that must work as one "
            f"team, inside NLP's share. Ten GPUs are free, scattered over "
            f"several servers. This scheduler counts GPUs and does not look "
            f"at which server they are in, so it starts the team at once on "
            f"{where(6, 'n-finetune')}. Nobody waits, but the team's members "
            f"now talk to each other over the network between servers, which "
            f"is far slower than the links inside one server."
        )
        arrive_exp = (
            f"14:10: gang starts split on {where(6, 'n-finetune')}; "
            f"sigma x{sigma_for(gang6):.2f} (estimate)."
        )
    else:
        arrive_std = (
            f"At 14:10 NLP submits an 8-GPU fine-tuning gang inside its quota "
            f"(4 + 8 = 12). {idle(6)} GPUs are idle ({free_by_server(6)}) and "
            f"no server is empty. Under best fit by server the gang needs a "
            f"whole server, so it waits: gpusStrandedForGangs is {stranded6}. "
            f"No borrower holds a GPU over quota, so there is nothing to "
            f"reclaim, and with consolidation off nothing is moved. "
            f"guaranteesViolated is 1: an owner waits inside its quota with "
            f"the GPUs idle. gpusIdleWhileJobsWait stays 0 because no "
            f"placement exists for the gang."
        )
        arrive_nov = (
            f"At ten past two NLP asks for 8 GPUs that must work as one "
            f"team, inside NLP's share. Ten GPUs are free, but they are "
            f"scattered over two servers and no server is completely free. "
            f"This scheduler only places a team on a whole server, so the "
            f"team waits beside {idle(6)} idle GPUs. NLP's promise is broken "
            f"until a whole server empties, and nothing here will empty one."
        )
        arrive_exp = (
            f"14:10: gang pending, {idle(6)} idle, no empty server: stranded "
            f"{stranded6}, guaranteesViolated 1."
        )

    if gang7["started"] is not None and not started:
        resume_std = (
            f"At 18:00 Vision's training gang finishes and frees server 3. "
            f"NLP's gang starts there after waiting {gang7['waited']} minutes "
            f"inside its own quota."
        )
        resume_nov = (
            f"At six in the evening Vision's big training job finishes and a "
            f"whole server is free at last. NLP's team starts, "
            f"{gang7['waited']} minutes after it asked."
        )
    else:
        resume_std = (
            f"At 18:00 Vision's training gang finishes and frees "
            f"{where(6, 'v-train')}. NLP's gang has been running since 14:10 "
            f"on {where(7, 'n-finetune')}."
        )
        resume_nov = (
            f"At six in the evening Vision's big training job finishes and "
            f"its GPUs go idle. NLP's team has been working since ten past "
            f"two, on {where(7, 'n-finetune')}."
        )

    return [
        (
            "quotas", "Three projects, 32 GPUs in four servers, nothing running",
            L(
                novice=(
                    "Another invented day on the same four servers and the "
                    "same three teams. This day was built to show one thing: "
                    "what happens when a job that needs a whole server "
                    "arrives and the free GPUs are scattered. The scheduler "
                    f"places work on {rule}."
                ),
                standard=(
                    "The split-gang day: the same pool of 4 servers x 8 GPUs "
                    "and the same quotas (Vision 12, NLP 12, Robotics 8), "
                    "with a demand built so that two small workloads finish "
                    "on two different servers before an 8-GPU gang arrives. "
                    f"Placement: {rule}. Everything about this day is "
                    "illustrative."
                ),
                expert=f"Split-gang day. 4 x 8 GPUs, quotas 12/12/8. Placement: {rule}.",
            ),
        ),
        (
            "inquota", "08:00: four workloads start inside quota",
            L(
                novice=(
                    "At eight four jobs start: a Vision service on 4 GPUs, "
                    "NLP notebooks on 2, a Robotics simulation on 4 and a "
                    f"small Robotics run on 2. The simulation is on "
                    f"{where(1, 'r-sim')}. Every team is inside its share."
                ),
                standard=(
                    "At 08:00 the Vision service (4), NLP notebooks (2), "
                    "Robotics simulation (4) and Robotics exploration (2) "
                    "start inside quota. The simulation runs on "
                    f"{where(1, 'r-sim')}, the exploration run on "
                    f"{where(1, 'r-explore')}. {idle(1)} GPUs are idle."
                ),
                expert=f"08:00: 12 GPUs in quota; r-sim on {where(1, 'r-sim')}.",
            ),
        ),
        (
            "inquota", "09:00: Vision's 8-GPU gang",
            L(
                novice=(
                    "At nine Vision starts a training job of 8 GPUs that work "
                    f"as one team. It lands on {where(2, 'v-train')}. "
                    "Vision is now using its whole share of 12."
                ),
                standard=(
                    f"At 09:00 Vision's 8-GPU training gang starts in quota on "
                    f"{where(2, 'v-train')}. Vision is at 12 of 12; "
                    f"{idle(2)} GPUs are idle."
                ),
                expert=f"09:00: v-train (8) on {where(2, 'v-train')}.",
            ),
        ),
        (
            "borrow", "10:00: Robotics borrows 2 GPUs",
            L(
                novice=(
                    "At ten Robotics starts a policy job on 4 GPUs. That "
                    "takes Robotics 2 past its share of 8, so 2 of the GPUs "
                    f"are borrowed. The job lands on {where(3, 'r-policy')}."
                ),
                standard=(
                    "At 10:00 Robotics' policy training (4) starts, taking "
                    "Robotics to 10 against a quota of 8: 2 GPUs are "
                    f"borrowed. It runs on {where(3, 'r-policy')}."
                ),
                expert=f"10:00: r-policy (4) on {where(3, 'r-policy')}; Robotics 10/8.",
            ),
        ),
        (
            "borrow", "11:00: NLP starts a small evaluation run",
            L(
                novice=(
                    "At eleven NLP starts a small evaluation job on 2 GPUs, "
                    f"on {where(4, 'n-eval')}. Only {idle(4)} GPUs are "
                    "still free."
                ),
                standard=(
                    "At 11:00 NLP's evaluation run (2) starts in quota on "
                    f"{where(4, 'n-eval')}. {idle(4)} GPUs are idle "
                    f"({free_by_server(4)})."
                ),
                expert=f"11:00: n-eval (2) on {where(4, 'n-eval')}; {idle(4)} idle.",
            ),
        ),
        (
            "return", "13:00: the simulation finishes and leaves a hole",
            L(
                novice=(
                    "At one o'clock the Robotics simulation finishes and its "
                    "4 GPUs go idle. Robotics is back inside its share, so "
                    f"nothing is borrowed now. {idle(5)} GPUs are free, "
                    f"spread like this: {free_by_server(5)}."
                ),
                standard=(
                    "At 13:00 the Robotics simulation finishes. Robotics is at "
                    "6 of 8, so nothing is borrowed. "
                    f"{idle(5)} GPUs are idle: {free_by_server(5)}."
                ),
                expert=f"13:00: r-sim done. Idle {idle(5)}: {free_by_server(5)}.",
            ),
        ),
        ("reclaim", "14:10: NLP's 8-GPU gang arrives",
         L(novice=arrive_nov, standard=arrive_std, expert=arrive_exp)),
        ("resume", "18:00: a whole server frees",
         L(novice=resume_nov, standard=resume_std, expert="18:00: v-train done.")),
        (
            "steady", "20:00: the day's ledger",
            L(
                novice=(
                    f"At eight in the evening the day is added up: "
                    f"{_n(useful)} GPU-minutes of kept work, {_n(lost)} lost "
                    f"to moving a job, and NLP waited {wait} minutes in all "
                    f"for GPUs inside its share. Placed on {rule}, a gang "
                    f"spanning servers would have spent about {_n(straddle)} "
                    f"GPU-minutes waiting on the network, on the twin's "
                    f"estimate."
                ),
                standard=(
                    f"At 20:00: useful {_n(useful)} GPU-minutes, lost "
                    f"{_n(lost)}, owner wait {wait} minutes. Placement: "
                    f"{rule}. Estimated GPU-minutes spent waiting on the "
                    f"network by gangs that span servers: {_n(straddle)} (the "
                    f"trace credits full progress; the share of a step spent "
                    f"exchanging gradients is illustrative)."
                ),
                expert=(
                    f"20:00: useful {_n(useful)}, lost {_n(lost)}, owner wait "
                    f"{wait} min, straddle estimate {_n(straddle)} GPU-min."
                ),
            ),
        ),
    ]
