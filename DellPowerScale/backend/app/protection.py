"""The protection explorer (DCI-008): what each OneFS policy buys in odds.

Pure (AST-checked like the engine). It prices one node pool under every
FlexProtect erasure-coding policy Dell's protection table lists, with the
cross-node Markov chain in ``twinkit.durability.node_chain``, and puts the
same drives in RAID 6 inside one box beside it. The derivation, every
assumption and which way it leans are in ``DellPowerScale/MODEL.md``.

Every figure here is the twin's illustration. None is a Dell durability
figure: Dell's own statement is that OneFS "strives to ensure that the drive
rebuild rates remain above an MTTDL of at least 5,000 years or higher,
depending on the configured protection level", and calls it "difficult to
predict with high accuracy".
"""

from __future__ import annotations

from twinkit.durability import (
    cluster_durability,
    group_durability,
    loss_probability,
)

from .leveling import L
from .models import ProtectionConstant, ProtectionQuery, ProtectionResponse, ProtectionRow

HA_PAPER_URL = "https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas"  # noqa: E501
HA_PAPER = (
    "Dell Info Hub, High Availability and Data Protection with Dell PowerScale "
    "Scale-out NAS: " + HA_PAPER_URL + " (read 2026-12-10)"
)

CONSTANTS: dict[str, ProtectionConstant] = {c.id: c for c in (
    ProtectionConstant(
        id="drive_afr_pct", value=1.57, unit="% of drives per year",
        source="Backblaze Drive Stats for 2024: \"The 2024 AFR for all drives "
               "listed was 1.57%\", 298,954 drives across 27 models "
               "(https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/, "
               "read 2026-12-10). Another fleet's nearline drives, so an "
               "estimate for a PowerScale node's drives. PhysicsME5 uses the "
               "same figure.",
        estimated=True),
    ProtectionConstant(
        id="node_afr_pct", value=2.0, unit="% of nodes per year",
        source="Estimate, and the explorer's default (the reader can move "
               "it). A node failure here is one that needs its data "
               "reprotected (a board, a boot drive, a chassis), not a reboot. "
               "No published node failure rate was found.",
        estimated=True),
    ProtectionConstant(
        id="ure_bits", value=1e15, unit="bits read per unrecoverable sector",
        source="The usual nearline datasheet ceiling; PhysicsME5 carries it "
               "from Seagate's Exos X20 datasheet (\"1 sector per 10E15\", "
               "read there 2026-12-05). Not re-read for this twin. A ceiling, "
               "not a measured rate, so the with-URE figure is pessimistic.",
        estimated=True),
    ProtectionConstant(
        id="reprotect_mbps_per_drive", value=5.0, unit="MB/s per drive",
        source="Estimate, and the explorer's default (the reader can move "
               "it). OneFS reprotects \"in a highly parallel and "
               "efficient manner\" across nodes (" + HA_PAPER + "), but Dell "
               "publishes no rate; this is the share each surviving drive "
               "gives a background reprotect while the cluster serves clients.",
        estimated=True),
    ProtectionConstant(
        id="node_wait_h", value=24.0, unit="hours",
        source="Estimate: the time before a dead node's data starts to be "
               "reprotected (someone decides it is not coming back).",
        estimated=True),
    ProtectionConstant(
        id="max_data_units", value=16, unit="stripe units",
        source="Estimate: the widest stripe this twin builds holds 16 data "
               "units. The white paper says only that a stripe spans the "
               "nodes (N+M, N the stripe width); it states no maximum.",
        estimated=True),
    ProtectionConstant(
        id="correlated_failure_factor", value=2.0, unit="x failure rate once degraded",
        source="Estimate, the same as PhysicsME5's, anchored there to "
               "Schroeder and Gibson, FAST '07 (second replacements arrive "
               "about twice as often as independence predicts).",
        estimated=True),
    ProtectionConstant(
        id="raid_rebuild_mbps", value=50.0, unit="MB/s",
        source="Estimate: PhysicsME5's hdd_rebuild_mbps, one spindle being "
               "rebuilt inside one box under light load.",
        estimated=True),
)}


def C(name: str) -> float:
    return CONSTANTS[name].value


#: Dell's protection table, in its order: (id, units per node per stripe,
#: parity units, drive limit or None, tolerates in Dell's words). The units
#: per node follow the white paper's figure captions: "+2d:1n using a double
#: stripe width", "+3d:1n and +3d:1n1d using a triple stripe width"; +4d:1n
#: and +4d:2n are read the same way (quadruple and double). Mirroring (2x to
#: 8x) is not priced.
POLICIES: tuple[tuple[str, int, int, int | None, str], ...] = (
    ("+1n", 1, 1, None, "1 drive or 1 node"),
    ("+2d:1n", 2, 2, None, "2 drives or 1 node"),
    ("+2n", 1, 2, None, "2 drives or 2 nodes"),
    ("+3d:1n", 3, 3, None, "3 drives or 1 node"),
    ("+3d:1n1d", 3, 4, 3, "3 drives, or 1 node and 1 drive"),
    ("+3n", 1, 3, None, "3 drives or 3 nodes"),
    ("+4d:1n", 4, 4, None, "4 drives or 1 node"),
    ("+4d:2n", 2, 4, None, "4 drives or 2 nodes"),
    ("+4n", 1, 4, None, "4 nodes"),
)
DEFAULT_POLICY = "+2d:1n"   # "These node pools are protected by default at +2d:1n."

INTRO = L(
    standard=(
        "OneFS protects each file with erasure coding across nodes: a stripe "
        "keeps some units of parity, and the policy says how many units one "
        "node holds. The table prices every policy Dell lists on the pool "
        "below: mean time to data loss (MTTDL) and the odds of losing data, "
        "from drive and node failure rates, how long a reprotect takes, and "
        "the chance a reprotect with no parity left meets a sector it cannot "
        "read. Two figures bracket each answer, and both are rounded to one "
        "significant figure because the inputs are estimates."
    ),
    novice=(
        "PowerScale keeps your files safe by splitting each one into pieces "
        "and adding a few extra pieces, called parity, that can rebuild any "
        "lost ones. The pieces go to different nodes, the storage computers "
        "in the cluster. A protection policy such as +2d:1n says how many "
        "pieces can go missing: two drives, or one whole node. This page "
        "works out how long, on average, the cluster would run before "
        "something is lost for good (called MTTDL, mean time to data loss), "
        "and the chance of that happening in one year or five. It counts how "
        "often drives and nodes break, how long the cluster takes to rebuild "
        "the missing pieces, and the small chance that a drive cannot read "
        "one spot while nothing spare is left. Each answer is a range, "
        "rounded hard, because the inputs are estimates."
    ),
    expert=(
        "FlexProtect N+M per stripe, u units per node. CTMC over (failed "
        "nodes, failed drives), URE loss on reprotects at zero remaining "
        "parity, solved exactly. Range: URE at datasheet ceiling vs none. "
        "One significant figure."
    ),
)

CAVEAT = (
    "The twin's illustration, not a Dell durability figure. Dell says OneFS "
    "aims for an MTTDL of at least 5,000 years depending on the protection "
    "level, and that it is difficult to predict with high accuracy. Where a "
    "policy lands below that aim here, it is usually a policy one node "
    "failure strips of all its parity (+2d:1n, Dell's default, is one), "
    "priced with every node failure treated as permanent and the "
    "datasheet's unreadable-sector ceiling treated as a real rate; move the "
    "node failure rate and the reprotect speed to see how far it travels. The "
    "chain assumes every stripe touches every failed node and drive, counts "
    "any unreadable sector during a reprotect with no parity left as data "
    "loss, and leaves out controllers, software, people and sites. The RAID "
    "row prices drive failures only: a dead box makes its data unavailable "
    "until it is repaired, and is not in that row."
)


def _layout(q: ProtectionQuery, u: int, m: int, limit: int | None) -> tuple[int, str | None]:
    """The stripe's data width on this pool, and why it cannot be built if not."""
    data = min(u * q.nodes - m, int(C("max_data_units")))
    # Dell: "seven or more nodes are needed for a cluster to support a +3n
    # configuration". Read as a rule (more data units than parity units),
    # that gives 3 nodes for +1n, 5 for +2n, 7 for +3n and 9 for +4n.
    if data <= m:
        need = -(-(2 * m + 1) // u)
        return data, f"needs at least {need} nodes"
    if q.drives_per_node < u:
        return data, f"needs at least {u} drives per node"
    if q.nodes * q.drives_per_node <= (m if limit is None else limit):
        return data, "too few drives"
    return data, None


def _words(dominant: str, u: int, m: int) -> str:
    if dominant == "ure":
        base = ("a reprotect running with no parity left meets a sector it "
                "cannot read")
        return base + (", and here one node failure uses up all the parity"
                       if u == m else "")
    if dominant == "node":
        return "one node too many fails before the earlier failures are reprotected"
    return "one drive too many fails before the earlier failures are reprotected"


def repair_hours(q: ProtectionQuery) -> tuple[float, float, float]:
    """Mean hours to reprotect a drive, a node, and to rebuild a RAID drive.

    OneFS reprotects only the data a component held, and every surviving
    drive in the pool reads and writes a share of it. RAID rebuilds the
    whole drive onto one spare.
    """
    fill = q.fill_pct / 100.0
    drive_mb = q.drive_tb * 1e6 * fill
    rate = q.reprotect_mbps_per_drive
    drives = q.nodes * q.drives_per_node
    drive_h = drive_mb / ((drives - 1) * rate) / 3600.0
    node_h = C("node_wait_h") + drive_mb * q.drives_per_node / (
        (drives - q.drives_per_node) * rate) / 3600.0
    raid_h = q.drive_tb * 1e6 / C("raid_rebuild_mbps") / 3600.0
    return drive_h, node_h, raid_h


def _row_from(base: dict, r: dict[str, float | str] | None, words: str | None) -> ProtectionRow:
    if r is None:
        return ProtectionRow(**base)
    mttdl = float(r["mttdl_years"])
    clean = float(r["mttdl_years_no_ure"])
    return ProtectionRow(
        **base,
        mttdl_years=mttdl,
        mttdl_years_no_ure=clean,
        mttdl_years_correlated=float(r["mttdl_years_correlated"]),
        p_loss_one_year=loss_probability(1, mttdl),
        p_loss_five_years=loss_probability(5, mttdl),
        p_loss_five_years_no_ure=loss_probability(5, clean),
        dominant=str(r["dominant"]),  # type: ignore[arg-type]
        dominant_text=words,
    )


def explore(q: ProtectionQuery) -> ProtectionResponse:
    fill = q.fill_pct / 100.0
    drive_h, node_h, raid_h = repair_hours(q)
    rows: list[ProtectionRow] = []
    for pid, u, m, limit, tolerates in POLICIES:
        data, why = _layout(q, u, m, limit)
        base = dict(
            id=pid, label=pid, tolerates=tolerates, default=pid == DEFAULT_POLICY,
            supported=why is None, why_not=why, units_per_node=u,
            parity_units=m, data_units=max(data, 0),
            efficiency_pct=100.0 * max(data, 0) / (max(data, 0) + m),
        )
        if why is not None:
            rows.append(ProtectionRow(**base))
            continue
        r = cluster_durability(
            nodes=q.nodes, drives_per_node=q.drives_per_node, units_per_node=u,
            parity=m, data_units=data, drive_tb=q.drive_tb, fill=fill,
            afr_drive=C("drive_afr_pct") / 100.0, afr_node=q.node_afr_pct / 100.0,
            bits_per_error=C("ure_bits"), drive_repair_hours=drive_h,
            node_repair_hours=node_h, drive_limit=limit,
            stress=C("correlated_failure_factor"),
        )
        rows.append(_row_from(base, r, _words(str(r["dominant"]), u, m) if r else None))

    # The same drives as one RAID 6 group per node, each inside its own box.
    group = q.drives_per_node - 1          # one hot spare per box
    g = group_durability(
        raid_level="6", members=group, drive_tb=q.drive_tb,
        afr=C("drive_afr_pct") / 100.0, bits_per_error=C("ure_bits"),
        repair_hours=raid_h, stress=C("correlated_failure_factor"),
    ) if group >= 4 else None
    if g is not None:
        # The pool is ``nodes`` such groups; any one losing data is a loss,
        # so the rates add and the MTTDL divides.
        g = {k: (float(v) / q.nodes if k.startswith("mttdl") else v) for k, v in g.items()}
    cbase = dict(
        id="raid6-per-box", label="RAID 6 in each box",
        tolerates="2 drives per box; a box failure is an outage",
        supported=g is not None,
        why_not=None if g is not None else "needs at least 5 drives per box",
        units_per_node=None, parity_units=2, data_units=max(group - 2, 0),
        efficiency_pct=100.0 * max(group - 2, 0) / q.drives_per_node,
    )
    cwords = None
    if g is not None:
        cwords = ("a rebuild with no redundancy left reads every surviving drive "
                  "in the box and meets a sector it cannot read"
                  if g["dominant"] == "ure" else
                  "a third drive in one box fails while two rebuild onto spares")
    comparison = _row_from(cbase, g, cwords)

    raw = q.nodes * q.drives_per_node * q.drive_tb
    return ProtectionResponse(
        scenario=q, intro=INTRO, raw_tb=raw, data_tb=raw * fill,
        drive_repair_hours=drive_h, node_repair_hours=node_h,
        raid_repair_hours=raid_h, rows=rows, comparison=comparison,
        constants=list(CONSTANTS.values()), caveat=CAVEAT,
    )

