"""Three more views of a node pool's durability (DCI-008, added 2026-12-26).

``GET``/``POST /api/durability``, beside the protection explorer and leaving
its answers unchanged:

* **Mirroring.** OneFS's 2x to 8x mirror policies, priced with the same
  cross-node chain as the erasure-coding policies.
* **Neighborhoods.** OneFS splits a large node pool into neighborhoods,
  failure domains that each hold whole stripes. The pool is priced as
  independent neighborhoods beside the one-group figure.
* **Outages that end.** The explorer treats every node failure as permanent.
  Here a share of node outages end with the node back and its data intact
  (``twinkit.durability.node_chain_transient``), priced beside the
  permanent-only answer.

Pure (AST-checked). Every figure is the twin's illustration, not a Dell
figure; ``DellPowerScale/MODEL.md`` ("Mirroring, neighborhoods and outages
that end") has the derivation, the sources and which way each choice leans.
"""

from __future__ import annotations

from twinkit.durability import (
    cluster_durability,
    loss_probability,
    transient_cluster_durability,
)

from .leveling import L
from .models import (
    DurabilityQuery,
    DurabilityResponse,
    NeighborhoodRow,
    NeighborhoodView,
    ProtectionConstant,
    ProtectionQuery,
    ProtectionRow,
    TransientRow,
    TransientView,
)
from .protection import CONSTANTS, DEFAULT_POLICY, POLICIES, C

TRIMBEE_OVERHEAD = "http://www.unstructureddatatips.com/onefs-protection-overhead/"
TRIMBEE_NEIGHBORHOODS = "http://www.unstructureddatatips.com/onefs-neighborhoods/"
TRIMBEE_JOURNAL = "http://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/"  # noqa: E501
TRIMBEE_FLEXPROTECT = "http://www.unstructureddatatips.com/onefs-flexprotect/"

#: Nick Trimbee (a Dell engineer's own blog, not a Dell page), "OneFS
#: Protection Overhead", read 2026-12-26: "2x to 8x: Mirrored over 2 to 8
#: nodes, depending on configuration". That ``k`` copies on ``k`` nodes
#: survive ``k - 1`` drives or nodes is the twin's reading.
MIRRORS: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8)

#: The same blog, "OneFS Neighborhoods", read 2026-12-26. Stand-alone nodes
#: (F-series): ideal 20 nodes, maximum 39; the 40th node splits the pool
#: into two neighborhoods of twenty. Chassis nodes (H- and A-series):
#: ideal 10, maximum 19; the 20th node splits it, and at 40 nodes "the two
#: existing neighborhoods will be split into four 10-node neighborhoods".
NEIGHBORHOOD_RULES = {
    "stand-alone": {"smallest": 3, "ideal": 20, "maximum": 39},
    "chassis": {"smallest": 4, "ideal": 10, "maximum": 19},
}

EXTRA_CONSTANTS: dict[str, ProtectionConstant] = {c.id: c for c in (
    ProtectionConstant(
        id="permanent_share_pct", value=10.0, unit="% of node outages",
        source="Estimate, and the page's default (the reader can move it): "
               "the share of node outages after which the node's data must be "
               "reprotected. The rest end with the node back. No published "
               "split was found. A Dell engineer's blog describes a chassis "
               "node coming back from a reset with its journal intact and "
               "\"no further repair action is needed\" (" + TRIMBEE_JOURNAL
               + ", read 2026-12-26), and FlexProtect treats a \"temporarily "
               "unavailable device\" apart from a smartfailed or dead one ("
               + TRIMBEE_FLEXPROTECT + ", read 2026-12-26).",
        estimated=True),
    ProtectionConstant(
        id="return_hours", value=24.0, unit="hours",
        source="Estimate, and the page's default (the reader can move it): "
               "how long a node that comes back is out, from a reboot of "
               "minutes to a part that takes a day to arrive.",
        estimated=True),
)}

INTRO = L(
    standard=(
        "Three things the table above leaves out, priced on the same pool with "
        "the same chain: mirroring, which keeps whole copies instead of parity; "
        "neighborhoods, the failure domains OneFS splits a large pool into; and "
        "node outages that end with the node back, which the table counts as "
        "permanent. Every figure is the twin's estimate, rounded to one "
        "significant figure."
    ),
    novice=(
        "This part asks three more questions about the same cluster. What if "
        "each file were kept as whole copies on different nodes instead of "
        "pieces plus spares? What changes when a big cluster is split into "
        "smaller groups, so one broken node can only hurt its own group? And "
        "what if most stopped nodes are not really broken, just restarting, and "
        "come back with everything still on them? The answers are estimates, "
        "rounded hard."
    ),
    plain=(
        "Three more ways to look at the same cluster: keeping whole copies of "
        "each file (mirroring) instead of parity; splitting a big cluster into "
        "smaller groups called neighborhoods, so a failure only touches one "
        "group; and counting node outages that end with the node back instead "
        "of treating each one as lost for good. The figures are estimates, "
        "rounded to one significant figure."
    ),
    technical=(
        "Mirror policies 2x to 8x as k copies on k nodes; the pool split into "
        "OneFS neighborhoods and priced as independent groups; and node "
        "outages split into permanent ones (reprotected) and ones that end "
        "(node and data return, no reprotect). Same chain, same pool, same "
        "rounding to one significant figure."
    ),
    expert=(
        "kx mirror as node_chain(u=1, m=k-1, k_data=1); neighborhoods as "
        "independent chains, rates summed; transient outages as a third state "
        "count, loss on permanent units only. Estimates, one figure."
    ),
)

MIRROR_NOTE = L(
    standard=(
        "OneFS can mirror a whole file 2 to 8 times instead of striping it "
        "with parity; this is how it already keeps files of 128 KiB or less. "
        "The twin reads a mirror of k copies as surviving k − 1 failed drives "
        "or nodes, and its reprotect reads one copy, not a whole stripe, so it "
        "meets far fewer unreadable sectors. The price is space: 3x keeps a "
        "third of the raw capacity for data."
    ),
    novice=(
        "Mirroring means keeping complete copies of a file, each on a "
        "different node. Two copies survive one breakdown, three survive two, "
        "and so on up to eight. Rebuilding a lost copy only has to read one "
        "good copy, so there is less chance of hitting a spot on a disk that "
        "cannot be read. The cost is space: with three copies, only a third of "
        "the disks hold new data."
    ),
    plain=(
        "Mirroring keeps whole copies of a file on different nodes: k copies "
        "survive k − 1 broken drives or nodes. Rebuilding a copy reads one "
        "good copy instead of a whole stripe, so unreadable sectors matter "
        "less. It costs space: 3x leaves a third of the disks for data."
    ),
    technical=(
        "kx: k copies on k nodes, read here as tolerating k − 1 drives or "
        "nodes. A reprotect reads one unit per unit rebuilt (a stripe "
        "reprotect reads k_data), so the URE exposure per reprotect is "
        "smaller by the stripe's data width. Efficiency 1/k."
    ),
    expert=(
        "u=1, m=k−1, k_data=1. URE bits per reprotect = data held; "
        "efficiency 1/k. Tolerance k−1 is the twin's reading of 'mirrored "
        "over 2 to 8 nodes'."
    ),
)

NEIGHBORHOOD_NOTE = L(
    standard=(
        "OneFS keeps each file inside one disk pool, and groups disk pools into "
        "neighborhoods, so a failure can only cost the files of its own "
        "neighborhood. Stand-alone nodes such as the F-series split into two "
        "neighborhoods of 20 at the 40th node; chassis nodes (H- and A-series) "
        "split at the 20th, and into four of 10 at 40. Each neighborhood is "
        "priced on its own nodes, with its own stripe width and its own "
        "reprotect, and the pool loses data when any one of them does. Below "
        "the split the two figures are the same."
    ),
    novice=(
        "A very large cluster is split into smaller groups called "
        "neighborhoods. Each file lives inside one group, so when something "
        "breaks, only that group's files are at risk, and the group can only "
        "lose a file if several of its own parts break at once. Clusters of "
        "single nodes split at 40 nodes; clusters built from four-node boxes "
        "split at 20, and again at 40 so that the four nodes of one box sit in "
        "four different groups. Smaller clusters are one group, so nothing "
        "changes there."
    ),
    plain=(
        "Big clusters are split into neighborhoods: each file lives in one, "
        "so a failure only puts its own neighborhood's files at risk. Single "
        "nodes split at 40 into two groups of 20; four-node chassis split at "
        "20, then into four groups of 10 at 40. Each group is priced on its "
        "own, and the cluster loses data if any group does. Smaller clusters "
        "are one group and nothing changes."
    ),
    technical=(
        "Neighborhoods per OneFS's sizing rules (stand-alone: ideal 20, max "
        "39; chassis: ideal 10, max 19, four of 10 at 40 nodes). Each is an "
        "independent chain over its own nodes, stripe width min(u·n − m, 16) "
        "and reprotect parallelism; pool loss rate is the sum. A chassis "
        "failure, which takes up to four nodes at once, is not priced; the "
        "row says how many of a chassis's nodes share a neighborhood."
    ),
    expert=(
        "Independent chains per neighborhood, 1/MTTDL summed. Width and "
        "reprotect rate from the neighborhood's drives. Chassis (multi-node) "
        "events not in the chain."
    ),
)

TRANSIENT_NOTE = L(
    standard=(
        "The table above counts every node outage as a failure whose data must "
        "be rebuilt. An outage can also end: a node reboots, or waits for a part, "
        "and comes back with its drives. Here only a share of outages are "
        "permanent; the rest end after a set time. While a node is out its "
        "units cannot be read, but they are not lost, and a reprotect with no "
        "parity left is the only time an unreadable sector loses data. Both "
        "inputs are estimates with no published figure behind them."
    ),
    novice=(
        "When a node stops, the table above assumes it is gone for good, so "
        "its data has to be rebuilt elsewhere. That is not always what "
        "happens: the node may restart, or have a part replaced, and come back "
        "with everything still on its disks. This part says only some "
        "outages are for good, and the others last a set time. While a node "
        "is away its files can be slow or unreadable, but nothing is lost, "
        "and only a rebuild with no spare pieces left can be spoiled by a bad "
        "spot on a disk. How many outages are for good, and how long the "
        "others last, are guesses: nobody publishes them."
    ),
    plain=(
        "The table above treats every node outage as permanent. Some are not: "
        "the node restarts or gets a part and comes back with its data. Here "
        "only a share of outages need a rebuild; the rest end after a set "
        "time. A node that is out makes some data unreadable for a while, not "
        "lost. Both numbers are estimates; no one publishes them."
    ),
    technical=(
        "Node outages at the table's rate, split into permanent (reprotected, "
        "as before) and transient (node returns after the set hours, no "
        "reprotect). Loss counts permanent units only; reprotects pause while "
        "any stripe is unreadable; the URE term applies only with no parity "
        "left and nothing out. Share and duration are estimates."
    ),
    expert=(
        "CTMC over (a, c, b); loss iff u·a + b > m; reprotect gated on "
        "u(a+c) + b ≤ m; URE iff c = 0 and u·a + b = m. Permanent share and "
        "return time unsourced."
    ),
)

CAVEAT = L(
    standard=(
        "The twin's illustration, not a Dell durability figure. Dell says "
        "OneFS aims for an MTTDL of at least 5,000 years depending on the "
        "protection level. On the six-node pool this page opens with, Dell's "
        "default +2d:1n reaches that only when most node outages end and no "
        "sector is unreadable; with the datasheet's unreadable-sector ceiling "
        "as a real rate it does not, while policies that keep parity after a "
        "node failure, such as +2n and 3x, can. The chain still assumes every "
        "stripe touches every failed node and drive, prices neighborhoods as "
        "if they shared no rack, switch or power, and leaves out controllers, "
        "software, people and sites."
    ),
    novice=(
        "These are this page's own estimates, not Dell's figures. Dell says "
        "its software aims to go 5,000 years or more, on average, before "
        "losing any data. For the cluster this page opens with, Dell's usual "
        "setting, +2d:1n, gets there only if most stopped nodes come back and "
        "disks never fail to read a spot. With the disk maker's worst case "
        "for unreadable spots, it falls far short; settings that still have "
        "spare pieces after a node breaks can do much better. The page also "
        "leaves out software bugs, mistakes by people, anything that takes "
        "out a whole building, and a power or network fault that hits two "
        "groups of nodes at once."
    ),
    plain=(
        "Estimates, not Dell's figures. Dell aims for 5,000 years or more "
        "before data loss. On the pool this page opens with, Dell's default "
        "+2d:1n reaches that only when most node outages end and no sectors "
        "are unreadable; with the datasheet's worst case for unreadable "
        "sectors it falls short. Policies with parity left after a node "
        "failure can reach it. Software, people, whole-site events and faults "
        "shared by two neighborhoods are left out."
    ),
    technical=(
        "Not a Dell durability figure. Against Dell's stated aim of 5,000+ "
        "years, +2d:1n on the default pool gets there with a low permanent "
        "share and no URE term, and not with the 1e15 ceiling applied as a "
        "rate; policies with m > u can under either. Every stripe is assumed "
        "to touch every failed component; neighborhoods are independent (no "
        "shared rack, switch or power); controllers, software, operators and "
        "sites are out of scope."
    ),
    expert=(
        "Model, not Dell's 5,000-year aim. Bracket: URE at 1e15 ceiling vs "
        "none; u = m policies URE-bound. Full stripe overlap, independent "
        "neighborhoods; non-hardware causes excluded."
    ),
)

#: How data is lost, at five levels. The level-3 texts must differ from the
#: ones in ``protection.py``: leveling is keyed on that text, so a shared one
#: would change ``/api/protection`` at the other levels (test-pinned). They say
#: "redundancy", not "parity", because the mirror rows have none.
LOSS_WORDS = {
    "ure": L(
        novice=(
            "a repair with no spare copy or piece left hits a spot on a drive "
            "that cannot be read"
        ),
        plain="a repair with nothing spare left meets a sector it cannot read",
        standard=(
            "a reprotect with no redundancy left meets a sector it cannot read"
        ),
        technical="URE during a reprotect at zero remaining redundancy",
        expert="URE at zero redundancy",
    ),
    "ure-node": L(
        novice=(
            "one broken node uses up every spare copy or piece, and the repair "
            "then hits a spot on a drive that cannot be read"
        ),
        plain=(
            "one node failure uses up everything spare, and the repair then "
            "meets a sector it cannot read"
        ),
        standard=(
            "one node failure uses up all the redundancy, and its reprotect "
            "meets a sector it cannot read"
        ),
        technical="URE in the node reprotect: one node spends all m units (u = m)",
        expert="URE in node reprotect; u = m",
    ),
    "node": L(
        novice="one node too many breaks before the earlier breaks are repaired",
        plain="one node too many fails before the earlier failures are repaired",
        standard=(
            "one more node is lost before the earlier failures are "
            "reprotected, so the pool runs out of redundancy"
        ),
        technical="node failure beyond tolerance before reprotect completes",
        expert="node failure past tolerance",
    ),
    "drive": L(
        novice="one drive too many breaks before the earlier breaks are repaired",
        plain="one drive too many fails before the earlier failures are repaired",
        standard=(
            "one more drive fails before the earlier failures are "
            "reprotected, so the pool runs out of redundancy"
        ),
        technical="drive failure beyond tolerance before reprotect completes",
        expert="drive failure past tolerance",
    ),
}


def _loss_words(dominant: str, u: int, m: int) -> str:
    return LOSS_WORDS["ure-node" if dominant == "ure" and u == m else dominant]


def neighborhoods(nodes: int, style: str) -> list[int]:
    """Neighborhood sizes for a pool of ``nodes``, by OneFS's stated rules.

    Stand-alone: one neighborhood up to 39 nodes; from 40, twenty to a
    neighborhood with the last one growing ("(20, 39), (20, 20, 20)").
    Chassis: one up to 19; two, grown evenly ("(10, 10), (10, 11), (11, 11)
    ..."), from 20 to 39; four of 10 at 40. The page allows at most 40, so
    no rule past 40 nodes for chassis is needed or encoded.
    """
    if style == "stand-alone":
        if nodes < 40:
            return [nodes]
        k = nodes // 20
        return [20] * (k - 1) + [nodes - 20 * (k - 1)]
    if style == "chassis":
        k = 1 if nodes < 20 else 2 if nodes < 40 else 4
        base, extra = divmod(nodes, k)
        return [base + (1 if i < extra else 0) for i in range(k)]
    raise ValueError(f"unknown node style {style!r}")


def chassis_nodes_together(nodes: int, style: str) -> int | None:
    """How many of one chassis's four nodes share a neighborhood.

    The blog: below 20 nodes all four do; from 20, "OneFS places partner
    nodes in different neighborhoods" (two of each chassis's two pairs, so
    two); at 40, "each of the four nodes within a chassis will be placed in a
    separate neighborhood" (one). None for stand-alone nodes.
    """
    if style != "chassis":
        return None
    return 4 if nodes < 20 else 2 if nodes < 40 else 1


def _repair(nodes: int, drives_per_node: int, drive_tb: float, fill_pct: float,
            rate: float) -> tuple[float, float]:
    """``protection.repair_hours`` for any node count: drive and node hours."""
    fill = fill_pct / 100.0
    drive_mb = drive_tb * 1e6 * fill
    drives = nodes * drives_per_node
    drive_h = drive_mb / ((drives - 1) * rate) / 3600.0
    node_h = C("node_wait_h") + drive_mb * drives_per_node / (
        (drives - drives_per_node) * rate) / 3600.0
    return drive_h, node_h


def _schemes() -> list[tuple[str, str, int, int, int | None, str, bool]]:
    """(id, label, u, m, drive limit, tolerates, mirror) for every policy."""
    out = [(pid, pid, u, m, limit, tol, False) for pid, u, m, limit, tol in POLICIES]
    for k in MIRRORS:
        f = k - 1
        out.append((f"{k}x", f"{k}x mirror", 1, f, None,
                    f"{f} drive{'s' if f != 1 else ''} or {f} node{'s' if f != 1 else ''}",
                    True))
    return out


def _layout(nodes: int, drives_per_node: int, u: int, m: int, limit: int | None,
            mirror: bool) -> tuple[int, str | None]:
    """Data units per stripe on ``nodes`` nodes, and why not if it cannot be built."""
    if mirror:
        if nodes < m + 1:
            return 1, f"needs at least {m + 1} nodes"
        return 1, None
    data = min(u * nodes - m, int(C("max_data_units")))
    if data <= m:
        need = -(-(2 * m + 1) // u)
        return data, f"needs at least {need} nodes"
    if drives_per_node < u:
        return data, f"needs at least {u} drives per node"
    if nodes * drives_per_node <= (m if limit is None else limit):
        return data, "too few drives"
    return data, None


def _price(q: DurabilityQuery, nodes: int, u: int, m: int, limit: int | None,
           data: int, transient: bool) -> dict[str, float | str] | None:
    drive_h, node_h = _repair(nodes, q.drives_per_node, q.drive_tb, q.fill_pct,
                              q.reprotect_mbps_per_drive)
    common = dict(
        nodes=nodes, drives_per_node=q.drives_per_node, units_per_node=u,
        parity=m, data_units=data, drive_tb=q.drive_tb, fill=q.fill_pct / 100.0,
        afr_drive=C("drive_afr_pct") / 100.0, afr_node=q.node_afr_pct / 100.0,
        bits_per_error=C("ure_bits"), drive_repair_hours=drive_h,
        node_repair_hours=node_h, drive_limit=limit,
        stress=C("correlated_failure_factor"),
    )
    if transient:
        return transient_cluster_durability(
            **common, permanent_share=q.permanent_share_pct / 100.0,
            return_hours=q.return_hours)
    return cluster_durability(**common)


def _combine(parts: list[dict[str, float | str]]) -> dict[str, float]:
    """Independent groups: loss rates add, so 1/MTTDL adds."""
    out: dict[str, float] = {}
    for key in ("mttdl_years", "mttdl_years_no_ure"):
        out[key] = 1.0 / sum(1.0 / float(p[key]) for p in parts)
    return out


def _mirror_rows(q: DurabilityQuery) -> list[ProtectionRow]:
    rows: list[ProtectionRow] = []
    for pid, label, u, m, limit, tol, mirror in _schemes():
        if not mirror:
            continue
        data, why = _layout(q.nodes, q.drives_per_node, u, m, limit, True)
        base = dict(id=pid, label=label, tolerates=tol, default=False,
                    supported=why is None, why_not=why, units_per_node=1,
                    parity_units=m, data_units=1, efficiency_pct=100.0 / (m + 1))
        if why is not None:
            rows.append(ProtectionRow(**base))
            continue
        r = _price(q, q.nodes, u, m, limit, data, transient=False)
        if r is None:
            rows.append(ProtectionRow(**base))
            continue
        mttdl, clean = float(r["mttdl_years"]), float(r["mttdl_years_no_ure"])
        rows.append(ProtectionRow(
            **base, mttdl_years=mttdl, mttdl_years_no_ure=clean,
            mttdl_years_correlated=float(r["mttdl_years_correlated"]),
            p_loss_one_year=loss_probability(1, mttdl),
            p_loss_five_years=loss_probability(5, mttdl),
            p_loss_five_years_no_ure=loss_probability(5, clean),
            dominant=str(r["dominant"]),  # type: ignore[arg-type]
            dominant_text=_loss_words(str(r["dominant"]), u, m)))
    return rows


def _neighborhood_view(q: DurabilityQuery) -> NeighborhoodView:
    sizes = neighborhoods(q.nodes, q.node_style)
    rule = NEIGHBORHOOD_RULES[q.node_style]
    rows: list[NeighborhoodRow] = []
    for pid, _label, u, m, limit, _tol, mirror in _schemes():
        whole_data, whole_why = _layout(q.nodes, q.drives_per_node, u, m, limit, mirror)
        parts: list[dict[str, float | str]] = []
        why: str | None = None
        width = None
        for n in sizes:
            data, w = _layout(n, q.drives_per_node, u, m, limit, mirror)
            if w is not None:
                why = f"each neighborhood {w}"
                break
            r = _price(q, n, u, m, limit, data, transient=False)
            if r is None:
                why = "cannot be priced"
                break
            parts.append(r)
            width = data if width is None else min(width, data)
        whole = None if whole_why is not None else _price(
            q, q.nodes, u, m, limit, whole_data, transient=False)
        if why is not None or not parts:
            rows.append(NeighborhoodRow(id=pid, supported=False, why_not=why or whole_why))
            continue
        both = _combine(parts)
        rows.append(NeighborhoodRow(
            id=pid, supported=True, data_units=width,
            mttdl_years=both["mttdl_years"],
            mttdl_years_no_ure=both["mttdl_years_no_ure"],
            p_loss_five_years=loss_probability(5, both["mttdl_years"]),
            one_group_mttdl_years=None if whole is None else float(whole["mttdl_years"]),
            one_group_mttdl_years_no_ure=None if whole is None
            else float(whole["mttdl_years_no_ure"]),
        ))
    return NeighborhoodView(
        node_style=q.node_style, sizes=sizes, split=len(sizes) > 1,
        ideal_size=rule["ideal"], maximum_size=rule["maximum"],
        chassis_nodes_together=chassis_nodes_together(q.nodes, q.node_style),
        note=NEIGHBORHOOD_NOTE, rows=rows)


def _transient_view(q: DurabilityQuery) -> TransientView:
    rows: list[TransientRow] = []
    for pid, _label, u, m, limit, _tol, mirror in _schemes():
        data, why = _layout(q.nodes, q.drives_per_node, u, m, limit, mirror)
        if why is not None:
            rows.append(TransientRow(id=pid, supported=False, why_not=why))
            continue
        t = _price(q, q.nodes, u, m, limit, data, transient=True)
        p = _price(q, q.nodes, u, m, limit, data, transient=False)
        if t is None or p is None:
            rows.append(TransientRow(id=pid, supported=False, why_not="cannot be priced"))
            continue
        mttdl, clean = float(t["mttdl_years"]), float(t["mttdl_years_no_ure"])
        rows.append(TransientRow(
            id=pid, supported=True,
            mttdl_years=mttdl, mttdl_years_no_ure=clean,
            p_loss_five_years=loss_probability(5, mttdl),
            p_loss_five_years_no_ure=loss_probability(5, clean),
            permanent_mttdl_years=float(p["mttdl_years"]),
            permanent_mttdl_years_no_ure=float(p["mttdl_years_no_ure"]),
            unavailable_hours_per_year=float(t["unavailable_share"]) * 8760.0,
            dominant=str(t["dominant"]),  # type: ignore[arg-type]
            dominant_text=_loss_words(str(t["dominant"]), u, m),
        ))
    return TransientView(
        permanent_share_pct=q.permanent_share_pct, return_hours=q.return_hours,
        note=TRANSIENT_NOTE, rows=rows)


def durability(q: DurabilityQuery) -> DurabilityResponse:
    """The three views for one pool."""
    return DurabilityResponse(
        scenario=q, intro=INTRO, default_policy=DEFAULT_POLICY,
        mirror_note=MIRROR_NOTE, mirrors=_mirror_rows(q),
        neighborhoods=_neighborhood_view(q), transient=_transient_view(q),
        constants=[*CONSTANTS.values(), *EXTRA_CONSTANTS.values()],
        caveat=CAVEAT,
    )


def pool_of(q: DurabilityQuery) -> ProtectionQuery:
    """The explorer's query for the same pool (used by the tests)."""
    return ProtectionQuery(
        nodes=q.nodes, drives_per_node=q.drives_per_node, drive_tb=q.drive_tb,
        fill_pct=q.fill_pct, node_afr_pct=q.node_afr_pct,
        reprotect_mbps_per_drive=q.reprotect_mbps_per_drive)
