"""Three request streams on one DDR5-5600 RDIMM, as data. Illustrative
workloads, not measurements; every outcome is read from the engine."""

from __future__ import annotations

from .engine import evaluate
from .leveling import L
from .models import ModuleRequest, Stat, UseCase, UseCaseItem

BUILDS: dict[str, ModuleRequest] = {
    "streaming-scan": ModuleRequest(mts=5600, lines=4096, share_on_a=50),
    "skewed-table": ModuleRequest(mts=5600, lines=4096, share_on_a=75),
    "one-hot-row": ModuleRequest(mts=5600, lines=4096, share_on_a=100),
}


def _outcomes(case_id: str) -> list[Stat]:
    v = evaluate(BUILDS[case_id])
    a, b = v.channels
    return [
        Stat(label="Lines on A / B", value=f"{a.lines:,} / {b.lines:,}"),
        Stat(label="Finished in", value=f"{v.finish_ns:,.1f} ns at the peak rate"),
        Stat(label="Delivered", value=f"{v.delivered_gbs:g} GB/s of {v.peak_gbs:g} ({v.of_peak:.0%})"),
        Stat(label="ECC moved alongside", value=f"{a.ecc_bytes + b.ecc_bytes:,} bytes"),
    ]


USE_CASES: list[UseCase] = [
    UseCase(
        id="streaming-scan", title="A scan that touches every address in turn",
        summary=L(
            novice="Reading a big table from start to finish. The addresses alternate between the halves, so both stay busy.",
            standard="A sequential scan of 256 KB: the controller's interleave spreads it evenly and the module runs at its peak.",
            expert="Sequential 256 KB, 50/50: 100% of peak.",
        ),
        narrative=[
            L(
                novice="A database reads 4,096 cache lines in address order. Neighbouring lines go to different halves of the stick.",
                standard="4,096 consecutive lines; the controller maps alternate lines to alternate subchannels.",
                expert="4,096 sequential lines, alternating A/B.",
            ),
            L(
                novice="Both halves work all the time, so the stick delivers everything it can.",
                standard="Neither subchannel waits for the other, so the stream finishes at the module's peak.",
                expert="Balanced: peak.",
            ),
        ],
        config=[
            UseCaseItem(category_id="speed", option_id="5600", qty=1, rationale="The speed the trace runs at."),
            UseCaseItem(category_id="generation", option_id="ddr5", qty=1, rationale="Two subchannels to spread over."),
        ],
        outcomes=_outcomes("streaming-scan"), build=BUILDS["streaming-scan"],
    ),
    UseCase(
        id="skewed-table", title="A lookup table that leans to one side",
        summary=L(
            novice="Three quarters of the reads land on one half. That half finishes last, and the whole job waits for it.",
            standard="75% of 4,096 lines map to subchannel A; the stream runs at two thirds of the peak.",
            expert="75/25: 67% of peak.",
        ),
        narrative=[
            L(
                novice="A lookup table's popular entries happen to sit on addresses that map to the left half.",
                standard="The hot entries of a lookup table share address bits that the controller maps to subchannel A.",
                expert="Hot set aliases to A.",
            ),
            L(
                novice="The right half finishes its share early and then waits. The job ends when the left half does.",
                standard="B finishes its quarter and idles; the stream ends with A's three quarters.",
                expert="Finish = A's busy time.",
            ),
        ],
        config=[
            UseCaseItem(category_id="speed", option_id="5600", qty=1, rationale="The same module as the scan."),
        ],
        outcomes=_outcomes("skewed-table"), build=BUILDS["skewed-table"],
    ),
    UseCase(
        id="one-hot-row", title="Every read on one subchannel",
        summary=L(
            novice="The worst case: all the reads go to one half, and the other half does nothing at all.",
            standard="Every line maps to subchannel A: half the peak, the same as a module with one 32-bit channel.",
            expert="100/0: 50% of peak.",
        ),
        narrative=[
            L(
                novice="A program strides through memory in a pattern that always lands on the same half.",
                standard="A strided access pattern aliases every line onto subchannel A.",
                expert="Stride aliases to A.",
            ),
            L(
                novice="The stick runs at half its speed. Changing the pattern, not the stick, is the fix.",
                standard="The module delivers half its peak; the remedy is in the access pattern or the address mapping.",
                expert="Fix the mapping, not the module.",
            ),
        ],
        config=[
            UseCaseItem(category_id="speed", option_id="5600", qty=1, rationale="The same module again."),
        ],
        outcomes=_outcomes("one-hot-row"), build=BUILDS["one-hot-row"],
    ),
]
