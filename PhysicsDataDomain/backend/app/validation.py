"""The validation-rules engine: evaluated on every scenario change, each
rule yielding ok | warning | error with an explanation and a source. The
panel reads like a miniature capacity-planning review — warn, don't
block, then let the simulator show the consequence (the R760 twin's
§3.5 idiom).

Pure module: no FastAPI, no IO — rules are data in, findings out.
"""

from __future__ import annotations

from .constants import APPLIANCES, value as C
from .engine import local_compression, resolve_capacity
from .index_model import bloom_fpr
from .models import Scenario, Validation


def steady_state_physical_tb(scenario: Scenario) -> float:
    """Closed-form steady-state physical footprint, no events: image plus
    (retention − 1) days of stranded churn, plus metadata overhead."""
    ds = scenario.dataset
    r = scenario.schedule.retention_days
    cf = local_compression(ds.entropy_pct)
    c = ds.daily_change_pct / 100.0
    data = (ds.full_tb / cf) * (1.0 + (r - 1) * c)
    return data * (1.0 + C("metadata_overhead_fraction"))


def validate(scenario: Scenario) -> list[Validation]:
    ds = scenario.dataset
    appliance = APPLIANCES[scenario.appliance]
    out: list[Validation] = []
    cf = local_compression(ds.entropy_pct)
    # What the store is full at: the licence where capacity is licensed.
    usable_tb, ceiling, tier = resolve_capacity(scenario)
    licensed = bool(appliance.tiers)
    unit = "TBu licensed" if licensed else "TB usable"

    # Rule 1 — one backup must physically fit (hard error).
    first_backup = (ds.full_tb / cf) * (1.0 + C("metadata_overhead_fraction"))
    if first_backup > usable_tb:
        out.append(Validation(
            rule_id="first-fit", level="error",
            message=(
                f"A single full backup stores ≈{first_backup:.0f} TB, which "
                f"does not fit the {appliance.name}'s {usable_tb:g} "
                f"{unit}. No retention policy can save this — pick a "
                "bigger appliance or a smaller dataset."
            ),
            source="capacity arithmetic — raw → usable → effective "
                   "(BUILD_PLAN house identity)",
        ))
    else:
        out.append(Validation(
            rule_id="first-fit", level="ok",
            message=f"First full stores ≈{first_backup:.0f} TB of "
                    f"{usable_tb:g} {unit}.",
            source="capacity arithmetic",
        ))

    # Rule 2 — steady-state forecast vs usable capacity.
    steady = steady_state_physical_tb(scenario)
    used_pct = 100.0 * steady / usable_tb
    if used_pct > 100.0:
        out.append(Validation(
            rule_id="capacity-forecast", level="warning",
            message=(
                f"At {ds.daily_change_pct:g}%/day change and "
                f"{scenario.schedule.retention_days} generations, the store "
                f"settles near {steady:.0f} TB — {used_pct:.0f}% of usable. "
                "It will fill before retention does. The simulator will let "
                "you run it and watch the day it happens."
            ),
            source="steady-state ledger: (full/cf)·(1+(R−1)·c) — warn, "
                   "don't block; simulate the consequence",
        ))
    elif used_pct > C("capacity_warn_pct"):
        out.append(Validation(
            rule_id="capacity-forecast", level="warning",
            message=(
                f"Steady state forecast ≈{steady:.0f} TB "
                f"({used_pct:.0f}% of usable) — above the "
                f"{C('capacity_warn_pct'):g}% planning threshold. One "
                "surprise (a re-baseline, an encrypted source) fills it."
            ),
            source="steady-state ledger: (full/cf)·(1+(R−1)·c)",
        ))
    else:
        out.append(Validation(
            rule_id="capacity-forecast", level="ok",
            message=f"Steady state forecast ≈{steady:.0f} TB "
                    f"({used_pct:.0f}% of usable).",
            source="steady-state ledger: (full/cf)·(1+(R−1)·c)",
        ))

    # Rule 3 — host-side encryption anywhere in the plan.
    if any(e.action == "enable-host-encryption" for e in scenario.events):
        enc_steady = (
            scenario.schedule.retention_days * ds.full_tb
            * (1.0 + C("metadata_overhead_fraction"))
        )
        out.append(Validation(
            rule_id="encrypted-source", level="warning",
            message=(
                "This scenario turns on host-side encryption. Fresh session "
                "keys make every backup unique ciphertext: dedupe ratio "
                f"collapses toward 1:1 and the store heads for "
                f"≈{enc_steady:.0f} TB (retention × full size). Encrypt at "
                "the target or after dedupe, not before it."
            ),
            source="ciphertext does not deduplicate — information theory, "
                   "and Dell's own DD guidance",
        ))

    # Rule 4 — high-entropy source data.
    if ds.entropy_pct >= 80:
        out.append(Validation(
            rule_id="entropy", level="warning",
            message=(
                f"Dataset entropy {ds.entropy_pct:g}%: local compression "
                f"is ≈{cf:.2f}× (near none). Cross-generation dedupe still "
                "works if the data is *static* ciphertext — but expect the "
                "capacity model of a much bigger dataset."
            ),
            source="lz compression vs entropy — estimate curve in constants.py",
        ))

    # Rule 5 — the Summary Vector at steady state (DCI-053). The full index
    # is on disk by design; what RAM must hold is about 8 bits per chunk.
    steady_logical = ds.full_tb * (
        1.0 + (scenario.schedule.retention_days - 1) * ds.daily_change_pct / 100.0
    )
    chunks = steady_logical * 1e12 / (C("avg_chunk_kb") * 1024.0)
    vector_gb = appliance.index_ram_gb * C("filter_ram_fraction")
    bits = vector_gb * 8e9 / chunks if chunks > 0 else 0.0
    fpr = bloom_fpr(bits, C("summary_vector_hashes"))
    vector_source = (
        "Bloom filter arithmetic, FAST 2008 section 4.1: 8 bits per chunk "
        "and 4 hashes give about 2%; the RAM figures are flagged estimates"
    )
    if bits < 8.0:
        out.append(Validation(
            rule_id="summary-vector", level="warning",
            message=(
                f"Steady state means ≈{chunks / 1e9:.1f} B unique chunks "
                f"against a {vector_gb:g} GB Summary Vector: {bits:.1f} bits "
                f"per chunk, so {100.0 * fpr:.0f}% of never-seen chunks cost "
                "a disk read to prove they are new. Ordinary nights barely "
                "notice; a first full or an encrypted source does."
            ),
            source=vector_source,
        ))
    else:
        out.append(Validation(
            rule_id="summary-vector", level="ok",
            message=f"Summary Vector forecast: {bits:.0f} bits per chunk "
                    f"in {vector_gb:g} GB.",
            source=vector_source,
        ))

    # Rule 6 — the licence (DCI-052), on appliances that have one.
    if licensed and ceiling is not None and tier is not None:
        step = appliance.licence_step_tbu or 1.0
        low = appliance.min_licence_tbu or step
        asked = scenario.licensed_tbu
        label = appliance.tiers[tier].label
        licence_source = (
            "Dell DD6410 white paper H04492.1: minimum 12 TBu, raised in "
            "4 TBu increments with a licence, up to the installed "
            "configuration's Active Tier figure (Table 3)"
        )
        problem = None
        if asked is not None:
            if asked < low:
                problem = f"below the {low:g} TBu minimum"
            elif asked > ceiling + 1e-9:
                problem = (
                    f"more than the installed disks hold ({ceiling:g} TBu, "
                    f"{label})"
                )
            elif abs(asked / step - round(asked / step)) > 1e-9:
                problem = f"not a multiple of the {step:g} TBu step"
        if problem:
            out.append(Validation(
                rule_id="licence", level="error",
                message=(
                    f"A licence of {asked:g} TBu is {problem}. The "
                    f"simulator ran with {usable_tb:g} TBu instead."
                ),
                source=licence_source,
            ))
        else:
            headroom = ceiling - usable_tb
            out.append(Validation(
                rule_id="licence", level="ok",
                message=(
                    f"Licensed {usable_tb:g} TBu on {label}: a key can add "
                    f"{headroom:g} TBu more before a shelf is needed."
                ),
                source=licence_source,
            ))

    return out
