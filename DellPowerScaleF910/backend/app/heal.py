"""Can a node pool lose a node and heal? (DCI-319.) Pure data from the trace.

The trace says how full each pool is. This module asks the next question:
if one node of a pool fails, is there room on the survivors to rebuild what
it held at the same protection? Data stays readable either way, which is
what the ``:1n`` in +2d:1n buys. Re-protection is the part that needs space.

At the twin's own bound a pool of N nodes with raw space R gives
``R (N - 1) / N`` usable. Lose a node and the raw space is ``R (N - 1) / N``
and the fraction is that of N - 1 nodes, ``(N - 2) / (N - 1)``, so the
usable space left is ``R (N - 2) / N``: the **heal line**. As a share of
what was usable before it is ``(N - 2) / (N - 1)``: one half for three
nodes, two thirds for four.

Nothing here is on the trace: ``GET /api/heal`` serves it, so the default
trace and its golden stay byte-identical. Every figure is the twin's
derivation and a best case (no metadata, no reserve, no real OneFS layout).
What Dell's pages say is quoted in ``SOURCES`` with the page it came from.
"""

from __future__ import annotations

from .engine import (
    MAX_WIDENING_NODES,
    MIN_NODES_PER_POOL,
    heal_line_tb,
    usable_fraction,
)
from .leveling import L
from .models import (
    ExpandState,
    HealResponse,
    HealSource,
    HealStep,
    HealTableRow,
    PoolHeal,
    PoolState,
)

#: The pool sizes the table compares (the spec's rows).
TABLE_NODES = (3, 4, 5, 7, 10)

#: Dell: the default for new clusters is Virtual Hot Spare "enabled with one
#: virtual drive" (Storage Tiering with Dell PowerScale SmartPools).
VHS_DEFAULT_DRIVES = 1

#: Dell: "To better protect smaller clusters (containing 3 to 7 nodes) we
#: recommend that you maintain 15 to 20% free space." (OneFS Best Practices.)
DELL_SMALL_CLUSTER_NODES = (3, 7)
DELL_SMALL_CLUSTER_FREE = (0.15, 0.20)

HA_URL = "https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas"
SMARTPOOLS_URL = "https://www.dell.com/en-us/infohub/articles/storage-tiering-with-dell-powerscale-smartpools"
BEST_PRACTICES_URL = "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices"

SOURCES = [
    HealSource(
        label="Dell: PowerScale OneFS Best Practices",
        url=BEST_PRACTICES_URL,
        quote=(
            "To better protect smaller clusters (containing 3 to 7 nodes) we "
            "recommend that you maintain 15 to 20% free space. A full "
            "smartfail of a node in smaller clusters may require more than "
            "one node's worth of space."
        ),
        settles=(
            "Dell says a small cluster may need more than one node's worth "
            "of free space to absorb a node. It gives no formula; the heal "
            "line is the twin's."
        ),
    ),
    HealSource(
        label="Dell: Storage Tiering with PowerScale SmartPools",
        url=SMARTPOOLS_URL,
        quote=(
            "The default for new clusters is for VHS to have both Reduce "
            "amount of available space and Deny new data writes enabled "
            "with one virtual drive."
        ),
        settles=(
            "The default reserve is one drive per node pool, sized for a "
            "drive failure, not a node. It is space re-protection may use, "
            "so the twin does not subtract it from the heal line."
        ),
    ),
    HealSource(
        label="Dell: High Availability and Data Protection with PowerScale",
        url=HA_URL,
        quote=(
            "OneFS will not write files at less than the desired protection "
            "level. However, the BAM will attempt to use an equivalent "
            "mirrored layout if there is an insufficient stripe width to "
            "support a particular forward error correction (FEC) protection "
            "level."
        ),
        settles=(
            "A pool left with two nodes may be laid out as mirrors, not a "
            "stripe. The page gives no capacity for that case, so the "
            "three-node row is the twin's bound and may be too generous."
        ),
    ),
]

TITLE = "Can this pool lose a node?"

EXPLANATION = L(
    novice=(
        "Each pool keeps spare information, called parity, so that if one "
        "of its nodes breaks, every file can still be read. That part is "
        "safe. The harder part comes next. The cluster wants to rebuild "
        "what the broken node held onto the nodes that are left, so that a "
        "second failure would not lose anything. That rebuild needs empty "
        "space, and the nodes that are left are one fewer than before. The "
        "tick on each pool's bar marks how full the pool can be and still "
        "have room for the rebuild. We call it the heal line. A small pool "
        "has to keep more of itself empty: with three nodes the line is at "
        "half, with four it is at two thirds. This twin worked the line out "
        "itself from the way the pool protects files. It is not a Dell "
        "figure, and the real line is lower, because the twin leaves out "
        "space the system keeps for itself."
    ),
    plain=(
        "A pool protected at +2d:1n can lose one node and still serve every "
        "file. What it may not be able to do is re-protect: rebuild the "
        "lost node's share on the nodes that remain. They are one fewer, "
        "so there is less raw space and a smaller share of it holds file "
        "data. The tick on each pool's bar is the heal line, the most file "
        "data the pool can hold and still re-protect after losing a node. "
        "For three nodes it is half of the usable space, for four it is "
        "two thirds. The line is this twin's own arithmetic, not Dell's, "
        "and it is a best case."
    ),
    standard=(
        "At +2d:1n a pool survives a node loss, but re-protecting needs "
        "room on the survivors. With the twin's bound, a pool of N nodes "
        "and raw space R has R(N-1)/N usable; after a loss it has R(N-2)/N. "
        "That second figure is the heal line: file data above it cannot be "
        "re-protected until the node is replaced, and a second node "
        "failure in that state loses data. As a share of usable space the "
        "line is (N-2)/(N-1), so the smallest pool must keep the most "
        "free. It is the twin's derivation and a best case: metadata, "
        "reserve space and the layout OneFS really picks all lower it."
    ),
    technical=(
        "Heal line = R(N-2)/N, i.e. (N-2)/(N-1) of the usable R(N-1)/N: "
        "the twin's +2d:1n bound applied to N-1 nodes. Above it the pool "
        "runs degraded after a node loss until hardware is replaced. "
        "Three nodes: 50%; four: 66.7%. A three-node pool's survivors are "
        "two, under the pool minimum, where Dell says OneFS may fall back "
        "to a mirrored layout and gives no capacity. Dell's default "
        "Virtual Hot Spare is one drive, sized for drive loss; it is not "
        "subtracted. Twin's derivation, best case."
    ),
    expert=(
        "Heal line R(N-2)/N, share (N-2)/(N-1) of usable: 50% at N=3, "
        "66.7% at N=4. Twin's bound at N-1 nodes; best case, no metadata "
        "or reserve. N=3 leaves two nodes, mirrored fallback, capacity "
        "unstated by Dell."
    ),
)

DERIVATION = (
    "The heal line and every figure beside it are this twin's arithmetic "
    "from its own +2d:1n bound, not Dell figures. Dell's sentences are "
    "quoted under the table with the page each came from."
)


def heal_share(nodes: int) -> float:
    """Heal line as a share of usable space, (N - 2) / (N - 1); 0 under the
    pool minimum."""
    if nodes < MIN_NODES_PER_POOL:
        return 0.0
    return (nodes - 2) / (nodes - 1)


def _capped_fraction(nodes: int) -> float:
    """``usable_fraction`` with the stripe held at 16+2 past nine nodes."""
    return usable_fraction(min(nodes, MAX_WIDENING_NODES))


def capped_heal_share(nodes: int) -> float:
    """The heal share if the stripe stops widening at ``MAX_WIDENING_NODES``.

    Usable before is R f(N) and after is R (N-1)/N f(N-1), with f capped.
    Equal to ``heal_share`` up to nine nodes; 90% at ten, not 88.9%.
    """
    if nodes < MIN_NODES_PER_POOL:
        return 0.0
    return ((nodes - 1) / nodes) * _capped_fraction(nodes - 1) / _capped_fraction(nodes)


def heal_table() -> list[HealTableRow]:
    return [
        HealTableRow(
            nodes=n,
            heal_share_percent=round(100 * heal_share(n), 1),
            capped_share_percent=round(100 * capped_heal_share(n), 1),
            survivors=n - 1,
            survivors_below_pool_minimum=n - 1 < MIN_NODES_PER_POOL,
        )
        for n in TABLE_NODES
    ]


def pool_heal(pool: PoolState) -> PoolHeal:
    """The heal figures for one pool state. An unprovisioned group holds no
    data and has no line."""
    n = len(pool.node_ids)
    if not pool.provisioned:
        return PoolHeal(
            pool_id=pool.id, model=pool.model, nodes=n, provisioned=False,
            raw_tb=pool.raw_tb, usable_tb=0.0, used_tb=pool.used_tb,
            raw_after_tb=0.0, heal_line_tb=0.0, heal_line_percent=0.0,
            heal_margin_tb=0.0, can_heal=None, survivors=max(n - 1, 0),
            survivors_below_pool_minimum=True,
            vhs_reserve_tb=0.0, writes_denied_above_tb=0.0,
        )
    line = heal_line_tb(pool.raw_tb, n)
    reserve = round(VHS_DEFAULT_DRIVES * pool.drive_tb, 2)
    lo_n, hi_n = DELL_SMALL_CLUSTER_NODES
    band = lo_n <= n <= hi_n
    low_free, high_free = DELL_SMALL_CLUSTER_FREE
    return PoolHeal(
        pool_id=pool.id,
        model=pool.model,
        nodes=n,
        provisioned=True,
        raw_tb=pool.raw_tb,
        usable_tb=pool.usable_tb,
        used_tb=pool.used_tb,
        raw_after_tb=round(pool.raw_tb * (n - 1) / n, 2),
        heal_line_tb=line,
        heal_line_percent=round(100 * line / pool.usable_tb, 1),
        heal_margin_tb=round(line - pool.used_tb, 2),
        can_heal=pool.used_tb <= line,
        survivors=n - 1,
        survivors_below_pool_minimum=n - 1 < MIN_NODES_PER_POOL,
        vhs_reserve_tb=reserve,
        writes_denied_above_tb=round((pool.raw_tb - reserve) * usable_fraction(n), 2),
        dell_free_band_low_tb=round(pool.usable_tb * (1 - high_free), 2) if band else None,
        dell_free_band_high_tb=round(pool.usable_tb * (1 - low_free), 2) if band else None,
    )


def _reading(worst: PoolHeal, pools: list[PoolHeal]) -> str:
    """One sentence or two on the step, quoting the figures just computed."""
    m = worst.heal_margin_tb
    name = f"{worst.model} pool"
    small = [p for p in pools if p.provisioned and p.survivors_below_pool_minimum]
    tail_std = (
        f" The {small[0].model} pool would be left with two nodes, under "
        "the three-node minimum; its line is the twin's bound and may be "
        "too generous."
        if small else ""
    )
    tail_nov = (
        f" The {small[0].model} pool would be down to two nodes, fewer "
        "than a pool is allowed to start with, so its line is the least "
        "certain figure here."
        if small else ""
    )
    if m < 0:
        over = round(-m, 2)
        return L(
            novice=(
                f"The {name} holds {worst.used_tb} TB of files. If one of its "
                f"{worst.nodes} nodes broke, the nodes left could protect only "
                f"{worst.heal_line_tb} TB. That is {over} TB too little. Every "
                "file could still be read, but the pool could not rebuild its "
                "protection until the node was replaced, and a second broken "
                "node in that time would lose files." + tail_nov
            ),
            plain=(
                f"The {name} holds {worst.used_tb} TB and its heal line is "
                f"{worst.heal_line_tb} TB, so it is {over} TB over. After a "
                "node loss it would stay readable but could not re-protect "
                "until the node was replaced." + tail_nov
            ),
            standard=(
                f"The {name} is {over} TB over its heal line: {worst.used_tb} "
                f"TB used against {worst.heal_line_tb} TB "
                f"({worst.heal_line_percent}% of usable). A node loss would "
                "leave it readable and degraded until the node is replaced; "
                "a second node failure then loses data." + tail_std
            ),
            technical=(
                f"{name}: {worst.used_tb} TB used, heal line "
                f"{worst.heal_line_tb} TB ({worst.heal_line_percent}%), margin "
                f"-{over} TB. Cannot re-protect after a node loss." + tail_std
            ),
            expert=(
                f"{name} {over} TB over heal line {worst.heal_line_tb} TB: "
                "no re-protect after node loss."
            ),
        )
    return L(
        novice=(
            f"Every pool has room to rebuild after losing a node. The "
            f"tightest is the {name}: it holds {worst.used_tb} TB and could "
            f"still protect {worst.heal_line_tb} TB with one node gone, "
            f"which leaves {m} TB to spare." + tail_nov
        ),
        plain=(
            f"Every pool is under its heal line. The tightest is the {name}, "
            f"at {worst.used_tb} TB against a line of {worst.heal_line_tb} "
            f"TB, {m} TB under." + tail_nov
        ),
        standard=(
            f"Every pool can re-protect after a node loss. The least margin "
            f"is the {name}'s: {worst.used_tb} TB used, heal line "
            f"{worst.heal_line_tb} TB ({worst.heal_line_percent}% of usable), "
            f"{m} TB under." + tail_std
        ),
        technical=(
            f"All pools under their heal lines. Least margin: {name}, "
            f"{worst.used_tb} of {worst.heal_line_tb} TB "
            f"({worst.heal_line_percent}%), +{m} TB." + tail_std
        ),
        expert=(
            f"All pools heal. Least margin {name}: +{m} TB under "
            f"{worst.heal_line_tb} TB."
        ),
    )


def heal_step(state: ExpandState) -> HealStep:
    pools = [pool_heal(p) for p in state.node_pools]
    live = [p for p in pools if p.provisioned]
    worst = min(live, key=lambda p: p.heal_margin_tb)
    return HealStep(
        step=state.step,
        phase=state.phase,
        pools=pools,
        worst_pool_id=worst.pool_id,
        worst_margin_tb=worst.heal_margin_tb,
        all_can_heal=all(p.can_heal for p in live),
        reading=_reading(worst, pools),
    )


def heal_report(scenario_id: str, trace: list[ExpandState]) -> HealResponse:
    """The heal line on every step of ``trace``. Reads the trace; changes
    nothing in it."""
    return HealResponse(
        scenario_id=scenario_id,
        title=TITLE,
        protection="+2d:1n",
        explanation=EXPLANATION,
        derivation=DERIVATION,
        table=heal_table(),
        steps=[heal_step(s) for s in trace],
        sources=SOURCES,
    )
