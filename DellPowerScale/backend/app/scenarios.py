"""The selectable traces and the protection-cost answer (DCI-394).

Pure. ``expand`` is the default trace, exactly as ``GET /api/namespace``
answered before scenarios existed. ``reprotect`` is the same expansion with
existing files rewritten at the six-node layout. Which of the two a real
cluster does is not settled by the Dell paper read for this work, so the
copy claims neither (``overhead.RESTRIPE_NOTE``).
"""

from __future__ import annotations

from .engine import _states, simulate, trace_steps
from .leveling import L
from .models import (
    NamespaceState,
    OverheadExpansion,
    OverheadLedgerRow,
    OverheadResponse,
    OverheadTableRow,
    Scenario,
    SourceLink,
)
from .overhead import (
    GUIDE_NOTE,
    HOURS_NOTE,
    INTRO,
    JOB_ENGINE_URL,
    OVERHEAD_URL,
    PROTECTION,
    REPROTECT_BLOG_URL,
    RESTRIPE_NOTE,
    TABLE,
    LedgerRow,
    expansion,
    ledger,
)

HAPPY = "expand"
REPROTECT = "reprotect"

SOURCES = [
    SourceLink(
        label="Dell Info Hub, Unstructured Data Quick Tips: OneFS Protection "
              "Overhead (the +2d:1n layouts and percentages; read 2026-12-18)",
        url=OVERHEAD_URL),
    SourceLink(
        label="Dell Info Hub, PowerScale OneFS Job Engine (MultiScan and "
              "AutoBalance after a node joins; read 2026-12-18)",
        url=JOB_ENGINE_URL),
    SourceLink(
        label="Nick Trimbee, OneFS Re-protection and Cluster Expansion, 2020 "
              "(a Dell engineer's own blog, not a Dell page; read 2026-12-18)",
        url=REPROTECT_BLOG_URL),
]

SCENARIOS: list[Scenario] = [
    Scenario(
        id=HAPPY,
        title="Grow from four nodes to six",
        kind="happy",
        summary=L(
            standard=(
                "The trace as it has always played. Two nodes join, raw "
                "capacity goes from 400 TB to 600 TB, and used falls from "
                "81% to 54%. That 54% is what the cluster shows if every "
                "file keeps the layout it was written with at four nodes."
            ),
            novice=(
                "The story this page has always told. Two more nodes join. "
                "The total disk goes from 400 TB to 600 TB, and the share "
                "in use drops from 81% to 54%. The 54% assumes the files "
                "that were already there stay stored the way they were "
                "when there were four nodes."
            ),
            plain=(
                "The original trace. Two nodes join, raw capacity grows "
                "from 400 TB to 600 TB and used falls from 81% to 54%. "
                "The 54% assumes existing files keep their four-node "
                "layout."
            ),
            technical=(
                "The default trace: 4 to 6 nodes, 400 TB to 600 TB raw, "
                "81% to 54% used. The 54% is 324 TB on disk unchanged, so "
                "existing files remain at 6 + 2."
            ),
            expert=(
                "Default trace. 400 TB to 600 TB raw, 81% to 54%; existing "
                "files stay 6 + 2."
            ),
        ),
        hero="324 TB of 600 TB, 54%",
        sources=SOURCES,
    ),
    Scenario(
        id=REPROTECT,
        title="Six nodes, same data: why did the cluster get emptier?",
        kind="what-if",
        summary=L(
            standard=(
                "The same expansion, with the files written at four nodes "
                "rewritten at the six-node layout. Nothing is deleted, yet "
                "the same 243 TB of files goes from 324 TB of raw space to "
                "291.6 TB, because a 10 + 2 stripe spends a sixth on "
                "protection where 6 + 2 spends a quarter. The price is a "
                "longer background job."
            ),
            novice=(
                "The same story, with one change: the files that were "
                "already there are rewritten in the six-node pattern. "
                "Nobody deletes anything. The same 243 TB of files went "
                "from taking 324 TB of disk to taking 291.6 TB. The reason "
                "is that with six nodes only 2 pieces in every 12 are "
                "protection, where with four nodes it was 2 in every 8. "
                "The cost is a background job that runs for longer."
            ),
            plain=(
                "The same expansion, but existing files are rewritten at "
                "the six-node layout. Nothing is deleted. The 243 TB of "
                "files drops from 324 TB on disk to 291.6 TB, because "
                "10 + 2 spends a sixth of the space on protection and "
                "6 + 2 spends a quarter. It costs a longer background job."
            ),
            technical=(
                "Expansion with reprotection: existing files move from "
                "6 + 2 to 10 + 2. 243 TB of file data, 324 TB to 291.6 TB "
                "on disk, 32.4 TB reclaimed with no deletion, at the cost "
                "of rewriting every stripe."
            ),
            expert=(
                "Expansion plus reprotect, 6 + 2 to 10 + 2: 324 TB to "
                "291.6 TB on disk for the same 243 TB of files."
            ),
        ),
        hero="291.6 TB of 600 TB, 48.6%",
        sources=SOURCES,
    ),
]


def trace_for(scenario: str) -> list[NamespaceState]:
    return simulate(reprotect_after_expand=scenario == REPROTECT)


def _row(r: LedgerRow) -> OverheadLedgerRow:
    return OverheadLedgerRow(
        step=r.step, nodes=r.nodes, raw_tb=r.raw_tb,
        layout_data=r.layout.data if r.layout else None,
        layout_fec=r.layout.fec if r.layout else None,
        usable_tb=round(r.usable_tb, 3), file_tb=round(r.file_tb, 3),
        on_disk_tb=round(r.on_disk_tb, 3), used_percent=round(r.used_percent, 3),
        protection_tb=round(r.protection_tb, 3),
        stale_file_tb=round(r.stale_file_tb, 3),
        holds_as_laid_out_tb=round(r.holds_as_laid_out_tb, 3),
        reprotected=r.reprotected,
    )


def overhead_response() -> OverheadResponse:
    steps = trace_steps(_states())
    grew = next(i for i in range(1, len(steps)) if steps[i].nodes > steps[i - 1].nodes > 0)
    e = expansion(steps[grew - 1], steps[grew])
    return OverheadResponse(
        protection=PROTECTION, intro=INTRO, guide_note=GUIDE_NOTE,
        restripe_note=RESTRIPE_NOTE, hours_note=HOURS_NOTE,
        table=[
            OverheadTableRow(
                nodes=n, data_units=d, fec_units=f, dell_overhead=pct,
                usable_share_pct=round(100.0 * d / (d + f), 2))
            for n, (d, f, pct) in TABLE.items()
        ],
        ledgers={
            HAPPY: [_row(r) for r in ledger(steps)],
            REPROTECT: [_row(r) for r in ledger(steps, reprotect=True)],
        },
        expansion=OverheadExpansion(
            old_nodes=e.old_nodes, new_nodes=e.new_nodes,
            old_layout=e.old_layout.text, new_layout=e.new_layout.text,
            raw_before_tb=e.raw_before_tb, raw_after_tb=e.raw_after_tb,
            usable_before_tb=round(e.usable_before_tb, 3),
            usable_after_tb=round(e.usable_after_tb, 3),
            usable_if_layout_stayed_tb=round(e.usable_if_layout_stayed_tb, 3),
            file_tb=round(e.file_tb, 3),
            kept_on_disk_tb=round(e.kept_on_disk_tb, 3),
            kept_percent=round(e.kept_percent, 3),
            reprotected_on_disk_tb=round(e.reprotected_on_disk_tb, 3),
            reprotected_percent=round(e.reprotected_percent, 3),
            freed_tb=round(e.freed_tb, 3), moved_tb=round(e.moved_tb, 3),
            rewritten_tb=round(e.rewritten_tb, 3),
            write_ratio=round(e.write_ratio, 3),
            moved_hours=round(e.moved_hours, 2),
            rewritten_hours=round(e.rewritten_hours, 2),
            assumed_gb_per_s=e.gb_per_s,
        ),
        sources=SOURCES,
    )
