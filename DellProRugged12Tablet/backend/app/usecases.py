"""Use-case build sheets for the Pro Rugged 12 Tablet twin. Every
``category_id``/``option_id`` resolves against catalog.py (tests/test_catalog.py).
Both deployments are representative, not reported customers, and their
numbers are the twin's own arithmetic."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="pipeline-inspector",
        title="A pipeline inspector on a summer route",
        summary="Readable maps in full sun matter more than a fast export.",
        narrative=[
            L(
                novice=(
                    "Picture a typical inspector walking a pipeline route in July. "
                    "Most of the day is out in the open, with the tablet showing "
                    "maps and a checklist. If the screen cannot be read in the "
                    "glare, the work stops. If the processor runs a little slower "
                    "for an hour, nobody notices."
                ),
                standard=(
                    "A representative inspector walks a route in summer sun with "
                    "maps and a checklist open. A screen that cannot be read stops "
                    "the work; a processor running at 8 W instead of 12 W for an "
                    "hour does not."
                ),
                expert="Readability-bound workload: screen-first in sun.",
            ),
            (
                "Under screen-first, the twin's sun stretch keeps 1,149 nits and an "
                "ambient contrast ratio of 3, and the processor drops to about "
                "8.2 W. The shell sits at the skin limit either way."
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="ultra5-236v", qty=1,
                        rationale="The sun, not the chip, sets the watts outdoors."),
            UseCaseItem(category_id="display", option_id="panel-1200", qty=1,
                        rationale="Readable in direct sun only near full brightness."),
            UseCaseItem(category_id="batteries", option_id="two-packs", qty=1,
                        rationale="The afternoon draws more than one 35.6 Wh pack."),
        ],
        outcomes=[
            Stat(label="Processor watts in sun (screen-first)", value="about 8.2 W of 12 W"),
            Stat(label="Screen in sun", value="1,149 nits, ACR 3.0"),
        ],
    ),
    UseCase(
        id="field-survey-processing",
        title="A survey crew that processes photos on site",
        summary="Compute matters, so work the heavy jobs in the shade or the truck.",
        narrative=[
            (
                "A representative survey crew stitches photos on the tablet before "
                "leaving a site. Under clock-first the processor keeps its watts in "
                "the sun but the screen dims to about 520 nits, an ambient contrast "
                "ratio of 1.9: fast, and hard to read."
            ),
            (
                "The twin's shade stretch binds nothing at all, so the cheaper fix "
                "is not a policy but a place: run the heavy job out of the sun."
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="ultra5-236v", qty=1,
                        rationale="Photo stitching wants every watt it can get."),
            UseCaseItem(category_id="bays", option_id="top-bay", qty=1,
                        rationale="A wired uplink for the finished set."),
            UseCaseItem(category_id="batteries", option_id="two-packs", qty=1,
                        rationale="Heavy jobs drain one pack quickly."),
        ],
        outcomes=[
            Stat(label="Screen in sun (clock-first)", value="about 520 nits, ACR 1.9"),
            Stat(label="Shade", value="nothing binds"),
        ],
    ),
]
