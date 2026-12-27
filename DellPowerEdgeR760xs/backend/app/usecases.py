"""Three builds an R760xs is considered for, as data. Representative, not
Dell customer accounts; every outcome is read from the engine."""

from __future__ import annotations

from .engine import BUILDS as STORY
from .engine import evaluate
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import Build

BUILDS: dict[str, Build] = {
    "file-server": dict(STORY)["big-disks"],
    "closet-server": dict(STORY)["boot-card"],
    "video-analytics": dict(STORY)["gpu-sets-it"],
}


def _outcomes(case_id: str) -> list[Stat]:
    v = evaluate(BUILDS[case_id])
    out = [Stat(label="Room temperature allowed", value="not allowed" if v.limit_c is None else f"{v.limit_c} °C ({v.ashrae_class})")]
    if v.limiting:
        out.append(Stat(label="Set by", value=", ".join(v.limiting)))
    if v.best_change:
        cost = f" ({v.best_change_cost})" if v.best_change_cost else ""
        out.append(Stat(label="Best single change", value=f"{v.best_change}: {v.best_change_c} °C{cost}"))
    out.append(Stat(label="Fans", value=f"zone 1 {v.fan_zone1}, fans 2-6 {v.fans_2_6}, capped at {v.fan_cap_pct} %"))
    return out


def _req(case_id: str) -> BuildRequest:
    return BuildRequest(**BUILDS[case_id]._asdict())


USE_CASES: list[UseCase] = [
    UseCase(
        id="file-server",
        title="A file server full of large disks",
        summary=L(
            novice="Twelve big disks, rear drives, a boot card and fast processors: the room must stay at 30 °C.",
            standard="250 W, 96 GB, 12 x 3.5-inch + rear, BOSS: 30 °C, set by the processor and the 96 GB DIMMs together.",
            expert="12x35r build: 30 °C, CPU + DIMM.",
        ),
        narrative=[
            L(novice="A company wants one box for its file shares and backups, with as many large disks as fit.",
              standard="A file and backup server built for capacity.", expert="Capacity file server."),
            L(novice="Two parts tie at the lowest number, so changing either alone does not help; a different drive cage does.",
              standard="CPU and 96 GB tie at 30 °C: changing only one leaves 30; changing the cage raises both.",
              expert="Tie: single-part change useless; cage change +5 °C."),
        ],
        config=[UseCaseItem(category_id="cage", option_id="12x35", qty=1, rationale="Capacity."),
                UseCaseItem(category_id="processor", option_id="6548Y+", qty=2, rationale="Compression and dedupe."),
                UseCaseItem(category_id="memory", option_id="96-5200", qty=16, rationale="Cache."),
                UseCaseItem(category_id="extras", option_id="boss", qty=1, rationale="Boot.")],
        outcomes=_outcomes("file-server"), build=_req("file-server"),
    ),
    UseCase(
        id="closet-server",
        title="A server in a warm closet",
        summary=L(
            novice="A small build with no drives would run in a 45 °C room, until a boot card is added.",
            standard="150 W, 32 GB, no backplane: 45 °C; with BOSS, 35 °C.",
            expert="nobp: 45 -> 35 °C with BOSS.",
        ),
        narrative=[
            L(novice="A branch office has no air conditioning in its equipment closet.",
              standard="A branch server in an uncooled closet.", expert="Warm closet."),
            L(novice="The boot card is the only part held to 35 °C, so leaving it out keeps the 45 °C allowance.",
              standard="The BOSS card alone sets 35 °C; boot from elsewhere and the build claims A4.",
              expert="Drop BOSS: A4."),
        ],
        config=[UseCaseItem(category_id="processor", option_id="4514Y", qty=2, rationale="Cool."),
                UseCaseItem(category_id="cage", option_id="nobp", qty=1, rationale="No local drives."),
                UseCaseItem(category_id="extras", option_id="boss", qty=1, rationale="Boot.")],
        outcomes=_outcomes("closet-server"), build=_req("closet-server"),
    ),
    UseCase(
        id="video-analytics",
        title="Video analytics with one A2",
        summary=L(
            novice="One small graphics card for camera video holds the room to 30 °C, ten degrees below the processors.",
            standard="185 W, 8 x 3.5-inch, one A2: 30 °C, set by the GPU.",
            expert="A2 sets 30 °C.",
        ),
        narrative=[
            L(novice="A shop wants to run video analytics on its security cameras on one server.",
              standard="Edge video analytics on one A2.", expert="A2 inference."),
            L(novice="With twelve big disks for the recordings the card would not be allowed at all; with eight it is, at 30 °C.",
              standard="In 12 x 3.5-inch the A2 is Not supported; in 8 x 3.5-inch it sets 30 °C.",
              expert="12x35 NS; 8x35 30 °C."),
        ],
        config=[UseCaseItem(category_id="extras", option_id="a2", qty=1, rationale="Inference."),
                UseCaseItem(category_id="processor", option_id="5512U", qty=2, rationale="Decode."),
                UseCaseItem(category_id="memory", option_id="64-5200", qty=16, rationale="Buffers.")],
        outcomes=_outcomes("video-analytics"), build=_req("video-analytics"),
    ),
]
