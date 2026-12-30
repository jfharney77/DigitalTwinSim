"""The validation-rules engine: evaluated on every config change, each
rule yielding ok | warning | error with a human-readable explanation and a
source citation — a miniature of the chassis planning guide, which for a
modular chassis is mostly *pool arithmetic*.

Pure module: no FastAPI, no IO — rules are data in, findings out.
"""

from __future__ import annotations

from .constants import value as C
from .engine import compute_sled_power, populated_psu_slots, psu_feed, storage_sled_power
from .models import ChassisConfig, Scenario, SledLoad, Validation

FULL = SledLoad(cpu_pct=100, mem_pct=100, storage_pct=100)

BLANKS_SOURCE = (
    "Dell EMC PowerEdge MX7000 Technical Guide (Rev. A09, February 2023), "
    "population rules: \"All the empty slots in the MX7000 enclosure must be "
    "populated with blanks (Sled, IOM, EC, and PSU). This is required for "
    "proper cooling of the enclosure and components.\" It gives no airflow "
    "figure; how much air an open bay passes is this simulator's estimate."
)


def _bays_open_at_some_point(scenario: Scenario) -> list[int]:
    """1-based bays that are empty and unblanked at the start or after a
    ``pull-sled`` event inside the run."""
    sleds = scenario.config.sleds
    found = {
        i + 1 for i in range(8)
        if i < len(sleds) and sleds[i].kind == "empty" and not sleds[i].blank
    }
    found |= {
        e.index + 1 for e in scenario.events
        if e.action == "pull-sled" and e.value != 1 and e.index is not None
        and 0 <= e.index < 8 and e.at_s <= scenario.duration_s
    }
    return sorted(found)


def _max_theoretical_dc(cfg: ChassisConfig) -> float:
    """Worst-case DC draw: every occupied sled flat out, fans at max."""
    total = 0.0
    for sled in cfg.sleds:
        if sled.kind == "compute":
            total += compute_sled_power(sled, FULL, 1.0)
        elif sled.kind == "storage":
            total += storage_sled_power(100.0)
    total += 2 * C("fabric_iom_w") + 2 * C("mgmt_module_w")
    total += C("fan_count") * C("fan_pmax_w")
    return total


def _surviving_capacity(cfg: ChassisConfig) -> tuple[float, str]:
    """The pool that must carry the chassis after the covered failure —
    which failure is covered depends on the policy."""
    cap = C("psu_capacity_w")
    if cfg.redundancy == "grid":
        # Survive a whole-feed loss: the smaller feed's PSUs must carry it.
        a = sum(1 for i in populated_psu_slots(cfg) if psu_feed(i, cfg) == "A")
        b = cfg.psu_count - a
        return min(a, b) * cap, "the surviving feed's PSUs"
    if cfg.redundancy == "n+1":
        return (cfg.psu_count - 1) * cap, "N−1 PSUs"
    return cfg.psu_count * cap, "the whole pool (no failure covered)"


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    env = scenario.environment
    out: list[Validation] = []

    # Rule 1 — grid redundancy needs an even split across the two feeds.
    if cfg.redundancy == "grid" and cfg.psu_count % 2 != 0:
        out.append(Validation(
            rule_id="grid-split", level="error",
            message=(
                f"Grid redundancy splits PSUs across two AC feeds, and "
                f"{cfg.psu_count} does not split evenly — one feed would "
                "carry more than half the pool. Use 2, 4, or 6 PSUs "
                "(Dell's population order 1, 4, 2, 5, 3, 6 keeps Grid A, "
                "slots 1–3, and Grid B, slots 4–6, even)."
            ),
            source="Dell EMC PowerEdge MX7000 Technical Guide — PSU redundancy and population rules; the even-split requirement is this simulator's rule",
        ))
    else:
        out.append(Validation(
            rule_id="grid-split", level="ok",
            message="PSU count is legal for the chosen redundancy policy.",
            source="Dell EMC PowerEdge MX7000 Technical Guide — PSU redundancy and population rules; the even-split requirement is this simulator's rule",
        ))

    # Rule 2 — worst-case draw vs the pool that survives the covered failure.
    max_dc = _max_theoretical_dc(cfg)
    budget, who = _surviving_capacity(cfg)
    if max_dc > budget:
        out.append(Validation(
            rule_id="psu-budget", level="warning",
            message=(
                f"Worst-case draw ≈ {max_dc:.0f} W exceeds the {budget:.0f} W "
                f"that {who} could carry after the failure your policy is "
                "supposed to cover. The simulator will let you try it — and "
                "will trip the pool if the overload sustains "
                f"({C('psu_overcurrent_trip_seconds'):g} s at "
                f"{100 * (C('psu_overcurrent_trip_fraction') - 1):.0f}% over)."
            ),
            source="pool arithmetic — warn, don't block; simulate the consequence",
        ))
    else:
        out.append(Validation(
            rule_id="psu-budget", level="ok",
            message=(
                f"Worst-case draw ≈ {max_dc:.0f} W fits the {budget:.0f} W "
                f"that {who} would still supply."
            ),
            source="pool arithmetic",
        ))

    # Rule 3 — every storage sled must be owned by a compute sled.
    bad = []
    for i, sled in enumerate(cfg.sleds):
        if sled.kind != "storage":
            continue
        owner = sled.owner_slot
        ok = (
            owner is not None and 1 <= owner <= len(cfg.sleds)
            and cfg.sleds[owner - 1].kind == "compute"
        )
        if not ok:
            bad.append(i + 1)
    if bad:
        out.append(Validation(
            rule_id="storage-owner", level="error",
            message=(
                f"Storage sled(s) {', '.join(map(str, bad))} are not mapped "
                "to a compute sled. A storage sled has no workload of its "
                "own — assign it an owner (that mapping is the composability "
                "feature, and it can be changed mid-run)."
            ),
            source="Dell MX5016s storage sled — drives map to compute sleds",
        ))
    else:
        out.append(Validation(
            rule_id="storage-owner", level="ok",
            message="Every storage sled is mapped to a compute sled.",
            source="Dell MX5016s storage sled — drives map to compute sleds",
        ))

    # Rule 4 — a single AC feed is a single point of failure.
    if cfg.redundancy != "grid":
        out.append(Validation(
            rule_id="feed", level="warning",
            message=(
                "All PSUs share one AC feed under this policy in this "
                "model. N+1 (Dell's PSU redundancy mode) survives "
                "a PSU failing; it does not survive the feed failing — grid "
                "redundancy is what splits the pool across two feeds."
            ),
            source="Dell EMC PowerEdge MX7000 Technical Guide — grid vs PSU redundancy; single-feed wiring for N+1 is this model's simplification",
        ))
    else:
        out.append(Validation(
            rule_id="feed", level="ok",
            message="Grid redundancy: the pool is split across two AC feeds.",
            source="Dell EMC PowerEdge MX7000 Technical Guide — grid vs PSU redundancy; single-feed wiring for N+1 is this model's simplification",
        ))

    # Rule 5 — top-TDP sleds in a warm room.
    if env.inlet_c > C("ashrae_a2_recommended_c") and any(
        s.kind == "compute" and s.cpu_tdp_w >= 350 for s in cfg.sleds
    ):
        out.append(Validation(
            rule_id="ambient", level="warning",
            message=(
                f"350 W-class sleds above {C('ashrae_a2_recommended_c'):g} °C "
                "inlet: the shared fans will spend real watts holding the "
                "hottest sled to target, and every bay pays for it."
            ),
            source="estimate — refine against Dell's MX thermal restrictions",
        ))

    # Rule 6 — every empty bay wants its blank. Emitted only when one is
    # missing, so a fully blanked build answers exactly what it did before.
    holes = _bays_open_at_some_point(scenario)
    if holes:
        out.append(Validation(
            rule_id="blanks", level="warning",
            message=(
                f"Bay(s) {', '.join(map(str, holes))} run with no sled and no "
                "blank for some or all of this run. The shared fans draw air "
                "through the hole, so every filled bay gets less and the fans "
                "speed up to make it back."
            ),
            source=BLANKS_SOURCE,
        ))

    if env.air_model == "ideal-gas":
        out.append(Validation(
            rule_id="air-ideal-gas", level="ok",
            message=(
                "Air density from sea-level pressure and the inlet's "
                "own temperature (dry air, ideal gas): warmer air is thinner "
                "and carries less heat per CFM. The default uses one figure, "
                "1.2 kg/m³, for every inlet."
            ),
            source="U.S. Standard Atmosphere 1976 (troposphere) and R = 287.05 "
                   "J/(kg·K), as twinkit.air cites them",
        ))

    return out
