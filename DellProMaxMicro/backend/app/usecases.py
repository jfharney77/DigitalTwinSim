"""Use-case build sheets for the Pro Max Micro twin. Every ``category_id`` /
``option_id`` resolves against catalog.py. Both are representative, and their
numbers are the twin's own arithmetic."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="architect-renders",
        title="An architect rendering behind the monitor",
        summary="Keep the default brick: nothing in the ledger runs short.",
        narrative=[
            L(
                novice=(
                    "Picture a typical small architecture studio where every desk has a "
                    "workstation mounted behind the monitor. Renders run several times a day, "
                    "with the processor and the graphics card both busy. With the standard "
                    "280-watt brick the machine never asks for more than the brick can give."
                ),
                standard=(
                    "A representative studio mounts the workstation behind each monitor and "
                    "renders several times a day with both chips busy. On the 280 W adapter "
                    "the ledger peaks at 215.5 W, so nothing is given back; the shared air "
                    "trims the processor's burst by 9.5 W, and that is the only limit seen."
                ),
                expert="280 W: over 0; burst heat-capped at 111.5 W.",
            ),
            "The trace to watch is render-280: over budget reads 0 on every step.",
        ],
        config=[
            UseCaseItem(category_id="adapter", option_id="adapter-280", qty=1,
                        rationale="Leaves 64.5 W of headroom at the render's peak."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-4000-sff", qty=1,
                        rationale="70 W and 24 GB for the viewport and the render."),
            UseCaseItem(category_id="memory-storage", option_id="mem-96", qty=1,
                        rationale="Large scenes."),
        ],
        outcomes=[
            Stat(label="Peak adapter draw", value="215.5 W of 280 W"),
            Stat(label="Processor watts given back", value="0"),
        ],
    ),
    UseCase(
        id="hot-desk-small-brick",
        title="A hot desk with the smaller brick and a phone charging",
        summary="The 180 W what-if: the ports and the burst compete for the same watts.",
        narrative=[
            (
                "A representative hot desk ships with the 180 W adapter and a laptop and a "
                "phone charging from the front ports. Dell's page does not say whether the "
                "180 W adapter is sold with the RTX PRO 4000 SFF, so this is the twin's "
                "what-if."
            ),
            (
                "In the ports-loaded run the burst asks 57.5 W beyond the rating and the "
                "processor gives back 46.5 W; even after the burst the card gives back 11 W "
                "for the rest of the render, because the processor is already at PL1."
            ),
        ],
        config=[
            UseCaseItem(category_id="adapter", option_id="adapter-180", qty=1,
                        rationale="The option the what-if tests."),
            UseCaseItem(category_id="graphics", option_id="rtx-pro-4000-sff", qty=1,
                        rationale="The 70 W card that has no burst to give."),
            UseCaseItem(category_id="processor", option_id="ultra5-235", qty=1,
                        rationale="65 W base, 121 W burst."),
        ],
        outcomes=[
            Stat(label="Processor given back in the burst", value="46.5 W"),
            Stat(label="Card given back, sustained", value="11 W"),
        ],
    ),
]
