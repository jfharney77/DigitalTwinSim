"""Validation rules for the fabric simulator. Pure module."""

from __future__ import annotations

from .constants import value as C
from .ecmp import imbalance
from .engine import (
    flows_per_endpoint,
    job_active,
    leaf_uplink_demand,
    oversub_ratio,
    poe_demand_w,
)
from .models import Scenario, Validation



def _elephant_imbalance(cfg, wl) -> float:
    return imbalance(cfg.endpoints_per_leaf * flows_per_endpoint(cfg, wl), cfg.spines, 2 * cfg.leaves)

def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    wl = scenario.workload
    p = cfg.product
    out: list[Validation] = []

    # Rule 1 — oversubscription ratio, stated up front (spec 03's first
    # core lesson: displayed prominently).
    ratio = oversub_ratio(cfg)
    if p != "e3200":
        if ratio > 3.0:
            level = "warning"
            msg = (
                f"Oversubscription {ratio:.1f}:1 — congestion will appear "
                "exactly where this ratio predicts. AI fabrics are built "
                "1:1 for a reason."
            )
        elif ratio > 1.0:
            level = "ok"
            msg = f"Oversubscription {ratio:.1f}:1 — modest, survivable for mixed traffic."
        else:
            level = "ok"
            msg = f"Non-blocking ({ratio:.1f}:1) — the fabric can carry every endpoint flat out."
        out.append(Validation(
            rule_id="oversub", level=level, message=msg,
            source="spec 03 — downlink ÷ uplink per leaf",
        ))

    # Rule 2 — demand vs bisection.
    if p != "e3200":
        bisection = cfg.leaves * cfg.spines * cfg.uplink_gbps
        if job_active(cfg, wl):
            # TI-068: a placed job's demand is derived, and only the part
            # that leaves its leaf has to fit.
            crossing = sum(leaf_uplink_demand(cfg, wl))
            out.append(Validation(
                rule_id="bisection",
                level="warning" if crossing > bisection else "ok",
                message=(
                    f"The job sends {crossing:.0f} Gb/s across the spine against "
                    f"a {bisection} Gb/s bisection."
                ),
                source="MODEL.md section 5: job placement",
            ))
        elif wl.demand_gbps > bisection:
            out.append(Validation(
                rule_id="bisection", level="warning",
                message=(
                    f"Demand {wl.demand_gbps} Gb/s exceeds the "
                    f"{bisection} Gb/s bisection — the fabric cannot carry "
                    "it even perfectly balanced. Watch the personality "
                    "decide what happens to the excess."
                ),
                source="spec 03 — bisection bandwidth",
            ))
        else:
            out.append(Validation(
                rule_id="bisection", level="ok",
                message=f"Demand fits the {bisection} Gb/s bisection.",
                source="spec 03",
            ))

    # Rule 3 — the PoE budget binds first (spec 03: E3200's headline rule).
    if p == "e3200":
        demand_w = poe_demand_w(cfg)
        if demand_w > cfg.poe_budget_w:
            out.append(Validation(
                rule_id="poe", level="error",
                message=(
                    f"PoE demand ≈ {demand_w:.0f} W exceeds the "
                    f"{cfg.poe_budget_w} W budget — devices will shed by "
                    "priority (phones, cameras, then APs). The budget "
                    "runs out before the ports do."
                ),
                source="spec 03 — PoE budget vs device sum; per-device draws are estimates",
            ))
        elif demand_w > 0.8 * cfg.poe_budget_w:
            out.append(Validation(
                rule_id="poe", level="warning",
                message=(
                    f"PoE at {100 * demand_w / cfg.poe_budget_w:.0f}% of "
                    "budget — one PSU loss halves it and sheds devices."
                ),
                source="spec 03",
            ))
        else:
            out.append(Validation(
                rule_id="poe", level="ok",
                message=f"PoE demand ≈ {demand_w:.0f} W fits the {cfg.poe_budget_w} W budget.",
                source="spec 03",
            ))

    # Rule 4 — product-feature sanity.
    if cfg.sharp and p != "x800":
        out.append(Validation(
            rule_id="sharp", level="error",
            message="SHARP in-network collectives are the InfiniBand personality's feature.",
            source="spec 03 — X800 personality",
        ))
    if (cfg.adaptive_routing or cfg.lossless_roce or cfg.cpo_optics) and p == "e3200":
        out.append(Validation(
            rule_id="features", level="error",
            message="Adaptive routing / RoCE / CPO are datacenter-fabric features, not campus ones.",
            source="spec 03",
        ))

    if wl.job_endpoints is not None:
        capacity = cfg.leaves * cfg.endpoints_per_leaf
        if not job_active(cfg, wl):
            out.append(Validation(
                rule_id="job", level="warning",
                message=(
                    "Job size and placement apply to all-to-all traffic on a "
                    "leaf/spine fabric only; here they change nothing."
                ),
                source="MODEL.md section 5: job placement",
            ))
        elif wl.job_endpoints > capacity:
            out.append(Validation(
                rule_id="job", level="warning",
                message=(
                    f"A job of {wl.job_endpoints} endpoints does not fit "
                    f"{capacity}: modeled as {capacity}."
                ),
                source="MODEL.md section 5: job placement",
            ))

    if cfg.selective_retransmit and p != "sn6000":
        out.append(Validation(
            rule_id="retransmit", level="error",
            message=(
                "Selective retransmission is modelled for RoCE on the "
                "Ethernet fabric only; the other fabrics recover by go-back-N here."
            ),
            source="MODEL.md, loss to goodput: modeling scope",
        ))

    if cfg.buffer_policy == "dynamic" and not (p == "sn6000" and cfg.lossless_roce):
        out.append(Validation(
            rule_id="buffer-policy", level="warning",
            message=(
                "The dynamic buffer threshold sets when a lossless Ethernet port "
                "sends a pause. With RoCE lossless off, or on another fabric, it "
                "changes nothing here."
            ),
            source="MODEL.md section 2.5: dynamic thresholds",
        ))

    # Rule 5 — elephant flows without adaptive routing.
    if p == "sn6000" and wl.pattern == "elephant" and not cfg.adaptive_routing:
        out.append(Validation(
            rule_id="elephants", level="warning",
            message=(
                "Elephant flows on static ECMP: expect the worst link at "
                f"~{100 * (1 + _elephant_imbalance(cfg, wl)):.0f}% of fair share "
                "while its neighbors idle. Adaptive routing exists for "
                "exactly this."
            ),
            source="MODEL.md section 3: expected maximum of hashed flows",
        ))

    return out
