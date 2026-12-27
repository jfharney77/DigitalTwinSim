"""The six claims side by side: what each is in watts, what configuration it
came from, and how far a model shared between the two machines gets. Pure."""

from __future__ import annotations

from .leveling import L
from .models import CompareResponse, ComparedClaim, Finding, RatioSplit, SourceLink
from .power import (
    CLAIM_NITS, LCD_W_PER_M2_NIT, OLED_W_PER_M2_NIT, area_alone_needed_w,
    claim_for, claim_watts, panel_watts, remainder_watts, shared_platform_watts,
)
from .profiles import (
    BATTERY_WH, CLAIMS, CONFLICTS, NOT_PUBLISHED, PROCESSOR_NAMES, PROFILES, SOURCES,
)

WORKLOAD_NAMES = {
    "productivity": "productivity", "streaming": "streaming", "video": "local video",
}


def source(key: str) -> SourceLink:
    label, url = SOURCES[key]
    return SourceLink(label=label, url=url)


def _claims() -> list[ComparedClaim]:
    out = []
    for c in CLAIMS:
        watts = claim_watts(c["hours"])
        panel = panel_watts(c["machine"], "lcd", CLAIM_NITS, c["workload"])
        shared = shared_platform_watts(c["workload"], c["processor"])
        model = None if shared is None else shared + panel
        out.append(ComparedClaim(
            machine=c["machine"],
            name=PROFILES[c["machine"]]["name"],
            workload=c["workload"],
            hours=c["hours"],
            claim_watts=watts,
            processor=PROCESSOR_NAMES[c["processor"]],
            memory=c["memory"], storage=c["storage"], test=c["test"],
            conditions=f"FHD, {CLAIM_NITS} nits, wireless on, April 2026",
            panel_estimate_watts=round(panel, 3),
            platform_remainder_watts=round(remainder_watts(c), 3),
            shared_model_watts=None if model is None else round(model, 3),
            residual_percent=None if model is None else round((model / watts - 1) * 100, 1),
            source=source("blog"),
        ))
    return out


def _ratios() -> list[RatioSplit]:
    out = []
    for m in PROFILES:
        stream = claim_for(m, "streaming")
        prod = claim_for(m, "productivity")
        out.append(RatioSplit(
            machine=m, name=PROFILES[m]["name"],
            streaming_hours=stream["hours"], productivity_hours=prod["hours"],
            ratio=round(stream["hours"] / prod["hours"], 2),
        ))
    return out


def compare() -> CompareResponse:
    a_s, b_s = claim_for("ds14260", "streaming"), claim_for("ds16260", "streaming")
    a_p, b_p = claim_for("ds14260", "productivity"), claim_for("ds16260", "productivity")
    streaming_factor = b_s["hours"] / a_s["hours"]
    productivity_factor = a_p["hours"] / b_p["hours"]
    needed = area_alone_needed_w()
    findings = [
        Finding(id="streaming", title="Streaming: same processor, the bigger screen lasts longer", text=L(
            standard=(
                "Both streaming claims name a Core Ultra 7 355, FHD, 16 GB "
                "and 150 nits. The named differences are the screen size and "
                "the SSD (512 GB against 1 TB). The 16S lasts "
                f"{streaming_factor:.2f} times as long, which is 1.20 W less "
                "draw with the larger screen. Nothing Dell names accounts for "
                "that."
            ),
            novice=(
                "Both laptops were tested streaming Netflix with the same "
                "processor, the same amount of memory, the same screen "
                "sharpness and the same brightness. The bigger one lasted 26 "
                "hours and the smaller one 18, which is backwards, since a "
                "bigger screen should use more. The only other difference "
                "Dell names is the size of the storage drive, and that does "
                "not explain it. So this twin says it cannot."
            ),
            expert=(
                "Same 355/FHD/16 GB/150 nit; 16S draws 1.20 W less. Only SSD "
                "and size differ as named. Unexplained."
            ),
        )),
        Finding(id="productivity", title="Productivity: two different processors", text=L(
            standard=(
                "The 14S was tested on a Core Ultra 9 386H with 32 GB, the "
                "16S on a Core Ultra 5 322 with 16 GB. So these two claims "
                "are not one comparison: the processor differs. The larger, "
                "faster chip is in the machine that lasted longer, which this "
                "twin cannot explain from anything published either."
            ),
            novice=(
                "Here the two laptops were not fitted alike. The smaller one "
                "had a powerful processor and twice the memory; the bigger "
                "one had a modest processor. You would expect the powerful "
                "one to run out first. It did the opposite. The hours are "
                "Dell's; the reason is not given."
            ),
            expert="386H/32 GB against 322/16 GB: not like for like; direction unexplained.",
        )),
        Finding(id="area", title="Screen size alone cannot carry the video gap", text=L(
            standard=(
                "The two local-video claims differ by 0.62 W on the same "
                "processor. A 16-inch 16:10 panel has 1.31 times the area of "
                "a 14-inch one, so for area alone to explain it the 14S's "
                f"panel would have to draw {needed:.2f} W, more than the "
                "14S's whole 1.79 W. Area can be part of the answer and not "
                "all of it."
            ),
            novice=(
                "Playing a saved film, the bigger laptop uses 0.62 watts "
                "more. Its screen is about a third larger in area, so it is "
                "tempting to blame the screen. But for that to add up, the "
                f"small laptop's screen would have to use {needed:.2f} watts, "
                "and the whole small laptop only uses 1.79. So the screen "
                "size is not the whole story."
            ),
            expert=f"Area-only fit needs {needed:.2f} W panel > 1.79 W total. Rejected.",
        )),
    ]
    return CompareResponse(
        battery_wh=BATTERY_WH,
        claims=_claims(),
        ratios=_ratios(),
        ratio_of_ratios=round(streaming_factor * productivity_factor, 2),
        streaming_factor=round(streaming_factor, 2),
        productivity_factor=round(productivity_factor, 2),
        findings=findings,
        estimate_note=(
            "Panel watts are the twin's estimate: "
            f"{LCD_W_PER_M2_NIT} W per square metre per nit for an LCD, "
            f"{OLED_W_PER_M2_NIT} at full white for an OLED. The platform "
            "remainder is the claim minus that estimate, so it reproduces the "
            "claim by construction. The shared model is the real test."
        ),
        conflicts=list(CONFLICTS),
        not_published=list(NOT_PUBLISHED),
    )
