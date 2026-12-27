"""C9 — A MIG partition becomes Run:ai's pool.

NvidiaMIG's trace says, on every step, which GPU instances exist and what each
one is doing. NvidiaRunAI's scheduler takes a pool of schedulable devices and a
quota per project. The adapter reads one MIG step, counts the instances that
are offered on it (they exist and have not faulted), multiplies by the number
of identically partitioned GPUs, and hands that count to ``run(policy,
pool_gpus, quotas)`` as the pool. Each pool slot keeps the SM slices of the
instance it stands for, so capacity can be followed across the seam as well as
the device count.

Two things about this seam are the adapter's, and are said in the chain's
notes rather than hidden:

* The MIG twin draws one H100. A pool is ``gpus`` of them, all cut the same way.
* Run:ai's scheduler in the twin counts devices and treats them as
  interchangeable. The twin's layout is three 2g.20gb instances and one
  1g.20gb, so two workloads holding the same number of devices can hold
  different amounts of compute. The seam carries SM slices per slot to show it.

The MIG story runs for seconds and the Run:ai day for hours. They are not
concurrent: one MIG step fixes the pool for the whole day.
"""

from __future__ import annotations

from typing import Any, Sequence

from ..models import SeamResult
from ..reader import get
from ..seam import compare, per_tick

ID = "c9"
NOT_OFFERED = ("none", "faulted")


class NothingOffered(ValueError):
    """The chosen MIG step offers no GPU instance to schedule."""


class QuotasDoNotCoverThePool(ValueError):
    """Deserved quotas were given that do not add up to the devices offered."""


def pick_state(mig_trace: Sequence[Any], params: dict | None = None) -> Any:
    """The MIG step that fixes the pool: ``mig_step`` (an index) if given,
    otherwise the last step whose phase is ``mig_phase`` (default ``steady``)."""
    params = params or {}
    if params.get("mig_step") is not None:
        return mig_trace[int(params["mig_step"])]
    phase = params.get("mig_phase", "steady")
    matches = [s for s in mig_trace if get(s, "phase") == phase]
    if not matches:
        raise NothingOffered(f"the MIG trace has no step in phase {phase!r}")
    return matches[-1]


def offered_instances(state: Any) -> list[int]:
    """Zero-based instances a scheduler may bind: they exist and have not
    faulted. The same rule NvidiaMIG's ``allocate_mig`` uses for capacity."""
    if not get(state, "mig_enabled", False):
        return []
    return [i for i, p in enumerate(get(state, "instance_phases", [])) if p not in NOT_OFFERED]


def apportion(shares: dict[str, int], total: int) -> dict[str, int]:
    """Whole-number quotas in proportion to ``shares`` that add up to
    ``total`` (largest remainder; ties go to the earlier project)."""
    whole = sum(shares.values())
    floors = {p: total * q // whole for p, q in shares.items()}
    left = total - sum(floors.values())
    order = sorted(shares, key=lambda p: (-(total * shares[p] % whole), list(shares).index(p)))
    for p in order[:left]:
        floors[p] += 1
    return floors


def adapt(
    mig_trace: Sequence[Any],
    base_scenario: dict | None = None,
    params: dict | None = None,
    *,
    sizes_units: Sequence[int],
    units_per_slice: int,
    default_quotas: dict[str, int],
) -> tuple[dict, dict, list[str]]:
    """NvidiaMIG trace -> the arguments of NvidiaRunAI's ``run``.

    Returns ``(scenario, config, notes)``. ``scenario`` is
    ``{"policy", "poolGpus", "quotas"}``; ``config`` carries the slot table:
    which GPU and which instance each pool slot stands for, and its SM slices.
    """
    params = params or {}
    base = dict(base_scenario or {})
    state = pick_state(mig_trace, params)
    offered = offered_instances(state)
    gpus = int(params.get("gpus", 8))
    if gpus < 1:
        raise NothingOffered("a pool needs at least one GPU")
    if not offered:
        raise NothingOffered(
            f"MIG step {get(state, 'step')} ({get(state, 'phase')}) offers no GPU instance: "
            "there is no partition to hand to a scheduler."
        )
    pool = gpus * len(offered)
    slots = [
        {"slot": g * len(offered) + k, "gpu": g, "instance": i + 1,
         "smSlices": sizes_units[i] / units_per_slice}
        for g in range(gpus) for k, i in enumerate(offered)
    ]
    notes: list[str] = []
    if base.get("quotas"):
        quotas = {p: int(q) for p, q in base["quotas"].items()}
        if set(quotas) != set(default_quotas) or sum(quotas.values()) != pool:
            raise QuotasDoNotCoverThePool(
                f"quotas {quotas} add up to {sum(quotas.values())}, and the partition offers "
                f"{pool} device(s) to the projects {sorted(default_quotas)}. A quota is a "
                "guarantee: it has to be backed by a device."
            )
    else:
        quotas = apportion(default_quotas, pool)
        if quotas != dict(default_quotas):
            notes.append(
                f"Quotas re-apportioned to the {pool} device(s) offered, in the twin's own "
                f"proportions: {quotas}."
            )
    faulted = [i + 1 for i, p in enumerate(get(state, "instance_phases", [])) if p == "faulted"]
    if faulted:
        notes.append(
            f"Instance(s) {faulted} had faulted on this MIG step. They still hold their slices "
            "and are not offered to the scheduler."
        )
    scenario = {"policy": base.get("policy", "reclaim"), "poolGpus": pool, "quotas": quotas}
    config = {
        "migStep": int(get(state, "step", 0)), "migPhase": get(state, "phase"),
        "gpus": gpus, "instancesOfferedPerGpu": [i + 1 for i in offered],
        "devicesOffered": pool, "slots": slots,
    }
    return scenario, config, notes


def offered_sm_slices(state: Any, sizes_units: Sequence[int], units_per_slice: int) -> float:
    """SM slices one GPU offers on this step, from the MIG trace's own ledger:
    the slices its instances hold, less those of instances that have faulted."""
    held = float(get(state, "sm_slices_allocated", 0))
    faulted = sum(
        sizes_units[i] / units_per_slice
        for i, p in enumerate(get(state, "instance_phases", [])) if p == "faulted"
    )
    return held - faulted


def account(snap: dict, slots: Sequence[dict]) -> dict:
    """One Run:ai tick, counted from two different tables.

    Allocated devices come from the workload table (the GPUs each holding
    workload asked for). Idle devices come from the slot table: offered slots
    no workload is bound to. A workload bound to a slot that was never
    offered, or two workloads on one slot, makes the two disagree with the
    pool, which is what the seam is watching for.
    """
    sm = {s["slot"]: s["smSlices"] for s in slots}
    holding = [j for j in snap["jobs"] if j["status"] in ("running", "terminating")]
    bound: list[int] = [s for j in holding for s in j["slots"]]
    allocated = sum(j["gpus"] for j in holding)
    taken = set(bound)
    idle_slots = [s for s in sm if s not in taken]
    by_project: dict[str, float] = {}
    for j in holding:
        by_project[j["project"]] = by_project.get(j["project"], 0.0) + sum(
            sm.get(s, 0.0) for s in j["slots"])
    return {
        "now": snap["now"],
        "allocated": allocated,
        "idle": len(idle_slots),
        "pending": sum(1 for j in snap["jobs"] if j["status"] == "pending"),
        "smBound": sum(sm.get(s, 0.0) for s in bound),
        "smIdle": sum(sm[s] for s in idle_slots),
        "smByProject": by_project,
        "unofferedSlotsBound": sorted(s for s in bound if s not in sm),
    }


def check(
    state: Any,
    snaps: Sequence[dict],
    config: dict,
    *,
    sizes_units: Sequence[int],
    units_per_slice: int,
) -> list[SeamResult]:
    """Devices and capacity are conserved from the partition into the pool."""
    gpus = int(config["gpus"])
    offered = gpus * len(offered_instances(state))
    sm_offered = gpus * offered_sm_slices(state, sizes_units, units_per_slice)
    rows = [account(s, config["slots"]) for s in snaps]
    n = len(rows)
    stray = sorted({s for r in rows for s in r["unofferedSlotsBound"]})
    devices = per_tick(
        ID, "gpus × MIG instances offered == Run:ai devices allocated + idle (every tick)",
        [float(offered)] * n, [float(r["allocated"] + r["idle"]) for r in rows], "devices", 0.0,
        note="exact: devices are whole. Allocated is counted from the workload table, idle "
             "from the slot table"
             + (f"; workloads were bound to slot(s) {stray} that the partition never offered"
                if stray else ""),
        lhs_key="NvidiaMIG.devices_offered", rhs_key="NvidiaRunAI.devices_accounted",
    )
    capacity = per_tick(
        ID, "gpus × MIG SM slices offered == SM slices bound to workloads + SM slices idle (every tick)",
        [sm_offered] * n, [r["smBound"] + r["smIdle"] for r in rows], "SM slices", 1e-9,
        note="exact up to float addition. The left side is the MIG trace's slice ledger "
             "(less faulted instances); the right side sums the slot table Run:ai scheduled on",
        lhs_key="NvidiaMIG.sm_slices_offered", rhs_key="NvidiaRunAI.sm_slices_accounted",
    )
    elapsed = snaps[-1]["now"] - snaps[0]["now"] if snaps else 0
    ledger = snaps[-1]["ledger"] if snaps else {"allocated": 0, "idle": 0}
    minutes = compare(
        ID, "devices offered × minutes elapsed == Run:ai allocated + idle device-minutes (over the day)",
        float(offered * elapsed), float(ledger["allocated"] + ledger["idle"]), "device-minutes", 0.0,
        holds=None if elapsed > 0 else False,
        note=("exact: Run:ai's cumulative ledger, read at the last tick" if elapsed > 0 else
              "No time elapsed: 0 device-minutes on both sides is not evidence."),
    )
    return [devices, capacity, minutes]
